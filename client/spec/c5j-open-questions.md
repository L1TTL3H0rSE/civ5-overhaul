# C5j open questions (IMPLEMENTER 14a, CL14 bundle)

Bundle `E:\civ5-bundles\cl14` (civ5core64 7bc2ce11…, civ5host64 09310030…, CvGameCore_Expansion2
5acc5e02…, r1_lua 6811db72…), SHA256SUMS verified by `c5h_prepare.py`. No cl15 bundle had appeared
when this file was written (checked every 30 minutes; times in the status file).

## Q1. Leftover leader panel after the committed Refuse (engine boundary, for CL15)

The original does not need Goodbye. TradeLogic `OnBack` for state 4 (TradeLogic.lua:517) clears the
scratch deal, calls `DoTradeScreenClosed`, `UIManager:DequeuePopup(ContextPtr)` (607) and
`UI.RequestLeaveLeader()` (608); both T128 answers call the native `RequestLeaveLeader` (DiscussionDialog.lua:790,
TradeLogic.lua:608; core trace). The engine then emits `CL8.LeavingLeaderViewMode`, and the client
delivers `Events.LeavingLeaderViewMode` at the returned boundary (C5h rule). The original listener
`OnLeavingLeader` (LeaderHeadRoot.lua:367) calls `UI.SetLeaderHeadRootUp(false)` (370) and then
`UIManager:DequeuePopup(ContextPtr)` (372). This dismisses the whole leader system with no input.

After the France Back the boundary is the Venice decision, and all five listeners complete. After
the Venice Refuse the boundary is the T129 mandatory choice. There, line 370 is refused:

    LeaderHeadRoot.lua:370: CL9 UI operation refused during a mandatory human choice

So line 372 never runs. LeaderHeadRoot stays the top queued popup ("Anything else?", Trade / Request
Help / Discuss / Goodbye), and it owns input over the HUD. The R129 production notification (id 324,
NotificationPanel `Production` button, "Rome is ready for a new construction project.") is delivered
and drawn, but it is occluded: `C5B-CONTROL ... notificationpanel.xml void1 324: 0 matches`.
`civ5core_choice_lua_operations` lists only seven UI operations (GetHeadSelectedCity, DoSelectCityAtPlot,
IsCityScreenUp, SetCityScreenUp, IsPopupUp, inc/decTurnTimerSemaphore). The original Goodbye (`OnClose`,
LeaderHeadRoot.lua:357-363) calls the same `SetLeaderHeadRootUp(false)` (361), so it cannot help either.
The answered-diplomacy window refuses it too (CL13 note in m3_diplomacy.cpp). **CL15:** admit
`UI.SetLeaderHeadRootUp(false)` (a UI flag; 0 serialized bytes expected) for the leave that follows an
accepted answer, at the returned mandatory boundary (or deliver the leave before it).

## Q2. Reads refused while the mandatory choice is pending

- `civ5core_ui_notifications` (ABI) refuses with "core calls cannot reenter an engine operation". The
  client now delivers the engine's copied `ui.AddNotification` occurrence payload, and takes the
  player from `civ5core_legal_commands`. The cache push and cache read are NOT RUN in this state.
- NotificationPanel `UpdateCivListNow` (NotificationPanel.lua:1403) `GetEspionageSpies` is refused:
  "CL8 operation refused during a mandatory human choice". The right civ list is not refreshed at R129.
  CL12 admitted that read for the pending-diplomacy recipient only. **CL15:** a mandatory-choice read.
- The engine refuses idle reads that the per-frame TopPanel update makes during AI progress frames
  ("core calls cannot reenter", TopPanel.lua:3142 update). This is inherited from C5h/C5i and copied
  as `CL8.AIProgressError`.

## Q3. Answer inside the choice response (implemented, not yet reached)

CL9 wraps `UI.ActivateNotification`, `UI.RemoveNotification` and `Game.CityPushOrder` for
`civ5core_lua_choice_response`. The client used to replace them with its idle `civ5core_submit` adapters.
C5j keeps the CL9 natives and calls them only while a choice response is in flight. An original click
during a returned mandatory choice runs inside `civ5core_lua_choice_response`. Its `choice_commands` become the
command rows, and End Turn accepts a returned T130 mandatory choice as the H130 boundary. The
notification → `UI.DoSelectCityAtPlot` → CityView → Library chain is NOT RUN because of Q1.
