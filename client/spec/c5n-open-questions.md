# C5n open questions (IMPLEMENTER 14a; CL17, then CL18 from 23:29)

Bundle `E:\civ5-bundles\cl17` (civ5core64 a2cc6a3b…, SHA256SUMS 17/17), then `cl18` (civ5core64 005f3b0d…,
17/17), each deployed by `c5h_prepare.py` (CIV5_C5H_BUNDLE=cl17/cl18). Q1–Q6 were written on cl17; Q7–Q10 on cl18. C5m Q8 (selection at idle T129), Q5 (TopPanel) and Q7 (`Unit.MovesLeft`) are the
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

## Q6. H08 (C4u) — recorded only, no glyph change

Slice 5 applied while the client waited for CL18. As in C5k Q6, nothing was changed: the top-panel values
equal A5's, the remaining differences are icon glyphs and badge-count placement, not typography, and a
glyph/metric change would move P2. P2 stays 8f206612 ×3. CurrentTime is the local wall clock. The build-01
T129-idle frame reads 19:24 (local, UTC+3, frame UTC in the run report) and A5 23:54, so the times are
**NOT SYNCHRONIZED**.

## Q7. CL18 delivered on the client (slice 3)

The CL18 table (host/CONTRACT.md "CL18", every row INTERIM) is transcribed, with nothing added:

- Direct rows, in stream order, through `RESUME_CONTRACT`: `ActivePlayerTurnStart`, `ActivePlayerTurnEnd`,
  `EndTurnBlockingChanged(ePrev, eNew)`, `SerialEventEndTurnDirty` (for both `UpdateEndTurn` and
  `PublishEndTurnDirty`), and `UnitShouldDimFlag(owner, unitID, bDim)`.
- Frame rules in `pumpCoreCallbacks`. One frame is one pump, which drains until `[]`.
  - `setDirty(bit, true)` is coalesced once per bit, in first-set order, after the direct events, through the
    10 transported bits; `false` cancels a pending `true`.
  - `selectUnit`/`ClearSelectionList` set UnitInfo dirty.
  - `setInterfaceMode` delivers `InterfaceModeChanged(old, m)` only when the mode changes. It was always 1, so it
    was never delivered.
  - The counter rows are consumed by `civ5core_ui_cycle_frame`, called once per idle frame with the owner's
    AutoUnitCycle (false, from the same option store `OptionsManager.GetAutoUnitCycle()` reads).
- `UI.LookAt`/`UI.LookAtSelectionPlot` are recorded as map-line camera requests. The M3 HUD has no map camera,
  so the camera move is **NOT RUN**.
- The first selection is the original End Turn button, as CL18 says: blocking UNITS →
  `Actions.SelectUnit(GetFirstReadyUnit())`. The script expects zero commands from that click.

## Q8. The canonical script on cl18 (dev03, exe a01ef22b = build-02 sources)

T129 idle: TopPanel `Turn: 129`, End Turn `A UNIT NEEDS ORDERS`, no head unit (AutoUnitCycle 0). Then, through the
original controls:

1. End Turn → `UI.SelectUnit(1002)` (0 commands).
2. Fortify → `1 7 129 human_active 0 1002 fortify -1 -1 -` `ok`.
3. CycleLeft → `unit_cycle 1 0` → 1758; Fortify `1 9 … 1758 fortify` `ok`.
4. CycleLeft → `unit_cycle 1 0` → 1003; Fortify `1 11 … 1003 fortify` `ok`. End Turn reads `NEXT TURN`.
5. End Turn → `EndTurnsForReadyUnits(true)` has no linked candidate and submits no `end_ready_units`. Then
   `Game.DoControl(CONTROL_ENDTURN)` → `1 12 129 human_active 0 -1 end_turn -1 -1 -` → `pending_decision`, the T130
   mandatory choice. **H130 reached.**

The command order is CL18's measured order. The Worker 1628 is not ready (CL18), so it never enters the cycle.

## Q9. Callback failures left on the M3 path (C5b final audit) — for CL19 / client

The run's final audit (unchanged C5b rule) still finds original-context callback failures, so the run status stays
BLOCKED even though all five actions and H130 completed:

- **54 × NotificationPanel.lua:1403** (`update`): refused inside an AI-progress callback. These are the T128→T129
  AI frames; the engine admission is a CL8 question.
- **3 × UnitPanel.lua:486** (`update`): the ribbon's `Player.GetUnitByID`, refused in the returned choice. CL18
  measured the same refusal; the ribbon refreshes again at T129 idle.
- **CityView.lua:2731** (`SerialEventEnterCityScreen`): `Network.SendUpdateCityCitizens` has no client provider
  (C4-PROTOCOLS-01).
- **CityView.lua:2766** (`SerialEventExitCityScreen`): `UI.SelectUnit` refused by the window. The client delivers
  the Lua-fired exit synchronously, but after the Library response has returned. CL18 asks for it inside the
  response, where the selection would be staged (state18-05). This is not done (NOT RUN). The outcome is the same:
  the End Turn button selects 1002.
- `UnitShouldDimFlag`: UnitMemberOverlay.lua:567 refuses in the returned choice for the R129-frame rows. Each row's
  receipt records it.

## Q10. TopPanel (C5m Q5, answered on cl18)

With the R129 frame delivered (GameData/Score/TurnTimer dirty), TopPanel reads `Turn: 129`. At T129 idle and after
each fortify, End Turn reads `A UNIT NEEDS ORDERS`, then `NEXT TURN` after the third fortify.
