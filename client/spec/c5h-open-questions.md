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
