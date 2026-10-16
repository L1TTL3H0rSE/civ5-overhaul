# C4u — A5 reference phases and the first available phase

ANALYST under decision 14a. Implementers receive `client/spec` only. Sources
are the retained A5 run 6 observations of 16 October 2026, independently read
and hashed by C4u; no game, engine, Computer Use or binary analysis ran here.
Launch base: `d575102fdda28952450124ba7472c781d102a433`, branch `codex/C4u`.
Decision 111 and §8cd were read from main `f791d8f` after branch creation;
the worktree was not rebased and main was not changed.

**The native game never idles at T128 after this save in either A5 load.**
It presents T128 / 800 BC / NEXT TURN transiently, resumes the saved AI
remainder without an End Turn input, then waits at France's diplomacy dialog.
The visual sequence is MEASURED. Its exact engine event order and frame of
transition are UNKNOWN. A label saying NEXT TURN does not establish human
turn ownership or a stable input opportunity.

## 1. Identities and coordinate systems

Input: `AutoSave_Post_0128 BC-0800.Civ5Save`, 1,842,543 bytes, SHA-256
`613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`.
A5 used its verified private `m2ref-T128-613bc25e` copy. C4u did not load it.

The source record is `stand/evidence/a5-m2-reference.json` (schema
`A5-M2-REFERENCE-R6-1`). Files named below are read in place under
`E:\civ5-a5-20261016\astra\20261016-a5\`. This is an analyst provenance
location, not an input an implementer needs to open. No game pixels are
distributed by this specification.

| Property | A5 R6 | P2 / C4t |
|---|---|---|
| Physical client | 1914 × 1051 | 3834 × 2120 |
| Logical viewport | 1914 × 1051 UI units | 1917 × 1060 UI units |
| Scale | 1 | 2 |
| Window DPI | 96 | 144 |
| Client screen origin | (3,26) | Must be recorded for each new run |
| Language | English visible; `en_US` profile | `en_US` |
| Pointer in PrintWindow captures | Screen (362,11), client (359,-15) | Must be recorded |
| Screenshot pixels | Cursorless client-only PrintWindow | Original P2, not its preview |

A5's logical extent is derived from the recorded client rectangle and
verified scale-1 launcher branch, **not a native UIManager size query**.
The 3 × 9 UI-unit viewport difference is real. At scale 1 the game's own 1x
glyph pages apply; resizing the P2 image cannot certify those glyphs.
The two `r6-side-by-side-*.png` panels resample native pictures to 1917 × 1060
using BOX. They are qualitative comparisons only. Diagnostic numbered
`r6-12-...` / `r6-34-...` images include window chrome (1916 × 1078); their
bytes decode as JPEG despite the `.png` suffix. They establish timing/state,
not lossless client-area pixels. The nine PrintWindow images below are PNG.

## 2. Measured sequence (all timestamps UTC, 2026-10-16)

Times are observer/capture timestamps. PrintWindow rows give the interval
from capture start to completion, not a GPU presentation timestamp. Do not
convert millisecond differences into exact native frame durations.

| Phase | Load 1 | Load 2 | Meaning |
|---|---|---|---|
| R0: load requested | 20:46:02.589 | 20:53:34.434 | Load selected T128 copy; transition shots `r6-12` / `r6-29` follow at 20:46:05.749 / 20:53:37.585 |
| R0: loading/ready | Progress at 20:46:27.219; Continue visible by 20:46:48.960 (`r6-15`) | Progress at 20:53:54.047; ready check 20:54:13.153; parked-ready 20:54:42.408 (`r6-33`) | Augustus Caesar / Roman Empire loading layer over the emerging world; not HUD acceptance |
| R0 exit: Continue | 20:46:57.795, visible button click | 20:54:51.965, Return | Return maps to the same original loading-screen callback; this is not End Turn |
| R1: first captured presentation | 20:46:58.249 (`r6-16`) | 20:54:52.685 (`r6-34`) | T128 / 800 BC, NEXT TURN; observer screenshot, not proven first rendered frame |
| R1: cursorless HUD reference | No cursorless R1 PrintWindow retained | 20:54:53.353267–53.632149 (`early-1`) | Primary HUD observation, transient; right civ ribbon and city/unit ribbons visible |
| R1′: processing | Not independently sampled between R1 and R2 | 20:54:54.246048–54.509682 (`early-2`) | PLEASE WAIT; bottom banner reads Processing Turn For Player 2; coast tooltip visible |
| R1′: processing Morocco | Not independently sampled | 20:54:55.122838–55.383995 (`early-3`) | PLEASE WAIT / Processing Turn For Morocco; unit status pips blue, some treasury numbers changed; no intervening input |
| R2: first popup observed | 20:47:10.696 (`r6-17`) | 20:55:03.536 (`r6-35`) | Napoleon the Mighty of France, FRIENDLY, Back; right ribbon remains visible |
| R2: reference triplet | 20:47:11.383287–13.306789 | 20:55:04.210776–06.125196 | Six required lossless images; all show the first blocking France dialog |
| End of observation | Ordinary close requested 20:48:40.650; exit confirmation without saving 20:49:01.252 | Ordinary close requested 20:55:48.368; confirmation 20:55:57.772 | No diplomatic response, no order, no End Turn; second load was a cold restart |

`a5-m2-reference.json.loads[1]` rounds the first-HUD/popup observation to
20:54:52.684 / 20:55:03.535, while `r6-ui-events.jsonl` records .685 / .536.
This 1 ms observer-record discrepancy is retained; it does not change the
phase order. Popup onset is bounded by samples, not known exactly: load 1
after its R1 sample and by 20:47:10.696; load 2 after its last processing
sample and by 20:55:03.536. No interval is a measured idle duration.

## 3. R2 is the first M3 decision

Observed speech: “Your friendship with The Netherlands is an example to us
all, and I want to be a part of it. I hope that others will see the benefit
of such cooperation.” The visible answer is **Back**, not a friendship
accept/refuse choice. `Check InfoAddict...` is a separate mod navigation
control. A5 did not click either.

The source/retained-decision mapping is C5e: `LeaderHeadRoot` plus
`DiscussionDialog`, speaker 9, state 12 `BLANK_DISCUSSION`; Button1–Button11
hidden and DiscussionDialog `BackButton` visible. Its original `OnBack`
calls `UI.RequestLeaveLeader()`, with no `FromUIDiploEvent`. The recorded
wire answer is `1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -`.
The pair `(9,12)` denotes **speaker/state**, not two click coordinates or
answer payload fields. This mapping is DATA/CORPUS from `c5e-contract.md`
and `c5e-diplo.json`; A5's screenshot is visual corroboration, not a new
typed event trace. Native pending ID/state, dispatch order and the click's
effect were not instrumented by A5.

NotificationPanel's `CivPanel` is reparented during leader view by the
unchanged source; it must remain above that scene. Its move to offsetY=0
explains the taller R2 right ribbon. The actual scene animation is stage 4;
2D speech, title, mood, buttons, focus and answer routing remain required
for the M3 screen. C5f stopped before that screen completed because
`Player.GetOpinionTable` was refused during pending. C4u does not upgrade
that boundary to PASS. The second C5e decision (speaker 16/state 4) was not
observed by A5 and remains outside this visual reference.

## 4. Proposed parity criterion: first available phase

Decision 111 replaces the unrealizable “settled idle T128 after load” target
with phase-qualified comparison. Preserve the old §7 procedure as history;
the append-only A5 addendum specifies this refinement.

1. **R1 HUD:** use load-2 `early-1`, the first available cursorless HUD sample,
   for visible membership, strings, icon choices and source-derived geometry.
   Retain T128/800 BC and actual source values. Do not hold the native engine,
   edit the save, issue End Turn or suppress the forthcoming leader event to
   manufacture an idle frame. Sampling an implementation at its corresponding
   phase must preserve the ordinary event/command path.
2. **R1′ transition:** separately require source-owned PLEASE WAIT, processing
   banner and status changes when the real corresponding providers/events
   occur. Dynamic civ treasury and unit states must be compared at the same
   event phase; R1 numbers are not persistent R2 expectations.
3. **R2 leader:** first available blocking leader screen is the reference for
   2D title/mood/speech/Back, persistent right ribbon and notifications. It
   does not certify hidden TopPanel/left ribbons or an unobstructed world.
   Successful original Back input belongs to C5g/M3 integration, not A5.
4. For either profile, derive and seal visible draw supports from the
   original control tree, state, fonts and clips **before a future diff**.
   Existing M2 region membership remains; R2 2D leader controls are recorded
   separately under C5e. Regions absent because the phase hides them are
   state assertions, not deleted failures.
5. A5 permits MEASURED structural/semantic findings at scale 1, not a P2
   pixel PASS. Full RGB acceptance still needs qualified geometry, phase/time,
   hover state and an independent world-only plate or HUD layer for
   translucency. Preserve §6 tolerances and all clock/animation pixels.
   No resampling, post-hoc masking, substitute fonts or inferred backplate.

All six R2 references are animated and unequal. A5's first-to-second image
differences are 1,134,870 changed pixels in load 1 and 1,410,481 in load 2
(2,011,614 pixels each). This is evidence of non-stability, not a UI-error
score. The horse/leader/background animate through the translucent dialog.
R1′ also has moving water/fog, changing pips/banner and a visible tooltip.
The OS pointer outside the client does **not** certify internal hover clear.

## 5. Capture identities (SHA-256, rehashed by C4u)

All `ref-*` and `early-*` rows are 1914 × 1051 original PNGs, never resized
for these identities. Start times below are UTC on 16 October 2026.

| File | Start UTC | SHA-256 |
|---|---|---|
| r6-load2-early-1.png | 20:54:53.353267 | `e8a15a97a16089c049731d484fdc3828ac6b9f173b032a02ac610818ca95975e` |
| r6-load2-early-2.png | 20:54:54.246048 | `5b079942a980477706364cc9e753e7b6d58c507f06acac0999a6278163e09bcd` |
| r6-load2-early-3.png | 20:54:55.122838 | `e3acea72af77b7ea74deb1ac1735cb93b529be395294e26a5d082803c46d3110` |
| r6-load1-ref-1.png | 20:47:11.383287 | `8f1c6d0d0f8e0691a647f08d6367b3b194c4c0970adfa8c4153c3662b7bbe74d` |
| r6-load1-ref-2.png | 20:47:12.235186 | `86e079e862ac10996171347b142e95c97515a597b69fda52e7db3067b9658adb` |
| r6-load1-ref-3.png | 20:47:13.076418 | `275d80a02159a2af3fcb446f6eaf81e457bff85ec8d9729416cb0265b44989bb` |
| r6-load2-ref-1.png | 20:55:04.210776 | `a01fb3d424e0f3b06b9b342e6652a6169bfd4d239dd9db7f424ebbcdad435dd5` |
| r6-load2-ref-2.png | 20:55:05.057487 | `56adfc5f2588ad693826104192f57dcf1aeb33526741971f9b7c833d36b6fd4c` |
| r6-load2-ref-3.png | 20:55:05.894233 | `850c13fdf6f8882fbebec626eb2b1569b5b57c368389eaf5b2f2e4b545af48b8` |
| r6-12-load1-transition.png (diagnostic) | 20:46:05.749 | `0d9548b9f02abd815cc5a91fb940bfdce312da5a916e8bb2bd7cf63f2d24357d` |
| r6-15-load1-continue-ready.png (diagnostic) | 20:46:48.960 | `73c1efa6c8277afd1f3472fd7cffde740ade4ee933079a450a20679c2e89221d` |
| r6-16-load1-first-presented.png (diagnostic) | 20:46:58.249 | `f05f6c00647ab1b76d810d7298b9e98cf01b12977ca2dd0f7f5057505fdd17ff` |
| r6-29-load2-transition.png (diagnostic) | 20:53:37.585 | `65305851fb03a551dbd5d13bf200293493acc4751ec01683eec7e06699d7e53f` |
| r6-34-load2-first-presented.png (diagnostic) | 20:54:52.685 | `1a661f0343187a457c88f976cae73259a02b7978be5779eeea1e893782384e93` |
| r6-side-by-side-hud-printwindow.png (qualitative, 3834 × 1120) | Derived, not capture time | `8a5c4235141113423be96afe187a62d1a2213bd9cfd15922f35c4baf0bb12ba8` |
| r6-side-by-side-popup.png (qualitative, 3834 × 1120) | Derived, not capture time | `833037ba5ac4b6801d6ca1edffda469241629e06ba0075c7bd49b16cbd5d346e` |

C4t preview `E:\civ5-moved\previews\c4t-HUD-T128.png`: 1917 × 1060,
SHA-256 `b8aa79e689c7be7575218a45a9b46f24462046f73857b77c2f354e9df65a4f91`.
Its P2 original identity in `c4t-m2.json.frame_deliverables.phases.T128`
is `c379ec40e2310d514e6429ab955120290af96df77f9daddaf60449c8fef3ccae`
(3834 × 2120). Only the preview was rehashed here; no P2 original is claimed
newly verified. A5/C4t clock strings differ by capture time, not game turn.

## 6. UNKNOWN and future measurement proposals

These proposals authorize **no new Astra run**. The owner-planned 4K rerun
when the monitor returns is the next native opportunity; obtain its own
profile and phase receipts. A6's concurrent outputs are not C4u evidence.

| UNKNOWN / NOT RUN | Required measurement |
|---|---|
| Exact first rendered frame, R1 duration, engine event/include order, active player and turn owner, selected unit/city | Approved read-only typed lifecycle/state trace synchronized to capture. A5 supplied screenshots and observer input times only; if no approved observation surface exists, mechanism remains BLOCKED. |
| Native source winner and runtime atlas/portrait lookup for every visible item | Preserve selected Lua/XML hashes plus original client file/provider trace when authorized; current source reconstruction must remain labelled CORPUS/DATA. |
| Native no-hover state | Record internal hover/tooltip identity through an approved route. Do not equate parked cursor with cleared game hover; do not mask the coast tooltip. |
| Physical draw supports, glyph AA/font selection, clip/scissor, shadow coverage | Resolve C2 source tree at the actual profile; seal before diff, then verify against native capture. C4u source-derived UI geometry is not a retroactively sealed A5 region set. |
| Independent world plate/HUD layer and compositing | Approved reversible native layer capture with identical camera/phase, or authorized HUD-only output. No reconstruction of covered game pixels. |
| Clock/alarm and animation phase equivalence | Record wall/UI time and phase at capture; obtain comparable inputs for the client. Do not freeze/mask native time or widen tolerances. |
| P2 HUD/leader pixels and repeat-load parity | New cursorless 3834 × 2120 scale-2/DPI-144 reference at the first available phases, at least three samples ≥500 ms apart; retain non-stability explicitly. |
| Exact notification IDs/types/order and civ membership beyond visible rows | Typed rebroadcast/player list plus actual scroll/visibility data. Icons are observations, not guessed event payloads. |
| Camera/projection/composed height, minimap texture producer and 3D scene state | C6/S-track measurement at the same phase; not a screen-HUD provider substitute. |
| R2 Back effect, second decision, R129/H130, ten turns/save/reload | Authorized original-control M3/M4 runs with pending/answer receipts and snapshot parity; no such execution in A5/C4u. |
| Hidden panels, tooltip text, modal interaction and addins not opened | Bounded later scenarios; successful loading or screenshot absence proves neither full functionality nor failure. |

Top-panel visible values agree with C4t: +16 science (7), +12 culture (36),
+16 faith (30), +14 gold rate / 62 treasury, 96% (27/14), 290, 3/13,
187, +0, resources 2/0/2, trade 0/1, Turn 128 / 800 BC. Native culture total
481 and faith total 725 are **not** independently visible/verified by A5.
IGE is unchecked in A5 and excluded by client decision 103: its absent
button is expected, not a new missing-HUD requirement.
