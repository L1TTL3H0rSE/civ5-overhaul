# C4c — remaining measurements and A6 capture requests

**ANALYST under 14a; C4d receives client/spec only.** Every UNKNOWN below
has a concrete observation target and a stopping condition. No runtime
measurement, GPU capture, game/engine execution or live-process memory read
was performed by C4c. Resolved static rules are in c4c-contract.md. The
proposals do not grant C4c or C4d permission to run the original EXE.

## Priority and answer classes

| Proposal | Owner/dependency | Still UNKNOWN | First consumer |
|---|---|---|---|
| MEASURE-C4A-SOURCES, retained | Native observer/Astra; qualified source registry | Actual evaluated import rows/order, concrete 24 winners, 47 path evaluations, include enumeration | C4-SOURCES-09; seven paired-Lua failures and four XML collisions |
| MEASURE-C4C-SHARED | Same observer | Actual Common package activation, rank and XML/Lua override policy | C4-SOURCES-12; four Shared context attempts |
| MEASURE-C4C-PHASE | CL4 plus independent native phase reference | Actual before/after-load objects, seed values, minimap cache and emission timing | C4-PROVIDERS-09; C4b questions 1–3 |
| MEASURE-C4C-METER | A6 GPU capture, decision 63 | Radial coverage, UV/shader interpretation, shadow and compositing | C4-WIDGETS-15; C4-PROGRESS-11 |
| MEASURE-C4C-TEXTBUTTON | A6 GPU capture, decision 63 | Input-state style/tint/layer changes and final pixels | C4-TEXTBUTTON UNKNOWNs; GoldenAgeString |
| MEASURE-C4C-INLINE | Native text/layout observer plus A6 | Actual font/mapping winners, mixed-line layout and pixels for the 256 occurrences | C4-GLYPHS-06 |
| MEASURE-C4C-FLIP/RADIO/HOVER/REPLAY | Native control/input observer; A6 for draws | Remaining control-specific timing/input/raster/returns | C4-WIDGETS-04/08/11 and raw Radio input |
| MEASURE-C4C-ENV | Native Lua observer plus CL4 attachment | Cross-load reset/rebinding and contexts outside the bounded shared generation | C4-ENV-04 |
| MEASURE-C4C-AUTOSIZE | Only if C4d reaches the excluded receiver/input class | GridButton, Full-size cycles and other uncontracted sizing routes | C4-AUTOSIZE-04 |

CL4 engine delivery and independent native measurement answer different
questions. A working client bridge is not evidence of the original frame's
phase or source order. Original-client observation requiring a new Lua hook
or probe must use a separately owner-authorized observation mechanism; do not
edit installed XML/Lua or inspect process memory to implement these proposals.

## A6 request: common capture envelope

A6 is the capture actor under owner decision 63 and its own brief. Use the
owner's original game/mod configuration and the already authorized native
reference route. Keep the actual client area/viewport, UI scale, render-target
size/format, DPI and MSAA/sRGB state in the record; C4b's candidate P2 was
3834x2120 at scale2, which is not proof of native viewport dimensions.

For each capture retain UTC, EXE/DLL identity, selected source/asset identities
when observable, load/turn phase, pointer/input state, complete lossless final
frame and the capture-tool file/hash. Keep private GPU captures, resources,
shader artifacts and event details in A6's ignored analysis area. Publish
only clean behavioral observations, hashes and approved image comparisons
for the implementer. Do not put shader/decompiled code or native addresses
in client/spec.

Find the exact target draws by resource identity, geometry and input change;
do not assume a C4b rectangle identifies a native draw. Record render target,
viewport/scissor, vertex/index ranges and topology, position/UV/color values,
shader identities, constant inputs, bound textures/mips/formats, samplers,
blend/depth/stencil/raster state and parent opacity. Use GPU event identifiers
only inside the private capture record. Preserve draws immediately before
and after the target to expose compositing/order. Do not infer CPU callback
order from the GPU event sequence.

## MEASURE-C4C-METER — exact A6 request

Primary inputs are the installed
`game/Assets/UI/InGame/WorldView/MPTurnPanel.xml:29–30`:

| ID | Exact XML inputs |
|---|---|
| EndTurnTimeMeter | Meter, Size100x100, HasShadow=1, Color=White.255, ShadowColor="0,0,0,100", Texture=TimerMeter.dds |
| EndTurnTimeMeter_TurnEnded | Same geometry/color inputs, Texture=TimerMeter_TurnEnded.dds |

C4b reported both controls in all three render attempts, but that is not
evidence that either native control is visible in the owner reference. First
record native visibility and whether a draw is submitted. If naturally hidden
or unreachable within A6's authorized route, report **NOT RUN for these IDs**;
do not force visibility, change multiplayer mode or alter percent fields.

