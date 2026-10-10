# C4a unresolved evidence and Astra measurement proposals

ANALYST C4a. **First contract pass delivered; native M2 acceptance NOT RUN.**
UNKNOWN is an evidence gap, not an expected return value or permission to
install a success stub. The listed source envelopes are measured; runtime
selection, reachability, visibility and the engine event sequence are not.

## Measurement authority and shared record

All real-game proposals below belong to an authorized Astra session **only
when the owner is away**. Follow the M1 A4b-style capture/restore procedure in
`m2-hud-contract.md`. This analyst session must not launch a game or engine,
modify installed Lua/data, patch/inject hooks or read live process memory.
No such action is implicit in the word "trace" below.

Before a trace-dependent proposal, identify an already available approved
read-only observation surface and show that it exposes the requested fields.
If none exists, mark **mechanism BLOCKED** and return a concrete proposal to
the owner; do not quietly use a more invasive route. Existing CL0 Lua.log,
CL1 counters and screenshots cannot supply missing event payloads or context
creation order. A replacement-client trace is diagnostic, not native evidence.

Every result needs input save SHA256, active profile/core/data identity,
source hashes, UTC timestamps, target phase/turn/date, observer/tool version,
artifact hashes and limitations. Use source identities and opaque object
tokens, never binary locations. Keep emission versus delivery and source
declaration versus runtime state separate. Repeat phase/sequence measurements
on two loads; do not sort disagreement away. Preserve original saves and
protected configuration/fixture/reference hashes.

## Blocking questions and exact deliverables

### MEASURE-C4A-SOURCES — active roots and every created context

Refs: C4-LOAD-10; `m2-source-profile.json`, `m2-contexts.json`.
The snapshot has nine Enabled, zero Activated mods, historical CL0 lists nine
active, and some ModFiles rows name stale paths. Different-byte CP/VP imports
(notably WorldView.lua) have unknown relative registration order. Native
IncludeFileList bucket order and mount flags are not recoverable from sorted
file paths. Shared VPUI_common's first parent and pre-existing EUI state
depend on the actual preceding load route.

Capture selected UI set/platform, eligible mounts and flags, activated
versions/import order, each evaluated addin path, include candidate order and
each actual include request/result. Record every context creation and paired
XML/Lua path+hash with parent, creation ordinal, defer state, source error
and destruction. Include pre-existing ToolTips, the two missing VPUI_loader
attempts, application loading/leader/waiting roots, shared contexts and dynamic
addins. Compare the 183-instance declared graph without assuming it is the
entire native application graph. Return ordered source/creation JSON and
explicit absent/extra/alternate rows. UI selection screenshots support
profile identification but cannot by themselves resolve mount order.

### MEASURE-C4A-FRAME — which first HUD is actually available

Refs: C4-STATE-14; acceptance §§1,3,7. The requested input is T128/800 BC;
CL0 recorded T129/775 BC after the saved AI remainder, and dismissed France/
Venice diplomatic screens before its screenshot. No existing artifact proves
an untouched static T128 frame with no selection/modal window.

Capture the transition from loading to the first HUD presentation, including
automatic turn/date changes and dialogs, without issuing orders, ending a
turn or dismissing a choice. Record selected unit/city, active player,
interface mode, city-screen state, strategic/render mode, restored camera,
hover/modal state and a complete final visible/hidden context/control list.
Determine whether the requested state is reachable by verified non-gameplay
deselection alone. Return a phase timeline and candidate reference frames.
If T128 is never presented as requested, report that mismatch for an explicit
acceptance decision; do not silently substitute T129/T139 or edit/freeze the save.

### MEASURE-C4A-EVENTS — engine emissions, deliveries and first updates

Refs: C4-EVENT-09/10; `m2-event-sequence.md` and the 1,614-site source ledger.
The full engine-fired name/order/multiplicity/payload sequence is UNKNOWN.
Consumer signatures, subscriber order and aggregate counters do not determine it.

Use the complete trace schema and interval in `m2-event-sequence.md`: before
in-game environment registration through the accepted first HUD and two more
frame boundaries. Record producer class, queue/immediate route, typed payload
including nil positions, context/listener identity, delivery ordinal, errors,
SetUpdate/show-hide execution and presentations. Cover load-complete,
active-player, dirty/turn/blocking, notification, selection/view and minimap
events, including ones no visible panel consumes. Return raw ordered traces,
repeat-load comparison and only evidence-supported invariants. Separate
native Lua transport arity resolved statically from actual loaded payload
values and emission timing, which still need observation.

