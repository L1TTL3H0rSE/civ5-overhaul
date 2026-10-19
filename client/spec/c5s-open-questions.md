# C5s open questions (IMPLEMENTER 14a, Claude Code, 20 October 2026)

Client track on cl22: wiring of CONTRACT rows 48–50, M4 T130 → T140 through the original UI, save/reload at the last
turn, and the start of stage 3 (world-anchored controls). Measurements are in `stand/evidence/c5s-m4.json`. Earlier
questions stay in `client/spec/c5r-open-questions.md`.

## Q1. Row 48 in the client: the reply window

- After an answer, the client drains both engine streams once (the same drain the continuation uses). A
  `CL22.LeaderReplyOpened(player, count)` row in `civ5core_ui_drain_callbacks` opens the window.
- Delivery: `civ5core_lua_dispatch_pending` with the client's `Events.AILeaderMessage` dispatcher, once per entry, until
  it returns 0. The original DiscussionDialog `LeaderMessageHandler` shows the reply.
- Close: the original DiscussionDialog `BackButton` is clicked (posted input). Its `OnBack` calls
  `UI.RequestLeaveLeader` as a plain Lua call, not through `civ5core_lua_pending_response` (no command is offered;
  the engine closes the window: `CL22.LeaderReplyClosed(player, "RequestLeaveLeader")`, then
  `CL8.LeavingLeaderViewMode`). The click carries no command stamp: the window's legal phase is `initial`.
- Then the client continues with `civ5core_end_turn_interactive`, as before.
- Measured: see the status and the evidence `m4.*.replies`.

## Q2. Continuation replies route the chooser by their blocking type

- dev02 stopped at T134 "mandatory choice without a native production notification": the T133 continuation returned
  `mandatory_choice` with `blocking_type` 1 (research), but `m3ContinueTurn` did not carry the blocking type (only the
  End Turn command reply did), so the production chooser was picked. Fixed in `m3ContinueTurn` (one line).

## Q3. Stage 3: projection for world-anchored controls (C6n camera fixture)

- In the M3/M4 path the original CityBannerManager already creates the banners (dev01/dev02: 3 TeamCityBanner, 44
  OtherCityBanner, 3 SVRangeStrikeButton). Their GridToWorld Z is UNRESOLVED (decision 130, outside the qualified
  C6k snapshot), so `SetWorldPositionVal` stores an unresolved anchor and returns; nothing is drawn. Line 1833 and the
  branch after 1597 run there (counts in the evidence `banners`).
- In the qualified static T129 resume (`--m2 --m2-resume`, C6y's measured C6k snapshot), a measured Z reaches the
  hidden `SVRangeStrikeButton.Anchor` (1009), which needs a projection. C5s serves the C6n measured main camera
  (`client/spec/c6n-camera.json`, snapshot `A6-r5c-idle-1`) as an explicitly named fixture, only beside a
  MEASURED-SNAPSHOT C6k binding (same save, same T129 idle phase); it is not a generic default.
- Viewport: the measured viewport is 1914×1051 (the original's renderer at scale 1); this client renders 3834×2120
  physical (scale 2). The stored view/projection matrices are kept and NDC maps to the client's physical size, so the
  aspect differs (1.8211 measured vs 1.8085 here). A pixel-exact placement needs the client to render the measured
  viewport or a camera measured at this size.
