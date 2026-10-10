# R11 owner-game continuation

The R11 x64/43-civ profile loads the copied Europe Giant owner game. Its measured
continuations, exact binary hashes, timings and remaining gaps are in
[R11 evidence](../evidence/r11-owner-game.json) and [REPORT](../../host/REPORT.md).
Use a new output directory under `stand/runs` (the D: junction).

For a copied CIV5 v8 input, the client reads its activated-mod/DLC header and
passes that explicit registry to the host. A new client loading a runtime v2 save
also needs its matching `--mods` registry; the owner's is
`stand/scenarios/r11_owner_mods.json`. Saves still require the same binary/data
profile. R11 adds no save migration.

The selected unit shows native `needs_order` and `continue_mission=available`.
Use `continue_mission` to execute its saved MOVE_TO before ending the turn.
Sleeping units and queued construction retain their engine-owned orders.
Pending diplomacy displays the real supported buttons: state12 Back0, state13
Sorry1, state4 Refuse0, and state28 Yes1/No2. Accept/counteroffer (R11-04) and the
hostile state13 response (R11-09) remain unsupported and are stated in the dialog.

The deterministic measurement runner is `stand/owner_game.py`. Its explicit
`owner-game` profile uses summary journals, persistent IO, raw hashes every ten
turns and EOF cleanup on guard failure. The terminal client's ordinary profile
retains its existing hashing/containment settings; the measured sparse timings
must not be attributed to those defaults.

# R6 loaded terminal play (historical partial acceptance)

R5 supports audited `--load <private .Civ5Save or matching-profile v1 save>` and `reload`
(save/close, then load in a fresh engine segment without exiting the client). The x64 host and
Rust executable were built and executed locally. Current acceptance and exact hashes are in
[host/REPORT.md](../../host/REPORT.md) and [R6 evidence](../evidence/r6-loaded-play.json).

The v2 view adds native own orders, food/growth, economy/yields/happiness and visible plot TYPE
names. Replacement preserves the engine's measured per-type progress; later inactive unit/building
production decay is checked against native clocks and rounding rules.
Host preflight returns structured refusals; every real reply passes the shared fog auditor.

Additional controls:

| Command | Effect |
|---|---|
| `reload` | Save v1, load it in a fresh host, keep playing in this client |
| `policy POLICY_ARISTOCRACY` | Adopt the current legal individual policy; branch symbols still unlock branches |
| `production CITY_ID PROJECT_PUBLIC_WORKS` | Select a currently legal project |
| `production CITY_ID PROCESS_FOOD` | Select a currently legal process |
| `promote NUMBER` / `promote PROMOTION_*` | Select from this own unit's engine legal list |
| `ranged PLAYER:UNIT_ID` | Request a ranged attack on an identified visible enemy at war |
| `event_choice EVENT_ID CHOICE_ID` | Select one displayed native legal player-event option |
| `league_enact RESOLUTION_ID CHOICE_ID` / `league_repeal RESOLUTION_ID` | Submit a displayed legal Congress proposal |
| `diplomacy_choice PLAYER_ID BUTTON_ID` | Answer a pending friendship request; finish the interrupted turn |

Use a new output directory for every run. V1 saves require their exact host/DLL/DB/text profile;
a rebuild is not a save migration. A pending diplomatic request must be answered
before saving or closing; the client displays its real buttons. R6 displays active player events and their localized
legal options, including the loaded input's turn-5 Comet. Other diplomatic states and
unsupported engine callbacks can still stop play. With only the mandatory-event rule
added, B1 now reaches turn 14 and stops for promotion; 30-turn acceptance has not passed.
Owner acceptance remains separate.

The H1 instructions and qualification below are historical. The current implementation and
per-action native coverage are described in the linked report and contract.

# H1 terminal playtest (historical)

Python standard library, Windows terminal, no original game client. Run from this checkout:

```powershell
python stand/play/play.py --host host/out/x64-final-trace/civ5host64.exe --fixture tiny_map.lua --player 0
```

