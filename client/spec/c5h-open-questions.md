# C5h open questions (IMPLEMENTER 14a, CL12 bundle)

## Q1. Back answer inside the response window (engine, CL13)

On the CL12 bundle (`civ5core64` bec12fd3…, frozen CL11 gamecore f57f1ae7…) the
post-load continuation, AI frames and the `(9,12)` dispatch to all five original
subscribers complete. The original Back handler
(`VP DiscussionDialog.lua:783`, BackButton void 0/0) enters
`civ5core_lua_pending_response` with request
`1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -`. Inside that response the
synchronous original chain runs `UIManager.DequeuePopup` → DiscussionDialog
show(true) (completes) → `LeaderHeadRoot.lua:485` show(false) →
`LuaEvents.EUILeaderHeadRoot` → NotificationPanel's ribbon refresh. After the last
ribbon row's `OurTradeItems` text the engine refuses the next native read with
"core calls cannot reenter an engine operation"; LeaderHeadRoot and
NotificationPanel callbacks fail, `pending_response` returns 0, the request is
refused before native submission, and no command is consumed.

The client trace does not record the refused native method by name; CL12's
source correlation names response-time `UI.HasMadeProposal`. Admitting that read
(and any following response-window reads) is engine work (CL13). The client must
not defer, skip or reorder the original synchronous LeaderHeadRoot/NotificationPanel
handlers to get past it.

## Q2. Nested Netherlands text (engine relink)

The France message still contains `TXT_KEY_CIV_NETHERLANDS_SHORT_DESC`; CL12's
formatter fix is not in the frozen gamecore.

## Q3. Turn-end delivery order during AI frames

The engine publishes `ui.PublishActivePlayerTurnEnd` into the CL4 UI queue during
the continuation. CL4 allows only `ui_drain_callbacks` to reenter an in-progress
operation, so C5h drains in the AI progress callback, delivers that row to the
original `Events.ActivePlayerTurnEnd` listeners at once and defers every other row
(notifications need idle-only cache reads) to the place the queued rows would
have gone. Turn end may therefore be delivered before earlier-queued notification
rows. The exact native cross-buffer order remains NOT VERIFIED.

## Q4. Squads addin listener on ActivePlayerTurnEnd

Among the six original `Events.ActivePlayerTurnEnd` listeners reached during the
AI frame, five complete (MPTurnPanel, ActionInfoPanel, InGame, NotificationPanel,
CityView). The Squads for VP addin listener fails with
`CL-C4G-DATABASE: save-data provider unavailable`. This is an existing
provider gap and is not caused by the routing.

## Q5. Remaining visual differences from A5 (P2 frames vs A5 side-by-sides)

R1/R1′ and R2 now share A5's top panel numbers, leader ribbon portraits with badges
and scores, minor rows, city production portraits, unit status pips, PLEASE WAIT and
the processing banner. Still different: no world, minimap texture or 3D Napoleon scene
(stage 3/4), no InfoAddict companion button on the France screen (G16), the raw
Netherlands key (Q2), and A5 is scale-1 Full HD while ours is P2. Only a qualitative
comparison is possible.

## Q6. Remaining M3 script

The TradeLogic (16,4) Refuse, the R129 production notification → CityView Library,
three UnitPanel fortifies and End Turn → H130 are NOT RUN because they are behind
Q1. Live Escape/stale/duplicate/wrong-speaker refusals need a working
response and are NOT RUN. Pure self-tests do not substitute for them.

## Q7. CL13: LeavingLeaderViewMode delivery window

On the CL13 bundle (civ5core64 e80edbea…, gamecore 5acc5e02…) the Back answer
commits (`diplomacy_choice 9 0`, one sequence), and the France text reads "The
Netherlands". Between the answer and the continuation the engine reports phase
`initial`, with no commands, and refuses UI operations there:
`LeaderHeadRoot.lua:370 UI.SetLeaderHeadRootUp(false)` → "CL9 UI operation refused
during a mandatory human choice". Its following `UIManager:DequeuePopup(ContextPtr)`
was skipped, the stale LeaderHeadRoot head was hidden when DiploTrade queued at 65,
and Refuse became unreachable. C5h now delivers the copied
`CL8.LeavingLeaderViewMode` to its original listeners right after the continuation
returns (pending or ok) and before the next leader message, which is the first window
the engine admits. Native delivery timing remains NOT VERIFIED, and an engine admission
of these UI calls in the answered window would be the closer equivalent.

## Q8. Driver hit prediction vs input clipping

TradeLogic's Refuse/Accept Stack is offset (C,B, -84) below its parent Grid. The
draw path and `UI::mouse` clip children only for ScrollPanels, but the M3 driver's
own target prediction clipped to every ancestor and found 0 Refuse matches. The
prediction now uses the same rule as `UI::mouse`. Native hit clipping for ordinary
containers is inherited from the C2 draw rule, not separately measured.

## Q9. CL13: Refuse inside the response (next engine boundary)

With Q7/Q8 resolved on the client side, the original Refuse (`TradeLogic.lua:517`,
OnBack state 4) enters `pending_response` with `1 3 128 diplomacy 0 -1
diplomacy_choice 16 0 -`. Inside the response, ClearItems is staged, and the
original nested chain runs: DiploTrade show(true) and Tutorial dismiss complete, then
LeaderHeadRoot show(false) → `LuaEvents.EUILeaderHeadRoot` → NotificationPanel's ribbon
refresh (`NotificationPanel.lua:1526`) reads the scratch deal. The engine refuses
with "a staged ClearItems refuses reads of the uncleared scratch deal" (CL8 rule).
No command is submitted. In the original these reads see the cleared UI buffer.
Admitting the staged-cleared view (or completing the clear before nested reads) is
engine work. R129 actions and H130 remain NOT RUN.
