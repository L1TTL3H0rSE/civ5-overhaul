"""Small Win32 process inventory for R7; no command lines or environment values."""
import ctypes
from ctypes import wintypes
import statistics


class ProcessEntry(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('usage', wintypes.DWORD), ('pid', wintypes.DWORD),
                ('heap', ctypes.c_size_t), ('module', wintypes.DWORD), ('threads', wintypes.DWORD),
                ('parent', wintypes.DWORD), ('priority', wintypes.LONG), ('flags', wintypes.DWORD),
                ('name', wintypes.WCHAR * 260)]


def inventory():
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    handle = kernel.CreateToolhelp32Snapshot(2, 0)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    entry = ProcessEntry(); entry.size = ctypes.sizeof(entry)
    rows = []
    try:
        ok = kernel.Process32FirstW(ctypes.c_void_p(handle), ctypes.byref(entry))
        while ok:
            rows.append(dict(pid=entry.pid, name=entry.name))
            ok = kernel.Process32NextW(ctypes.c_void_p(handle), ctypes.byref(entry))
        if ctypes.get_last_error() != 18:  # ERROR_NO_MORE_FILES
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))
    return sorted(rows, key=lambda row: row['pid'])


def window(report, first=41, last=50):
    rows = [r for r in report['curve'] if first <= r['turn'] <= last]
    if [r['turn'] for r in rows] != list(range(first, last + 1)):
        raise ValueError('incomplete performance window')
    fields = ('engine_s', 'state_hash_s', 'projection_s', 'snapshot_io_s', 'python_hash_s',
              'simulation_s', 'boundary_s', 'turn_wall_s', 'process_cpu_delta_s')
    return dict(turns=[first, last], per_turn=rows,
                mean_s={k: statistics.mean(r[k] for r in rows) for k in fields if all(k in r for r in rows)},
                journals={k: {field: statistics.mean(r['journals'][k][field] for r in rows)
                              for field in ('seconds', 'calls')}
                          for k in rows[0].get('journals', {})},
                machine_cpu_percent=[min(r['machine_cpu_percent'] for r in rows),
                                     max(r['machine_cpu_percent'] for r in rows)])


def compare(left, right):
    a, b = left['semantic_paths'], right['semantic_paths']
    checkpoints = sorted(set(a) & set(b), key=int)
    if not checkpoints:
        raise ValueError('no common semantic checkpoints')
    differences = [{'turn': int(t), 'path': p, 'left': a[t].get(p), 'right': b[t].get(p)}
                   for t in checkpoints for p in set(a[t]) | set(b[t]) if a[t].get(p) != b[t].get(p)]
    return dict(status='FAIL' if differences else 'PASS', checkpoints=list(map(int, checkpoints)),
                differences=differences, left_only=sorted(set(a)-set(b), key=int),
                right_only=sorted(set(b)-set(a), key=int))