A useful additional existing Meter, if visible through ordinary UI, is
`mods/(1) Community Patch/Core Files/Overrides/TechPanel.xml:38`, ResearchMeter:
Size220x220, Texture=TechPanelMeter.dds, HasShadow=1, Color=255,255,255,255,
ShadowColor=255,255,255,100. Capture it as a separate input, not a substitute
PASS for the two MPTurnPanel controls. Source hashes are in the C4c index;
resource bytes may come from an archive, so retain the resolved resource
identity as well as the XML texture token.

Required observations:

1. Identify all right/left foreground and shadow submissions and their order.
   Record both progress inputs if the authorized observation route exposes
   them. If only GPU constants are available, publish those observations and
   leave Lua percent values UNKNOWN rather than reverse-fitting pixels.
2. Recover each half's input geometry, crop/window, UV transform and actual
   sampled region. Distinguish zero-progress submission from zero visible
   pixels. Check the half-turn transition only at naturally available values;
   values 0,0.25,0.5,0.75,1 remain test targets, not permission to inject state.
3. Identify the complete bound shader/pipeline and whether coverage is made
   by geometry, clip/discard, texture alpha or a combination. Record sampler
   addressing/filtering, texture alpha convention, blending and target space.
4. Measure shadow RGB/alpha and separate shadow progress. C4-WIDGETS-12 says
   ShadowColor is not read on this path; distinguish the default ShadowAlpha
   0.5 from primary alpha, ancestor alpha and the ignored XML value.
5. Export lossless reference regions with their background, plus draw-support
   and coverage masks derived from the capture. Compare the two textures
   separately. Explain any overlapping sibling/child contribution.

Deliver an observation table per control and available progress state, with
raw-capture hash, resource/shader/state identities, geometry and coverage.
One capture may establish the pipeline; it cannot prove all percent states,
odd-width rounding or resize behavior. Keep unobserved cells NOT RUN.

## MEASURE-C4C-TEXTBUTTON — exact A6 request

Primary source is
`mods/(3a) VP - EUI Compatibility Files/ImprovedTopPanel/TopPanel.xml`.
GoldenAgeString at :84 inherits TwCenMT16/Base from :2 and begins with
`[ICON_GOLDEN_AGE]`; its runtime Lua text can differ from the XML. Record the
actual text at the captured phase. C4-GLYPHS-01/02 resolves missing-style
fallback and the dedicated icon path; this request targets remaining state
and pixel behavior, not another missing-Base exception.

Capture ordinary idle, pointer-over and pressed-without-activation states
of this actual control where A6's normal UI route permits. Release/cancel
outside the control as appropriate to avoid committing its click action.
Record input coordinates/time and whether a popup/tooltip overlays the target.
For disabled behavior use only a naturally disabled control/state; otherwise
mark disabled NOT RUN. Do not synthesize disabled values or rewrite Lua.

Use these existing comparators only if they are actually visible/reachable:
SciencePerTurn (:41, BranchAlpha=1.5, Color=Science), GoldPerTurn (:76,
BranchAlpha=1.5, ColorLayer0=255,235,0,255) and ClockOptionsPanelClose (:21,
TwCenMT14, FontStyle=Shadow, MouseOverStyle=SoftShadow). The full source
identity is in the index. These deliberately distinguish base color, explicit
layer override, parent alpha and mouse-over style; do not assume they render
identically to GoldenAgeString.

For each state, record the selected main/icon font resources, glyph quads,
style layer count and ordering, per-layer tint/opacity, alpha inheritance,
shadow offsets and blend/sampler state. Determine which layer setters and
state changes affect ordinary glyphs versus icons. Record return-to-idle
behavior after pointer exit/release. A final screenshot alone cannot identify
state precedence or whether layers were omitted.

Deliver a per-control state matrix and clean rules with provenance. If press
or disabled is unavailable, leave that cell NOT RUN. Export a lossless crop
with enough neighboring pixels to account for icon overhang/shadows. Keep the
full frame and underlying background for compositing; never tune candidate
alpha/font offsets to the crop in lieu of a rule.

## Source and Shared observations

For MEASURE-C4A-SOURCES record, at the actual native activation boundary, the
ordered `EvaluatedPath` rows produced for Activated=1/Import=1, success/failure
of each individual registration, normalized basename key and final selected
path/hash. Include active package/mount order and include's actual enumeration
sequence. Map every one of the 24 collision groups and 47 missing declarations
in c4c-frontier.json to its native row or an explicit NOT PRESENT/UNKNOWN
disposition. A read-only snapshot of a copied database can establish row
contents, but an unordered SQL result from another session is not the native
activation transcript. Copy/hash a database before parsing it; never alter
the owner's Activated flags.

