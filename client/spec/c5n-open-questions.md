# C5n open questions (IMPLEMENTER 14a; CL17 bundle, waiting for CL18)

Bundle `E:\civ5-bundles\cl17` (civ5core64 a2cc6a3b…, SHA256SUMS 17/17), deployed by `c5h_prepare.py`
(CIV5_C5H_BUNDLE=cl17). C5m Q8 (selection at idle T129), Q5 (TopPanel) and Q7 (`Unit.MovesLeft`) are the
starting point. C5m Q1–Q4 and Q6 are unchanged.

## Q1. Resume rows at T129 — undelivered, positions recorded (needs the CL18 table)

dev00 (exe c976543f…, C5m sources + C5n plumbing) reproduces C5m build-02 on cl17: 2/2 decisions,
`notification_activate 324`, `production_push 1 4 BUILDING_LIBRARY` → `ok`, continuation `ok` to T129
`human_active`, stop at unitpanel CycleLeft (0 candidates). Leader frames are byte-equal to C5m's
(bb784089/9b672c81/705ad7d3/8b6a1a74). R129/T129 frames differ from C5m's only because the wall clock is drawn in them.

The T129 rows are in the stream in this order. Every row the client does not deliver is `NOT RUN`
(the evidence has the full list, `resume_rows`):

| Window | seq | Rows |
|---|---|---|
| T129 activation (drained at R129, inside the returned choice) | 6216–6269 | `ui.doTurn` 6216, `setCanEndTurn false` 6218, `setHasMovedUnit false` 6219, `GameplayTurnChanged 129` 6222, `PublishNewGameTurn 129` 6223, `PublishEndTurnDirty` 6224, `PublishPlayerTurnStatus 0` 6225, `GameplayUnitShouldDimFlag` 1002/1003/1758 6248–6250, `setCycleSelectionCounter 1` 6255, `setDirty 0` 6256, **`PublishActivePlayerTurnStart` 6257**, 8 × `setDirty 12` 6258–6265, `SetEndTurnBlockingChanged −1→2` 6268, `UpdateEndTurn` 6269, plus `setDirty` 2/4/6/11/12/14/18/19 |
| Notification click → CityView | 6270–6283 | `ActivateNotification 324` 6270, `AddPopup` 6272 (delivered), `ClearSelectionList` 6273, `selectCity 1174` 6274, `CityScreenChanged` 6275 (delivered), `updateCityScreen` 6276 (delivered), `setDirty` 14/6/21/5/18, `SetSpecificCityInfoDirty 1174` |
| Library response → resume | 6284–6287 | `RemoveNotification 324` 6284 (delivered), **`SetEndTurnBlockingChanged 2→?` 6285**, **`UpdateEndTurn` 6286**, **`setInterfaceMode 1` 6287** |

Note for CL18: the turn-start rows come before R129. The client drains them at R129, while the returned
mandatory choice keeps the T128 operation open. A contract that maps `PublishActivePlayerTurnStart`
or `SetEndTurnBlockingChanged` to listeners that read the game (ActionInfoPanel `OnEndTurnBlockingChanged`
reads `UI.GetHeadSelectedUnit`, `Player:Units`, `Unit:IsReadyToMove` and calls `UI.LookAt`/`UI.SelectUnit`)
must also say whether those reads are admitted in that window, or whether delivery waits for the resume.

## Q2. Delivery path (slice 2a, implemented; table empty on cl17)

`m2_bridge.cpp` `RESUME_CONTRACT` is a JSON table of entries `{callback, match{payload field: value},
event, args[payload field names], source}`. A row is delivered only when an entry matches the engine
callback's name and its payload exactly. Delivery happens in drain (stream) order, through the same
`dispatchEvent` as every other Lua event. Each delivered row keeps a receipt in
`effects.c5n_resume_rows` and in `cl4_callbacks`: the matched entry, `lua_event`, `lua_args`, the listener
count, and one record per listener (context, handler file:line, completed, diagnostic). On cl17 the table is
`[]`, so nothing new is delivered and all rows above stay `NOT RUN`. The self-test checks exact matching
(`resumeContractSelfTest`).

