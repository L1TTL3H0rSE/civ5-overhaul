# C5f measured integration gaps

IMPLEMENTER under 14a, frozen CL10 bundle. This is a client integration record,
not new binary analysis or a replacement contract. Original Lua/XML, installed
DATA, fixtures and existing specifications are unchanged.

## C5B-RESUME-UI / C5F-OPINION-PENDING

The first native T128 decision remains `(9,12)`. CL10 admits the original
`PreGame.GetLeaderName(9)` and `PreGame.GetCivilizationShortDescription(9)`
calls, closing the measured **C5D-PREGAME-PENDING** stop. The unchanged
DiscussionDialog now reaches the selected CP `InfoTooltipInclude.lua:4482`:
`pOtherPlayer:GetOpinionTable(eActivePlayer)`. CL10 refuses this pending read
with `CL8 operation refused while pending`. Dispatch returns -1; the event is
consumed but the native decision is unanswered. CL11 owns this extension.

No partial panel is clicked, no response is manufactured and no native turn is
resumed after this failure. **0/2 original leader answers and 0/5 R129 actions**
have run. Second request FIFO, complete TradeLogic state-4 Refuse, completion
events, CityView Library, UnitPanel fortifies and original End Turn remain
**NOT RUN on CL10**. The C5d input guards and C5e wiring remain in place; their
self-tests are not live leader-screen acceptance. **C5D-TRADE-VALUATION** is
provided by CL9/CL10 but not dynamically reached in the second dialogue here.

## C5B-AI-PROGRESS

The adapter invokes the original registered listeners on the native bounded
coroutine. It records each ordinary Lua failure, continues the other listeners
and rendering, then rethrows the collected diagnostic for native
`CL8.AIProgressError` copying. It does not replace failed return values.

The selected CP `TechPanel.lua:172` and EUI `TopPanel.lua:3183` call
`Player.IsObserver`, which CL10 refuses inside AI-progress callbacks.
StagingRoom reports the unavailable session provider. In the measured prefix,
all ten TurnProcessing, MPTurnPanel and NotificationPanel invocations complete;
the other three listeners fail explicitly. Ten frames render and ten collected
error packets are copied by the core. Permission changes belong to the core.
Full-turn progress beyond the first unanswered request remains NOT RUN.

## C5F-TUTORIAL / C4-NATIVEUI-10

The client supplies a hashed **copy** of the owner's `UserSettings.ini` through
`civ5core_set_tutorial_settings` before load. Native TutorialLevel is 0, and
the original TutorialEngine chunk now completes. A later Tutorial UI callback
still requests `UI.HasAdvisorMessageBeenSeen`, whose state service is absent.
That explicit callback failure is separate from the former fatal settings gap.

## C5F-HOST-ID / CL-C4G-SESSION

CL10's idle `UI.ProposedDealExists` calls succeed in MPList, which then reaches
`Matchmaking.GetHostID` at line 282. C4-SPSESSION and C4-QNETWORK establish a
real ordinary SP session with local member 0. **C4-PROTOCOLS-06 only qualifies
GetHostID=-1 for an explicitly absent session**. No supplied contract qualifies
the host ID for this present session. Preserve an unavailable-provider error;
neither local membership nor the absence of multiplayer proves the host ID.
Next: analyst contract for the present SP session host-identity read.

## C5F-UNICODE-CASE

CL10 explicitly refuses non-ASCII Locale case conversion. CivilopediaScreen
line 555 fails in its own context; it does not prevent the M3 HUD/leader roots
from being attempted. No ASCII-only replacement is reported as successful
Unicode conversion. CL11 owns full Unicode case. XML's ASCII `: upper` mode
now trims the permitted leading whitespace; non-ASCII still fails explicitly.

## C4-PROFILE-06

The selected profile requests `VPUI_loader.lua`, but that DATA file is absent.
Keep the existing contained absent-source diagnostic. No empty source file,
success stub, installation change or profile invention is permitted.

## C5B-PENDING-SNAPSHOT

Only the first T128 pending prefix can be compared with our client. The sole
permitted player-state hash difference is the exact retained CL8 might-cache
reproduction: 23 bytes at its recorded offsets, identical reproduced dump,
no other snapshot differences and identical observations. No normalization is
allowed. R129/H130 client parity and full UI-script repeatability remain
NOT RUN even when the separate CL5 standalone replay passes.

## C5F-VISUAL / C5B-HUD-NUMBERS / C5B-FRAME-COVERAGE

T128 TopPanel numbers are checked against native pre-context values. R129/H130
TopPanel values are NOT RUN. The reached frames have a black world/minimap,
crowded or clipped left labels, flat placeholder-looking panels and empty
civilization icon circles. The failed first-leader frame has no visible leader
panel or answer buttons. This is not visual M3 acceptance. A 3D leader scene is
a separate NOT RUN line. Astra real-game reference remains NOT RUN: Steam is
elevated and launching the original game is prohibited for this task
(**C5B-REFERENCE**).

The two final T128 HUD captures also differ in the upper-right strip beyond
the wall clock: 69,172 changed physical pixels outside the union of the two
actual CurrentTime draw rectangles; all differences lie within
`[2537,0,3661,148]`. Gameplay snapshots and observations still repeat exactly.
This is a separate visual repeatability gap, with no cause assigned and no
pixel normalization or visual PASS.

## Other continuing C5b boundaries

- **C5B-ACTUAL-CONTROLS / C5B-CITY-SELECT:** native selection is installed;
  production notification, CityView and UnitPanel action routes have no live
  R129 execution because the first leader decision is unanswered.
- **C5B-HOOKS:** the native GameEvents bridge is connected before contexts and
  native close succeeds. Synchronous human-action hook delivery is NOT RUN.
- **C5B-CALLBACKS / C5B-POPUP:** raw native events and UI callbacks remain
  separate evidence. Live cross-buffer timing, queued second decision and
  post-answer completion are not qualified by this stopped prefix.
- **C5D-LOCALE-ARG:** the old fatal RelationsPanel formatting boundary is
  closed on CL10 for this input; row 71 completes through native formatting.
  This does not qualify every localization grammar or Unicode transform.
