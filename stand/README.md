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

## Fixed experiments (P1.5)

    python stand/run.py --experiment stand/scenarios/tiny_map_move_turn.json
    python stand/run.py --experiment stand/scenarios/austria_skip_turn.json --dll <matched-diagnostic-DLL> --save <fixture.Civ5Save> --reference-dir <reference-dir> --reference-trace <original-log>

Austria pins the approved diagnostic build (source pin + `host/vp_trace.patch` in `host/REPORT.md`),
not the installed uninstrumented DLL. Keep both originals and use a separate build tree. With the local
artifacts from this investigation, the full three-process regression is:

```powershell
$env:CIV5_P15_TRACE = '1'
python stand/run.py --experiment stand/scenarios/austria_skip_turn.json --dll ../civ5-vp-p15/clang-output/Release/CvGameCore_Expansion2.dll --reference-dir stand/runs/p15-reference-bundle --reference-trace stand/runs/p15-reference-bundle/decision.log
```

Append `--post-load baseline` for the negative control: executions complete, but conformance must fail.
The reference bundle is local/private; its `provenance.json` identifies the original-client saves and
shared decoder, and must declare kind `independent-original-client` or `--reference-dir` is refused. Missing reference data is a failure, never a generated host substitute. Rebuilding the
diagnostic DLL can change its binary hash; qualify and record the new matching pair before changing a pin.

The city experiment additionally pins `environment.text_sha256` and declares `intro_greeting: close`.
Only DEFAULT_ROOT + INTRO + data -1 may close; its exact turn-2/player-1 event is recorded in
`events.jsonl`, which the scenario's pins compare. Other diplomatic dialogs stop the host. The default policy is reject.

Each JSON fixes the fixture's full SHA256, DLL and gameplay DB hashes, seed, exact commands and checkpoints.
Paths in the JSON are relative to that JSON. `--save` / `--map` may locate the same fixture elsewhere; its hash
must still match. Exactly three repetitions run. Unknown or duplicate JSON fields, unknown phases/types,
invalid IDs/coordinates, inconsistent turn order, overrides of the experiment's command/turn/seed, or changed
input hashes are refused before launching. The host must reject a missing unit, wrong actual phase, or
inapplicable action; it must never substitute the first available unit or add automatic skips.

`tiny_map_move_turn.json` preserves the move + one-turn case with Warrior 1002 moving from (3,4) to (4,4),
then explicit skips for 1001/1002/1003 and End Turn. `austria_skip_turn.json` uses the fixture from
`stand/runs/20261007-162151-load-1/`, with human Rome and AI Austria. Its human commands follow the observed
`uiscale/work/ingame/report9.md` sequence: Settler 1001, Warrior 1002, Pathfinder 1003, then Next Turn.
IDs and positions come from that fixture's initial snapshot; the in-game report establishes the selection order.
Three original-client repetitions in `runs/p15-reference-diag1/`, `diag2/`, and `diag3/` each record the same
GUI sequence in `observation.json`: Space on Settler 1001 -> Warrior 1002 -> Pathfinder 1003 -> Next Turn.
Their `net_message_debug.log` files provide direct original decision traces. Reference snapshots decoded
through the same `host/save.cpp` carry that shared-decoder limitation; the original trace is independent of it.

The runner creates `actions.txt`, one fixed nine-token line per JSON action:

    seq turn phase player unit type arg1 arg2 checkpoint
    1 0 human_active 0 1002 move 4 4 -
    2 0 human_active 0 -1 checkpoint -1 -1 after_move
    3 0 human_active 0 1001 skip -1 -1 -

Phases are `initial` (checkpoint only, before human activation) and `human_active` (the named player must be
active on the specified turn). Base types are `move`, `skip`, `end_turn`, `checkpoint`; P2.1 adds city
actions and P2.2 adds `policy_branch`, documented below. Move takes x/y;
checkpoint takes a unique name; unused numeric slots are -1 and unused checkpoint is `-`. End Turn uses
unit -1 and advances exactly one turn, with no implicit skips. The host writes `commands.jsonl` with exactly
`seq/turn/phase/player/unit/type/params`; `params` is `{x,y}`, `{name}`, or `{}`. The runner compares this
journal to the declared actions and requires version 2 `snap_<checkpoint>.json`, plus initial/final snapshots.

