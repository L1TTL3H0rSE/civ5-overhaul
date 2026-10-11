# M3 — one owner's human turn through the 2D client

ANALYST C5a under mandate 14a. C5b receives `client/spec` contracts, not private
analysis or an implementation. This is an additive first contract pass on C4b's
M2. It does not declare M3 implemented or the original-client schedule measured.

## Scope and inherited contract

Reuse `m2-hud-contract.md`, `m2-event-sequence.md`, `m2-contract-families.md`,
`c4b-handoff.md`, `c4a-unresolved.md`, and the C2/C4 families. Retain the actual
Lua/XML contexts, controls, source resolver, DB/GameInfo, bindings, localization,
fonts, assets, layout, popup manager, input routing and frame/update machinery.
Do not replace the HUD with a new UI or a static snapshot. Hidden contexts and
world-facing scripts still execute where the M2 context graph requires them.
The unresolved M2 source collisions, context order and first-frame conditions
remain gates; this document does not silently settle them.

The reference is M2 P2: physical 3834×2120, UI scale 2, logical 1917×1060,
DPI 144, windowed, en_US, smooth fonts enabled. Reuse the pinned M2 mod/addin
profile and file identities. A different real window is a separately recorded
profile, not a rescaled P2 reference. Never treat a cold cache database without
CustomModOptions as the owner's loaded VP database.

`m3-turn-actions.json` is the action inventory and coverage classification.
**2D-complete** means the human can supply the choice through controls without
picking a world plot. It does not mean CL3 implements it today or that its result
has no world effects. **World-dependent** means plot targeting, a world-only
view or world animation is part of that interaction; it belongs to the map line.
A notification's list interaction and its optional camera effect are separate
rows. A trade destination selected from a city list is a 2D choice; drawing the
route is a world feature. Future or currently unavailable actions are conditional
coverage, not an assertion that T129 offers them.

The committed ABI examined is CL3 `b798d5e7ddbf5ac3626627cd7296bf846db732ee`,
read with `git show` only. It is provisional until merged. A final refresh from
the initially examined b581993 snapshot found unchanged ABI/behavior, an updated
README and qualification evidence. See `m3-command-map.json` for
per-entry-point subsets and gaps, and `c5a-provenance.md` for hashes.

## Start state: loading T128 is not playing the human's T129

| Input | SHA256 | Observed meaning |
|---|---|---|
| CL0 game-session/AutoSave_Post_0128 BC-0800.Civ5Save | 613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff | Post-turn T128 file; the original game resumed into T129, 775 BC, before the first manual End Turn. |
| CL0 game-session/astra-cl0-20261010.Civ5Save | 020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e | Secondary T139 scenario; not interchangeable with the canonical start. |

Evidence: CL0 `game-status.md` and screenshots 05/06. Screenshot 05 shows the
French statement; 06 shows T129 and Choose Production. CL0 also records refusal
of Venice's Open Borders + 1 GPT offer, Rome Library, and fortification of two
Warriors and the Pathfinder before the first manual round to T130, 750 BC.
This historical log is a scenario seed, not an exact command/event trace.

Distinguish these checkpoints explicitly:

1. **L128:** the hashed post-turn file has loaded into the x64 core. M2's load/HUD
   checks still apply to this phase. Do not rewrite M2's existing documents.
2. **R129:** the same save has resumed to the human-active T129 state, with any
   resume-time diplomacy processed according to the recorded human choices.
   Record active player, turn, calendar, pending popup/blocker, unit/city IDs,
   selection, notifications and legal command set. Compare this checkpoint
   against both the original game and standalone host before counting the turn.
3. **H130:** one human turn starting at R129 has been ended and control returns
   at T130. A host's L128→R129 advance alone is not M3.

CL3's committed qualification records the honest engine route: load leaves
Post T128, with four human units at zero movement, then an offered `end_turn`
continues that saved round to T129. Label this call **resume**, outside the one
M3 human turn. Its separate full-turn probe also reaches T130 after a different
movement/production/skip script; it does not execute the CL0 fortify script or
the original client UI. Q01 must still match the original game's resume-time
prompts, explicit answers and R129 state. Do not automatically import the
probe's scripted diplomacy-answer policy into the human client.

