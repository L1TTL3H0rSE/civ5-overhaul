# C5k open questions (IMPLEMENTER 14a, CL15 bundle; CL16 pending)

Bundle `E:\civ5-bundles\cl15` (civ5core64 9f3ac812…, civ5host64 09310030…, CvGameCore_Expansion2
5acc5e02…, r1_lua 6811db72…), SHA256SUMS verified by `c5h_prepare.py` (CIV5_C5H_BUNDLE=cl15).
C5j's Q1, Q2, Q4 and Q5 are engine work for CL16 and unchanged on cl15 (dev01, build-01):
LeaderHeadRoot.lua:370 is refused in the returned mandatory choice and RandomVCPopup occludes the
production button (`occluded by InGame/.../RandomVCPopup/ (receiver InGame)`).

## Q1. Leave path when CL16 admits `UI.SetLeaderHeadRootUp(false)`

Client side is ready and unchanged: the copied `CL8.LeavingLeaderViewMode` reaches the five original
listeners at the returned boundary in registration order (DiscussionDialog.lua:1674, DiploTrade.lua:26,
LeaderHeadRoot.lua:367, LeaderHeadRoot.lua:485, NotificationPanel.lua:1889). When line 370 returns,
line 372 `UIManager:DequeuePopup(ContextPtr)` runs in the client's popup queue, which hides the
leader root and reveals the HUD (popup self-test `leaving leader application restores the HUD`).
No client-side hiding and no invented event. NOT RUN until CL16.

## Q2. Load-time `GameplaySetActivePlayer`

The client never originates it. A row published by the engine whose name ends in
`.GameplaySetActivePlayer` (payload values in the engine's order, either `{name,value}` rows or bare
numbers) is delivered as `Events.GameplaySetActivePlayer` to every registered listener in
registration order, and recorded (`c5k_active_player`, callbacks with source:line). The listener
census at R129 is in the run report (`r129_control_dry_run.gameplay_set_active_player_listeners`);
RandomVCPopup's listener is RandomVCPopup.lua:97 (`OnActivePlayerChanged` → `SetHide(true)`).
**For CL16:** the row's stream (ui callbacks vs. core events) and name are UNKNOWN to the client; if
CL16 publishes it on `civ5core_drain_events`, the load path needs the same mapping there.

## Q3. Production answer

The installed handler is EUI's CityView (`(3a) VP - EUI Compatibility Files/LUA/CityView.lua`):
`handleBuildOrder` (1111) default branch → `doCityPushOrder(city, order, item, Alt, Shift, Ctrl)`
(1132) → `Game.CityPushOrder(city, order, item, bAlt, bShift, not bCtrl)` (1091). With the posted
unmodified click (Alt/Shift/Ctrl all false, read back from the actual key state) the third boolean
is true, so CONTRACT's flags are 4: `production_push 1 4 BUILDING_LIBRARY`, equal to CL15's probe
value. The client checks the submitted request's order/flags against this and records both
(`production_answer`). NOT RUN until the click is reachable.

## Q4. Escape refusal after a completed leave

C5j's fourth live refusal was Escape on the leftover LeaderHeadRoot. With the leave completed
the focused original handler is InGame's: Escape queues GameMenu (InGame.lua:85-86); GameMenu's own
handler closes it (GameMenu.lua:450). The driver posts both and requires 0 commands and an unchanged
sequence for each. Whether GameMenu's ShowHide reads are admitted in the mandatory choice is
UNKNOWN until CL16.

## Q5. Unit selection at idle T129 (dry run)

The R129 dry run finds no drawn UnitPanel control (`unitpanel.xml CycleLeft` and
`UnitActionButton` void1 465 = MISSION_FORTIFY: no candidates; UnitPanel is hidden with no head unit),
and ActionInfoPanel's EndTurnButton [1581,824,320,36] is occluded by RandomVCPopup. The driver keeps
C5b's path: if the engine's selection is not the canonical unit, click the original UnitPanel
CycleLeft (`unit_cycle`), then the Fortify action button (`Game.HandleAction` → `fortify`, one command).
Open for idle T129 on CL16: (a) whether the resumed turn has a head-selected unit (auto unit cycle) so
UnitPanel is drawn; (b) the only other original selector, End Turn in "unit needs orders" state
(CP ActionInfoPanel.lua:561-565 `Actions.SelectUnit(player:GetFirstReadyUnit(), true)` → line 375
`UI.SelectUnit(unit)`), passes omitted flags, which the core refuses (host/core/README.md
C5-SELECT-02: `selectUnit(unit,false,false,false)` not qualified). VP's End Turn first calls
`player:EndTurnsForReadyUnits(true)` (552); the client's provider submits `end_ready_units` only when
a ready unit exists, otherwise records a no-op, so the final End Turn after three fortifies is one
`end_turn` command.

