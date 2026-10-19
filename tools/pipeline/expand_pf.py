"""expand_pf.py [target_extra_mb] -> commit (never touch) memory in 512 MB chunks until the system grows the Z: pagefile
by target_extra_mb (default 10240), then release everything. Pages are never written, so no physical memory is used."""
import ctypes, sys, time
from ctypes import wintypes
k = ctypes.windll.kernel32
k.VirtualAlloc.restype = ctypes.c_void_p
k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
k.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD]
class PI(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in
        'CommitTotal CommitLimit CommitPeak PhysicalTotal PhysicalAvailable SystemCache KernelTotal KernelPaged KernelNonpaged PageSize'.split()] + \
        [('HandleCount', wintypes.DWORD), ('ProcessCount', wintypes.DWORD), ('ThreadCount', wintypes.DWORD)]
def perf():
    p = PI(); p.cb = ctypes.sizeof(p); ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(p), p.cb)
    return p.CommitTotal * p.PageSize >> 20, p.CommitLimit * p.PageSize >> 20
extra = int(sys.argv[1]) if len(sys.argv) > 1 else 10240
c0, l0 = perf(); print('start committed', c0, 'limit', l0, 'free', l0 - c0)
target = l0 + extra; blocks = []; chunk = 512 << 20
while perf()[1] < target and len(blocks) * 512 < 20480:
    p = k.VirtualAlloc(None, chunk, 0x3000, 4)
    if not p: print('VirtualAlloc failed, err', k.GetLastError()); break
    blocks.append(p); c, l = perf(); print(f'+{len(blocks)*512} MB committed {c} limit {l} free {l-c}'); time.sleep(0.3)
for p in blocks: k.VirtualFree(p, 0, 0x8000)
time.sleep(1); c, l = perf(); print('end committed', c, 'limit', l, 'free', l - c)
