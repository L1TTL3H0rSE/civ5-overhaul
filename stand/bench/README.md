# B1: partial, blocked by the existing boundary

This is a boundary qualification and a tested deterministic decision function. It is **not** a
completed interactive episode driver. No 30-turn agent game has been played.

```
python -m unittest stand.bench.test_bench -v
python stand/bench/run_episode.py b1-1 --turns 30 --commands-per-turn 12
python stand/bench/run_episode.py b1-2 --turns 30 --commands-per-turn 12
```

The episode command exits **2**, writes an explicit `stuck`/`error`, and refuses an existing output
directory. It reuses `stand.run` preparation, pin checks, private SQLite/fixture copies, Rust session
ownership, protocol/observation audits and comparisons. A checkpoint-only bootstrap follows the
existing fixed-experiment contract's three repetitions. These are transport checks, not agent turns.
No scenario, scenario pin or host fixture is changed. `process-gate.jsonl` records tasklist checks
before every x86 run; the process waits for Civilization V and other x86 engines/Rust sessions.
An independently running x64 host is allowed. A named mutex serializes B1 invocations.

`agent.py` accepts only observation **content** and a constant list of command schemas on stdin.
The caller checks every nested object's exact keys/types before starting the agent in an empty
temporary working directory, with no observation/debug paths or project environment passed to it.
`-I` excludes Python environment/user-site imports. This is a data-delivery boundary, not an OS
sandbox against malicious Python. The existing stand independently audits the real observation
against debug data; only that verifier sees snapshots/audits. A schema alone cannot establish that
an entity labelled `own` really belongs to the player.

Current rules: found with the lowest observed settler ID before the first city; choose the
lexicographically first observed, unowned, affordable branch when policy blocks; explore visible
adjacent land at the edge of revealed territory, then coordinates; explicitly skip a unit with no
candidate; end turn only with no outstanding mandatory choice. No DB catalog or fixture action
list supplies decisions. Research and production options are **absent** in player_v1, so an idle
choice stops the agent instead of guessing a symbol. N/K and the mandatory-choice checks belong
to the controller. **Any host refusal ends the episode**: no retry, random fallback or auto-action.
These limits/refusal rules are unit-tested; the current transport cannot exercise them in a live loop.

The task's literal prohibition on foreign IDs is stricter than player_v1, which permits met
contacts and visible foreign entities. Pending clarification, the input guard blocks even these
permitted foreign identities rather than silently stripping or forwarding them. The actual initial
tiny_map observation already contains the barbarian contact (player/team 63). This is an input
contract conflict, not evidence that the observation leaked hidden units or coordinates.

Artifacts: `environment.json` records host/DLL/DB/localization/fixture/Rust/source hashes, seed,
protocol, player and limits; `sessions/` preserves raw host/Rust/stand evidence; `steps.jsonl`
records observation path/hash, actual agent response (null if not invoked), actual dispatched
command (null if none), and host disposition. Real timings are in `latency.jsonl`, referenced by
step; timings and absolute environment paths are not part of the deterministic step journal.
`result.json` distinguishes decisions from dispatched commands and counts actual host refusals.
A blocked-step journal matching twice proves only reproducible blockage, not gameplay acceptance.

## Requests to track R

* **R-B1-01 — external incremental Rust input.** `runtime/src/main.rs:1454,1470,1493,1503`
  requires `--actions`, reads it completely before spawning the host, then calls `drive` with a
  slice. `drive` iterates that slice (1184) and closes (1400); Python cannot submit a freshly chosen
  next action. Stdio in the current contract is **Rust ↔ host**. Add an explicitly versioned
  caller ↔ Rust observe/act/close interface while retaining process ownership, deadlines,
  observation resolution and state/effect validation. A valid refusal should be reportable without
  destroying the session. Current `response(..., "ok", ...)` makes a host rejection fatal.
  No direct-host client, prefix replay, file mutation or Rust patch is implemented in B1.
* **R-B1-02 — visible legal choices.** `runtime/src/observation.rs:45-75` exposes current research,
  known technologies, current production and built buildings, not available research/production.
  Branches expose opener/unlocked state but not all prerequisites or individual policy adoption.
  Supply explicit required-choice status and legal candidate symbols per viewer/city; never ask the
  bench to read a DB/snapshot or encode the fixture's known selections as an availability oracle.
* **R-B1-03 — terminal status.** `viewer.can_issue_commands` alone cannot distinguish defeat from
  an inactive human. Supply an explicit terminal/defeat reason. B1 does not infer defeat from a
  missing city, empty roster or false capability. Existing general-play progress/health guard
  limitations remain documented in HANDOFF; none was bypassed or newly exercised here.

Owner contract clarification, separate from R implementation: whether full valid player_v1
including visible/met foreign identities is allowed, or a new narrower observation must be supplied.
