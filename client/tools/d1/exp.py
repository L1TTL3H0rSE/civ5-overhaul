"""D1 differential experiment runner.
Usage: exp.py NAME OUT_DIR REPEATS -- CMD ...
Per repeat: wait until no foreign client/host/compiler process is alive, memory gate (decisions 113/118,
native start 4096 MB), 60 s settled baseline, run CMD (sampled every 2 s for peak), 60 s settled after.
Records commit / shared commit / tracker-style gap / runSW section handles; the runSW drift is removed with
the measured Toolhelp snapshot size (SNAP_KB, see toolhelp_probe.py)."""
import json, os, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commit_snapshot as cs
import sampler

FOREIGN = sampler.OURS
SNAP_KB = float(os.environ.get("D1_SNAP_KB", "248"))
ROOT = os.environ.get("D1_CWD") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))  # worktree: client/spec is read relative
SETTLE = int(os.environ.get("D1_SETTLE", "60"))


def gate(minimum=4096):
    p = cs.perf()
    free = p["commit_limit"] - p["committed"]
    z = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-CimInstance Win32_PageFileUsage | ? Name -like 'Z:*').AllocatedBaseSize"],
                       capture_output=True, text=True).stdout.strip()
    growth = 49152 - int(z or 49152)
    ok = free >= minimum or (free + growth >= minimum and p["available"] >= 4096)
    return {"free_commit": free, "z_growth": growth, "free_plus_growth": free + growth, "available": p["available"], "admit": ok}


def foreign_alive(mine=()):
    return sorted(f'{x["name"]}:{x["pid"]}' for x in cs.processes() if x["name"] in FOREIGN and x["pid"] not in mine)


def window(seconds, step=5):
    rows = []
    t0 = time.time()
    while True:
        rows.append(sampler.line())
        if time.time() - t0 >= seconds:
            return rows
        time.sleep(step)


def runsw(rec):
    return next((c for n, _, c in rec["top_sec"] if n == "runSW.exe"), 0)


def summary(rows):
    last = rows[-3:]
    avg = lambda k: sum(r[k] for r in last) / len(last)
    return {"t": rows[-1]["t"], "committed": avg("committed"), "shared": avg("shared_commit"),
            "gap": avg("gap_tracker_style"), "residual": avg("residual"), "runsw": sum(runsw(r) for r in last) / len(last),
            "proc_private_sum": avg("proc_private_sum")}


def main():
    name, out, reps = sys.argv[1], sys.argv[2], int(sys.argv[3])
    cmd = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(out, exist_ok=True)
    log = os.path.join(out, f"{name}.jsonl")
    for i in range(reps):
        waited = 0
        while True:
            f = foreign_alive()
            g = gate()
            if not f and g["admit"]:
                break
            if waited % 300 == 0:
                print(f"{name}#{i} WAIT foreign={f} gate={g}", flush=True)
            time.sleep(15); waited += 15
        before = window(SETTLE)
        g = gate()
        peak = {"committed": 0, "shared": 0}
        stop = threading.Event()

        def watch():
            while not stop.is_set():
                p = cs.perf()
                peak["committed"] = max(peak["committed"], p["committed"])
                peak["shared"] = max(peak["shared"], p["shared_commit"])
                stop.wait(2)
        th = threading.Thread(target=watch); th.start()
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", cwd=ROOT)
        dur = time.time() - t0
        stop.set(); th.join()
        foreign_during = foreign_alive()
        after = window(SETTLE)
        b, a = summary(before), summary(after)
        d_runsw = a["runsw"] - b["runsw"]
        rec = {"name": name, "rep": i, "cmd": cmd, "exit": r.returncode, "seconds": round(dur, 1), "gate": g,
               "waited_s": waited, "foreign_after_run": foreign_during, "before": b, "after": a, "peak": peak,
               "peak_commit_over_before": round(peak["committed"] - b["committed"]),
               "d_committed": round(a["committed"] - b["committed"]), "d_gap": round(a["gap"] - b["gap"]),
               "d_shared": round(a["shared"] - b["shared"]), "d_runsw_handles": round(d_runsw),
               "d_shared_minus_runsw": round(a["shared"] - b["shared"] - d_runsw * SNAP_KB / 1024),
               "d_residual": round(a["residual"] - b["residual"]),
               "stdout_tail": (r.stdout + r.stderr)[-600:]}
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(json.dumps({k: rec[k] for k in ("name", "rep", "exit", "seconds", "peak_commit_over_before", "d_committed",
                                              "d_gap", "d_shared", "d_runsw_handles", "d_shared_minus_runsw", "d_residual",
                                              "foreign_after_run")}), flush=True)


if __name__ == "__main__":
    main()
