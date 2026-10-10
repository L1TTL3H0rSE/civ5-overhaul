# C2-PREGAME-menu — pre-game state before RestoreUI

C2c ANALYST contract. The EXE owns the Lua binding and settings-load policy;
the pre-game state belongs to ICvPreGame in the gamecore DLL. M1 needs an
explicit state adapter for these menu operations. At M3 the real interface
replaces that adapter. Open VP behavior is identified as CORPUS; it is not a
claim that every installed DLL implements the same constants or validation.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-PREGAME-menu-01 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:19-41,259-298`; `game-ui:FrontEnd/GameSetup/SetCivNames.lua:174-252,305`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:540-554` | Hidden construction reads civilization/color/name state before MainMenu's shown handler. On a cold show MainMenu calls ActivateDLC, LoadPreGameSettings, restores the cursor, then explicitly posts SystemUpdateUI(6,"MainMenu"). RestoreUI is not a return value of LoadPreGameSettings. The ordinary no-invitation/non-dedicated profile reaches its handler without launching a game. |
| C2-PREGAME-menu-02 | BINARY | UI-PREGAME-BOOTSTRAP; UI-PREGAME-LOAD | The native ordinary FrontEnd state loads pre-game settings before loading Assets/UI/FrontEnd/FrontEnd. The Lua LoadPreGameSettings binding invokes the same application settings loader and returns zero values. C3c must supply coherent initial state before eager contexts, then perform the shown-handler reload; delaying all state creation until that handler is too late. |
| C2-PREGAME-menu-03 | BINARY | UI-PREGAME-REGISTRATION; UI-PREGAME-BINDINGS | PreGame is registered by the EXE independently of Game/Map exposure. The bounded getter/setter signatures below are dot calls. Getters return one value except the explicitly excluded save-inspection APIs; setters and load/reset operations return zero. Numeric enum/slot results are Lua numbers, flags are booleans, and names/map/password results are strings. Do not collapse zero results, one nil and an empty string. |
| C2-PREGAME-menu-04 | CORPUS | `vp-src:CvGameCoreDLL_Expansion2/CvPreGame.cpp:205-306,705-779,1094-1116,1307-1324,1618-1636,1670-1682` | State has global game type, internet/private flags, map script, random-map/random-size flags, world size, speed, era, minor count, turn limit, scenario/persist flags, quick-combat/movement and named option sets. Each slot has civilization, player color, handicap, team, slot status/claim, four name overrides, nickname and civilization password. Slot identities are zero-based; -1 civilization means random/unselected, not Rome or a missing provider. Bounds come from the chosen DLL/profile, not the number of civilizations in SQL. |
| C2-PREGAME-menu-05 | CORPUS | `vp-src:CvGameCoreDLL_Expansion2/CvPreGame.cpp:1921-2009,2013-2064` | ResetGame and resetPlayer are different operations. The open reset-game defaults include gameStarted=false, empty map/name strings, scenario=false, random flags=false, minor count=-1, active player=-1, standard era/speed from Defines, and cleared options. ResetPlayer clears name/password/nickname overrides, civilization/color=-1, team=slot, status CLOSED, claim UNASSIGNED and ready=false, with profile-defined handicap. Do not infer these reset values from last-game persisted values. The Lua Reset wrapper also handles seeds; its full native policy is rule 19. |
| C2-PREGAME-menu-06 | CORPUS | `vp-src:CvGameCoreDLL_Expansion2/CvPreGame.cpp:2067-2154,3455-3495` | For the ordinary non-network profile ResetSlots uses Worlds.DefaultPlayers. Within the suggested count it preserves TAKEN slots and existing COMPUTER civilization assignments; other slots become COMPUTER/ASSIGNED/random. Computer slots other than 0 receive AI_HANDICAP. Slots beyond the count are reset, with OBSERVER status for remaining major-player slots. SetWorldSize updates only for an existing Worlds row and optionally resets slots. Do not size this model to 20 just because the owner's history has 20 rows. Network/hotseat differences remain explicit profile branches. |
| C2-PREGAME-menu-07 | BINARY | UI-PREGAME-LOAD-INI | The application loader reads config.ini [UserSettings]: LastCiv default -1, LastSpeed 2, LastMapScript Assets\Maps\Continents.lua, LastMapSize 2, LastMapScriptRandom=false, LastMapSizeRandom=false, LastDifficulty 1 and PersistAdvancedSettings=true. A LastCiv is applied to slot 0 only when in range and playable; an invalid LastCiv leaves the prior selection. Out-of-range LastSpeed falls back to 0. LastMapSize at/above the available count falls back to 0. The map path, world size/slot reset, random flags and slot-0 difficulty are applied before advanced settings. Invalid negative world sizes are delegated, not normalized by an invented clamp. |
| C2-PREGAME-menu-08 | BINARY | UI-PREGAME-LOAD-INI; UI-PREGAME-LOAD-ADVANCED | Map-file availability and LastMapScriptRandom are separate inputs. A missing file causes an early random-map/scenario adjustment, but the later LastMapScriptRandom value can overwrite that random flag. Advanced settings can replace the map again. Thus "file missing implies final random=true" is not a valid shortcut. Load finishes by applying current single-player quick-combat/movement options and the version string. It does not make a game, map, Players or Teams exist. |
| C2-PREGAME-menu-09 | DATA | `user:config.ini`, [UserSettings] fields listed here | Owner inputs: LastCiv=14, LastSpeed=1, LastMapSize=5, LastDifficulty=6, both random flags=0, PersistAdvancedSettings=1. LastMapScript names `user:MODS/Gedemon's YnAEMP v25/EuroGiant.Civ5Map`; this file exists. The exact absolute value is recorded in c2c-provenance. These are persisted inputs, not a trace of current Lua results. |
| C2-PREGAME-menu-10 | BINARY | UI-PREGAME-LOAD-ADVANCED | With persistence enabled the loader reads the five AdvancedSettings tables from Civ5UserHistoryDatabase. Base fields include NumCityStates, MapType, MapSize, GameSpeed, StartEra, MaxTurns. NULL MapType/MapSize select random flags; NULL MaxTurns means 0. Non-null size/speed/era types are resolved through current database rows, with unresolved type lookup falling back to index 0. Slot rows supply team, civilization type, four naming overrides and difficulty. NULL civilization means -1. It resets game options, starts with all victories enabled then applies disabled-victory rows, applies named game-option values, resets map options and applies named map-option values. The selected database and retained base state are explicit inputs. |
| C2-PREGAME-menu-11 | DATA | `user:cache/Civ5UserHistoryDatabase.db`, AdvancedSettings / AdvancedSettings_Civilizations / AdvancedSettings_DisabledVictoryTypes / AdvancedSettings_GameOptions / AdvancedSettings_MapOptions | The owner snapshot is SQLite, not an opaque save. Base row: 20 city-states, EuroGiant map path, WORLDSIZE_HUGE, GAMESPEED_EPIC, ERA_ANCIENT, NULL MaxTurns. There are 20 player-slot rows (0–19), empty naming overrides and no disabled-victory rows. Slot 0 is CIVILIZATION_ROME / HANDICAP_IMMORTAL. Full bounded row values are in the DATA table below. No save file or password contents are copied. |
| C2-PREGAME-menu-12 | CORPUS | `vp-src:CvGameCoreDLL_Expansion2/CvPreGame.cpp:2305-2345,2411-2436,2438-2485,2928-2933,2979-3002,3116-3143,3455-3495` | SetCivilization stores a selection and binds its data key; failed binding returns it to -1. Name setters store overrides separately from SQL defaults. Changing MapScript resets map options; setting the identical script does not. Setting a non-network GameType clears the internet flag. Speed EPIC/STANDARD/QUICK selects the corresponding open-corpus timer 1/3/4; setting MARATHON leaves that timer unchanged. SetWorldSize requires a real Worlds row. These are state transitions, not independent constant getter answers. |
| C2-PREGAME-menu-13 | BINARY | UI-PREGAME-STRING-BINDINGS | GetLeaderName, GetCivilizationDescription, GetCivilizationShortDescription and GetCivilizationAdjective return the stored key/override strings through the corresponding ICvPreGame key accessors. They do not synthesize the default SQL name. GetNickName and GetPassword return stored strings; GetPassword is not the OptionsManager SMTP masking getter. Empty overrides return "". The menu performs its own localization and fallback. |
| C2-PREGAME-menu-14 | CORPUS | `game-ui:FrontEnd/GameSetup/SetCivNames.lua:185-252,305` | LoadDefaults reads slot 0 by default. A selected civilization without a GameInfo.Civilizations row is changed to -1. A valid row resolves its leader via Civilization_Leaders and Leaders and localizes default names. Nonempty PreGame overrides replace those defaults. Hotseat alone reads nickname/password. The three contexts execute this same function independently; they share PreGame state and have separate controls. |
| C2-PREGAME-menu-15 | CORPUS | `game-ui:FrontEnd/SinglePlayer.lua:19-92`; `game-dlc:UI_bc1/GameSetup/GameSetupScreen.lua:24-84,388-447` | Entering SinglePlayer later sets private=false and single-player type, resets slots/game/map options, loads persisted settings, then renders civilization/map/size/speed/difficulty. Setup changes mutate that state. These functions are registered/defined during eager load but are not synthetic user interactions before ordinary MainMenu RestoreUI. Preserve them as a subsequent navigation boundary. |
| C2-PREGAME-menu-16 | BINARY | UI-PREGAME-LOAD; UI-PREGAME-LOAD-ADVANCED | The examined EXE settings loader does not directly dispatch Events.SystemUpdateUI or LuaEvents; the Lua caller posts RestoreUI after return. Its direct return arity is zero. This does not prove the absence/order of all callbacks indirectly produced by a selected DLL or database rebuild; rule 17 covers that remaining producer boundary. |
| C2-PREGAME-menu-17 | UNKNOWN | MEASURE-C2C-PREGAME-EVENTS | Record initial FrontEnd entry, ActivateDLC exit, both settings loads, all subscribed Events/LuaEvents, post-return and RestoreUI delivery in a later authorized session. Verify DLL/data-rebuild effects and repeated-load behavior, including stale civilization IDs. Do not manufacture an event called LoadPreGameSettingsComplete or emit RestoreUI from this provider. |
| C2-PREGAME-menu-18 | UNKNOWN | MEASURE-C2C-PREGAME-PROFILE | The exact installed DLL's slot bounds, pre-load defaults and active database after DLC activation need a matching native observation. The open VP state model plus persisted history is a declared computational profile, not proof that the cold unmodded FrontEnd accepts every saved civilization. Record resolved IDs and status/claim fields for all slots; compare base, last-settings and advanced-settings stages. |
| C2-PREGAME-menu-19 | UNKNOWN | MEASURE-C2C-PREGAME-NAVIGATION | Native Reset seed/clock policy, GetFileHeader, ReadActiveSlotCountFromSaveGame, load-file parsing, starting games, network-slot transitions and settings-write timing are beyond the ordinary pre-RestoreUI path. They remain unsupported operations unless separately contracted. A later read-only observation can inspect returned shapes/arity; no save loading or settings writing is authorized by this analyst task. |

