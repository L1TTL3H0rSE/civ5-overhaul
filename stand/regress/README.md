# RG1: standing regression runner

`runner.py` runs a probe's regression queue one row at a time in a detached process that outlives Claude sessions and
their 2-hour background commands. Restarting it continues from where it stopped. The lead starts it once per bundle.

It does not copy the probe's code. The queue, the order and how each row runs come from that probe's own
`regressions.py` (for example `host/cl26_probe/regressions.py`, the cl8 ledger contract). On the first start the runner
calls it once with `--only __rg1_queue__`, which runs no row and only writes the ordered matrix. After that it calls it
once per row with `--only <row>`. The one dependent pair (`cl5-canonical` → `cl5-fresh-reload`) runs as one batch.

## Start

```
python stand/regress/runner.py start --data E:\civ5-<tag>-<date>\regress ^
  --root C:\Dev\_Personal\_Mods\civ5-cl27 --bundle E:\...\cl27 ^
  --env CIV5_CL27_BUNDLE=E:\...\cl27 ^
  --gate-logs C:\Dev\_Personal\_Mods\civ5-cl27\host\work\cl27\memory-gates.jsonl C:\Dev\_Personal\_Mods\civ5-cl27\host\work\cl27\engine-memory-gates.jsonl ^
  --command python host/cl27_probe/regressions.py --workers 1
```

- `--command` must come last. The runner appends `--out <batch> --deadline-utc <now + --row-hours> --only <rows> [--bundle]`.
- `--root` is the worktree the probe runs in, which is also its cwd. Every `host/clNN_probe/common.py` checks that it
  runs from its own worktree (`C:\Dev\_Personal\_Mods\civ5-clNN`), so pick the probe whose worktree exists.
- Use `--data` on E: (decision 99). It holds `config.json`, `ledger.json`, `runner.pid`, `runner.log`, `logs/`,
  `memory-gates.jsonl` and `pruned.jsonl`. Per-row probe batches go to `--batch-dir`, which defaults to
  `<root>/host/work/cl8`. Their names start with `--prefix` (default `rg1`) and become `<prefix>-NNN-<row>`.
- `start` launches the runner detached, the same way `tools/pipeline/launch_claude.py` does: `Win32_Process.Create`
  through pythonw, outside the session's job. It prints the pid. `run` runs the same loop in the foreground.
- On later starts only `--data` is needed: `runner.py start --data D`. The configuration and queue are reused, and
  restarting means continuing. A second runner on the same data refuses to start while the first one is alive.

## Window rule (decision 170 (c), CL30)

`<data>/UNTIL` holding an ISO UTC time (for example `2026-10-21T14:00:00+00:00`) is the end of the current slot window, e.g.
before a client run. While it exists a row (a dependent pair: both) is admitted only when its typical length fits before that
time; a longer row stays queued and the next one that fits runs; when none fits the runner waits as under PAUSE. Delete the
file (or move the time) to open the window again. Typical length: the row's last own duration in this ledger, else the
median of its durations in the `--history` files (earlier ledgers/evidence, fixed in `config.json` at the first start), else
the mean of this ledger's finished rows (none yet: admitted). Durations include the probe's own memory waits, so a history
taken while memory was short overestimates.

## Running on cl27 (CL30)

The standing runner started by CL30 (21 October; pid in `E:\civ5-cl30-20261021\regress\runner.pid`):

```
python stand/regress/runner.py start --data E:\civ5-cl30-20261021\regress --root C:\Dev\_Personal\_Mods\civ5-cl30 ^
  --bundle C:\Dev\_Personal\_Mods\civ5-cl30\host\out\cl27-base ^
  --env CIV5_CL30_BUNDLE=C:\Dev\_Personal\_Mods\civ5-cl30\host\out\cl27-base CIV5_CL30_DEADLINE=1893456000 ^
  --gate-logs ...\host\work\cl30\memory-gates.jsonl ...\host\work\cl30\engine-memory-gates.jsonl ^
  --history E:\civ5-moved\ledgers\cl22-final-ledger.json ...cl23... ...cl24... E:\civ5-moved\ledgers\cl27-batch1-ledger.json ^
  --command python host/cl30_probe/regressions.py --workers 1
```

- `host/cl30_probe/common.py` takes `CIV5_CL30_DEADLINE` (epoch seconds) instead of the session's five-hour deadline: the
  runner's batches outlive the session, and every probe's admission otherwise expires with it. Earlier probes
  (cl26/cl27) have no such override: a runner on them stops admitting rows at their session deadline.