## Q3. UnitPanel path (slice 2b) — dry run only

- UnitPanel (EUI `UnitPanel.lua`) refreshes only on `Events.SerialEventUnitInfoDirty` (2343) and the
  city-screen enter (2309). `UpdateDisplayNow` (1988) shows `Controls.Panel`/`Actions` only if
  `UI.GetHeadSelectedUnit()` is non-nil (2035–2048). The engine's `setDirty` bit for UnitInfo is 19 by
  `CvEnums.h` order (`InterfaceDirtyBits`). That is an enum position, **not** a delivery mapping, so it is not used.
- CycleLeft (1544) calls `Game.CycleUnits(true, true, false)` → our provider → one `unit_cycle` command
  (CL5/C5-SELECT-01). The Fortify action button for action 465 (`MISSION_FORTIFY`) → `Game.HandleAction` → one
  `fortify` command on the head unit.
- No unit is head-selected at T129 idle on cl17. The C4 adapter selection made during the bridge check is cleared
  (`civ5core_ui_select_unit(-1,-1)`), and no contract row is delivered. The client does not call `UI.SelectUnit`
  itself. Only the original listeners do, once a CL18 row reaches them (ActionInfoPanel 607–635: the first standby
  unit in `Player:Units()` order, `Actions.SelectUnit` → `UI.LookAt` + `UI.SelectUnit`).
- The script now fortifies whichever canonical unit (1002, 1003, 1758) the original selection presents, and
  clicks CycleLeft otherwise. The cycles are bounded by the unit count + 1. Census at T129: 1002 Warrior, 1003
  Pathfinder, **1628 Worker**, 1758 Warrior.

## Q4. End Turn handler path (slice 2c, traced from the installed sources)

The installed handler is CP `ActionInfoPanel.lua` (override). `Listeners.OnEndTurnLeftClicked` (536–576) does this:

1. `Utils.GetActiveTurnPlayer()` returns nil, or `Game.IsProcessingMessages()` → return. No command.
2. Multiplayer only (`Network.HasSentNetTurnComplete`). Not our case.
3. `MOD_BALANCE_VP` (true): `player:EndTurnsForReadyUnits(true)`. With Shift held, also `(false)`.
   Our provider (m3_actions.cpp) submits **one `end_ready_units`** if a ready unit exists in the requested
   set (`linked` flag for `true`). Otherwise it records a native no-op.
4. `player:GetEndTurnBlockingType()`:
   - UNITS / STACKED_UNITS / UNIT_NEEDS_ORDERS → `Actions.SelectUnit(player:GetFirstReadyUnit(), true)` (no command);
   - POLICY / CITY_RANGE_ATTACK / any notification-activated type → `UI.ActivateNotification(...)`;
   - UNIT_PROMOTION → select the promotable unit;
   - otherwise `Game.DoControl(GameInfoTypes.CONTROL_ENDTURN)` → our provider → **one `end_turn`** if `CanDoControl`.

With the three canonical units fortified, step 3 produces a command only if a ready unit remains in the linked
set. The Worker 1628 is the candidate, so the run records what the native readback says and stops if a second
command appears. The canonical click must submit exactly one command (`end_turn`, which may return
`pending_decision` at the T130 mandatory choice).

## Q5. TopPanel (slice 2d) — waits for a contracted dirty mapping

EUI TopPanel refreshes on `SerialEventGameDataDirty`, `TurnTimerDirty`, `CityInfoDirty` and
`ImprovementCreated` (3202–3205). It sets `Controls.CurrentTurn` (522) and `CurrentDate` (850). The T129
`setDirty` rows (bits 11/12 by `CvEnums.h` position: GameData/Score) have no contracted Lua name on cl17, so
TopPanel still says Turn 128. Delivery waits for the CL18 table.
