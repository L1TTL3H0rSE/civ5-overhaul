# C5a unresolved — first M3 contract pass

ANALYST under 14a. These are bounded missing contracts and measurement proposals,
not permission to invent executable behavior. C5b receives `client/spec` only.
The pass has completed its stated documentary deliveries; M3 implementation,
original-game event conformance and canonical acceptance remain unqualified.
Inherited C4a/C4b source/load/first-frame questions remain open independently.

## Engine dependencies

`m3-command-map.json` records 205 entry-point/variant rows: 15 bounded mappings,
176 ABI-gap rows in 12 shared gap groups, 6 client-provider and 8 map-provider
rows. “Mapped” is a semantic subset with current legal preflight, not a claim
that the executable entry point already dispatches through the ABI.

The engine snapshot was refreshed to committed CL3
`b798d5e7ddbf5ac3626627cd7296bf846db732ee`. Its new README/evidence confirms
Post T128 resume and a separate bounded T129→T130 engine probe. The public
header and executable command logic are unchanged from the initial b581993
snapshot. It still has no fortify command, generic HandleAction wire, client
UI-state setter, full notification interaction, production-flag variants,
belief/free-tech/city-event/vote domains or complete UI callback dispatch.

Priorities for the canonical CL0 script:

| Gap group | Concrete blocker | Owner |
|---|---|---|
| G01 | Fortify two Warriors and Pathfinder with native activity/mission/readiness results. Skip is not equivalent. | CL3 follow-up |
| G02 | Selected unit/city, mode, focus/modifiers and popup state must agree with the core adapter used by CanHandleAction/CanDoControl. | CL3 + C5b |
| G03 | Activate native notification lookup ID; preserve native dismissal permission, popup and selection outcomes. | CL3 + C5b |
| G05 | Rome Library with original queue flags; current host's false,true,true does not prove plain-click false,false,true equivalence. | CL3 follow-up |
| G07 | VP EndTurnsForReadyUnits(true/false), linked-unit behavior and final blocker branch. | CL3 + C5b |
| G12 | Original-UI resume qualification, synchronous script ownership, callback scheduling, popup conversion, animation and autosave lifecycle. | Engine + client + Astra |

Other G04/G06/G08/G09/G10/G11 groups remain conditional feature coverage. The
one-turn sample does not qualify every research/religion/city-event/diplomacy/
world action merely because it did not encounter one.

## Measurement proposals for Astra

All proposals use Fable-backed-up saves, the protected input SHA256, unchanged
game/mod installation and the approved owner-away procedure. C5a does not launch
the game or add instrumentation. Use an existing approved passive event/UI trace
when available. If it cannot expose a field, keep that field UNKNOWN; screenshots
do not prove event argument counts or callback order. A new trace hook/mod edit
belongs to a separate approved task, not an implicit step of this proposal.

Each record should identify save/profile/build hashes, wall and monotonic time,
phase/turn, context/source, input and modifiers, event origin/name/arguments,
frame/update boundary, callback nesting and the matching screenshot when useful.
Collect the smallest scenario that distinguishes the alternatives below.

### MEASURE-C5-Q01 — resume and canonical checkpoints

**Established:** CL0 05/06 and game-status say Post T128 resumes to T129 before
the first manual End Turn. CL3's committed engine probe distinguishes that
resume and a subsequent edited human round. **Unknown:** exact original UI/core
checkpoint agreement, prompt order and bound entity IDs for the canonical turn.

Capture load completion, France statement, Venice trade offer, R129, and H130.
Record the explicit observed answers, pending notifications, city/unit IDs/types,
positions, moves/activity, Rome queue and selected unit. Compare CL3's labelled
resume to this record before testing the human turn. Success requires the same
semantic R129 start; an ending turn number alone is insufficient. Do not use
T139 as a substitute or assume its previously resolved city event remains open.

### MEASURE-C5-Q02 — inbound core-facing UI state

