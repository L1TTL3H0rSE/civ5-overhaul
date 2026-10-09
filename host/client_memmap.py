"""Read-only Windows address-space census from 64-bit Python; never reads page contents.

python host/client_memmap.py CivilizationV_DX11.exe --out host/work/cl0/menu.json
python host/client_memmap.py 1234 --out host/work/cl0/sample.json
JSON goes to --out (or stdout); the short table goes to stderr. Sizes are bytes.
"""
import argparse
from collections import defaultdict
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import fnmatch
import json
import ntpath
import os
from pathlib import Path
import sys
import time

COMMIT, RESERVE, FREE = 0x1000, 0x2000, 0x10000
PRIVATE, MAPPED, IMAGE = 0x20000, 0x40000, 0x1000000


class MBI(c.Structure):
    _fields_ = [('BaseAddress', c.c_void_p), ('AllocationBase', c.c_void_p),
                ('AllocationProtect', w.DWORD), ('PartitionId', w.WORD),
                ('RegionSize', c.c_size_t), ('State', w.DWORD),
                ('Protect', w.DWORD), ('Type', w.DWORD)]


class PMC(c.Structure):
    _fields_ = [('cb', w.DWORD), ('PageFaultCount', w.DWORD)] + [
        (name, c.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
        'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
        'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]


class SYSTEM_INFO(c.Structure):
    _fields_ = [('architecture', w.WORD), ('reserved', w.WORD), ('page_size', w.DWORD),
                ('minimum', c.c_void_p), ('maximum', c.c_void_p), ('mask', c.c_size_t),
                ('processors', w.DWORD), ('processor_type', w.DWORD),
                ('granularity', w.DWORD), ('level', w.WORD), ('revision', w.WORD)]


class PROCESSENTRY32W(c.Structure):
    _fields_ = [('dwSize', w.DWORD), ('cntUsage', w.DWORD), ('th32ProcessID', w.DWORD),
                ('th32DefaultHeapID', c.c_size_t), ('th32ModuleID', w.DWORD),
                ('cntThreads', w.DWORD), ('th32ParentProcessID', w.DWORD),
                ('pcPriClassBase', w.LONG), ('dwFlags', w.DWORD), ('szExeFile', w.WCHAR * 260)]


def api():
    if os.name != 'nt' or c.sizeof(c.c_void_p) != 8:
        raise RuntimeError('Requires Windows and x64 Python (also for x86 targets)')
    k = c.WinDLL('kernel32', use_last_error=True)
    signatures = {
        'OpenProcess': (w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]),
        'CloseHandle': (w.BOOL, [w.HANDLE]),
        'VirtualQueryEx': (c.c_size_t, [w.HANDLE, c.c_void_p, c.POINTER(MBI), c.c_size_t]),
        'IsWow64Process2': (w.BOOL, [w.HANDLE, c.POINTER(w.WORD), c.POINTER(w.WORD)]),
        'GetNativeSystemInfo': (None, [c.POINTER(SYSTEM_INFO)]),
        'K32GetProcessMemoryInfo': (w.BOOL, [w.HANDLE, c.POINTER(PMC), w.DWORD]),
        'K32GetMappedFileNameW': (w.DWORD, [w.HANDLE, c.c_void_p, w.LPWSTR, w.DWORD]),
        'QueryFullProcessImageNameW': (w.BOOL, [w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD)]),
        'QueryDosDeviceW': (w.DWORD, [w.LPCWSTR, w.LPWSTR, w.DWORD]),
        'GetExitCodeProcess': (w.BOOL, [w.HANDLE, c.POINTER(w.DWORD)]),
        'GetProcessTimes': (w.BOOL, [w.HANDLE] + [c.POINTER(w.FILETIME)] * 4),
        'CreateToolhelp32Snapshot': (w.HANDLE, [w.DWORD, w.DWORD]),
        'Process32FirstW': (w.BOOL, [w.HANDLE, c.POINTER(PROCESSENTRY32W)]),
        'Process32NextW': (w.BOOL, [w.HANDLE, c.POINTER(PROCESSENTRY32W)]),
    }
    for name, (result, args) in signatures.items():
        fn = getattr(k, name)
        fn.restype, fn.argtypes = result, args
    return k


def require(ok):
    if not ok:
        raise c.WinError(c.get_last_error())


