# C6b handoff — strategic view on the C++ client after C4b

**C6a is the ANALYST. C6b is the IMPLEMENTER and receives `client/spec`
only.** No private native-analysis project, executable locations,
decompilation or inferred native implementation is part of this handoff.
Implement observable rules independently under decision 14a. Reuse the C++
client/UI work from C4b and the real in-process CL3 core; do not create a
second game model, renderer benchmark or command loop.

This pass supplies seven families, 67 rules (54 resolved, 13 UNKNOWN) and
225 schema-validated vectors. It supplies no implementation/native vector
outcomes and no P2 pixels. `sv-contract.md` defines acceptance;
`sv-assets.json` and `sv-source-profile.json` identify inputs;
`sv-command-map.json` is provisional to the pinned CL3 commit. Start by
reading the unresolved gates, not by turning them into guessed defaults.

## 1. Reconcile the merged client/session boundary

Wait for/use the merged C4b baseline and reconcile Fable's CL3 header/README
against commit `b798d5e7ddbf5ac3626627cd7296bf846db732ee`. The map describes
52 routes: 3 bounded submit mappings, 26 command ABI gaps, 12 local UI
routes, 4 unresolved local routes, 5 core-read routes and 2 delegated C5
routes. Four additional engine-provider requests cover map knowledge,
preview, event conversion and selection coherence.

C5 owns the loaded human checkpoint, legal request sequencing, turn progress,
pending diplomacy and save flow. Share those services. No second ID counter,
automatic turn advance or native Lua mutation fallback. The primary save
resumes into T129; a T128 checkpoint whose units have zero moves is not the
accepted start. Coordinate with C5 without editing its contract files.

Keep C2/C4 UI, texture/font/FPK, scale and input behavior. Keep S1 plot facts
where applicable; do not reuse S1-HEX's benchmark camera/geometry. Fable must
merge the small additive `--suite sv` registry change with C5a's concurrent
validator extension. Do not replace either registry or absorb C6 into the
791-vector default suite.

Gate: same source/profile identities or an explicit requalification; one
core/owner thread/shared Lua; no private diagnostic data presented as player
state. Unknown loaded source winners remain an acceptance gate.

## 2. Make view entry and the existing Lua consumers work

Implement C6-VIEW provider behavior alongside C4 view queries. Keep both
StrategicViewStateChanged booleans and the event framework's existing queue
semantics; do not fabricate a total native sequence. Button/F10, icon and
overlay dropdowns, feature/fog switches, ordinary map options, legend and
per-player Lua tables use the unchanged selected scripts.

WorldViewControls and StagingRoom visibility are control state, not a reason
to skip the WorldView context. EUI flag/city/strike containers, ordinary
resource icons and CP CameraView/YieldIconManager must receive their events.
The CP CameraView strategic 29-by-19 preload rectangle is UI culling, not
the renderer viewport or team visibility.

Gate: actual outcomes for C6-VIEW and the option/container C6-LAYERS cases;
valid default/transition behavior on explicit stimuli. Native loaded timing
remains MEASURE-C6-ENTRY/EVENTS until recorded.

## 3. Build a coherent active-team plot snapshot from the core

Reuse real Map/Players/Teams/Unit/City bindings. Canonical grid coordinates,
global row parity, dimensions, X/Y wrap facts, plot type, terrain/feature and
river edges come from the loaded core. A `.Civ5Map` decoder does not read a
`.Civ5Save`; synthetic S1 crops are not the reference world.

Use revealed owner/improvement/route and team-qualified resources. Resource
technology, plot revelation and current visibility are different checks.
Barbarian camp suppression precedes the resource debug bypass. Keep the
different numeric core-fog and HexFOW event representations distinct until
their conversion is resolved. Switching the fog drawing option is not
permission to expose raw unknown plots, units, cities or pick targets.

`civ5core_observe` is fog-filtered player v2; the full snapshot and event
stream are not. Copy borrowed event/observation JSON before the next call,
retain order and lifetime, then apply the documented visibility and UI-event
translation. Neither candidate omission nor an internal callback name proves
the original client's fog-safe preview/event behavior.

Gate: C6-PLOT outcomes, no stale entity/selection after core changes, and the
map-knowledge/retained-cache observations required by MEASURE-C6-FOG. Do not
guess a cache policy to pass a static screenshot.

## 4. Add intrinsic geometry and data-driven art

Implement C6-HEX arithmetic in the stated spaces. Keep core grid/axial,
native view-basis hex, intrinsic artwork, renderer screen and C2 logical
coordinates explicit at boundaries. Recover the P2 bridge and interactive
camera from A6 before claiming native camera fidelity. Configured zoom
bounds are not measured mouse-wheel limits. X strip repetition must retain
one canonical core plot identity.

