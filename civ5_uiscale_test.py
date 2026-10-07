"""Civ5 UI x2 experiment (in-memory only, game files are not touched).

Makes the UI layout think the screen is half its real size and halves mouse
coordinates, so we can see whether the UI renderer scales up by itself.

usage (while CivilizationV_DX11.exe is running):
    python civ5_uiscale_test.py status    # read-only check
    python civ5_uiscale_test.py layout    # on the load screen, before loading a save
    python civ5_uiscale_test.py render    # once the game is loaded
    python civ5_uiscale_test.py apply     # layout + render at once
    python civ5_uiscale_test.py restore   # or just restart the game
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import struct
import sys
import tempfile

EXE = 'civilizationv_dx11.exe'
PREF = 0x400000
# RVAs for CivilizationV_DX11.exe 1.0.3.279 (16 982 584 bytes)
APP_PTR = 0x2dd1d1c - PREF          # global app object pointer
GET_SCREEN_SIZE = 0x743e80 - PREF   # UIManager:GetScreenSizeVal, starts with mov eax,[APP_PTR]
SIZE_OFF = 0x644                    # app: int width, int height (UI "screen size")
ORTHO_OFF = 0x5f4                   # app: UI ortho matrix, built once at mode set from SIZE_OFF
VIEWPORT_WH = 0x2dd1fc0 - PREF      # D3DVIEWPORT9 Width/Height for world->screen projection
BACKBUFFER_W, BACKBUFFER_H = 0x301056c - PREF, 0x3010568 - PREF
MOUSE_SITE = 0x5cbf8d - PREF        # input handler: mov esi,[esp+30h] (lParam); cmp edi,200h
MOUSE_ORIG = bytes.fromhex('8b74243081ff00020000')
CAVE = 0x9d5d40 - PREF              # zero slack at the end of .text
STATE = os.path.join(tempfile.gettempdir(), 'civ5_uiscale_state.json')

# Cave: for mouse messages with client coords (0x200..0x20d except wheel 0x20a)
# halve x/y in lParam and write it back to the stack slot, then resume.
# The game re-posts WM_MOUSEMOVE built from its stored (already halved) position
# (PostMessageA at 0x45698f and 0x63983b); those match [app+64Ch] and are skipped.
CAVE_HEAD = bytes.fromhex(
    '8b742430'        # mov esi,[esp+30h]
    '81ff00020000'    # cmp edi,200h
    '7236'            # jb done
    '81ff0d020000'    # cmp edi,20Dh
    '772e'            # ja done
    '81ff0a020000'    # cmp edi,20Ah
    '7426'            # je done
    '3bb54c060000'    # cmp esi,[ebp+64Ch]   (ebp = app)
    '741e'            # je done
    '50' '52'         # push eax; push edx
    '0fbfc6' 'd1f8' '0fb7c0'        # movsx eax,si; sar eax,1; movzx eax,ax
    '8bd6' 'c1fa10' 'd1fa' 'c1e210'  # mov edx,esi; sar edx,16; sar edx,1; shl edx,16
    '0bc2' '8bf0'     # or eax,edx; mov esi,eax
    '5a' '58'         # pop edx; pop eax
    '89742430'        # mov [esp+30h],esi
    '81ff00020000'    # done: cmp edi,200h
)

# UI pixel shaders discard by SV_Position (real pixels) against a clip rect
# (left, right, top, bottom) that draw-command builders copy from layout
# units. At each copy site the last store jumps to a stub that re-does the
# store and calls CLIP_HELPER to scale the 4 floats by backbuffer/UI size.
# (rva of last store, its bytes, base register, clip offset in command)
CLIP_SITES = [
    (0x44cc8c - PREF, 'f30f11566c', 'esi', 0x60),
    (0x5067c3 - PREF, 'f30f11805c010000', 'eax', 0x150),
    (0x584fbf - PREF, 'f30f11506c', 'eax', 0x60),
    (0x5e0ddb - PREF, 'f30f11566c', 'esi', 0x60),
    (0x6bed3b - PREF, 'f30f11583c', 'eax', 0x30),
    (0x6c72a3 - PREF, 'f30f11502c', 'eax', 0x20),
    (0x6e55b4 - PREF, 'f30f11683c', 'eax', 0x30),
    (0x72abb8 - PREF, 'f30f11805c010000', 'eax', 0x150),
    (0x7581de - PREF, 'f30f11502c', 'eax', 0x20),
    (0x7691a6 - PREF, 'f30f11506c', 'eax', 0x60),
    # text glyph batches
    (0x6bee9d - PREF, 'f30f11563c', 'esi', 0x30),
    (0x6bf0a4 - PREF, 'f30f11563c', 'esi', 0x30),
    (0x6e5724 - PREF, 'f30f11563c', 'esi', 0x30),
    (0x6e591e - PREF, 'f30f11563c', 'esi', 0x30),
]
REG = {'eax': 0, 'ecx': 1, 'edx': 2, 'ebx': 3, 'esi': 6, 'edi': 7}
CLIP_DATA = 0x9d5d90 - PREF         # float sx, float sy
CLIP_HELPER = 0x9d5da0 - PREF       # stdcall helper(base, offset), then stubs


def clip_code(base):
    """Helper + per-site stubs, laid out from CLIP_HELPER. Returns (bytes, {site: stub_rva})."""
    sx = struct.pack('<I', base + CLIP_DATA)
    sy = struct.pack('<I', base + CLIP_DATA + 4)
    # pushfd; push eax; eax = [esp+0Ch] + [esp+10h]; save xmm7 (lea keeps flags)
    code = bytearray.fromhex('9c' '50' '8b44240c' '03442410' '8d6424f0' '0f113c24')
    for disp, s in ((b'', sx), (b'\x04', sx), (b'\x08', sy), (b'\x0c', sy)):
        mod = b'\x78' if disp else b'\x38'   # [eax+disp8] / [eax]
        code += b'\xf3\x0f\x10' + mod + disp + b'\xf3\x0f\x59\x3d' + s + b'\xf3\x0f\x11' + mod + disp
    code += bytes.fromhex('0f103c24' '8d642410' '58' '9d' 'c20800')  # restore xmm7, eax, flags; ret 8
    stubs = {}
    for rva, orig, reg, off in CLIP_SITES:
        stubs[rva] = CLIP_HELPER + len(code)
        code += bytes.fromhex(orig) + b'\x68' + struct.pack('<I', off) + bytes([0x50 + REG[reg]])
        here = CLIP_HELPER + len(code)
        code += b'\xe8' + struct.pack('<i', CLIP_HELPER - (here + 5))
        here += 5
        back = rva + len(bytes.fromhex(orig))
        code += b'\xe9' + struct.pack('<i', back - (here + 5))
    return bytes(code), stubs

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
for f in ('ReadProcessMemory', 'WriteProcessMemory'):
    getattr(k32, f).argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualProtectEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, ctypes.POINTER(wt.DWORD)]
k32.FlushInstructionCache.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ProcessID', wt.DWORD),
                ('th32DefaultHeapID', ctypes.c_void_p), ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD),
                ('th32ParentProcessID', wt.DWORD), ('pcPriClassBase', ctypes.c_long), ('dwFlags', wt.DWORD),
                ('szExeFile', wt.WCHAR * 260)]


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('th32ModuleID', wt.DWORD), ('th32ProcessID', wt.DWORD),
                ('GlblcntUsage', wt.DWORD), ('ProccntUsage', wt.DWORD), ('modBaseAddr', ctypes.c_void_p),
                ('modBaseSize', wt.DWORD), ('hModule', wt.HMODULE), ('szModule', wt.WCHAR * 256),
                ('szExePath', wt.WCHAR * 260)]


def find_game():
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    pe = PROCESSENTRY32W(dwSize=ctypes.sizeof(PROCESSENTRY32W))
    ok, pid = k32.Process32FirstW(snap, ctypes.byref(pe)), None
    while ok:
        if pe.szExeFile.lower() == EXE:
            pid = pe.th32ProcessID
            break
        ok = k32.Process32NextW(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    if pid is None:
        sys.exit('CivilizationV_DX11.exe is not running')
    snap = k32.CreateToolhelp32Snapshot(0x8 | 0x10, pid)  # SNAPMODULE | SNAPMODULE32
    me = MODULEENTRY32W(dwSize=ctypes.sizeof(MODULEENTRY32W))
    ok, base = k32.Module32FirstW(snap, ctypes.byref(me)), None
    while ok:
        if me.szModule.lower() == EXE:
            base = me.modBaseAddr
            break
        ok = k32.Module32NextW(snap, ctypes.byref(me))
    k32.CloseHandle(snap)
    if base is None:
        sys.exit(f'cannot find module base (error {ctypes.get_last_error()})')
    h = k32.OpenProcess(0x0010 | 0x0020 | 0x0008 | 0x0400, False, pid)  # VM_READ|VM_WRITE|VM_OPERATION|QUERY_INFO
    if not h:
        sys.exit(f'OpenProcess failed (error {ctypes.get_last_error()})')
    return pid, base, h


def rd(h, addr, n):
    buf, got = ctypes.create_string_buffer(n), ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, addr, buf, n, ctypes.byref(got)):
        sys.exit(f'read {addr:#x} failed (error {ctypes.get_last_error()})')
    return buf.raw


def wr(h, addr, data, code=False):
    old = wt.DWORD()
    if code:
        k32.VirtualProtectEx(h, addr, len(data), 0x40, ctypes.byref(old))  # PAGE_EXECUTE_READWRITE
    done = ctypes.c_size_t()
    ok = k32.WriteProcessMemory(h, addr, data, len(data), ctypes.byref(done))
    err = ctypes.get_last_error()
    if code:
        k32.VirtualProtectEx(h, addr, len(data), old.value, ctypes.byref(old))
        k32.FlushInstructionCache(h, addr, len(data))
    if not ok:
        sys.exit(f'write {addr:#x} failed (error {err})')


def u32(h, addr): return struct.unpack('<I', rd(h, addr, 4))[0]
def pair(h, addr): return struct.unpack('<ii', rd(h, addr, 8))
def flt(h, addr): return struct.unpack('<f', rd(h, addr, 4))[0]


def apply_clip(h, base, sx, sy):
    code, stubs = clip_code(base)
    if any(rd(h, base + rva, len(bytes.fromhex(o))) != bytes.fromhex(o) for rva, o, _, _ in CLIP_SITES):
        sys.exit('clip sites already patched or unexpected bytes, aborting')
    # cave may hold an earlier, shorter copy of this code (sites are appended, so it's a prefix)
    if any(b not in (0, c) for b, c in zip(rd(h, base + CLIP_HELPER, len(code)), code)):
        sys.exit('clip cave is not empty, aborting')
    wr(h, base + CLIP_DATA, struct.pack('<ff', sx, sy), code=True)
    wr(h, base + CLIP_HELPER, code, code=True)
    for rva, orig, _, _ in CLIP_SITES:
        n = len(bytes.fromhex(orig))
        wr(h, base + rva, b'\xe9' + struct.pack('<i', stubs[rva] - (rva + 5)) + b'\x90' * (n - 5), code=True)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    pid, base, h = find_game()
    expect = b'\xa1' + struct.pack('<I', base + APP_PTR)
    if rd(h, base + GET_SCREEN_SIZE, 5) != expect:
        sys.exit('exe version mismatch: addresses in this script do not fit, aborting')
    app = u32(h, base + APP_PTR)
    site = rd(h, base + MOUSE_SITE, len(MOUSE_ORIG))
    patched = site != MOUSE_ORIG
    print(f'pid {pid}, exe base {base:#x}, app {app:#x}')
    print(f'UI screen size  {pair(h, app + SIZE_OFF)}')
    print(f'viewport size   {pair(h, base + VIEWPORT_WH)}')
    print(f'backbuffer size {(u32(h, base + BACKBUFFER_W), u32(h, base + BACKBUFFER_H))}')
    print(f'UI ortho m00/m11 {flt(h, app + ORTHO_OFF):.7f} {flt(h, app + ORTHO_OFF + 20):.7f}')
    print(f'mouse patch     {"ON" if patched else "off"}')
    if cmd == 'status':
        return

    # 'layout': halve the UI size only, so screens built from now on are laid out for 2x
    #           (whatever is on screen keeps working). 'render': switch drawing, mouse and
    #           clipping to 2x once such a screen is up. 'apply' does both at once.
    have_state = os.path.exists(STATE) and json.load(open(STATE))['pid'] == pid
    if cmd in ('apply', 'layout'):
        if patched or have_state:
            sys.exit('already applied (run restore first)')
        w, hgt = pair(h, app + SIZE_OFF)
        vw, vh = pair(h, base + VIEWPORT_WH)
        m00, m11 = flt(h, app + ORTHO_OFF), flt(h, app + ORTHO_OFF + 20)
        if abs(m00 * w - 2) > 1e-3 or abs(m11 * hgt + 2) > 1e-3:
            sys.exit(f'UI matrix does not look like ortho {w}x{hgt} ({m00}, {m11}), aborting')
        json.dump({'pid': pid, 'size': [w, hgt], 'viewport': [vw, vh], 'ortho': [m00, m11]}, open(STATE, 'w'))
        wr(h, app + SIZE_OFF, struct.pack('<ii', w // 2, hgt // 2))
        wr(h, base + VIEWPORT_WH, struct.pack('<ii', vw // 2, vh // 2))
        print(f'layout: UI screen size {w}x{hgt} -> {w // 2}x{hgt // 2}')
    if cmd in ('apply', 'render'):
        if patched:
            sys.exit('render part already applied')
        st = json.load(open(STATE)) if os.path.exists(STATE) else {}
        if st.get('pid') != pid:
            sys.exit('run layout first')
        w, hgt = st['size']
        back = (base + MOUSE_SITE + len(MOUSE_ORIG)) - (base + CAVE + len(CAVE_HEAD) + 5)
        cave = CAVE_HEAD + b'\xe9' + struct.pack('<i', back)
        # the site is unpatched here, so an older copy of our cave is unreferenced and may be overwritten
        if any(b not in (0, c) for b, c in zip(rd(h, base + CAVE, len(cave)), cave)) \
                and rd(h, base + CAVE, 4) != CAVE_HEAD[:4]:
            sys.exit('code cave is not empty, aborting')
        wr(h, app + ORTHO_OFF, struct.pack('<f', 2.0 / (w // 2)))
        wr(h, app + ORTHO_OFF + 20, struct.pack('<f', -2.0 / (hgt // 2)))
        wr(h, base + CAVE, cave, code=True)
        jmp = b'\xe9' + struct.pack('<i', (base + CAVE) - (base + MOUSE_SITE + 5)) + b'\x90' * 5
        wr(h, base + MOUSE_SITE, jmp, code=True)
        apply_clip(h, base, w / (w // 2), hgt / (hgt // 2))
        print('render: drawing 2x, mouse halved, clip scaled')
    if cmd == 'restore':
        try:
            st = json.load(open(STATE))
        except OSError:
            sys.exit('no saved state; just restart the game')
        if st['pid'] != pid:
            sys.exit('saved state is from another game session; just restart the game')
        wr(h, base + MOUSE_SITE, MOUSE_ORIG, code=True)
        for rva, orig, _, _ in CLIP_SITES:
            wr(h, base + rva, bytes.fromhex(orig), code=True)
        wr(h, app + SIZE_OFF, struct.pack('<ii', *st['size']))
        wr(h, base + VIEWPORT_WH, struct.pack('<ii', *st['viewport']))
        if 'ortho' in st:
            wr(h, app + ORTHO_OFF, struct.pack('<f', st['ortho'][0]))
            wr(h, app + ORTHO_OFF + 20, struct.pack('<f', st['ortho'][1]))
        os.remove(STATE)
        print('restored')
    if cmd not in ('apply', 'layout', 'render', 'restore'):
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