## Q6. H08 measurement (C4u), recorded only

T128 HUD top panel, our P2 frame downscaled to 1917×1060 vs A5 run 6 native load 2 (scale-1 FHD
PrintWindow, side-by-side preview): digits, labels and separators line up within ~1 preview pixel
across the whole bar (science +16/7, culture +12/36, faith +16/30, gold +14/62, happiness 96% (27/14),
290, 3/13; 187, +0, 2/0/2, 0/1, Turn: 128 800 BC). Differences are not typography: the culture and
science icon glyphs differ, and the counts on the horse/anvil/book badges sit centred on the icon in
ours, bottom-right in native. No glyph/metric change was made, so M1 P2 8f206612 holds. CurrentTime
remains the local wall clock: ours 07:26 (local), A5 23:54 — **NOT SYNCHRONIZED**.

## Q7. CL16 run (dev02–dev07, core 312bc742…): where R129 stops now

CL16 appeared 11:24 local (SHA256SUMS 17/17 verified, only civ5core64 changed; cl15 core, profiles and
c4p/c7d receipts set aside in `E:\civ5-c5k-20261018\cl15-core-aside`). On it:
- **Leave completed.** All five LeavingLeaderViewMode listeners complete (LeaderHeadRoot.lua:367 now
  finishes 370/372); no popups queued; the HUD is on top at R129.
- **RandomVCPopup hidden.** `civ5core_load_active_player` (CL16 interim contract) is called once at load,
  after the contexts exist and before the initial rebroadcast; the 75 registered listeners run in
  registration order and RandomVCPopup.lua:97 hides its context (dry run: `visible false`).
- **Escape refusal** posted on the HUD: 0 commands, sequence unchanged (frame unchanged; GameMenu
  did not open — whether InGame's handler is focused there is NOT VERIFIED).
- **Production notification answered.** Original NotificationPanel `Production` (GenericLeftClick,
  NotificationPanel.lua:543) inside `civ5core_lua_choice_response` → exactly `notification_activate 324`,
  reply ok. The engine's `ui.AddPopup` (CvPopupInfo type 16, Data1 1174, Data2 1, Data3 62) now reaches
  `Events.SerialEventGameMessagePopup` (59 listeners); EUI CityView's handler (CityView.lua:2812-2826)
  calls `UI.DoSelectCityAtPlot`, and the core journals `city_select 65 33` → `selected`, city 1174,
  `production_requested true`. The original CityView for Rome draws.
- **Stop:** EUI's production selection list is empty — `SelectionStacks` shows its 12 category headers
  but `BuildingButtonStack`/`UnitButtonStack` have 0 children, so no `Button` with voids (1, 47)
  (CityView.lua:1278 `SetVoids(orderID, itemID)`) exists: `C5B-CONTROL … cityview.xml Button 1/47: 0
  matches, no candidates`. Next: trace EUI `UpdateSelectionListNow` in the returned choice window
  (which reads/natives return empty or refuse; the client's city-screen refresh request
  `ui.updateCityScreen` is retained, not run).
- TopPanel still shows Turn 128 and End Turn PLEASE WAIT at R129 (C5j Q5) — NOT re-measured.
- The popup table sets only Type, Data1..3, Option1/2, Text; Choice1..3, Data4/5, Priority defaults
  are UNKNOWN (m3-turn-event-flow Q09) and left nil.

## Q8. M2 ledger on CL16 (build-02, exe 97e67331): 119/125, lost InfoCorner

Delivering the load's `GameplaySetActivePlayer` runs InfoCorner's original listener, which fails at
`game/Assets/UI/InGame/InfoCorner.lua:61: attempt to index field 'PDButton' (a nil value)`, so manifest 23
(InGame/WorldView/InfoCorner) is no longer complete (gained 1, lost 23). Whether `PDButton` is absent from
the loaded InfoCorner.xml or missing in the client's control construction is NOT VERIFIED; the brief's
M2 ≥ 120 gate is therefore NOT met on the final exe (it is met on build-01/cl15, 120/125).
