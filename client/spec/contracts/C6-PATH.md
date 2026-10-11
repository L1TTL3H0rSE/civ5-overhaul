# C6-PATH — provider family

ANALYST C6a. Core path providers, preview requests and named highlights. Path rows are supplied core results; vectors do not replace the pathfinder or invent terrain movement costs.

Sources and area identities: `../c6a-provenance.md`, `../sv-source-profile.json`.
UNKNOWN proposals: `../c6a-unresolved.md`. Vectors are explicit stimuli and
expected bounded observations, not recorded native outcomes. File hashes in
vector expectations are DATA identities even when a neighboring rule is BINARY.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-PATH-01 | CORPUS | CvLuaUnit.cpp:773-808 | Unit.GeneratePath(plot,maxTurns) calls the real TC_UI core pathfinder without caching, with IGNORE_STACKING_SELF. It returns one 1-based array, including empty array for an empty path. Each row has X,Y,RemainingMovement,Turn,Flags=0,Invisible=!plot.IsVisible(unitTeam),AdjInvisible=plot.IsAdjacentNonvisible(unitTeam). Preserve order and integer values; Flags=0 does not prove hazard-free movement. |
| C6-PATH-02 | CORPUS | CvLuaUnit.cpp:810-850 | GetActivePath returns zero Lua results when LastMissionPlot is absent; otherwise one array obtained from the core with max turns INT_MAX and flags 0. An empty returned path is one empty array, different from zero results. |
| C6-PATH-03 | CORPUS | CvLuaUnit.cpp:850-934 | GetWaypointPath walks queued mission endpoints, appends each core segment in order and updates segment origin; it does not remove duplicate junction nodes in this source. GeneratePathToNextWaypoint returns zero results for a missing destination. Do not assume an absent last mission is a safe new origin without checking the remaining core precondition. |
| C6-PATH-04 | CORPUS | VP WorldView.lua:734-758,1148-1201 | Right-button-down requests movement range and UI.SendPathfinderUpdate after its plot/alternative-action guards. UIPathFinderUpdate selects waypoint-to-mouse preview when Shift is down, selected-unit-to-mouse otherwise. Start/ClearUnitMoveHexRange clear the named path and attack-path styles; AddUnitMoveHexRangeHex selects attack style only when attackMove and the target is a visible enemy unit. |
| C6-PATH-05 | CORPUS | VP WorldView.lua:769-778; CP InGame.lua mode/highlight handlers | ClearAllHighlights clears the empty-name style, pathBorderStyle, attackPathBorderStyle, FireRangeBorder, GroupBorder and ValidFireTargetBorder. Selection/mode changes show/hide their own movement/fire/airlift/embark-related ranges via core predicates and events. Do not clear unrelated mod overlay styles globally or synthesize range from distance alone. |
| C6-PATH-06 | UNKNOWN | MEASURE-C6-PREVIEW; MEASURE-C6-EVENTS | Recover UI.SendPathfinderUpdate scheduling, movement/range event payload conversion, movement-node semantic/turn mapping, path/range geometry/colors and transitions, unreachable/war/embark/queued previews and concealed-blocker effects. CL3 legal candidate omission is not a proven fog-safe preview oracle. |