## Bounded API signatures

The table is part of rule 03 (BINARY UI-PREGAME-BINDINGS); state meanings are
rules 04–15. All scalar getters below return exactly one value. The scope
ledger distinguishes reachable initialization from later callback bodies.

| Members | Arguments → result | Phase |
|---|---|---|
| GetCivilization, GetCivilizationColor | slot → number | EUI/SetCivNames eager |
| GetLeaderName, GetCivilizationDescription, GetCivilizationShortDescription, GetCivilizationAdjective | slot → string | SetCivNames eager; setup later |
| IsHotSeatGame | none → boolean | SetCivNames eager guard |
| GetNickName, GetPassword | slot → string | guarded hotseat LoadDefaults |
| LoadPreGameSettings | none → zero results | initial native bootstrap and MainMenu show; SinglePlayer later |
| SetCivilization | slot, civilization → zero results | eager invalid-row repair; setup callbacks |
| GetGameSpeed, GetWorldSize | none → number | SinglePlayer/setup rendering later |
| GetHandicap, GetSlotStatus | slot → number | setup rendering later |
| GetMapScript | none → string | setup rendering later |
| GetLoadWBScenario, GetQuickCombat, GetQuickMovement, IsInternetGame, IsMultiplayerGame, IsRandomMapScript, IsRandomWorldSize | none → boolean | guarded/later screens |
| SetCivilizationAdjective, SetCivilizationDescription, SetCivilizationShortDescription, SetLeaderName, SetNickName, SetPassword | slot, string → zero results | later edit callbacks |
| SetHandicap, SetSlotStatus | slot, number → zero results | later setup callbacks |
| SetEra, SetGameSpeed, SetGameType, SetMaxTurns, SetNumMinorCivs | number → zero results | later setup callbacks |
| SetWorldSize | number → zero results (binding requests slot reset) | later setup callbacks |
| SetMapScript, SetLoadFileName | string → zero results | later setup/load; file parsing rule 19 |
| SetInternetGame, SetLoadWBScenario, SetOverrideScenarioHandicap, SetPersistSettings, SetPrivateGame, SetRandomMapScript, SetRandomWorldSize | boolean → zero results | later setup callbacks |
| SetVictory | victory ID, boolean → zero results | later map setup |
| SetGameOption | option-name string, boolean/integer value → zero results | later setup; named option policy/profile required |
| Reset, ResetGameOptions, ResetMapOptions, ResetSlots | none → zero results | later navigation; Reset seed effects unresolved |
| GetFileHeader, ReadActiveSlotCountFromSaveGame | not specified by this pass | later LoadMenu save inspection, rule 19 |