The local x64 profile was rebuilt from this branch using `host/build_x64.py`; it includes the
existing R2 save-count fixes as well as the final-trace patches. The Rust executable is a private
copy of the reference checkout's executable (sources match this branch), checked with the existing
interactive fake suite. No Rust guard is changed. Databases are pinned private copies under
`host/work/`; every session receives another private copy through `stand.run.prepare_run`.
The client loads only that session's `localization.db` (`Language_en_US`, read-only) for names.
Unknown keys remain visible; literal placeholders remain literal. This is not an engine formatter.

Outputs default to a fresh `host/work/h1/play-<UTC>/`. `--out <new-directory>` chooses another
directory, refusing an existing one. `--timeout` sets the Rust **whole-session** deadline, including
thinking time (default four hours). Save before it expires. No autosave exists while playing.

## Controls

Type a command and Enter; `help` prints controls. Unit/city IDs and choice numbers appear in the view.

| Command | Effect |
|---|---|
| `next` / `n` | Cycle own units by ID, including exhausted units |
| `select 1002` / `city 8192` | Select an observed own unit/city and center the map |
| `move e` / `move nw` | Move selected unit one hex; directions `e w ne nw se sw` |
| `move 4 3` | Move selected unit to an adjacent coordinate |
| `skip` / `found` | Skip selected unit / found with selected Settler |
| `research 1` / `research TECH_POTTERY` | Select an entry from the displayed legal research choices |
| `production 8192 1` / `production 8192 BUILDING_MONUMENT` | Select listed building or unit for that city |
| `policy 1` / `policy POLICY_BRANCH_TRADITION` | Unlock a listed policy branch |
| `attack 63:1012` | Melee attack that currently visible adjacent enemy at war |
| `promote shock` / `promote drill` | Request supported first-level promotion with selected ready unit |
| `end` / `end_turn` | End turn once mandatory choices and orders are resolved |
| `save` | Cleanly close and write an **own runtime save** to `sessions/episode-interactive-1/checkpoint.c5rt`; R10 new saves default to v2, loaded v1 saves retain v1 |
| `quit` / `q` / EOF / Ctrl+C at prompt | Clean close; x64 also writes that recovery save |
| `look` / `help` | Redisplay the current observation / controls |

The map is an odd-row hex grid; north increases Y. Each seven-character cell displays terrain,
feature, resource, improvement, owner, unit, city. Each layer has its own ID-to-symbol legend.
`?` is unknown, `~` is current data unavailable under fog, `.` is observed none. Revealed ownership
and improvement caches remain visible under fog. U/C mark own entities, u/c currently visible foreign
entities, B both unit groups. `>` marks the selection; the selected plot line includes exact numeric
IDs, route and observed pillage flags. No terrain/resource name is guessed from hidden data or a
gameplay database. Movement is shown in engine units (`60` = one movement point).

Local validation says **Not sent** and records the input; actual host refusals say **Host: rejected**
with the reason, retaining the verified session. An identical refused command cannot be retried
against unchanged observation. Other valid actions remain available. Runtime guard errors end the
session with an error and retain the journals; they are never reported as completed gameplay.

## Current boundary limits / requests to track R

H1 is **PARTIAL**, with an owner playtest still required. The following are observable boundary
limits, not permissions to weaken guards or read private snapshots:

- **R-H1-01 — loaded player observations.** Both `host.cpp` and Rust `observation::players` require
  `--mode new`. `--load <Austria.Civ5Save or checkpoint.c5rt>` produces an explicit refusal before
  starting any process or copying the save. R2's successful Austria/v1 batch and debug sessions
  do not establish a safe player observation after load. Need audited `player_v1 v2` on load and
  save/reload/continue qualification through that boundary.
- **R-H1-02 — own display fields.** Unit orders, city food/growth and treasury/income/yields/happiness
  are absent. They render as unavailable; population, production/research progress, culture,
  policies, HP and movement use actual observation fields. Need versioned own-player fields and
  safe symbolic metadata for plot IDs; no client reads of `snap_*`, diagnostics or audit.
- **R-H1-03 — replace an unfinished selection.** The legal choices may include alternatives, but
  Rust rejects changing unfinished research/production. The client explains this before dispatch.
  New selections work when idle/after completion. Need verified replacement/cancellation actions.
