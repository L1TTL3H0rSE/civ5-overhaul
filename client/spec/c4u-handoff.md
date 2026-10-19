# C4u — ordered implementer handoff

**ANALYST 14a; 13 handoff items, 21 gap groups.** Implementation is not part of
C4u. Consume this file, [phases](c4u-reference-phases.md), the
[gap descriptions](c4u-hud-gaps.md) and [machine-readable registry](c4u-hud-gaps.json).
The registry exports source identities, control declarations, provider names,
historical failure receipts and capture hashes. An implementer does not need
access to original-game pixels or analyst scratch. Native comparison belongs
to an authorized analyst/Astra measurement, which returns geometry, hashes,
observations and verdicts through `client/spec`.

Decision 111's implementation order remains **C7d-r2 → C5g → C4u implementation**.
This analytical package does not start or interrupt those tasks. Do not use
concurrent A6/C7d processes, windows, outputs or new measurements as an implicit
qualification. The owner-planned 4K reference after the monitor returns is a
future opportunity, not authorization for a capture in this task.

## Starting facts and acceptance boundaries

- Native A5 loads the exact T128 save, briefly shows NEXT TURN, automatically
  resumes AI, then stops at France. There is no observed settled idle T128.
  R1 is the first available HUD target; R2 is the first available leader target.
- All six required native reference PNGs are R2. Load-2 `early-1` supplies the
  cursorless R1 HUD; `early-2/3` show processing. Their profile is 1914×1051,
  scale 1, DPI 96. Native P2 (3834×2120, logical 1917×1060, scale 2, DPI 144)
  remains NOT RUN. A 3×9 logical-unit viewport change is not a rendering defect.
- The final C4t ledger is **117/125**, eight remaining. C5f is **119/125**, six
  remaining: 1, 7, 20, 35, 76, 110. C5f gains 16/71/104 and loses 1. Both have
  **19/21 selected addins complete**, with 139 CameraView and 149 YnaemInGame
  failing. IGE 152 is deliberately unselected, not a missing A5 feature.
- NotificationPanel 16 already completes in C5f. InfoAddict, Squads and Vassal
  Overview already complete as addins. Their missing pixels require lifecycle,
  table/parent, layout and render receipts; completion alone is insufficient.
- C4t BuildIcon, MovementPip and Mission controls already have texture bindings.
  Green gears / absent pips / a bare mission counter do not prove absent core
  data. C4t's clock already updates; its capture time differs from A5's.
- Small R2 rows beneath the major portraits are associated with MinorStack by
  source/geometry. A5 has no typed notification trace. Keep G04 and provisional
  G05 separate until an authorized measurement resolves their membership.

## H01 — pin the baseline and retain M1

Before implementation, record client/core/source/data identities and phase
inputs. Keep the existing contracts, vector inventories and owner configuration.
Use the historical C4t/C5f baseline only as the stated starting evidence:

| Gate | Required receipt | C4u status |
|---|---|---|
| M1 behavior | 707/707 plus existing self-test on the implemented build | Historical C4t/C5f PASS; NOT RUN here |
| M1 P2 menu | Exact unchanged `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d` | Historical receipt; original image not rehashed here |
| M2 execution | Per-ID 125-context ledger and selected-addin registration/chunk/init/callback/teardown receipts | 117/125 C4t; 119/125 C5f, no fresh run |
| C4s progress | Preserve 136 PASS / 0 FAIL / 5 NOT RUN and qualified AlphaMeter/TextureBar behavior | Historical, not whole progress-control acceptance |
| SV behavior | Retain 915 PASS / 22 FAIL / 131 NOT RUN, identifying each unchanged failure | Historical; do not relabel all as PASS |
| Broad native contract ledger | Preserve 1606 PASS / 1 FAIL / 233 NOT RUN and its known ModsDB identity failure | Historical C4j-family boundary, not schema results |
| Schema/reference suites | All 13 suites and all 13 self-tests remain PASS | Executed by C4u; see validation below |

Do not rerun the original game to establish this client baseline. Any client or
core execution belongs to the implementer's separately authorized slot and
scope. C4u itself ran neither. Failure to preserve M1 stops acceptance of the
affected implementation change; a higher context count is not a waiver.

## H02 — integrate the phase and first-decision boundary (G01–G02)

