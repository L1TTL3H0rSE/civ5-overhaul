# civ5-runtime

R5 supports explicit loaded v2 observations, real retained research/production banks, individual
policies, projects/processes, engine-listed promotions and ranged unit attacks. Legacy v1 and old
v2 records retain their prior boundary checks. Replacement verifies exact retained hundredths;
suspended unit/building production can decay only with the exact native timer, rule and amount.
policy, production and combat effects require native identity/progress/ownership/event evidence.
The shared fog audit remains separate from player input.

The local Rust executable, unit tests and protocol/fault suites were executed. Native qualification
and remaining game-specific blockers are recorded in [host/REPORT.md](../host/REPORT.md) and
[the contract](../host/CONTRACT.md); implemented commands are not a claim of whole-game coverage.

One Windows Rust binary, using the existing Python stand for preparation, private input copies,
hashes, repetitions and conformance. Session mode owns one host process and sends one command
only after validating the previous acknowledgment and its on-disk v2 snapshot.

```powershell
cargo build --manifest-path runtime/Cargo.toml --locked
runtime/target/debug/civ5-runtime.exe run --stand stand/run.py -- --experiment stand/scenarios/tiny_map_move_turn.json
```

`run` adds `--session-client <current executable>` and preserves the stand's exit code.
It uses `python` from PATH; `CIV5_PYTHON` can select a specific Python executable.
Direct transport use, after the caller prepares a private run directory:

```text
civ5-runtime session --host <civ5host.exe> --actions <actions.txt> --out <run-dir> --timeout-ms 120000 -- <host arguments>
```

Host arguments include the same `--out`, `--command none`, `--mode new|load` and private
inputs. The driver adds `--session stdio`; `--actions`, `--turns` and `--session` in host
arguments are refused. Actions use the existing nine-token ASCII format, including contiguous
IDs beginning at 1 and a final newline. `step_` checkpoint names are reserved for protocol snapshots.
The P2 move scope is one adjacent legal plot; multi-plot routes are unsupported.

P2.1 adds three human-active actions using the same nine tokens:

```text
1 0 human_active 0 1001 found -1 -1 -
2 0 human_active 0 -1 research -1 -1 TECH_POTTERY
3 0 human_active 0 -1 production 3 4 BUILDING_MONUMENT
```

Research/building symbols use their nonempty `TECH_`/`BUILDING_` prefix, uppercase ASCII,
digits and underscores, at most 96 bytes. Production's file slot stays `-1`; immediately
before dispatch the driver resolves exactly one owned city at `(x,y)` from the latest
snapshot and sends its actual ID in that slot. It verifies the same ID, owner and coordinates
against `diagnostics.economy` and never substitutes the first city. The raw protocol journal
contains the resolved request; the host command journal retains `unit:-1` and records the
resolved identity in `params.city` alongside `x`, `y`, and `building`.

The driver checks envelope keys (including duplicates), version, ID, PID, status, phase,
snapshot filename and containment, v2 snapshot turn/player, active human and concrete unit IDs.
Move acknowledgment must show the requested coordinates and movement spent; End Turn must
advance exactly once and restore the moved units' movement. Rejection, error, malformed or
truncated output, missing state and timeouts stop the sequence. `closed`, stdout EOF,
host exit 0 and a passing host teardown/result are all required for success.

Found must consume the specified unit and add exactly one owned city at that unit's former
tile. Research and production acknowledgments must show the requested symbolic selection.
For these new actions, snapshot v2's additive `diagnostics.economy` version 1 supplies human
player research and city production. The driver requires concrete IDs, progress and costs
while an item is active; absent/null necessary fields fail instead of becoming zero.
Every subsequent acknowledgment preserves the selected identity and progress, except each
End Turn must increase progress or prove completion through `known_techs`/`built_buildings`.
After completion it must stay completed. This deliberately requires productive turns in the
fixed city scenario; legitimate zero-output turns also fail with an explicit progress error.
Old movement scenarios do not require economy fields and retain their existing checks.

P2.2 adds a policy branch action after the player has sufficient culture or a free policy:

```text
4 0 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION
```