`verdict.json` keeps separate assessments:

| Assessment | What PASS establishes |
|---|---|
| execution | Required stages completed, exact journal and checkpoint files exist, snapshot schema version is 2 |
| pins | Every named checkpoint's pinned paths and callback journals equal the reviewed run in `<scenario>.pins.json` (regression, not conformance); `NOT_CHECKED` without one |
| repeatability | Every expected checkpoint and every extra snapshot exists and is equal across all three processes |
| trace_repeatability | With `--reference-trace`, complete ordered decision traces agree across repeats independently of snapshots |
| conformance | Every required field equals an explicitly supplied reference; missing/null fields and declared coverage gaps fail |
| coverage | `REPORTED` lists the snapshots' observed fields and gaps; this is never called a gameplay PASS |

The reference directory contains `snap_<checkpoint>.json` for the JSON's `conformance.checkpoints`.
Those references are copied into each run and their full hashes recorded. Required fields use dotted paths,
list indices, or `[id=N]` selectors (see `snapdiff.py`). Austria requires conformance; absent references,
missing required fields, or a difference return nonzero even if all three executions pass. Tiny-map
conformance is `NOT_CHECKED` unless `--reference-dir` is supplied. Equal host repeats alone are not an in-game
reference. Screenshots or version 1 snapshots cannot establish version 2 diagnostic fields.

`--reference-trace <original-log>` additionally requires exact P15 decision-trace conformance for every
`host.log`. The original log is copied as `reference_trace.log`; both SHA256s are recorded in the manifest.
Missing, malformed or differing traces make conformance FAIL and return exit 1 even when execution passes.
`trace_repeatability` separately compares the ordered traces across repeats; snapshot repeatability retains
its own verdict. Only log prefixes are ignored; scores, RNG values, counters and candidate order stay exact.
The option also works with legacy `--scenario`, including final-only controls. Trace output must be enabled
in the instrumented host/DLL; absent trace is an error, never an implicit skip.

Each run saves `first_diff.json`: `null` when no comparison failed, otherwise the first failure's
`area`, `checkpoint`, `path`, `left`, `right` and optional `reason`. Conformance uses actual/reference sides;
repeatability uses run 1/compared run. Missing files or invalid data retain a reason. The manifest's `symbols`
records adjacent `<host-stem>.pdb` and `<dll-stem>.pdb` hashes, or explicitly marks missing symbol files.

For controlled load investigation, `--post-load landmasses|water|baseline` selects the post-load map refresh:
`landmasses` (host default) calls `ICvMap1::RecalculateLandmasses`, whose map block equals the original client's
(see CONTRACT.md); `water` is the earlier water-flag-only restore; `baseline` disables both for regression proof. `--diagnostics full|final` controls snapshots; fixed experiments
require all declared checkpoints and reject `final`. `CIV5_P15_TRACE` and `CIV5_STATE_DUMP` are recorded in the
manifest alongside the exact arguments. The legacy `--scenario` interface remains available.

## Incremental sessions (P2)

R3 adds a separate caller-facing `civ5-runtime session --interactive` mode, used by
[`bench/run_episode.py`](bench/run_episode.py). See [`bench/README.md`](bench/README.md) for its
observation-only agent boundary and episode artifacts. `prepare_run` shares this runner's private
input copies/provenance with that caller. Fixed `--actions` scenarios and their pins are unchanged.
`--observation-version 2` explicitly enables engine-backed choices, mandatory state and terminal
reasons; default v1 retains its original bytes. Both versions use the same independent fog audit,
with v2 additionally checking complete eligibility filtering and own-city choice ownership.

    python stand/run.py --experiment stand/scenarios/tiny_map_move_turn.json --session-client runtime/target/debug/civ5-runtime.exe

