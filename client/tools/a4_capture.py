"""Read-only Win32 client-area capture; no input, cursor or resizing.

python client/tools/a4_capture.py --pid PID --out host/work/astra/20261010-a4/ref
Use --list to choose an unambiguous visible process window. Never launches it.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import time
import zlib


def utc():
    return datetime.now(timezone.utc).isoformat()


def png_bytes(width, height, rgb):
    if width <= 0 or height <= 0 or len(rgb) != width * height * 3:
        raise ValueError('invalid RGB dimensions')
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    rows = b''.join(b'\0' + rgb[y * width * 3:(y + 1) * width * 3] for y in range(height))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def bgrx_to_rgb(raw):
    if len(raw) % 4:
        raise ValueError('invalid BGRX size')
    rgb = bytearray(len(raw) // 4 * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
    return rgb


def winapi():
    u, g, k = (C.WinDLL(name, use_last_error=True) for name in ('user32', 'gdi32', 'kernel32'))
    callback = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    signatures = [
        (u, 'SetThreadDpiAwarenessContext', [W.HANDLE], W.HANDLE),
        (u, 'EnumWindows', [callback, W.LPARAM], W.BOOL),
        (u, 'IsWindowVisible', [W.HWND], W.BOOL), (u, 'IsIconic', [W.HWND], W.BOOL),
        (u, 'GetClientRect', [W.HWND, C.POINTER(W.RECT)], W.BOOL),
        (u, 'ClientToScreen', [W.HWND, C.POINTER(W.POINT)], W.BOOL),
        (u, 'GetWindowThreadProcessId', [W.HWND, C.POINTER(W.DWORD)], W.DWORD),
        (u, 'GetWindowTextW', [W.HWND, W.LPWSTR, C.c_int], C.c_int),
        (u, 'GetDpiForWindow', [W.HWND], W.UINT), (u, 'GetDpiForSystem', [], W.UINT),
        (u, 'GetDC', [W.HWND], W.HDC), (u, 'ReleaseDC', [W.HWND, W.HDC], C.c_int),
        (u, 'GetCursorPos', [C.POINTER(W.POINT)], W.BOOL),
        (u, 'PrintWindow', [W.HWND, W.HDC, W.UINT], W.BOOL),
        (u, 'GetSystemMetrics', [C.c_int], C.c_int),
        (g, 'CreateCompatibleDC', [W.HDC], W.HDC),
        (g, 'CreateCompatibleBitmap', [W.HDC, C.c_int, C.c_int], W.HBITMAP),
        (g, 'SelectObject', [W.HDC, W.HANDLE], W.HANDLE),
        (g, 'BitBlt', [W.HDC, C.c_int, C.c_int, C.c_int, C.c_int, W.HDC, C.c_int, C.c_int, W.DWORD], W.BOOL),
        (g, 'GetDIBits', [W.HDC, W.HBITMAP, W.UINT, W.UINT, W.LPVOID, W.LPVOID, W.UINT], C.c_int),
        (g, 'DeleteObject', [W.HANDLE], W.BOOL), (g, 'DeleteDC', [W.HDC], W.BOOL),
        (k, 'OpenProcess', [W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
        (k, 'QueryFullProcessImageNameW', [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)], W.BOOL),
        (k, 'CloseHandle', [W.HANDLE], W.BOOL),
    ]
    for lib, name, args, result in signatures:
        f = getattr(lib, name)
        f.argtypes, f.restype = args, result
    if not u.SetThreadDpiAwarenessContext(C.c_void_p(-4)):
        raise C.WinError(C.get_last_error())
    return u, g, k, callback


def geometry(u, hwnd):
    rect, point = W.RECT(), W.POINT()
    if not u.GetClientRect(hwnd, C.byref(rect)) or not u.ClientToScreen(hwnd, C.byref(point)):
        raise C.WinError(C.get_last_error())
    return dict(client_rect=[rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top],
                screen_origin=[point.x, point.y], dpi=u.GetDpiForWindow(hwnd))


def windows(api):
    u, _, k, callback = api
    found = []
    @callback
    def visit(hwnd, _):
        if not u.IsWindowVisible(hwnd) or u.IsIconic(hwnd):
            return True
        pid = W.DWORD()
        u.GetWindowThreadProcessId(hwnd, C.byref(pid))
        handle = k.OpenProcess(0x1000, False, pid.value)
        if not handle:
            return True
        try:
            name, size = C.create_unicode_buffer(32768), W.DWORD(32768)
            if not k.QueryFullProcessImageNameW(handle, 0, name, C.byref(size)):
                return True
            title = C.create_unicode_buffer(1024)
            u.GetWindowTextW(hwnd, title, len(title))
            info = geometry(u, hwnd)
            if min(info['client_rect'][2:]) > 0:
                found.append(dict(hwnd=hwnd, pid=pid.value, process=name.value, title=title.value, **info))
        finally:
            k.CloseHandle(handle)
        return True
    if not u.EnumWindows(visit, 0):
        raise C.WinError(C.get_last_error())
    return found


def capture(api, window, destination, method='bitblt'):
    u, g, _, _ = api
    hwnd = window['hwnd']
    pid = W.DWORD()
    u.GetWindowThreadProcessId(hwnd, C.byref(pid))
    if pid.value != window['pid']:
        raise ValueError('window process changed')
    before = geometry(u, hwnd)
    if u.IsIconic(hwnd):
        raise ValueError('window is minimized')
    _, _, width, height = before['client_rect']
    if not 0 < width * height <= 100_000_000:
        raise ValueError('invalid client area')
    source = u.GetDC(hwnd)
    target = g.CreateCompatibleDC(source) if source else None
    bitmap = g.CreateCompatibleBitmap(source, width, height) if target else None
    if not bitmap:
        if target: g.DeleteDC(target)
        if source: u.ReleaseDC(hwnd, source)
        raise C.WinError(C.get_last_error())
    previous = g.SelectObject(target, bitmap)
    if not previous or previous == C.c_void_p(-1).value:
        g.DeleteObject(bitmap)
        g.DeleteDC(target)
        u.ReleaseDC(hwnd, source)
        raise C.WinError(C.get_last_error())
    try:
        started = utc()
        ok = (g.BitBlt(target, 0, 0, width, height, source, 0, 0, 0x00CC0020) if method == 'bitblt'
              else u.PrintWindow(hwnd, target, 3))
        if not ok:
            raise C.WinError(C.get_last_error())
        g.SelectObject(target, previous)
        header = C.create_string_buffer(struct.pack('<IiiHHIIiiII', 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0))
        pixels = C.create_string_buffer(width * height * 4)
        if g.GetDIBits(source, bitmap, 0, height, pixels, header, 0) != height:
            raise C.WinError(C.get_last_error())
        if geometry(u, hwnd) != before:
            raise ValueError('client rectangle changed during capture')
        rgb = bgrx_to_rgb(pixels.raw)
        destination.write_bytes(png_bytes(width, height, rgb))
        cursor = W.POINT()
        if not u.GetCursorPos(C.byref(cursor)):
            raise C.WinError(C.get_last_error())
        result = dict(window=window, **before, utc=started, finished_utc=utc(), method=method,
                      method_detail='GetDC(hwnd)/SRCCOPY' if method == 'bitblt' else 'PrintWindow PW_CLIENTONLY | PW_RENDERFULLCONTENT',
                      cursor_included=False, cursor_screen=[cursor.x, cursor.y],
                      cursor_client=[cursor.x-before['screen_origin'][0], cursor.y-before['screen_origin'][1]],
                      path=str(destination), sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                      all_black=not any(rgb), exact_profile_size=[width, height] == [3840, 2160])
        destination.with_suffix('.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        return result
    finally:
        g.SelectObject(target, previous)
        g.DeleteObject(bitmap)
        g.DeleteDC(target)
        u.ReleaseDC(hwnd, source)


def self_test():
    rgb = bgrx_to_rgb(bytes([3, 2, 1, 99, 6, 5, 4, 0]))
    assert rgb == bytes([1, 2, 3, 4, 5, 6])
    blob = png_bytes(1, 2, rgb)
    pos, chunks = 8, {}
    while pos < len(blob):
        size = struct.unpack_from('>I', blob, pos)[0]
        kind, data = blob[pos+4:pos+8], blob[pos+8:pos+8+size]
        assert zlib.crc32(kind + data) == struct.unpack_from('>I', blob, pos+8+size)[0]
        chunks[kind] = data
        pos += size + 12
    assert zlib.decompress(chunks[b'IDAT']) == b'\0\1\2\3\0\4\5\6'
    try: png_bytes(2, 2, b'')
    except ValueError: pass
    else: raise AssertionError('invalid dimensions accepted')
    print('PASS capture synthetic RGB/orientation/PNG CRC/dimension checks')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int)
    parser.add_argument('--hwnd', type=int)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--count', type=int, default=3)
    parser.add_argument('--method', choices=['bitblt', 'printwindow'], default='bitblt')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    api = winapi()
    candidates = windows(api)
    if args.list:
        u = api[0]
        print(json.dumps(dict(windows=candidates, system_dpi=u.GetDpiForSystem(),
                             desktop=[u.GetSystemMetrics(0), u.GetSystemMetrics(1)],
                             virtual_desktop=[u.GetSystemMetrics(i) for i in (76, 77, 78, 79)]), indent=2))
        return
    chosen = [w for w in candidates if w['pid'] == args.pid and (args.hwnd is None or w['hwnd'] == args.hwnd)]
    if len(chosen) != 1 or args.out is None or not 1 <= args.count <= 3:
        parser.error('require unique --pid [--hwnd], --out and --count 1..3; use --list')
    for i in range(1, args.count + 1):
        if i > 1: time.sleep(0.6)
        result = capture(api, chosen[0], args.out.with_name(args.out.name + f'-{i}.png'), args.method)
        print(json.dumps(result))
        if result['all_black']:
            raise RuntimeError('all-black capture retained for diagnosis; not a valid menu reference')


if __name__ == '__main__':
    main()
