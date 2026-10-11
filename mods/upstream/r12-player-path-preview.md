# Expose native paths using the player's visible information

The ordinary destination and A* stacking checks count invisible neutral combat
units. Publishing those candidate omissions as a player preview can reveal an
otherwise hidden unit. The ordinary pathfinder also knows terrain outside the
player's revealed map.

Add a separate `MOVEFLAG_PLAYER_PREVIEW` and the x64 Lua getter
`Unit:GetPlayerMovePaths()`. Its native multi-target A* query admits only visible
plots, ignores invisible stacking units and ignores danger. Each path supplies
the engine's total turns and per-node coordinates, native turn and remaining
moves. It does not replace or populate the unit's cached mission route.

The flag never goes to `ResponsePushMission`: real MOVE_TO retains flags 0 and
the ordinary engine rules. Actual movement can differ when knowledge or blockers
change. Paths through fog are deliberately absent; this is a bounded preview,
not a promise that every ordinary native route is represented.

Existing callers keep the default stacking checks. Apply the patch only after
the unchanged 17-patch x64 baseline. Paired hidden-unit/unrevealed-terrain controls,
host/core comparisons and their limits are in `stand/evidence/r12-owner-game.json`.
This is local PR text; no upstream message was sent.

The separately measured hidden-city ZOC defect is fixed by the subsequent
`vp_player_path_zoc.patch`; see `r12-player-path-zoc.md`.
