# C5o open questions (IMPLEMENTER 14a; CL18, CL19 when it lands)

Bundle `E:\civ5-bundles\cl18` (civ5core64 005f3b0d…, SHA256SUMS 17/17), deployed by `c5h_prepare.py`
(CIV5_C5H_BUNDLE=cl18). C5n Q1–Q10 are the starting point. Every row below names its window, its Lua
line and its owner (client or engine). Runs: dev01 (C5n behaviour, cl18), dev02 and later (C5o).

## Q1. C5b final audit on cl18: 59 → 58

dev01 reproduces C5n's 59 original-callback failures on cl18. With the C5o client the audit has 58:

| # | Site (window) | Count | Owner | State |
|---|---|---|---|---|
| a | CityView.lua:2766 `UI.SelectUnit` in `SerialEventExitCityScreen` | 1 → **0** | client | fixed (Q2) |
| b | UnitPanel.lua:486 `Player.GetUnitByID` (`update`, line 1988) | 3 | engine (CL19 deliverable 2) | Q3 |
| c | NotificationPanel.lua:1403 `GetEspionageSpies` (`update` = `UpdateCivListNow`, line 1393) inside the AI-progress callback | 54 | engine (CL20) | Q4 |
| d | CityView `SerialEventEnterCityScreen` (2730–2744): `Network.SendUpdateCityCitizens` | 1 | engine command set (CL20) | Q5 |

Outside the five audited panels, the resume-row receipts still record refusals in the returned T129 choice
(R129 frame): UnitMemberOverlay.lua:567 ×1022 (`UnitShouldDimFlag`, Q6), InfoAddictDataManager.lua:354 ×52,
Bombardment.lua:267 ×2, InGame.lua:926, InfoAddictLib.lua:298, InfoAddictFactBook.lua:105,
CityBannerManager.lua:1833, CultureOverview.lua:1679, TechHelpInclude.lua:677 (×1 each) — all
"refused during a mandatory human choice" (engine window admissions), plus CivRelationsPanel
"UNKNOWN SetColor receiver Line" (client, not on the M3 path; unchanged since C5n).

**cl19 (run 2, dev06/dev07, builds 10–11; the gate run is in the status): 58 → 4.**

| # | Site (window) | cl18 | cl19 | Owner |
|---|---|---|---|---|
| a | CityView.lua:2766 `UI.SelectUnit` (exit in the Library response) | 0 | 0 | client, fixed |
| b | UnitPanel.lua:486 `Player.GetUnitByID` (returned choice) | 3 | **0** | engine: admitted by CL19 |
| b' | UnitPanel.lua:2002 `unit:GetID()` (`update` 1988, the ribbon's `g_unitUpdateRequired` branch; returned choice, the T130 frame) | (hidden behind 486) | 1 | engine: CL20, admit `Unit.GetID` in the returned choice |
| c | NotificationPanel.lua:1403 inside AI-progress callbacks | 54 | **2** | engine: CL20 (busy predicate); Q4 |
| d | CityView 2731 `Network.SendUpdateCityCitizens` | 1 | 1 | engine command set: CL20; Q5 |

Outside the five panels (resume-row listeners, cl19): UnitMemberOverlay.lua:568 `unit:IsDead()` ×1022
(`UnitShouldDimFlag` in R129; on cl18 the refusal was at 567 `GetUnitByID`, now admitted; Q6),
CityBannerManager.lua:1597 ×138 (`SpecificCityInfoDirty`, row 24, newly delivered), InfoAddictDataManager.lua:354
×53 (`SerialEventEndTurnDirty`), and StagingRoom `CL-C4G-SESSION` ×25+25 (`AIProcessingStarted/Ended`, row 22,
newly delivered; client session-presence provider C4G, not on the M3 path). Then one each on
`ActivePlayerTurnStart`: InGame.lua:926 (CL9), InfoAddictLib.lua:298, InfoAddictFactBook.lua:105,
CityBannerManager.lua:1833, TurnProcessing "UNKNOWN native initial animation state", CivRelationsPanel
SetColor (client). All the CL8/CL9 ones are reads refused in the returned choice: engine admissions (CL20).

## Q2. The Lua-fired CityView exit inside the Library response (client; CL17 items 2–3, CL18 item 3)

Cause found in dev01's trace: in native mode `Events.SerialEventExitCityScreen()` from CityView's
`ExitCityScreen` (385) went through `nativeEventCall`, which **posts** every `Call`/`__call`; the post
was delivered at the next pump, after `civ5core_lua_choice_response` had returned, so `UI.SelectUnit`
met the window refusal. The `lua_host.cpp` synchronous branch (C5k) was never reached in native mode.

