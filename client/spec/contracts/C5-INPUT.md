# C5-INPUT — action buttons, hotkeys and input ownership

ANALYST C5a; provider family. Additive to C2/C4; reuse their framework and M2 load contract.
Evidence aliases CP/EUI/vp and all source hashes are defined in `../c5a-provenance.md`.
CL3 references denote committed open source at the stated provisional commit, not original executable behavior.
BINARY rules are behavioral statements for the named area only; no native schedule is inferred.
UNKNOWN rows require the named Astra/engine measurement proposal in `../c5a-unresolved.md`.
Vectors are synthetic contract expectations; schema validation does not execute Lua, client or core.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C5-INPUT-01 | CORPUS | EUI UnitPanel.lua:1003-1015 | OnUnitActionClicked resolves GameInfoActions[actionID] and requires an active turn player before Game.HandleAction(actionID). Preserve promotion sound and the original source path; do not send a command merely because a visible button was clicked. |
| C5-INPUT-02 | CORPUS | EUI UnitPanel.lua:1041-1069,1113-1124; vp/Lua/CvLuaGameInfo.cpp:35-94 | Enumerate the DLL zero-based GameInfoActions table, not database row IDs. Visibility preflight uses Game.CanHandleAction(id,plot,true); execution enablement uses false. An action failing execution preflight has alpha 0.6 and disabled=true; success has alpha 1.0 and disabled=false. Buttons store the actual action.ID in Void1. |
| C5-INPUT-03 | CORPUS | vp/CvGame.cpp:3178-3252,3257-3438; vp/Lua/CvLuaGame.cpp:545-549 | Game.CanHandleAction/HandleAction are DLL bindings and consult core-facing selection, unit/mission/command/control/interface predicates. ConfirmCommand routes a confirmation popup; build/found may require rebuild/artifact confirmation before a mutation. The client cannot infer permission from Visible or hotkey alone. |
| C5-INPUT-04 | CORPUS | vp/Lua/CvLuaGameInfo.cpp:35-94; vp/CvGame.cpp:3543-3550; CP InGame.lua InputHandler; CP/VP WorldView.lua InputHandler | Loaded action records carry primary/alternate hotkey, priorities and modifier flags. Reuse C2-INPUT context/modal/focus machinery; DLL CanDoControl for End Turn additionally requires canEndTurn and no focused UI. Do not hard-code F as fortify: sleep/wake/garrison share candidates and context/predicates determine availability. |
| C5-INPUT-05 | DATA | Civ5DebugDatabase.db cold snapshot; CP Database Changes/Misc/MissionsChanges.sql:1-7; CP CoreNewMissions.xml:4-17 | Cold database examples include Skip Space, Fortify/Sleep/Wake F, Alert A, Delete Delete, with competing actions and modifier fields. These are discovery seeds, not the loaded owner action registry. CP changes disabled-help and adds SEALIFT; runtime zero-based IDs and offers must come from the loaded DLL/database. |
| C5-INPUT-06 | UNKNOWN | MEASURE-C5-Q04 | Measure active modal/context, exact keydown/up/repeat/consumption, modifiers, action lookup winner, auto-cycle option and CP-versus-VP WorldView resolution. Static candidate hotkeys do not establish native priority/tie/repeat behavior. Capture focus loss and held key across the AI turn. |
