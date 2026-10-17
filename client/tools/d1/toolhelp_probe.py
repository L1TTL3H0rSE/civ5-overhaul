"""D1: mechanism probe. CreateToolhelp32Snapshot returns a handle to a pagefile-backed Section whose
commit stays charged until the handle closes. Measures the section size and the system shared-commit
delta for N snapshots held at once, then closes them all and measures again.
Usage: toolhelp_probe.py [N=20] [flags=0x2 (TH32CS_SNAPPROCESS)]"""
import ctypes, ctypes.wintypes as w, json, sys, time
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import commit_snapshot as cs

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateToolhelp32Snapshot.restype = w.HANDLE
k32.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
k32.CloseHandle.argtypes = [w.HANDLE]
n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
flags = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x2


class SBI(ctypes.Structure):
    _fields_ = [("Base", ctypes.c_void_p), ("Attr", w.ULONG), ("Size", ctypes.c_longlong)]


def shared():
    return cs.perf()["shared_commit"]


s0 = shared()
hs = [k32.CreateToolhelp32Snapshot(flags, 0) for _ in range(n)]
sbi = SBI()
st = cs.nt.NtQuerySection(hs[0], 0, ctypes.byref(sbi), ctypes.sizeof(sbi), None)
me = k32.GetCurrentProcessId()
ti = cs.section_type_index()
types = {h[4] for h in cs.handles() if h[1] == me and h[2] == hs[0]}
s1 = shared()
for h in hs:
    k32.CloseHandle(h)
time.sleep(1)
s2 = shared()
print(json.dumps({"n": n, "flags": hex(flags), "handle_type_index": sorted(types), "section_type_index": ti,
                  "query_status": hex(st & 0xFFFFFFFF), "section_kb": sbi.Size / 1024, "attr": hex(sbi.Attr),
                  "shared_before": s0, "shared_held": s1, "shared_after_close": s2,
                  "per_snapshot_mb_from_delta": round((s1 - s0) / n, 3), "processes": len(cs.processes())}))