### MEASURE-C4A-CORE — actual Lua/C++ boundary and CL2 coherence

Refs: C4-CORE-08/09; `m2-gamecore-calls.json`, receiver gaps, native DLL ledger.
File-level aliases and compiled-conditional registrations are not an exact
executed or compiled binding set. CL1's 340 client-only C++ difference is not
a HUD-only list; its initial interval includes automatic AI work.

Attribute entry/return to source context/callsite and load phase, retaining
registered symbol, receiver type/core identity, argument/result count and
errors. Resolve ambiguous receivers, dynamic member names and inherited
object methods against the actual build. Attribute core-to-EXE callbacks and
shared/client-only C++ paths without counting a nested core call as another
EXE call. Return exact first-frame binding/callback sets separately from
later hidden-screen potential. For CL2, verify same-process registration,
Lua ABI, object lifetime/nil pushes and loaded data/save identity through
its own authorized implementation checks; x86 source/CL1 does not prove x64
parity. No gamecore behavior is to be reimplemented in C4b.

### MEASURE-C4A-API — remaining EXE providers

Refs: C4-STATE-13; 830 expressions / 5,143 source sites in
`m2-exe-api-calls.json`. Exact C2 and C4 rules resolve only their named paths.

For every actual load/first-frame call not covered by an exact rule, capture
name, caller, arguments and complete returns/errors/side effects. Include
UI deal/notification helpers, input modifiers, options, ContextPtr/control
methods, world-view/camera/plot conversions and opaque texture operations.
Include hidden/world-owned context execution even though their pixels may be
excluded. Return an API-to-rule/gap table and prioritize actual blockers.
Member reads that capture a function must not be reported as calls. Optional
features cannot be disabled to avoid reaching an unresolved provider.

### MEASURE-C4A-STATE — actual options and selection predicates

Refs: C4-STATE-07–09/11/13. Cold-menu settings are not loaded-game return values;
the EUI option database is a persisted snapshot. Busy state is thread/provider
dependent. Owner-specific icon overrides and userdata routes remain incomplete.

Record loaded UI/OptionsManager/EUI values consumed at initialization and first
updates, input/selection state and IsGameCoreBusy across the observed phase.
For reached unit icon calls, record numeric/object route, owner, resulting
index and atlas. Compare with data rows without substituting default portraits.
Do not change owner settings to create a simpler profile. Return typed provider
results with their phase and provenance, not a bag of constants to hardcode.

### MEASURE-C4A-MINIMAP — metadata, handles and frame/content separation

Refs: C4-MINIMAP-07; C4-STATE-05. The request path and Lua consumer are known;
actual dimensions/padding, resource lifetime and delivery timing are unmeasured.

Record RequestMinimapBroadcast and every corresponding delivery through the
accepted frame, dimensions/padding, stable opaque handle identity, subsequent
updates and context/resource teardown. Record strategic/list selections and
the exact `Minimap` content rectangle independently of MiniMapGrid, trim and
buttons. Do not treat the XML default as a measured event or fabricate a
successful handle. Return metadata/lifetime trace and pre-diff control bounds.
The rendered terrain stays on the map line.

### MEASURE-C4A-ASSETS — runtime subset and unresolved references

Refs: `m2-hud-assets.json`, `m2-hud-formats.json`. The union is a hashed source
and cached-atlas envelope, not a runtime file-open trace or minimal closure.
There are 14 unresolved reference occurrences, including tutorial includes,
IntrigueHelper/RSD_Utils, optional specialist art, BC-tagged Blank.dds's missing
index and ExpScen_CivSymbolsWhite256. Some may be unreachable or optional, but
absence alone does not prove that.

Capture logical request, winning file/package entry+hash, requesting source
and failure/success through first frame. Include dynamic atlas row, size,
portrait index and icon-font choice. Resolve each missing occurrence at its
actual branch, recording expected include no-match versus execution error.
Return runtime subset separately from hidden-context/later-callback closure.
Flag any new header/format outside the existing contracts; never substitute art.