`--session-client <Rust executable>` requires a fixed `--experiment`. The stand keeps the same private
SQLite/fixture copies, hashes, references, three repetitions and assessment rules. It writes `actions.txt`
then starts the client's `session` entry point, which owns one host with `--session stdio` and sends one
request at a time. The protocol is defined in [host/CONTRACT.md](../host/CONTRACT.md). Batch invocation
without `--session-client` is unchanged. `--timeout` is the client's whole-session deadline; the stand
allows five additional seconds to reap the process and persist its result before killing its process tree.

Session artifacts add `session_result.json` (client status/error and the actual host PID/exit code) and
`protocol.jsonl` (ordered `{direction,line}` request/response entries). Host stderr is `host.log`; protocol
stdout belongs to the Rust client. The manifest records `transport: session-stdio-v1` and the Rust binary
hash. In `verdict.json`, `pid`/`exit_code` remain the host's; `client_pid`/`client_exit_code` are separate.
A passing host cannot mask client failure, missing session results, a missing acknowledgment or a
response whose metadata differs from its saved v2 snapshot. Host crashes and timeouts retain their verdicts.

Every request has a fresh `snap_step_<id>.json`, including rejected actions. Session repeatability compares
all these files as well as every named checkpoint; it does not exclude extra snapshots. Cross-transport
comparison uses the batch's existing checkpoint filenames explicitly:

```python
names = {p.name for p in pathlib.Path(batch_dir).glob('snap_*.json')}
names.update(run.snapshot_names(experiment['actions']))
names, problems = run.compare_snapshots([batch_dir, session_dir], names, expected_only=True)
```

This limits only that explicit batch/session comparison. Omitting `expected_only` continues to require
every snapshot present in either run, including every session step. Shared diagnostic projections remain
subject to the existing coverage and reference limitations; a session PASS adds no claim about hidden state.

## Five-turn city experiment (P2.1)

    python stand/run.py --experiment stand/scenarios/tiny_map_city_five_turns.json
    python stand/run.py --experiment stand/scenarios/tiny_map_city_five_turns.json --session-client runtime/target/debug/civ5-runtime.exe

This experiment retains the tiny map's map/DLL/database hashes and seed 12345. It explicitly founds with
Settler 1001 at (3,3), selects `TECH_POTTERY` and `BUILDING_MONUMENT`, then skips Warrior 1002 and
Pathfinder 1003 before each of five End Turns. Checkpoints are `after_found`, `after_choices`, and
`turn_1` through `turn_5`, with the usual initial/final snapshots. Existing experiments are unchanged.

The added canonical JSON actions retain exactly `seq/turn/phase/player/unit/type/params`:

| Type | JSON unit | JSON params | Nine-token action suffix |
|---|---|---|---|
| found | concrete settler ID | `{}` | `1001 found -1 -1 -` |
| research | -1 | `{"tech":"TECH_POTTERY"}` | `-1 research -1 -1 TECH_POTTERY` |
| production | -1 | `{"x":3,"y":3,"building":"BUILDING_MONUMENT"}` | `-1 production 3 3 BUILDING_MONUMENT` |
| policy_branch (P2.2) | -1 | `{"branch":"POLICY_BRANCH_TRADITION"}` | `-1 policy_branch -1 -1 POLICY_BRANCH_TRADITION` |

Production selects exactly one owned city at the requested coordinates. Batch resolves that selector in
the host; the Rust session client resolves it from its last acknowledged snapshot and sends the actual
numeric city ID in the existing unit slot. `commands.jsonl` retains `unit:-1` and records
`params:{city:<resolved ID>,x:3,y:3,building:"BUILDING_MONUMENT"}`. The stand checks that ID against both
the legacy city list and ownership/coordinates in `snap_after_found.json`; it never drops the ID to
make the journals equal. Session request validation uses the immediately preceding acknowledged snapshot.

