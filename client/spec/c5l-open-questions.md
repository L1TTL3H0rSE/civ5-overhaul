# C5l open questions (IMPLEMENTER 14a, CL16 bundle; CL17 not present during the run)

Bundle `E:\civ5-bundles\cl16` (civ5core64 312bc742…, civ5host64 09310030…, CvGameCore_Expansion2
5acc5e02…, r1_lua 6811db72…), SHA256SUMS verified by `c5h_prepare.py` (CIV5_C5H_BUNDLE=cl16).
C5k's Q7/Q8 are the starting point; Q1–Q6 of C5k are unchanged.

## Q1. InfoCorner `PDButton` (C5k Q8) — client control construction, fixed

The loaded `game/Assets/UI/InGame/InfoCorner.xml` (hashed loader) declares `PDButton` at line 18,
inside `<PullDown ID="LeftPull"><ButtonData>`, with `PDImage`/`PDAlpha` in its ShowOnMouseOver.
The control exists in the source; the client built the PullDown display button with instance
construction, which kept every ID under `ButtonData` out of the owner's `Controls`. InfoCorner.lua:61-63
(`OnOpenInfoCorner`, reached from its GameplaySetActivePlayer listener) indexes them directly.
Fix (composite.cpp): IDs under ButtonData are registered in the owner's controls, as the ScrollPanel
chrome already was. Data unchanged.

## Q2. Why EUI's production selection list is empty (C5k Q7)

Traced on dev01/dev02 (cl16) through the per-call execution journal. The list is built only by
`UpdateCityProductionQueueNow` (CityView.lua:1341, list at 1546-1717), called only from
`UpdateCityViewNow` (2383). Its trigger is the client's normal frame update: CityView requests
`ContextPtr:SetUpdate(UpdateStuffNow)` at load (`UpdateOptionsAndCityView`, 2724); the request is
retained while the context is hidden and runs on the first tick after InGame.lua:366 (Community Patch override) shows CityView on
`SerialEventEnterCityScreen`. No synthetic refresh and no `ui.updateCityScreen` mapping is needed.
`UpdateCityViewNow` runs inside the returned choice window and stopped twice:

1. **CityView.lua:2376 `CityTaskButton:SetText(nil)`** (own, non-capturable city: no task label) —
   our `Control.SetText` required a string (`bad argument #1 to 'SetText' (string expected, got nil)`).
   C4-HANDLES-17: SetText converts a missing/nil string to empty. Fixed (lua_host.cpp). (The
   right-hand building list was already drawn before this stop, as in C5k's frame.)
2. **CityView.lua:2382 `UpdateWorkingHexesNow` → 1823 `HexToWorld(hexPos)`** for Rome's first owned
   plot: `MEASURE-C6H-HEIGHT: loaded composed raster unavailable` (client world provider, c6_world.cpp).
   `UpdateCityViewNow` aborts one line before `UpdateCityProductionQueueNow`, so
   BuildingButtonStack/UnitButtonStack stay empty and the Library button (voids 1, 47) does not exist.

The second stop is **not an engine refusal** (no native in the chain is refused; CL15's probe already
measured the whole refresh at 783 natives / 0 refused with an inert HexToWorld). It is the client's
renderer/world gap: C6-WORLD-05 requires the real composed terrain raster, and c6h-unresolved.md
(MEASURE-C6H-HEIGHT) forbids clearing it with flat 12, zero, a hill constant or an approximation.
No mode of the client supplies `world_terrain` (it is UNKNOWN in M2/M3 and SV alike). The same gap is
already known for CityBannerManager (manifest 7) and CameraView. **Needed (analyst/measurement, not
CL17):** MEASURE-C6H-HEIGHT — the loaded composed height raster (or its seven recorded HexToWorld
tuples plus the piece selection/blend that reproduces them), then the client's world provider can
answer CityView.lua:1823 and the list builds through the unchanged code. Production click, Library,
`production_push 1 4 BUILDING_LIBRARY`, the three fortifies, End Turn and H130: NOT RUN.

## Q3. Choice-window Map reads refused (for CL17, off the M3 path)

During the same city entry `Events.RequestYieldDisplay` (CityView.lua:1808) reaches VP's
YieldIconManager listener (YieldIconManager.lua:581), which refuses inside the returned mandatory choice:
- YieldIconManager.lua:523 `Map.GetPlot(x, y)` (city check), and
- YieldIconManager.lua:552 `Map.PlotXYWithRangeCheck(gx, gy, dx, dy, radius)` (AREA display);
  text: "CL8 operation refused during a mandatory human choice".
Both are reads. They do not stop CityView, but the yield overlay of the original city screen depends
on them. Also still refused, as CL15/CL16 documented: CityView.lua:2731 `Network.SendUpdateCityCitizens`
(the client has no Network command provider for it; a gameplay command, not a read).

## Q4. TopPanel at R129 — still Turn 128

Re-measured on cl16 (dev02 R129 and CityView frames): "Turn: 128 800 BC". No TopPanel call is refused;
its frame update (TopPanel.lua:3142) completes 49 times but refreshes only when `UI.IsPopupUp()`
changes or `g_requestTopPanelUpdate` is set, and that flag is set only by `SerialEventGameDataDirty`,
`TurnTimerDirty`, `CityInfoDirty`, `ImprovementCreated`, `GameOptionsChanged` or a player change.
At the T129 boundary the engine queues `ui.setDirty(e, true)` for bits 0, 2, 4, 6, 11–14, 18, 19 and
`engine.GameplayTurnChanged 129` / `PublishNewGameTurn 129`; the client delivers none of them as Lua
events because the dirty-bit → event mapping, true/false handling and flush window are UNKNOWN
(C5-DIRTY-05, MEASURE-C5-Q08; m3-turn-contract forbids a generic rename or an invented GameDataDirty).
**Needed:** Q08's mapping (analyst/engine contract). CityView opening does not change
`UI.IsPopupUp()` (CL6 popup counter), so it does not refresh TopPanel either.

## Q5. H08 (C4u)

Not attempted: the remaining stop is a client renderer measurement, not an engine block (brief slice 5
condition not met); no glyph change, P2 kept.