**Established:** DLL action predicates consult its UI interface, and pinned CL3
does not expose a client state setter. **Unknown:** complete native selection/
mode/focus semantics and the required engine bridge.

From R129 select the recorded unit via ribbon and cycle controls; focus a text
field/modal, change interface mode without targeting a plot, then cancel. Record
head selection, boolean/modifier reads, CanHandleAction visible/executable
results, selected controls and callback order. Repeat with no selection and
after a selected entity disappears in a separate approved scenario. Engine
follow-up must supply state and lifetime semantics before C5b qualifies this.

### MEASURE-C5-Q03 — human commands and source/native entry arguments

**Established:** open Lua call sites and DLL handlers; binary conversion for
SendResearch and SendUpdatePolicies only. **Unknown:** runtime offered action
IDs/parameters and unexamined executable bridge conversions.

Capture actual GameInfoActions ID/subtype/mission/command data, loaded Type,
button Void1, current entity, modifier state and source call arguments for
fortify and Rome Library. Capture confirmation cancellation where applicable.
For research/policy/belief choices, use a separate naturally offered checkpoint;
never manufacture availability by modifying a save. Compare one accepted and
one stale/disabled attempt in an isolated future client/host check; do not make
unintended real-game choices merely to test refusal. Close exact queue semantics
before substituting the host fixed-flags operation.

### MEASURE-C5-Q04 — hotkeys and modal input

**Established:** loaded action metadata and source handlers, two CanHandleAction
checks, shared F/A/etc candidates. **Unknown:** native priority/tie resolution,
repeat, consumption and actual CP/VP WorldView variant in this run.

Record keydown/up, focused context, modal stack, shift/control/alt, chosen action
and whether the event is consumed for cycle, fortify, skip, Escape and End Turn.
Use distinct no-modal, modal and held-key-across-turn cases. Preserve bindings;
do not install fixed shortcuts or infer a winner from cold DB order.

### MEASURE-C5-Q05 — auto-selection

**Established:** source standby predicate, core cycle preparation and UnitPanel's
own deselect/select emissions. **Unknown:** native delivery multiplicity,
auto-selection timing/order and coordinate population.

Capture first R129 selection, a blocker transition while selected unit remains
standby, a transition when it does not, manual cycling and H130 selection.
Distinguish the native record from Lua-origin UnitSelectionChanged; include all
seven fields. Record the existing AutoUnitCycle setting without changing it.
Do not numerically sort IDs to reproduce a source iterator or core cycle list.

### MEASURE-C5-Q06 — turn and context event producers

**Established:** named native callback signatures, static Lua delivery arities
and conditional source-order edges. **Unknown:** producer links, payload values,
queue flushes, cross-context order and load/show/update placement.

Trace from L128 through R129 and one manual turn through H130: init/load close,
GameplaySetActivePlayer, Active/Remote turn start/end, PlayerTurnStatus, AI
processing start/end, EndTurnBlockingChanged/dirty, screen show/hide and frame
boundaries. Include every argument even if listeners ignore it. Compare source
registration order with measured dispatch; neither proves the other.

### MEASURE-C5-Q07 — GameEvents and LuaEvents ownership

**Established:** CL3 captures internal synchronous GameEvents and preserves
their existing return path; queued copies cannot return TestAll/TestAny/
Accumulate values into a completed core call. CL3 does not load the full gameplay
mod Lua stack. **Unknown:** required caller/internal listener ownership and
timing for unchanged owner scripts.

Inventory active listeners by context/state and record Call versus test/accumulate
dispatch, argument types, return values and reentrancy for a naturally occurring
SetPopulation/CityBoughtPlot and any veto/accumulator affecting this turn.
Identify UI-only versus gameplay listeners from source. The engine/client
integration must execute each once at the required time. Opaque tables/userdata
remain unresolved; do not replay them as nil or serialize raw pointers.

### MEASURE-C5-Q08 — dirty mapping and batching

