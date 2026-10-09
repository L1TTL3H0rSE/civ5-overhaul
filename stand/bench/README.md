# B1 interactive episodes (R3)

The existing deterministic B1 agent now uses `civ5-runtime session --interactive` with
`--observe-players 0,1 --observation-version 2`. The caller submits one command only after the
previous acknowledged observation has passed Rust's guards and the stand's separate fog audit.
The host/DLL run on the same guarded x86 path; no direct Python-to-host transport is used.

H1 reuses `Transport`, `dispatch`, `wire_command` and the journal format from `run_episode.py`.
The shared schema also describes existing attack/promote actions; B1's decision rules are unchanged.
`stand/play/check_scripted.py` supplies an explicit x64 profile to this runner for the ten-turn
reference, then compares the human client's scripted stdin journal byte for byte. The human client
checks only the Rust player reply/sidecar; the bench retains its separate full-state audit.

```
python -m unittest stand.bench.test_bench stand.test_choices -v
python stand/bench/run_episode.py r3-1 --turns 30 --commands-per-turn 12
python stand/bench/run_episode.py r3-2 --turns 30 --commands-per-turn 12
```

An existing output directory is refused. `stand.run.prepare_run` supplies the same private
SQLite/fixture copies and provenance as fixed scenarios. Only the input hashes, seed and greeting
setup of `tiny_map_policy_completion_plot_init.json` are reused; its action list is not executed.
Private plot-init DLL: `C:/Dev/_Personal/_Mods/civ5-vp-runtime/clang-output/Release/CvGameCore_Expansion2.dll`.
Before every engine start the controller waits for `CivilizationV*.exe`, `civ5host.exe` and
`civ5-runtime.exe` to disappear; `civ5host64.exe` is allowed. It never launches or stops the game.

The agent receives exactly the full valid player observation and constant command schemas on
stdin. The owner clarification in mandate section 8 permits met contacts and visible foreign
entities, including their IDs and coordinates. Every nested object has an exact key/type allowlist
checked before the agent process starts. The process uses an empty temporary directory, isolated
Python imports and a minimal environment; no debug/DB/audit paths or contents are sent. This is
a data-delivery boundary, not a sandbox for malicious Python. Only the controller's verifier reads
debug snapshots/audits and the promotion metadata used by the existing fog audit.

The B1 rules remain: found with the first observed Settler, explore currently visible adjacent
land using the same frontier/coordinate ranking, skip when there is no candidate, end turn only
with no unresolved mandatory choice. V2 supplies actual legal research/building/unit/branch choices:
choose the lexicographically first research or building, fall back to a legal unit if no building
is available, and open the first legal branch when policy is mandatory. A required decision with
no supported action ends `stuck`; no choice comes from DB rows, fixtures or debug snapshots.
Individual policy/project/process options can be reported by v2 but their actions remain outside
the existing bounded runtime. Any host refusal ends the episode; no retry or replacement action.
The interactive transport itself supports continuing after a verified host refusal.

`environment.json` records exact inputs, sources, binary hashes and N/K. Each `steps.jsonl` row
records the complete observation file/hash, actual agent input hash, response, submitted command,
structured host disposition, and next observation file/hash. Full agent input bytes are retained
in `agent-inputs/`. Measured timings live separately in `latency.jsonl` so repeated step journals
can be byte-compared. `result.json` records turns, commands, refusals by actual protocol reason,
terminal engine state, explicit episode end reason, session teardown and observation audit status.
The end reason `turn_limit` is a controller limit, not an engine victory. `can_issue_commands=false`
alone never means defeat. A runtime guard failure is an error, not a completed episode.

The initial B1 blocked evidence remains in `stand/evidence/b1-bench.json`; R3 results belong in
`stand/evidence/r3-interactive.json`. No scenario pins or host fixtures are rewritten.
