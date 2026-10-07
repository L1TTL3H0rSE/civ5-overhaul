# Test stand for the headless host

Runs `host/out/civ5host.exe` (contract: `host/CONTRACT.md`) on private copies of its inputs and gives one verdict per
run, read from the host's `result.json` and exit code, never from its stdout.

## Local inputs (not in git)

- `host/work/modded.db` and `host/work/localization.db`: start the game, enable the mods, press **Mods -> Next**
  (the game builds its databases), quit the game, then copy from `Documents\My Games\Sid Meier's Civilization 5\cache\`:
  `Civ5DebugDatabase.db` -> `modded.db`, `Localization-Merged.db` -> `localization.db`. Copy only while the game is
  closed; the stand refuses a database with a `-wal` / `-journal` file next to it.
- The DLL: `Documents\My Games\Sid Meier's Civilization 5\MODS\(1) Community Patch\CvGameCore_Expansion2.dll` (default).
- The host: `python host/build.py` (env `CIV5_VP_SRC`, `CIV5_TOOLCHAIN` in a worktree).
- Saves for `load`: any `.Civ5Save`; the stand copies it into the run. Never commit saves.

## Run

    python stand/run.py --scenario init
    python stand/run.py --scenario load --save <file.Civ5Save>
    python stand/run.py --scenario new --map <script.lua> --turns 1 --repeat 3

Other options: `--timeout S` (default 120; on timeout the runner kills the process tree it started, by PID),
`--command move|none`, `--inject assert|unsupported|hang|crash`, `--db-source`, `--text-source`, `--dll`, `--host`,
`--runs-dir`. Exit code: 0 when every run is PASS (and with `--repeat`, every `snap_*.json` equals run 1's;
the first differing path is printed), 1 otherwise, 2 when the stand refused to start.

Compare snapshots by hand: `python stand/snapdiff.py a.json b.json [...]`.

## Artifacts

`stand/runs/<UTC yyyymmdd-HHMMSS>-<scenario>-<n>/` (git-ignored), also the host's working directory:
`manifest.json` (git HEAD and dirty flag, build defines, sha256/size/mtime of host, DLL, databases, save, map, the
exact command line, timeout), `host.log` (stdout+stderr), `result.json`, `verdict.json`, `snap_*.json`, the database
copies, the DLL's logs, `asserts.log`, `crashlogs/` (minidumps).

## Verdicts

| Verdict | Meaning |
|---|---|
| PASS | exit 0, status pass, every stage the scenario needs passed, all others skipped |
| FAIL | exit 2 (or 4: DLL not loadable), status fail, a stage failed with an error: the host rejected the scenario cleanly |
| CRASH | the process died (exit not 0/2/3/4, e.g. 0xC0000005, or 0xC000001D = the DLL's assert trap); the line names the stage it died in |
| TIMEOUT | killed by the runner after `--timeout`; the line names the stage that was running |
| USAGE | exit 3: bad command line or a missing input, no stage ran |
| INCONSISTENT | result.json and exit code disagree (pass with exit 2, failed stage under status pass, required stage missing, result.json missing after a normal exit, ...): a host bug |

Required stages: `init` = init, teardown; `load`/`new` = init, load|create, validate, snapshot, teardown, plus
command (unless `--command none`) and turn when `--turns` > 0. A run with `--inject` is marked
`[injected fault: X]` and is never a PASS.

## Tests

    python -m unittest stand.test_stand -v

`[FAKE HOST]` / `[runner only]` tests check the stand itself against `stand/fake_host.py` (no VP code runs).
`[REAL ENGINE]` tests run the real host and DLL; they are skipped with the reason when the host or an input is
missing. `CIV5_FIXTURE_SAVE=<file.Civ5Save>` adds the truncated-save test, `CIV5_FIXTURE_MAP` sets the map for `new`.
