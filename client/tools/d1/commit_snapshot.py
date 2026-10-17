"""D1: decompose system commit charge without elevation.

Prints one JSON object (MB unless noted). Sources: NtQuerySystemInformation
SystemPerformanceInformation (2), SystemProcessInformation (5),
SystemExtendedHandleInformation (64); psapi GetPerformanceInfo.
--sections additionally duplicates Section handles from processes we may open
(same user) and sums pagefile-backed section sizes per holder (read-only:
NtQuerySection on our duplicate, then CloseHandle).
"""
import ctypes, ctypes.wintypes as w, json, struct, sys, time, collections

nt = ctypes.WinDLL("ntdll")
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi")
nt.NtQuerySystemInformation.argtypes = [w.ULONG, ctypes.c_void_p, w.ULONG, ctypes.POINTER(w.ULONG)]
nt.NtQuerySystemInformation.restype = ctypes.c_long
nt.NtQuerySection.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
nt.NtQuerySection.restype = ctypes.c_long
k32.OpenProcess.restype = w.HANDLE
k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k32.DuplicateHandle.argtypes = [w.HANDLE, w.HANDLE, w.HANDLE, ctypes.POINTER(w.HANDLE), w.DWORD, w.BOOL, w.DWORD]
k32.CloseHandle.argtypes = [w.HANDLE]
k32.GetCurrentProcess.restype = w.HANDLE
k32.CreateFileMappingW.restype = w.HANDLE
k32.CreateFileMappingW.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, w.DWORD, w.DWORD, w.LPCWSTR]
PAGE = 4096
MB = 1 << 20


def nqsi(cls, size=1 << 16):
    while True:
        buf = ctypes.create_string_buffer(size)
        ret = w.ULONG()
        st = nt.NtQuerySystemInformation(cls, buf, size, ctypes.byref(ret))
        if st == 0:
            return buf, ret.value
        if st & 0xFFFFFFFF in (0xC0000004, 0x80000005, 0xC0000023):  # length mismatch / overflow / too small
            size = max(size * 2, ret.value + (1 << 16))
            continue
        raise OSError("NtQuerySystemInformation(%d) status 0x%08X" % (cls, st & 0xFFFFFFFF))


def perf():
    buf, n = nqsi(2, 4096)
    b = buf.raw[:n]
    u = lambda off: struct.unpack_from("<I", b, off)[0]
    q = lambda off: struct.unpack_from("<Q", b, off)[0] if off + 8 <= n else None
    pg = lambda v: None if v is None else round(v * PAGE / MB)
    # offsets: 4 LARGE_INTEGER (32) then ULONGs; 70 ULONGs end at 312; ULONGLONG tail (phnt)
    return {
        "perf_len": n,
        "available": pg(u(44)), "committed": pg(u(48)), "commit_limit": pg(u(52)), "peak_commit": pg(u(56)),
        "paged_pool": pg(u(32 + 4 * 20)), "nonpaged_pool": pg(u(32 + 4 * 21)),
        "free_system_ptes": u(32 + 4 * 26),
        "resident_system_code": pg(u(32 + 4 * 27)), "total_system_driver": pg(u(32 + 4 * 28)),
        "total_system_code": pg(u(32 + 4 * 29)),
        "resident_paged_pool": pg(u(32 + 4 * 34)), "resident_system_driver": pg(u(32 + 4 * 35)),
        "resident_available": pg(q(328)), "shared_commit": pg(q(336)),
        "mdl_pages_allocated": pg(q(344)), "pfn_db_commit": pg(q(352)),
        "system_page_table_commit": pg(q(360)), "contiguous_pages": pg(q(368)),
    }


class PERFINFO(ctypes.Structure):
    _fields_ = [("cb", w.DWORD)] + [(f, ctypes.c_size_t) for f in (
        "CommitTotal", "CommitLimit", "CommitPeak", "PhysicalTotal", "PhysicalAvailable", "SystemCache",
        "KernelTotal", "KernelPaged", "KernelNonpaged", "PageSize")] + [
        ("HandleCount", w.DWORD), ("ProcessCount", w.DWORD), ("ThreadCount", w.DWORD)]


def perfinfo():
    p = PERFINFO(); p.cb = ctypes.sizeof(p)
    psapi.GetPerformanceInfo(ctypes.byref(p), p.cb)
    s = p.PageSize
    return {"commit": round(p.CommitTotal * s / MB), "kernel_paged": round(p.KernelPaged * s / MB),
            "kernel_nonpaged": round(p.KernelNonpaged * s / MB), "system_cache": round(p.SystemCache * s / MB),
            "handles": p.HandleCount, "processes": p.ProcessCount, "threads": p.ThreadCount}