Snapshot v2 adds `diagnostics.economy` version 1: player ID, numeric `blocking_type`, `known_techs`,
research `{id,type,progress100,cost}`, and cities with `{id,owner,x,y,production,built_buildings}`.
Production adds `kind` (`none`, `building`, or `unit`) to the research-shaped fields. Idle selections use
ID -1 and null type/progress/cost; these are valid states. Missing getters must declare coverage gaps.
The gameplay outcome (settler consumed, city ID/owner/coordinates, five turn advances, research and
production progress) is not re-derived by a rules oracle; the reviewed run is pinned (see Tests).

Repeatability and explicit batch/session comparison include the whole economy projection with no new
excluded fields. Original-client conformance remains `NOT_CHECKED` without an independent reference.
Its required-field extension names always-populated economy fields at `after_choices` and each turn;
it does not claim complete economic conformance. The existing required-field comparator rejects nulls,
so nullable selected type/progress/cost are checked by pins and exact snapshot comparisons,
not added as always-required original-reference fields. No original reference is fabricated from host runs.

P2.2 adds `policies` to each economy player: `{version:1,culture100,next_cost,free,owned,branches}`.
`owned` contains unique `POLICY_*` strings; each branch is `{id,type,opener,unlocked}`, with a
`POLICY_BRANCH_*` type, nullable `POLICY_*` opener and boolean unlocked flag. Budget values are integers.
Historical P2.1 snapshots remain valid without this additive projection; P2.2 snapshots carry it with
explicit coverage. Policy commands use `human_active`, player ID and unit -1 in both
transports; their journal retains exactly `type:"policy_branch",params:{branch:"POLICY_BRANCH_TRADITION"}`.

Pure checks (no game code), and the separately opted-in real checks:

```powershell
python -m unittest stand.test_city.CityRunner -v
python -m unittest stand.test_policy -v
$env:CIV5_CITY_REAL = '1'
python -m unittest stand.test_city.RealCity -v
```

Real city checks reuse the `CIV5_SESSION_*` and `CIV5_FIXTURE_MAP` input overrides documented below.
They exercise rejected founding/research/production commands without state advancement, followed by
valid choices in the same session, plus the greeting guard and a moved settler. Batch/session and
final-only runs of every scenario are `stand.test_real` (Tests). Missing inputs are explicit skips,
never engine proof. Run these serially.

## Policy and completed choices experiment (P2.2)

    python stand/run.py --experiment stand/scenarios/tiny_map_policy_completion.json
    python stand/run.py --experiment stand/scenarios/tiny_map_policy_completion.json --session-client runtime/target/debug/civ5-runtime.exe

This fixed 130-action experiment preserves P2.1's input hashes, seed, founding location and explicit
intro-greeting policy. Each of 29 turns skips Warrior 1002 then Pathfinder 1003 and ends the turn.
The observed choices are Pottery at turn 0, Mining after Pottery completes at turn 10, and Animal Husbandry
after Mining completes at turn 20; Monument at turn 0 and Granary after Monument completes at turn 17.
Each follow-up has its own adjacent checkpoint. At turn 28, after both skips, `before_policy` observes
mandatory blocker 0, culture100 5200, next_cost 52 and free 0. The sole policy action opens Tradition;
`after_policy` observes culture100 0, next_cost 74, branch 0 unlocked and owned `POLICY_TRADITION`.
The final full turn reaches 29; a newly required research choice is a valid stopping boundary.

There is no separate effect validator: those advances, completions, the culture deduction and the
branch/opener ownership are regression-pinned from the reviewed run. Research, building and branch symbols share the host/runtime limit of 96 ASCII bytes.
Named checkpoints must match session acknowledgments; all journals and the entire
observed projection, including policy budgets and RNG, stay in repeat and transport comparisons.
Original-client conformance remains `NOT_CHECKED` without an independent reference.

```powershell
python -m unittest stand.test_policy.PolicySchema stand.test_policy.PolicyEffects -v
$env:CIV5_POLICY_REAL = '1'
python -m unittest stand.test_policy.RealPolicy -v
```

