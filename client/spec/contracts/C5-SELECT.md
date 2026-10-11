# C5-SELECT — selection bridge and auto-selection

ANALYST C5a; provider family. Additive to C2/C4; reuse their framework and M2 load contract.
Evidence aliases CP/EUI/vp and all source hashes are defined in `../c5a-provenance.md`.
CL3 references denote committed open source at the stated provisional commit, not original executable behavior.
BINARY rules are behavioral statements for the named area only; no native schedule is inferred.
UNKNOWN rows require the named Astra/engine measurement proposal in `../c5a-unresolved.md`.
Vectors are synthetic contract expectations; schema validation does not execute Lua, client or core.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C5-SELECT-01 | CORPUS | EUI UnitPanel.lua:1544; vp/Lua/CvLuaGame.cpp:564-568 | CycleLeft calls Game.CycleUnits(true,true,false); CycleRight calls (true,false,false). The DLL owns cycling, including readiness and cycle order. A sorted legal-command unit list is not a replacement for that order. |
| C5-SELECT-02 | BINARY | UI-C5-SELECTION | UI.SelectUnit decodes argument 1 through the core script utility, argument 2 via Lua boolean conversion, and optional integer arguments 3/4 defaulting to 0 then compared to zero. It forwards the unit and three booleans to the native selection method and returns zero Lua values. This does not resolve all selection side effects. |
| C5-SELECT-03 | BINARY | UI-C5-SELECTION | The examined UI.SetInterfaceMode bridge converts Lua argument 1 to an integer, forwards to the native interface-mode path and returns zero Lua values. Native event scheduling and mode-specific input are separate unresolved behavior. |
| C5-SELECT-04 | CORPUS | CP ActionInfoPanel.lua:71-78,363-398,607-634 | Standby means non-nil, IsReadyToMove, not automated and not delayed death. On blocking change, no active turn player or disabled AutoUnitCycle returns. A selected standby unit stays selected; otherwise choose the first standby unit in Player:Units iteration. SelectUnit requires a unit and plot, performs LookAt then UI.SelectUnit, and optional FX. The camera operation belongs to the map line. |
| C5-SELECT-05 | CORPUS | EUI UnitPanel.lua:1988-2018 | During a requested unit refresh, a changed head-unit ID emits Lua-origin UnitSelectionChanged for the previous unit (zero coordinates,false,false) then new unit (hex coordinates,z=0,true,false). No emission if ID unchanged; nil is ID -1. Native selection callbacks do not justify duplicating this Lua-origin pair. |
| C5-SELECT-06 | CORPUS | vp/CvPlayer.cpp:34050-34059; CL3@b798d5e7ddbf5ac3626627cd7296bf846db732ee:host/host.cpp:UserInterface | Turn activation rebuilds unit-cycle order and requests the cycle counter when nothing is selected, then marks selection-camera dirty before PublishActivePlayerTurnStart. CL3 has its own core-facing selection/canEndTurn state but no public inbound selection/focus/mode/modifier API in the pinned header. Client shadow selection alone cannot make DLL action predicates equivalent. |
| C5-SELECT-07 | UNKNOWN | MEASURE-C5-Q02; MEASURE-C5-Q05 | Measure actual turn-start selection, cycle ordering, native versus UnitPanel-generated selection events, no-unit case, UI.ActivePlayer reset and selected-unit deletion. Extend the CL3 UI-state bridge rather than guessing side effects or synthesizing a fixed first unit. |
