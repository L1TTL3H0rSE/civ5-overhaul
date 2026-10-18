# C5m open questions (IMPLEMENTER 14a, CL16 bundle; CL17 not present during the run)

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

## Q4. The production list stops at an engine refusal (for CL17)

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
Library, `production_push 1 4 BUILDING_LIBRARY`, continuation, fortify ×3, End Turn, H130: NOT RUN.

## Q5. TopPanel at R129/T129 (C5l Q4) — NOT RUN

CL17 did not appear (checked every 30 min), so the `ui.setDirty` bit → Lua event mapping is still uncontracted
(C5-DIRTY-05). No mapping was invented. T129 idle was not reached.