The opted-in real test reuses the same input overrides: one continued negative session, compared with
the scenario's pins at close (batch/session/final-only runs: `stand.test_real`). Rejected
early, malformed-context, unknown, era-locked and duplicate branch actions plus blocked End Turn must
leave state unchanged; explicit valid actions then finish the same session. `rejections.json` records
the requests and actual responses. Missing inputs skip explicitly. Pure synthetic checks never count as
engine evidence.

## Worker training and Farm completion experiment (P2.3)

`stand/scenarios/tiny_map_worker_farm.json` records the successful 126-action probe: the same tiny map,
seed 12345 and explicit intro-greeting close policy, with a separately pinned private DLL
`eb49c2087c25118f929254d418cca371bc30969c1c6a041e0cd10e3a9c0a11c8` containing the tracked plot-init fix.
Old fixtures retain their original DLL hashes. Pass the matching private DLL with `--dll`; a stock DLL
is refused before launch. Original-client conformance remains `NOT_CHECKED` without an independent reference.

The city trains a Worker first. Pottery completes at turn 10, followed explicitly by Mining; Mining and
the Worker complete at turn 20. Worker 1018 moves from (3,3) to owned plot (4,3), then starts BUILD_FARM.
Animal Husbandry and Monument are selected explicitly at turn 20. Warrior 1002 and Pathfinder 1003 are
skipped, in that order, before each of 27 End Turns. The final `after_farm` checkpoint observes the Worker
retained at (4,3), unpillaged IMPROVEMENT_FARM, build progress reset to zero, and food/production/gold yields
changed from [2,0,0] to [3,0,0]. Animal Husbandry and Monument may remain unfinished at this boundary.

`train` uses `unit:-1,params:{x,y,unit_type:"UNIT_WORKER"}`. The session driver resolves the selected city's
ID into the wire unit slot; the canonical journal retains `unit:-1` and adds the resolved `params.city`.
`build` uses the concrete observed Worker ID and `params:{x,y,build:"BUILD_FARM"}`. Both commands have the
same nine wire fields as existing actions. Only BUILD_FARM is accepted for this bounded build action.

Snapshot v2 adds `diagnostics.work` version 1, with `build:{id,type,improvement_id,improvement_type}` and
`plots:[{index,x,y,owner,improvement_id,improvement_type,pillaged,yields,progress,build_time}]`.
`yields` is [food,production,gold]; `build_time` contains `{player,value}` records. IDs/progress/times are
integers; absent improvement is ID -1 with null type and false pillaged. The host covers human-owned plots
and plots occupied by human units.

In the reviewed run the Worker spawns next to its city and persists through close; the build spends its
movement with immediate work 90 of effective time 600, the first End Turn restores movement while keeping
that progress and the BUILD mission, and later turns complete the Farm. That trajectory is pinned; there
is no Worker/Farm rules oracle. All work, unit, economy, RNG and additional observed fields remain in
snapshot comparisons. Nullable plot improvement types stay in exact comparisons; only always-populated work
metadata is listed as required original-reference fields, following the existing economy convention.

```powershell
python -m unittest stand.test_work.WorkRunner -v
$env:CIV5_WORK_REAL = '1'
$env:CIV5_SESSION_DLL = 'C:/path/to/plot-init/CvGameCore_Expansion2.dll'
python -m unittest stand.test_work.RealWork -v
```

Real checks use the existing `CIV5_SESSION_*` input overrides and run serially: a continued rejection
session (batch/session/final-only runs: `stand.test_real`). Rejected
train/build commands must preserve the entire accepted snapshot; subsequent valid actions complete the
same fixed fixture. Accepted journal numbering remains contiguous even when requests are rejected.
Pure checks use explicitly synthetic timings/IDs and never count as engine evidence.

## Combat and earned promotion (P2.4)

`tiny_map_combat_promotion.json` retains the exact 126-command Worker/Farm prefix and its explicit
plot-init DLL pin. The observed continuation attacks Barbarian unit 1012 at (3,5) with Warrior 1002
on turn 27, approaches (4,6) on turn 28, explicitly selects Archery on turn 29, and survives the AI
attacks to earn Shock I on turn 30. The final Warrior has level 2, experience100 1900 and damage 79;
the earned promotion heals 10 HP. These are fixed commands from an engine probe, with no adaptive choices.