def process_id(target, k):
    if target.isdecimal() and int(target) > 0:
        return int(target)
    name = target.lower()
    if not (name.startswith('civilizationv') and name.endswith('.exe')
            or name in ('civ5host.exe', 'civ5host64.exe')):
        raise ValueError('Expected a PID or CivilizationV*.exe / civ5host.exe / civ5host64.exe')
    handle = k.CreateToolhelp32Snapshot(2, 0)
    require(handle != c.c_void_p(-1).value)
    matches = []
    try:
        row = PROCESSENTRY32W(dwSize=c.sizeof(PROCESSENTRY32W))
        ok = k.Process32FirstW(handle, c.byref(row))
        while ok:
            if fnmatch.fnmatchcase(row.szExeFile.lower(), name):
                matches.append(row.th32ProcessID)
            ok = k.Process32NextW(handle, c.byref(row))
        if c.get_last_error() != 18:  # ERROR_NO_MORE_FILES
            require(False)
    finally:
        k.CloseHandle(handle)
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one matching process; found PIDs {matches}. Use a PID.')
    return matches[0]


def image_family(path, exe, windows):
    path = path.lower()
    if not path:
        return 'unresolved'
    name = ntpath.basename(path)
    if path == exe.lower():
        return 'exe'
    if name.startswith('cvgamecore') and name.endswith('.dll'):
        return 'gamecore'
    if name.startswith(('d3d', 'dxgi', 'dxcore', 'nv', 'ati', 'amd', 'igd', 'igc', 'opengl')):
        return 'd3d_driver'
    if path.startswith(windows.lower().rstrip('\\') + '\\'):
        return 'system'
    return 'other'


def summarize(regions, exe, windows):
    totals = dict(image_committed=0, mapped_committed=0, private_committed=0,
                  other_committed=0, reserved=0, free=0)
    images, mapped = {}, {}
    largest = dict(base=None, bytes=0)
    for r in regions:
        size, state = r['bytes'], r['state']
        if state == FREE:
            totals['free'] += size
            if size > largest['bytes']:
                largest = dict(base=r['base'], bytes=size)
            continue
        if state == RESERVE:
            totals['reserved'] += size
        elif state == COMMIT:
            kind = {IMAGE: 'image', MAPPED: 'mapped', PRIVATE: 'private'}.get(r['type'], 'other')
            totals[kind + '_committed'] += size
        else:
            raise ValueError(f'Unexpected region state {state:#x}')
        if r['type'] not in (IMAGE, MAPPED):
            continue
        path = r.get('path')
        key = path or f"<unresolved:{r['allocation_base']}>"
        group = images if r['type'] == IMAGE else mapped
        if key not in group:
            group[key] = dict(path=path, committed=0, reserved=0, regions=0)
            if group is images:
                group[key]['family'] = image_family(path or '', exe, windows)
            else:
                ext = ntpath.splitext(path or '')[1].lower()
                group[key].update(extension=ext, asset_pack=ext in ('.fpk', '.pak', '.pack', '.civ5pkg'))
        group[key]['committed' if state == COMMIT else 'reserved'] += size
        group[key]['regions'] += 1
    assert sum(totals.values()) == sum(r['bytes'] for r in regions)
    families = defaultdict(int)
    for row in images.values():
        families[row['family']] += row['committed']
    return dict(bytes=totals, image_families=dict(families), images=list(images.values()),
                mapped_files=list(mapped.values()), largest_free_block=largest,
                used_address_bytes=sum(totals.values()) - totals['free'])