Start with the C5g integration outcome, not a new hardcoded diplomatic screen.
C5f on pinned CL10 reached `InfoTooltipInclude.lua:4482` and refused
`Player.GetOpinionTable` during pending. It answered **0/2** original decisions
and performed **0/5** original R129 actions. CL11's engine-side admission is
not proof that C5g completed the unchanged original callbacks; obtain its
actual integration receipts. AI-progress callbacks also exposed
`Player.IsObserver` in TopPanel/TechPanel. Preserve phase-specific permissions.

Build/retain original ActionInfoPanel and TurnProcessing event handling,
DiscussionDialog text/layout, popup ownership and focus. Distinguish the
observed automatic load remainder from CL8's explicit `end_turn` probe. Do
not click NEXT TURN or suppress AI to manufacture an R1 reference.

Exit gate: first available R1 and R1-prime are identifiable without gameplay
input; R2 shows speaker 9 / state 12, Napoleon the Mighty of France, FRIENDLY,
the recorded Netherlands message and only Back. C5e remains authoritative:
Back calls `UI.RequestLeaveLeader`, no `FromUIDiploEvent`, and the recorded
answer is `1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -`. A5 did not execute
it. A partial callback must never authorize an answer. Original-control
answer execution and later R129/H130 parity belong to M3 acceptance, not to
the existence of a dialog image.

## H03 — restore the civilization ribbon first (G03–G04)

This is the largest missing screen-HUD structure. Carry the C5f proposal
provider fix into context 16, then inspect its actual result: source EUI
options, busy/met/alive gates, instance creation, score sort, parent, clip,
font/texture bindings and render submissions. C4t's `UI.HasMadeProposal`
failure may occur after some instances have already been created; do not
assume that fixing the return value alone finishes the ribbon.

Use LeaderButtonInstance and CityStateInstance, not new bespoke panels. Major
rows use 64-unit portraits at a 60-unit step; minor rows use 32 units. Retain
score/treasury/trade/resource/relationship children and the scrollbar. Major
sort is team score descending, player score descending, then player ID
ascending. Minor sort is friendship descending, distance ascending, ID
ascending. Membership comes from providers, not the observed counts.

The R1 path can be built independently of H02's completed leader rendering.
The R2 exit gate additionally requires the original CivPanel reparenting,
top offset 0, full leader-mode height budget and survival above the scene.
Use G03/G04 formulas for FHD and P2; no hardcoded 14-row or pixel-width layout.

## H04 — establish notification ownership and replay (G05)

Instrument the implementer's own event delivery and source controls: seven
NotificationAdded values, native ID, type, bundle key, selected instance,
rebroadcast, removal and visible parent. Keep SmallStack/BigStack separate
from MajorStack/MinorStack. Prove that rebroadcast is not duplicated or lost
around active-player and phase changes.

Exit gate: exact typed membership and source rendering when evidence admits
notifications. Without a native typed list, the A5 notification comparison
stays UNKNOWN. Do not create notification payloads from city-state icon
shapes or force an empty/native-hidden stack to become visible.

## H05 — recover city and unit artwork (G06–G08)

Follow one already-bound image through its entire path: provider tuple →
GameInfo/IconTextureAtlases → asset identity → logical atlas reconstruction →
UV → resolved control rectangle → draw order/alpha/clip → resulting pixels.
Start with Rome's WonderAtlas512 BuildIcon, then Antium/Cumae, MarcPips and
UnitActions360. These source controls already exist in C4t; avoid duplicate
widgets or fallback textures that hide a failed resource.

Respect C2-TEXTURE-02: atlas offsets are logical texels, not UI-scaled or packed
header coordinates. MarcPips' 116×16 packed storage does not define its usable
32-pixel cell atlas. Preserve C4s meter semantics and the existing production
values. Resolve the missing DATA identity for VPBuildingAtlas2_064 explicitly.

Exit gate: three correct production portraits, phase-correct movement pips
and mission artwork beneath countdown 3, with source size/offset and no
numeric-provider regressions. Emit resource/UV/draw receipts before deciding
whether the defect is asset loading or composition. Do not enable the hidden
GrowthMeter/HealthMeter as a substitute.

## H06 — fix city-ribbon text layout (G09)