C5o:

- `m2_signals.cpp`: the Lua-fired `SerialEventExitCityScreen` (`Call`/`__call`) is consumed and dispatched
  synchronously; its request row says `synchronous (CL17/CL18 Lua-fired exit)`. dev02 trace: the
  three listeners (UnitFlagManager 1121, InGame 402, CityView 2749) run and complete inside the Library
  click's callback, before the response returns.
- `m2.cpp`: the mutating CL4 bridge self-test (`checkCoreBridges`: select unit 1002 / city / plot, then
  clear) is not run in `--m3` sessions (it already was not in `--m4`). It left the adapter's
  `UI.GetLastSelectedUnit()` = 1002, a client-made state that CityView.lua:2764 reads; CL17 says it is nil
  before the session's first selection. Plain M2 runs keep the check. With it, the exit listener now
  reads nil and selects nothing; the End Turn button's first selection is still **1002** (dev02:
  `select-first-1` → 1002, then 1758, 1003 as in C5n).
- CL17's third client item, "the CL6 city-screen transition when its CityView closes": after a Lua-fired
  exit the client calls `civ5core_ui_set_city_screen(0)` at the next frame outside a returned choice
  (T129 idle), and retains (does not re-deliver) the echoed `CL6.CityScreenChanged(false)`, because the
  exit already reached its listeners. Without it `UI.IsCityScreenUp()` stayed true after R129 and the T130
  CHOOSEPRODUCTION popup handler (CityView.lua:2821) skipped `UI.DoSelectCityAtPlot` (dev01 M4 stop).

Open (C5p vs CL17): C5p EXE-C5P-QUEUE says the exe's Lua `Events.X.Call` route uses the same queued template
as native producers, i.e. queued delivery. CL17/CL18 (INTERIM) require the synchronous delivery for this
event. C5o follows CL17/CL18 as the brief orders; the owner-present measurement should settle which.

## Q3. UnitPanel.lua:486 (engine; CL19 deliverable 2)

`UpdateDisplayNow`'s ribbon `updateItem` reads `Player.GetUnitByID` in the returned mandatory choice. Three
windows on the M3 path: the R129 frame, the frame after the Library click (still in the returned choice
before `end_turn_interactive` resumes) and the H130 frame. Count cl18: 3. cl19: see the status.

## Q4. NotificationPanel.lua:1403 ×54 inside AI-progress callbacks (engine; CL20)

What the installed Lua does: `UpdateCivList` (1653) schedules `UpdateCivListNow` with
`ContextPtr:SetUpdate`; `UpdateCivListNow` (1393) returns at once while `IsGameCoreBusy()` (1394), before
`ContextPtr:ClearUpdate()`, so a busy frame leaves the update scheduled for the next non-busy frame. Only
when not busy does it clear the update and read (1403 onwards).

What the client does: during the T128→T129 AI turns the CL8 progress callback draws one frame per AI
player (`progressDraw` → `ui.tick`), which runs the scheduled update. `IsGameCoreBusy` answers the
client's constant `core_busy = false` (m2.cpp loaded state; C4-STATE-08 says the native busy predicate
needs capture before it is generalised to always-false). The first read, `GetEspionageSpies` (1403), is then
refused by CL8's AI-progress read list. 54 = one per AI player processed.

Not implemented: neither answering `IsGameCoreBusy` true in that window nor skipping the update tick in AI
frames is supported by a contract row (CL8 admits only its read list in AI callbacks; CL18's frame rule
ticks every context; C4-STATE-08 is UNKNOWN for these phases). **CL20 request**, one of:
(1) the native busy predicate for the attached client per phase (C4-STATE-08), in particular its value
inside `civ5core_lua_set_ai_progress` callbacks; or (2) admission in AI-progress callbacks of the
`UpdateCivListNow` reads (1393–1652): `Player.GetEspionageSpies`, `GetTeam`, `IsAlive`, `GetScore`,
`IsHuman`, `GetNumCities`, `GetCapitalCity`, `GetGold`, `CalculateGoldRate`, `GetExcessHappiness`,
`GetNumResourceAvailable`, `GetCurrentEra`, `IsDoF`, `IsDenouncingPlayer`, `GetMajorCivApproach`,
`GetApproachTowardsUsGuess`, `GetMinorCivFriendshipWithMajor`, `GetAlly`, `IsProtectingMinor`,
`CanMajorWithdrawProtection`; `Team.IsHasMet`, `IsAtWar`, `IsVassal`, `GetNumMembers`,
`IsAllowsOpenBordersToTeam`, `IsHasResearchAgreement`, `IsDefensivePact`, `GetID`; `Game.GetResourceUsageType`,
`GetDealDuration`; `UI.ProposedDealExists`, `HasMadeProposal`, `GetLeaderHeadRootUp`; `Map.GetPlot`,
`PlotDistance`; Plot `GetPlotCity`; City `GetOwner`, `GetX`, `GetY`; `Network.IsConnected`,
`IsPlayerHotJoining`; `Matchmaking.GetHostID`.

