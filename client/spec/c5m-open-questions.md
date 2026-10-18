# C5m open questions (IMPLEMENTER 14a; CL16 bundle, then CL17 from 17:22)

Bundle `E:\civ5-bundles\cl16` (civ5core64 312bc742…), verified by `c5h_prepare.py` (CIV5_C5H_BUNDLE=cl16).
C5l Q2/Q4 are the starting point; C5l Q3 (YieldIconManager Map reads) and C5k Q1–Q6 are unchanged.

## Q1. Decision 130 — unresolved Z (implemented; ledger class UNRESOLVED-Z)

The client's world provider answers `HexToWorld`/`GridToWorld` with the computed c6h XY (C6-WORLD-02…04,
analytical tolerance, not a native measurement) and an **explicitly unresolved Z** whenever the loaded basis
has no composed raster: null inside the client, NaN in Lua (`w` stays 1). The rule applies only to a complete
loaded basis, so a provider without one still refuses with MEASURE-C6H-HEIGHT (vector C4-WORLDHUD.grid-cube-*).
Nothing is substituted: no flat 12, zero, hill constant or benchmark height (c6h-unresolved.md stays in force).

- Sinks: `SetWorldPosition`, `SetWorldPositionVal` and `SetHexPosition` that receive a null/NaN component keep
  XY, store Z as null, are not projected, and the anchor subtree draws nothing (`worldAnchor.unresolved_z`).
- Traces: Lua NaN is recorded as the string `UNRESOLVED-Z`, never as a number.
- Ledger: every issue (provider) and consumption (sink) is counted per context with Lua file:line in
  `m2-effects.json` → `unresolved_z`. `c4h_observe.summarize` marks such a context
  `ledger_class: UNRESOLVED-Z`, sets `unresolved_z` to its count and keeps it out of `complete`.

M2 on build-01 (exe 14cb3b2e…): 120/125 with no change. CityBannerManager (manifest 7) is UNRESOLVED-Z with 97 counts
(GridToWorld 998 ×47 issued; SetWorldPositionVal 1041 ×47 and 1009 ×3 consumed). CameraView (addin 139) is issued Z
at 129–131 and now stops later (CPK.Util.Timer include), so it is still not complete. Consumers measured on the final build: see `stand/evidence/c5m-m3.json` → `unresolved_z`. In M3 (dev04):
CameraView.lua:129/130/131 GridToWorld (XY only; Z discarded), CityBannerManager.lua:998 GridToWorld (47) →
1009/1041 SetWorldPositionVal (3/47), CityView.lua:1823 HexToWorld (14, worked-plot overlay) and 1913 (37) →
1917 SetWorldPositionVal (16, buy-plot anchors). 66 sentinel anchors, 0 drawn nodes beneath them (308 drawn
elsewhere in the same frame). The sentinel reached no engine native: 0 `UNRESOLVED-Z` arguments in
`m2-core-calls.jsonl`, no NaN in the core's `calls.jsonl`.

**Gameplay branches on Z:** none found. Census of installed consumers (hashed loader): every use is a world
anchor position (CityBannerManager, CityView, UnitFlagManager.lua:368/507 `z + offset`, YieldIconManager.lua:365,
PathHelpManager) or XY only (CameraView). One presentation note: CP PathHelpManager.lua:74-77 replaces Z with the
constant 15 for an unrevealed plot (original code, not reached in M3); that anchor then still has no projection.

## Q2. `SerialEventHexHighlight` with a nil color (client, kept UNKNOWN)

With Z unresolved, EUI `UpdateWorkingHexesNow` continued to CityView.lua:1843
`Events.SerialEventHexHighlight(hexPos, true, nil, "WorkedFill")`, the style-only form EUI uses throughout
(CityView 1843–1928, CityBannerManager 1491–1520). C4-SIGNALS-20 defines argument 3 only as an x/y/z/w table;
our reader refused nil ("bad argument #4 … table expected, got nil"). The client now stores a null color for
nil, records the issue, and keeps the style in the native request. **Needed (analyst):** the native reader's
behaviour for a non-table color, plus the Lua delivery of that argument.

## Q3. Meter `SetPercents` whose float32 narrowing overflows (client, kept UNKNOWN)

CityView.lua:1371 `Controls.PQmeter:SetPercents(stored / 1E-99, …)` with the queue empty under the mandatory
choice gives 2e100 / 4.09e100. These are finite doubles, but their float32 narrowing overflows. C4-PROGRESS-10 and
C4-STEXTUREBAR-17 leave this UNKNOWN; the client refused it, which aborted `UpdateCityProductionQueueNow`.
The control now records the value (`progress_unknown`), keeps no invented percent and draws nothing.
**Needed (analyst):** MEASURE-C4A-PROGRESS for overflowing input (narrowed value and clamp result).

## Q4. The production list stopped at an engine refusal on cl16 (answered by CL17)