## Canonical script and stop conditions

Before execution, Astra's reference record binds symbolic entities below to
observed owner/player and city/unit IDs and records their current coordinates,
types, names, readiness and the applicable loaded DB symbols. Do not guess IDs
from list order or use an earlier save's IDs. Freeze that record for both runs.

| Step | Human interaction | Required evidence and outcome |
|---|---|---|
| 0 | Load the protected copy; allow the game's resume phase. | L128 and R129 separately identified. Record French/Venetian prompts and explicit answers if they recur; no default acceptance. |
| 1 | Inspect the T129 HUD; activate Rome's production notification. | Notification lookup ID reaches its native activation path; the offered city's production controls open; core remains T129. |
| 2 | Select Library for Rome with the recorded modifier state. | Loaded `BUILDING_LIBRARY` is legal for that owned city; exactly one boundary mutation. Current production and entire queue match the reference, including queue flags. CL0 reports 9 turns, which must be freshly verified. |
| 3 | Use unit cycling/ribbon controls to visit the two Warriors and Pathfinder; fortify each. | Selection updates the actual core-facing UI state. Each offered fortify action is accepted once; activity, mission queue, readiness and moves match the reference. Record actual visit order. |
| 4 | Inspect end-turn blocker, notifications and selected-unit panel; press End Turn once when ready. | Apply the source handler's preliminary EndTurnsForReadyUnits calls and re-read blocker. If it selects a unit or opens a choice, record that and resolve only the scripted, observed choice. No hidden skip-all policy. |
| 5 | Observe AI progress; answer any recorded diplomacy explicitly; wait for the next human-active turn. | Same-thread bounded CL3 turn loop, ordered raw callback log, no duplicate Lua event replay, no leaked hidden AI details. Return at H130, 750 BC. |
| 6 | Inspect HUD and the newly offered choices without playing another human turn. | Active player, T130, calendar, top-panel values, production state, unit activity/readiness, notifications, popup/selection/blocker and input focus agree with the reference. CL0 reports a Cumae production choice at T130; confirm whether it is already pending at this boundary. |

Fortify, complete notification activation, UI selection/focus synchronization,
resume handling and exact production-queue semantics are gaps in the pinned
CL3 ABI. **The canonical script is blocked until these are supported and
verified.** Replacing fortify by skip/sleep, ignoring resume prompts, changing
production modifiers or declaring a skipped stage PASS does not satisfy M3.

Research, policy/tenet, pantheon/religion, event and other conditional choices
have provider/vector coverage and separate reference scenarios. Do not force
them into T129 when the game does not offer them. T139 is a secondary exercise
only after its pending state is measured; CL0 resolved a city event before the
named save, so that save does not prove the event is still pending.

## Command and observation boundary

All human gameplay mutations pass the `player_v1` boundary required by §8n.
`Network.*` is supplied by the executable; many `Game.*`, `Player:*` and `City:*`
mutators are DLL bindings. Namespace is not ownership. Calling those existing
DLL mutators directly from UI Lua can bypass sequence validation and journaling;
C5b/CL3 must agree the interception/dispatch boundary before enabling them.
Never both call the old mutator and submit its mapped command.

Use the current `legal_commands` offer, bind the selected entity, preserve its
turn/player/phase, and submit once. Copy borrowed JSON before another JSON API
call. Distinguish an ordinary command refusal from an API failure/poisoned core.
Re-query after state changes or refusal; do not reuse sequence IDs. Readiness
from the command catalog is not the original Lua IsUnitStandby predicate or its
cycling order. An ABI gap must be visible in qualification; it is not a legal
command implemented with guessed parameters.