The symbol follows the same 96-byte rule with the nonempty `POLICY_BRANCH_` prefix. The
driver requires `diagnostics.economy.players[].policies` version 1, with integer `culture100`,
`next_cost`, `free`, an `owned` array of `POLICY_*` symbols and `branches` entries containing
`id`, `type`, nullable `opener`, and boolean `unlocked`. Missing, malformed or explicitly
unavailable data fails. It refuses an absent/ambiguous branch, an already unlocked branch,
or insufficient budget; the host decides all remaining game legality. No availability getter
is needed. The acknowledgment must unlock exactly the selected branch and own its opener
when present, preserving all existing ownership and branch identities. Later acknowledgments
and the final snapshot must retain those effects; budget changes on later turns are allowed.

Research can be selected again only after the previously selected technology is proven in
`known_techs`. The same rule applies to another building in a city. Every earlier completion
remains checked after subsequent selections and through close, so following up research while
a building finishes cannot discard proof of the original technology. Session success alone
does not require an unfinished selected item to finish: scenario conformance defines which
completion outcomes are mandatory.

P2.3 adds unit training and the bounded Farm build action:

```text
5 0 human_active 0 -1 train 3 4 UNIT_WORKER
6 0 human_active 0 2001 build 4 4 BUILD_FARM
```

These illustrate the wire shape; the worker ID and action turns must come from observed
state. Training uses the same exact city selector as production, with a `UNIT_*` symbol
and an empty production queue. The driver sends the resolved city ID in the request;
the canonical host journal keeps `unit:-1` and `params:{city,x,y,unit_type}`. The current
unit selection must advance each End Turn until the queue finishes or changes and exactly
one new owned unit of the requested type appears relative to the pre-training snapshot.
That concrete ID is retained and checked on every later acknowledgment, including close.
The unit can spawn away from its city. Another order in that city requires the previous
order to have completed; repeated training retains each produced unit's identity.

Build uses an explicit unit ID and target coordinates, with only `BUILD_FARM` supported.
The unit must be `UNIT_WORKER`, already occupy the owned target plot and have movement; the host decides
remaining legality. Additive `diagnostics.work` version 1 supplies the Farm build/improvement
identity and plot identity, owner, improvement, pillage state, three yields, build progress,
and effective build time for the acting player. Missing, malformed or declared unavailable
feedback fails, including absent/malformed coverage or an unavailable `diagnostics` ancestor.
Effective time may be zero, allowing instant completion; it is the raw getter value.
The initial acknowledgment must spend movement and increase progress or
install the exact unpillaged Farm. Later End Turns must advance work or complete it;
the first boundary may instead restore movement from zero while keeping exactly the same
pending build mission and progress. This allowance is consumed at that first boundary.
Mission identity is captured from the successful build acknowledgment, including the
observed mission type, build ID and push turn; unavailable or changed mission data fails.
This follows `CvUnit::build` adding work then consuming movement and `CvGame` processing
queued AutoMission work at end of turns, separately from beginning-turn movement restoration.
ordinary acknowledgments preserve progress. Pending work preserves the improvement identity
and pillage state even in its first acknowledgment. Completion requires the Farm with zero build
progress, because the engine removes accumulated progress on completion. A zero by itself
does not prove completion. The same plot, ownership, improvement and worker identity remain
checked through close. Once building starts, its progress replaces the moved worker's
movement-restoration check, since continued construction spends its restored movement.
Existing scenarios require no work diagnostics unless they use build.

P2.4 adds explicit unit melee attacks and the two supported first-level promotions:

```text
7 0 human_active 0 1002 attack 3 5 63:1012
8 0 human_active 0 1002 promote -1 -1 PROMOTION_SHOCK_1
```

These are wire examples; actual turns, positions, readiness and IDs come from snapshots.
Attack names the exact target player and unit. The host requires a melee attacker and an
adjacent, currently visible enemy combat unit at war; it never declares war. Promotion supports only
`PROMOTION_SHOCK_1` and `PROMOTION_DRILL_1`. The driver refuses absent actors/targets,
wrong target coordinates, exhausted attackers, unavailable promotions and already owned
promotions before dispatch; remaining game legality belongs to the real handlers.

Every supported live-game session requires additive `diagnostics.combat` version 1 and
explicit valid coverage. Its two promotion descriptors have unique numeric IDs, and its
living unit identities must exactly match root `players[].units`. Root damage, positions
and movement are combined with maximum HP, experience, level, readiness, owned promotion
IDs and the combat flag. Missing, malformed, duplicate, unavailable or stuck combat state
fails. `diagnostics.city_health` version 1 is also mandatory, including empty city/event
lists. Absence at ready or loss of either section later fails before the next request;
there is no diagnostics-free fallback, including in `debug_control` mode.

