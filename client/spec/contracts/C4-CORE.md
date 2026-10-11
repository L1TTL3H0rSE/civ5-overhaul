# C4-CORE — ownership and loaded-game object bridge

ANALYST C4a; provider boundary family. These rules contract exposure and
ownership, not replacement implementations of gamecore Lua methods.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-CORE-01 | CORPUS | vp-src CvGameCoreDLL_Expansion2/Lua/CvLuaSupport.cpp:50-83; CvLuaGameInfo.cpp:27-31 | RegisterScriptData installs enums, GameInfoActions/GameInfoTypes, Fractal, Map, Game, Players and Teams, compatibility Player/Team types and LuaTypes entries. GameInfoActions/GameInfoTypes are distinct from the EXE database-backed GameInfo table. Expose the loaded core's environment for in-game contexts under the existing C2 game-state gate. Do not extrapolate the cold-menu nil globals into M2. |
| C4-CORE-02 | CORPUS | CvDllScriptSystemUtility.cpp:62-64; C2-GAMECORE-exposure-02/03 | RegisterScriptLibraries forwards to the core's Lua registration. The EXE-side context bridge and in-process core must share compatible Lua state/ABI/lifetime. CL2 supplies this boundary; a second client-authored Game/Players implementation is outside scope. |
| C4-CORE-03 | CORPUS | CvDllScriptSystemUtility.cpp:67-78,87-99,107-119,127-139 | PushCvCityInstance, PushCvDealInstance, PushCvPlotInstance and PushCvUnitInstance expose the core object when their input object is present, otherwise push one nil. Preserve object type and core ownership; do not replace absence with an empty table. These rules assume a valid Lua state. |
| C4-CORE-04 | CORPUS | CvLuaSupport.cpp InitLuaFramework; CP VPUI_core.lua:197-198; EUI_utilities.lua:7-15 | VP's Lua bootstrap and shared EUI/VPUI contexts are source-owned behavior. The missing VPUI_loader route has a source error-handling path; shared values can be partially created before later failure. Do not report bootstrap success solely because a table exists. |
| C4-CORE-05 | CORPUS | CvDllPlayer.cpp:436-438; CvNotifications.cpp:151-197,454-471 | Notification rebroadcast/update and core→engine AddNotification are part of the required two-way boundary. Read-only Lua getters alone do not populate all HUD events. Preserve core scheduling rather than manufacturing notifications from a client-side shadow list. |
| C4-CORE-06 | CORPUS | m2-gamecore-calls.json; CvLua*.cpp/.h identities in m2-callsite-sources.json | The ledger associates each lexically resolved binding/member with its public registration and UI callsite. Game/Map and Player/Team/Plot/City/Unit/Deal/etc. methods belong to CL2. DB/GameInfo/GameDefines and UI/Options are not transferred to the core merely because their consumers also use Players. |
| C4-CORE-07 | DATA | repo/stand/evidence/cl1-entries-cpp.json and cl1-surface.json | Keep all 340 historical client-only C++ entries and their measured counts. Their set difference and load-plus-AI interval do not prove 340 HUD requirements; shared/headless-seen calls may also be necessary. Per-screen ownership stays UNKNOWN unless independently established. |
| C4-CORE-08 | UNKNOWN | MEASURE-C4A-CORE | Determine the exact executed load/first-frame binding set, runtime receiver identity, failed lookups, callback attribution and compile-time feature exposure. The 4,464 receiver-gap sites include possible control/Lua false positives, not a list of missing core implementations. |
| C4-CORE-09 | UNKNOWN | MEASURE-C4A-CORE; CL2 handoff | Validate the actual in-process x64 build's environment registration, wrapper lifetime, event callbacks and userdata pushes against the declared source/data/save profile. CL1 x86 evidence and public registration names do not establish x64 ABI or execution parity. No engine was run in C4a. |


## C4c addendum

C4-PROVIDERS and C4-ENV specify only EXE-visible query/guard semantics. C4d depends on CL4-SCRATCH-DEAL, CL4-SELECTION, CL4-MINIMAP, CL4-NOTIFICATIONS and CL4-LUA-FRAMEWORK as named in c4d-handoff.md. These labels are requirements, not a newly invented core ABI. RegisterScriptData does not substitute for InitLuaFramework, and historical failures are not emissions to replay.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4e addendum

C4-PROFILE-04–07 require InitLuaFramework on the same Lua runtime and preserve the created source-absent support context. C4-SESSION names CL4-PREGAME, SESSION-REMOTE-WAIT and R12-RESEARCH-TUPLE integration gaps. C4-CALLBACKS preserves real notification producers and C6 map/world ownership; no substitute core state is introduced.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