def sample(target):
    k = api()
    pid = process_id(str(target), k)
    # QUERY_INFORMATION + VM_READ: GetMappedFileName requires these; no page reads/writes.
    handle = k.OpenProcess(0x400 | 0x10, False, pid)
    require(handle)
    started = time.perf_counter()
    utc = datetime.now(timezone.utc).isoformat()
    try:
        process_machine, native_machine = w.WORD(), w.WORD()
        require(k.IsWow64Process2(handle, c.byref(process_machine), c.byref(native_machine)))
        if native_machine.value != 0x8664 or process_machine.value not in (0, 0x14c):
            raise ValueError('Only I386 and AMD64 targets on AMD64 Windows are supported')
        bits = 32 if process_machine.value == 0x14c else 64
        info = SYSTEM_INFO()
        k.GetNativeSystemInfo(c.byref(info))
        lo, hi = (0x10000, 0xffff0000) if bits == 32 else (info.minimum, info.maximum + 1)
        buf, n = c.create_unicode_buffer(32768), w.DWORD(32768)
        require(k.QueryFullProcessImageNameW(handle, 0, buf, c.byref(n)))
        exe = buf.value
        if not str(target).isdecimal() and not fnmatch.fnmatchcase(ntpath.basename(exe).lower(), str(target).lower()):
            raise ValueError('Process name changed between enumeration and OpenProcess; retry')
        created, exited, kernel, user = (w.FILETIME() for _ in range(4))
        require(k.GetProcessTimes(handle, c.byref(created), c.byref(exited), c.byref(kernel), c.byref(user)))
        devices = []
        for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            if k.QueryDosDeviceW(letter + ':', buf, len(buf)):
                devices.append((buf.value, letter + ':'))
        regions, errors, addr = [], [], lo
        while addr < hi:
            mbi = MBI()
            if k.VirtualQueryEx(handle, addr, c.byref(mbi), c.sizeof(mbi)) != c.sizeof(mbi):
                errors.append(dict(api='VirtualQueryEx', address=hex(addr), winerror=c.get_last_error()))
                break
            base, end = mbi.BaseAddress or 0, (mbi.BaseAddress or 0) + mbi.RegionSize
            if base > addr or end <= addr:
                raise RuntimeError('VirtualQueryEx returned a gap or non-progressing region')
            row = dict(base=hex(addr), allocation_base=hex(mbi.AllocationBase or 0),
                       bytes=min(end, hi) - addr, state=mbi.State, type=mbi.Type, protect=mbi.Protect)
            if mbi.State == COMMIT and mbi.Type in (IMAGE, MAPPED):
                length = k.K32GetMappedFileNameW(handle, addr, buf, len(buf))
                if 0 < length < len(buf):
                    path = buf.value
                    row['device_path'] = path
                    for device, drive in devices:
                        if path.lower().startswith(device.lower() + '\\'):
                            path = drive + path[len(device):]
                            break
                    row['path'] = path
                else:
                    row['path_error'] = c.get_last_error()
            regions.append(row)
            addr = end
        pmc = PMC(cb=c.sizeof(PMC))
        require(k.K32GetProcessMemoryInfo(handle, c.byref(pmc), pmc.cb))
        code = w.DWORD()
        require(k.GetExitCodeProcess(handle, c.byref(code)))
        if code.value != 259:
            errors.append(dict(api='GetExitCodeProcess', exit_code=code.value))
        # Reserved pieces can have no mapped name; inherit only within the same allocation.
        names = {r['allocation_base']: r['path'] for r in regions if r.get('path')}
        for row in regions:
            if row['type'] in (IMAGE, MAPPED) and not row.get('path'):
                row['path'] = names.get(row['allocation_base'])
        result = dict(version=1, utc=utc, pid=pid, executable=exe, target_bits=bits,
                      process_created_filetime=(created.dwHighDateTime << 32) | created.dwLowDateTime,
                      range=dict(start=hex(lo), end_exclusive=hex(hi), bytes=hi-lo),
                      status='PASS' if addr >= hi and not errors else 'INCOMPLETE', errors=errors,
                      process_memory={name: getattr(pmc, name) for name, _ in PMC._fields_ if name != 'cb'},
                      unresolved_path_bytes=sum(r['bytes'] for r in regions if r['state']==COMMIT
                                                and r['type'] in (IMAGE, MAPPED) and not r.get('path')),
                      **summarize(regions, exe, os.environ.get('SystemRoot', r'C:\Windows')),
                      regions=regions, elapsed_seconds=time.perf_counter()-started,
                      limits=['Non-atomic region walk; target can allocate during sampling.',
                              'MEM_PRIVATE cannot identify its allocating module; images are mapped extent, not DLL heap.',
                              'Mapped paths do not enumerate assets already copied/unpacked into private heaps.',
                              'GetProcessMemoryInfo PrivateUsage/working set are separate accounting, not region sums.'])
        return result
    finally:
        k.CloseHandle(handle)


def table(result):
    rows = list(result['bytes'].items()) + list(result['image_families'].items())
    rows += [('largest_free_block', result['largest_free_block']['bytes'])]
    rows += [(k, result['process_memory'][k]) for k in ('PrivateUsage', 'WorkingSetSize',
                                                     'PeakWorkingSetSize', 'PeakPagefileUsage')]
    return '\n'.join([f"PID {result['pid']} / {result['target_bits']}-bit / {result['status']}",
                      f"{'category':28} {'MiB':>14}"] + [f'{k:28} {v / 2**20:14.3f}' for k, v in rows])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('target')
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    try:
        result = sample(a.target)
        data = json.dumps(result, indent=2) + '\n'
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            # Evidence samples are never silently overwritten.
            with a.out.open('x', encoding='utf-8') as f:
                f.write(data)
        else:
            print(data, end='')
        print(table(result), file=sys.stderr)
        return 0 if result['status'] == 'PASS' else 1
    except (OSError, ValueError, RuntimeError) as e:
        p.exit(1, str(e) + '\n')


if __name__ == '__main__':
    raise SystemExit(main())