The standalone `civ5host64` replay is CL3's responsibility. C5a runs no engine.
The implementer must replay the same bound gameplay choices, RNG/save/database
identities and phase checkpoints through the standalone host and the embedded
core. Account for the documented batch city selector (coordinates, unit=-1)
versus live ABI city ID. Compare semantic projections after every mutation and
at H130: player/turn/phase, owned entities and activity/mission queues, production
queues/progress, research, policies/beliefs where touched, resources, notifications,
blocking state, pending diplomacy/events and RNG state where exposed. Match
host journal/command outcomes as well as the final projection. If observation
omits a field, request its exposure; absence is not equality. Do not claim that
matching two uses of the same core proves original-game compatibility.

## UI-level acceptance and event flow

`m3-turn-event-flow.md` and C5-EVENT/DIRTY/POPUP/TURN/SELECT specify newly examined
transport shapes and source order. Preserve raw CL3 `seq/kind/name/dispatch` and
typed payload before mapping into Lua. Raw callbacks, delivered Lua Events,
GameEvents, Lua-origin events, scheduled updates and presented frames are
different observations. No generic `ui.foo`→`Events.foo` renaming or one invented
GameDataDirty substitutes for them.

Check each action for enabled/disabled controls, text/tooltip, selected entity,
actual command count, refusal behavior and resulting event/UI state. Verify
popup priority/focus, shown/processed count and semaphore balance, no stale
notifications or event subscribers after context/player changes, and no input
leak while a modal is open. Preserve the source's scheduled HUD refresh and
screen animation lifecycle. World combat/leader animations are separately
classified and cannot be silently substituted by elapsed-time success.

At H130, compare the contracted 2D regions at the same profile and logical
checkpoint, using actual localized values from the core. Capture update/frame
boundaries; report font/raster timing differences separately from wrong state.
Event multiplicity, payload values, cross-context order, dirty coalescing window,
auto-selection timing, popup nesting and autosave trigger are still measurement
gates. Static transport arity is not a measured native scheduling result.

## Owner-away Astra reference procedure

This is a proposal for the separately authorized Astra game session, not a
request for C5a to launch, alter or inspect a live process. Coordinate with A5;
Fable backs up the owner's saves first using the A4b/A5 procedure. Record the
backup inventory and hashes, game/mod/profile identities, start/end timestamps,
screenshots and visible input sequence. Use protected copies of the supplied
save inputs. No edits to saves, game/mod files, launcher, pins or reference bundle.

Capture L128, resume prompts, R129, every scripted click/keypress and its visible
result, pre-End-Turn, AI progress and H130. Record exact modifier state and
selected IDs where an already authorized non-mutating trace exposes them. An
ordinary screenshot does not reveal a Lua payload or event count. For Q01–Q12,
use an already approved passive UI/callback trace if available; adding trace
code or changing installed Lua/mods requires a separate approved measurement
task. When such a trace is unavailable, leave those fields UNKNOWN and preserve
the visible reference; do not infer hidden events from screenshots.

Stop at an unrecorded gameplay decision, mismatched start, world-only blocker or
missing legal choice. Report what prevented the deterministic script. Record
the game's own autosaves (filename, time, SHA256 and whether overwritten) before
and after. CL0 already showed that an installed autosave filename can change
contents while the preserved input copy stays intact. An expected game-created
autosave is not an analyst save mutation; never replace the protected input with
it. C5a adds no save/export implementation; full save writing remains M4.

Publish execution, repeatability, original-reference conformance and action/event
coverage separately. A schema PASS or standalone-only match earns neither a
real-client conformance PASS nor full M3 coverage.

## Pending owner choice: strategic view as the first 2D map

No choice is made here. If selected, add tile/hex coordinates and picking,
camera/pan/zoom, fog/revealed ownership and yields/resources, tile/unit/city
symbols and stacking, selection rings, path/attack/route previews, plot-target
input modes, strategic overlays and their dirty/resize lifecycle. Add legal
world command coverage beyond CL3's visible-adjacent move and non-city attack
subsets, plus hit-test/visibility/reference scenarios. Separate strategic map
rendering from city 3D views, leader scenes and combat animations. This expands
M3's map-facing contract and acceptance; the current no-plot inventory does not
pre-approve that expansion or select a renderer/framework.