The list builder now runs (`SetupSelection`, units first). The first advisor read refuses in the returned
mandatory choice, outside a transaction: CityView.lua:1298
`Game.IsUnitRecommended(81, 1)` (`g_avisorRecommended[ORDER_TRAIN]`, `g_isAdvisor` true by default, 2483),
"CL8 operation refused during a mandatory human choice". UnitButtonStack holds 1 row, and BuildingButtonStack and
WonderButtonStack are empty, so the Library button (voids 1, 47) is not created. The same table names
`Game.IsBuildingRecommended` and `Game.IsProjectRecommended` (218–222); later list reads are not reached.
CL15's probe measured this refresh (783 natives, 0 refused) inside `pending_response`. The original city screen
runs it instead on CityView's own update after the city screen opens (C5l Q2), which in our engine is the
returned choice window. CL16's `cl16WindowRead` list does not admit these reads. **Needed (CL17):** admit the
CityView refresh reads in the returned choice window (at least `Game.IsUnitRecommended`,
`IsBuildingRecommended`, `IsProjectRecommended`), measured as CL16 did for NotificationPanel/TopPanel.
On cl16, Library, `production_push 1 4 BUILDING_LIBRARY`, continuation, fortify ×3, End Turn and H130 were NOT RUN.
**CL17 (core a2cc6a3b, verified 17/17)** admits these reads. The client now delivers `ui.updateCityScreen` as
`Events.SerialEventCityScreenDirty()` in stream order, and delivers the Lua-fired `SerialEventExitCityScreen`
synchronously (CL17 CONTRACT). The list builds (UnitButtonStack 10, BuildingButtonStack 6, WonderButtonStack 1).
The original Library button (voids 1, 47; handler CityView.lua:1178) submits exactly
`1 6 129 human_active 0 1174 production_push 1 4 BUILDING_LIBRARY` → `ok`. Order 1 and flags 4 equal
`handleBuildOrder`'s unmodified click: key state ctrl/alt/shift false, so `not CtrlKeyDown()` sets 4. The
continuation resumes `ok` and T129 idle is `human_active` (Turn 129, 775 BC).

## Q6. `ui.RemoveNotification` payload names (client, fixed)

After the Library answer the engine removes notification 324 with `ui.RemoveNotification` payload `iID`/`ePlayer`.
These are the parameter names of ICvDLLUserInterface.h:110 `RemoveNotification(int iID, PlayerTypes ePlayer)`. The
client's never-exercised Remove branch expected `id`/`player` and aborted the callback pump (dev05). It now reads
the engine's names and delivers `Events.NotificationRemoved(id, player)` as before.

## Q7. `UI.GetLastSelectedUnit` is non-nil in the client session (for CL17)

CL17's probe saw `UI.GetLastSelectedUnit()` = nil in CityView's exit listener (2764). In the client session it
returns a unit: the CL4 adapter recorded a selection earlier in the session, and no Lua `UI.SelectUnit` was called.
So 2765 `unit:MovesLeft()` is reached inside the Library response and refuses ("CL8 operation refused during a
mandatory human choice"). The response still returns 1 with its one `ok` command, and CityView closes. The
listener aborts before `g_isViewingMode = true` and `UI.SetCityScreenViewingMode(false)` (presentation state).
**Needed (CL17):** admit `Unit.MovesLeft` on the last selected unit inside that response, or establish which
selection the original has at that point.

## Q8. Selection at idle T129 — no live original control (C5k Q5, now reached)

At T129 idle no unit is head-selected, so UnitPanel (CycleLeft, the Fortify action) is hidden, and ActionInfoPanel
still shows PLEASE WAIT. The engine publishes `ui.PublishActivePlayerTurnStart`, `ui.SetEndTurnBlockingChanged`,
`ui.UpdateEndTurn`, `ui.setCycleSelectionCounter`, `ui.setInterfaceMode`, `engine.GameplayUnitShouldDimFlag` and
22 `ui.setDirty`. The client delivers none of them, because their Lua mappings are qualification targets
(m3-turn-event-flow.md Q05/Q06/Q08; C5-DIRTY-05). Clicking End Turn would first run
`EndTurnsForReadyUnits(true)` (an `end_ready_units` command, not the canonical fortify) and then a `UI.SelectUnit`
with omitted flags (C5-SELECT-02). Fortify ×3, End Turn and H130: NOT RUN (1/5 actions). **Needed (analyst):**
the Q05/Q06 producer mapping for turn start, selection and the auto unit cycle.

## Q5. TopPanel at R129/T129 (C5l Q4) — NOT RUN

CL17 appeared at 17:22. Its README says that the probe's TopPanel shows Turn 129 after `SerialEventGameDataDirty`,
but neither the README nor CONTRACT names the `ui.setDirty` bit → Lua event mapping, so none was invented
(C5-DIRTY-05). Re-measured at T129 idle on cl17: "Turn: 128 800 BC" and End Turn "PLEASE WAIT" (core HUD read:
turn 129, 775 BC).
