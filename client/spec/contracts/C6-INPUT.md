# C6-INPUT — provider family

ANALYST C6a. World input routing, plot help and command intent. UI framework priority/consumption stays C2/C4. WorldView-specific rules are conditional on the selected CP/VP companion, never an invented hybrid.

Sources and area identities: `../c6a-provenance.md`, `../sv-source-profile.json`.
UNKNOWN proposals: `../c6a-unresolved.md`. Vectors are explicit stimuli and
expected bounded observations, not recorded native outcomes. File hashes in
vector expectations are DATA identities even when a neighboring rule is BINARY.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-INPUT-01 | CORPUS | CP InGame.lua:134-163 | On selection left-button release, if strategic view is active call ProcessStrategicViewMouseClick first. If true, consume without ordinary location selection. Otherwise obtain Map.GetPlot(UI.GetMouseOverHex()) and, if valid, call UI.LocationSelect(plot,ctrl,alt,shift). The existing own-city/best-defender fallback remains in Lua; no plot is not a synthetic tile. |
| C6-INPUT-02 | BINARY | UI-C6-INPUT-QUERY | UI.GetMouseOverHex returns two integers in grid x,y order. MouseOverStrategicViewResource with zero arguments returns false without a view or outside strategic mode, otherwise the native resource hit result. ProcessStrategicViewMouseClick returns the native consumed boolean. The latter two diagnose wrong arity and return zero results. Query coordinates are not already native axial hex values. |
| C6-INPUT-03 | BINARY | UI-C6-CITY-HIT | The examined native city-label rectangle search uses inclusive edges and returns the first matching recorded rectangle; no match/empty list returns false. This is a city-label hit subroutine, not plot-hex hit testing or a complete click action/priority contract. |
| C6-INPUT-04 | CORPUS | EUI PlotHelpManager.lua:1175-1246 | Tooltip thresholds are option1/100 seconds and option2/100 plus the first threshold; reaching equality enables that level. Nonzero mouse delta, CameraViewChanged and StrategicViewStateChanged reset the timer. If MouseOverStrategicViewResource is true, show resource help only for a non-null plot revealed to active team; otherwise use ordinary PlotToolTips. A hidden resource is not raw resource help. |
| C6-INPUT-05 | CORPUS | VP WorldView.lua:459-499; DATA InterfaceModes.Mission | The shared explicit mission left-release handler obtains the hovered plot, checks selected-unit CanDoInterfaceMode, looks up InterfaceModes.Mission and emits PUSH_MISSION with plot x/y, flags 0, alt false, current Shift. It then resets to selection even when no mission was emitted. Later dedicated handlers override AIRSTRIKE/RANGE_ATTACK/etc.; do not use this generic route for them. |
| C6-INPUT-06 | CORPUS | VP WorldView.lua:501-676 | Dedicated range/air/city/embark/disembark handlers keep their core legality and fighting/war predicates. CityBombard emits SelectedCitiesGameNetMessage(DO_TASK,TASK_RANGED_ATTACK,x,y). Embark/Disembark emit their named missions only when allowed, then reset selection. A declaration-of-war popup is not permission to send an attack command. |
| C6-INPUT-07 | CORPUS | VP WorldView.lua:780-1027 | Right release uses selected unit/plot, modifiers, movement-scroll option, path refresh and war checks. Shift queues; Ctrl may append build/alert/religious/trade missions; clicking own plot without Shift can cancel all. Air, garrison and trade-home branches are distinct. Use sv-command-map.json for bounded CL3 mappings; unsupported branches are ABI gaps, not direct mutating-Lua fallbacks. |
| C6-INPUT-08 | CORPUS | CP InGame.lua:1215-1248 | Screen-edge enter/exit emits matching camera start/stop events forward/back/left/right unless a city screen is open. Both enter and exit short-circuit for city screen. This contracts event requests, not pan speed, acceleration, keyboard/wheel mapping or world limits. |
| C6-INPUT-09 | UNKNOWN | MEASURE-C6-PICK; MEASURE-C6-INPUT | Resolve full ProcessStrategicViewMouseClick behavior for city/foreign city/unit/stack/resource/overlay overlap, capture dragging/wheel/keyboard hotkeys and selection precedence, HUD/modal consumption, double-click/touch and right-button scrolling cases. Do not derive the whole dispatcher from a rectangle helper. |
| C6-INPUT-10 | UNKNOWN | MEASURE-C6-SOURCES | Confirm the live WorldView/Lua companions and any native interface-mode handler priority. CP and VP alternatives agree on some routes but differ materially on queued, air, trade and squad behavior. |

## C6e addendum

[C6-PICK](C6-PICK.md) supplies the strategic geometric screen-to-plot
helper, including float32 ties, repeated X images, grid gaps and off-map
rejection. It does not replace C5 ownership, legality or action dispatch.
The actual renderer viewport/window origin and explicit camera are required;
native window-message quantization remains A6-C6E-PICK. Earlier UNKNOWN
rows/vectors remain intact and are narrowed by this new family only.