Resolve art through the pinned category/tag data and existing mount rules.
Respect per-file hashes and conditional alternatives. Reuse DDS/FPK decoding;
no replacement atlas, recreated icon or tuned palette. HD selects mip levels
of the same file. Terrain versus relief and unit strategic art versus EUI
flag atlas are separate. Missing native fallbacks stay open rather than
silently substituting SV_Unit/SV_Settler from an unrelated export path.

Gate: all C6-HEX/C6-ART bounded vector outcomes. UNKNOWN native transform,
hex hit geometry, unit override and file-winner rules remain unimplemented
or explicitly unqualified; no S1 mesh is accepted as a substitute.

## 5. Reproduce map layers and their HUD composition

Implement only the supported layer selection and placement rules, then use
A6 draw evidence to close the remaining native pipeline gates. Preserve the
relative CPU stage order without pretending it specifies GPU batching.
Terrain/rivers/features/relief/resources/improvements/cities/units,
ownership/fog/routes, selection/path/range, grid/yields and overlays each need
their own evidence. Distinguish ALL split icons from category-only placement.

Reuse original world-anchor and minimap consumers. C4's minimap event arity
does not provide its image, texture lifetime or camera rectangle. City
labels and strike anchors are not interchangeable with ordinary flags.
Actual geometry, clipping, overlap, shaders, blend/depth/sampling, MSAA and
color space must satisfy the A6 record. Do not fix a diff with arbitrary
offsets, alpha changes or a reference screenshot behind the HUD.

Gate: C6-LAYERS outcomes plus closed applicable pipeline/anchors/minimap
proposals. A missing active layer means partial rendering, not pixel PASS.

## 6. Connect picking, help and previews without issuing orders

Reuse inherited input priority and consumption. A true strategic click
result prevents ordinary LocationSelect. The city-label inclusive rectangle
test is only a subroutine; it is not a hex hit algorithm. Keep native
screen-edge pan requests, interface modes, tooltip thresholds and reset
events. Resolve overlap/wrap/zoom edge cases with recorded native behavior.

Read paths and ranges from the real core. Preserve zero return values versus
one empty table, node ordering, turn/movement values and visibility flags.
Do not map `Turn` straight to the movement-texture list without evidence.
Clear the named path styles only; MiniMap's modular overlay selection is a
different route that explicitly invokes global ClearHexHighlights.

Gate: C6-INPUT/C6-PATH outcomes, native preview/reference observations and
zero gameplay mutations during hover/pan/view/option-only cases. A core
query's incidental cache activity is not a player order.

## 7. Route eligible gameplay intent through CL3

For the bounded adjacent visible move, non-city melee attack and non-city
ranged attack, use the current exact `legal_commands` request. Validate
selection/active player/turn/phase against it; grid X/Y are not screen or
axial coordinates. Copy the response, distinguish rejection from ABI error,
refresh legal state and let the shared C5 session advance request IDs.
Command refusal is not UI success and must not optimistically move an icon.

The native selection bridge can redirect movement to a unit swap. Its Lua
SelectionListMove binding takes Shift from argument 3; Alt/Ctrl behavior is
handled earlier by WorldView. A swap, queued/group/distant move, explicit
embark/disembark/route, city attack/bombard, air action, war declaration,
gift or compound mission is not covered by the three bounded mappings.
The 26 ABI gaps identify the required engine follow-up; they are not a
request to add a generic unvalidated command escape hatch.

PLACE_UNIT deserves separate treatment: the examined VP handler has the
ejection send commented out, and CP additionally references `unitPlot`
without a local definition. Do not manufacture a successful ejection or
invent a UI.EjectGarrison provider. Confirm the live route and report it.
VP SEALIFT is referenced in source but absent from the pinned InterfaceModes
table; resolve that source/data mismatch instead of adding a guessed row.

Gate: real command/effect/refusal evidence for each enabled bounded route,
plus separate native comparison. Unsupported reached native interactions
block full conformance; fake success or disabling them is not acceptance.
No orders are permitted in the static Astra base-capture procedure.

## 8. Execute declared acceptance and report honestly

Run actual vector behavior, not just the JSON validator. Report PASS/FAIL/
NOT RUN for every applicable case; retain unknown-rule gates separately.
Run default 791 and 3D 303 validation/self-tests unchanged as regression
checks. Existing behavior runs should follow the merged client task's
required checks; do not relabel schema checks as runtime tests.

Use the P2 primary strategic reference, sealed whole-client region union,
independent load repeat and A6 pipeline record from `sv-contract.md` and
`c6a-unresolved.md`. Reuse exact M1/M2 tolerances. Compare map/minimap,
world anchors/help and HUD including translucent composition. Record clock,
animation, selection, camera and option state; do not widen masks or move
the goalposts after seeing a diff.

Deliver execution, repeatability, conformance and coverage separately.
An implementation checkpoint can be complete while native acceptance stays
NOT READY/NOT RUN. Explicitly list ABI gaps and every active UNKNOWN gate.
This handoff does not authorize the implementer to inspect private analyst
artifacts or independently launch the original game.
