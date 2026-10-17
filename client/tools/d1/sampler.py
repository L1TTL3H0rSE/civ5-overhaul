"""D1 sampler: one JSON line per interval -> out file. Usage: sampler.py OUT.jsonl [interval_s] [count]
Fields (MB): committed, shared_commit, proc_private_sum, pools, residual, section handles total and per top holder,
memory-gate numbers, our live processes (client/civ5host64/compilers)."""
import json, sys, time, collections, ctypes
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import commit_snapshot as cs

OURS = {"client.exe", "civ5host64.exe", "clang.exe", "clang++.exe", "clang-cl.exe", "lld-link.exe", "ld.lld.exe",
        "cl.exe", "link.exe", "ninja.exe", "cmake.exe", "msbuild.exe", "renderdoccmd.exe", "qrenderdoc.exe",
        "CivilizationV_DX11.exe"}
TI = None


def line():
    global TI
    p = cs.perf()
    procs = cs.processes()
    priv = sum(x["pagefile_mb"] for x in procs)
    hs = cs.handles()
    if TI is None:
        TI = cs.section_type_index()
    names = {x["pid"]: x["name"] for x in procs}
    sec = collections.Counter(h[1] for h in hs if h[4] == TI)
    pools = p["paged_pool"] + p["nonpaged_pool"]
    return {
        "t": time.strftime("%Y-%m-%dT%H:%M:%S"), "committed": p["committed"], "limit": p["commit_limit"],
        "free_commit": p["commit_limit"] - p["committed"], "available": p["available"],
        "shared_commit": p["shared_commit"], "proc_private_sum": round(priv), "pools": pools,
        "mdl": p["mdl_pages_allocated"],
        "gap_tracker_style": round(p["committed"] - priv - pools),
        "residual": round(p["committed"] - priv - pools - p["shared_commit"] - p["mdl_pages_allocated"]
                          - p["pfn_db_commit"] - p["system_page_table_commit"]),
        "section_handles": sum(sec.values()),
        "top_sec": [[names.get(pid, "?"), pid, c] for pid, c in sec.most_common(4)],
        "ours": sorted(x["name"] for x in procs if x["name"] in OURS),
    }


if __name__ == "__main__":
    out = sys.argv[1]
    iv = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
    for i in range(n):
        rec = line()
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if n < 50:
            print(json.dumps(rec, ensure_ascii=False))
        if i + 1 < n:
            time.sleep(iv)