### MEASURE-C4A-PROGRESS — remaining draw and edge behavior

Refs: C4-PROGRESS-10/11. Finite-input setter arithmetic and bounded direction
parsing are resolved. Full Meter raster/shader, TextureBar crop/shadow pixels,
initial defaults, resize/reanchor interactions and borderline/non-finite
inputs are not comprehensively contracted.

Prefer further bounded static-area analysis where it can resolve these rules.
For an authorized native control observation, identify the exact installed
control path and capture before/after geometry, supplied values and pixels
without editing installed XML/Lua. Separate current percent from next/shadow
percent. Include the real 4x30 TopPanel bars and odd resolved extents if an
approved observation surface can supply them. If it cannot supply synthetic
stimuli, do not claim those tests ran. Return specific remaining rules/vectors
and pixel evidence; arithmetic-only tests do not prove rendering.

### MEASURE-C4A-CONTROLS — additional controls and instance state

Refs: C4-PROGRESS-12; C4-TEXTBUTTON-05/06; C2 exact rules.
TextButton XML color/font setup is bounded; full current-state/style rendering,
RadioButton, FlipAnim/SlideAnim and hidden-screen Line/ReplayMap behavior may
exceed existing coverage. A supported XML tag does not prove its methods work.

Inventory actually instantiated types/methods and static state; isolate the
uncovered behavior by named control and exact caller. Use further static
analysis or an approved native observation mechanism for hover/pressed/
disabled/style and animation state. Return state/draw/lifetime rules with
evidence. Do not open an editor, change gameplay or introduce a new native
test harness under the analyst authorization. Hidden handlers still need
execution coverage even if their eventual screen is outside this milestone.

### MEASURE-C4A-REGIONS — physical geometry sealed before comparison

Refs: `m2-hud-regions.json`, 1,624-node control declaration ledger.
Region membership is predeclared; actual instance/visibility-dependent physical
geometry is not yet sealed. Ten named groups do not imply ten rectangular crops.

At the accepted native state, resolve expected control geometry, visible
instances, clipping, glyph outlines/shadows and overlapping frame adornments.
Use the declared source identities/C2 rules and independent native observations,
not the candidate renderer's errors. Seal region rectangles/draw supports and
hash before any image diff. Cover every baseline-visible screen HUD draw,
including conditional IGE/transient treatments. Unexpected popups or unresolved
geometry block acceptance; they are not reasons to shrink membership.

### MEASURE-C4A-COMPOSITE — translucent HUD over an independent world plate

Refs: acceptance §6; C4-MINIMAP-08 and C4-PROGRESS-11. Even inside a screen-only
region, translucent RGB depends on the world beneath it. A flat background
cannot establish native composited parity.

First establish an approved, reversible native UI-visibility route that can
produce an independent world-only plate with identical camera/world phase,
or an authorized native HUD-layer reference. No such route was verified here.
Return proof that geometry/state remained unchanged, plate/layer hashes and
compositing assumptions. If neither route exists, full HUD pixel acceptance
is **BLOCKED**, while behavior/geometry checks can still report separately.
Never use the HUD-bearing reference as its own backplate, infer covered world
pixels or remove translucent pixels after seeing differences. This gate does
not expand M2 into implementing a 3D renderer.

### MEASURE-C4A-TIME — stable clock and animation phase

Refs: acceptance §6; EUI Clock=1 snapshot. Clock/alarm strings, blinking
end-turn treatments and animations may change between samples.

Capture three cursorless P2 PNGs at least 500 ms apart with wall/UI time and
animation phase. Determine whether all declared regions satisfy the stable
frame criterion and how the candidate receives the same temporal input under
existing time rules. Report NOT STABLE when it changes; do not mask/disable
clock or animations, freeze native time or weaken tolerances. Any necessary
phase-specific acceptance refinement must be explicit before comparison.

## What this pass does establish

Source/file hashes, declarations, cached data and callsite envelopes are
measured. New bounded BINARY rules have private area evidence and clean
behavioral statements. Existing framework contracts and 707 vector bytes
remain intact. New vectors validate schema/references; no original-client
runtime, implementation behavior, repeat-load parity or M2 pixels were tested.
The above proposals preserve those distinctions for C4b and Astra.
