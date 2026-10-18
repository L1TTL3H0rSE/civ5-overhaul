# C5j open questions (IMPLEMENTER 14a, CL14 bundle)

Bundle `E:\civ5-bundles\cl14` (civ5core64 7bc2ce11…, civ5host64 09310030…, CvGameCore_Expansion2
5acc5e02…, r1_lua 6811db72…), SHA256SUMS verified by `c5h_prepare.py`. The cl15 bundle appeared at 06:02.
Its SHA256SUMS verified (all 17 files), and only civ5core64 changed (9f3ac812…). The cl14 core and profile
receipts are in `E:\civ5-c5j-20261018\cl14-core-aside`. On cl15 (dev-07, build-04) Q1, Q2 and Q4 are unchanged:
LeaderHeadRoot.lua:370 is refused again, and RandomVCPopup still occludes the production button.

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

## Q4. A visible VP popup addin takes every HUD click below y=30 (second R129 blocker)

Measured in dev-06, after the Escape probe dequeued LeaderHeadRoot. The production button
(`notificationpanel.xml` `Production`, void1 324, rect [1829,732,88,88], drawn) is "occluded by"
VP's InGameUIAddin `RandomVCPopup` (receiver InGame). That context is loaded through InGame.lua's
`g_uiAddins` → `ContextPtr:LoadNewContext` (CP InGame.lua:1328-1346). It has no Hidden attribute and
gets ShowHide(isHide=false, isInit=true) at init. Its root uses `Style="BGBlock_ClearTopBar"`
(Assets/UI/Styles.xml): a full-screen child Box at y=30 with `Color="0,0,0,200" ConsumeMouse="1"`.
The client does not draw it (its ownership is "unresolved", outside the M2 draw allowlist), but
`UI::mouse` routes clicks to it. The source has exactly one hide path besides its own popup
dequeue: `OnActivePlayerChanged` → `ContextPtr:SetHide(true)` on `Events.GameplaySetActivePlayer`
(RandomVCPopup.lua:97-102). A5's native T128 frame shows the HUD neither dimmed nor blocked, so in
the original this context is hidden by then. Neither the engine nor the client delivers
`GameplaySetActivePlayer` at load: m2-event-sequence.md lists its first-load values, multiplicity
and order as UNKNOWN. The client must not invent the event or a hide rule. **CL15 / analyst:** the
first-load `GameplaySetActivePlayer` producer (exe/DLL) and its payload, or a contract for the
initial visibility of LoadNewContext addins. Until then every HUD click below y=30 at T129
(notification, UnitPanel, End Turn) reaches this context. Earlier tasks never clicked the InGame HUD
below y=30: leader screens are queued popups, and C7d's menu button sits at y<30.

## Q5. Top panel inside the mandatory choice

At R129 TopPanel still reads Turn 128 and the End Turn button says PLEASE WAIT. Its per-frame update
(TopPanel.lua:3142) indexes `Players[...]`, which the engine refuses outside a response ("core calls
cannot reenter an engine operation"). So the original update never refreshes in this state. Native
shows the T129 values and the production prompt here. This needs the same CL15 admission as Q2.

## Q6. H08 (typography, top-panel spacing, time)

Not changed. The exit gate needs source-correct glyph metrics against a reference at 1x/FHD, and
A5 only provides scale-1 FHD captures of different phases. CurrentTime remains the local wall clock
`HH:MM` at frame time, local zone, frame UTC in evidence: **NOT SYNCHRONIZED** with A5 (23:54).
Any glyph change would also move the M1 P2 baseline (8f206612…), which C5j must keep.