For MEASURE-C4C-SHARED include Shared's package eligibility/activation, Common
mode directory choice, exclusions, insertion priority and per-file replacement
policy for XML and Lua. Resolve both ConfirmKick companions and both
ChangeSmtpPassword companions, including C4b's path without Multiplayer.
Test all four context requests retained in the inventory. Static rule -10
establishes the indexing route without proving these session selections.

If no authorized hook can report these values, retain UNKNOWN and describe
the missing observation capability. A GPU capture or a successful candidate
source fallback is not a substitute.

## Provider/load phase and environment probes

MEASURE-C4C-PHASE requires a phase matrix: available menu subsystem before
load, core/runtime attached before in-game contexts, first accepted loaded
frame, and selection change/unload only if the observer's brief authorizes
them. Record actual loaded/turn state, Lua return arity/types, nil versus live
Deal/Unit/City, selection/delayed-death inputs, PreGame seeds and minimap cache
availability. Record request, native event emission, queue drain and Lua
delivery as separate ordered observations. Track resource publication and
invalidation; never compare opaque handle numbers across independent runs as
if they were stable IDs. Capture notification initial population separately
from transport. CL4 owns real bridges and their lifetimes.

The before/after algorithm is resolved, but cold values are not. Invalid
subsystem dereferences are not required test stimuli. A seed value with the
unsigned high bit set needs a separately authorized safe provider test to
settle integer conversion; do not mutate the owner's current seeds. Actual
T128-versus-resumed-T129 first-frame choice, full engine event ordering and
minimap/world compositing retain the existing A5/C4a gates.

MEASURE-C4C-ENV is now narrower than C2-ENV-06. Within one valid cached
GameCore generation, identity is BINARY-resolved. To test reset boundaries,
an authorized Lua observer should compare rawequal in two exposed contexts,
write a disposable uniquely named sentinel field, compare a nested guard
reference, locally rebind one global, restore/remove the sentinel, and observe
actual destruction/recreation/unload boundaries. Record whether the cached
generation changed. Test FrontEnd/nonexposed contexts separately. Do not
prepopulate EUI/VPUI or treat _G/LuaTypes/userdata/GC identity as resolved.

## Other control proposals

| Probe | Exact retained stimulus | Required observations and limit |
|---|---|---|
| MEASURE-C4C-FLIP | UnitPanel.xml:29 PromotionAnimation; CityView.xml:255 anonymous purchase FlipAnim | Record time/delta, frame/source window, visibility and phase through ordinary start, pause/loop and hide/re-show. Explicit SetFrame arithmetic is resolved. Sample frame-boundary rounding separately; do not assume phase-to-frame uses floor. Do not trigger a gameplay purchase solely for this test. |
| MEASURE-C4C-RADIO | All 35 diagnostic controls identified in c4c-frontier.json | Compare short same/different groups in one/two contexts, XML initial check, programmatic setters, ordinary mouse/keyboard changes and callbacks. Static vectors cover non-reentrant setters with at most one checked peer. Record receiver/peer callback order, Void1/Void2 and pixels. Reentrant callback/group mutation needs a separately authorized probe. |
| MEASURE-C4C-HOVER | The 18 SocialPolicyPopup HideOnMouseOver groups, exact attributes/source lines in inventory | Record initial own Hidden versus hover suppression, pointer enter/exit, parent/child hit testing, overlap, callbacks and disabled/hidden transitions. Establish when suppression changes relative to callbacks/draw. Structural flattening alone is resolved. |
| MEASURE-C4C-REPLAY | ReligionOverview.xml:334 ReligionMap, Lua:142 SetMapSize(w,h,0,-1), :866/:905 SetPlot | With an authorized observer record Lua return arity/value, optional arguments actually passed, dirty refresh, grid/resource dimensions, terrain/color inputs including r=-1, plot-to-pixel mapping, shader/alpha and final pixels. No gameplay plots may be mutated. Invalid coordinates/dimensions need a separate disposable probe. |
| MEASURE-C4C-INLINE | All 256 retained occurrences / 85 context-ID keys | Record actual selected mapping/font, final text, line pens, wrap/truncation/LeadingOffset and glyph geometry. Sample GoldenAgeString first, then distinct font/size/multiline/hidden/anonymous classes. Retain an outcome for every occurrence; a class sample does not prove every control. |
| MEASURE-C4C-AUTOSIZE | Only newly reached GridButton/other receiver or Full/cyclic-size case | Preserve exact receiver, arguments, child measurements/anchors and before/after dimensions; obtain a new bounded rule. Existing Grid vectors must not be stretched to cover it. |

C4b also retains one Locale/XML.String diagnostic and ordinary Lua/include
failures. The new contracts do not certify their disappearance. C4d should
record newly exposed callsites after the earlier barriers are removed.
No proposed measurement here changes the frozen acceptance regions, installs
probe code, patches an EXE, bypasses CEG or authorizes a gameplay state edit.
