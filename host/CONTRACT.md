# CL19 resume contract: the CL18 interim rows reconciled with C5p

CL19's [contract](core/README.md#cl19) replaces CL18's interim table (below, kept as history) with **one** table. Every
CL18 row is re-stated against the analyst's exe producer rows ([C5p](../client/spec/c5p-event-producers.md), exe
sha256 `5676bbd7…`; this task did not open the exe). **BINARY**: C5p's producer evidence confirms the CL18 row (the
C5p row id is cited). **CORRECTED**: C5p differs from CL18; the row states C5p's rule, and the engine now publishes
what the client needs for it. **INTERIM**: C5p is UNKNOWN there, or the row is an engine rule C5p does not cover.

The ABI is additive. `civ5core_ui_enable_c5p_stream(handle)` opts a core in (the client calls it once at load, after
the CL4/CL6 install); without it the stream, the dirty set and `civ5core_ui_cycle_frame` are CL18's, byte for byte.
`civ5core_ui_flush_dirty(handle)` is the exe's per-frame dirty flush on the engine's live dirty set.

**CL20** ([README](core/README.md#cl20)) adds rows 29–34 (busy predicate, `Network.SendUpdateCityCitizens`, returned-choice
reads, selection-list queries, ClearItems in non-trade leader states) and the `city_update_citizens` command (R12 table).
Measured in state20-03/04: the M3 path with 0 refusals and every raw pair 0 bytes; M4 T130 → T140 through the contract
controls; private save at T140; fresh-process reload observation equal, state dump 1 byte different (players section).

**CL21** ([README](core/README.md#cl21)) adds rows 35–47: the analyst track's engine requests (C6o Q1–Q3, C6q, C6r) as
rows of this table — the selection-list rule replaces row 32's INTERIM rule; the busy value per window (rows 37–41, the
unmeasured exe phases stay explicit INTERIM rows; no admission was widened for an audit count); the pending/live dirty
and event-pump differences against C6O-DIRTY-01..03 / C6O-QUEUE-01/02 / C6Q / C6R (rows 42–44: reported, nothing
reordered); the returned-choice reads of EUI UnitPanel's T130 update and of the chains outside M3 (rows 45–46); and
the reload rule for the one state-dump field that differs after a fresh-process load (row 47: `CvCity::m_aiStaticCityYield`).

**CL28** ([REPORT](REPORT.md#cl28)) adds **project** rows 70–84 (not admitted, no native measurement in CL28): the
long-game windows of the static audit `host/lua_audit/audit.py` (evidence `stand/evidence/cl28-lua-api-audit.json`),
blocking choices first (70–79), then informational windows (80–84). Each row names the window's popup type, the VP
raise site and the calls without a window provider, and the measurement that would admit it. Rows 61–69 are CL27's.

**The native frame** (rows F1–F4). The client delivers one frame as:

1. drain `civ5core_ui_drain_callbacks` until it returns `[]`; deliver the direct events in stream order;
2. at idle only: `civ5core_ui_cycle_frame(handle, AutoUnitCycle)` once, then drain again until `[]` and deliver those
   direct events (the exe runs the auto cycle before the flush in the same update, EXE-C5P-FLUSH);
3. `civ5core_ui_flush_dirty(handle)`: deliver its `events` in the returned order;
4. one update tick of every loaded context (`ContextPtr:SetUpdate`).

| # | Stream record / rule | Lua delivery, payload | Order / multiplicity | CL18 | CL19 class (C5p row) |
|---|---|---|---|---|---|
| F1 | one native frame = drain until `[]` | direct events, [idle: cycle frame + drain], flush events, context ticks | per frame | INTERIM | **INTERIM** (C5P-QUEUE-02: the exe's drain point is not located) |
| F2 | queued events | delivered in posting (stream) order | FIFO; flush events after every callback of the frame | INTERIM | **BINARY** (C5P-QUEUE-01) |
| F3 | `CL19.InterfaceModeChanged` against the gameplay queue | delivered at its stream position | — | — | **INTERIM** (C5P-QUEUE-02: the exe posts it to a second queue; the cross-queue order is not located) |
| F4 | `setDirty` during the AI round | treated as UI-thread setDirty (ScoreDirty posted, bit in the live set) | — | — | **INTERIM** (C5P-DIRTY-04: off the UI thread the exe writes a pending set and never posts ScoreDirty; the merge point is not located) |
| 1 | `ui.PublishActivePlayerTurnStart` | `Events.ActivePlayerTurnStart()` | 1 per record, stream order | INTERIM | **BINARY** (C5P-TURN-01) |
| 2 | `ui.PublishActivePlayerTurnEnd` | `Events.ActivePlayerTurnEnd()` | 1 per record | INTERIM | **BINARY** (C5P-TURN-02) |
| 3 | `ui.SetEndTurnBlockingChanged(ePrev, eNew)` | `Events.EndTurnBlockingChanged(prev, new)` | 1 per record, no dedupe | INTERIM | **BINARY** (C5P-ENDTURN-01) |
| 4 | `ui.UpdateEndTurn`, `ui.PublishEndTurnDirty` | `Events.SerialEventEndTurnDirty()` | 1 per record | INTERIM | **BINARY** (C5P-ENDTURN-02) |
| 5 | `ui.setDirty(bit, true)`, bit ≠ 12 | no direct event; the bit's event comes from `civ5core_ui_flush_dirty` | once per set bit per flush, in the flush order 31,18,21,22,19,8,11,13,24,32,33,34,35,36 | INTERIM (first-set order, client coalescing) | **CORRECTED** (C5P-DIRTY-01: the exe's flush order, not first-set order; the flush is now the engine's) |
| 6 | `ui.setDirty(bit, false)`, bit ≠ 12 | nothing; clears the bit before the flush | cancels a pending `true` | INTERIM | **BINARY** (C5P-DIRTY-01) |
| 7 | `ui.setDirty(12, true or false)` | `Events.SerialEventScoreDirty()` | 1 per record, at its stream position; never from the flush | INTERIM (a coalesced flush dirty) | **CORRECTED** (C5P-DIRTY-02) |
| 8 | bit 18 in a flush | `SerialEventCityInfoDirty`, immediate (the client has drained its queue, so at its flush position); bit 21 cleared in the same pass | 18 suppresses 21 | INTERIM (both delivered) | **CORRECTED** (C5P-DIRTY-01, vector `c5p.dirty.cityscreen-suppressed`) |
| 9 | game-turn change between two flushes | still-set bits dropped without an event, after the handled bits are posted | `dropped` in the flush result | — | **CORRECTED** (C5P-DIRTY-03, new) |
| 10 | `ui.makeInterfaceDirty` | nested `ui.setDirty(b, true)`, b = 3,4,5,6,7,8,9,10,11,12,13,14,21,22,19,15 (so ScoreDirty at once) | in that order | not in the contract (the engine set all 37 bits silently) | **CORRECTED** (C5P-DIRTY-05; published) |
| 11 | `ui.setInterfaceMode(m)` | on a change: `CL19.InterfaceModeChanged(old, new)` → `Events.InterfaceModeChanged(old, new)`, then nested `setDirty` 10,14,6,17,23,24,18; same mode ≠ SELECTION: re-enters `setInterfaceMode(SELECTION)`; same mode = SELECTION: nothing | 1 per change | INTERIM (the client tracked the mode) | **CORRECTED** (C5P-SELECT-06; published) |
| 12 | `ui.setCycleSelectionCounter`, `changeCycleSelectionCounter` | no Lua event; the counter belongs to the auto cycle (row 13) | — | INTERIM | **BINARY** (C5P-SELECT-01). The exe stores only when the active player's turn is active or a second predicate holds; the engine stores always (that part INTERIM) |
| 13 | the idle auto cycle, `civ5core_ui_cycle_frame` | counter ≤ 0: `UpdateTestEndTurn`; else, unless `setNoSelectionListCycle(true)`, decrement; at 0 `SetSelectedUnitRevealingNewPlots(false)` and `UpdateSelectionList`, re-arm 1 if there is no head unit and a busy unit; skipped while focused, city screen up, diplomacy or a popup up, mode PLACE_UNIT (15) or a city selected | once per idle frame, before the flush | INTERIM (decrement and UpdateSelectionList only) | **CORRECTED** (C5P-SELECT-02; with the C5p stream on) |
| 14 | owner `AutoUnitCycle = 0` | `UpdateSelectionList` returns at once: no head unit at T129 idle; the first selection is the End Turn button (`GetFirstReadyUnit` = 1002), then CycleLeft 1758 and 1003 | — | INTERIM (measured) | **BINARY** (C5P-SELECT-02: the head unit is chosen by the DLL's UpdateSelectionList, whose first line is the AutoUnitCycle test) |
| 15 | `UI.SelectUnit(unit[, bClear[, toggle, sound]])` | no exe-origin `UnitSelectionChanged`. Published: `setNoSelectionListCycle(false)`, `ClearSelectionList` (bClear only), the selection, counter 0, `makeSelectionListDirty` (6, 19 → `SerialEventUnitInfoDirty` at the flush). EUI UnitPanel emits the Lua-origin `UnitSelectionChanged` itself | — | INTERIM (UnitInfo by a client rule) | **CORRECTED** (C5P-SELECT-03: "no UnitSelectionChanged(true)" CONFIRMED; the CvGame::selectUnit forwarding is now in the stream. Not reproduced: its `IncrementFirstTimeSelected`, a saved unit field) |
| 16 | `ui.ClearSelectionList` | non-empty list: `CL19.UnitSelectionCleared` → `Events.UnitSelectionCleared()`; then nested `setDirty` 6, 19 and `setCycleSelectionCounter(1)` | 1 per call on a non-empty list | INTERIM (UnitInfo by a client rule) | **CORRECTED** (C5P-SELECT-05; the second-queue type 0x61 record has no bound name and is not published) |
| 17 | `ui.VisuallyDeselectUnit(unit)` | `Events.UnitSelectionChanged(owner, id, hexX, hexY, hexZ, false, false)` (hex from the unit's plot by the client's grid transform) | 1 per record | — | **BINARY** (C5P-SELECT-04, new; not on the T129 path) |
| 18 | `engine.GameplayUnitShouldDimFlag(unit, bDim)` | `Events.UnitShouldDimFlag(owner, id, bDim)` | 1 per record | INTERIM | **BINARY** (C5P-SELECT-07) |
| 19 | `ui.RemoveNotification(iID, ePlayer)` | `Events.NotificationRemoved(iID, ePlayer)` | 1 per record | INTERIM | **BINARY** (C5P-NOTIFY-01) |
| 20 | `ui.updateCityScreen(pOldCity)` | no direct event; nested `setDirty` 2,1,3,4,7,8,11,14,12,19,21,24 (ScoreDirty at once; CityScreen, UnitInfo, Research, GameData and CityHexHighlight at the next flush), then `setInterfaceMode(SELECTION)` when a head city exists | — | INTERIM (CL17: `SerialEventCityScreenDirty` right after the Enter mapping) | **CORRECTED** (C5P-CITY-01: name and arity confirmed, timing corrected) |
| 21 | `ui.setCanEndTurn(b)` | `Events.SerialEventEndTurnDirty()` | 1 per record | retained | **CORRECTED** (C5P-ENDTURN-02: the exe's setCanEndTurn runs the EndTurnDirty body) |
| 22 | `ui.PublishPlayerTurnStatus(status, player, tag)` | 0: `Events.AIProcessingStartedForPlayer(player, tag ≤ 63 bytes)`; 1: `AIProcessingEndedForPlayer(player, tag)`; 2: nothing; other: nothing | 1 per record (0/1) | retained | **BINARY** for 0, 1 and other (C5P-TURN-05); **INTERIM** for 2 (C5P-TURN-06: no bound name) |
| 23 | `ui.PublishRemotePlayerTurnStart/End` | `Events.RemotePlayerTurnStart()` / `RemotePlayerTurnEnd()` | 1 per record | retained | **BINARY** (C5P-TURN-03/04; absent in single player) |
| 24 | `ui.SetSpecificCityInfoDirty(pCity, eUpdateType)` | `Events.SpecificCityInfoDirty(owner, id, eUpdateType)` | 1 per record with a city | retained | **INTERIM** (C5P-DIRTY-06: field 3 not resolved; eUpdateType as passed) |
| 25 | `ui.AddPopup(CvPopupInfo)` | `SerialEventGameMessagePopup{Type, Data1..3, Data4 = iFlags, Data5 = 0, Option1, Option2, Text, Priority = 10000}`; Choice1..3 absent | 1 per record (deferred while `IsDontShowPopups`) | CL17: Data4/5 and Priority nil | **CORRECTED** (C5P-POPUP-01/02); Choice1..3 **INTERIM** (C5P-POPUP-03) |
| 26 | load: `civ5core_load_active_player` | `Events.GameplaySetActivePlayer(0, -1)` once per load, before any SetupGraphical event | 1 per load | INTERIM (CL16) | **BINARY** (C5P-LOAD-01); its place against SequenceGameInitComplete/LoadScreenClose **INTERIM** (C5P-LOAD-02) |
| 27 | `Game.IsProcessingMessages()` | `false` for the attached client | — | INTERIM | **INTERIM** (not covered by C5p) |
| 28 | CL17 Q7: the exit listener's `UI.SelectUnit` inside the Library response | staged; applied after `ok`, bClear false (no ClearSelectionList) | — | INTERIM | **INTERIM** (engine rule, not covered by C5p) |
| 29 | CL20 (C5o Q4, C4-STATE-08): `IsGameCoreBusy()` | `civ5core_ui_core_busy(handle)` / the global installed by `civ5core_lua_install_core_busy(handle, root)`: `true` inside an AI-progress callback, `false` at every other client call | per call | — | **CL20 INTERIM** (the exe's busy predicate is not captured; the engine runs the AI turns between native frames and calls the client there only through the progress callback). EUI NotificationPanel `UpdateCivListNow` returns at 1394 in AI frames and runs at the first non-busy frame |
| 30 | CL20 (C5o Q5): `Network.SendUpdateCityCitizens(cityID)` | installed with the CL9 choices: inside a choice response staged as `city_update_citizens CITY -1 -1 -`; at the returned choice outside a response and at idle one audited command at the call (the exe sends its net message at the call); refused in AI-progress callbacks, hooks and other native execution | 1 command per call | — | **CL20** (vp-src `CvDllNetMessageHandler::ResponseUpdateCityCitizens`: `DoVerifyWorkingPlots`, `DoReallocateCitizens(true, true)`) |
| 31 | CL20 (C5o Q6, Q1 b'): `Unit.IsDead`, `Unit.GetID` in the returned choice | admitted window reads (`window_reads`) | — | — | **CL20** (CvUnit const getters; UnitMemberOverlay.lua:568 `OnDimEvent`, EUI UnitPanel.lua:2002) |
| 32 | CL20 (C5o Q11; **superseded by row 35**): `UI.CanSelectionListWork()`, `UI.CanSelectionListFound()` | one boolean over the engine selection list (at most the head unit): the unit's `Units.WorkRate > 0` (`CvUnit::IsWork`) / `Units.Found` (`CvUnit::isFound`); `false` with no selection; idle and the returned choice | per call | — | **CL20 INTERIM** (the exe's own rule is not inspected; derived from the two consumers CP InGame.lua:995/1012/1036/1049 and the DLL unit flags) |
| 33 | CL20: `UI.GetInterfaceMode()` in the returned choice | the engine interface mode (CL4) | — | — | **CL20** (CP InGame.lua:926 `OnActivePlayerTurnStart`, Bombardment.lua:267 `OnCityInfoDirty`) |
| 34 | CL20 (C5o Q12): `Deal.ClearItems` on the UI scratch deal while a returned leader message is pending | admitted in every leader state that EUI TradeLogic's `LeaderMessageHandler` does not open the trade screen for (all but 3–10 and 41); the response-only trade-state rules of CL12–CL14 are unchanged | — | — | **CL20** (TradeLogic.lua:401 clears its scratch deal and hides itself in those states) |
| 35 | CL21 (C6o Q1; supersedes row 32's rule): `UI.CanSelectionListWork()`, `UI.CanSelectionListFound()` | one boolean: `true` iff at least one resolvable entry of the entire engine selection list answers `ICvUnit1::CanWork` / `CanFound` (VP: `CvUnit::IsWork` = WorkRate > 0, `CvUnit::isFound`); list order, first true wins; an owner outside 0..63 or a stale unit ID resolves to no unit and is skipped; empty or unresolved → `false`; no movement, busy, plot or founding-legality test; Lua arguments ignored (no arity check); idle and the returned choice (read admission unchanged) | per call | — | **BINARY** (C6O-SELECT-01..04). This engine's list holds at most one entry (`UserInterface::selectedPlayer/selectedUnit`; a non-clearing or group `InsertIntoSelectionList` is refused as unsupported), so "a false head followed by a capable non-head entry" cannot be formed here: **INTERIM** for multi-entry lists. Measured: worker 1628 true/false, settler 3531 false/true, empty list false/false, the same values with arguments |
| 36 | CL21 (C6O-BUSY-01): `IsGameCoreBusy(...)` with a nonzero Lua arity | returns zero Lua results (no error); zero arity returns one boolean (rows 37–41) | per call | — | **BINARY** (C6O-BUSY-01; CL20 raised a Lua error). Measured: `select('#', IsGameCoreBusy(1))` = 0, `IsGameCoreBusy()` one value |
| 37 | CL21 (C6o Q2) busy window: AI-progress callback (`civ5core_lua_set_ai_progress`, the AI round inside `end_turn`) | `true` | per call | — | **INTERIM**: the engine value stands for the exe's positive selected counter while queued/running core `Update` work exists (C6O-BUSY-02/03); the exe value inside each AI frame is unmeasured (C6O-UNKNOWN-01). Measured: every progress callback of T128→T140 busy (503 of 503 in state21-01/03: 44, 45, 45, 18, 72, 16, 74, 45, 45, 45, 45, 9), 0 NotificationPanel refusals |
| 38 | busy window: GameEvents hook or other native execution (also inside a progress callback) | `false` (`hooks.executing`) | — | — | **INTERIM** (C6O-BUSY-01 returns `false` off the designated UI thread without calling the predicate; that the exe runs these hooks off the UI thread is not established here) |
| 39 | busy window: returned mandatory choice (`pending_decision`, `mandatory_choice`) and its response | `false` | — | — | **INTERIM** (that no admitted `Update` is outstanding at a returned choice follows from C6O-BUSY-03 only if the choice is raised after `Update` returns; not measured). Measured: T130, T134, T136, T138, T139 — 0 |
| 40 | busy window: returned diplomacy (a leader message during the AI round) | `false` | — | — | **INTERIM** (whether the exe's counter stays positive while the leader screen waits is not established). Measured: T131, T133 ×2, T139 — 0 |
| 41 | busy window: idle (human turn, no pending decision) | `false` | — | — | **MEASURED** match (C6O-BUSY-04: two idle snapshots, worker counter 0, predicate false). Measured: T130–T139 idle — 0 |
| 42 | CL21 (C6o Q3, C6O-DIRTY-01/02): `setDirty` records produced inside native gameplay (`end_turn`: AI round and turn start) | unchanged: live set, one `SerialEventScoreDirty` per `setDirty(12, any)` record at its stream position (rows 5–7, F4) | — | — | **INTERIM, differs**: the exe writes these off the UI thread into the pending set and replays its last-true bits ascending through `setDirty` at the merge, so a Score bit gives exactly one ScoreDirty at the merge and a pending `false` never clears a live bit. Measured R129: 2,905 records, engine 9 ScoreDirty vs 1 by C6O; last-true bits 0,2,4,6,11,12,13,14,18,19,21,24,31,33,35,36. UI-thread frames (resume, select, fortify): no difference |
| 43 | CL21 (C6O-DIRTY-03): merge position | none: the engine has no pending set and no merge point | — | — | **INTERIM** (exe: asynchronous refusal before the merge, merge before the counter compare-exchange of the next update; synchronous merge after `Update`) |
| 44 | CL21 (C6O-QUEUE-01/02, C6Q, C6R): the event pump | unchanged: rows F1–F3 (one stream, delivered in posting order, drained until `[]`) | — | — | **INTERIM, differs**: F1 models neither the C6q local pump (gameplay → intermediate → serial, each consumer one pass, callback posts wait for a later drain) nor the C6r busy-gated root entry (earlier queue, root busy read, gameplay only when not busy, intermediate and serial regardless). Measured R129: 82 intermediate events (`AIProcessingStarted/EndedForPlayer`, C6Q-ROUTE-01) precede all 10 gameplay events (`ActivePlayerTurnStart`, 9 ScoreDirty; C6Q-ROUTE-03): 820 pairs the local pump would invert; under C6R the intermediate ones would reach Lua in the busy AI frames while gameplay waits. No serial (`InterfaceModeChanged`) event on the M3 path. The synchronous Lua-fired CityView exit and the CL policy stay as they are |
| 45 | CL21 (item 2): EUI UnitPanel `UpdateDisplayNow` (UnitPanel.lua:1988) in the returned choice (T130, head unit 1003) | admitted window reads after `GetID` (2002): `Game.CanHandleAction` (1044, the next read; `CvGame::canHandleAction` queries the head unit's mission/command/interface-mode tests), `Game.GetReligionName/GetTradeRoute/GetGameTurn`, the `Unit` getters of UpdateUnitActions/Portrait/Promotions/Stats/HealthBar (`GetX GetY HasName IsGreatPerson GetName GetNameKey GetNameNoDesc GetExperience GetLevel ExperienceNeeded IsHasPromotion IsActionRecommended GetDomainType` …, the list in `cl16WindowReads`), `Plot.GetImprovementType`, `City.GetName` | — | — | **CL21** (CvGame/CvUnit/CvPlot/CvCity queries; census state21-01: `CanHandleAction` ×543, then `HasName`, `IsGreatPerson`, `GetName`, `GetExperience`, `GetLevel`, `ExperienceNeeded`). Measured on the final bundle (state21-04): `UpdateDisplayNow` as loaded — 1102 natives, refused 0, ok True; census 1102 natives, refused 0; state hash equal before/after: True |
| 46 | CL21 (item 4): chains outside the M3 path, returned choice | admitted: `Plot.GetPlotIndex` (CityBannerManager.lua:1597), `Game.GetNumArchaeologySites`, `Player.GetGreatWorks/GetSwappableGreatWriting/Art/Artifact/Music`, `Game.GetGreatWorkCreator/GetGreatWorkEraShort` with one nonnegative int32 index (CultureOverview; `CvGameCulture` checks only the upper bound) | — | — | **CL21** CityBannerManager 1597: `Plot.GetPlotIndex` admitted, 321 refusals (state21-01) → 0 (state21-04, 331 listener calls); the 1833 `ActivePlayerTurnStart` loop and the branch after 1597 are not reachable in the probe (no city banners are created there: `g_cityBanners` is empty), so their reads are unmeasured. TechHelpInclude 677 (CP TechPanel, `SerialEventGameDataDirty`): `Player.HasTech` ×5 refused (state21-03) → 0 (state21-04, 263 natives). CultureOverview 1679: `GetSwappableGreatWriting` and the great-work reads admitted; refused 8 (state21-01) → 12 next reads (state21-03) → 0 (state21-04, 925 natives; its 1655 error is the harness GameInfo stand-in, not a refusal). InfoAddict: **not admitted** — the DataManager listener at 354 (`SerialEventEndTurnDirty`) also writes `Player.SetReplayDataValue` (80 writes at the idle resume, which change the T140 state: state21-03/04 `7e02e431…` vs CL20/state21-01 `222c7407…`), a state write in the returned choice needs a contract decision, not a read admission; 298 `GetPlayerColors` and 105 `GetRealPopulation`/`GetNumPlots` are admitted and pass, their chains then stop at `Game.GetStartTurn` and `Player.CalculateGrossGold`/`GetMilitaryMight` (refused, left for that decision). Admitted with measurement 3/4 (CityBannerManager only for 1597). |
| 47 | CL21 (item 1): fresh-process reload of a private save | the state dump equals the continuing game's except `CvCity::m_aiStaticCityYield` (CvCity.cpp:32407: the city's cached `getYieldRateTimes100`, one int32 per yield) | — | — | **Expected difference with a rule**: the load path (`civ5core_load_save`: `DoGameStarted`, then `ICvMap1::RecalculateLandmasses`, the exe's post-load step, P1.5) runs `CvMap::recalculateLandmasses` → `CvPlot::updateWaterFlags/setLandmass`, `CvMap::updateYield` → `CvCity::UpdateCityYields`, which recomputes the cache; the continuing game may carry it stale (VP's own cache invalidation). Rule: reload equality = observation equal and state dump equal to the continuing game after the same post-load step. Measured (state21-03): Geneva (player 55, city 1166) `YIELD_FOOD` 2131 → 2106, the only static-yield or state-dump difference; after `civ5core_cl21_probe_recalculate_landmasses` (read lab) in the continuing process the dump is byte-equal to the reload (`9806bfac…`) and every city's static yields equal; observation equal |
| 48 | CL22 (C5q Q1, item 1): the answered speaker's reply — leader messages the speaker posts inside the answer that completes a returned diplomacy decision (VP: `DoFromUIDiploEvent` → `GameplayDiplomacyAILeaderMessage`, e.g. T131 Venice `DIPLO_UI_STATE_BLANK_DISCUSSION` (12) "Fantastic." after `WORK_WITH_US_RESPONSE`) | **reply window** (the answered-but-suspended boundary): the answer emits `CL22.LeaderReplyOpened(player, count)` instead of `CL8.LeavingLeaderViewMode`; the leader root stays up. **Delivery:** `civ5core_lua_dispatch_pending(callback)` delivers the reply entries one per call through the same five-field `AILeaderMessage` callback (1), then 0; the installed VP DiscussionDialog `LeaderMessageHandler` shows it (`BLANK_DISCUSSION`: no answer buttons, `BackButton` visible). **Client control:** DiscussionDialog **BackButton** → `OnBack` → `UIManager:DequeuePopup(ContextPtr)`, `UI.RequestLeaveLeader()` → the engine closes the window: no command, leader root down, `CL22.LeaderReplyClosed(player, "RequestLeaveLeader")`, then `CL8.LeavingLeaderViewMode`; then the client continues (`civ5core_end_turn_interactive`). Reads inside the window are the pending-decision reads with the reply's speaker/state (`cl8ReadAllowed`, cache and callback reads, TradeLogic's `Deal.ClearItems` in a non-trade state, opinion/espionage receivers = speaker/active player); `Set/GetLeaderHeadRootUp` admitted. **Refused:** before delivery `UI.RequestLeaveLeader` and any answer (`Game.DoFromUIDiploEvent`, `RequestLeaveLeader`, deal answers: no current decision); a continuation while a delivered reply is open; after the close a second `RequestLeaveLeader` (duplicate), `dispatch_pending` → 0. **Undelivered:** a caller without the leader screen that continues without dispatching retires the reply at `civ5core_end_turn_interactive` (`CL22.LeaderReplyClosed(player, "retired_undelivered")`, then `CL8.LeavingLeaderViewMode`) | the window opens when the answer completes the decision and the speaker posted at least one entry inside it. **Other shapes (CL23 item 4):** entries already in the FIFO before the answer, or other players' entries posted inside it — the speaker's entries (posting order) move to the FIFO head and form the window (they are the current screen's continuation, as the original's synchronous `Events.AILeaderMessage` shows them on the open DiscussionDialog); every other entry keeps its order behind them and, after the close, is dispatched by the CL8 rule (head = current decision). Not observable on the owner's path: the four M4 answers T130–T140 (T131 Venice, T133 (14, 13) and (18, 4), T139 (7, 12)) all have `queued_before` 0 and only T131 has replies (1, all the speaker's) — VP's `CvDiplomacyRequests` sends the human one request at a time and the client dispatches each before answering; no probe | — | **CL22** (the original's DiscussionDialog shows the reply and the leader screen closes through its own BackButton; Astra's note: the current speaker's message is published on the serial channel, not queued as a new decision). Wrong-speaker/stale/duplicate refusals of real decisions unchanged (dispatch still requires head = current `(from, state)`). Measured (final bundle, state22-05, civ5core64 `cbdb95e9…`): T131 Venice state 28 → installed DiscussionDialog `OnButton1` → `diplomacy_choice 16 1`; inside it one queued message (16, 12, "Fantastic."), `CL22.AnswerCompleted(16, before 0, after 1, replies 1)`, `LeaderReplyOpened(16, 1)`; before delivery `RequestLeaveLeader` and `DoFromUIDiploEvent` refused; dispatch → 1 (state 12 "Fantastic.", animation 30) then 0; `end_turn_interactive` refused while open; installed DiscussionDialog `OnBack` → closed (`LeaderReplyClosed(16, RequestLeaveLeader)`, `LeavingLeaderViewMode`, root down); second `RequestLeaveLeader` refused; dispatch → 0; state dump equal before/after the window (`ba8ffbb5…`), no request added. T133 then dispatches (14, 13) → `OnButton1` → `OnBack(true)` → `diplomacy_choice 14 1`, and (18, 4) → TradeLogic `OnBack` → `diplomacy_choice 18 0`; M4 reaches T140. The undelivered path (state22-03, same answers without dispatching the reply) reaches the same T140 state `f60016c3…` |
| 49 | CL22 (item 2): InfoAddict `InfoAddictDataManager.lua` `EndTurnDetector` (the `SerialEventEndTurnDirty` listener, 491–518) in the returned choice: `SavePlayerDataTurnEnd` (332–452) and `updateReplayDataCache`/`updateHistoricalDataTable` | admitted window reads (returned choice outside a transaction, `cl16WindowReads`): `Game.GetStartTurn`; `Player.CalculateGrossGold GetMilitaryMight GetReplayData CalculateGoldRate GetExcessHappiness GetTotalJONSCulturePerTurn GetScience GetScore CalculateTotalYield GetNumCities GetNumWorldWonders GetNumPolicies GetGold GetFaith GetFaithPerTurnFromCities/MinorCivs/Religion GetNumInternationalTradeRoutesUsed GetNumGreatWorks GetNumCivsInfluentialOn GetTourism IsEverAlive IsAlive`; `Team.GetTeamTechs`; `TeamTech.GetNumTechsKnown`. **Admitted window write:** `Player.SetReplayDataValue(dataset, turn, value)` (lines 428–431 → `CvPlayer::setReplayDataValue`, the player's replay-data map only), exactly 4 arguments (receiver, string, number, number), only in the returned choice outside a transaction (`civ5core_choice_lua_operations` lists it as `window_writes`); inside a choice/diplomacy transaction and in AI-progress/hook callbacks it stays refused | per listener call: 4 writes per living major (20 majors → 80) on the first `SerialEventEndTurnDirty` after a turn change | — | **CL22** (the original's listener runs in the frame that delivers `SerialEventEndTurnDirty`; `GetMilitaryMight` refreshes VP's lazy might cache `updateMightStatistics` at most once per turn, as the original's call does). **Repeatability rule:** the state hash includes the replay data, so a run with the InfoAddict context loaded differs from one without it by these writes (CL21: T140 `7e02e431…` with vs `222c7407…` without); repeat pairs compare runs with the same contexts. Measured (state22-02 and the final bundle state22-05, T130 returned choice, census listener): 0 refusals, 80 `SetReplayDataValue`, 80 replay rows added (datasets `INFOADDICTDATASET_ALIVE/NETGOLDPERTURN/REALPOPULATION/WONDERS`, turn 130), 0 removed; state dump 50,430,867 → 50,431,507 B (+640 = 80 × 8 B, players section only; the changed-byte count is the shift after the insertion point); observation and legal commands equal before/after. Next read outside this row: InfoAddictHistoricalData's `ActivePlayerTurnStart` listener reads `Game.GetTurnYear` in the returned choice (1 refusal, not admitted) |
| 50 | CL22 (C5r Q1): `ICvUserInterface::GetSelectedUnits()` (reached by `Player.GetRecommendedWorkerPlots` / `GetRecommendedFoundCityPlots`, CP InGame.lua:997/1003 on a worker/settler selection) | an `ICvEnumerator` over the engine selection list of row 35: at most one entry, an owner outside 0..63 or a stale unit ID resolves to no unit and is skipped (empty enumerator); `GetCurrent` returns a new `ICvUnit1` the caller owns; the caller owns the enumerator (`CvEnumerator` destroys it) | per call | — | **CL22** (was `r1_unsupported` → process exit 78, C5r Q1). Measured (state22-05, final bundle): T132 worker 1628 selected → `GetRecommendedWorkerPlots` one directive `66,38` build 0, `GetRecommendedFoundCityPlots` nil; T136 settler 3531 → worker nil, found plots `74,31 73,32 61,37`; empty list → both nil; no exit 78 |
| 51 | CL22 (item 3): CityBannerManager.lua 1833 (`ActivePlayerTurnStart` loop) and the branch after 1597 | unchanged (row 46) | — | — | **NOT RUN**: both need created city banners (`g_cityBanners` non-empty); C6y (measured heights, merged into main at `3b722ce`, accepted PARTIAL in §8dv) still stops the banner callback at the hidden `SVRangeStrikeButton.Anchor` setter (CityBannerManager.lua:1009) for missing projection/visibility, before the ordinary `TeamCityBanner` (1041) is created; its draw manifests contain no placed CityBanner. With no banner, neither branch is reachable (the engine probe has no world provider at all; the heights live in the client) |
| 52 | CL23 (item 2): InfoAddictHistoricalData `turnStartHandler` (the `ActivePlayerTurnStart` listener, 1468 → `DrawGraph`) in the returned choice: InfoAddictLib.lua:350 `Game.GetTurnYear(turn)` | admitted window read (`cl16WindowReads`, returned choice outside a transaction): `Game.GetTurnYear` → `CvGame::getTurnYear` → `getTurnYearForGame`, arithmetic over the game speed's turn increments and the `Months` count; no index from the argument, no state write | per listener call | — | **CL23** (row 49's last refusal of InfoAddict). Measured (dev core state23-02 and final bundle state23-04, civ5core64 `bfc8c00c…`): the listener's refusal `ActivePlayerTurnStart Game.GetTurnYear` 1 (CL22 state22-05) → 0; its error `InfoAddictLib.lua:353: attempt to compare nil with number` (the refused value) is gone; natives 3290 → 3295; refusals over all seven chain contexts (CityBannerManager, TechPanel, CultureOverview, four InfoAddict) 0 in the R129 frame and in the M4 run; T140 state unchanged (`f60016c3…`, as CL22) |
| 53 | CL23 (item 3): repeat pair on the final bundle — two identical runs `state20.py --chains --m4 10` (client path T130 → T140, T140 private save, fresh-process reload) | equal: `repeat.py` compares the M4 decisions and commands, reached turn, saved/reload state hashes, citizens, AI-progress samples, R129 frame states, deliveries (events, flushes, refusals, natives, changed bytes), submitted requests, units, the final state step and the raw pair deltas | per pair | — | **CL23**, final bundle `E:\civ5-cl23-20261020\host-out\cl23` (civ5core64 `bfc8c00c…`): state23-04 and state23-05 **EQUAL** (no differing field); both reach T140 by the same reply path (T131 reply delivered and closed by `OnBack`); final step `state_step_34` `f60016c3…` = T140 save state (= CL22 state22-03/05 and dev state23-02); fresh-process reload `d0e24a4f…`, observation equal, row-47 rule equal in both. A first attempt (state23-03) stopped at T132 with `turn deadline exceeded after a native frame or progress callback` after 9 running-memory waits (free commit down to 384 MB < 1024, decision 113 gate inside the turn, while the parallel client track ran); not an engine refusal, excluded from the pair |
| 54 | CL23 (item 1): C5s Q5 "CL requests" (client/spec/c5s-open-questions.md in the C5s worktree, written 04:12, read 04:31): refusals in the returned mandatory choice on the client's M4 path (`CL8 operation refused during a mandatory human choice`) | **NOT RUN — not admitted in CL23** (received 48 min before the deadline, after the final bundle, the repeat pair and the regression batch; no measurement possible). Admission design from the VP source, for the next engine task: (1) TechButtonInclude.lua:154 `Player.GetCivilizationBuilding(buildingClass)` — **blocks M4 at T134** (EUI TechTree `SerialEventGameMessagePopup` CHOOSETECH): `CvCivilizationInfo::getCivilizationBuildings` checks only `i >= 0` in release (upper bound is a PRECONDITION) → admit with an int32 `0 <= i < NumBuildingClassInfos`; its next reads unmeasured. (2) TechButtonInclude.lua:381 `Player.GetSpecificUnitType(typeString[, civOnly])` → `GC.getInfoTypeForString` → the unit-class index → admit only when the string resolves to a unit class. (3) `Game.GetTurnYear` — **closed, row 52**. (4) CityBannerManager 1833/981 `Map.GetPlotByIndex` — `CvMap::plotByIndex` is bounds-checked (NULL outside) → plain read. (5) CultureOverview.lua:1796 inside `SelectOthersWork` — not attributed by the client; needs a census. (6)/(7) PlotHelpManager 1225 `Map.GetPlot`, YieldIconManager 523/552 `Map.GetPlot`/`Map.PlotXYWithRangeCheck` — `CvMap::plot`/`plotXYWithRangeCheck` return NULL off-map → plain reads. (8) CityView 1865 `Plot.IsVisibleEnemyUnit(player)` — `GET_PLAYER(ePlayer)` unchecked → player 0..63. (9) CP Destination 59 `Unit.LastMissionPlot`, (10) Squads 438 `Unit.GetSquadNumber` — const getters | — | — | closed 1/10 (request 3); the M4 stop at T134 remains. **CL24: the other nine admitted with measurement — rows 55 (request 1) and 56 (requests 2, 4–10)** |
| 55 | CL24 (item 1, C5s Q4/Q5 request 1): EUI TechTree in the T134 returned research choice, the client's path — NotificationPanel `GenericLeftClick` on the blocking Tech notification → `BUTTONPOPUP_CHOOSETECH` → TechTree.lua:668 `SerialEventGameMessagePopup` (`RefreshDisplay` → `RefreshDisplayOfSpecificTech`, and with a full refresh TechButtonInclude `AddSmallButtonsToTechButton`: 154 `Player.GetCivilizationBuilding`, 242 `Game.AnyoneHasWonder`, 224 `Game.IsCorporationFounded`, 381 `Player.GetSpecificUnitType`, 455 `GetCivilizationBuilding`) → the chosen tech's `TechButton` left click (`TechSelected` → `Network.SendResearch` → `research_choice`, `CloseTechTree`) | admitted window reads (returned choice outside a transaction, `cl16WindowRead`) with argument checks where VP indexes unchecked: `GetCivilizationBuilding(i)` only for a `BuildingClasses` ID (int32, `CvCivilizationInfo::getCivilizationBuildings` tests only `i >= 0`); `AnyoneHasWonder(i)` only for a `Buildings` ID (`CvCity::HasBuilding` indexes per-building arrays); `GetSpecificUnitType(type[, civOnly])` only for a string naming a `UnitClasses` row (`GC.getInfoTypeForString` resolves any info type); `IsCorporationFounded` plain (a list scan). The click runs inside `civ5core_lua_pending_response` (the CL9 transaction: `Player.GetNumFreeTechs`, `UI.decTurnTimerSemaphore`) and stages exactly one `research_choice` | per popup | — | **CL24**, bundle `E:\civ5-cl24-20261020\host-out\cl24` (build-02, civ5core64 `3348ee8d…`). Measured state24-02 (build-01 binaries `3c154690…`, TechTree listeners as a chain census) (T130 → T140): notification 331 → `notification_activate 331` → `ui.AddPopup` Type 11 → TechTree handler: **0 refusals** as delivered (773 natives) and with the full refresh armed by TechTree's own `GameEvents.CityConstructed` listener (world wonder; 1,152 natives, `GetCivilizationBuilding` 15, `IsCorporationFounded` 8), 82 TechButtons with a click callback; the Construction button → `1 24 134 human_active 0 0 research_choice 0 -1 TECH_CONSTRUCTION` (= the CL5 policy choice), 0 refusals; T135 … T140 by the same path as CL23, T140 private save + fresh-process reload equal by the row-47 rule. T140 state `a9ef66f3…` (≠ CL23 `f60016c3…`: the T134 answer now carries the client's `notification_activate` first). **state24-04 (final bundle, TechTree listeners as the client's, probe GameInfo conditions as the engine's SQL and the unit portrait as the exe's, so the unit/building loops run):** popup as delivered 773 natives, full refresh 1,805 natives (`GetCivilizationBuilding` 231, `GetSpecificUnitType` 182, `AnyoneHasWonder` 155, `UI.GetUnitPortraitIcon` 95, `IsCorporationFounded` 8): **0 refusals**, 0 listener errors, 82 clickable buttons; the click submits the same `research_choice`; M4 to T135, T135 save + fresh-process reload equal by the row-47 rule (see the evidence). state24-03 (build-01) stopped TechTree's init in VPUI_core.lua:133 on the probe's empty unit portrait (fixed in the probe) — its buttons kept their load-time callbacks, so it is not counted for the chain |
| 56 | CL24 (item 2, C5s Q5 requests 2, 4–10): TechButtonInclude.lua:381 (CP TechPanel) `Player.GetSpecificUnitType`; CityBannerManager.lua:981/1833 `Map.GetPlotByIndex`; CultureOverview.lua:1796 — the call is **`Player.GetOthersGreatWorks`** (`DisplayOthersWorks`, not `SelectOthersWork`); PlotHelpManager.lua:1225 `Map.GetPlot`; YieldIconManager.lua:523/552 `Map.GetPlot`/`Map.PlotXYWithRangeCheck`; CityView.lua:1865 `Plot.IsVisibleEnemyUnit`; CP Destination.lua:59 `Unit.LastMissionPlot`; Squads.lua:438 `Unit.GetSquadNumber` | admitted window reads (`cl16WindowReads` / `cl16WindowRead`): `Map.GetPlotByIndex GetPlot PlotXYWithRangeCheck` (NULL off the map / out of range), `Player.GetOthersGreatWorks` (a table from const culture getters), `Unit.LastMissionPlot GetSquadNumber` (const getters); `GetSpecificUnitType` as row 55; `Plot.IsVisibleEnemyUnit(player)` only for an integer player slot `0 <= p < MAX_PLAYERS` (`GET_PLAYER` unchecked). `civ5core_choice_lua_operations` lists the checked ones in `window_reads` | per call | — | **CL24**. Measured in the T130 returned choice (state24-01/02/03): each request in the client's call form admitted, its out-of-bounds forms refused (`GetUnitProductionNeeded(-1)`, `GetUnitUpgradeCost(warrior, 100000)`, `GetCivilizationBuilding(-1 / 100000 / 1.5)`, `AnyoneHasWonder(-1 / 100000)`, `GetSpecificUnitType("TECH_AGRICULTURE" / unknown / 5)`, `IsVisibleEnemyUnit(-1 / 64 / 0.5)`), `GetPlotByIndex(-1 / 10^7)`, `GetPlot(-100,-100)` and an out-of-range `PlotXYWithRangeCheck` return nil: **27/27** (state24-01..03) and **32/32** with request 2's next reads (state24-04), state hash equal. **Request 2's next reads** (TechPanel → InfoTooltipInclude `GetHelpTextForUnit`): `Player.GetUnitProductionNeeded(unit)`, `City.GetUnitProductionNeeded(unit)`, `Player.GetUnitUpgradeCost(from, to)` — const cost computations that dereference `GC.getUnitInfo` unchecked → admitted only for `Units` IDs. Listeners: CultureOverview (`SerialEventGreatWorksScreenDirty`) 0 refusals; TechPanel (`SerialEventGameDataDirty`) reaches its building tooltip and still meets 2 refusals there — `Player.GetTradeBuildingModifier`, `Game.IsWorldWonderClass` (**NOT admitted in CL24**, the listener fails there; it does not block M4). Not in the engine probe as listeners: CityBannerManager (no created banners, row 51), PlotHelpManager/YieldIconManager (mouse-over hex and the yield display are client presentation), CityView 1865 (its city-screen plot loop), Destination/Squads (contexts not loaded) — the client re-measures them on its M4 path |
| 57 | CL24 (C5t Q4 "CL-запрос", written 08:52, 46 min before the CL24 deadline): move offers for a selected fortified or sleeping head unit (C5t dev04: warriors 1758/1002 and worker 1628 selected by `UI.LocationSelect` get `wake`, `fortify`, `sleep` … but no `move`/`move_to`) | **NOT RUN — design only.** Cause on our side: `civ5core_legal_commands` (core/commands.h, the unit loop) offers `skip`, `found`, `build` and every path command (`move_to`, `group_move_to`, `embark`, `disembark`, `move`) only when `ICvUnit1::ReadyToSelect()` is true, and VP `CvUnit::ReadyToSelect` → `ReadyToMove` requires `GetActivityType() == ACTIVITY_AWAKE`. Natively the selection-list move does not need an awake head: `CvUnitMission::PushMission` for `MISSION_MOVE_TO` clears the mission queue and sets `ACTIVITY_MISSION`, i.e. the fortified/sleeping unit is woken implicitly. Proposed rule for the next engine task: the path commands (`move_to`, `move`, `group_move_to`, embark/disembark) are offered for an own, non-automated, not busy unit with moves left whose activity is awake, sleep, fortify or alert (heal stays excluded unless measured), with the same path preview; `skip`/`found`/`build` keep `ReadyToSelect`. Measure: a fortified and a sleeping head, `move_to` submitted → the unit moves and its activity becomes mission/awake as natively; legal list and state equal otherwise | per legal list | — | **NOT RUN** (no build or probe in CL24; the client keeps its route: UnitPanel Wake, then the right-click `move_to`). **CL25: admitted and measured (design adopted, row 57 now in force)** — `moveHeadReady` (host/player_move.h): the path commands (`move_to`, `move`, `embark`, `disembark`; `group_move_to` keeps its CL5 ReadyToSelect check) are offered and accepted for an own, not busy unit with moves left whose activity is `ACTIVITY_SLEEP` (sleep and fortify) or `ACTIVITY_SENTRY` (alert), with an empty mission queue, not automated, not delayed death and not a linked follower — or a `ReadyToSelect` unit as before; `skip`, `found`, `build` and the attacks keep `ReadyToSelect`; heal and other activities stay excluded; `needs_order` unchanged. Bundle `E:\civ5-cl25-20261020\host-out\cl25` (civ5core64 `ed4fb2a2…`). Measured at the idle T140 after the save (state25-03, final bundle; the same in state25-02, build-02): the five sleeping/fortified units (1002, 1003, 1758 fortified; 1628, 3531 asleep) offer 14–83 `move_to` and 4–6 `move` each and no skip/found/build/attack; the legal query leaves the state dump equal; `move_to 66 31` for fortified warrior 1002 → it moves, activity awake, fortify turns 0; `move 67 35` for sleeping worker 1628 → it moves, awake. No alert unit existed (that case NOT RUN). The standalone civ5host64 is CL24's by hash (not rebuilt): this rule is in civ5core64 only |
| 58 | CL25 (item 2, C5t Q1 "stale_in_decision"): the client's team-knowledge snapshot (C5t `client/src/sv_snapshot.lua`, read only) inside a returned decision — the mandatory choice and the leader/reply window | admitted reads (`cl25SnapshotRead`, host/core/lua_bridge_pending.cpp): exactly the snapshot's calls — Game `GetActivePlayer GetActiveTeam IsDebugMode GetGameTurn GetGameTurnYear`; Player `GetTeam IsHuman IsObserver GetCapitalCity IsTurnActive GetPlayerColor IsMinorCiv`; Map `GetGridSize IsWrapX IsWrapY GetPlotByIndex`; Plot `GetX GetY GetPlotType GetTerrainType GetFeatureType IsNEOfRiver IsWOfRiver IsNWOfRiver GetRiverEFlowDirection GetRiverSEFlowDirection GetRiverSWFlowDirection GetNumUnits GetUnit GetPlotCity`; Unit `IsDelayedDeath GetOwner GetID GetUnitType GetX GetY IsCombatUnit IsTrade IsEmbarked IsGarrisoned GetDomainType IsBusy GetActivityType GetCurrHitPoints GetMaxHitPoints`; City `GetX GetY GetID GetOwner GetName GetPopulation` (const getters); and, argument-checked because VP indexes per-team arrays unchecked, Plot `IsRevealed IsVisible GetRevealedOwner GetRevealedImprovementType GetRevealedRouteType GetResourceType` and Unit `IsInvisible` only for an integer team `0 <= t < MAX_TEAMS` and without the debug (all-seeing) form. In the mandatory choice outside an answer transaction (`cl15ChoiceIdle`); in the leader/reply window outside a response transaction; `UI.GetHeadSelectedUnit` also in the leader/reply window (it was refused as re-entry). Declared: `civ5core_pending_lua_operations` `decision_snapshot_reads`, `civ5core_choice_lua_operations` `window_reads`; the CL8 unlisted-refusal census admits only declared names (host/cl8_probe/pending.py) | per call | — | **CL25**, final bundle cl25 (civ5core64 `ed4fb2a2…`). state25-03: the snapshot run as delivered inside the T130 returned mandatory choice and inside the T131 returned leader message (player 16, state 28): ok, 19,588 plots (3,004 revealed, 144 visible, 10 units, 4 cities), **0 refusals, state dump equal before/after** in both. Argument forms in the T130 choice: `IsRevealed(team,false)`, `GetResourceType(team)`, `IsInvisible(team,false,1)` admitted; `IsRevealed(-1)`, `IsVisible(1000)`, `IsVisible(team,true)`, `GetResourceType(0.5)` refused (rows of the 48/48 census). The CL8 census at T128 (every unlisted native refused) passes with the declared list. state25-02 (build-02) found the leader-window `UI.GetHeadSelectedUnit` refusal, fixed in build-05 |
| 59 | CL25 (item 3, row 56's remainder): CP TechPanel `SerialEventGameDataDirty` → InfoTooltipInclude `GetHelpTextForBuilding` in the returned mandatory choice | admitted window reads: `Player.GetTradeBuildingModifier` (InfoTooltipInclude.lua:1536, `CvPlayerTraits` getter, no argument), `Game.IsWorldWonderClass` (1535; `GC.getBuildingClassInfo` with a PRECONDITION → BuildingClasses IDs only), the next two found by the census in state25-02: `Game.GetStartEra` (1882, getter) and `Player.GetNumTimesAccomplishmentCompleted` (1667/3749; `m_aiAccomplishments[i]` unchecked → Accomplishments IDs only); **CL26**: the production section — `Player.GetBuildingProductionNeeded` / `City.GetBuildingProductionNeeded` (1890/1889; const costs dereferencing `GC.getBuildingInfo(building)` unchecked → Buildings IDs only) and `Player.GetBuildingClassCount` / `Player.GetBuildingClassMaking` (1944/1945; `m_paiBuildingClass*[class]` behind PRECONDITIONs only → BuildingClasses IDs only), declared in `window_reads`; **CL27**: `Game.GetBuildingYieldChange` / `Game.GetBuildingYieldModifier` (building, yield; per-yield arrays of `CvBuildingEntry` → Buildings and Yields IDs only) and `Player.GetScalingNationalPopulationRequired` (building → Buildings IDs only), declared in `window_reads` | per call | — | **CL30 DONE — TechPanel 0 refusals.** `Player.HasReachedEra` admitted with any int32 (InfoTooltipInclude.lua:3713 passes `#GameInfo.Eras - 1`, the raw length of a GameInfo table, −1 in the client; `CvPlayer::HasReachedEra` only compares eras, no index); 0.5, a string, 2^31 refused. state30-05 (bundle cl30, civ5core64 `82f9ea1b…`; owner path T130→T160, client form, `--chains`): T130 census 69/69, state equal, TechPanel listener **0 refusals** (state30-01 on build-01, Eras IDs only: 12 refusals). **CL27 PARTIAL — TechPanel still not 0 refusals.** Final bundle cl27 (civ5core64 `7d65bc4d…`), state27-02 T130 census 63/63 (refused forms: building -1, yield 100000 / 0.5, national population -1), state equal; next: `Player.HasReachedEra` (12, not admitted). M4 not blocked. **CL25 PARTIAL — TechPanel still not 0 refusals.** T130 census 48/48 (client forms admitted; `IsWorldWonderClass(-1 / 100000 / 0.5)` and `GetNumTimesAccomplishmentCompleted(-1 / 100000)` refused), state equal. The tooltip then reaches its production section: `Player.GetBuildingClassMaking`, `Player.GetBuildingClassCount`, `Player.GetBuildingProductionNeeded`, `City.GetBuildingProductionNeeded` (1 each, **not admitted**: no measured build left in the budget) and a probe-harness `Locale.Lookup` argument check (harness.lua:122, not engine). The listener does not block M4 (T140 PASS). **CL26**, final bundle cl26 (civ5core64 `ec212765…`), state26-01 T130 census **56/56**, state equal: the four production reads admitted in the client forms (Monument / BUILDINGCLASS_MONUMENT); `GetBuildingProductionNeeded(-1 / 100000)`, `GetBuildingClassCount(-1)`, `GetBuildingClassMaking(0.5)` refused. The probe-harness `Locale.Lookup` error is gone with them (it was `AddTooltip` receiving the refused calls' nil results, not a harness or engine check). **Still not 0 refusals:** the tooltip now reaches `Game.GetBuildingYieldChange` (12), `Game.GetBuildingYieldModifier` (12), `Player.GetScalingNationalPopulationRequired` (1) — not admitted (no build + measurement left beside the regression batches) |
| 60 | CL26 (C5u Q3 CL-request): EUI CityView.lua:1178–1190 inside the returned production choice — after `handleBuildOrder` in a CHOOSEPRODUCTION popup, `UI.SelectCity(next own city with an empty queue)` and `UI.LookAtSelectionPlot()` | `UI.SelectCity(city)` installed by the core with the CL9 choice surface (`cl26SelectCity`, host/core/lua_bridge_choices.cpp; replaces the client's provider-less entry, C4-NATIVEUI-10): one native City of the active human, not a puppet. Inside a returned-choice response it is **staged** (once per response; a second call, a foreign city or no argument invalidates the response, nothing is submitted) and applied only after the staged answer returns ok, as the shared `city_select` (`civ5core_ui_select_city_at_plot`: head-selected city, city screen, the native production prompt for an empty queue); its reply is appended to `choice_commands`; `exact` (one answer) is unchanged. Outside a response it is that `city_select` at once (the `DoSelectCityAtPlot` rules). `UI.LookAtSelectionPlot` is admitted in the choice window (camera; the client records it, no game state). Declared in `civ5core_choice_lua_operations` `ui` | per call | — | **CL26: implemented, measurement NOT RUN.** Final bundle cl26 (civ5core64 `ec212765…`); the probe step (host/cl26_probe/m4.py `select_city`: refused forms first, then CityPushOrder + SelectCity + LookAtSelectionPlot through `civ5core_lua_pending_response`) did not apply in state26-01: at T138 the probe's other city had a non-empty queue. Measure on the client's T138 path (C5u m4b) or with a city whose queue is empty |
| 70 | **CL30: reads admitted (measured); popup not met.** Blocking: World Congress — `BUTTONPOPUP_LEAGUE_OVERVIEW` raised by `CvNotifications::Activate` (CvNotifications.cpp:1035) for `NOTIFICATION_LEAGUE_CALL_FOR_PROPOSALS` / `_CALL_FOR_VOTES` (`ENDTURN_BLOCKING_LEAGUE_CALL_FOR_PROPOSALS/VOTES`); CP+VP LeagueOverview.lua `SerialEventGameMessagePopup` | reads `Game.IsProcessingMessages` (plain getter); `Player.DoBeginDiploWithHuman` is a **mutation** (opens the leader screen) → refused in the choice window unless a shared command is designed; `UI.SetRepeatActionPlayer`, `Network.SendLeagueEditName` refused by the window wrappers today (`cl9UiCall`, `cl9OtherNetwork`); `UI.ChangeStartDiploRepeatCount` is a client gap. The answers (`Network.SendLeagueVote*`, `SendLeagueProposeEnact/Repeal`) are already CL9 routes | per popup | — | **CL30:** `Game.IsProcessingMessages()` admitted (T141 census, idle and inside the click response), `(1)` refused; state30-05 (bundle cl30, civ5core64 `82f9ea1b…`; owner path T130→T160, client form, `--chains`), state equal. LeagueOverview popup census NOT RUN (Congress not founded on the path; the league labs were not run). **Admit by (rest):** a save on a turn where the human's League proposal or vote is due (`League.GetTurnsUntilSession` / `IsInSession`; whether the owner path reaches it after T140 is not known statically): census of the popup as delivered in the returned choice (0 refusals), `IsProcessingMessages` with no argument only; propose → the existing `league_enact`/`league_repeal`, vote → `league_vote_enact/repeal/abstain`, staged once; state dump equal before the answer, after it = standalone replay of the same command |
| 71 | **CL30: reads admitted (measured); fate answers routed, popup not met.** Blocking: city fate after a capture — `BUTTONPOPUP_CITY_CAPTURED` (CvNotifications.cpp:1129, hashed case `-364200720`, `ENDTURN_BLOCKING_CHOOSE_CITY_FATE`); VP PuppetCityPopup.lua (a GenericPopup layout) | reads `City.GetPreviousOwner`, `Player.GetLiberationPreviewString(player)`, `Player.GetWarmongerPreviewString(player, city)` (const previews; `GET_PLAYER` unchecked → player slot 0..63, city of the argument's owner); mutations `City.ChooseProduction`, `Network.SendDoTask(city, TASK_ANNEX/PUPPET/RAZE/…)`, `Network.SendLiberateMinor` → one staged `city_fate` command (the city-attack commands `attack_city` / `ranged_attack_city`, host/city_attack.h, can produce the capture); `UI.SetCityScreenViewingMode` UI-only | per capture | — | **CL30:** `GetPreviousOwner`, `GetLiberationPreviewString(o, c, isCapital, 0)`, `GetWarmongerPreviewString(o, c, 0)` admitted (T141 census, idle and inside the response); owner −1/64, city nil, to-player 64 refused; puppet/raze/liberate of an own city staged once each and rejected by the engine preflight (no capture pending), state equal; disband task and `ChooseProduction` without an annex refused by the bridge. Popup census NOT RUN (no capture on the path; lab not run). **Admit by (rest):** a war save where the human's `attack_city` takes a city — census of the popup (0 refusals, refused forms player −1/64), each of annex/puppet/raze/liberate as one staged answer; state after = standalone replay of the same task; the blocking type clears |
| 72 | **CL30: reads admitted (measured); popup not met.** Blocking: archaeology — `BUTTONPOPUP_CHOOSE_ARCHAEOLOGY` (CvNotifications.cpp:1059, `ENDTURN_BLOCKING_CHOOSE_ARCHAEOLOGY`); Expansion2 ChooseArchaeologyPopup.lua | reads `Game.GetArtifactName`, `Player.GetNextDigCompletePlot`, `Player.GetWrittenArtifactCulture`, `Player.HasAvailableGreatWorkSlot(greatWorkSlot)` (a GreatWorkSlots ID), `Plot.GetArchaeologyArtifactEra/Player1/Player2/Type/Work`, `Plot.HasWrittenArtifact` (CvPlot archaeology getters); answer `Network.SendArchaeologyChoice(choice)` → a new CL9 route `archaeology_choice`; `UI.LookAt` camera (as row 60's LookAtSelectionPlot) | per dig | — | **CL30:** `HasAvailableGreatWorkSlot(slot)`, `GetNextDigCompletePlot`, `GetWrittenArtifactCulture`, the six `Plot.GetArchaeology*`/`HasWrittenArtifact` getters, `UI.LookAt` admitted (T141, idle and inside the response); slot −1 / past the table and `Game.GetArtifactName` on a plot without a record refused; `archaeology_choice` staged and rejected by the preflight (no dig), state equal. Popup census NOT RUN (Archaeology ~T323). **Admit by (rest):** a save with an archaeologist finishing a dig on an antiquity site (VP: Archaeology tech, Expansion2) — census, choice staged once, state = replay |
| 73 | **Project CL28.** Blocking: faith/free great person, tech award, wonders and event choices share CP `InfoTooltipInclude.lua` and EUI `EUI_tooltip_library.lua` (ChooseFreeItem, ChooseFaithGreatPerson, ChooseMayaBonus, EventChoicePopup/City, TechTree/TechPanel tooltips, WonderPopup, GreatWorkSplash, TechAwardPopup) | the include's remaining reads after row 59: 75 VP natives with no window admission (e.g. `Game.GetBuildingYieldChange/Modifier`, `Player.GetScalingNationalPopulationRequired`, `City.GetBuildingTypeFromClass`, `City.GetCultureMedian` …, full list in the evidence `windows[*].gaps_in_includes`). Rule as rows 55/56/59: const getters admitted plainly, getters that index per-type arrays unchecked only for the table's IDs (`cl24TableId`) | per tooltip | — | **Admit by:** the CL24/CL26 census method on the owner save path (T130 returned choice, TechPanel/TechTree full refresh with the tooltip forced for every unit/building/tech row): 0 refusals, out-of-range forms refused, state dump equal. Removes most of the include-only gaps of rows 74, 75, 79 and 83 at once |
| 74 | **CL30: city event measured; espionage forms checked.** Blocking: event choices — `BUTTONPOPUP_MODDER_10` / `_8` / `_12` (CvNotifications.cpp:1088/1098/1111, hashed cases → `ENDTURN_BLOCKING_EVENT_CHOICE`); CP EventChoicePopup.lua, EventChoicePopupCity.lua, EspionageChoicePopup.lua | own reads: `City.IsCityEventChoiceValidEspionage`, `Player.GetEspionageValues` (espionage variant only); `UI.LookAt` camera. Answers `Player.DoEventChoice` / `City.DoCityEventChoice` are CL9 native answers already; the shared tooltips are row 73 | per event | — | **CL30:** the natural T139 city event (CITY_EVENT_NOMADS, blocking 26, `BUTTONPOPUP_MODDER_8`) delivered on the client path (notification click → popup record → `SerialEventGameMessagePopup`): EventChoicePopupCity 21 natives, **0 refusals**, state equal around the delivery (the click itself changes serialized state: `notification_activate`; T140 `0db5dc64…` vs the policy path's `a9ef66f3…`). Espionage: the spy must be one of the spy owner's (`0 ≤ spy < GetNumSpies`; VP's `GetSpyByID` PRECONDITION is fatal in this build, state30-01 T141; QUIRKS Q-010); `GetEspionageValues(-1, spy)` admitted; spy 0/−1 without spies, owner 64, choice past the table, event −2 refused. Player event and EspionageChoicePopup NOT RUN (not met by T160). **Admit by (rest):** a save with a pending player event and a pending city event (VP events; C5u added eventchoicepopupcity.xml to the client's m2Ownership for the M4 path) — census 0 refusals, one staged answer, state = replay |
| 75 | **CL30: reads admitted (measured; window not reachable for Rome).** Blocking: Maya long count — `BUTTONPOPUP_CHOOSE_MAYA_BONUS` (CvNotifications.cpp:978, `ENDTURN_BLOCKING_MAYA_LONG_COUNT`); VP ChooseMayaBonus.lua | reads `Player.GetNumMayaBoosts`, `Player.GetUnitBaktun(unit)` (a Units ID), `Player.IsFreeMayaGreatPersonChoice`, `Player.IsProphetValid`; answer `Network.SendMayaBonusChoice(unit)` → new CL9 route | per baktun | — | **CL30:** `GetNumMayaBoosts`, `IsFreeMayaGreatPersonChoice`, `IsProphetValid`, `GetUnitBaktun(unit)` admitted (T141); unit −1/0.5 refused; `maya_bonus_choice` staged and rejected (no Maya blocker), state equal. **Conditional on the civilization** (Maya trait): admit only if the owner's human or a test save plays Maya; otherwise NOT REACHABLE in the owner game |
| 76 | **CL30: reads admitted (measured; window not reachable, LG1).** Blocking: UN vote — `BUTTONPOPUP_DIPLO_VOTE` (CvNotifications.cpp:779, `ENDTURN_BLOCKING_DIPLO_VOTE`); Expansion2 DiploVotePopup.lua | reads `Team.GetLeaderID`, `Team.IsEverAlive`; answer `Network.SendDiploVote(player)` → new route (whether VP raises it at all depends on `Game.IsUnitedNationsActive` and the League rules: check first) | per vote | — | **CL30:** `Team.IsEverAlive`, `Team.GetLeaderID` admitted (T141); `diplo_vote` staged and rejected (no vote), the 2-argument form refused by the bridge, state equal. **Admit by (rest):** a save with a diplomatic-victory vote pending; may be NOT REACHABLE under VP League rules (report which) |
| 77 | **CL30: admitted (measured, 5 controls).** Blocking: production chooser remainder — `BUTTONPOPUP_CHOOSEPRODUCTION` (CvNotifications.cpp:812) in EUI CityView.lua beyond rows 17/60 | mutations in the city screen: `Game.CityPurchaseUnit/Building/Project`, `Game.SelectedCitiesGameNetMessage`, `Game.DoControl`, `City.SetBuildingHidden`, `City.ClearHiddenBuildings`, `Network.SendCityBuyPlot`, `SendDoTask`, `SendSellBuilding`, `SendSetCityAIFocus`, `SendSetCityAvoidGrowth` → each a shared command (purchase, buy plot, sell, focus, avoid growth) staged inside the response, or refused with a stated reason; `UI.SetCityScreenViewingMode` UI-only; `UI.UpdateCityScreen` is a client gap | per click | — | **CL30:** inside the T141 production choice (city 1174) each EUI CityView control as its handler sends it, one transaction each: `SendSetCityAIFocus` there and back (`city_focus`), `SendSetCityAvoidGrowth` there and back (`city_avoid_growth`), `Game.CityPurchaseUnit` (`city_purchase` UNIT_WORKBOAT, 120 gold) — returned 1, one shared command each (5/5); buy plot not offered (no buyable plot); `CityPurchaseProject` refused (no shared command). Standalone replay of these commands NOT RUN. **Admit by (rest):** the T13x production choice (owner path, row 60's city): each control clicked once inside `civ5core_lua_pending_response`; one command each; state = standalone replay; the plain answer path (CityPushOrder) unchanged |
| 78 | **CL30: reads admitted (measured in the met states).** Blocking: leader screen branches not met on T130–T140 — VP DiscussionDialog.lua and EUI LeaderHeadRoot.lua (Events.AILeaderMessage, R6 mandatory diplomacy) | reads in the leader window (`cl8ReadAllowed` scope): `Game.GetBorderPromiseDuration`, `GetExpansionPromiseDuration`, `GetMilitaryPromiseDuration`, `Player.CanRequestCoopWar`, `GetNegativeArchaeologyPoints`, `GetNegativeReligiousConversionPoints`, `GetRecentIntrigueInfo`, `HasRecentIntrigueAbout`, `IsActHostileTowardsHuman`, `IsAskedToStopConverting`, `IsAskedToStopDigging`, `IsDenounceMessageTooSoon`, `IsDoFMessageTooSoon`, `IsDontSettleMessageTooSoon`, `IsStopSpyingMessageTooSoon`, `MoveRequestTooSoon` (CvDiplomacyAI getters; player arguments → slot checks), `Team.GetNumTurnsLockedIntoWar`, `Player.OwnsReligion`; `Player.DoTradeScreenOpened` and the client's `UI.OnHumanDemand/OnHumanOpenedTradeScreen/AddPopup` stay answer/UI routes | per message | — | **CL30:** the 18 reads in the leader window at T131 (speaker 16), census 24/24 (refused: player −1, minor slot 50, 0.5, intrigue 64, coop target 64, team −1), state equal; 20 leader windows answered T131→T160. Unseen states (demand, denounce warning, coop-war request, stop converting/digging/spying) NOT RUN. **Admit by (rest):** saves with the AI states not yet seen (demand, denounce warning, coop-war request, stop-converting/digging/spying requests): census per state in the leader window, 0 refusals, state dump equal (the CL10 cache-byte method) |
| 79 | **CL30: confirmed for the choosers met by T160.** Blocking choosers with **no own gap** (static): SocialPolicyPopup (`CHOOSEPOLICY`), ChooseIdeology, ChoosePantheon (`FOUND_PANTHEON`, reformation), ChooseReligion (`FOUND_RELIGION`, enhance), ChooseFreeItem, ChooseFaithGreatPerson, TechTree, EventChoicePopup, DiploTrade | none beyond row 73's tooltips and the compatibility branches (EUI_core_library `Deal.Add*` / `GetDemandingPlayer`, CL10 UNAVAILABLE) | — | — | **CL30 (state30-05, T130→T160):** SocialPolicyPopup (T143, `BUTTONPOPUP_CHOOSEPOLICY`, 21 natives) **0 refusals**, state equal; TechTree twice (T134, T143) PASS; DiploTrade in the 20 leader windows. ChooseReligion, ChooseFreeItem, ChoosePantheon, ChooseIdeology, ChooseFaithGreatPerson, EventChoicePopup not met by T160. **Confirm by (rest):** the first occurrence on the client's long-game path — the census must show 0 refusals; a refusal there is an audit miss to be added to this table |
| 80 | **Project CL28.** Informational, frequent after T140: NotificationPanel (EUI) on new notification kinds (city-state quests, protection, score tooltips) | 24 VP natives not admitted in the window (e.g. `Player.GetActiveQuestForPlayer`, `GetQuestData2`, `GetTurnLastPledgedProtectionByMajor`, `GetScoreFrom*` ×13, `IsMinorCivActiveQuestForPlayer`, `GetMinorCivType`), `Player.DoBeginDiploWithHuman` (mutation); MP-only `Network.*` reads (not reached in single player) | per notification | — | **Admit by:** census of `UpdateCivListNow` and the notification tooltips at the first city-state quest / protection notification after T140 (CL12/CL16 method) |
| 81 | **Project CL28.** Informational: city-state screens — CityStateDiploPopup / CityStateGreetingPopup (`BUTTONPOPUP_CITY_STATE_GREETING` CvMinorCivAI.cpp:5395/5401, `_MESSAGE` CvNotifications.cpp:798) and EUI CityStateStatusHelper | 48 own gaps: reads (`Player.CanMajor*`, `GetBuyoutCost`, `GetFriendshipFromGoldGift/UnitGift`, `GetMajorBully*Details`, …) and mutations `Game.DoMinorBullyAnnex/Gold/Unit`, `DoMinorBuyout`, `DoMinorGoldGift`, `DoMinorPledgeProtection` → shared commands | per meeting | — | **Admit by:** meeting a new city-state (greeting) and one gift/pledge on a post-T140 save: census 0 refusals, each action one command, state = replay |
| 82 | **Project CL28.** Informational: war/peace confirmations — DeclareWarPopup (`DECLAREWARMOVE`, CvUnit.cpp:30343 `CheckDOWNeededForMove`), GenericPopup DeclareWarMove/RangeStrike/PlunderTradeRoute, MinorCivEnterTerritory, ConfirmCommand, ConfirmImprovementRebuild, ReturnCivilian, BarbarianRansom, Annex, LiberateMinor, ConfirmGift, MinorCivGold | `Game.SelectionListGameNetMessage` / `SelectionListMove` (mutations: the confirmed move/mission → existing `move_to`/mission commands), `Network.SendChangeWar`, `SendIgnoreWarning`, `SendReturnCivilian`, `SendBarbarianRansom`, `SendGiftUnit`, `SendMinorCivEnterTerritory` (refused today by `cl9OtherNetwork` in the window; idle they pass to the client), reads `Team.GetLeaderID/GetNameKey/IsMinorCiv/IsOpenBordersTradingAllowedWithTeam`, `Plot.GetTeam/IsCity`, `Unit.GetCaptureUnitType`, `Game.GetRelationshipDuration`, `Player.GetDoFCounter/GetDenouncedPlayerCounter/IsHasDefensivePactWithPlayer/GetTradeRoutes(ToYou)` | per confirmation | — | **Admit by:** a move into a neutral major's / city-state's territory on the owner save (idle and inside a returned choice): popup census, the confirmed move = the plain `move_to`, a war declaration needs a new `declare_war` command (none in host/core/commands.h today), state = replay |
| 83 | **Project CL28.** Informational splashes with **no own gap**: WonderPopup, NewEraPopup (CvTeam.cpp:8670), GoldenAgePopup (CvPlayer.cpp:24814), NaturalWonderPopup (CvPlot.cpp:12226), GreatPersonRewardPopup (CvCityCitizens.cpp:3468), TechAwardPopup, GoodyHutPopup, BarbarianCampPopup, TextPopup, EventPopup, LeagueSplash (4 own: League reads) | only row 73's tooltips (Wonder/TechAward/GreatWork) | per splash | — | **Confirm by:** first occurrence on the long-game path, census 0 refusals |
| 84 | **Project CL28.** Informational, player-opened overviews (not blocking): Espionage (37 own), VictoryProgress (32), Vassalage (28), Religion (23), Culture (24, rows 45/56 cover its listeners), Corporations (22), ChooseInternationalTradeRoute (20) / TradeUnitNewHome (11), TradeRouteOverview (14), Military (11), NotificationLog (7), LeagueProject (7), VoteResults (5), WhosWinning (3), AdvisorModal (4) | per-screen read lists in the evidence (`windows[*].gaps`); trade-route and spy screens also send `Network.*` mutations | per screen | — | **Admit by:** opening each screen in the idle state first (natives pass there), then inside a returned choice only if the client opens it there; lowest priority |

**Dirty bits** (C5p `dirty_table`; the engine flush implements the order, the coalescing, the cancel, 18 → 21 and the
turn-change drop; class against CL18's transport column):

| Bit | `InterfaceDirtyBits` | CL18 transport | CL19 Lua event (C5p) | Delivery | Class |
|---|---|---|---|---|---|
| 0 | `SelectionCamera_DIRTY_BIT` | none | none (consumed by the update: lookAtSelectionPlot(false) when set and the active player's turn is active; lookAtSelectionPlot clears the bit) | flush: `look_at_selection_plot` (camera request) on the active turn, then cleared | CORRECTED |
| 1 | `Fog_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 2 | `Waypoints_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 3 | `PercentButtons_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 4 | `MiscButtons_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 5 | `PlotListButtons_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 6 | `SelectionButtons_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 7 | `CitizenButtons_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 8 | `ResearchButtons_DIRTY_BIT` | `SerialEventResearchDirty` | `Events.SerialEventResearchDirty()` | flush position 6 | BINARY |
| 9 | `Event_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 10 | `Center_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 11 | `GameData_DIRTY_BIT` | `SerialEventGameDataDirty` | `Events.SerialEventGameDataDirty()` | flush position 7 | BINARY |
| 12 | `Score_DIRTY_BIT` | `SerialEventScoreDirty` | `Events.SerialEventScoreDirty()` | posted inside setDirty (true and false), never flushed | CORRECTED |
| 13 | `TurnTimer_DIRTY_BIT` | `SerialEventTurnTimerDirty` | `Events.SerialEventTurnTimerDirty()` | flush position 8 | BINARY |
| 14 | `Help_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 15 | `MinimapSection_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 16 | `SelectionSound_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 17 | `Cursor_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 18 | `CityInfo_DIRTY_BIT` | `SerialEventCityInfoDirty` | `Events.SerialEventCityInfoDirty()` | flush position 2 | CORRECTED |
| 19 | `UnitInfo_DIRTY_BIT` | `SerialEventUnitInfoDirty` | `Events.SerialEventUnitInfoDirty()` | flush position 5 | BINARY |
| 20 | `Popup_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 21 | `CityScreen_DIRTY_BIT` | `SerialEventCityScreenDirty` | `Events.SerialEventCityScreenDirty()` | flush position 3 | CORRECTED |
| 22 | `InfoPane_DIRTY_BIT` | none | `Events.SerialEventInfoPaneDirty()` | flush position 4 | CORRECTED |
| 23 | `HighlightPlot_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 24 | `ColoredPlots_DIRTY_BIT` | none | `Events.SerialEventCityHexHighlightDirty()` | flush position 9 | CORRECTED |
| 25 | `BlockadedPlots_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 26 | `Financial_Screen_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 27 | `Foreign_Screen_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 28 | `Soundtrack_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 29 | `Domestic_Advisor_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 30 | `Advanced_Start_DIRTY_BIT` | none | none | not flushed; dropped at a turn change | BINARY |
| 31 | `NationalBorders_DIRTY_BIT` | none | none (consumed natively: UpdateAllCountryBorders (slot 105); no Lua event) | flush position 1 (in `native`) | CORRECTED |
| 32 | `Policies_DIRTY_BIT` | none | `Events.EventPoliciesDirty()` | flush position 10 | CORRECTED |
| 33 | `PlotData_DIRTY_BIT` | none | none (consumed natively: plot-data object refresh; no Lua event) | flush position 11 (in `native`) | CORRECTED |
| 34 | `EspionageScreen_DIRTY_BIT` | `SerialEventEspionageScreenDirty` | `Events.SerialEventEspionageScreenDirty()` | flush position 12 | BINARY |
| 35 | `LeagueScreen_DIRTY_BIT` | `SerialEventLeagueScreenDirty` | `Events.SerialEventLeagueScreenDirty()` | flush position 13 | BINARY |
| 36 | `GreatWorksScreen_DIRTY_BIT` | `SerialEventGreatWorksScreenDirty` | `Events.SerialEventGreatWorksScreenDirty()` | flush position 14 | BINARY |

**Measured** (probe state19-06 and its equal repeat state19-07, final core `802c7421`; every raw pair 0 bytes):

| Frame | Stream | Delivered (direct, then flush) | Natives / refused | Result |
|---|---|---|---|---|
| load (T128 idle) | — | flush: `CityInfoDirty` | 0 refused | — |
| R129 (returned choice, 6,180 records) | 2,905 `setDirty`, 1,805 dim flags, 321 `SetSpecificCityInfoDirty`, 82 status | `ActivePlayerTurnEnd`, 41+41 `AIProcessingStarted/EndedForPlayer`, `ActivePlayerTurnStart`, `EndTurnBlockingChanged(-1,2)`, 86 `EndTurnDirty`, 9 `ScoreDirty` (setDirty 12), 1,805 `UnitShouldDimFlag`, 321 `SpecificCityInfoDirty`; flush 18, 19, 11, 13, 24, 35, 36 (21 suppressed by 18; turn change dropped 2, 4, 6, 12, 14; camera request) | 4,490 / **0** (CL18: 1) | TopPanel `Turn: 129`; End Turn `CHOOSE PRODUCTION` |
| city select (returned choice) | ClearSelectionList, selectCity, CL6 up, updateCityScreen + its 12 bits | `ScoreDirty`; flush 21, 19, 8, 11, 24 (CityScreenDirty from bit 21, no direct event) | 0 refused | the selection list holds 18 buttons incl. Library |
| Library response | — | — | 0 refused | `production_push 1 4 BUILDING_LIBRARY` ok; `civ5core_ui_set_city_screen(0)` after it (the exe's close on SerialEventExitCityScreen) |
| resume (idle T129) | 24 records | `SpecificCityInfoDirty`, `NotificationRemoved(324,0)`, `EndTurnBlockingChanged(2,3)`, `EndTurnDirty`, `ScoreDirty`; cycle frame: counter 1 → 0, `UpdateSelectionList` (AutoUnitCycle 0: no head); flush 18, 19, 8, 11, 24 (21 suppressed) | 4,023 / 0 | no head unit; End Turn `A UNIT NEEDS ORDERS` |
| End Turn click → select 1002 | setNoSelectionListCycle, selectUnit, counter 0, 6/19 | flush `UnitInfoDirty`; cycle frame `UpdateTestEndTurn` | 4,272 / 0 | UnitPanel shows 1002, Fortify enabled |
| Fortify 1002 | changeCycleSelectionCounter 2+1 | `UnitInfoDirty`; 3 idle frames, the 3rd runs `UpdateSelectionList` | 4,271 / 0 | `1 7 129 human_active 0 1002 fortify -1 -1 -` |
| CycleLeft → 1758, Fortify; CycleLeft → 1003, Fortify | ClearSelectionList (non-empty), selectUnit | `UnitSelectionCleared`, `UnitInfoDirty` | 4,273, 4,272, 4,305 / 0 | `unit_cycle 1 0`, fortify `1 9 … 1758`, `unit_cycle 1 0`, fortify `1 11 … 1003` |
| last fortified | SetEndTurnBlockingChanged(3,-1), UpdateEndTurn, setCanEndTurn | `EndTurnDirty` ×2, `EndTurnBlockingChanged`, `UnitInfoDirty` | 4,316 / 0 | End Turn `NEXT TURN` |
| End Turn click | — | `Game.DoControl(CONTROL_ENDTURN)` | 11 / 0 | **T130** (`mandatory_choice`, blocking 2) |

Popup type 16 delivered as `{Type 16, Data1 1174, Data2 1, Data3 62, Data4 0 (iFlags), Data5 0, Option1/2 false,
Text "", Priority 10000}` (C5P-POPUP-01). One command per action: 5 commands after the Library (3 fortify, 2
`unit_cycle`), as CL18.

# CL18 resume-time callbacks: the interim resume contract (every row INTERIM; superseded by the CL19 table above)

CL18's [contract](core/README.md#cl18) is additive: one new ABI (`civ5core_ui_cycle_frame`), one engine answer
(`IsProcessingGameCoreMessages`), the C5-SELECT-02 form of `UI.SelectUnit`, one read (`Unit.MovesLeft`) and an
additive `window_reads` field in `civ5core_choice_lua_operations`. The table names, for each engine callback the
client must deliver around the R129 production answer, the Lua event, payload, order and multiplicity. It is derived
from vp-src (ICvDLLUserInterface.h, CvEnums.h `InterfaceDirtyBits`, the CvGame/CvPlayer/CvUnit producers) and the
installed consumers (CP ActionInfoPanel and InGame; EUI UnitPanel, TopPanel, NotificationPanel, CityView,
UnitFlagManager, CityBannerManager). The exe is not inspected, so **every row is INTERIM until an owner-present
measurement**, as CL16's GameplaySetActivePlayer and CL17's updateCityScreen.

**The native frame.** One native frame is one drain of `civ5core_ui_drain_callbacks` **repeated until it returns
`[]`** at a returned or idle boundary (a call returns at most 4096 records; the R129 frame holds about 6,000, and
the T129 activation is at its end). The client delivers, in this order:

1. the direct events below, in stream order;
2. the frame's dirty transports, coalesced;
3. one update tick of every loaded context (`ContextPtr:SetUpdate`).

At **idle** the client then calls `civ5core_ui_cycle_frame` once per frame. The call is a no-op that returns
`counter_after` 0 when nothing is pending; whatever it publishes is delivered as the next frame. The
R129 frame (the T128 end, the AI turns and the T129 activation, published before the choice returned) is delivered
in the returned T129 choice after the CL16 leave; `CL8.LeavingLeaderViewMode` keeps its own C5h delivery. No cycle
frame runs there: the ABI is idle-only, so the counter waits for T129 idle.

| Stream record (`ui`/`engine`) | Lua delivery | Payload | Order / multiplicity |
|---|---|---|---|
| `ui.PublishActivePlayerTurnStart` | `Events.ActivePlayerTurnStart()` | none | stream order, once per record |
| `ui.PublishActivePlayerTurnEnd` | `Events.ActivePlayerTurnEnd()` | none | stream order, once per record |
| `ui.SetEndTurnBlockingChanged(ePrev, eNew)` | `Events.EndTurnBlockingChanged(ePrev, eNew)` | two integers, engine order | stream order, every record (CvPlayer.cpp:34370-34410 does not deduplicate) |
| `ui.UpdateEndTurn`, `ui.PublishEndTurnDirty` | `Events.SerialEventEndTurnDirty()` | none | stream order, every record (ActionInfoPanel handles each one, C5-DIRTY-04) |
| `ui.setDirty(bit, true)` | the bit's transport (table below) | none | once per bit per frame, after the direct events, in first-set order |
| `ui.setDirty(bit, false)` | nothing | â€” | cancels a pending `true` of that bit in the same frame |
| `ui.setInterfaceMode(m)` | `Events.InterfaceModeChanged(old, m)` when `m` differs from the current mode | two integers | stream order; nothing when equal (measured: always equal, mode 1) |
| `ui.setCycleSelectionCounter(n)`, `ui.changeCycleSelectionCounter(d)` | no Lua event; the counter is consumed by `civ5core_ui_cycle_frame(handle, AutoUnitCycle)`, called once per idle frame | the user option, 0 or 1 | see Selection |
| `ui.selectUnit`, `ui.ClearSelectionList` (a native selection change) | no direct event; marks `UnitInfo_DIRTY_BIT` in the frame, so `Events.SerialEventUnitInfoDirty()` | â€” | coalesced with the dirties |
| `engine.GameplayUnitShouldDimFlag(pThisUnit, bDim)` | `Events.UnitShouldDimFlag(owner, unitID, bDim)` (UnitFlagManager.lua:1077) | three values | stream order, every record |
| `ui.RemoveNotification(iID, ePlayer)` | `Events.NotificationRemoved(iID, ePlayer)` (C5m names) | two integers | stream order |
| `ui.updateCityScreen` | `Events.SerialEventCityScreenDirty()` | none | CL17 rule |
| everything else (`PublishPlayerTurnStatus` (Q06), `SetSpecificCityInfoDirty`, `AddNotification` (C4 rule), `Gameplay*` visuals, `TradeVisuals_*`, `UpdateCountryBorder`, `setCanEndTurn`, `setHasMovedUnit`, `RemoveFromSelectionList`, `doTurn`, `PublishNewGameTurn`, ...) | not part of this contract | â€” | retained |

**Dirty bits.** The complete table follows (CvEnums.h:992-1032; declaration order is the value). A bit has a
transport when an installed Lua file subscribes to the event of that name. Repeated `true` records of one bit in a
frame coalesce to one delivery; the installed consumers coalesce again on their own (C5-DIRTY-01 TopPanel,
-02 UnitPanel, -03 NotificationPanel).

| Bit | `InterfaceDirtyBits` | Lua transport |
|---|---|---|
| 0 | `SelectionCamera_DIRTY_BIT` | none (no installed Lua subscriber) |
| 1 | `Fog_DIRTY_BIT` | none (no installed Lua subscriber) |
| 2 | `Waypoints_DIRTY_BIT` | none (no installed Lua subscriber) |
| 3 | `PercentButtons_DIRTY_BIT` | none (no installed Lua subscriber) |
| 4 | `MiscButtons_DIRTY_BIT` | none (no installed Lua subscriber) |
| 5 | `PlotListButtons_DIRTY_BIT` | none (no installed Lua subscriber) |
| 6 | `SelectionButtons_DIRTY_BIT` | none (no installed Lua subscriber) |
| 7 | `CitizenButtons_DIRTY_BIT` | none (no installed Lua subscriber) |
| 8 | `ResearchButtons_DIRTY_BIT` | `Events.SerialEventResearchDirty()` (name match only; set with PercentButtons at CvPlayer.cpp:34432-34433) |
| 9 | `Event_DIRTY_BIT` | none (no installed Lua subscriber) |
| 10 | `Center_DIRTY_BIT` | none (no installed Lua subscriber) |
| 11 | `GameData_DIRTY_BIT` | `Events.SerialEventGameDataDirty()` |
| 12 | `Score_DIRTY_BIT` | `Events.SerialEventScoreDirty()` |
| 13 | `TurnTimer_DIRTY_BIT` | `Events.SerialEventTurnTimerDirty()` |
| 14 | `Help_DIRTY_BIT` | none (no installed Lua subscriber) |
| 15 | `MinimapSection_DIRTY_BIT` | none (no installed Lua subscriber) |
| 16 | `SelectionSound_DIRTY_BIT` | none (no installed Lua subscriber) |
| 17 | `Cursor_DIRTY_BIT` | none (no installed Lua subscriber) |
| 18 | `CityInfo_DIRTY_BIT` | `Events.SerialEventCityInfoDirty()` |
| 19 | `UnitInfo_DIRTY_BIT` | `Events.SerialEventUnitInfoDirty()` |
| 20 | `Popup_DIRTY_BIT` | none (no installed Lua subscriber) |
| 21 | `CityScreen_DIRTY_BIT` | `Events.SerialEventCityScreenDirty()` (CL17 delivers `ui.updateCityScreen` the same way) |
| 22 | `InfoPane_DIRTY_BIT` | none (no installed Lua subscriber) |
| 23 | `HighlightPlot_DIRTY_BIT` | none (no installed Lua subscriber) |
| 24 | `ColoredPlots_DIRTY_BIT` | none (no installed Lua subscriber) |
| 25 | `BlockadedPlots_DIRTY_BIT` | none (no installed Lua subscriber) |
| 26 | `Financial_Screen_DIRTY_BIT` | none (no installed Lua subscriber) |
| 27 | `Foreign_Screen_DIRTY_BIT` | none (no installed Lua subscriber) |
| 28 | `Soundtrack_DIRTY_BIT` | none (no installed Lua subscriber) |
| 29 | `Domestic_Advisor_DIRTY_BIT` | none (no installed Lua subscriber) |
| 30 | `Advanced_Start_DIRTY_BIT` | none (no installed Lua subscriber) |
| 31 | `NationalBorders_DIRTY_BIT` | none (no installed Lua subscriber) |
| 32 | `Policies_DIRTY_BIT` | none (no installed Lua subscriber) |
| 33 | `PlotData_DIRTY_BIT` | none (no installed Lua subscriber) |
| 34 | `EspionageScreen_DIRTY_BIT` | `Events.SerialEventEspionageScreenDirty()` |
| 35 | `LeagueScreen_DIRTY_BIT` | `Events.SerialEventLeagueScreenDirty()` |
| 36 | `GreatWorksScreen_DIRTY_BIT` | `Events.SerialEventGreatWorksScreenDirty()` |

**Selection: setCycleSelectionCounter and the first head unit.** The DLL asks for an automatic selection by setting
the exe's cycle counter (CvPlayer.cpp:34053 at turn activation with nothing selected; CvUnitMission after a mission).
Interim: the exe counts the counter down once per frame and, when it reaches 0, calls
`ICvGame1::UpdateSelectionList` (CvDllGame.cpp:500 -> `CvGame::updateSelectionList`, CvGame.cpp:2004).
`civ5core_ui_cycle_frame(handle, auto_unit_cycle)` is that frame. It is idle only: it decrements a positive counter,
and on reaching 0 runs the DLL function with `DoAutoUnitCycle` answered by the user's **AutoUnitCycle** option.

The owner profile has `AutoUnitCycle = 0` (UserSettings.ini). So `updateSelectionList` returns at its first line, and
CP ActionInfoPanel's `OnEndTurnBlockingChanged` returns at `OptionsManager.GetAutoUnitCycle()`. **At T129 idle no unit
is head-selected** (measured): UnitPanel shows no unit and the End Turn button reads `A UNIT NEEDS ORDERS`
(blocking 3, ENDTURN_BLOCKING_UNITS). The first selection is then the player's, through the original End Turn button
(ActionInfoPanel `OnEndTurnLeftClicked`):

- `EndTurnsForReadyUnits(true)` runs for linked units only (there are none);
- then `Actions.SelectUnit(player:GetFirstReadyUnit(), true)`, which is `UI.LookAt(plot, 0)`, `UI.SelectUnit(unit)`
  and `Events.GameplayFX`.

`CvPlayer::GetFirstReadyUnit` returns the first unit of the player's unit list that is ReadyToMove, not delayed-death
and not TurnProcessed: **1002**. The list order is 1002, 1003, 1628 (not ready), 1758. After 1002's fortify, UnitPanel
`CycleLeft` (`Game.CycleUnits(true, true, false)`, the `unit_cycle 1 0` command, CvUnitCycler) selects **1758**, and
after its fortify, **1003**.

With AutoUnitCycle = 1 two rules would apply. ActionInfoPanel's listener would select 1002 (the first standby unit in
`Player:Units()`) before the counter expires. The DLL's own rule (`CvMap::findUnit(0,0)`, the nearest ready unit to
plot 0,0) would pick 1003 (distance 45 against 83 and 84), but only if nothing were selected by then.

What Lua sees:

- **`UI.SelectUnit(unit[, clear[, toggle, sound]])`** follows C5-SELECT-02: argument 2 by Lua boolean conversion, 3/4
  integers defaulting to 0. The installed callers pass the unit alone (bClear false). This engine's selection list
  holds at most one unit, so that is the replacement selection (interim; group selection is not measured). Toggle or
  sound non-zero still refuse.
- **A native selection change** is delivered as `SerialEventUnitInfoDirty` (above). EUI UnitPanel's update then emits
  the Lua-origin `Events.UnitSelectionChanged` itself (UnitPanel.lua:2003-2013, C5-SELECT-05):
  `(player, unitID, hexX, hexY, 0, true, false)` for the new head unit and `(player, oldID, 0, 0, 0, false, false)`
  for the previous one. The client must not add a native copy.
- **`UI.LookAt` and `UI.LookAtSelectionPlot`** are camera requests of the map line (client-provided).
- The DLL path `CvGame::selectUnit` (`unit_cycle`, `UpdateSelectionList`) also calls `IncrementFirstTimeSelected`. The
  Lua `UI.SelectUnit` path selects through the CL4 adapter only, as `civ5core_ui_select_unit` always has.

**`Game.IsProcessingMessages()`** (CvLuaGame.cpp:3311 -> `IsProcessingGameCoreMessages`, read first by the End Turn
click) answers `false` for the attached client. This engine applies game-core messages synchronously inside
`civ5core_submit`/`end_turn`, so client Lua never runs while one is applied (interim). Before CL18 the call was an
unsupported engine stub, which ends the native process.

**CL17 Q7.** Inside the Library response, the CityView exit listener (CityView.lua:2762-2767) may now read
`unit:MovesLeft()` on `UI.GetLastSelectedUnit()`. The read is admitted with the CL9 choice reads (`CvLuaUnit::lMovesLeft`,
a getter). The listener's `UI.SelectUnit(unit)` is **staged**, like CL17's `ClearSelectedCities`: it is applied after
the staged answer returns `ok`, and only when no unit is head-selected and the unit is alive and the active human's. A
refused or failed response selects nothing.

**Measured** (probe state18; installed contexts CityView, LeaderHeadRoot, NotificationPanel, TopPanel, RandomVCPopup,
ActionInfoPanel and UnitPanel; every raw pair 0 bytes):

| Frame | Records | Delivered | Natives / refused | Bytes | Result |
|---|---|---|---|---|---|
| R129 (returned choice, after the leave) | 6,180 in two pulls (the activation in the second) | `ActivePlayerTurnEnd`, `ActivePlayerTurnStart`, `EndTurnBlockingChanged(-1, 2)`, 83 `SerialEventEndTurnDirty`, 1,805 `UnitShouldDimFlag` (no subscriber loaded), and once each `GameData`, `CityInfo`, `CityScreen`, `UnitInfo`, `Score`, `TurnTimer`, `LeagueScreen`, `GreatWorksScreen` dirty | 4,266 / 1 (`Player.GetUnitByID`, the UnitPanel ribbon, UnitPanel.lua:486) | 0 | TopPanel `Turn: 129`; End Turn `CHOOSE PRODUCTION` (blocking 2) |
| resume (Library tail + `end_turn_interactive`) | 9 | `NotificationRemoved(324, 0)`, `EndTurnBlockingChanged(2, 3)`, `SerialEventEndTurnDirty`, `CityScreen` and `CityInfo` dirty | 3,980 / 0 | 0 | no head unit; End Turn `A UNIT NEEDS ORDERS` (blocking 3) |
| End Turn click | — | `UI.SelectUnit(1002)` (GetFirstReadyUnit), `UI.LookAt` | 19 / 0 | 0 | head 1002 |
| select | `ui.selectUnit` | `SerialEventUnitInfoDirty` | 4,272 / 0 | 0 | UnitPanel shows 1002: CycleLeft shown, 9 action buttons, Fortify enabled |
| Fortify click | — | `Game.HandleAction(465)`, CanHandleAction true | 4 / 0 | 0 | `1 7 129 human_active 0 1002 fortify -1 -1 -` ok |
| fortified | `changeCycleSelectionCounter` 2+1, `setInterfaceMode(1)` | `SerialEventUnitInfoDirty` | 4,271 / 0 | 0 | 4 cycle frames; the 4th runs UpdateSelectionList (AutoUnitCycle 0: no change) |
| CycleLeft, select, Fortify, fortified (twice) | `ClearSelectionList`, `selectUnit` | `SerialEventUnitInfoDirty` | 4,273 and 4,305 / 0 | 0 | `unit_cycle 1 0` -> 1758, fortify `1 9 ...`; `unit_cycle 1 0` -> 1003, fortify `1 11 ...` |
| last fortified | `SetEndTurnBlockingChanged(3, -1)`, `UpdateEndTurn` | `EndTurnBlockingChanged`, `SerialEventEndTurnDirty`, `SerialEventUnitInfoDirty` | 4,311 / 0 | 0 | End Turn `NEXT TURN` |
| End Turn click | — | `EndTurnsForReadyUnits(true)` (no linked candidate), `Game.DoControl(13)`, CanDoControl true | 11 / 0 | 0 | `end_turn` -> **T130** (`mandatory_choice`, blocking 2) |

The leftover counter of the activation (`setCycleSelectionCounter(1)` in the R129 frame) cannot run at R129 (the ABI
is idle-only); the probe ran cycle frames after the frames that requested one, so it expired after the first
fortify. With AutoUnitCycle 0 the outcome is the same either way.

# CL17 R129 production answer: the city-screen refresh request, the selection list, the popup fields

CL17's [contract](core/README.md#cl17) is additive and the C ABI is unchanged. It adds two `UI`
functions and two admitted reads.

**`ui.updateCityScreen` (CL6 HUD callback stream).**

- *When it is published.* The CL4/CL6 adapter publishes it on every `updateCityScreen(pOldCity)`.
  That covers `UI.DoSelectCityAtPlot` / `selectCityFromCommand` (lua_bridge_adapters.h) and every
  unblocked `civ5core_ui_set_city_screen` call. The payload is `pOldCity`: the head-selected city
  before the call, or null.
- *Measured vector.* At R129, the CHOOSEPRODUCTION handler's `DoSelectCityAtPlot(Rome)` publishes,
  in order:
  1. `ui.ClearSelectionList`
  2. `ui.selectCity` {0,1174}
  3. `CL6.CityScreenChanged` (`up` true)
  4. `ui.updateCityScreen` (`pOldCity` null)
  5. `CL8.CityScreenEntered`
- *What the original does.* The DLL declares it as `ICvUserInterface2::updateCityScreen`
  (ICvDLLUserInterface.h:84). The exe implements it, and that implementation was not inspected.
  The installed Lua consumes the city-screen refresh only through `Events.SerialEventCityScreenDirty`:
  EUI CityView.lua:2722 `UpdateCityView`, CP CityView.lua:1460, ProductionPopup.lua:938. The DLL's
  `setDirty(CityScreen_DIRTY_BIT)` is the other city-screen refresh request; its exe mapping is likewise
  not inspected.
- *What the client must run.* Deliver `ui.updateCityScreen` in stream order as
  `Events.SerialEventCityScreenDirty()` with no arguments, after `CL6.CityScreenChanged` has been
  delivered as `SerialEventEnterCityScreen`. Then run the CityView context's update
  (`ContextPtr:SetUpdate` -> `UpdateStuffNow`) on the next frame, still in the returned choice and
  outside a response.
- *Measured in the probe.* 4225 natives, 0 refused, raw pair 0 bytes. The selection list holds 18
  buttons, including Library (voids 1, 47).
- *Status.* The exe's exact mapping (event name, same-frame vs next-frame) is NOT established; this
  is the interim contract, derived from the subscribers.

**Choice-window reads.** `Game.IsUnitRecommended`, `Game.IsBuildingRecommended` and
`Game.IsProjectRecommended` are admitted in the returned choice, outside a transaction. Their
arguments must be (item, advisor), two numbers with an integer advisor in [0,4).

**`UI.ClearSelectedCities()` (new).** It clears the engine's selected city. Inside a returned-choice
response it is staged and applied only after the staged answer returns `ok`. At the returned boundary
it applies directly; other busy states refuse it.

**Other UI reads.**

- `UI.GetHeadSelectedUnit` is now admitted in the choice window (it was refused by the reentry check).
- `UI.GetLastSelectedUnit()` is new. It returns the last unit selected through the CL4 adapter in
  this session, or nil before the first selection.

**The original Library click** (CityView.lua:1178) runs inside `civ5core_lua_pending_response`. It
stages exactly `production_push 1 4 BUILDING_LIBRARY`, then auto-closes through `ExitCityScreen`.
The CityView exit listener inside that response reads `ClearSelectedCities`, `GetHeadSelectedUnit`,
`GetLastSelectedUnit` and `SetCityScreenViewingMode`, and the response still returns 1. After that:
resume, fortify ×3, End Turn -> T130.

The client must supply three things:

- `UI.SetCityScreenViewingMode` (exe presentation; the engine has no viewing mode).
- Synchronous delivery of the Lua-fired `Events.SerialEventExitCityScreen` to its listeners. The C5k
  client throws "UNKNOWN event producer semantics" for it.
- The CL6 city-screen transition when its CityView closes. NOT measured here.

**Popup fields for type 16** (from vp-src only).

- `CvPopupInfo` (CvStructs.h:121-145) holds exactly `iData1..3`, `iFlags`, `bOption1/2`,
  `eButtonPopupType` and `szText`. Constructor defaults are -1/-1/-1, 0, false, false, "".
- BUTTONPOPUP_CHOOSEPRODUCTION (CvNotifications.cpp:803-826) sets:
  - `Data1` = the city ID
  - `Data2` = the finished order (`m_iGameDataIndex`)
  - `Data3` = the finished item (`m_iExtraGameData`)
  - `Option2` = false (not purchase mode)
  - `Option1` = false and `iFlags` = 0, as defaults
- Measured at R129: Type 16, Data1 1174, Data2 1, Data3 62, Option1 false, Option2 false, Flags 0,
  Text "".
- `Choice1..3`, `Data4`, `Data5` and `Priority` are not CvPopupInfo fields, so the DLL never supplies
  them. What the exe puts into the Lua table is NOT established.
- No installed type-16 consumer reads them: EUI CityView 2810-2826 reads Type and Data1..3. Data4/5
  are read only by TechTree/SocialPolicyPopup, for popups that Lua itself creates. Leaving them nil
  is the contract.
- The engine payload's `iFlags` has no Lua field name in open sources, and no installed handler reads
  a `Flags` field.

# CL16 R129 window: the leave, the civ-list and TopPanel reads, GameplaySetActivePlayer at load

CL16's [contract](core/README.md#cl16) is additive. In the returned T129 mandatory choice, outside an
answer transaction:

- **The leave.** `UI.SetLeaderHeadRootUp(false)` is admitted only after the engine has already left
  (`leaderRootUp` false, so the call changes nothing), and `UI.GetLeaderHeadRootUp` is admitted as a
  read. LeaderHeadRoot `OnLeavingLeader` then dequeues with no input.
- **The civ list.** NotificationPanel `UpdateCivListNow` may read the CL12 callback reads,
  `Player.GetEspionageSpies` on the active player and `UI.HasMadeProposal(active player)`.
- **The top panel.** The TopPanel update (`UpdateTopPanelNow`, `ScanGP`) may read the
  `cl16WindowReads` getters (Game 1, Player 56, City 5, League 2).

Each window was measured with 0 refused calls, 0 commands and 0 changed bytes. In AI-progress
callbacks only `UI.IsPopupUp` is newly admitted; TopPanel's game reads stay refused there.

Goodbye's `UI.RequestLeaveLeader`, `Network.SendUpdateCityCitizens`, and everything inside answer
transactions keep their refusals.

New read `civ5core_load_active_player(handle)` returns the load-time
`Events.GameplaySetActivePlayer(active, previous)` payload, `[0,-1]` for the owner save. The DLL
publishes it only from `CvGame::setActivePlayer` (player changed, graphics initialized); the exe's
first-load producer is not established. Interim contract: the client delivers it once after its
contexts load, before its initial rebroadcast. Measured: RandomVCPopup hides, 0 refused calls, 0 changed
bytes. The bundle reuses CL15's gamecore, Lua, SQLite, zlib and host exe by hash; no VP patch.

# CL15 R129 through the original chains: returned mandatory-choice admissions

CL15's [contract](core/README.md#cl15) admits what the original R129 chains read
in the returned T129 mandatory production choice. Outside any answer
transaction in that window, `civ5core_ui_read`, `civ5core_hud_ui`,
`civ5core_ui_notifications`, `civ5core_notification_can_dismiss`,
`civ5core_lua_push_notification`, `civ5core_ui_set_input`,
`civ5core_ui_rebroadcast_notifications` and `civ5core_ui_update_notifications`
are admitted (each raw pair 0 bytes); pending diplomacy and responses keep the
old refusals. `civ5core_lua_pending_response` in a returned mandatory choice runs
the original handler as a CL9 choice transaction that must stage exactly one
answer call (NotificationPanel `GenericLeftClick` -> `notification_activate`,
CityView `handleBuildOrder` -> `production_push`); 1 = submitted and `ok`.
`civ5core_lua_choice_response` keeps its multi-call meaning; resume with
`civ5core_end_turn_interactive` as before. The CL9 choice-window UI list adds
`AltKeyDown`, `ShiftKeyDown`, `CtrlKeyDown`, `GetUnitPortraitIcon` and
`GetHeadSelectedUnit`; the CL9 Plot reads add `GetWorkingCity`.
`Network.SendUpdateCityCitizens` (citizen reallocation) and the Goodbye's
`UI.RequestLeaveLeader` after the committed Refuse stay refused (0 commands,
0 bytes). The CL15 bundle reuses CL14's gamecore, Lua, SQLite, zlib and host exe
byte-for-byte; no VP patch is added.

# CL14 state-4 Refuse: eager scratch clear inside the response

CL14's [contract](core/README.md#cl14) completes the original TradeLogic Refuse
(`OnBack`) inside `civ5core_lua_pending_response`. The staged state-4
`Deal.ClearItems` now clears the UI scratch deal at the original point (before
`DequeuePopup`), after taking a backup copy. A refused response restores the
scratch deal exactly; an accepted one keeps it cleared, which is also what the
native refusal command produces. After the clear the nested chain may read the
cleared scratch deal: pure CL8 `Deal` reads on that receiver
(NotificationPanel `IsPossibleToTradeItem` at 1526/1531/1543/1560), non-Deal
reads that take it as an argument, and `Player.CanMajorBullyGold`
(CityStateStatusHelper.lua:203; a CL10 cache read already admitted in the
state-12 response). Deal mutations, a second clear, cache reads that take the
deal, wrong-speaker or duplicate closes and second answers still refuse and
invalidate the transaction atomically. Raw pairs around refused responses change
0 serialized bytes. `civ5core_pending_lua_operations` keeps its keys; only the
`after_staged_clear` description is extended. Public signatures are unchanged.

`host/memory_gate.py` applies decision 118. It admits when free commit >= minimum,
or when free commit + (49152 - Z: pagefile AllocatedBaseSize) >= minimum and
available physical memory >= 4096 MB. Every check logs the free commit and the
expansion room. The engine's own 4096 MB open/load check is unchanged and counts raw free
commit only, so the Python gate for `cl3-open-*`/`cl3-load-*` also requires raw free commit
>= 4096 (added after one regression row was admitted on pagefile room and then refused by the
engine at 4044 MB, before GameCore loaded).
The CL14 bundle reuses CL13's `CvGameCore_Expansion2`, `r1_lua` and `r1_sqlite`
byte-for-byte; no VP patch is added.

# CL13 response window, phase memory gates and relinked gamecore

CL13's [exact boundary](core/README.md#cl13) completes the original answer
transactions of the two T128 decisions. Inside `civ5core_lua_pending_response`,
`UI.HasMadeProposal(recipient)` and `UI.IsAIRequestingConcessions()` are now
readable (published as `response_reads`). After a staged state-4 `ClearItems`,
the original DequeuePopup hide/show chain may still use non-`Deal` CL8 reads,
`callback_reads` and recipient `GetEspionageSpies`, as long as no argument is the
uncleared scratch deal (`after_staged_clear`). Everything else keeps its
CL8-CL12 meaning: `Deal` receivers, cache reads, mutations, second answers and
unrelated closes refuse and invalidate the whole transaction, with no command
submitted. `UI.ProposedDealExists` is not reached in either chain and stays
idle-only. Raw before/after pairs around answerless responses that execute the
whole chain change 0 serialized bytes, and the values equal the same reads
outside the response.

`civ5core_open` and `civ5core_load_save` apply decision 113: they refuse below
**4096 MB** free system commit with an explicit error. Every check is appended
to `CIV5_ENGINE_MEMORY_LOG` when that is set; a refusal also goes to stderr. Inside a
running process the 1024 MB floor is the cooperative running gate. Compiler and
linker runs still require 6144 MB (including the 43-civ link per the CL13 brief).

The CL13 bundle relinks `CvGameCore_Expansion2` with CL12's nested-text fix.
The delivered France message now contains "The Netherlands" and equals the
original's sentence. The [CL13 evidence](../stand/evidence/cl13-response-window.json)
indexes runs, pairs, gate logs, identities and the regression ledger. Existing
VP patch order is preserved; no new patch is added.

# CL12 returned diplomacy and Post-turn continuation

**Delivery is PARTIAL.** The frozen CL12 bundle uses the accepted CL11 gamecore,
because its 8192 MiB rebuild-link gate was unavailable. Host/core changes are
delivered; the nested-text source fix is not linked into that gamecore, and its
matching gamecore PDB is missing. Library-vector success does not close these
delivery gaps.

CL12's [exact boundary](core/README.md#cl12) adds state-12 scratch ClearItems,
recipient-only GetEspionageSpies and the specifically audited NotificationPanel
continuation. `callback_reads` and `callback_effects` enumerate these separately
from CL8 pure reads and CL10 cache writes. No permission is inferred from a
Get/Is name. ClearItems operates on the UI scratch object, outside serialized
proposed/current/historical deals; measured raw pairs and matching standalone
reads establish its zero-byte serialized effect. State-4 response ClearItems
retains its staged, atomic offer-refusal meaning.

Original state-4 TradeLogic may initialize only the scratch From/To participants
to the current recipient/speaker. The existing UI installer also exposes
`IsAIRequestingConcessions()` from the actual stored engine UI flag. These
additions do not admit gameplay deal edits, arbitrary players/receivers, response
reentry, synchronous hooks or AI-progress callbacks. Other missing providers
remain explicit errors. The unchanged client's exact reached boundary, including
any remaining callback/provider failures, is reported separately from native
probe success; client integration belongs to C5h.

The source fix resolves nested civilization/leader text-key arguments in the
native String overload before message substitution. Composed text, grammatical forms, literals
and missing-key fallback retain their previous paths. The C7c/C5e-style vectors
pass in the library-only executable. Integrated/client text acceptance remains
NOT RUN; the frozen gamecore still delivers the raw Netherlands key.

For the owner's specific Post-turn T128 save, native frame-only continuation
matches the ordinary driver's serialized boundaries through T129, in both the
attached core and standalone host. Therefore the existing
`end_turn_interactive` call immediately after this load is the gameplay-equivalent
continuation contract for C5h. Load itself does not start a hidden scheduler.
The client must initiate continuation without another user End Turn input and
route the actual active-player-turn-end event/state to original ActionInfoPanel:
transient NEXT TURN, then PLEASE WAIT while the AI is processed, then the original
leader dialog. This is not a policy to end arbitrary mid-turn saves, nor proof
of the closed executable's internal scheduling implementation or identical
adapter traces.

The [CL12 evidence](../stand/evidence/cl12-state12.json) records measured bundle
identities, provisional versus final runs, native exit status, raw byte counts,
standalone matches, unchanged-client limits, missing regression inputs and the
one-slot receipt ledger. The 43-civ link requires 8192 MiB free commit; no earlier
DLL or unrun regression is silently promoted when this gate is unavailable.
Other compile/link runs require 6144 MiB, native starts 4096 MiB, and cooperative
running-process checks 1024 MiB. Failed gates wait 60 seconds without killing
anything. The frozen core retains additional 6144 MiB guards at open/load_save;
the runner honors these and does not claim that those two entry points are
usable at the lower task floors. A proven refusal before GameCore loads is
NOT RUN with its original failed receipt retained, not a completed regression.
CL12 writes only its E area, with C >=30 GiB, E >=100 GiB and a 40 GiB
task cap. Existing VP patch order is preserved; no new patch is added.

# CL11 case mapping, pending opinion and SQL errors

CL11's [exact boundary](core/README.md#cl11) supersedes the three historical
CL10 limits below. Full Unicode case mapping uses the generated 5.1.0 UCD
table, with all 33 C7c vectors passing. Several tested versions fit; 5.1 is
the earliest, not a uniquely proven embedded version. String text keys resolve
first; the active formatter locale supplies contextual casing. UTF-8/UTF-16
conversion is strict, no normalization is applied, and malformed UTF-8/NUL
refuse. The existing loaded locale remains en_US; general switching is absent.

`Player.GetOpinionTable` is a separate published `callback_reads` entry,
admitted only for the current pending leader and recipient with optional
boolean debug. It is not added to pure/cache/hook/progress/mandatory lists.
The native three scenario accumulators and optional filtered modifier callback
are qualified with nonzero values, errors and complete raw before/after
snapshots: 20 pairs, zero bytes changed. The new callback scope prevents
notifications, UI responses/state mutation, scratch publication and embedding
reentry; all other native operations keep their explicit guards. Arbitrary
caller Lua effects and untested game branches are not claimed absent.

The mod-property installer rejects malformed `ModProperties` schemas.
Prepare/bind/step errors are errors; only SQLITE_DONE means no match. A failed
Lua registration can retry without retaining a live query on a closed DB.
Native exports are additive; two opt-in laboratory entries are not production
client services. No VP patches are added.

The [CL11 evidence](../stand/evidence/cl11-case-opinion.json) records official
download identities, candidate results, final bundle hashes, callback effects,
refusals, unchanged-client progress and all named NOT RUN regressions. The
unchanged client runs from hashed source copies on E. M3/M4 acceptance is not
inferred from a successful attached-engine probe. The final regression queue
starts with all 87 CL10 NOT RUN rows, uses one native slot and CL8-CL10 receipt
validation. `--cl11` is explicit; historical test defaults remain unchanged.
All CL10 memory/disk thresholds and 60-second waits apply to the separate
CL11 E area. No original game or Firaxis binary is opened, inspected or run.

# CL10 pending UI reads (historical; CL11 supersedes the three limits above)

CL10 adds the exact [audited permission delta](core/README.md#cl10). Eight
loaded ICvPreGame1 getters and three native pure reads are admitted in the
published pending/progress windows. Eleven original cache-writing UI methods
are admitted only in returned diplomacy/mandatory UI windows, including their
existing answer transactions; they remain refused in AI progress and
synchronous hooks. Gameplay mutation still requires the existing shared
commands. `cache_reads` is a separate published list, never a wildcard.

`UI.HasMadeProposal` returns the real ICvGameDeals1 integer target and
`UI.ProposedDealExists` its real boolean; both are idle-only. The additive mod
property installer reads an explicit private database and includes active
UI-only mods. It does not open owner data implicitly or install itself in the
client. Its property query currently returns false both for no match and SQL
failure; malformed-schema/SQL-error refusal remains unqualified. Missing
positional arguments in the attached Locale formatter return
one empty string plus a diagnostic. Old C ABI localization and standalone
formatting keep their meaning. Case conversion is qualified only for resolved
ASCII; non-ASCII refuses and CL-C4O-CASE remains PARTIAL.

The [CL10 evidence](../stand/evidence/cl10-pending-reads.json) distinguishes
raw snapshot byte deltas from live cache effects, separate-process replay
from client controls, marked copies from owner occurrences, and final-bundle
regressions from earlier attempts. No normalization is permitted. A zero raw
delta does not imply that nonserialized caches were unchanged. An unchanged
client run that stops before its first original answer does not establish M3
acceptance, even when the attached engine probe reaches R129.

CL10 output is confined to E:/civ5-cl10-20261016 through owned junctions, below
80 GiB. Before builds/loads/large writes require C free >=30 GiB and E free
>=100 GiB; compiler/load free commit >=6144 MiB and 43-civ link >=8192 MiB.
One native slot, jobs <=2, failed gates wait/recheck every 60 seconds. CL5/CL8/CL9
pending regressions run first, with exact input/binary receipts. Missing
inputs, unsafe inherited cleanup/termination and unadmitted rows are named
NOT RUN. Existing tests use their historical defaults unless `--cl10` is
explicitly requested. No installed data, reference bundle or VP source is
modified, and no original-game/x86 engine execution is part of this evidence.

# CL9 mandatory choices and private persistence

CL9 adds opt-in services; existing exports and standalone callers retain their
contracts. [Core API and exact boundaries](core/README.md#cl9),
[measured evidence](../stand/evidence/cl9-m4-engine.json) and the
[18-row launch reconciliation](cl9_probe/reconciled-m4.md) distinguish supplied
engine behavior from original-window/client acceptance. Overall CL9 remains
PARTIAL where named occurrences or historical mod-action execution are unproved.

- The disposable repaired snapshot publishes one database/text/dictionary
  identity for core and client. IGE has 196 English rows; gameplay table/schema
  equality is checked independently. SQL declarations without an execution log,
  absent declared files and dynamic addin DB effects are not silently called
  applied. Installed mods and the old pinned pair remain inputs.
- Tutorial reads the caller's copied `UserSettings.ini [TutorialSettings]`
  integer once before load. The original Lua service receives one integer;
  absent/invalid configuration is an error, never a default success value.
- Install `civ5core_lua_install_choices` before contexts cache native bindings.
  At a returned mandatory-choice pause only the published read/answer/UI list
  is permitted. Original answer calls map to individual shared `player_v1`
  commands. Policy/tenet messages remain separate from ideology messages.
  Forbidden calls, nested responses and Lua errors invalidate the staged
  handler. A multi-call handler submits in order and stops at the first native
  refusal; earlier accepted commands are not rolled back. Opening a choice
  itself neither accepts a command nor advances its sequence/protocol phase.
- Free and faith great-person rewards use distinct validated verbs and consume
  one corresponding reward. Maya Long Count, archaeology and the other named
  unreached original popup paths remain NOT RUN. Full popup population is not
  inferred from a successful answer handler or a native producer.
- Private v2 saves require a healthy active human checkpoint or returned
  mandatory choice. Caller paths must be new and contained within an explicit
  ordinary local directory. Overwrite, traversal, device/stream paths, reparse
  ancestors and sidecar collisions refuse. Publication failures retain new
  artifacts. Exact gameplay/callback journal bytes and presence are retained in
  hash-bound `.journals` companions; private load preserves its new load
  diagnostics as `.jsonl.load` before restoring the checkpoint journals.
  Metadata is bound to the checkpoint hash; header inspection does
  not claim native payload validation. Original-save import makes a verified
  copy. The engine supplies no owner save directory or retention policy.
- Prevalidate reload while the old generation is healthy. Close client
  contexts, then disconnect GameEvents, pending state, AI progress, city
  selection/input and Locale in order. Close Lua/core and open a fresh native
  generation with fresh database copies/root. Old bindings and handles refuse.
  Native AutoSave requests retain their flags, originating turn/player and
  sequence, and are delivered only where saving is permitted; the client owns
  cadence and retention.
- AI measurements separate uninstrumented wall/CPU comparisons from optional
  phase attribution. `CIV5_CL9_FAST_JOURNAL=1` fixes SUMMARY for one generation;
  absent that opt-in, historical per-call environment semantics remain.
  Native-update self time includes uncovered adapter work. Only exact equal
  observations/gameplay journals qualify an overhead change.

The r4 output policy overrides historical placement instructions below: E:
outputs through the preserved worktree junctions, C free >=30 GiB, E free
>=100 GiB, combined task E usage <80 GiB; no new D writes. Compiler/load commit
>=6144 MiB, 43-civ link >=8192 MiB, jobs 2 and one native/heavy step at a time.
Failed gates record a 60-second wait before each recheck. Missing inputs,
interrupted runs and inherited deletion/termination tests stay named NOT RUN.

# CL8 attached-client engine surface

CL8 is additive and opt-in. [The core contract](core/README.md#cl8) specifies
all new C exports, stack/ownership rules and the exact pending operation list.
[Measured evidence](../stand/evidence/cl8-attached-client.json) identifies the
owner-copy runs, binary hashes, refusals and final regression ledger. The
private deployment is `D:\civ5-cl8-20261012\out\cl8`; frozen CL6 is unchanged.

- Install the pending guard on the attached root before contexts cache native
  bindings. At a returned CL5 diplomacy boundary, deliver the original native
  AILeaderMessage tuple in FIFO order. Admit explicit native reads and original
  answer calls only; original answers submit one existing diplomacy/deal command.
- Execute compound original TradeLogic.OnBack through
  `civ5core_lua_pending_response`. Its ClearItems is staged only for a state-4
  offer refusal; duplicate/missing/forbidden answers are refused before submission.
  The original follow-up repeat-count reset and leader close do not create a
  second command. Native resume uses the same fiber and has no human deadline.
- ICvEngineScriptSystem1 enters the client's existing retained C4l GameEvents
  namespace synchronously. One aggregate is returned, nil means unhandled;
  native TestAll/TestAny preserve unhandled seeds, accumulators add to the seed,
  and Call initializes false. Original NotificationPanel's AddNotification is
  the explicit hook-side effect; unrelated wrapped native Lua gameplay mutation
  remains refused. Reentrant embedding C-ABI calls from idle-originated hooks
  are outside the measured contract.
- An opt-in Lua AI-progress callback runs between native interactive frames with
  copied progress, explicit read permissions and a 100,000-instruction budget.
  Errors are reported and native processing continues. Human waits do not invoke
  these callbacks; native C work is cooperative, not preempted by the Lua budget.
- New `city_select` uses the unchanged `player_v1` envelope:
  `1 ID TURN human_active PLAYER CITY_ID city_select X Y -`. It validates ownership,
  active human control and native city-screen block; clears unit selection,
  selects the city/plot, holds the city-screen semaphore once, and calls native
  chooseProduction for an empty non-puppet/non-razing queue. It does not choose a
  build. The original `UI.DoSelectCityAtPlot` routes through this shared boundary.
  CL4's old selection-only function retains its meaning.
- Loaded PreGame supplies the victory vector and `PreGame.IsVictory`. The optional
  Lua Locale provider uses CL7's engine transform for `#,##0`, text keys and the
  documented bounded numeric grammar. Unsupported forms error.

The C5b player-hash difference is caused by original Demographics calling
GetMilitaryMight, whose const native getter updates serialized might/cache-turn
fields. An isolated run reproduces C5b's exact hash with 23 changed player bytes;
no normalization or VP patch was made. This getter is refused while pending.
Other value-computing getters with native writes stay refused as named in CL8.

The two real T128 decisions, native hook return consumption, progress and city
selection are measured engine qualifications. Complete rendered contexts,
alternative diplomacy states and the actual C5b/C4m client integration remain
NOT RUN; no client lifecycle or M3 action count is raised by this engine probe.

# CL7 player vocabulary and localization

CL7 uses the unchanged `player_v1` envelope
`1 SEQUENCE TURN human_active PLAYER ENTITY TYPE X Y SYMBOL`. Every mutation
requires active human control, current turn/sequence and owned entity where
applicable. Discovery and submission call the same native applicability checks;
the net message handler performs the operation. Refusals preserve game state.
Core and standalone share dispatch. Existing tuples retain their meanings.

Religious spread publishes `engine.GameplayUnitResetAnimationState` with a
copied `pThisUnit` identity when the native unit remains alive. The callback
queue and matching journal record carry the request; rendering is still
pending and is not reported as complete. Missing identity or journal failure
fails the stage. The existing unsupported-call and assertion guards remain.

Gold tribute also requests the external `ESTEAMSTAT_BULLIEDGOLD` statistic.
Without a Steam provider, its Get/Set calls explicitly return false: Get leaves
the supplied value untouched and Set persists nothing. Both failures are
journaled in `steam_stat_unavailable.jsonl`; other statistics retain their
unsupported-call guard. Gameplay gold is verified separately. This external
statistic remains unavailable as CL7-42.

| TYPE | ENTITY / X / Y / SYMBOL | Native validation and operation |
|---|---|---|
| `trade_route` | `unit_id / target_x / target_y / INTERNATIONAL, FOOD, PRODUCTION, WONDER_RESOURCE or INTERNAL_GOLD` | Ready owned caravan/cargo ship, known city, map bounds, `canMakeTradeRouteAt` and `CanStartMission`; establish the selected native connection type. |
| `trade_home` | `unit_id / city_x / city_y / -` | Native change-home availability and known city; exact home-city mission. |
| `great_work`, `golden_age`, `discover`, `hurry`, `culture_bomb`, `trade_mission` | `unit_id / -1 / -1 / -` | Current-plot native great-person mission predicate and `ResponsePushMission`. Registry availability is not execution qualification. |
| Existing `build` | Existing unit/current-plot/`BUILD_TYPE` tuple | Academy, customs house, manufactory, holy site and citadel use the existing native builder path. |
| `religion_spread`, `religion_remove` | `unit_id / -1 / -1 / -` | Native current-plot spread/removal mission; no invented city target or religion strength. |
| `city_purchase` | `city_id / order / currency / loaded_type` | order 0=unit, 1=building; currency 2=gold, 5=faith. Exact registry identity and `IsCanPurchase(true,true,...)`, including cost/prerequisites/cooldowns; `ResponseCityPurchase`. |
| `tile_purchase` | `city_id / plot_x / plot_y / -` | Revealed in-bounds plot, owned city and native `CanBuyPlot`; `ResponseCityBuyPlot`. |
| `city_focus` | `city_id / focus / -1 / -` | Owned non-puppet city, native focus enum -1 through 8, changed value; `ResponseSetCityAIFocus`. |
| `city_avoid_growth` | `city_id / enabled(0/1) / -1 / -` | Owned non-puppet city and changed boolean; native avoid-growth setter. |
| `specialist_auto` | `city_id / enabled(0/1) / -1 / -` | `enabled=1` allows automatic specialists; native task receives the inverse no-auto flag. Unchanged requests are refused. |
| `specialist_add`, `specialist_remove` | `city_id / -1 / -1 / BUILDING_TYPE` | Existing owned building; native add capacity or positive specialist count; exact city specialist task. |
| `worked_tile` | `city_id / city_plot_index / -1 / -` | Native city plot index and workability/ownership; `TASK_CHANGE_WORKING_PLOT`. Index 0 invokes the native reset behavior. |
| `city_annex`, `city_puppet`, `city_raze` | `city_id / -1 / -1 / -` | Pending capture identity or existing puppet for annex; pending capture for puppet; native `canRaze` and not already razing for raze. Annexing traits are respected. |
| `city_liberate` | `city_id / recipient_player / -1 / -` | Pending owned capture, exact native liberation recipient and `CanLiberatePlayerCity`; `ResponseLiberatePlayer`. |
| `minor_gift_gold` | `-1 / minor_player / gold_amount / -` | Living met peaceful city-state and positive affordable gold; native gift operation. Discovery gives examples, not an exhaustive amount domain. |
| `minor_gift_unit` | `unit_id / minor_player / -1 / -` | Same city-state boundary, owned live non-busy unit and native `CanDistanceGift`; exact gift message. |
| `minor_bully_gold` | `-1 / minor_player / native_gold_amount / -` | Native tribute eligibility and exact current quoted amount. |
| `minor_bully_unit` | `-1 / minor_player / -1 / UNIT_TYPE` | Native heavy-tribute eligibility and the minor's current native tribute unit type. |
| `spy_move` | `spy_index / target_player / target_city_id / SPY or DIPLOMAT` | Existing live spy, known city and native `CanMoveSpyTo`, including mode and occupied-slot restrictions; `ResponseMoveSpy`. |
| `spy_recall` | `spy_index / -1 / -1 / -` | Existing placed live spy and native unassignment permission; exact recall message. |

The two additive exports, typed localization structure, phase/lifetime rules,
readback columns and probe commands are in [core/README.md#cl7](core/README.md#cl7).
`player_state` adds observation without changing existing `ui_state` or save
formats. `civ5core_localize` returns UTF-8 rather than JSON, keeps unsupported
grammar explicit, and does not install a client locale provider. Measured
coverage and remaining CL7-xx limits are in
[cl7-vocabulary.json](../stand/evidence/cl7-vocabulary.json).

# CL6 HUD providers

The additive C ABI and Lua names are specified in the
[CL6 core contract](core/README.md#cl6), with measured results in
[cl6-hud-providers.json](../stand/evidence/cl6-hud-providers.json).
Existing command tuples, sequence/refusal rules and synchronous callers retain
their contracts. The private `host/out/cl6` bundle must remain separate from
the immutable C4h/CL5 deployment.

PreGame supplies actual loaded ICvPreGame1 reads and explicit optional-interface
availability. Found zero options and missing options have distinct Lua arity.
Combat rows preserve native provider index/order. ArtDefine diagnostics are not
native ArtInfo indices; their missing provider is CL6-02. Engine registry data
contains the caller's three save mods; all-nine UI activation/include order is
CL6-03, not reconstructed from SQL or filenames. Unsupported localization forms
remain CL6-01; the real date path now supports integer `number #`.

Opt-in HUD UI owns city-screen transitions and its separate popup counter.
Blocked city requests return 2 without state/event changes; unblocked requests
return 1 and queue refresh, with a transition event only when the flag changes.
Both transition and popup paths use the native end-turn timer semaphore.
CL4 raw input semantics, delayed-death selection filtering, ordered callback
delivery and CL5 notification commands remain in place.

Same-update native introductions are copied into a bounded FIFO and answered
one at a time through existing `diplomacy_choice` requests. Legal descriptions
refer only to its head. Stdio sends the next `pending` reply after an accepted
answer promotes a new speaker; the interactive caller submits then resumes.
The native active request is completed after the cohort, and no native Update
runs between its decisions. Other simultaneous diplomacy states are unsupported.
Full measured scope and the unchanged turn/AI guards are documented in CL6.

# CL5 interactive human-command boundary

The CL5 additions use the existing request envelope:
`1 SEQUENCE TURN human_active PLAYER UNIT TYPE X Y SYMBOL`.
Sequence consumption, stale-turn checks, owned-entity validation and refusal
invariants are unchanged. `legal_commands` returns currently applicable native
examples, not the Cartesian product of every flag/tuple combination. Refresh it
after every accepted or refused command. All additions dispatch identically in
the in-process core and standalone host.

| TYPE | UNIT / X / Y / SYMBOL | Native semantics |
|---|---|---|
| `notification_activate`, `notification_dismiss` | `-1 / lookup_id / -1 / -` | Existing, undismissed native notification; dismissal additionally requires `MayUserDismiss`. Activation emits the native payload and popup/selection effects. |
| `research_choice` | `shift(0/1) / free_count / steal_player(-1 if none) / TECH_TYPE` | Exact `ResponseResearch(player,tech,discover,steal,shift)` tuple. Free count must equal the pending native count; theft requires a pending victim and native stealable-tech membership. Ordinary queueing uses `CanEverResearch`. |
| `research_choice` queue clear | `0 or 1 / 0 / -1 / NO_TECH` | Native research queue clear; free/theft clear is refused. |
| `production_push` | `city_id / order / flags / loaded_type` | Orders 0=train, 1=construct, 2=create project, 3=maintain process; bits 1=Alt, 2=Shift, 4=Ctrl. Exact three booleans go to `ResponseCityPushOrder`. Library plain-click tuple is order1, flags4: false,false,true. |
| `production_pop`, `production_swap` | `city_id / index / -1 / -` | Native zero-based queue index; swap also requires index+1. |
| `unit_cycle` | `-1 / forward(0/1) / workers(0/1) / -` | Native `cycleUnits(clear=true,forward,workers)` and native cycle order. |
| `automate` | `unit_id / -1 / -1 / AUTOMATE_BUILD or AUTOMATE_EXPLORE` | Native `CanDoCommand` and `ResponseDoCommand(AUTOMATE)`. |
| `automation_stop`, `mission_cancel`, `mission_cancel_all` | `unit_id / -1 / -1 / -` | Native STOP_AUTOMATION / CANCEL / CANCEL_ALL with applicability validation. |
| `unit_link`, `unit_unlink` | `unit_id / -1 / -1 / -` | Native link availability/current linkage and native link/unlink operation. |
| `end_ready_units` | `-1 / linked_only(0/1) / -1 / -` | Native `EndTurnsForReadyUnits(true,linked_only)` with an eligible-unit guard. |
| `group_move_to` | `unit_id / target_x / target_y / -` | Native formation movement, enabled LINKED_MOVEMENT, ready combat unit and visible native path. Destination/fallback rings must exist and be visible. This does not qualify general fog/group input. |
| `build_append`, `skip_append` | `unit_id / -1 / -1 / BUILD_TYPE or -` | Current-plot native applicability, `ResponsePushMission(flags=0,append=true)`. Arbitrary future movement queues remain outside this route. |
| `ideology_choice` | `-1 / -1 / -1 / POLICY_BRANCH_TYPE` | Native pending ideology blocker, late-game branch and `CanAdoptIdeology`; `ResponseIdeologyChoice`. |
| `ideology_switch` | `-1 / -1 / -1 / -` | Native preferred ideology, public-opinion unhappiness, current ideology and no-anarchy prerequisites; `ResponseChangeIdeology`. |
| `pantheon`, `reformation` | `-1 / -1 / -1 / BELIEF_TYPE` | Correct native belief domain and pending/faith/religion/reformation conditions; native `ResponseFoundPantheon`. |
| `religion_found` | `religion_id / owned_city_x / owned_city_y / founder:follower:pantheon:bonus` | Exact native four-belief slots, optional unused slots -1, native founding state and `CanFoundReligion`. Optional `@UPPERCASE_UTF8_HEX` supplies a 1..127-byte custom name; malformed UTF-8/control bytes are refused. |
| `religion_enhance` | `owned_religion_id / owned_city_x / owned_city_y / follower:enhancer` | Native pending state, available slot domains and `CanEnhanceReligion`. |
| `city_event_choice` | `city_id / event_id / choice_id / -` | Active event on the owned city and native `IsCityEventChoiceValid`; `DoEventChoice`. This is distinct from existing player `event_choice`. |
| `league_vote_enact`, `league_vote_repeal` | `league_id / proposal_id or repeal_target_id / votes / integer_choice` | Native league membership/session, available proposal/choice and positive remaining vote budget; exact native vote response. |
| `league_vote_abstain` | `league_id / -1 / votes / -` | Native vote eligibility and positive remaining budget; exact abstention response. |

Existing `policy`, `policy_branch`, `promotion`, `event_choice`, `league_enact`
and `league_repeal` retain their published tuples. Existing `research` remains
ordinary single-tech selection; `research_choice` is the additive
**R12-RESEARCH-TUPLE** route. Existing production commands keep their old
fixed flags; they are not silently reinterpreted as `production_push`.
Research awards through the new free/theft route invalidate the native trade
path cache because technology can change sailing/range eligibility.

`civ5core_end_turn_interactive` returns `pending_decision` with copied
observation, legal requests and native dialogue provenance. Answer through
`civ5core_submit`, then resume on the opening thread with the original timeout.
There is no running deadline on time returned to the human. See the complete
[CL5 state machine](core/README.md#cl5), readback ownership and limits.
The old synchronous/scripted end-turn APIs remain unchanged.

# R12 shared human-command boundary

R12 extends the existing `player_v1` request and observation-v2 boundary in both
`civ5host64` and `civ5core64`. Existing C ABI functions, ownership and sequence
rules remain in force. The standalone stdio session accepts a read-only line
`legal_commands`; it returns the same JSON as `civ5core_legal_commands` and does
not consume a request ID. Always refresh the list after submitting a command.

The merged CL4 core retains the DLL's published scratch Deal allocation across trade closure; R12 edits/acceptance still use the shared command boundary. Existing selection/input bridges remain separate from gameplay commands. CL5 adds the separately named notification commands above; unsupported selection flag combinations retain their explicit refusals.

| Request type | Parameters after TYPE | Native validation / execution |
|---|---|---|
| `fortify`, `sleep`, `alert`, `heal`, `pillage` | `-1 -1 -`; UNIT is the owned unit | `CanStartMission`, then the corresponding `ResponsePushMission`; heal is `MISSION_HEAL` until healed. |
| `wake` | `-1 -1 -` | Nonautomated HOLD/SLEEP/HEAL/SENTRY activity, then native `SetActivityType(AWAKE)`. VP's `COMMAND_WAKE` is not applicable; no fictitious command acknowledgment. |
| `upgrade` | `-1 -1 -` | Native `CanDoCommand(UPGRADE)` and `ResponseDoCommand`; verify replacement with the native upgrade type. |
| `city_update_citizens` | `-1 -1 -`; UNIT is an owned city ID (CL20) | Owned city; `ResponseUpdateCityCitizens(player, city)` (`DoVerifyWorkingPlots`, `DoReallocateCitizens(true, true)`). Listed once per owned city in `legal_commands`. The original sender is EUI CityView's enter listener (`Network.SendUpdateCityCitizens`, CityView.lua:2733-2736, non-puppet head city). |
| `build` | `X Y BUILD_TYPE` | Enumerate the loaded Builds registry; native `CanBuild` on the owned builder and plot. Verify build progress or improvement/route/feature change. Includes route/removal/repair when applicable. |
| `move_to` | `X Y -` | Native visible-information path and `CanStartMission`; ordinary `ResponsePushMission(MOVE_TO, flags=0)`. |
| `embark`, `disembark` | `X Y -` | Adjacent native coastal transition plus movement validation; verify position and embarked state after ordinary MOVE_TO. |
| `attack_city`, `ranged_attack_city` | `X Y ENEMY_PLAYER:CITY_ID` | Visible enemy city at war, native melee/range validation and mission. |
| `city_ranged_attack` | `X Y ENEMY_PLAYER:UNIT_ID`; UNIT is the owned city ID | Native city `CanRangeStrikeAt` and `ResponseCityDoTask(TASK_RANGED_ATTACK)`. |

Existing found-city, ranged-unit attack, promotion, policy, event and Congress
commands retain their native validation. City combat verifies the participants
and final damage against the engine combat callback. Invalid requests return
`rejected` with a reason before execution. An execution failure that changes the
observed state is terminal in core; standalone callers retain the existing
supervisor's rejection-state guard. Such a failure is not a state-preserving
refusal.

Movement candidates include `path.turns` and `path.plots`, whose columns are
`x,y,native_turn,moves_left`. These are native multi-target A* results, obtained
without replacing the unit's cached mission path. Preview flags 1048834 mean
PLAYER_PREVIEW, IGNORE_DANGER and SELECTIVE_ZOC; execution flags remain 0. Preview nodes and destinations must be currently visible. Invisible stacking units are excluded
from preview checks; the ordinary destination/mission checks retain their real
engine behavior. Adjacent `move` queries use the same visible information; the
existing `move` submission keeps its original validation. Thus the list offers
player-visible intents, and execution may refuse or follow a different route
when actual blockers differ. Fog exploration and paths through nonvisible plots
are outside this preview's coverage. Invisible plots are also excluded from
native ZOC cost checks, because the
ordinary city ZOC path consults cities before checking visibility. The paired
city control uses a declared copied-database change (CORE_DELAYED_VISIBILITY=0)
to isolate hidden-city information; it is not an organic occurrence.
No hidden identity or plot data is returned by these measured controls.

Pending state4 AI offers list Refuse(0), Accept(1) and native equalize/counteroffer(2).
The phase is `diplomacy`, UNIT is -1, X is the pending speaker. `legal_commands`
adds the native scratch `trade.items` tuples, their zero-based indices, the last
native result and amount-input metadata. No inferred item is inserted.

| Pending trade request | Y | SYMBOL |
|---|---|---|
| `deal_remove` | Native scratch index, uniquely identifying type/giver | `-` |
| `deal_gold`, `deal_gpt` | Positive amount | Giving player ID (human or pending speaker) |
| `deal_embassy`, `deal_open_borders` | 0 | Giving player ID |
| `diplomacy_choice` | 0, 1 or 2 | `-` |

Listed gold/GPT amounts 1 and 2 are native-validated examples, not every possible
amount. Other positive integers are validated with `IsPossibleToTradeItem` on
submit; failures include `GetReasonsItemUntradeable` text. Existing item/giver
pairs cannot be duplicated. Accept uses `DoHumanOfferDealToThisAI` and the real
`DoAcceptedDeal` callback; equalization uses `DoEqualizeDealWithHuman`. Reply
`native_result` distinguishes edited, accepted, ai_refused, counteroffer,
cannot_match and declined. A submitted offer that the AI refuses is an `ok`
request with `native_result.status=ai_refused`; the dialog remains pending.
Refusals of invalid commands are `rejected`. Neither means an accepted deal.

State41 generous offers expose the original Accept(1)/Refuse(0) pair and exact
scratch items, without editing. Accept follows the same native proposal path.
Refuse follows TradeLogic's clear-deal, evaluate, REQUEST_HUMAN_REFUSAL sequence;
the native response becomes a pending state13 dialog. The caller must then choose
Sorry or the hostile response explicitly. Assistance before/after and the native
event are recorded in `trade_actions.jsonl`.

State13 explicitly offers Sorry(1) and the hostile original button2. Button2
sends `FROM_UI_DIPLO_EVENT_MEAN_RESPONSE`, never Back. The journal records
friendship, recent assistance, the game-speed scale and cap, and war before/after.
The native branch may start a war; a no-war sample does not establish otherwise.
Sorry retains its original no-event behavior. Observed first-contact INTRO in
state0 offers explicit Back(0); other unimplemented states still fail closed.

State30 cooperative-war requests use the four native buttons: decline, warn the
target, prepare, and declare now. The engine-supplied target is retained in
`legal_commands.diplomacy.target` and sent as the second argument to
`FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE`. The diplomacy journal records both
cooperative-war states, assistance and each participant's war with the target.
B1 selects the first observed button, the real refusal; other buttons' measured
coverage is listed separately in the evidence.

The R12 continuation uses the explicit `--native-b1-moves` probe profile. It
keeps B1's unit order, frontier ranking and Skip fallback, but intersects move
candidates with native `legal_commands`. Legacy geometric B1 can propose a land
move for a cargo ship; the unfiltered runs stop at T177 (R12-12). The legacy
agent CLI remains unchanged. Establishing or relocating trade routes is not
implemented by the new human-command vocabulary.

`GameplayUnitMissionEnd` publishes the actual completed unit identity to the CL3
queue and `mission_ends.jsonl`, including its native coordinates and movement.
VP owns and changes the mission timer before this void notification; the adapter
does not synthesize completion or advance gameplay.

`CIV5_R12_LAB_SCRIPT` is an explicit test-only loaded-copy setup hook, shared by
host/core. Laboratory effects and organic occurrences are reported separately.
Normal owner loads leave it unset. Runtime v2 identity guards are unchanged;
an R11 save that binds a different DB/host/DLL is refused, never silently migrated.
The producer adapter is part of this identity: a core-produced v2 checkpoint
also refuses a standalone load with `host_sha256`. Reload equality is tested in
the producing adapter; host/core parity starts each adapter from the same owner
save. Cross-adapter v2 interchange remains unsupported.
Exact evidence, refusal reasons and outstanding coverage are recorded in
`stand/evidence/r12-owner-game.json` and the R12 section of `host/REPORT.md`.

# R11 owner-game callbacks and mandatory diplomacy

`ICvGameContext1::GetGame` returns a newly allocated reference-counted wrapper,
not a borrowed global interface. Host chains now use the existing
`CvInterfacePtr<ICvGame1>` to call `Destroy()` at expression end; direct chained
player operations similarly own their `ICvPlayer1` wrapper. The underlying game
and players remain owned by the DLL. No pointer is cached across create/load.
This covers connected host callbacks, diagnostics, actions and save/load paths;
the before/after owner-game checks record semantic/gameplay-journal equality and
whole-host PrivateUsage. calls.jsonl changes because the wrapper destructor now
calls ReleaseGameCoreLock; its extra calls are measured explicitly. Same-build
repeats still require exact native journals. Other interface types are not claimed
to be leak-free.

The active WorldInfo's nonserialized `EstimatedNumCities` rule is restored from
its current Worlds row after reading. The owner's copied T128 has WorldSize5,
custom grid166Г—118 and database estimate132. A fresh old reader leaves estimate0;
its T136 end_turn then divides by zero in religious belief scoring. The new
reader restores132 without changing the scoring formula or saved grid/stream.
`diagnostics.world_estimated_cities` uses the read-only native Lua getter and is
outside the nine PATHS. This is a category2 cache dependency, not an original
client conformance claim. The rules database must be attached before reading.

State13 (`BLANK_DISCUSSION_MEAN_HUMAN`) supports explicit button1, Sorry.
The native UI's `OnButton1` calls `OnBack(true)` and sends no diplomatic event;
the host completes the active request and requires friendship and the speaker's
`GetRecentAssistValue(human)` to remain unchanged. **R11-09:** the original
button2 (`TXT_KEY_DIPLO_DISCUSS_MESSAGE_DEAL`) is unsupported here and the dialog
states that limit. It calls `FROM_UI_DIPLO_EVENT_MEAN_RESPONSE`, which subtracts
300 recent assistance and can declare war; it cannot be treated as another Back.

`diagnostics.production_refunds` records engine-owned lost-wonder culture refunds.
`AddDeferredWonderCommand(WONDER_REMOVED)` captures the native production bank,
maxed class/count, consolation rule and culture. `AddNotification(WONDER_BEATEN)`
must then show the exact culture delta before the engine clears the bank.
The end-turn guard accepts that reset only with a new matching event, native
coverage, unchanged city/building identity, a zero resulting bank and exact
integer rounding. All previous progress/decay checks remain. T128в†’T129 Rome
loses Great Library production 29633/100 and receives 97 culture (100% then
33%, each native integer division); ordinary turn culture arrives separately.
Other consolation yields are not qualified and retain the strict refusal.
These proofs are command audit history for the current process, outside the
nine semantic PATHS; they are not persisted in v2. The engine's resulting bank,
culture and wonder state are saved normally. Old notifications replayed on load
cannot create new refund proofs without their matching before callback.

The human client extracts activated mods/DLC from a copied CIV5 v8 header into a
private registry file and passes it through the existing `--mods` loader input.
An explicitly supplied registry must equal that header. The same registry stays
attached to the client's subsequent v2 reloads; starting a v2 save in a new client
requires its matching `--mods` file. No registry is inferred from installed files
or gameplay rows. Both owner inputs have 3 mods and 13 DLC; the T146 queried Korea
scenario GUID is absent and the existing registry correctly answers false.

State4 trade offers retain a deep native scratch-deal copy until an explicit
answer. Offered item tuples (type, duration, final turn, data1/2/3, flag, giving
player) are recorded in `trade_offers.jsonl` and shown in the dialog. Button0
Refuse clears the native scratch items, calls the AI's `DoTradeScreenClosed(true)`
and completes the request. Native UI concession/demand flags retain their real
setter/getter values. The scratch allocation is released after refusal.
**R11-04: Accept and counteroffers are not implemented**: these are legal in the
original trade UI but are not advertised as executable commands by this boundary.
The displayed dialog states that limit. Do not interpret its button list as the
complete trade UI. Other trade states (demand, request, gift) still refuse.

Golden-age start/end callbacks journal the turn and native golden-age duration of
every alive player, including turn-active flags. The callback has no player
argument, so the host does not invent one. The original unsupported call is
retained in the failed T139 control; measured start is player2, 15 turns.

Diplomacy state12 (`BLANK_DISCUSSION`) exposes only button0, the localized Back
button from `DiscussionDialog.lua/xml`. `diplomacy_choice FROM 0` completes the
active native request using `ActiveDiplomacyRequestComplete`, after the callback
frame has returned. It sends no friendship event and verifies both friendship
bits unchanged. State28 retains its real Yes/No event and effect checks. Other
states/buttons still refuse. B1 selects the lowest observed button ID before its
inactive-player check. The enclosing end-turn and all completion guards remain
pending until the human answer finishes; a dialog is not a completed turn.

# R11 saved human movement missions

`player_v1` v2 own unit details add `needs_order` (native ReadyToSelect, not busy,
positive movement) and `can_continue_mission` (not busy, positive movement, queued
MOVE_TO). Both fields are present together; old observation shapes remain valid.
The human client and deterministic B1 agent preserve sleeping and queued orders.
`continue_mission UNIT` calls the native `ResponseAutoMission` for that exact owned
unit; it does not replace the saved destination, flags or push turn.

An executable queued MOVE_TO makes `end_turn` refuse **before any update or
CONTROL_ENDTURN**. Refusal still requires identical snapshots and observations.
On the copied owner T42, the old end-turn path moved Worker1541 from (65,33)/120
to (64,33)/60 and then cancelled the turn. The new explicit action performs that
movement, exposes the remaining order, and permits skip followed by T43. Both
the illegal initial skip and premature end-turn pass the unchanged Rust rejection
guard; legal continuation passes its effect checks and the ordinary turn guards.

The new action checks the saved target and movement budget. It accepts arrival
with an empty queue, exhaustion while retaining exactly the same mission, or
native cancellation with unchanged coordinates/movement. The private diagnostic
empty queue is `[]`; unavailable/null data is not accepted. Other own units,
combat, economy and existing completion proofs retain their checks. T42 arrival
is measured natively; exhaustion/cancellation guards have synthetic checks and
are not claimed as separately qualified native cases. Other saved mission types
retain their existing engine-owned turn behavior; no general mission API is claimed.

The owner T128 also supplies Worker1628's saved BUILD_ROAD (mission33/build0,
push turn127) at (68,35). Through T131 it remains queued with `needs_order=false`;
at T132 the visible route changes -1в†’0, the queue empties and `needs_order=true`.
B1 issued no replacement order to that worker before completion. This is the
measured engine-owned BUILD continuation represented by the existing mission,
route and readiness observation, separate from the explicit MOVE_TO command.

The explicit `owner-game` host profile requires a loaded stdio session with v2
player observations. It permits R7 sparse raw serialization while retaining every
semantic snapshot, player audit and Rust guard. The measurement driver uses interval10,
summary journal2, persistent IO and perf0; initial/final snapshots always serialize.
The original profiles and their sparse/session refusal are unchanged.
For `owner-game`, a Rust guard failure remains FAIL, closes the native command
pipe and waits for the host's EOF teardown. It does not terminate the child.
Other profiles retain their historical containment behavior. A native T139
control with a non-owned unit fails at the Rust boundary and the host exits2
itself on `EOF before close`; the first pre-fix T42 control's child termination
is retained as a failed control, not claimed compliant.

# R8 native save qualification boundary

Native v1 carries exact validated host combat/city-damage history with explicit
`diagnostic_history=host-events-v1`. The legacy13-field envelope declares history absent
and yields empty history; exact binary/profile identities remain mandatory. Layout and
pre-engine validation: [save_format.md](save_format.md).

Two fresh Huge43 loads and two combat-fixture loads are byte-equal in all nine PATHS
immediately. This qualifies observation-history representation. Full large-game continuation
remains unqualified: production DLL serialization omits history-dependent danger/trade/AI
state, and the load lifecycle changes other fields. Isolated R8 candidates achieve nine-PATH
equality100..105 and full raw equality at100; raw game/player continuation remains FAIL.
Candidate layouts/probes are outside the normal eight-patch profile and must never be
rebound to another binary identity or imported as ordinary `.Civ5Save`.

No category4 reload difference is accepted: official x86 save/load proof is NOT RUN.
Unresolved losses remain category5. Category2/3 causal findings and scope are recorded in
[r8-reload.json](../stand/evidence/r8-reload.json). Full DLL byte coverage does not cover
every nonserialized cache; AStar secondary partial-move nodes/scratch are explicitly outside
the current cache probe.

The remaining measured turn101 category5 fields are builder route scores for players22/38
and their workers' Homeland move state. Boredom-cache preservation has a positive and an
explicit loss control; preserving the Homeland update flag does not fix the remaining split.
These research findings do not change the production continuation guarantee. The private
selection schema and native-cache rollup remain unpromoted, even when nine PATHS agree.
In both final probe-free reloads, complete DLL bytes agree at100 and102..105, but player
bytes differ at101. Game/team hashes agree at all six checkpoints. Later convergence is
not an accepted category4 difference and does not waive the raw checkpoint requirement.

# R7 build variants

`host/build_x64.py --opt O1|O2` defaults to O1 (unchanged flags). O2 uses a separate
`host/out/x64[-43]-o2` directory. `--reuse-vp` requires a completed matching optimization
manifest and every VP object. `build.json` records exact compiler flags, linker response
contents, source identity and completion. `--host-source PATH` selects an explicit isolated
host source; its default is the tracked `host.cpp`. It does not patch observation/action code.

R7 measurements use the preserved R4 host with R7 timing/policy hunks because inherited
main has duplicate `GameplayEraChanged` definitions outside R7's allowed edit scope.
`host/r7_commit_id.inc` is the R4 binary's verified compatibility identifier, copied explicitly
to the isolated patched VP tree. The manifest records its hash and actual source separately.

Reproduce an already prepared R7 measurement tree (all paths are private to this worktree):

```powershell
Copy-Item host/r7_commit_id.inc host/work/r7/vp43/commit_id.inc
python host/build_x64.py --vp host/work/r7/vp43 --major-civs 43 --host-source host/work/r7/host-r4.cpp --opt O2
python stand/run_big_game.py --host host/out/x64-43-o2/civ5host64.exe --dll host/out/x64-43-o2/CvGameCore_Expansion2.dll --db host/work/modded.db --text host/work/localization.db --mods host/fixtures/r4_mods.json --turns 50 --label r7-new --output host/work/r7/new.json --perf-profile stand/scenarios/r7_big_43_ai.profile.json
```

Add `--perf` for the instrumented component split; omit it for throughput. Source-copy and
patch provenance, including the isolated R4 host's hash, are in `stand/evidence/r7-perf.json`.
Use new run/report names; frozen measurement builds must not be overwritten.

# R7 opt-in timing

`stand/run_big_game.py --perf` sets `CIV5_R7_PERF=1`, records per-round QPC measurements
in `perf.jsonl`, times Python hashing and records process-name/PID inventories without command
lines or environment values. Timing is absent from semantic snapshots. Engine, serialization
and projection include adapter journaling; the journal timings overlap those components.
Each journal timer is inclusive of `r1_record`: a pending summary flush is charged to the
call that triggers it. These are caller-group costs, not exclusive physical-write attribution.
The five groups are Database, FLua, Localization, other F-prefixed FireWorks calls, and other
host calls (including script/args callbacks). The instrumentation itself has per-call overhead.
The default policy still serializes every snapshot. Native refusal controls are reproducible
with `host/check_r7_journal.py --build-dir <build> --out <new-kept-directory>`.

## R7 serialization policy

`--state-hash-every N` is a positive 32-bit interval in the host, `stand/run.py` and
`stand/run_big_game.py`. Default 1 preserves existing snapshots and fixed profiles. Initial and
final snapshots always serialize; other snapshots serialize when the actual game turn is a
multiple of N. Others contain `"state_hash": null` and an empty `volatile` hash object, never a
cached earlier hash. Diagnostic projection and all nine semantic PATHS remain present every turn.
The host refuses N != 1 with actions, sessions or player observations; the stand also refuses it
for fixed experiments. Historical pins are neither weakened nor regenerated.

`stand/run_big_game.py --perf-profile stand/scenarios/r7_big_43_ai.profile.json` explicitly selects
the new big-game interval 10. `--state-hash-every` can override the profile for paired controls;
resolved settings and profile identity are recorded in each run's manifest.

## R7 journal I/O and modes

The R7 profile selects `--journal-mode summary --journal-io persistent`. The runner also accepts
`--journal-mode full` and `--journal-io open-close` for paired controls. Without the R7 profile,
defaults remain R4 summary mode 2 and the original open/close-per-record I/O.

`CIV5_R1_JOURNAL_PERSISTENT=1` holds the append handle for the process lifetime, with the
journal destination fixed at the first actual write. It adds no userspace buffering: each existing
physical record still uses checked `WriteFile`, and `unsupported` still calls checked
`FlushFileBuffers` after draining pending summary calls on the normal refusal path. Failed opens/writes/flushes retain exit 74;
refusals retain exit 78. Windows closes the handle on process exit. Native controls require exact
journal byte equality across both I/O policies, normal exit and refusal. Existing callers opt out
unless they explicitly set the new environment variable.

Full mode stores every call. Summary mode 2 replaces consecutive argumentless calls with symbol
counts and an ordered FNV fingerprint, flushing at 65536 calls and before a non-summary record.
It loses the individually replayable order of argumentless calls; the fingerprint detects changes
but cannot reconstruct that sequence. Argument-bearing calls and refusal arguments remain individual.
An abrupt crash can lose a pending summary tail, as before; the normal refusal path flushes it.
The existing cross-thread summary guard records refusal immediately without draining the other
thread's pending tail. Multi-thread journaling remains unsupported; R7 does not change that policy.
Performance profiles are copied into new run directories with source/copy hashes.

# Headless host: run contract

## R6 mandatory diplomacy during end_turn

DiploUI state 28 is `DISCUSS_WORK_WITH_US`, not an end-turn blocking-type value.
The reproduced R5 tiny-map turn-52 request arrives after the human becomes inactive,
inside `end_turn`. In x64 stdio mode the host retains that turn's stack, AI evidence
and movement checks, publishes `pending` / phase `diplomacy`, and waits without engine
updates. `choices.diplomacy` contains only the addressed viewer's real message and
the two localized DiscussionDialog buttons. `diplomacy_choice PLAYER_ID BUTTON_ID`
uses `ResponseDiplomacyFromUI(...WORK_WITH_US_RESPONSE, button, 0)`.

Rust retains the original pre-turn state and all original effect checks across the
sub-dialog. `pending` is never a completed-turn acknowledgment; final `ok` is emitted
only after the same full-turn checks pass. Identity, actual inactive human state and
observed legal button are required. Refused requests preserve the pending snapshot
and both player observations. Close/save is refused until the decision completes.
The native `BLANK_DISCUSSION` response has only Back; its message is journaled and
that acknowledgment closes without selecting another gameplay decision.

Both answers complete 52в†’53 through Rust and the independent fog auditor. Accept
changes both `IsDoF` getters from 0 to 1; decline keeps both at 0. An attempted close
is refused, the valid response still works, then skip/save/exit0 pass. No default
diplomatic answer was added to B1. Other leader states retain the existing unsupported
policy; the measured state-12 objection after a Congress proposal is still a gap.

## R6 Congress proposals

Proposer decision `RESOLUTION_DECISION_NONE` uses the real UI's `CHOICE_NONE=-1`,
even though `GetChoicesForDecision` returns an empty list. These candidates still
require `CanProposeEnact`; an empty list for any other decision is not replaced.

`choices.congress` exposes the active league to its member: native `CanPropose`,
remaining proposal count, and legal enact/repeal options with localized resolution,
choice and help text. The audit retains the native legality flag for every candidate.
`league_enact RESOLUTION_ID CHOICE_ID` (database type ID) and
`league_repeal RESOLUTION_ID` (active resolution's unique ID) use
`ICvNetMessageHandler3::ResponseLeagueProposeEnact/Repeal`. Preflight checks native
readiness and legality; native and Rust postconditions require exactly one proposal
consumed. A zero remaining count is read explicitly, not inferred from absence.

The reproduced R5 blocking type 20 is the separate Industrial-start scenario at
turn 253, not the loaded Austria-labelled save. Selecting resolution 5 / choice -1
clears it; next skip, fog audit, save and clean exit pass. A subsequent end_turn in
the exploratory run encountered diplomacy state 12 (objection to the proposal),
still unsupported. No automatic Congress decision rule was added to B1.
Successful repeal is qualified in a separate native scenario: the public
`Game.DoEnactResolution` API activates Global Peace Accords, the observation lists
its legal active resolution ID 1, and the ordinary `league_repeal` command consumes
one proposal. The next command, save and fog audit pass. The setup does not qualify
an ordinary voting cycle.

## R6 player event choices

The x64 v2 observation adds `choices.events`: active own event IDs/types, TXT_KEY
description/help keys and their native localized text, and native legal options.
Database NULL metadata stays explicit null. `GetScaledEventChoiceValue` supplies
the option help with actual game-speed quantities. The full audit retains activity
and legality flags per viewer; foreign and illegal choices fail the fog comparison.
`event_choice EVENT_ID CHOICE_ID` uses the existing flat nine-field wire format
(`unit=-1`, x=event ID, y=choice ID, symbol `-`). Parent membership, native event
activity and `IsEventChoiceValid` are checked before `CvPlayer::DoEventChoice`.
Success requires the event to become inactive. Inactive, illegal and repeated choices
are structured refusals, with unchanged observations, next-command and save checks.

B1 adds only one rule: for mandatory blocking type 26, choose the first listed option
of the first event with legal options. The two fresh loaded-input runs currently
match byte-for-byte through 14 turns, then stop at mandatory promotion type 9.
The requested 30-turn result has not passed; no promotion rule was silently added.

## R6 mission refusal

Live `executeAction` effect failures now produce a structured `rejected` response;
engine errors still fail closed. The unchanged snapshot/observation refusal guards remain.
For x64 adjacent moves, `GetMoveMissionFirstPlot` asks VP's ordinary flags=0 pathfinder
without changing the unit's cached route. A detour is refused before mission dispatch.
The copied Sonnet step 80 produced `UnitAttackWithMove=-5` (NO_TARGET), then
`UnitPathTo=-2` (CANCEL) after moving to (10,4), not the requested (9,4).
Preflight now reports native first plot 74 versus destination 73. A subsequent skip
and v1 save pass with host exit 0. Unknown partial effects remain a verifier error;
there is no rollback, state masking, or promise to recover from every engine failure.

## R4 Huge AI batch profile

`python host/build_x64.py --vp host/work/r4/vp43 --major-civs 43`
builds `host/out/x64-43/`, with the official `MOD_GLOBAL_MAX_MAJOR_CIVS=43` on host and DLL.
`--major-civs 22` omits that define and isolates its objects/output in `x64-22/`.
Omitting the option preserves the pre-existing `x64/` recipe (which already defined 43).
The reference 22-civ source and all prior profiles are unchanged. The define changes major/minor
array lengths (including serialized diplomacy arrays): mandate category 2, no cross-variant save promise.
The measured R4 VP profile is isolated base `91fe5e6` plus the tracked patches listed below.
Iteration 2 reconstructs that profile under `host/work/r4/vp43`, from `91fe5e6` and the tracked patches,
separate from the shared tree used by R5. The pre-repair controls retain all 173 iteration-1 VP objects;
the treasury repair below recompiles only `CvTreasury.cpp`, retaining the other 172 objects.
Do not build the R4 variant from the current shared HEAD or revert another task's tree.

`host/fixtures/gen_big_map.py --db <assembled-VP-copy>` generates `big_43.lua` (seed 430020).
The fixture declares 43 DB civilization/leader pairs, 20 DB minor types and 63 distinct land starts;
it contains a 128x80 cylindrical map with terrain, features and resources. It does not generate rivers,
natural wonders or load gameplay mod Lua. The ordinary VP database rules, Prince difficulty, Ancient era
and Standard speed apply. This is a controlled stress fixture, not the original random-map generator.

`--profile big-43 --command none --turns 100 --map <fixture>` uses all 43 `SS_COMPUTER` major slots.
Player 0 is the active perspective and is also AI. VP's `SetAIAutoPlay` requires a spare major slot,
so the controller advances ordinary `ICvGame1::Update` frames; it never supplies research, production,
movement, policies, or a fake human's choices. The controller's `ai_batch/end_turn` journal records
this request to advance a round, not a player `CONTROL_ENDTURN` command.
Creation verifies 43 AI majors, 20 minors, barbarians and the Huge dimensions. Every completed round
requires real `PublishPlayerTurnStatus(TURN_END)` evidence for each still-living participant. This
captures an AI that starts and finishes inside one frame. An incomplete round fails after 1800 seconds.

`stand/run_big_game.py` reuses stand input copying, provenance and judging. `--turn-ack stdio` pauses
the batch after every checkpoint until the sampler writes `continue`; EOF/invalid acknowledgments fail.
Win32 `GetProcessMemoryInfo` supplies working set, private bytes and OS commit/working-set peaks;
the x86 comparison also scans `VirtualQueryEx` for the largest free region. One-second samples cover
initialization and incomplete turns. Host `simulation_s` is elapsed wall time inside the round, including
journal overhead; `turn_wall_s` additionally includes checkpoint/sampler work. Startup has its own sample.
Peaks are the largest *observed* counters; an abrupt exit can occur after the last live sample.
The runner never kills a process; the existing named x86 mutex/process guard serializes x86 runs.
In the x86 `big-43` profile, an unsupported callback writes the failed result and exits 78 immediately,
without returning a generated default or attempting teardown from a partially advanced round. This
contains the observed secondary teardown heap error; it does not establish that error's underlying cause.

R4 selects `CIV5_R1_JOURNAL_SUMMARY=2`: all argumentless calls can be grouped into counts and ordered
FNV fingerprints; arguments/refusals stay individual. Existing mode 1/full behavior is preserved.
`unit_embark.jsonl` records the real DLL embark callback after checking `ICvUnit1::IsEmbarked` against
its argument, without mutating units. `era_changed.jsonl` likewise verifies the player's current era.
`minor_protection.jsonl` records the real `ResponsePledgeMinorProtection` dispatch and its before/after
state; no diplomacy state is assigned by the host. `turn_status.jsonl` records the real per-player status callbacks.
The reached localization row `TXT_KEY_NOTIFICATION_MINOR_LOST_FRIENDS_GENERIC` has SQL NULL Text.
The original x86 library returns an empty String for it, while a missing key returns the key itself.
The x64 adapter implements that measured distinction; `localization_probe ... null_text` checks the
reached row, synthetic NULL, empty and missing values, including argument pushes (category 2).
`--mods <json>` supplies the activated registry explicitly on either architecture. The JSON has exactly
`{"version":1,"mods":[{"id":"hyphenated-guid","version":1,"name":"Name"}],"dlc":["hyphenated-guid"]}`.
GUID comparisons ignore hex case; duplicate GUIDs/keys, unknown fields, invalid GUIDs, nonpositive versions,
more than 256 entries per list and files over 1 MiB are refused. Mod names support JSON string escapes.
`IsModActivated` queries only `mods`; DLC membership is separate. Each answer is recorded in
`mod_queries.jsonl`. Without the option, the reached query still records its GUID and aborts; no empty
registry is inferred. An explicit empty `mods` list is a declared input. The stand copies and hashes the
registry alongside the DB and fixture. Fixed experiments also require `environment.mods_sha256`;
their pins retain and check that identity. V1 saves bind its SHA256 in the `mods` identity and reject a
different or omitted registry on load. `r4_mods.json` and `r4-mod-registry.json` record the measured R4
input and its derivation from the owner's cache, installed manifests, repository inventory and DB DLC rows.

The `big-43` profile also accepts `--mode load --save <v1>` on x64. `--turns 5` advances five more rounds
from the saved turn; turn samples use the actual restored turn. Creation requires all 63 nonbarbarian
players alive; load permits legal eliminations but still requires AI majors and Huge dimensions.
The v1 writer accepts a completed all-AI round only after the batch verifies every required `TURN_END`
and acknowledges its checkpoint. Exactly one living AI must be turn-active for the next round, with
no living human. Native player serialization preserves that actual turn-active state. The human
checkpoint guard is unchanged. Continued saves use `continued.c5rt`, preserving the copied input.
For its native v1 reload, the R4 runner explicitly selects the existing `--post-load water` path:
water-first cache restoration preserves the measured turn-100 map block and water flags. The default
original-client landmass rebuild changes 208 cached plot observations in this fixture. Water-only
restoration does not resolve the separately observed turn-101 AI continuation divergence; execution
and deterministic continuation remain separate results. Original `.Civ5Save` import defaults are unchanged.

`CvUnit::DoUpgradeTo` can request selection of an upgraded unit belonging to active AI player 0.
The host supports that reached replacement selection (`clear=true`, `toggle=false`, `sound=false`):
it stores owner/ID, resolves fresh ICv wrappers, and exposes consistent selected/head/length/plot reads.
Removal and clearing update the same state; visual deselection is journaled before the engine's logical
removal. `selection.jsonl` records transitions; each replacement checks real DLL `IsSelected` readback.
Other selection modes still refuse. The visibility flag set by `CvPlot::setRevealed` and read for camera
cycle timing by `CvUnitMission` is stored exactly as supplied. Selection is client state, not a player command.
`GameplayMinimapUnitSelect` records the presentation event after verifying its coordinates against the
selected DLL unit. It does not move the unit or draw the original client's minimap.
AI gold-tribute requests dispatch `ICvNetMessageHandler2::ResponseMinorCivBullyGold` with the supplied
arguments. `minor_bully_gold.jsonl` records eligibility and before/after treasury; an eligible request
must produce a real increase. VP applies tribute scaling, yields and diplomatic consequences.
`GameplayWallCreated` records the actual city and its building defense when VP refreshes wall graphics,
including removal. `AddUnitMessage` records unit/player/text and display metadata in `unit_messages.jsonl`,
returning the durable message's assigned ID. Core callers discard that handle; parent-event links remain
unsupported. These headless presentation records do not mutate buildings, units or treasury.
`GameplayCityCaptured` records the old city after `PreKill`, before the DLL deletes/replaces it; it does
not assign ownership. The reached `plural 1?is; 2?are;` localization form matches eleven original x86
library controls, including the Venice/Brussels ally-loss notification; other unmeasured transforms refuse.
The uppercase article grammar likewise matches eleven original-library controls, including the reached
Worker/Askia capture notification (`r4-localization-article.json`).

R4-07 is a confirmed category-3 VP defect on the fresh turn-zero path: city-founding instant gold
reaches `CvTreasury::ChangeGoldTimes100` with an empty history vector, and its `back()` writes before
the allocation. A hardware breakpoint measured turn 0, an empty range and the out-of-bounds destination;
later teardown fails inside that vector's destruction. `vp_x64.patch` guards both positive-income and
negative-upkeep history writers with `empty()`, initializing the first entry without changing treasury
balances. This changes previously missing turn-zero income history used by `AverageIncome100`, so
gameplay equality to the official unpatched x86 DLL is measured, not presumed. Legacy pins remain
unchanged; any changed expectations belong to a separate repaired rules profile. Exact DLL hashes bind
v1 saves to the appropriate rules. The official x86 teardown cause has not been independently traced.

The legacy x86 `--command move --turns 1` boundary now calls the same `UpdateTestEndTurn` readiness
refresh as the action path and x64. Pre-R4 `01ae171` reproduces its stale `blocking_type=-1`; the actual
next-turn block is 3. Both official and exact historical pinned DLL controls pass unchanged pins after
the refresh. `playAITurn`/`TURN_END` did not cause this legacy-path defect.
The separate R4 profile pins RNG/turn values and SHA256 of each of the nine semantic PATHS at every
completed boundary; this establishes repeated-process regression, not original-client equivalence.
R5 iteration-2 qualification is recorded in [REPORT.md](REPORT.md) and
[r5-loaded-play.json](../stand/evidence/r5-loaded-play.json). Loaded v2/save/reload and the new
actions have real x64 evidence; this is not whole-game acceptance. Unchanged B1 reaches the Austria
event-choice blocker at turn 5, and nonzero unhappiness coverage remains incomplete. The exact H1
occupied-tile regression now refuses before mutation, preserves observation, and permits skip/save.

## AMD64 host (R1/R2, separate from the x86 binary below)

Manual build, with a separate source tree containing `host/vp_x64.patch`, the established
`host/vp_plot_init.patch`,
`host/vp_state_init.patch` (the other six V1 player/culture/notification initializations),
`host/vp_x64_save_counts.patch` (legacy container and path-cache lengths stay unsigned 32-bit),
`host/vp_x64_localization.patch` (friend access for form metadata; no layout change), plus
`host/vp_team_flags.patch` (consume and clear unused legacy team flag padding) and
`host/vp_trait_yield_flags.patch` (initialize and reconstruct three derived trait caches), and
`host/vp_unit_name_lifetime.patch` (R9: borrow unique-name bytes from their live table entry):

V2 keeps the patches disjoint: apply each once to clean Release-5.4.6. Plot initialization
is no longer duplicated in `vp_x64.patch` or `vp_state_init.patch`; the three trait resets
belong to `vp_trait_yield_flags.patch`. The four state-fix patches are shared by x86 and x64.

    $env:CIV5_VP_SRC=(Resolve-Path host/work/r2/vp-import).Path
    $env:CIV5_TOOLCHAIN='C:\Dev\_Personal\_Mods\civ5\toolchain'
    python host/build.py --target AMD64 --vp $env:CIV5_VP_SRC --jobs 4
    $env:CIV5_R1_JOURNAL_SUMMARY='1'
    host/out/x64/civ5host64.exe --mode new --fixture tiny_map.lua --out <new-directory> --command move --turns 1

Austria direct-trace comparison also uses `host/vp_trace.patch`; apply patches from the repository
root with an explicit `--directory=<private-source-tree>` and verify the expected source lines.

The output's parent must exist. The host copies both private databases from `host/work/` into the
new run directory. `--db`, `--text` and `--dll` can select explicit inputs. Alternatively, the stand's
`--map <private-copy> --db <private-copy> --text <private-copy> --out <prepared-directory>` form uses
the shared batch/actions/session implementation below, including snapshots and teardown. `--fixture`
and `--map` are mutually exclusive. `--mode load --save <private-copy> --post-load landmasses`
uses the same bounded save parser and post-load lifecycle as x86. Qualification is fixture-specific;
see the current R2 evidence for completed runs and refusals. The original save is never writable input.
No installed-game path or Firaxis library is used; the common `--game` option is ignored on AMD64.
The unchanged first-argument `--db-read` / `--db-bind` controls use the same source-built
r1_sqlite.dll shared by the host and VP; their required `--game` argument is ignored in this target.
Host and VP also share r1_lua.dll and the AMD64 VC90 /MD CRT: **MSVCR90.dll and MSVCP90.dll**.
The AMD64 manifest requests Microsoft.VC90.CRT 9.0.21022.8; this machine's installed Windows
WinSxS policy resolves it to 9.0.30729.9635. These are runtime dependencies, not bundled by the build.
Save import additionally needs an AMD64 `zlib1.dll` beside the host. The R2 local copy is zlib 1.3.1
from the installed Git (`C:\Program Files\Git\mingw64\bin\zlib1.dll`); source and copy SHA256 are
recorded in the R2 evidence. No installed-game DLL is used for AMD64 decompression.
All VP objects must be rebuilt when changing CRT linkage; `--reuse-vp` is only for unchanged build inputs.

Unknown closed functions capture Windows x64 argument slots and terminate immediately with exit 78;
exit 74 indicates journal I/O/capture failure. Every record completes a synchronous WriteFile and
closes its handle, with no process-local pending buffer; a refusal also calls FlushFileBuffers
before termination, including during DLL static initialization. Ordinary calls do not force
physical disk flushes, so power-loss durability is not claimed for each ordinary record. Scalars retain their declared values/bits;
opaque pointers are null/non-null for repetition, with raw ABI bits in `calls.jsonl.raw`. This is
ordered call-prefix repeatability, not a state/gameplay determinism claim. The raw x86-style
`result.json` can remain `init=running` on loader-time refusal; exit 78 plus the final journal event
must be read together. No destructor/teardown is attempted after unsupported state.

Current R1, iteration 4: DONE through DoGameStarted on tiny_map.lua, exit 0, with two identical
fresh-process summary journals. Mandate В§0.9 permits isolated x64 runs during the owner's game;
the x86 engine restriction remains. Missing named Database getters follow the measured x86 contract:
case-sensitive names, numeric zero/false/NULL with error 25; lookup-only operations preserve the
previous error. Every missing-column read is journaled. R2 adds measured form-1 named and positional
Localization references (including `@` and `textkey`), text/int arguments, English integer number formatting and
`plural 1/other`; explicit text plurality and the first `|`-separated form are retained. Other forms
and transforms still refuse. The paired library corpus is in `stand/evidence/r2-localization-arguments.json`.
WorldBuilder maps remain excluded with explicit refusal. Current gameplay qualification and every
remaining blocker are recorded in `stand/evidence/r2-x64-play.json`; R1 alone qualified initialization.
The article grammar used by combat notifications forwards one existing argument into a nested
text key and preserves its Gender traits (`an`, `the`, `no_article`). Ten paired x86/native cases
and the earlier 58-case corpus match byte for byte. Other invocation/transform syntax refuses.
The reached pantheon transform `plural 1?has; 2?have;` is also supported, with ten paired
x86/native library cases recorded in the R2 iteration 2 evidence.
Native regression can select the isolated binary profile with `CIV5_R1_NATIVE_OUT`.

R9 makes the name-key ownership boundary explicit. `CvUnitEntry::GetUnitNames` returns the
selected table entry's `c_str()` (or NULL for an absent table), valid while that entry is alive
and unchanged. It must not return a temporary `CvString`'s buffer. The class/integer conditional
in the old getter created and destroyed such a temporary before returning its pointer; this was
measured in an AMD64 process, including the matching `RtlFreeHeap` call. No key normalization is
permitted. `Localization::Lookup` borrows a valid NUL-terminated input for the duration of the call;
the returned `String` owns its copied text through `SharedString`. A `toUTF8` result is borrowed
from that `String` and must not outlive or survive mutation of its owner.

`CIV5_R9_NAME_TRACE=1` records each Lookup before and after journaling in `calls.jsonl.names.raw`:
pointer, strlen, first 32 bytes, caller-buffer/adapter-temporary origin, and stack addresses with
module-relative offsets. This opt-in address diagnostic is separate from the deterministic
journal, flushes each record, and is qualified for the existing single-thread engine profile.
`host/check_r9_name_lifetime.py --vp <copy> --build-dir <AMD64-build> --out <new-directory>`
compiles the exact getter body with the real `CvString` type and checks table-pointer identity
for short/long keys and the absent-table branch without dereferencing a dangling result.

Summary mode groups argumentless Database, FLua, FDataStream and FCRC calls into counts and ordered FNV fingerprints;
arguments, missing columns, Localization keys/results, ICv/host events and refusals stay individual.
Unset CIV5_R1_JOURNAL_SUMMARY for the full journal, which remains the default. Summary byte identity
does not claim cryptographic identity of an unmaterialized full trace. See [REPORT.md](REPORT.md) and
[evidence](../stand/evidence/r1-x64-init.json) for current binaries, measurements and remaining abort-only
symbols. The complete x86 contract follows.

R2 compares the unchanged `stand/pins.py` semantic `PATHS` and callback `JOURNALS` to x86 pins.
The original scenario's x86 DLL hash remains a reference identity; each x64 run records its actual
AMD64 DLL/host hashes separately. This semantic check does not re-pin; original-client conformance is assessed separately
for the Austria import against the independent reference bundle. Native `size_t` and object layout change raw serialized hashes, which are outside this
gate. `r2_stream.h` implements scalar/string/enum reads and writes with bounds, bool encoding,
short-I/O and endianness refusal. The import borrows a bounded buffer instead of the closed
FMemoryStream; the x86 raw-stack `CIV5_SAVE_TRACE` diagnostic explicitly refuses on AMD64.
`python host/check_r2_import.py --build-dir <AMD64-build-directory>` checks literal legacy bytes,
container widths, signed-byte GameTypes versus int GameMapTypes, a true 64-bit RNG seed and malformed inputs without loading VP.
The embedded save database is written through FIFileSystem only to `Civ5SavedGameDatabase.db`
beside the current run journal; write/close errors and every other filesystem operation refuse.
AMD64 additionally accepts `--save-out <new-file>` at its final checkpoint. The versioned
`C5RTSAVE` envelope contains runtime/rules/mods and input identities, turn/player, compressed
DLL serialization, and a command-journal reference. `--save-version 2` selects the R10
checkpoint layout with the measured native caches, builder assignments and UI selection;
new saves default to 2, with explicit `--save-version 1` for the legacy layout.
The v2 reader preserves the saved city-strategy yield cache through load;
original imports and v1 keep their existing `PrecalcYieldStats` recalculation.
`--mode load --save <file>` detects v1/v2
or original `.Civ5Save` by magic; subsequent saves retain the loaded layout. Both runtime
layouts require exact runtime/host/DLL/DB/text identity and verify
checksum, lengths, complete stream consumption and checkpoint metadata. Saves and temporary
files must be new; the constructed envelope is decoded before publication, then writes
flush and publish without replacing an existing file. See
[save_format.md](save_format.md) for wire layout, replay ancestry, limits and qualification.

The AMD64 legacy `--turns` loop refreshes readiness before its final snapshot, as the explicit
`end_turn` action already does. `python host/check_r2_cli.py <run-directory>` checks all nine pinned
paths in its initial/after_command/final snapshots and callback journals without modifying pins.

One run = one process of `civ5host.exe` on private copies of its inputs, writing everything into `--out`.

## Command line

    civ5host.exe --mode init|new|load --out <dir> --db <copy> --text <copy> [--game <dir>] [--dll <file>]
                 [--save <file>] [--map <lua>] [--seed N] [--turns N] [--command move|none] [--inject <fault>]
                 [--actions <file> | --session stdio] [--post-load landmasses|water|baseline] [--diagnostics full|final]

- `--db`, `--text`: SQLite copies the run may write to (the DLL writes computed defines). Never the game's live files.
- `--mode init`: stops after the database is cached. `load`: `--save` is read through the DLL's own Read
  interfaces. `new`: a single-player duel (human Rome, AI Greece, no city states, Prince, standard speed, ancient era)
  created through `ICvPreGame1` + `ICvGame1::Init/Init2/DoGameStarted` with `--map` as the map script and `--seed`
  (default 12345) as both the map and the sync random seed.
- `--turns N` (default 0): after the state is valid, play N full turns; `--command move` (default with turns > 0,
  also honoured with turns 0) first moves the human's first combat unit one plot through the DLL's net message
  handler (`ResponsePushMission`).
  A turn = the scripted human skips every unit still awaiting orders (`MISSION_SKIP`), presses End Turn
  (`Game.DoControl(CONTROL_ENDTURN)` once the DLL's `UpdateTestEndTurn` allows it), then frames (`ICvGame1::Update`)
  until the next game turn has started with the human active again. Every AI and the barbarians play in between.
- `--inject <fault>`: test injection for the runner (`assert`, `unsupported`, `hang`, `crash` in the init stage;
  `dllassert`: a real `ASSERT` inside the DLL, reached through `GetInfoTypeForHash`, exercises the dialog redirect
  end to end; `stuckturn`: the scripted human never ends the turn, so the turn stage must fail at its frame/time
  bound, 100000 frames or 90 s); the result says `"injected"` so a fault test is never mistaken for an engine check.

## Stages, in order

`init` -> `create` | `load` -> `validate` -> `command` -> `turn` -> `snapshot` -> `teardown`

Each stage is `pass`, `fail`, `skipped` (not part of the requested mode) or `running` (process died in it).
A stage fails on: its own error, any DLL assert not allow-listed, any unsupported engine stub reached, any Lua
error (the DLL ignores most of them itself). `init` mode legitimately skips everything after `init`. The turn stage
also fails when a living AI player was never turn-active during the turn, or the moved unit's moves were not restored.

## Exit code and result.json

`<out>/result.json` is rewritten at every stage change (so a crash leaves the last stage `running`):

    {"mode": "new", "status": "running|pass|fail", "stages": {"init": "pass", ...},
     "error": {"stage": "turn", "message": "..."} | null,
     "asserts": ["Message: ...", ...], "unsupported_calls": {"ui.AddPopup": 3}, "engine_calls": {"engine.GetAudioTagIndex": 13},
     "injected": "assert" | null, "game": {"turn": 1, "players_alive": 2}, "snapshots": ["snap_before.json", ...],
     "inputs": {"dll": "...", "db": "...", "text": "...", "save": "...", "map": "..."}, "elapsed_ms": 1234}

Exit code: `0` only with `"status": "pass"` after `teardown`; `2` scenario failed; `3` usage / missing input;
`4` the DLL could not be loaded. Anything else = crash or trap: the DLL's assert handler traps with 0xC000001D after
the host recorded `"error": "assert: ..."`; the DLL's own crash handler reports through the same dialog, so an access
violation inside the DLL leaves `"error": "crash: Exception ...; Location ..."` with the stage `fail` and then exits
with the exception code; a crash the DLL does not catch leaves the stage `running`. A runner decides by the exit
code first, then reads `result.json`; it never greps stdout.

## Asserts and stubs

- The DLL's assert dialog is redirected (import table) to the host. Default: record, mark the stage failed,
  write `result.json`, answer "Cancel" so the DLL traps itself (minidump in `crashlogs/` of the CWD).
  `assert-allow` lines in `engine_policy.txt` continue instead (answer "OK"); each needs a reason.
- Engine methods: overridden in host.cpp = implemented; `noop` in `engine_policy.txt` = counted, justified;
  anything else reached = unsupported -> recorded in `unsupported_calls`, stage fails, run stops at the stage end.

## P2 session protocol v1

`--session stdio` adds incremental operation to `--mode new|load`, with `--command none`,
no action file or automatic turns, and full diagnostics. Batch mode stays available. The host's stdout is
reserved for newline-delimited JSON responses; ordinary output goes to stderr. No simulation
frames run while waiting for input. Commands are executed only on the simulation thread.

One request line (ASCII, maximum 1024 bytes) is the existing action format prefixed by version;
the sequence slot is a strictly increasing request ID, starting at 1:

    1 <id> <turn> <phase> <player> <unit> <type> <x> <y> <checkpoint>
    1 1 0 human_active 0 1002 move 4 4 -
    1 2 0 human_active 0 -1 checkpoint -1 -1 after_move
    1 3 close

`close` is the only three-token request. Each well-framed next ID is consumed even if its action
is rejected; accepted actions alone appear in the contiguous game-command journal. Unknown
versions/types, bad IDs/fields/phases or inapplicable actions never dispatch a command. EOF before
close, truncated/oversized input, engine error or output failure ends the session unsuccessfully.
Invalid/reused IDs are terminal `error` with no snapshot, so a request can never overwrite a prior
checkpoint. Other well-framed next requests can be rejected without closing the session. Session
`move` currently accepts one adjacent legal plot; longer routes are rejected before dispatch. It
does not silently execute a partial route. R-H1-05 uses
`ICvUnit1::CanMoveInto(plot, MOVEFLAG_DESTINATION)` (the
old default flag 0 tested passage and omitted destination stacking) plus the actual
`Unit:CanStartMission(MISSION_MOVE_TO,x,y,nil,0)` check before dispatch (the Lua binding takes an integer). Failed preflight
returns the normal structured `rejected` acknowledgment; the exact post-mission position/moves
effect guard is retained. The H1 reproduction is unit 1003 -> (3,3), then unit 1002 -> (3,3).
Its real regression additionally requires a subsequent skip, audited unchanged refusal and a v1 save.
Initial is the protocol phase before the first accepted
`human_active` action, even when the engine's human player is already turn-active.

Every response has exactly `version`, `id`, `status`, `pid`, `turn`, `active_player`, `phase`,
`snapshot`, `error`. Status is `ready` (ID 0), `ok`, `rejected`, `error`, or `closed`.
`error` is null or a string. `snapshot` names an already-written v2 JSON file in the private run
directory: initial for ready, a unique `snap_step_<id>.json` for an action response (including
rejection), final for closed. Startup errors can use null snapshot and phase `unavailable` with
turn/player -1. The response phase is `initial` until the first accepted human_active action,
then `human_active`; invalid requests do not advance it. `initial` requests are checkpoints only.

The client reads and validates the referenced state before sending its next request. Metadata must
agree with the snapshot. A successful write to stdin is not an acknowledgment. Closed is emitted
only after final snapshot and teardown succeed; host exit code/result.json must also agree.
Transport failures are attributed to `command`, including a failed final response after an
otherwise completed teardown; `result.json` then says fail and the exit code is nonzero.
Request IDs never reuse checkpoint filenames. Named checkpoints and after_command/final artifacts
retain the batch protocol. Snapshots are diagnostic projections, not restore points.

The Rust client requires typed snapshot v2 roots `version`, `turn`, `game_state`,
`active_player`, `players`, `map` and `diagnostics` at ready and every later acknowledgment,
including closed. Minimum live diagnostics include sync RNG state/counters, economy v1,
coverage, combat v1 and city-health v1. Empty journals are valid; absent, null, malformed
or explicitly unavailable required combat/health data are errors, never an opt-out.
Unsupported economy descendants (for example project/process production) may remain
unobserved until an action needs them; the entire economy section is still required.
Checkpoint and closed must retain all seven roots recursively from the preceding fully
validated snapshot, independently of player observations. Failure names the operation and
first differing path. Raw `state_hash`, `volatile` and transport metadata are excluded;
the stand's existing raw-hash comparisons remain separate. Player observations are still
checked independently; private diagnostics cannot supply an otherwise unobserved selector.

The Rust CLI reuses stand's preparation, repetitions and assessment through its `run` entry point;
its `session` entry point owns one host process and performs the incremental request/state loop.
This avoids reimplementing SQLite backup, fixture hashes or conformance comparison in Rust.

## Fixed actions and post-load lifecycle (P1.5)

P2.4 adds `attack x y targetPlayer:targetUnit` for an adjacent, visible, non-city combat defender
already at war with the human's melee attacker. Target invisibility, multiple combat defenders,
wrong IDs/coordinates, ranged attackers and unavailable attacks reject before dispatch.
The handler is `ResponsePushMission(MISSION_MOVE_TO, ..., MOVEFLAG_ATTACK)`; damage is never assigned
by the host. `promote -1 -1 PROMOTION_SHOCK_1|PROMOTION_DRILL_1` uses VP's `CanPromote` and
`ResponseDoCommand(COMMAND_PROMOTION, id, -1, false)`. Experience alone does not imply availability.
Canonical parameters are `{x,y,target_player,target_unit}` and `{promotion}` respectively.

`combat.jsonl` records every observed `GameplayUnitCombat` callback in order, including AI combat.
The callback precedes resolution: its computed final damage is checked against the resulting living
unit or actual disappearance, not presented as an already-applied state. `attacker_advances` permits
advancement after defeating the defender; it does not mean every attack moves. Snapshot
`diagnostics.combat` is full-world debug information and must not be given to a player as observation.

P2.5 also records `GameplayCityCombat` through the same read-only callback path. Ordered
`city_damage.jsonl` and `diagnostics.city_health` separate observed health changes from attack
calculation, including healing before the next human boundary. A display callback does not assign
health: VP's setter and turn processing remain responsible. A produced Settler may disappear after
the accepted `found` command only when the exact new owned city at its coordinates is observed;
that city becomes the retained completion evidence.

P2.1 adds `found` (settler unit, empty parameters), `research` (`TECH_*`, no unit), and
`production` (`BUILDING_*`, exact city coordinates). All require `human_active`.
The nine-token file uses `unit=-1 x y BUILDING_*`; live stdio supplies the acknowledged city ID
in that unit slot. Journal production uses top-level `unit=-1` and `{city,x,y,building}`.
The legacy v1 path requires an empty selection/queue and current VP availability. Free-tech awards,
arbitrary queue editing and city management are unsupported; R5 v2 replacement/actions are described below.
Dispatch uses `MISSION_FOUND`, `ResponseResearch(...,0,false)` and
`ResponseCityPushOrder(...,ORDER_CONSTRUCT,...,false,true,true)`; getters verify the result.

The gameplay SQL connection attaches the private localization copy: VP's `GetDiploResponse`
joins `Diplomacy_Responses` and `Language_en_US`. No rows or installed databases are edited.
`--intro-greeting close|reject` defaults to reject. The opt-in closes only DEFAULT_ROOT + INTRO +
data -1, records `events.jsonl`, then calls the active player's `ActiveDiplomacyRequestComplete`
after the frame returns. It implements the fixed greeting Back action without selecting a deal or
answer. Other diplomatic states fail. Equivalence to the original EXE's UI bridge is not verified.
`IsPolicyNotificationSeen`/setter retain state; they do not silently dismiss a policy requirement.

The city experiment pins localization as well as gameplay/DLL/map, and declares `intro_greeting=close`.
Economy v1 is additive to snapshot v2; exact coverage/idle-vs-missing rules are in diagnostics.md.

P2.2 adds `policy_branch POLICY_BRANCH_*` through `ResponseUpdatePolicies(player, false, branch, true)`.
The matched gameplay DB resolves branch metadata; the host rejects absent openers (including ideology
branches), already unlocked branches and `CanUnlockPolicyBranch` failures. This legality check can call
the VP event hook; the current environment has no mod Lua listeners. Diagnostics do not call it.
The fixed 29-turn experiment observes completed Pottery, Mining, Animal Husbandry and Monument, then
stops at the next research choice. Granary is still in production. No choice is auto-filled.
Combat resolution stays inside VP: its animation callback returns only a message grouping handle;
`ResolveCombat` runs synchronously, applies damage and clears combat links. Five additional visual
callbacks are individually documented in engine_policy.txt; camera combat focus retains its bool state.
No original-client equivalence is claimed for this new scenario.

R5 v2 allows research and building/unit production replacement after the engine's legality preflight.
`ResponseResearch(...,0,false)` clears/replaces the research queue; `ResponseCityPushOrder(...,false,true,true)`
uses `CvCity::pushOrder` with `bPop=true`. Measured on x64 after normal turns: Pottery 1268 and Mining 634
hundredths both survive repeated replacement; Monument 800 and Warrior 400 hundredths both survive.
No replacement resets progress. The v2 economy adds `research_bank` and city `production_bank`, arrays
of `{id,type,progress100}` for the real type registry. Research uses `GetResearchProgressTimes100(tech)`;
the read-only VP binding `GetOrderProductionTimes100(order,id)` reads the exact native unit/building/project/process
stores. Banks must remain equal during replacement. Suspended research stays exact; suspended unit/building
production may decay only on an end turn with the exact native inactive-production clock and decay rule.
`diagnostics.production_decay` privately reads `City:GetOrderProductionDecayTurns(order,id)` and matched
defines: units after 10 inactive turns retain 98%, buildings after 50 retain 99%, with whole-production
integer truncation before returning to hundredths. The real unit run retained 400 through clock 10 and
changed to 300 at clock 11; the 50-turn building boundary is source-backed and unit-tested, not natively
exercised. Projects do not decay. Missing clocks, changed rules, early loss and wrong amounts still fail.
Resumed work requires advancement or proven completion. Legacy observations without banks cannot
prove replacement and retain their prior rejection. Native evidence: `stand/evidence/r5-loaded-play.json`.

R5 v2 additionally accepts these real actions through the same session protocol and city selector:

| Action / symbol | Legality / engine dispatch | Required observed effect |
|---|---|---|
| `policy POLICY_*` | `CanAdoptPolicy(id,false)` (including affordability) / `ResponseUpdatePolicies(player,true,id,true)` | Exact selected ownership; a finisher only when its real branch members are all owned |
| `project PROJECT_*` | `CanCreate(id,0,0)` / `ResponseCityPushOrder(ORDER_CREATE,...,false,true,true)` | Exact active project and retained bank; completion requires the team's native project count to increase |
| `process PROCESS_*` | `CanMaintain(id,0)` / `ResponseCityPushOrder(ORDER_MAINTAIN,...,false,true,true)` | Exact active process and unchanged retained progress |
| `promotion PROMOTION_*` | Own unit `CanPromote(id,-1)` / `ResponseDoCommand(COMMAND_PROMOTION,id,-1,false)` | Exact ownership/level/XP and metadata-defined HP effect; consumable instant heal does not remain owned |
| `ranged_attack player:unit` | Visible identified enemy at war, `CanRangeStrikeAt(x,y,true,false)` / `MISSION_RANGE_ATTACK` | One real non-retaliating ranged event, exact damage/death and movement spend |

`promote` retains its legacy Shock I/Drill I wire restriction. The human `promote NUMBER|PROMOTION_*`
uses the new `promotion` action when the current observation includes the real legal list.
`choices.promotions` has one `{unit,promotions}` row per own unit; `Unit:CanPromote` supplies every
candidate. The private audit retains all candidate booleans and verifies exact filtering.
`economy.players[].project_counts` uses `Team:GetProjectCount`; policy `finishers` maps the matched
DB's `PolicyBranchTypes.FreeFinishingPolicy` to `Policies.PolicyBranchType` members.
The debug-only promotion catalog records matched native IDs and DB `InstaHeal`, `Leader`,
`MaxHitPointsChange` effects. Nonzero percentage HP modifiers remain an explicit coverage error.
Debug city-health `max_hp_components` reads `City:GetMaxHitPointsComponent(0..2)`:
the actual base, population and building terms in `CvCity::GetMaxHitPoints/GetExtraHitPoints`.
They must sum exactly to native max HP; a policy may increase population/building terms, while
damage still needs the original callback proof. These debug proof fields never enter player input.
All failed applicability checks return `rejected` before mutation and retain identical observations.
Native success/coverage limits for each action are recorded in the R5 evidence; an implementation
alone does not qualify a legal project or every promotion effect.
VP's ranged callback deliberately has `attacker_final_damage=0`; for a non-retaliating ranged event
the actual attacker's damage must equal its pre-combat damage. The raw callback is preserved and both
the host and Rust verify this rule, including an already wounded attacker.
`EraChanged` and `SetBridgeArt` callbacks validate their arguments against the actual current era and
bridge state; `era_art.jsonl` records the native values. They do not grant technology or modify rules.

P2.3 adds `train UNIT_*` to an owned city's queue via `ResponseCityPushOrder(...,ORDER_TRAIN,...)`.
Like production, batch uses `unit=-1` plus exact coordinates, while the session supplies the real city ID;
the canonical journal has `unit=-1` and `{city,x,y,unit_type}`. Availability is checked before dispatch
because VP's queue operation can pop the previous entry before checking a replacement. Training completion
requires both the completed/replaced queue and a new owned unit ID, not just an empty queue or cost threshold.

`build` accepts only `BUILD_FARM` by a ready owned `UNIT_WORKER` already at the specified coordinates.
It checks current VP `CanBuild`, then sends `MISSION_BUILD(buildID,-1,0,false)` through the mission handler.
There is no implicit move. The journal is `{x,y,build}` on the concrete unit ID. Acknowledgment requires
actual work progress or the completed unpillaged Farm. Work v1 below observes continuation/completion.
The new `GameplayUnitWork` no-op only starts/stops the worker model animation; all five callers and the
independent mission/progress handling are recorded in engine_policy.txt. Applicability may invoke VP
hooks; current mod-Lua listeners remain absent. The host does not bypass those hooks or mutate plots itself.

`--actions <file>` uses the strict nine-column protocol in `stand/README.md`, with `--command none`
and no `--turns`. Unknown fields, phases, units, wrong turns and inapplicable commands fail; there are
no implicit skips. Mutations use `ResponsePushMission` or `Game.DoControl(CONTROL_ENDTURN)` on the
simulation thread. `commands.jsonl` records ordered commands before dispatch; a journal write failure
stops dispatch. Checkpoints are diagnostic reads, not saved games.

After `loadSave`, the host records `loaded`, calls `DoGameStarted`, then `ICvMap1::RecalculateLandmasses()`
(`--post-load landmasses`, the default), then records `post_load` and validates. `CvPlot::Read` does not
serialize the four derived water flags; the landmass rebuild refreshes them for every plot and resets
`CvLandmass::m_cContinentType`, and its output equals the original client's post-load map block byte for byte
(`state_hash.map` a57a040aa2861e7a at turn 0 and 9167842727ada85c at turn 1, `stand/runs/p15-reference-bundle`).
`--post-load water` keeps the earlier narrower restore (`Plot:IsFreshWater(false)` per plot, water before land),
which matches the settler decision but leaves the saved continent types (4-byte map residual, REPORT.md).
`--post-load baseline` disables both for regression proof. `new` is unaffected.

`--diagnostics full|final` defaults to full. Final mode skips all earlier observation calls, including
serialization, to test observer effects; fixed experiments require their full checkpoints in the runner.
`CIV5_P15_TRACE=1` enables logs; `vp_trace.patch`, applied to a separate pinned VP tree, observes the
actual first-turn settler branch and RNG draws without adding draws. It is not installed automatically.

## Snapshot v2 (`snap_<name>.json`)

Root `version: 2` and `diagnostics` extend the legacy projection below. The exact read-only fields,
RNG inventory, source provenance, missing values and retained raw-hash limitations are in
[diagnostics.md](diagnostics.md). Sync RNG is now compared as its current 64-bit state plus calls/resets;
map/async/generic/Lua RNG and unobserved AI state remain explicit missing coverage. Required missing
fields fail conformance even when absent on both sides. Only the three named legacy raw hashes are
ignored; semantic players, teams, options, units, water flags and RNG are compared independently.

`snap_initial` (after validate), `snap_after_command`, `snap_final` (the snapshot stage, after the last turn).
Diagnostic projection, not a save state. Stable key order, entities sorted by id, no pointers, no wall clock:

    {"turn": 1, "game_state": 0, "active_player": 0,
     "state_hash": {"map": "<fnv64>", "support": "<fnv64>", "bytes": 11744709},
     "volatile": {"state_hash_game": "...", "state_hash_teams": "...", "state_hash_players": "..."},
     "players": [{"id": 0, "civ": "CIVILIZATION_ROME", "human": true, "alive": true, "turn_active": true,
                  "gold": 0, "num_cities": 0,
                  "cities": [{"id": 8192, "name": "TXT_KEY_...", "x": 3, "y": 4, "pop": 1}],
                  "units": [{"id": 1002, "type": "UNIT_WARRIOR", "x": 4, "y": 4, "moves": 60, "damage": 0}]}],
     "map": {"w": 16, "h": 10, "land": 112, "owned": 7,
             "plots_hash": "<fnv64 of plot type, terrain, feature, owner, improvement, route, resource, unit count per plot>"},
     "excluded": ["diplomacy", "religion", "policies", "techs", "deals", "notifications", "espionage", "replay",
                  "tactical AI state", "city yields/production", "map RNG"]}

`state_hash` hashes the bytes the DLL itself writes for a save (`ICvGame1/ICvMap1/ICvTeam1/ICvPlayer1::Write`,
`WriteSupportingClassData`), per block. The game, teams and players blocks are under `volatile`, which `snapdiff`
skips: VP writes bytes there that differ between processes with identical inputs (`CvGameTrade::m_routesPerPlayer`
serialized raw with heap pointers; `Notification::m_iExtraGameData`/`m_ePlayerID` never initialised; two
uninitialised bytes in `CvTeam`'s `m_abForcePeace`/`m_abWonLatestWar` region). The game id (`CoCreateGuid` in
`CvGame::init`) is made sequential by an import redirect so it does not add to that. `CIV5_STATE_DUMP=1` writes the
bytes to `state_<name>.bin`, `CIV5_STATE_TRACE=from-to` logs the DLL source line of every write in that range
(`host/save_trace.py` symbolizes). These aggregate hashes are not semantic equality evidence. The v2
projection compares the exposed sync RNG separately; it does not claim all RNG streams are covered.
Players listed: every slot that was ever alive (the two majors and the barbarians; observers are not). `moves` is in
MOVE_DENOMINATOR units (60 per move). Taking a snapshot reads through `ICv*` getters and the DLL's `Write`
(which consumes no RNG). Equal snapshots prove the projection equal, not the whole world.

## Coverage boundary of the `new` scenario

P2.2 also has an explicitly pinned private DLL variant built with `vp_plot_init.patch` to initialize
the movement counter omitted by VP's new-plot reset. This is a semantic bug fix, not normalization.
Stock scenarios/reference pins remain unchanged; patched results are never original-client conformance
for the stock DLL. Old saves overwrite the initializer from serialized data. See REPORT.md for evidence.

Fixture map `host/fixtures/tiny_map.lua`: 16x10 grassland with a coast border, no features, rivers or resources,
fixed starting plots; no AssignStartingPlots, no city states, no mod Lua (GameEvents have no listeners), no autosave,
all user options at their defaults except "Wait at end of turn". One AI turn exercises the DLL's own AI (the AI
founded its capital in the first turn); diplomacy screens, popups and notifications are not driven.

`tiny_hill_capitals.lua` is a separate P2.5 fixture: the same dimensions, coast, seed and start
coordinates, but both starting plots are hills. The two added hill tiles provide normal terrain
production for the bounded development scenario. It has its own hash; it does not replace tiny_map
or claim equality with any earlier fixture or original-client reference.

## Artifacts in `--out`

P2.6 adds optional `--observe-players 0,1`: ordered unique decimal player IDs.
R-H1-01 permits `--mode load` only with explicit `--observation-version 2`; v1 retains its
new-game restriction. Original imports and matching-profile v1 saves use the unchanged post-load
lifecycle and the same player projection, private fog audit and Rust state/effect guards as new games.
The human client's `reload` cleanly saves/closes the engine, then loads that copy in a fresh guarded
engine session without exiting the client. Each segment retains its own audit/journal and save ancestry.
Loaded input copies have an `input-` filename prefix so the new `checkpoint.c5rt` never collides
with its parent. R5 measured Austria -> v1 -> reload -> three turns with both audits passing.
The imported game's quick-combat option skips the graphical combat callback. The R5 AMD64 VP
patch forwards real pre-resolution combat info for unit/city combat also in that mode, without
animation locks or changes to combat rules; the Rust damage/event guard remains unchanged.
Nuclear and civilian-capture paths remain outside that callback extension. The unchanged B1
agent stops at the loaded game's mandatory event choice (blocking type 26) on turn 5; thirty
loaded turns are not qualified and no automatic event choice or option change is made.
R3 adds opt-in `--observation-version 2` (default 1). Version 1 preserves its exact output bytes.
R-H1-02 extends v2 with `own.details` version 1 (its `player` must equal the viewer, and unit/city
IDs must exactly cover the own rosters), plus `plots[].current.symbols`. Legacy v2 recordings
remain readable; the current host always emits the extension and the stand requires it on both
the observation and audit sides. Foreign entity records retain their original fields.

| Field under `own.details` | Real engine getter (Lua binding unless stated) |
|---|---|
| `units[].activity`, `automated` | `Unit:GetActivityType()`, `Unit:IsAutomated()` |
| `units[].mission` | `ICvUnit1::GetHeadMissionData()`; null is an empty queue |
| mission `type`, `data1`, `data2`, `flags`, `push_turn` | `ICvMissionData1::GetMissionType/GetData1/GetData2/GetFlags/GetPushTurn` |
| `cities[].food100`, `growth_threshold`, `growth_turns` | `City:GetFoodTimes100()`, `GrowthThreshold()`, `GetFoodTurnsLeft()` |
| `cities[].yields[].type`, `rate100` | matched `Yields.Type` registry; `City:GetYieldRateTimes100(ID)` including trade/process defaults |
| `economy.treasury100` | `Player:GetGoldTimes100()` -> `CvTreasury::GetGoldTimes100` |
| `economy.gross_income100` | `Player:CalculateGrossGoldTimes100()` -> `CvTreasury::CalculateGrossGoldTimes100` |
| `economy.expenses` (whole gold) | `Player:CalculateInflatedCosts()` -> `CvTreasury::CalculateTotalCosts` |
| `economy.net_income100` | `Player:CalculateGoldRateTimes100()` -> `CvPlayer::calculateGoldRateTimes100` |
| `economy.happiness`, `unhappiness`, `excess_happiness` | `Player:GetHappiness()`, `GetUnhappiness()`, `GetExcessHappiness()` |

`current.symbols.{terrain,feature,resource,improvement}` uses the respective `ICvGameContext1`
info `GetType()` on the visible plot's `GetTerrainType`, `GetFeatureType`, team-gated
`GetResourceType(team)` and `GetRevealedImprovementType(team,false)`. Missing types are null,
not guessed names. Under fog the **entire `current` is null**, including symbols. The private
audit repeats visibility/type queries through Lua and checks complete own-side details.
Growth turns and yields retain the engine's integer semantics, including stagnation/starvation;
they are not a client prediction. Unit orders report the current activity and head mission.

Version 2 adds `choices` and `mandatory` from actual per-viewer engine legality/readiness getters.
The engine's loaded `GameInfoTypes` registry supplies symbols, not a database-derived availability
list. Research, policy branches and policies are symbol arrays; production has one row per own
city with `city`, `buildings`, `units`, `projects`, `processes`. R5's extended v2 runtime dispatches
these listed actions after host preflight. `mandatory` contains `research`, `production`
(own city IDs), `policy`, and the raw `blocking_type`; other blockers remain explicit unsupported
decisions rather than an automatic selection. The separate audit retains both true and false
eligibility getter results; the stand checks complete filtering and ownership of every new field.
`terminal` is `{state,reason:{alive,observer,game_state,winner_team,victory}}`. State is `observer`
for an observer team, `defeated` for a nonliving player or another team's announced victory,
`victory` for the winning team, otherwise `alive`. Reason values come directly from engine
getters; null victory and winner -1 mean no winner. An inactive living AI is still `alive`.
Observer/nonliving viewers receive no contacts, plots or foreign entities, avoiding the engine's
observer visibility bypass. Version 1 retains its previous alive/non-observer restriction.
This adds terminal reporting, not support for previously unsupported city capture or lost proof
paths: the existing state/effect guards still report those errors explicitly.
Every emitted `snap_<name>.json` then has separate `obs_<name>_pN.json` version1 files and a
full-world `observation_audit_<name>.json` for the verifier. The session response format stays
version1; a requested missing observation is an error, never a fallback to debug data.
`--diagnostics final` emits only the final set. The option does not change the active player.

Observation contains the selected player's own units/cities/economy, met non-observer contacts,
revealed plots, and currently visible foreign entities. Foreign units additionally pass the
engine's invisibility/cargo test. Plot owner/improvement/route use the selected team's revealed
caches; current terrain/features/resources/pillage flags are omitted under fog. Resource reads
are gated by that team's technology. Unknown identity is null; -1 denotes known unowned/no type.
No foreign economy, movement, XP, promotions, hidden entities, RNG, hashes or callback history is
included. `can_issue_commands` means active living human eligibility, not blanket applicability
of every command; VP still checks the actual request.

Debug games, observer teams (including an observer teammate), missing getters, and databases
with nonzero HiddenNationality/AlwaysHostile promotions are explicitly unsupported by this
bounded projection. Those metadata flags are all zero in the pinned database. Loaded v2 games
remain subject to all these restrictions and the pinned rules/mods/save contract. No whole-engine/client observation equivalence is
claimed. Audit and debug snapshots must never be passed as player context. Details and getter
sources: [diagnostics.md](diagnostics.md).

`result.json`, `snap_*.json`, `host.log` (stdout, written by the runner), `asserts.log`, the DLL's logs
(`Lua.log`, ...), the run's database copies, `CvAssert.log` and `crashlogs\` (the DLL writes them into the CWD,
which the runner sets to the run dir). The runner adds `manifest.json` and `verdict.json`: git HEAD and dirty flag,
host build defines (as configured in `build.py`), sha256 of the host, DLL, databases, fixture and the game's own
libraries the host loads, command line, timeout. The mods that built the gameplay DB are not recorded (nothing
reliable identifies them); the save header's mods list is printed by the host for `load`.
User options the host answers for the exe (`getPlayerOption`, advisor interrupts, auto end turn, reward popups)
are the host's choices, documented in host.cpp, not a user's configuration.

`host/x64_probe.py --out <new-directory>` is a separate compile/link diagnostic for P3.0.
It uses the actual database header/import library, requires a successful x86 import control,
and records the exact unresolved x64 method after successful AMD64 compilation. It neither
loads a DLL nor runs a game/SQL command. Exit0 means this expected boundary was reproduced;
the result explicitly reports `x64_link: BLOCKED`. Unexpected compile/link behavior returns
failure. Existing output directories are refused rather than overwritten.

`python host/x64_probe.py --read-db host/work/modded.db --out <new-directory>` adds the
P3.3 database-only comparison. It builds the existing x86 host and a native AMD64 executable.
The host's first-argument `--db-read <sql-file> --db <private-copy> --out <new-json> --game <dir>`
dispatches before game/session initialization and calls the installed Firaxis database DLL.
The AMD64 executable implements selected declarations from the unchanged public headers,
statically linking pinned, unmodified SQLite 3.7.17; it does not delegate to an x86 library/process.
Neither path starts VP. The Python SQLite module only constructs the small synthetic input.

Supported slice: Connection Open(READONLY), Execute(Results&, SQL), ErrorCode/ErrorMessage,
StatementCount, Close; default Results, GetColumns, Step, Release/reuse, ColumnCount/Name/Type/
TypeName and indexed GetInt/GetInt64/GetDouble/GetBool/GetText; UTF-8 Bind(index,text,length,copy)
and Bind(index,text,copy), Reset/TryReset, heap Results new/delete. Logger ownership and allocation
helpers support those calls. Other overloads/methods are not implemented; non-default Results
columns and non-read-only Open flags are explicitly rejected. This is a fixed-query diagnostic,
not a drop-in ABI replacement or the game's database provider. Other Bind overloads, named getters,
UTF-16, BLOB/embedded-NUL text, write APIs and engine initialization are outside the tested slice.

Twenty-six cases run in three fresh processes per architecture (156 total), on private byte copies.
They include ordered Units/Buildings/Technologies/prerequisite rows, typed sentinels, empty EOF
and the original seven error cases. P3.2 adds backend identity/options, eight overflow cases,
rejected printf(), and truly empty/comment-only SQL. Step=false is successful EOF only with error code 101, read before Release;
prepare/open/step errors retain their stage and numeric code. Each successful query is repeated
after Release, requires zero remaining statements, then Close and an exclusive file reopen.
Exit 0/2/3 means query success / database-operation error / invalid invocation or output failure.
Empty/comment-only SQL returns Execute=false, code 0, status error, exit 2 and closed=true;
it is an expected no-statement refusal, distinct from a successful empty result set.
The runner requires the expected exit, unchanged input hashes, released processes and every gate.

P3.3 also dispatches first-argument `--db-bind <case> --db <private-copy> --out <new-json> --game <dir>`.
Seventeen fixed C++ sequences share the real CvTechClasses prerequisite SQL between x86 and x64:
cached/ordered, borrowed/copied (different-length and equal-length controls), short_length, indices,
reset_error/try_reset_error, unprepared/released Bind/Reset/TryReset, and close_pending. This is not
a script interpreter. Each of three fresh processes records ordered steps with op, args, returned,
error_code, error_message, statement_count and typed rows; `steps` replaces the read mode's `passes`.
The valid JSON prefix is flushed before each call (`status=running`, `stage` is the next operation),
so a crash cannot become a successful empty result. A completed sequence has status=pass/exit0 even
when individual calls deliberately return false; their exact measured outcomes are mandatory.

Reset clears bindings only after successful sqlite3_reset; TryReset also clears them after an
execution error. Neither finalizes the statement. Bind(copy=false) borrows the bytes and retains
their original length; the caller keeps the buffer alive through Reset. Close finalizes outstanding
statements: those Results must never be used or destroyed afterward. The isolated close_pending
process leaves that invalidated heap object untouched and reclaims its heap on exit; other cases
prove normal Release/delete. After Close ErrorCode=-1/ErrorMessage=null are observable, while
StatementCount is unsafe in the original DLL and recorded as null, never fabricated as zero.
Exclusive file reopen is checked after Close. Both native translation units use the VP PCH's
_SECURE_SCL=0/_HAS_ITERATOR_DEBUGGING=0, avoiding conflicting STL layouts in the x86 host.

Eight literal prerequisite controls run through x86 `--db-read`, three times each. The independent
bind_literal_sentinel compares bound rows with these literal-query rows, including empty Reset,
short-length and buffer lifetime controls. Together with the unchanged 156 legacy runs and 102 bind
runs this totals 282 processes. There is no Python SQLite query oracle or replacement gameplay pin.

`db-build.json` records native build commands, compiler/linker, public headers and CRT hashes;
`db-read/manifest.json` records source commit/hashes, PE machines, executable/backend hashes,
SQLite versions, SQL, database copies, exact argv/PIDs/exits. The static backend's module is the candidate executable.
`result.json` separates execution, repeatability, database_conformance, backend_identity, negative_controls,
bind_conformance, bind_literal_sentinel and coverage; overall PASS requires all eight. Identity requires the measured source ID and ordered compile options
in all three repetitions on both architectures; agreement on a shared unknown backend does not suffice.
A required omission or difference returns nonzero,
with `first-diff.json` pointing to the first structural mismatch. Only pointer width and module path
are excluded from cross-backend equality; they remain separately validated. SQLite version and
error wording now compare exactly. No gameplay snapshot normalizer or pin is changed.

The one-time toolchain input is the public-domain archive at
`https://www.sqlite.org/2013/sqlite-amalgamation-3071700.zip`. The build never downloads it implicitly.
Keep that archive and its extracted sqlite3.c/sqlite3.h in ignored `toolchain/sqlite-3071700/`:

```powershell
New-Item -ItemType Directory toolchain/sqlite-3071700
Invoke-WebRequest https://www.sqlite.org/2013/sqlite-amalgamation-3071700.zip -OutFile toolchain/sqlite-3071700/sqlite-amalgamation-3071700.zip
python -c "from pathlib import Path; from zipfile import ZipFile; p=Path('toolchain/sqlite-3071700'); z=ZipFile(p/'sqlite-amalgamation-3071700.zip'); [(p/n).write_bytes(z.read('sqlite-amalgamation-3071700/'+n)) for n in ('sqlite3.c','sqlite3.h')]"
```

`x64_probe.py` pins all three SHA256 values and refuses missing/mutated input before native compilation.
The measured defines are OMIT_AUTHORIZATION, OMIT_AUTOINIT, OMIT_DEPRECATED, OMIT_PROGRESS_CALLBACK,
OMIT_TCL_VARIABLE, TEMP_STORE=2 and THREADSAFE=1 (each prefixed SQLITE_ for compilation).
Connection construction checks explicit sqlite3_initialize() before Open. `/Od /fp:precise` preserves
the measured conversions; the amalgamation is not patched. Its PE static imports contain KERNEL32 only.

## Conformance scope (owner mandate, 2026-10-08)

The product contract is the runtime's own: state and save integrity, commands through real game mechanisms, no
false PASS, player-observation hiding, predictable turn/error/process termination, reproducibility within the
declared contract (same runtime/rules/mods, initial state, command sequence and recorded external decisions).
Byte/layout identity with the x86 process, every Firaxis-library symbol, legacy error wording, uninitialised memory
content and the same world on turn 150 as the original exe are not required. Legacy-conformance corpora (P3.x,
the Austria reference) remain as reproducible observations of legacy behaviour; a product test may pass with a
documented difference recorded next to the contract/test (scope, old and new behaviour, reason, inputs, check).

## R10 visible river edges

The current player_v1 v2 projection adds `plots[].current.river_edges` with boolean
`east`, `southeast`, and `southwest`, from VP `IsWOfRiver`, `IsNWOfRiver`, and
`IsNEOfRiver` respectively. These are the three edges stored on that plot; an edge
stored on a neighbour is not duplicated. No cached river geometry is exposed:
unexplored plots are absent, and revealed plots under fog retain `current: null`.
The separate viewer audit emits null river data under fog and validates the visible
edge values. Rust and Python continue accepting legacy observations without this
additive field; partial or malformed new edge records are refused.

`stand/scenarios/r10_player_v2_rivers.profile.json` records the new observation
profile without changing historical pins. Two fresh native fixture runs check
all three edge directions and unexplored omission; the copied owner turn-47 save
provides 549 fogged plots with no current river data. The ordinary Rust human
client also loads the new observation and renders the visible edges.

## R10 native citizen needs

`details.economy.citizen_needs` adds `happiness`, `unhappiness`,
`raw_ratio_percent`, and a `cities` array ordered exactly like `details.cities`.
These use `GetHappinessFromCitizenNeeds`, `GetUnhappinessFromCitizenNeeds`, and
`GetHappinessRatioRawPercent`. Each city supplies `total` from
`GetUnhappinessAggregated`, `local_happiness` from `GetLocalHappiness`, and the
native occupation, empire, distress, poverty, illiteracy, boredom, isolation,
religious unrest, pillaged tiles, famine, buildings and specialists getters.
Lua registrations for occupation and empire are the only new VP API surface.

The existing `happiness`, `unhappiness` and `excess_happiness` retain their getters
and meaning. In particular, `GetUnhappiness()` is the global cached counter; it
does not include the separate citizen needs total. `GetExcessHappiness()` is VP's
cached percentage: normally `min(200, happy*100/max(1,unhappy))/2`, with 100 for
zero unhappiness and special no-city/minor/barbarian/no-happiness handling.
The raw ratio is uncapped `happy*100/max(1,unhappy)/2` using integer division;
it must not be substituted for excess happiness in those special cases.

City total applies VP's population cap and specialist rules; razing/resistance
and puppet rules can also affect it. Components describe native inputs and need
not sum to the capped total. The observation validates city membership, ordered
IDs and aggregate totals, rather than inventing an additive reconciliation.
Legacy observations without this optional block remain accepted; malformed or
partial blocks are rejected by both clients. The view labels these as needs and
shows the native city components.

Measured S6 (four x64 processes, two builds and two fresh loads): old fields are
happiness 7, unhappiness 0, excess happiness 15; citizen needs are happiness 9,
unhappiness 29, raw ratio 15. City 1007 has total 29, local happiness 9, famine 29,
and all other components 0. Saves, observations and rendered bytes agree between
regenerations. `r10_player_v2_citizen_needs.profile.json` records this new profile;
the historical B4 observations and pins are unchanged by this addition.

Two additional native observations delimit those semantics. With no city (S1),
the old values are 7/0/50 while needs are 0/0 with raw ratio 0 and an empty city
list. The copied owner turn-47 state reports old values 7/0/80, needs 8/5/80,
and city 1147 total 5 / local happiness 8. Its distress 2, poverty 1, illiteracy 1
and boredom 4 sum to 8 before the native cap; exposing total 5 preserves the
getter result instead of summing those components in the host.