**Established:** Lua refresh coalescing in TopPanel/UnitPanel/NotificationPanel;
zero-argument delivery for six named dirty transports. **Unknown:** native dirty
enum mapping, true/false transitions and coalescing window.

Correlate ui.setDirty, UpdateEndTurn, PublishEndTurnDirty, SetSpecificCityInfoDirty
and gameplay callbacks with delivered event names and refresh counts. Compare
repeated dirties in one native frame, successive frames, two city IDs, modal
open and a nested Lua-origin dirty. Preserve original emissions while measuring;
do not add a global debounce to create the expected count.

### MEASURE-C5-Q09 — popup producer conversion and lifecycle

**Established:** both popup delivery tables have 13 fields; original Lua sends
shown/processed at different points by context. **Unknown:** CvPopupInfo versus
extended-array producer conversion, Priority/Choice1..3 population, queue order
and nesting/animation interaction.

Capture production, technology, pantheon/player-event/city-event when naturally
offered, and diplomacy: full raw native input, resulting Lua table, queue entry,
priority, focus, show callback, shown/processed emission, semaphore delta and
close. Include cancel and active-player-change paths in an approved scenario.
Require balanced lifecycle without an extra adapter-generated pair. Do not infer
Priority from iFlags or infer absent extended fields from one simple popup.

### MEASURE-C5-Q10 — notification identity and activation

**Established:** seven Added/two Removed Lua arguments; lookup-ID distinction,
bundling source and core dismissal policy. **Unknown:** actual R129/H130 values,
producer conversion, autoactivation and removal timing.

Record Add/Remove payloads, bundle sequence and ID map before and after Rome
production and fortification. Capture click outcome and native popup/selection/
camera branches. Test a mandatory dismissal refusal only if a harmless original
right-click is part of the approved measurement; preserve Ctrl-right's sparse
table behavior as observed, without “repairing” source. Rebroadcast must be
correlated with the subsequent core update, not treated as immediate Add calls.

### MEASURE-C5-Q11 — autosave trigger and files

**Established:** core requests AutoSave(false,true) early in the relevant SP
deactivation. Pinned CL3's generic engine event filter omits AutoSave. CL0's
original autosave pathname changed while its preserved input stayed intact.
**Unknown:** original trigger/file/turn-phase timing and client lifecycle needs.

Fable inventories/backups first. Astra records every game-created or overwritten
autosave with time/size/SHA256 across load resume and manual End Turn. Correlate
with a pre-existing approved callback trace if available. Engine follow-up must
expose the request if M3 needs to observe it; this is distinct from implementing
M4 save/export. No C5a or C5b qualification write to an owner's save path.

### MEASURE-C5-Q12 — animation, AI progress and hidden world contexts

**Established:** TurnProcessing's privacy and screen animation logic; CL3 raw
callbacks include full-world data and are not fog-filtered player observations.
**Unknown:** world animation completion/acknowledgement schedule and any effect
on readiness/input return without world pixels.

Record AI progress labels for met/unmet/minor players, human-start animation
reverse/play/hide, input re-enable and any outstanding unit/combat animation
wait. Link required acknowledgements to their native requests and core state.
Separate screen animation from map/leader/combat rendering. Do not expose hidden
entities from raw event records or treat legal-move omissions as a fog-safe map
preview: CL3 documents possible invisible-blocker effects.

## Pending map decision and acceptance boundary

The strategic-view option would add the map input/rendering/visibility scope
listed in `m3-turn-contract.md`. No choice is made. World-dependent interactions
remain classified and cannot be silently hidden from coverage accounting.

This pass runs schema/reference checks and static analysis only. It neither
replays CL3's engine tests nor performs Astra's measurement. All UNKNOWN rule
groups remain excluded from passing vectors. The first contract delivery is
usable for ordered implementation, but canonical M3 and original-client
conformance remain BLOCKED/NOT RUN until the specific gates above close.