Keep the source top/lower stack centers 20 logical units apart and use the
native font metrics, inline icons and C4q recalculation rules. Preserve the
CityQuests happiness/resource-demand marks, city focus/status flags and
120-unit name truncation. Source geometry and real text metrics determine
layout; per-city manual offsets do not qualify.

Exit gate: Rome, Antium and Cumae labels/counters remain readable, correctly
ordered and non-overlapping at both logical viewport sizes. Native exact
control bounds are still a later measurement; record the client's bounds now.

## H07 — complete and sort the original action-row entries (G10–G13)

Trace the shared mutable AdditionalInformationDropdownGatherEntries table,
listener registration and refresh order. InfoAddict 151/Hooks 182, Squads 147
and VassalageOverview 146 must contribute their original entry and callback.
NotificationPanel's dynamic DiploCornerButton instances own the resulting
icons. Do not unhide the separate static VassalButton or append a hand-built
toolbar after Lua execution.

For A5's state the source-resolved left-to-right labels are: Corporations,
Demographics, Diplomacy Overview, Events Overview, Info Addict, Military
Overview, Notification Log, Squads for VP, Vassal Overview, Victory Progress,
World Congress. Descending tooltip sort plus a left-growing stack yields this
display order. Each cell is 45×45 at y=29; total width is 495 UI units.

Exit gate: exactly one entry per admitted item, correct resolved tooltip,
source-selected DDS and callback, no duplicate on refresh, and correct trim.
Empty text for icon buttons must obey C4o's Boolean SetText contract. If the
source option excludes an item in another state, retain that behavior.

## H08 — qualify typography, top-panel spacing and time (G14–G15)

Keep the equal top-panel values unchanged. Fix any glyph-page, rich-text,
stroke/shadow, line-height or stack-extent mismatch at the common renderer
boundary, then check its effect on H06/H07 and the discussion overlay.
Use the game's own 1x pages at FHD and the existing qualified scale/font rules
at P2. A substituted system font or rescaled screenshot is not acceptance.

CurrentTime is already implemented and updates across a minute in C4t.
Preserve it. Record its actual format, wall-clock value, time zone and frame
UTC; no fixed-width clock string, clock mask or hidden setting is allowed.
Exit gate: source-correct metrics/content, and a stated synchronized time
input or explicit NOT SYNCHRONIZED comparison. Do not claim full RGB PASS
while clock, animation or compositor inputs differ.

**C4v contract (analyst, 19 Oct).** [C4-TEXT](contracts/C4-TEXT.md),
[c4v-text.md](c4v-text.md), suite `--suite c4v`. The exe's ggxml loader, glyph
quad/UV, chop line step `trunc((asc+desc)×1.2f)` and per-glyph advance sum
match the client (no kerning, `fudgeadv`/`originx` unread). At scale 1 the
1x pages come from `UITextures.fpk` (owner's UI_4K/Fonts is empty); P2 keeps
x2 — compare A5 only against a scale-1 render with 1x pages. At 1914×1051 the
C4q stack rules reproduce A5's Turn/Date/clock ink exactly (vectors
`c4v.top.*`). The clock is EUI `os.date('%H:%M')` (owner DB Clock=1), local
time via MSVCR90 `_localtime64`; TwCenMT16 digits are proportional, so the
clock width (37..40) shifts the whole right cluster: SYNCHRONIZED only at
equal local minutes. Rows that move P2: 0.

**Status (C5o, 19 Oct): checked by rule, PARTIAL.** Scale-1 1914×1051 render with the 1x `UITextures.fpk`
pages (private profile, UI scale from the launcher scale; P2 stays scale 2/x2): `c4v.label.date` PASS,
`c4v.top.info`/`c4v.top.diplo` 28/28 rects PASS at the clock-width shift, five counters within ±2 px PASS;
Turn/Date ink 1 px off at one edge (stroke/sampling of the shared text draw, not metrics; unchanged to keep
P2); clock NOT SYNCHRONIZED by rule (03:24 vs A5 23:54). [c5o-open-questions Q8](c5o-open-questions.md).

## H09 — carry InfoAddict into the leader screen (G16)