Combat feedback includes the complete ordered `events` array observed in this process;
its contiguous sequence starts at one and its last item must equal `last_event` (or both
are empty/null). Previously observed event prefixes cannot be omitted, reordered or altered.
Each callback records `attacker_before_damage` and `defender_before_damage` directly from
the participant getters before resolution. Legacy city entries may contain null, but a new
human-city hit requires an actual integer and matching city-health evidence.

Attack requires exactly one new event naming the exact actor, target, plot and turn,
with the engine callback phase and unit melee flags. The callback runs before combat is
resolved: observed pre-hit damage must match the preceding snapshot, and each final damage
must equal observed pre-hit damage plus the opposing inflicted damage,
then agree with the actual surviving unit's HP or prove a lethal participant is absent.
At least one HP effect is necessary. A surviving attacker must spend movement; the advance
flag permits entering the target plot only when its defender dies. A surviving defender
keeps that plot. The last event cannot silently disappear or change under the same sequence,
and checkpoints/close cannot undo HP effects. Only these two verified participants may
change HP during this supported single melee action; bystander damage fails. End-turn
healing and later battles can change HP.

Promotion requires exactly the selected new owned ID, exactly one additional level,
unchanged experience/position/movement and no extra damage; VP can heal on promotion.
The resulting ownership and level remain checked through later acknowledgments and close.
Verified combat deaths retain earlier training/promotion completion and remove movement
restoration requirements for that concrete unit. They cannot reappear later. A newly observed
End Turn event suffix is reconciled in order for human participants and their observed unit
opponents. Initial healing may decrease damage before the first hit, but the healed value
must come from the raw callback getter. Subsequent hits must chain exactly, with no inferred
damage/healing in between; final actual HP or lethal absence must agree. Nonretaliating
ranged callbacks leave the attacker final-damage field at zero even for wounded archers;
their effective damage remains the independently observed pre-hit value. An unrelated event
cannot explain a missing human unit or increased damage to another human unit, even when
the new event suffix is empty. New events must fall between the requested and acknowledged
turns, inclusive, in the engine callback phase. Unrelated AI unit upgrades, disbands and deaths do not
erase human completion proofs or require a generic combat history interpreter.

P2.5 retains completion when a trained `UNIT_SETTLER` founds another city. The exact accepted
`found` acknowledgment must consume that produced unit and add exactly one owned city at
its preceding coordinates, preserving existing cities. Only then does its training record
retain the new city ID, owner and coordinates instead of requiring the Settler to remain.
Every later acknowledgment and close must preserve that city, and the consumed unit ID
cannot reappear. A missing unit or newly appearing city on any other action is insufficient;
verified combat death remains a separate outcome. The original training city's identity
also stays checked. Multiple cities use the existing exact coordinate selectors and keep
independent production/completion records, while research retains every earlier completion.

Required `diagnostics.city_health` version 1 supports checks even without an explicit
player attack. Its `cities:[{player,id,damage,max_hp}]` must cover exactly the root
living cities. Its ordered `changes:[{seq,turn,player,id,old_damage,new_damage,observed_damage}]`
records every city damage display callback; existing prefixes are immutable. For a retained
own city, the callback's observed getter must equal its old damage and the preceding proven
health value. Every increase must match the next exact city-defender combat callback, and
the complete hit/healing chain must end at actual snapshot health. Missing callbacks, hidden
intermediate changes, altered identities and unexplained damage fail. Healing after a hit
uses recorded setter evidence, not a formula. Maximum HP may change on end_turn or policy
opening because population/buildings can change (including Tradition's immediate population
bonus); checkpoints and close retain it. City capture/destruction and player city attacks
remain outside this bounded scenario. Rendering-only setup/kill callbacks are not assumed
to prove a gameplay state write.

An exact verified defender death on a requested attack can advance or complete research
when `POLICY_HONOR` is already owned: Authority's opener supplies science from kills
(`Authority.sql` and `CvPlayer::doInstantYield`). The runtime retains research identity and
every completion, rejects regression, and grants no non-turn progress exception for surviving
targets or ordinary checkpoints. Production regression remains a failure.

Artifacts are `protocol.jsonl` (`direction` plus raw `line` in wire order) and
`session_result.json` (`version`, `status`, `error`, `host_exit_code`, `host_pid`,
`observation_mode`, `observe_players`). Exit 0
means session success; failure is exit 2. Deadline errors start with `timeout:`. During
execution the result says `running`, so an externally killed client cannot leave a PASS.