Attack JSON uses `params: {x, y, target_player, target_unit}` and a concrete attacker ID. The ninth
wire token is `target_player:target_unit`. Promotion JSON uses `params: {promotion}`; the supported
symbols are `PROMOTION_SHOCK_1` and `PROMOTION_DRILL_1`, with wire coordinates -1/-1.
Both commands require `human_active`. Attacks require existing war; they do not declare war.

Combat diagnostics (version 1) cover every living unit, observed callback damage before each hit, and
the ordered `events` array mirrored by `combat.jsonl`; the greeting `events.jsonl` is separate. Raw
lethal damage may exceed maximum HP. The advance flag only permits movement into a defeated defender's
tile. A ranged attacker's unused final-damage field is not its actual health. The reviewed attack,
damage, experience and promotion trajectory, including `combat.jsonl`, is pinned; there is no combat
rules oracle.

```powershell
python -m unittest stand.test_combat.CombatRunner -v
$env:CIV5_COMBAT_REAL = '1'
$env:CIV5_SESSION_DLL = 'C:/path/to/plot-init/CvGameCore_Expansion2.dll'
python -m unittest stand.test_combat.RealCombat -v
```

Real checks run serially: rejected commands followed by the valid fixture, and two fixed death controls
covering a second melee attack on turn 29 and movement after promotion on turn 30 followed by lethal
ranged attacks (batch/session/final-only runs: `stand.test_real`). Commands for the dead unit must be
rejected without changing accepted state, after which a valid checkpoint and clean close must still work.
Every combat event remains in repeatability comparisons, including earlier AI callbacks.
Original-client conformance remains `NOT_CHECKED` without a reference.

Multiple cities and multiple policy branches likewise have no rules oracle; their outcome is pinned
per scenario (P2.5). Pure multiple-city journal checks run with `python -m unittest stand.test_multi_city -v`.

## Fifty-turn development (P2.5)

`tiny_hill_two_city_fifty_turns.json` pins a separate 16x10 map, with hills only at the two starting
capital plots (3,3) and (12,6). Its SHA256 is
`bb4ad4ba427a47a3c145c8896b2ec6f5b7f59e399d97d916d824b871f6d325af`; the seed, database/localization
pins and explicit plot-init DLL match the prior fixtures. Older flat-map scripts remain unchanged.
The fixed 279-command sequence comes from a completed probe:

- Capital Monument completes at turn 13; Worker 1020 appears at 29 and completes the Farm at 36.
- Tradition opens at 26 and Honor at 41; all later research and production choices are explicit.
- Settler 1030 appears at 43 and founds city 1032 at (7,3) on turn 45, then is consumed.
- Warrior 1002 kills Barbarian 1017 on turn 45, wounds city-attacking Barbarian 1033 on turn 47,
  and earns Shock I on turn 48. The second defensive hit is not reported as a kill.
- Both cities persist at turn 50. The new city's selected Monument has progress100 625; the
  capital's Granary and Bronze Working remain selected and progressing. The hills greeting occurs
  on turn 3; the older flat-map fixtures retain their turn-2 greeting requirement.

`diagnostics.city_health` version 1 covers every living city with `player`, `id`, `damage`, and
`max_hp`, plus the complete ordered `changes` callback history. `city_damage.jsonl` contains the same
records: `seq`, `turn`, `player`, `id`, `old_damage`, `new_damage`, and actual `observed_damage` at the
callback. No healing amount or absent HP is inferred. Maximum HP may change with population. In the
verified (pinned) trajectory, the new city takes 38 damage, then heals through 29, 20, 11 and 2.
Both callback journals participate in pins, repeatability and observer comparisons.

```powershell
python -m unittest stand.test_multi_city.MultipleCityRunner stand.test_combat.CombatRunner -v
$env:CIV5_DEVELOPMENT_REAL = '1'
$env:CIV5_SESSION_DLL = 'C:/path/to/plot-init/CvGameCore_Expansion2.dll'
python -m unittest stand.test_multi_city.RealDevelopment -v
```