Deliver LoadScreenClose to Hooks, resolve the original DiscussionDialog parent
and preserve IAB_DiscussionDialog identity and callback when it is reparented.
FrameButton200 gives 200×32; R,B offset(40,40) yields FHD [1674,979,200,32]
and P2 logical [1677,988,200,32]. The native minor-row quest marks overlap its
right side; do not move it to improve the native layout without a separate
design decision. Hit-test ownership in this overlap is UNKNOWN.

Exit gate: one localized Check InfoAddict companion at R2, source z-order and
parent lifetime, no loss of Back ownership. A5 certifies normal appearance,
not clicking, hover or the destination screen.

## H10 — close or retain each M2 ledger boundary honestly

Maintain the fixed context/addin inventory and retain complete/chunk/callback
and DEFERRED distinctions. The six C5f rows still need their own evidence:

| ID | Boundary | Next dependency |
|---|---|---|
| 1 CivilopediaScreen | Non-ASCII case conversion | Integrate qualified Unicode behavior; do not narrow installed text |
| 7 CityBannerManager | GridToWorld needs loaded composed height | C6h/C6i/C6 data; never invent zero height to finish a callback |
| 20 MPList | Matchmaking.GetHostID session absence | Qualified SP session contract, not a guessed multiplayer host |
| 35 Tutorial | UI.HasAdvisorMessageBeenSeen callback provider | Engine/native-UI scope; do not remove Tutorial to improve count |
| 76 EndGameReplay | DEFERRED | Retain lifecycle status; hidden/deferred is not executed PASS |
| 110 TouchControlsMenu | DEFERRED | Same inventory/lifecycle rule |

Selected addins: 139 CameraView shares the composed-height dependency;
149 YnaemInGame requires Modding.GetInstalledMods through YnaemDefines.
Their absence is not the cause established for the InfoAddict/Squads/Vassal
icons. Do not delete addins or replace their providers with canned values.

Exit gate: every required eager context/addin has a successful recorded
lifecycle on the accepted build, or the milestone remains PARTIAL with its
exact boundary. No denominator reduction, fabricated deferred success or
unqualified API default. World ownership may keep a C6 dependency open even
though world pixels are excluded from screen-HUD M2 regions.

## H11 — seal phase-specific regions and perform acceptance

The ten existing region declarations remain unchanged. A5 supplied no sealed
geometry: every region's A5 hash is INAPPLICABLE/null. The following mapping
is coverage, **not a mask computed after inspecting errors**:

| Region | C4u coverage / phase assertion |
|---|---|
| HUD-TOP | G14/G15; R1/R1-prime text, bars, icons and clock; hidden in R2 |
| HUD-NOTIFICATIONS | G03/G04 and provisional G05; retain CivPanel across R2 |
| HUD-ENDTURN | G01; NEXT TURN versus PLEASE WAIT from actual phase |
| HUD-UNIT | G06–G09; source city/unit ribbons, no unproved selected-unit panel |
| HUD-INFO | Collapsed upper-left selector present; no invented expanded panel |
| HUD-TECH | No expanded TechPanel observed; hidden-state assertion, not loader completion |
| HUD-DIPLO | G10–G13; eleven admitted normal-state cells and their adornments |
| HUD-MINIMAP-FRAME | Existing frame/trim/buttons remain M2; G17 content is C6 |
| HUD-IGE-BUTTON | Hidden/unselected in this owner profile; no new IGE gap |
| HUD-TRANSIENT-GUARD | G01/G02; R1-prime and R2 are deliberate phase baselines, not unexpected popups to dismiss |
| C5e R2 overlay, separate from the ten HUD IDs | G02/G16 speech/title/mood/Back/companion; G03/G04 retain their original ownership |

Before comparison, produce a phase-tagged control tree with provider state,
font pages, actual parent/clip, all visible instance IDs and draw supports.
Resolve unknown geometry, then seal its JSON/hash **before** the authorized
reference evaluator compares images. Union child ornaments, translucent
treatments, glyph outlines/shadows and the declared AA rim; transparent
container bounds are not full opaque regions.

FHD A5 can test observed content, layout hypotheses and source-derived
structure. It cannot certify a native P2 pass, hover cleared, clock phase,
exact runtime membership or a stable R1 triplet. Full RGB acceptance retains
the independent world-only plate/authorized HUD-layer gate from §6. A black
world or the HUD-bearing screenshot cannot be used as its substitute.

