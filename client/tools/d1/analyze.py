"""D1: least-squares fit of shared commit against runSW section handles over sampler.py output.
Usage: analyze.py samples.jsonl [quiet-only]"""
import json, sys

rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
if len(sys.argv) > 2:
    rows = [r for r in rows if not r["ours"]]
xs = [next((c for n, _, c in r["top_sec"] if n == "runSW.exe"), 0) for r in rows]
ys = [r["shared_commit"] for r in rows]
gs = [r["gap_tracker_style"] for r in rows]
n = len(xs)
mx, my = sum(xs) / n, sum(ys) / n
sxx = sum((x - mx) ** 2 for x in xs)
k = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
res = [y - my - k * (x - mx) for x, y in zip(xs, ys)]
import datetime as dt
t = [dt.datetime.fromisoformat(r["t"]) for r in rows]
span_h = (t[-1] - t[0]).total_seconds() / 3600
print(json.dumps({"samples": n, "span_h": round(span_h, 2), "runsw_first": xs[0], "runsw_last": xs[-1],
                  "runsw_per_h": round((xs[-1] - xs[0]) / span_h) if span_h else None,
                  "shared_first": ys[0], "shared_last": ys[-1], "gap_first": gs[0], "gap_last": gs[-1],
                  "slope_kb_per_runsw_handle": round(k * 1024, 1), "fit_residual_sd_mb": round((sum(e * e for e in res) / n) ** 0.5, 1),
                  "mean_shared_per_runsw_handle_kb": round(ys[-1] * 1024 / xs[-1], 1),
                  "residual_first_last": [rows[0]["residual"], rows[-1]["residual"]]}))