def processes():
    buf, n = nqsi(5, 1 << 20)
    b = buf.raw
    base = ctypes.addressof(buf)
    off, out = 0, []
    while True:
        nxt, nthreads = struct.unpack_from("<II", b, off)
        ln, _, _, ptr = struct.unpack_from("<HHIQ", b, off + 56)
        name = ctypes.wstring_at(ptr, ln // 2) if ptr else "Idle"
        pid, ppid = struct.unpack_from("<QQ", b, off + 80)
        hc, sess = struct.unpack_from("<II", b, off + 96)
        vsize = struct.unpack_from("<Q", b, off + 120)[0]
        ws = struct.unpack_from("<Q", b, off + 144)[0]
        qpp, _, qnp = struct.unpack_from("<QQQ", b, off + 160)
        pf = struct.unpack_from("<Q", b, off + 184)[0]
        priv = struct.unpack_from("<Q", b, off + 200)[0]
        out.append({"pid": pid, "ppid": ppid, "name": name, "threads": nthreads, "handles": hc, "session": sess,
                    "vsize_mb": vsize / MB, "ws_mb": ws / MB, "pagefile_mb": pf / MB, "private_mb": priv / MB,
                    "qpaged_kb": qpp / 1024, "qnonpaged_kb": qnp / 1024})
        if not nxt:
            return out
        off += nxt


def handles():
    buf, n = nqsi(64, 1 << 24)
    cnt = struct.unpack_from("<Q", buf.raw, 0)[0]
    raw = buf.raw[16:16 + cnt * 40]
    return [(obj, pid, hv, acc, ti) for obj, pid, hv, acc, _, ti, _, _ in struct.iter_unpack("<QQQIHHII", raw)]


def section_type_index():
    h = k32.CreateFileMappingW(w.HANDLE(-1), None, 0x04, 0, PAGE, None)
    me = k32.GetCurrentProcessId()
    hs2 = handles()
    k32.CloseHandle(h)
    for _, pid, hv, _, ti in hs2:
        if pid == me and hv == h:
            return ti
    return None


def sections(hs, ti, procs):
    """Sum pagefile-backed section MaximumSize per holder pid (dedup by object addr if visible)."""
    class SBI(ctypes.Structure):
        _fields_ = [("Base", ctypes.c_void_p), ("Attr", w.ULONG), ("Size", ctypes.c_longlong)]
    names = {p["pid"]: p["name"] for p in procs}
    me = k32.GetCurrentProcess()
    per, seen, opened, denied = collections.defaultdict(lambda: [0, 0, 0]), {}, {}, set()
    for obj, pid, hv, acc, t in hs:
        if t != ti:
            continue
        ph = opened.get(pid)
        if ph is None and pid not in denied:
            ph = k32.OpenProcess(0x0040, False, pid)  # PROCESS_DUP_HANDLE
            if ph: opened[pid] = ph
            else: denied.add(pid)
        if not ph:
            per[pid][2] += 1
            continue
        d = w.HANDLE()
        if not k32.DuplicateHandle(ph, w.HANDLE(hv), me, ctypes.byref(d), 0x0001, False, 0):  # SECTION_QUERY
            per[pid][2] += 1
            continue
        sbi = SBI()
        st = nt.NtQuerySection(d, 0, ctypes.byref(sbi), ctypes.sizeof(sbi), None)
        k32.CloseHandle(d)
        if st != 0 or sbi.Attr & (0x800000 | 0x1000000):  # SEC_FILE / SEC_IMAGE
            continue
        if sbi.Attr & 0x4000000:  # SEC_RESERVE: charged only per committed view page, not here
            continue
        if obj and obj in seen:
            continue
        seen[obj or (pid, hv)] = 1
        per[pid][0] += sbi.Size
        per[pid][1] += 1
    for ph in opened.values():
        k32.CloseHandle(ph)
    rows = sorted(((v[0] / MB, v[1], v[2], pid, names.get(pid, "?")) for pid, v in per.items()), reverse=True)
    return {"pagefile_sec_commit_mb_total": round(sum(r[0] for r in rows)),
            "object_addresses_visible": any(o for o, *_ in hs[:1000]),
            "top": [{"mb": round(r[0], 1), "count": r[1], "unqueryable": r[2], "pid": r[3], "name": r[4]} for r in rows[:25]],
            "denied_pids": len(denied)}


def snapshot(with_sections=False, top=15):
    t = time.strftime("%Y-%m-%dT%H:%M:%S")
    p = perf()
    pi = perfinfo()
    procs = processes()
    priv = sum(x["pagefile_mb"] for x in procs)
    s = {"t": t, "perf": p, "psapi": pi, "proc_private_sum": round(priv),
         "proc_count": len(procs), "handle_total": sum(x["handles"] for x in procs)}
    known = priv + p["paged_pool"] + p["nonpaged_pool"]
    s["gap_tracker_style"] = round(p["committed"] - known)
    extra = [p.get(k) for k in ("shared_commit", "mdl_pages_allocated", "pfn_db_commit", "system_page_table_commit", "contiguous_pages")]
    s["residual_after_extras"] = round(p["committed"] - known - sum(x or 0 for x in extra))
    s["top_private"] = [{"pid": x["pid"], "name": x["name"], "mb": round(x["pagefile_mb"]), "handles": x["handles"]}
                        for x in sorted(procs, key=lambda x: -x["pagefile_mb"])[:top]]
    s["top_handles"] = [{"pid": x["pid"], "name": x["name"], "handles": x["handles"]}
                        for x in sorted(procs, key=lambda x: -x["handles"])[:top]]
    try:
        hs = handles()
        ti = section_type_index()
        bytype = collections.Counter(h[4] for h in hs)
        s["handles_enum"] = len(hs)
        s["section_type_index"] = ti
        s["section_handles"] = bytype.get(ti, 0)
        persec = collections.Counter(h[1] for h in hs if h[4] == ti)
        names = {x["pid"]: x["name"] for x in procs}
        s["top_section_holders"] = [{"pid": pid, "name": names.get(pid, "?"), "sections": c} for pid, c in persec.most_common(top)]
        if with_sections:
            s["sections"] = sections(hs, ti, procs)
    except OSError as e:
        s["handles_error"] = str(e)
    return s


if __name__ == "__main__":
    print(json.dumps(snapshot("--sections" in sys.argv), ensure_ascii=False))