Checkpoint and close compare the complete required semantic roots (`version`, `turn`,
`game_state`, `active_player`, `players`, `map`, `diagnostics`) with the preceding confirmed
snapshot. This includes sync RNG and coverage, independently of `--observe-players`.
Root raw hashes, volatile data and transport metadata are outside that comparison.
Missing required roots fail even if absent in both snapshots; errors identify the operation
and first differing path. This private-state check does not make hidden objects eligible
for player action selection. Reproduce the negative protocol cases without player observations:

    python runtime/tests/test_state_guard.py <fresh-civ5-runtime.exe>
Existing session logs/results or host snapshots are refused to avoid accepting stale files.

## R6 choices and interrupted turns

The x64 v2 choice block adds localized player events, Congress proposals, and
mandatory friendship dialogs. Commands remain flat: `event_choice`, `league_enact`,
`league_repeal`, and `diplomacy_choice`. All select only current observed legal options.

An interactive end_turn can emit status `pending`, phase `diplomacy`, on the same
turn with the native human inactive. Rust keeps the original pre-turn state and
all effect checks on the stack. The caller's next ID selects the pending button
(`unit=-1`, x=speaker, y=button, symbol `-`); close is a structured refusal until
the choice completes. The final acknowledgment uses the response command's ID,
after the original complete-turn guards pass. No intermediate state counts as a
successful end_turn. Frozen R5 replay checks both answers, refusal recovery, save,
and the separate fog audit; other diplomatic states remain unsupported.

## Interactive caller (R-B1-01)

`session --interactive --host <exe> --out <fresh-dir> --timeout-ms <N> -- <host args>`
requires `--observe-players`; `--actions` remains a separate, unchanged fixed-action mode.
The caller uses stdin/stdout pipes and newline-delimited JSON. Ready returns the first requested
viewer's observation. Send one request after each reply:

```json
{"op":"action","version":1,"id":1,"player":0,"turn":0,"phase":"human_active","unit":1001,"type":"found","x":-1,"y":-1,"symbol":"-"}
{"op":"close","version":1,"id":2,"player":0}
```

Action fields have the same meanings and validation as the nine-token action file. IDs start
at one and include refusals and close. A reply is `{version:1,step:{id,status,error},observation}`;
the observation is exactly the requested player's validated sidecar content, with no debug data.
Statuses are `ready`, `ok`, `rejected`, `closed`. A host rejection requires a nonempty reason and
unchanged private state, phase and all requested player views before it can be returned. A rejected
move creates no movement proof. The next request may continue the same session. Malformed input,
preflight/effect/observation guard failures, EOF before close and deadlines still fail the session.
Closed is returned only after unchanged-state checks, host EOF, exit zero and verified teardown.
All journals/checkpoints and the debug_control/player_v1 split retain their existing semantics.

    python runtime/tests/test_interactive.py runtime/target/debug/civ5-runtime.exe

## Explicit player observations

Forward `--observation-version 2` to opt into required typed `choices` and `mandatory` fields.
Without it the client demands v1; a host cannot silently upgrade or downgrade the requested
version. Candidate arrays have unique symbolic types and production rows cover exactly the own
city roster. Required city IDs must belong to that same player. The existing action/effect guards
still decide which listed engine operations this runtime supports. See `host/diagnostics.md`.

Pass `--observe-players 0,1` in the forwarded host arguments, together with `--mode new`.
The ordered, unique, canonical decimal player IDs (0..63) are forwarded unchanged. Every
action player must be included. The session result records `observation_mode: "player_v1"`
and that ordered list. Without the flag, existing fixtures and saved-game controls keep
`observation_mode: "debug_control"` and an empty list.

For each ready/action/close acknowledgment, the driver requires all requested
`obs_initial_pN.json`, `obs_step_<seq>_pN.json`, or `obs_final_pN.json` sidecars in the run
directory. Missing, stale, escaped, wrongly typed, unknown, duplicate, or mismatched fields
fail before another command. Nullable fields must be present; `null` never means zero.
Checkpoints and close must preserve every requested observation.

`src/observation.rs` owns the version-1 DTO and decision boundary. Its resolver receives only
an `Observation` and the explicit action, never the private debug `State`. Own-unit commands,
research/policy prerequisites, production-city resolution, visible identified attack targets,
war status and promotion readiness use that DTO. Remaining engine legality stays with the
host. The private state still verifies identity, progress, completion and exact action effects;
it cannot supply a missing observed actor, target or city selector.