**cl19 (run 2): 54 → 2.** NotificationPanel re-arms `UpdateCivListNow` from its listeners on
`AIProcessingStartedForPlayer` and `AIProcessingEndedForPlayer` (1883–1884 → `HighlightAndUpdateCivList` → `UpdateCivList`
→ `ContextPtr:SetUpdate`, 1659), and from `ActivePlayerTurnEnd` (1882). On cl18 the CL8 progress adapter
called the AIProcessingStarted listeners itself in every AI frame. That re-armed the update, so the next tick
in the same AI frame read 1403: 54 times. With CL19's stream, row 22 (`PublishPlayerTurnStatus`, BINARY C5P-TURN-05) is
the only producer. Its records drained in AI frames are delivered in stream order at the next pump (the R129
frame, as in CL19's probe). The update is then armed once per end turn, by `ActivePlayerTurnEnd`, which CL4
routes inside the first AI frame. That gives one refusal for T128→T129 and one for T129→T130 (enter sequences 524954, 670400).
What the original does: the exe posts both events to its gameplay queue (C5P-QUEUE-01). The UI drains the queue
per frame (the drain point is C5P-QUEUE-02 UNKNOWN), so the listeners run during the AI turn and the update
ticks. It returns at `IsGameCoreBusy()` (1394) **before any read**, and runs at the first non-busy frame.
The original therefore makes no reads during AI frames. The client cannot answer `IsGameCoreBusy` true there:
C4-STATE-08 is UNKNOWN, and CL8 admits only `UI.IsPopupUp` in AI-progress callbacks (README "CL15/16"). Deferring
`ActivePlayerTurnEnd` out of the AI frame would contradict CL4's routing and C5P-QUEUE-01's per-frame drain.
**Engine, CL20:** the busy predicate for the attached client inside `civ5core_lua_set_ai_progress`
callbacks (window: from the routed `ActivePlayerTurnEnd` to the end of the AI round; first read
`Player.GetEspionageSpies` at 1403; full read list above).

## Q5. `Network.SendUpdateCityCitizens` (engine command set; CL20)

Original: CityView's enter listener (2733–2736) sends it for the head city if not a puppet; other calls at
1007–1032, 1743–1766, 2579–2630 (citizen focus/slot edits). The DLL handler
`CvDllNetMessageHandler::ResponseUpdateCityCitizens(ePlayer, iCityID)` (vp-src) runs
`DoVerifyWorkingPlots()` and `DoReallocateCitizens(true, true)` on the city: a gameplay mutation, so a
client no-op is **not** legitimate (it would drop a reallocation the original performs).
`host/CONTRACT.md` (CL5/R12 command table) has no such command, and CL15/CL16 keep the call refused.
Client: C4-PROTOCOLS-01 provider stays unavailable; measured once per M3 run (R129 CityView enter, in the
returned choice). **CL20 request:** a `player_v1` command `city_update_citizens CITY_ID -1 -1 -` →
`ResponseUpdateCityCitizens(active, city)`, admitted where CityView opens (returned choice, idle), with
its order relative to the city-screen transition. The client then maps the Network call to it.

## Q6. UnitMemberOverlay.lua:567 `UnitShouldDimFlag` (engine; CL19/CL20)

The R129-frame `GameplayUnitShouldDimFlag` rows are delivered in stream order in the returned T129 choice,
as CL18 orders (C5P-SELECT-07: queued, so the original delivers them at the next queue drain).
`OnDimEvent` reads `Players[p]:GetUnitByID` (567) — the same read as Q3, refused in the returned choice.
Moving the rows to a later point has no contract row; the read admission is the engine item (same as Q3).
cl18: 1022 listener refusals in one R129 frame (not counted by the C5b audit, which covers five panels).

**cl19:** `GetUnitByID` (567) is admitted. The next read, `unit:IsDead()` (568), is refused ×1022 in the
same R129 frame. Engine, CL20: admit `Unit.IsDead` (a CvUnit const getter) in the returned choice, as CL19
admitted the ribbon getters.

## Q7. Environment

dev00 (cl18) stopped at the T128 continuation with "turn deadline exceeded" (`end_turn_interactive`
90000 ms): each AI progress frame took ~1.5 s while the concurrent RenderDoc game and CL19 loaded the CPU
(load 54 %). dev01 with the same inputs passed. Not changed.

## Q8. H08 by the C4v contract (scale-1 FHD, rule checks)

Run `h08s1-01` (exe 01f48325, cl18): private profile `m2-profile-scale1.json` (`c5o_scale1.py`: launcher scale
'1', the 60 UI_4K/x2 page entries dropped so the 1x `UITextures.fpk` pages load — `m2-assets.json` lists
`UITextures.fpk::twcenmt16{base,shadow,soft,stroke}.dds`; C4-TEXT-07), M2 HUD only, `--physical 1914x1051`,
UI scale 1. Frame m2-frame-3 `cf2581e0…`. `c5o_h08.py` against `c4v-text.json`:

- C4-TEXT-08 `c4v.label.date`: CurrentDate "800 BC" control 48×12 — PASS.
- C4-TEXT-10/11 `c4v.top.info` (InfoStack, 13 named rects) and `c4v.top.diplo` (15 named rects): 28/28 PASS,
  the right cluster at the C4-TEXT-12 shift for the frame's clock ("03:24", width 39: shift −1 for CurrentTime
  and every child to its left; MenuButton/CivilopediaButton fixed).