The real method is a continued rejection session including second-city identity/routing
(batch/session/final-only runs: `stand.test_real`). It reuses the existing `CIV5_SESSION_*` inputs and
selects this fixture's separately pinned map. The earlier probe
`test-session-hill-development-extended.4` remains failed evidence: production in city 1032 regressed
from 500 to 125 at turn 50. The later fixed defense avoids that regression; the checker was not relaxed.
Original-client conformance remains `NOT_CHECKED` without original-client reference evidence.

## P2.6 player observations

`--observe-players 0,1` adds ordered, unique player views to new games. The stand forwards the exact
order to the batch host or through the existing session client and records it in the manifest.
Each `snap_<suffix>.json` requires `obs_<suffix>_p0.json`, `obs_<suffix>_p1.json`, and the separate
debug-only `observation_audit_<suffix>.json`. Player views use strict version 1 shapes: own units,
cities and economy; met contacts; revealed plots with cached ownership/improvement/route; current
plot fields only while visible; and visible, non-invisible foreign units/cities. Foreign private
movement, promotions, experience, missions, research and production fields are rejected.

The assessor compares projection fields with the separate audit's explicit-team Lua visibility,
revelation, cached plot, resource and unit-invisibility getters, plus the ordinary debug snapshot.
All requested sidecars, audit plots/units, and named/acknowledgment pairs must be complete. Own
promotion symbols are checked against numeric debug IDs using the copied gameplay database.
Human economy is compared with debug economy; AI economy has strict viewer/city/research checks
and source getter evidence, but no separate full AI economic projection. The audit and projection
still share VP's underlying getters; this is not independent original-client conformance.

The real harness reuses the unchanged P2.5 fifty-turn script. A three-run control compares observer-absent with final-only diagnostics
against full `0,1` and `1,0` observations, including world/RNG and both combat/city-damage journals.
Forward/reverse order also compares every debug checkpoint and player sidecar. This is a
final-only diagnostic control, not a mode that disables all diagnostics.

Three further initial sessions use the distinct `host/fixtures/tiny_observation_resources.lua`,
SHA256 `b6606de2cc10d4b81b5790927fca8eee7b8c31061078e29dd062c9d4f52fbe29`. Its visible Iron at
`(4,3)` remains unknown before Bronze Working, visible Wheat at `(4,4)` is known with Agriculture,
and unexplored Iron at `(14,7)` is omitted. Resource IDs and reveal technologies are checked against
the copied database. This separate map changes no earlier fixture. Invisible/cargo masking has
source and synthetic audit tests; it is not claimed as an exercised live invisible-unit scenario.

```powershell
python -m unittest stand.test_observation.ObservationRunner -v
$env:CIV5_OBSERVATION_REAL = '1'
$env:CIV5_SESSION_DLL = 'C:/path/to/plot-init/CvGameCore_Expansion2.dll'
python -m unittest stand.test_observation.RealObservation -v
```

The session result records `observation_mode: "player_v1"` and the ordered `observe_players` list;
without the option, the mode is `"debug_control"` and the list is empty. Original-client conformance
remains `NOT_CHECKED` without original-client evidence.

## Artifacts

The stock P2.2 DLL has intermittent map-hash failures: `CvPlot::reset` does not initialize
`m_iFreeMoveAcross`, a movement-rule input. Do not ignore that hash or count retries as a fix.
`host/vp_plot_init.patch` initializes that field in a separate VP build; installed files stay unchanged.
The explicit variant pins that build independently; it has no original-client reference:

```powershell
$dll = 'C:/Dev/_Personal/_Mods/civ5-vp-runtime/clang-output/Release/CvGameCore_Expansion2.dll'
python stand/run.py --experiment stand/scenarios/tiny_map_policy_completion_plot_init.json --dll $dll
$env:CIV5_POLICY_REAL = '1'
$env:CIV5_SESSION_DLL = $dll
$env:CIV5_POLICY_EXPERIMENT = 'stand/scenarios/tiny_map_policy_completion_plot_init.json'
python -m unittest stand.test_policy.RealPolicy -v
```