The DTO contains explicit viewer/team/command capability, map dimensions, own units/cities
and the viewer's economy, contacts, revealed plots, and currently visible foreign units/cities.
Foreign units omit movement, experience and promotions. A plot's cached owner/improvement/
route remain available under fog; `current` is null there. An owner of -1 means known unowned,
while null means unidentified. No RNG, events, full-world diagnostics or observation audit
fields are accepted. The separate stand audit checks the host's visibility projection against
source-backed getter evidence; schema validation alone does not prove visibility correctness.

The session joins a kill-on-close Windows Job before spawning the host. Its handle is retained
until process exit, so children inherit containment without a spawn/assignment race. Ctrl+C /
Ctrl+Break set a cancellation flag; the driver stops and reaps its child. Forced driver death
closes the Job and kills its descendants. Only the stdout reader uses a background thread;
decisions and bounded nonblocking stdin writes stay on the calling thread. Responses are
limited to 64 KiB and input/snapshot files to 32 MiB. Windows is required for this containment.

## Checks (fake host only)

```powershell
python runtime/tests/test_session.py runtime/target/debug/civ5-runtime.exe
python runtime/tests/test_observation.py runtime/target/debug/civ5-runtime.exe
```

The suite runs no game code. It covers acknowledgment ordering, a five-turn city session,
progress and completion, exact city selection when another city is first, false effects,
missing economy fields, changing identities/selections and action preflight. Policy checks
cover paid/free branches, null openers, malformed/unavailable data, false or extra effects,
identity changes and lost ownership through close. Follow-up research checks preserve prior
completion until a later building finishes and reject replacement of incomplete selections.
Worker/Farm checks cover a displaced spawn, an existing same-type unit, repeated training,
missing/ambiguous spawns, unfinished replacement, strict work fields, progress stalls,
immediate and normal Farm completion, and loss of either completion proof through close.
Combat checks cover surviving and lethal attacks, both supported promotions, real state
changes versus no-ops, exact event/participant identity, unavailable/malformed diagnostics,
stale or replaced event evidence, stuck combat, retained ownership and trained-unit death.
Ordered multi-hit checks reject omitted, reordered or altered intermediate callbacks,
missing raw pre-hit values, unobserved inter-hit healing and incorrect counterpart HP.
Settler checks cover founding after training/moving, retained city ownership/coordinates,
unexplained disappearance and resurrection, two cities producing the same building,
reordered city arrays, follow-up research and training in the new city.
Existing protocol/state faults, stand argument forwarding, stalled reads and writes, console
cancellation, forced parent death and an unrelated surviving process remain covered.
The observation suite uses synthetic views and verifies both viewers, exact argument order,
strict nullable/schema boundaries, missing sidecars, hidden or unidentified attack targets,
duplicate foreign identities, and refusal to recover missing player evidence from debug data.

## Local portable toolchain used for validation

Rust 1.99.0 (`b940084d7`, x86_64-pc-windows-gnu) was extracted from official standalone
`rustc`, `cargo`, `rust-std` and `rust-mingw` archives into ignored `runtime/toolchain/rust`.
Archive SHA256s were checked against the saved official stable manifest. No global installer
or user/system PATH change was used. The existing LLVM 19 `llvm-dlltool.exe` supplies GNU
import libraries; the bundled GNU linker supplies linking. For this machine, from repository root:

```powershell
$rustRoot = 'C:/Dev/_Personal/_Mods/civ5-p2-rust/runtime/toolchain/rust'
$env:RUSTC = "$rustRoot/bin/rustc.exe"
$env:CARGO_HOME = 'C:/Dev/_Personal/_Mods/civ5-p2-rust/runtime/toolchain/cargo-home'
$env:RUSTFLAGS = '-C dlltool=C:/Dev/_Personal/_Mods/civ5/toolchain/llvm19/bin/llvm-dlltool.exe'
& "$rustRoot/bin/cargo.exe" build --manifest-path runtime/Cargo.toml --locked
```

Build output stays in this crate's ignored `runtime/target`. Standard Rust installations can
use the first build command directly. Installation provenance:
[official standalone distributions](https://forge.rust-lang.org/infra/other-installation-methods.html),
[compiler dlltool selection](https://doc.rust-lang.org/rustc/codegen-options/#dlltool).