- C4-TEXT-11 ink (max(R,G,B) > 110): the five counters (Science/Culture/Faith/Happy/Gp turns) within ±2 x / ±1 y
  of A5 in the same window — 5/5 PASS. CurrentTurn / CurrentDate ink differ from the vector by **1 px at one
  edge** (Turn right edge 1720 vs 1721, Date left edge 1732 vs 1731, shift applied): FAIL. Cause measured: A5's
  glyph stems are 2 px at 255 with zero neighbours, ours are a 1-px 255 peak with 64/16 neighbours — a layer
  composition / sampling difference in the shared text draw (`ui.cpp` layer loop, `render.cpp` bilinear `Load`
  shader), not metrics (every rect is exact). Not changed: the path is shared with the P2 menu (x2 pages) and
  C4-TEXT-13 leaves GPU sampling unaccepted; a change needs its own measured P2 baseline decision.
- Clock (C4-TEXT-17): frame UTC 1792369469.06 = 03:24 local (+03:00), A5 23:54 local; widths 39 vs 38 —
  **NOT SYNCHRONIZED** by rule. Badge counts on the resource icons sit differently (C4-TEXT-13, UNKNOWN).
- P2: the scale is read from the profile; P2 profiles keep scale '2'. Gate result in the status.

## Q9. M4 preparation (from H130, cl18)

Policy (no synthetic commands): per idle state the original End Turn button names the next mandatory item
(ActionInfoPanel `OnEndTurnLeftClicked` 536–576: blocking UNITS/STACKED/NEEDS_ORDERS → select, PRODUCTION →
`UI.ActivateNotification`, none → `Game.DoControl(CONTROL_ENDTURN)`); a ready head unit is fortified; a
returned production choice is answered as Library at R129 (notification, then the **first** rendered, enabled
CityView list item). Enabled by `CIV5_C5O_M4_TURNS` (gates run without it).

dev03 (cl18):
- T130 (returned mandatory choice): notification 326 → CityView for city 2655 (popup Type 16, Data1 2655,
  Data2 1, Data3 134) — candidates 13 list items (units 81, 132, 164, 153, 141, 0, 90, 78, 2, 1; buildings
  12, 37, 47) — first = `UNIT_ARCHER` (0, 81) → `production_push` ok → resume → T130 idle `NEXT TURN`
  (blocking −1; head 1003 fortified, not ready) → End Turn → `end_turn` ok → **T131** (725 BC).
