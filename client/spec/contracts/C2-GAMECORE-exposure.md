# C2-GAMECORE-exposure — ordinary FrontEnd without a loaded game

ANALYST contract, C2c. This is the cold ordinary DX11 FrontEnd profile, not
an in-game menu or a menu reached after returning from a game. Source aliases
are defined in `c2c-provenance.md`. BINARY identifies an area, never a private
artifact. No original engine was executed.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-GAMECORE-exposure-01 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:25-39,519-573` | EUI first captures DB.Query, Game, GameDefines, GameInfo and PreGame. The two Map members are captured only inside `if Game and PreGame`. These are member lookups, not calls with plot coordinates. ResetCache later selects GameInfo.Yields/Units when Game is truthy and DB.Query otherwise. An empty Game table changes this branch. |
| C2-GAMECORE-exposure-02 | BINARY | UI-EXPOSURE-CONTEXT-GATE; UI-EXPOSURE-FRONTEND-STATE | Native context initialization registers PreGame and the database providers independently of the application-state gate. The gamecore environment is merged only in the GameView, LoadGame and LeaderHead states. The ordinary state that loads Assets/UI/FrontEnd/FrontEnd is a different state. Its new context does not acquire Game, Map, Players or Teams from that merge: the globals are nil/absent. This is an exposure result, not four callable providers returning nil. |
| C2-GAMECORE-exposure-03 | CORPUS | `vp-src:CvGameCoreDLL_Expansion2/Lua/CvLuaSupport.cpp:50-83`; `vp-src:CvGameCoreDLL_Expansion2/CvDllScriptSystemUtility.cpp:62-64` | The gamecore registers Game, Map, Players and Teams when RegisterScriptLibraries is invoked. Their implementations belong to the DLL and the M3 host. CvLuaGameInfo's registration of GameInfoActions/GameInfoTypes is separate from the EXE's database-backed GameInfo table. Do not move these gameplay implementations into the M1 menu provider to satisfy a lookup caused by an incorrect truthy Game global. |
| C2-GAMECORE-exposure-04 | BINARY | UI-EXPOSURE-DATABASE; UI-EXPOSURE-PREGAME | DB, GameInfo and GameDefines are EXE-installed bindings to the native database library; they are available before a game exists. PreGame is also EXE-installed, with operations forwarded to the pre-game interface of the DLL. Availability of PreGame therefore does not imply availability of Game. See C2-PREGAME-menu and C2-DB. |
| C2-GAMECORE-exposure-05 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:34-39,526-548` | In this profile EUI must skip the Map.GetPlot/Map.GetPlotXY/UI.GetScratchDeal capture block, execute the Yields and Units DB iterators, and still execute the PreGame civilization/color loop. It requires a real read-only database view and coherent pre-game slots. Skipping all of ResetCache or omitting PreGame would change Lua behavior. |
| C2-GAMECORE-exposure-06 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:352-457,470-489,519-573` | EUI.GameInfoCache is Lua-owned. Its lazy metatable inspects PRAGMA table_info, queries rows, builds ID/Type indexes and performs its own filter/cache work. Let the unchanged library construct it using C2-DB primitives. Do not install an EXE provider named EUI.GameInfoCache or supply fabricated yield/unit records. |
| C2-GAMECORE-exposure-07 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:540-554` | The player-color loop is inclusive, 0 through GameDefines.MAX_CIV_PLAYERS. For each slot it queries GetCivilization and GetCivilizationColor; missing civilization rows use the Lua empty-table/default-color fallback. It resolves PlayerColors and Colors through GameInfo and swaps primary/secondary for CIVILIZATION_MINOR. Preserve -1 selections and missing-row nil values. The inclusive bound is the corpus's behavior, not a recommendation to allocate one fewer slot. |
| C2-GAMECORE-exposure-08 | CORPUS | `vp-src:CvGameCoreDLL_Expansion2/Lua/CvLuaMap.cpp:215-229,245-267` | When a gamecore environment exists at M3, GetPlot consumes x,y and returns one plot for a valid pointer, but zero Lua results for a null pointer. GetPlotXY has its own overload/null-push path. Neither fact authorizes calling an uninitialized game map in M1. In the menu profile the member expression Map.GetPlot itself cannot be evaluated without first guarding Map. |
| C2-GAMECORE-exposure-09 | BINARY | UI-DB-DEFINES | GameDefines lazily queries Defines.Value by Name and caches successful results. A missing name returns one nil. It is neither a universal zero provider nor a source of compiled DLL constants that are absent from the selected database. |
| C2-GAMECORE-exposure-10 | DATA | `user:cache/Civ5CoreDatabase.db`, Defines/Worlds/Civilizations; `user:cache/Civ5DebugDatabase.db`, same tables | The base Core snapshot has no MAX_CIV_PLAYERS or MAX_MAJOR_CIVS rows. The Debug snapshot has MAX_CIV_PLAYERS=63, MAX_MAJOR_CIVS=43, MAX_PLAYERS=64 and MAXIMUM_ACQUIRE_PLOT_DISTANCE=5. Both have CIVILIZATION_ROME ID 14. The Debug snapshot is a last-game modded data input, not proof of the active FrontEnd database. Snapshot profiles must identify their file/hash and compatible slot bounds. |
| C2-GAMECORE-exposure-11 | CORPUS | `game-ui:FrontEnd/GameSetup/SetCivNames.lua:185-252,305`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:526-554` | With a nil Game global, the three eager SetCivNames contexts still read PreGame slot 0 and native GameInfo.Civilizations, Civilization_Leaders and Leaders. These consumers do not need Players or Teams. In the scanned eager sources there is no direct Game.* / Players.* / Teams.* member access before RestoreUI; their later gameplay use is outside this frontier. |
| C2-GAMECORE-exposure-12 | UNKNOWN | MEASURE-C2C-EXPOSURE | A cold native context trace must confirm nil/type observations and the selected database after actual DLC activation, plus whether any replacement Lua injects globals before EUI runs. Returning from a game, hotload, positive invitation and dedicated-server routes are not generalized from the cold state gate. Record these as separate profiles. |
| C2-GAMECORE-exposure-13 | UNKNOWN | MEASURE-C2C-DATABASE-PROFILE | Neither persisted cache file proves the owner's live FrontEnd connection contents or DLL-added Defines. Capture table/schema identities, relevant rows/constants, active DLC/mod profile and slot limits without writing to the live database. Until then a run against the explicitly selected Debug snapshot is a declared fixture run, not owner-menu parity. |

## Member and ownership ledger

These are the members mentioned by the scanned closure, including functions
defined for later screen interaction. Presence of a source reference does not
mean its function body executed during hidden construction.

| Surface | Members/data used by the menu closure | Cold FrontEnd result / supplier | Rules |
|---|---|---|---|
| Game | Truth test only; no direct Game.* call in this closure | nil; gameplay namespace DLL/M3 | 01–03, 11 |
| Map | GetPlot, GetPlotXY captured by EUI only under Game and PreGame | namespace nil; guarded block skipped; DLL/M3 | 01–03, 08 |
| Players, Teams | No unguarded member calls in the eager closure | namespaces nil; DLL/M3 | 02–03, 11 |
| DB | Query; CreateQuery in PopulateUniques/SelectCivilization | EXE + database library, callable without game | 04–06; C2-DB |
| GameInfo | Yields, Units, Civilizations, Civilization_Leaders, Leaders, PlayerColors, Colors, IconTextureAtlases; setup also Worlds, GameSpeeds, HandicapInfos, Eras, MapScripts, Map_Folders, Map_Sizes, Maps, Victories, Traits, Leader_Traits | EXE + database library; existing table proxy, absent table nil, missing row nil | 04–07; C2-DB |
| GameDefines | MAX_CIV_PLAYERS eager; MAX_MAJOR_CIVS setup; MAXIMUM_ACQUIRE_PLOT_DISTANCE in a defined EUI helper | EXE lazy database lookup; profile-dependent values | 07, 09–10 |
| PreGame | Slot selection/naming/colors and settings | EXE Lua binding; DLL state model available before game; M1 explicit adapter, M3 real interface | 04, 07, 11; C2-PREGAME-menu |

The 20 C3b Map.GetPlot diagnostics are repeated failures of one guarded
library include under C3b's declared exposure. They are not evidence of 20
native plot requests, and do not justify a Map.GetPlot stub. Regenerate the
include trace after repairing the environment; later errors remain visible.


## C2d review — three C3c color-vector failures

Earlier rules and all expected values are preserved.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-GAMECORE-exposure-14 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:2,333-345,540-556`; native-global exposure in C2-ENV-11 | Reviewed missing-civilization-color-fallback, rome-default-colors and minor-colors-swap against unchanged EUI and the native InStrategicView exposure. The component expectations are correct for the Civ5 cold menu. Keep white/black fallback, Rome's data colors and the minor primary/secondary swap. EUI selects its component-table Color branch because the global function exists; a packed numeric result exposes the missing environment provider. No expected-value correction is warranted. This is exe environment plus Lua/data behavior, not newly exposed M3 gamecore. |

## C2f addendum — C3e-01 precision, 10 October 2026

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-GAMECORE-exposure-15 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:333-345,540-556`; C2-DB-15/16 | C2-GAMECORE-exposure-14 remains valid: Rome primary components are 0.941,0.78,0,1 and secondary 0.275,0,0.463,1; the minor-color swap retains 0.9 components. Execute unchanged EUI over the double-valued database rows. Color construction does not justify narrowing components to float32. Existing fallback/Rome/minor input and expected objects remain unchanged. |
| C2-GAMECORE-exposure-16 | BINARY | UI-C2F-GAMEINFO-ROW; UI-C2F-DB-REAL | The numerical supplier for these colors is the EXE-installed DB/GameInfo bridge, including its native database library. Fixing it does not expose Game, Map, Players or Teams in cold FrontEnd and does not require executing gamecore. The later renderer may have its own pixel representation; that cannot change the Lua provider's numeric result. |