- `host-out\cl27-base` is `E:\civ5-bundles\cl27` copied by hash (manifest `host\work\cl30\cl27-base-source-manifest.json`).
- Queue: all 159 rows but cl2 in CL27's order, the rows that passed in CL26 and CL27 last; trade-gift runs with
  `--evidence-at-decisions` (decision 170 (b)).
- Reconciliation (RG1 item 5) before the start: `unit-build_remove_forest` once directly through `regressions.py` and once
  through the runner (separate data `E:\civ5-cl30-20261021\regress-check`, every other row excluded): both PASS, inputs
  equal, 22 sha256 fields of the two `run.json` equal (binaries, input, harness, fixture, initial legal commands, gameplay
  journals, the three observation comparisons); the 6 that differ are journals carrying the run directory name
  (`calls.jsonl`, 10 bytes longer path), the memory-gate logs and a per-turn memory sample. Record:
  `stand/evidence/cl30-longgame-runner.json` (`rg1.reconcile`).
- This runner's PAUSE file is `C:\Dev\_Personal\_Mods\civ5-cl30\stand\regress\PAUSE`; it lives as long as the worktree
  does (the runner and its probe run from it).

## Each row

1. If `PAUSE` exists, wait (see below). If `<data>/STOP` exists, exit.
2. Disk check: if the runner's own usage (data directory plus its batch and target directories) plus `--reserve-gb`
   (2) reaches `--cap-gb` (40), the runner stops with a reason.
3. Wait at `host/memory_gate.py` with `--memory-mb` (4096) before the native start. The 1024 MB check inside the
   process is the engine's own. This wait is recorded as `memory_wait_seconds`.
4. Run the probe. The ledger is written before the start (row `running`, with the probe's pid and creation time) and
   again after the row. It records status, reason, error, `seconds`, `inner_memory_wait_seconds` (the probe's own gate
   waits in the row's time window, read from `--gate-logs` and `<target>/memory-gates.jsonl`), `core_seconds`, the
   receipt hash and the reports.
5. Keep only reports (decision 99). In runner-owned directories, files other than
   `.json/.jsonl/.log/.txt/.md/.csv` are deleted after the row. Each deleted file's path and sha256 is logged in `pruned.jsonl`.
6. If the probe's `binaries` differ from the queue's, the runner stops instead of mixing bundles.

## Interruptions

- If the runner was killed and the probe is still alive, the restarted runner waits for that process and records its
  result. It never starts a second native process for the row.
- If both were killed, the attempt is recorded as `Interrupted` and the row is queued again.
- A probe pre-entry that says "NOT RUN / Not admitted yet" is not counted as a result.
- The runner never kills anything. To stop it cleanly, create `<data>/STOP`; the running row finishes first.

## The native slot (PAUSE)

While the PAUSE file exists, the runner starts no new row. The row already running finishes. The path is fixed in
`config.json` at the first start: `CIV5_REGRESS_PAUSE` from the starting shell if set, otherwise
`stand/regress/PAUSE` next to `runner.py`. Look it up with `status.py`. Text for briefs:

> Regression runner: before your own native step, create `<PAUSE>` and wait until `status.py --data <D>` shows
> `running -`. The running row is not interrupted, which can take up to about an hour for trade rows. When you are
> done, delete `<PAUSE>`. Do not kill or restart the runner.

## Summary and evidence

```
python stand/regress/status.py --data D     # PASS/FAIL/NOT RUN, alive/PAUSE, current and last row, mean/max, queue estimate
python stand/regress/report.py --data D --tag cl27 --task CL27   # -> stand/evidence/cl27-regressions.json
```

The report uses the `regressions` shape of `cl26-regressions-techpanel.json`: `counts`,
`ledgers{name:{info,counts,binaries}}` and `rows{name,status,reason,ledger}`. Rows also carry seconds and memory waits.
The queue estimate is the remaining rows times their own last duration, or the mean of finished rows when a row has none.

## Tests

`python -m unittest stand/regress/test_runner.py` runs 7 tests on `fake_core.py`, a stand-in that follows the same
contract, sleeps and writes the results, with no native core. The tests cover the queue and ledger, pruning, the
dependent pair, STOP and restart, PAUSE, a runner killed while its core is alive (wait, no second process), a runner and
core both killed (rerun), refusing a second runner, and the UNTIL window (a row longer than the time left stays
queued, shorter ones run, the long one runs once the window is gone).
