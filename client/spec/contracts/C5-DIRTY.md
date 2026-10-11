# C5-DIRTY — source coalescing and refresh boundaries

ANALYST C5a; computational family. Additive to C2/C4; reuse their framework and M2 load contract.
Evidence aliases CP/EUI/vp and all source hashes are defined in `../c5a-provenance.md`.
CL3 references denote committed open source at the stated provisional commit, not original executable behavior.
BINARY rules are behavioral statements for the named area only; no native schedule is inferred.
UNKNOWN rows require the named Astra/engine measurement proposal in `../c5a-unresolved.md`.
Vectors are synthetic contract expectations; schema validation does not execute Lua, client or core.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C5-DIRTY-01 | CORPUS | EUI TopPanel.lua:3105-3107,3141-3178,3202-3208,415 | GameDataDirty, TurnTimerDirty, CityInfoDirty and ImprovementCreated call the same UpdateTopPanel setter. Repeated calls set one request boolean. The next scheduled update refreshes now when popup state differs, otherwise when the request flag is true; the full refresh clears the flag. This is Lua coalescing, not evidence of native setDirty coalescing. |
| C5-DIRTY-02 | CORPUS | EUI UnitPanel.lua:1988-1999,2116-2141 | UpdateDisplay installs its update callback only when not already requested. UpdateUnits sets a unit flag; UpdateCities sets city=true. UpdateSpecificCity ignores another player, retains the same requested city ID, and promotes differing city requests to all cities. The callback clears request/ClearUpdate before doing the work, allowing a later request to schedule again. |
| C5-DIRTY-03 | CORPUS | EUI NotificationPanel.lua:1652-1661 | Civ-list refresh when shown runs immediately in leader mode; outside leader mode one pending flag schedules one callback. Source visibility and mode guards remain, independent of native dirty batching. |
| C5-DIRTY-04 | CORPUS | CP ActionInfoPanel.lua:637-666; EUI CityView.lua:1088-1095 | ActionInfoPanel handles each delivered EndTurnDirty directly and also calls it once during initialization. CityView emits Lua-origin SpecificCityInfoDirty for banner and production after its push-order call. Do not globally debounce these source emissions or manufacture an engine echo of them. |
| C5-DIRTY-05 | UNKNOWN | MEASURE-C5-Q08 | Map ui.setDirty(e,b), UpdateEndTurn, selection/city callbacks and engine Gameplay callbacks to original delivered event names, payload and multiplicity. Measure true/false transitions, repeated dirties in one native frame, distinct frames, modal open and nested source emissions. Native mapping/coalescing time remains UNKNOWN; retain every raw CL3 record. |