The later authorized P2 run must sample the first available R1 and R2 phases,
retain at least three lossless cursorless frames ≥500 ms apart, report
non-stability honestly, and preserve every declared pixel/tolerance. R1 may
be shorter than that triplet: capture the transition and report R1 stability
NOT ESTABLISHED rather than pausing AI. No resampling, translation search,
blur, post-hoc masks or widened error thresholds.

Exit gate: M1 retained, honest M2 execution ledger, qualified phase-specific
state/geometry/compositing, and actual P2 comparison. A5 and this specification
do not close that milestone. Native answer/turn/save behavior still requires
its own C5e/C5g/M3/M4 gates.

## H12 — stage 3 / C6: minimap, projected attachments and hover (G17–G19)

Build the runtime minimap texture/event path first, then qualified world
projection/height and 2D city/unit/resource/yield attachments, then internal
hover/picking and its timed tooltip. Use data and source templates, not image
crops. MiniMapPanel completion does not prove a valid texture handle; source
UI geometry remains distinct from dynamic texture dimensions.

C6h height and C6i camera evidence must qualify the actual loaded map before
screen anchors can be sealed. A5's Coast/food2 tooltip does not establish the
internal hover hex, and an OS cursor outside the client does not clear it.
Exit gate: stage-specific data/state/projection and texture receipts with
FHD/P2 comparison proposals; no stage3 work is silently declared part of the
completed M2 HUD or certified by a black placeholder.

## H13 — stage 4 / S-track: world and France scene (G20–G21)

WorldView and LeaderHeadRoot are presentation/input owners, not Lua mesh
renderers. Implement the normal world and Napoleon scene through the S-track
scene/asset/camera/animation contracts. Preserve the independent C6 and C5e
interfaces. A real leader model/animation is distinct from a correct 2D
discussion and successful Back dispatch.

Exit gate: separately qualified scene appearance, camera and animated state.
Whole-image R2 differences do not measure HUD correctness: independently
recomputed first/second-frame changes are 1,134,870 and 1,410,481 pixels in the
two loads. Do not ship a screenshot or generic leader fallback as parity.

## Validation and limits of this handoff

C4u adds **zero contract vectors**. Observations and unresolved runtime state
do not justify invented executable oracles. No tool code or inherited vector
data changed. All 13 existing suites and 13 self-tests were executed with
`python -B client/tools/contract_vectors.py --suite <suite>` and the same
command plus `--self-test`:

| Suite | Families | Vectors | Schema/reference check | Self-test |
|---|---:|---:|---|---|
| c2 | 67 | 1840 | PASS | PASS |
| 3d | 8 | 303 | PASS | PASS |
| sv | 18 | 1068 | PASS | PASS |
| m4 | 9 | 191 | PASS | PASS |
| c5c | 7 | 200 | PASS | PASS |
| c4l | 8 | 222 | PASS | PASS |
| c6h | 3 | 141 | PASS | PASS |
| c5e | 5 | 112 | PASS | PASS |
| c4o | 7 | 347 | PASS | PASS |
| c7c | 8 | 277 | PASS | PASS |
| c4q | 7 | 152 | PASS | PASS |
| c4s | 3 | 141 | PASS | PASS |
| c6i | 6 | 185 | PASS | PASS |

Total: 5,179 existing vectors checked structurally; no UI/core execution.
C6i additionally checks 58 bounded arithmetic cases and its seven arithmetic
examples/rejections. These PASS results do not replace the historical live
M1/M2/SV ledgers or close any native UNKNOWN.

Final post-addendum run: 2026-10-16 21:50:28.917788–21:50:34.490977 UTC.
Unchanged validator SHA-256:
`a8128e8c7d5a80f9872a3548244817170b85dda1b9e35f6b7348d9e0f73bb773`.
Analyst receipt SHA-256 (26 commands with status/times/log hashes):
`aa81f635452b1c6ab222f1479dd09c33f18673458a183d92a66f374580ce5abf`.

Source inspection was limited to installed Lua/XML DATA and existing public
contracts/evidence. The supplied C4g private UI archive is absent; tracked
exports supplied bounded native-provider names. No executable or Firaxis DLL
was inspected. No game, engine, client, Computer Use, download, installed-file
change, save/load, input injection, push or merge occurred. Open measurements
and their owners are consolidated in `c4u-open-questions.md`.