- T131: End Turn → `end_turn` → AI turns → returned **diplomacy** from Venice (player 16, state 28: "Shall we
  renew our Declaration of Friendship?"), offered `diplomacy_choice 16 1` and `16 2` (no Back).
  **First unanswerable state.** The client's answer gate (C5d/C5e live refusals) needs, before the click, the
  offered request the original control stages; DiscussionDialog's buttons for state 28 have no contract row
  mapping them to responses 1/2 (the M3 answers were Back = 0 and TradeLogic Refuse). Request for an
  analyst/CL row: state 28's buttons → `diplomacy_choice` y.
- Turns completed 1/10 (T130→T131). Save/reload at the end: NOT RUN (ten turns not reached).

## Q10. Run 2: the CL19 table in the client (cl19, core 802c7421)

The client switches to CL19's table when the core exports `civ5core_ui_enable_c5p_stream` (cl19). A cl18 core
lacks the export, so it keeps CL18's stream byte for byte. With the stream on, one pump is CL19's native frame (F1).
The client drains until `[]` and delivers the direct rows in stream order. At idle it then runs
`civ5core_ui_cycle_frame(AutoUnitCycle)` and drains again. Last comes `civ5core_ui_flush_dirty`, whose events
are delivered in the returned order. Rows: 7 (`setDirty(12)` → ScoreDirty at its stream position), 11
(`CL19.InterfaceModeChanged`), 16 (`CL19.UnitSelectionCleared`), 21 (`setCanEndTurn`), 22
(`PublishPlayerTurnStatus` 0/1), 23, 24 (`SpecificCityInfoDirty(owner, id, type)`) and 25 (popup Data4 = iFlags,
Data5 = 0, Priority 10000; Choice1..3 absent). Other bits of `setDirty`, and `updateCityScreen`,
`makeInterfaceDirty`, `setInterfaceMode`, `selectUnit`, `ClearSelectionList`, `makeSelectionListDirty` and the
counter records, have no direct event: their nested records and the flush carry them.
`civ5core_ui_set_city_screen(0)` follows the Library response at the next non-choice frame (run 1).

Two client decisions, both measured in dev06/dev07:
- **Row 22 is the only producer of AIProcessingStarted/Ended.** The CL8 progress callback now only draws. The
  stream rows drained inside AI frames wait, in order, for the next pump, which is the R129 frame. That is where
  CL19's probe delivered its 41+41. Before, the progress adapter called the listeners itself in every AI frame.
- **A returned diplomacy (pending, not a mandatory choice)** is drained only. There is no cycle frame and no flush,
  because the engine answers "core calls cannot reenter an engine operation" (dev06, T131). The live dirty set
  waits for the next idle flush.

Bug found and fixed in dev05: the flush names bare events (`SerialEventUnitInfoDirty`), so they were delivered
to 0 listeners. UnitPanel never refreshed, and the run stopped at the first Fortify.

## Q11. M2 on cl19: 120 → 119 (InGame, `UI.CanSelectionListWork`; CL20/analyst)

On cl19 the client delivers CL19 row 16 (`CL19.UnitSelectionCleared` → `Events.UnitSelectionCleared`). InGame's
listener `OnUnitSelectionCleared` (CP InGame.lua:1031) calls `UI.CanSelectionListWork()` at line 1036 to clear worker
recommendations. No contract provides that call: C4-NATIVEUI-10, and ui-api-table-001 marks it UNKNOWN. The
client's provider therefore stays unavailable, and InGame (manifest 0) loses its M2 completion. The same
listener calls `UI.CanSelectionListFound` at 1049. The client cannot derive either answer from the published
selection without the exe's rule, because both depend on the units' build/found abilities. **Request
(CL20 or an analyst row):** `UI.CanSelectionListWork` and `CanSelectionListFound` over the engine's selection
list (the exe's semantics), admitted wherever `UnitSelectionCleared` is delivered (idle, and the returned choice).
cl18 is unaffected: CL18's stream never delivers the event.

## Q12. M4 run 2 (cl19): returned diplomacy through its contract control

The R6 contract row (host/CONTRACT.md "R6 mandatory diplomacy during end_turn") maps DiscussionDialog state 28
(`DISCUSS_WORK_WITH_US`) to `diplomacy_choice PLAYER BUTTON` through `ResponseDiplomacyFromUI(...
WORK_WITH_US_RESPONSE, button, 0)`. The installed VP DiscussionDialog.lua gives `OnButton1` → `iButtonID = 1`
(903) and `OnButton2` → 2 (1066), so Button1 stages `diplomacy_choice 16 1`. Run 1's statement that no
contract row maps them was wrong. M4 now answers state 28 with the lowest offered button (Button1, B1's
policy), state 12 with Back and state 4 with Cancel. Any other state stops the run.
At T131 (dev08), the Venice leader message reached DiscussionDialog (Button1/Button2 rendered). DiploTrade's
listener was refused at TradeLogic.lua:401 `g_Deal:ClearItems()` while the decision was pending: the engine admits
ClearItems only in the trade window (CL12–CL14). That refusal is in another context, so it is recorded on the
step and the owning dialog's control is clicked (build-13). CL20: admit `Deal.ClearItems` on the UI scratch deal for
non-trade leader states, as the original's DiploTrade hides itself there.