The old fixture and DLL pin are retained as the before-control. The patched build does not repair
already serialized bad values in old saves. Build provenance and current results: `host/REPORT.md`
and `stand/evidence/p22-policy.json`.

`stand/runs/<UTC yyyymmdd-HHMMSS>-<scenario>-<n>/` (git-ignored), also the host's working directory:
`manifest.json` (git HEAD and dirty flag, build defines, sha256/size/mtime of host, DLL, databases, save, map, the
exact command line, timeout), `host.log` (stdout+stderr), `result.json`, `verdict.json`, `snap_*.json`, the database
copies, the DLL's logs, `asserts.log`, `crashlogs/` (minidumps).
Fixed experiments additionally preserve `experiment.json`, `actions.txt`, `commands.jsonl`, and `reference/`.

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

Runner-only check (never starts the real host):

    python -m unittest stand.test_stand.RunnerOnFakeHost -v
    python -m unittest stand.test_session.RunnerSession -v

`[FAKE HOST]` / `[runner only]` tests check the stand itself against `stand/fake_host.py` (no VP code runs).
`[REAL ENGINE]` tests run the real host and DLL; they are skipped with the reason when the host or an input is
missing. `CIV5_FIXTURE_SAVE=<file.Civ5Save>` adds the truncated-save test, `CIV5_FIXTURE_MAP` sets the map for `new`.

Gameplay regression is data, not a per-scenario rules oracle. Pin a reviewed run:

    python stand/pins.py --experiment stand/scenarios/<name>.json --run-dir <reviewed run> --reviewed-by <who>

This writes `<name>.pins.json` (each named checkpoint's `pins.PATHS` plus `events/combat/city_damage.jsonl`,
with provenance). `--check <run>` compares one run; `run.py --experiment` prints `pins=PASS|FAIL|NOT_CHECKED`
for every record. A pin is host regression on the pinned DLL/data, never original-client conformance;
`--reference-dir` requires a `provenance.json` with kind `independent-original-client`.

Every scenario on the real engine (batch vs session with pins, final-only vs full diagnostics), serially;
each scenario uses the `CIV5_DLLS` entry matching its `dll_sha256` and skips otherwise:

    CIV5_REAL=1 CIV5_DLLS=<a>;<b> [CIV5_AUSTRIA_REFERENCE_DIR=stand/runs/p15-reference-bundle] python -m unittest stand.test_real -v

New-game scenarios run with `--observe-players 0,1` (strict Rust mode, fog audit on every snapshot). For the three
stock-DLL scenarios (`STOCK_MAP_DEFECT` in `test_real.py`) the raw `state_hash.map` may differ between fresh processes
(uninitialised `m_iFreeMoveAcross`, P2.2 in host/REPORT.md); repeatability then reports FAIL and exit 1 as usual, and the
test accepts only that difference — pins, execution and every other field must still agree.

P2 real session checks additionally require explicit opt-in, and should run serially:

```powershell
$env:CIV5_SESSION_REAL = '1'
$env:CIV5_SESSION_CLIENT = 'C:/path/to/civ5-runtime.exe'
python -m unittest stand.test_session.RealSession -v
```

`CIV5_SESSION_HOST`, `CIV5_SESSION_DLL`, `CIV5_SESSION_DB_SOURCE`, `CIV5_SESSION_TEXT_SOURCE` and
`CIV5_SESSION_GAME` override the normal inputs for an isolated build. The tests keep artifacts in
`stand/runs/test-session-*` and use private input copies. They cover rejected actions without hidden state
advance, continued use after rejection, protocol version/type/framing/ID errors, EOF/truncation, Rust-owned
host crash/timeout and parent cancellation with no orphan host, and batch/session checkpoint equality.
The equality test runs the pinned tiny-map experiment three times per transport and refuses mismatched hashes.

The read-only upstream compatibility boundary and the single proposed no-LLM smoke are in [vox-boundary.md](vox-boundary.md).