GetCivilization/SetCivilization use the native Lua integer conversion path;
other typed arguments use their checked conversion where bound. Vectors use
well-typed finite values. Invalid native indices/pointers are not a safety
specification; retain bounds validation in the own client.

## Owner persisted profile (DATA, rules 09 and 11)

`LastMapScript` and AdvancedSettings.MapType contain an absolute path. Its
exact value and source identity are recorded in c2c-provenance. Resolve it as
data only; this contract does not load the map or start an engine.

| Slot IDs | Civilization types in slot order | Difficulty |
|---|---|---|
| 0 | CIVILIZATION_ROME | HANDICAP_IMMORTAL |
| 1–11 | CIVILIZATION_OTTOMAN, CIVILIZATION_GREECE, CIVILIZATION_MOROCCO, CIVILIZATION_GERMANY, CIVILIZATION_RUSSIA, CIVILIZATION_PORTUGAL, CIVILIZATION_AUSTRIA, CIVILIZATION_NETHERLANDS, CIVILIZATION_FRANCE, CIVILIZATION_HUNS, CIVILIZATION_ENGLAND | HANDICAP_AI_DEFAULT |
| 12–19 | CIVILIZATION_DENMARK, CIVILIZATION_POLAND, CIVILIZATION_SPAIN, CIVILIZATION_EGYPT, CIVILIZATION_VENICE, CIVILIZATION_CELTS, CIVILIZATION_CARTHAGE, CIVILIZATION_SWEDEN | HANDICAP_CHIEFTAIN |

TeamId equals slot ID; all LeaderName/CivilizationDescription/
CivilizationShortDescription/CivilizationAdjective overrides are empty.
Disabled victories: no rows.

AdvancedSettings_GameOptions has value 1 for GAMEOPTION_QUICK_COMBAT,
GAMEOPTION_QUICK_MOVEMENT, GAMEOPTION_NO_CITY_RAZING, GAMEOPTION_NO_GOODY_HUTS,
GAMEOPTION_BAD_EVENTS, GAMEOPTION_CIV_SPECIFIC_EVENTS, GAMEOPTION_GOOD_EVENTS,
GAMEOPTION_NEUTRAL_EVENTS and GAMEOPTION_TRADE_EVENTS; GAMEOPTION_RAGING_BARBARIANS
is 0. Map-option string names and values are `1:1, 2:1, 4:2, 8:4, 3:1, 6:0,
9:0, 10:1`. They are named state inputs, not array positions.

No rule requests a write to My Games. Persistence location/format is an input
contract here; commit/save behavior is a separate boundary.