- **R-H1-04 — unsupported choices.** V2 may list individual policies, projects and processes; the
  runtime has only policy-branch/building/unit actions. They are displayed and explicitly refused,
  never silently substituted. A mandatory unsupported choice can stop further turns. Promotions
  are bounded to Shock I/Drill I, attacks to adjacent visible unit melee; host decides legality.
- **R-H1-05 — occupied move preflight.** A real move onto an occupied friendly tile passed
  `CanMoveInto`, then ended the host with `move did not reach requested plot and spend moves`.
  No save was produced. The client now refuses observed occupied unit/foreign-city destinations
  before dispatch (including some legal civilian stacking). Need a nonfatal legality rejection
  before mission dispatch; retain the effect guard. Other unsupported movement can still end a session.

Save writes at session close only, and only on x64. Never overwrite a previous save. Keep the entire
session folder: v1 references its command journal and exact host/DLL/DB/text/runtime identities.
Migration across rebuilds/architectures and export back into the original game are unsupported.
Interrupted/failed sessions may have no save; journals alone are not a state snapshot. Save validity
after arbitrary combat and owner ten-turn save/reload acceptance remain unqualified in H1.
Player 0 and the pinned tiny_map fixture are the implemented scope. Existing bounded Rust gameplay
guards may stop legal games (e.g. zero production or an unhandled loss); report the exact error to R.

## Journals and checks

`steps.jsonl` uses B1's exact serializer: observation path/SHA256, command, response, result, next
observation path/SHA256 and latency reference. Human commands use the same canonical response
envelope as deterministic decisions; raw typed input and local refusals live in `input.jsonl`.
`agent-inputs/` retains the standard observation/schema envelope for deterministic machinery.
Attack/promote are existing runtime actions in the shared command schema, beyond B1's current
autonomous decision repertoire; their wire commands are retained exactly. Times remain in `latency.jsonl`, so step bytes can
be compared. `environment.json` and the prepared manifest identify inputs and build artifacts.
`result.json` records execution, end reason and actual save. Execution PASS does not mean H1 or the
owner's playtest passed. Each session gets a blank copy of [PLAYTEST.md](PLAYTEST.md); only the owner
answers its five questions.

```powershell
python -m unittest stand.play.test_play stand.bench.test_bench stand.test_choices -v
python stand/play/check_scripted.py --host host/out/x64-final-trace/civ5host64.exe --episode h1-reference-2 --out host/work/h1/scripted-2
```

The qualification uses `run_episode` for ten real B1 turns, converts its recorded choices to terminal
stdin, runs the same client used by the owner, and requires byte-identical `steps.jsonl`. It writes
`stand/evidence/h1-play.json` plus sampled player observations in `h1-observations.json` for pure tests.
Use fresh episode/output names. It never uses a diagnostic snapshot as player input; B1's separate
auditor still checks private state while the human client uses only Rust's player reply and sidecar.

## Rebuilding locally

Use `host/build_x64.py --vp <isolated-source-copy> --jobs 2` with read-only `CIV5_TOOLCHAIN` and
`CIV5_VP_SRC` references. H1's isolated copy is `host/work/h1/vp`, made from the reference VP commit
`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba` plus its generated `commit_id.inc` and these **existing**
branch patches: `vp_x64.patch`, `vp_x64_save_counts.patch`, `vp_trace.patch`,
`vp_x64_localization.patch`, `vp_team_flags.patch`, `vp_trait_yield_flags.patch`.
No new VP patch is part of H1. Output is `host/out/x64/`; copy the completed executable/DLL profile
into `host/out/x64-final-trace/` and retain its `build.json`. zlib1.dll is a private byte copy from
the installed Git; build/dependency hashes and the pinned Lua download URL/SHA256 are in evidence.
VC90 x64 CRT is supplied by Windows WinSxS. Rebuilding changes save identity.

An x86 fallback accepts `--host`, `--dll` and `--game` for the existing host profile, with the same
Rust transport. It waits for `CivilizationV*.exe`, all named civ5host executables and civ5-runtime to
exit, serializes on the existing x86 mutex, and never stops other processes. H1 qualification used
x64 only; x86 runtime saving is unavailable. The client reports the actual v1/v2
layout from the written header. No original game is launched by any H1 command.
