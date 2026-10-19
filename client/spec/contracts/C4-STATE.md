# C4-STATE — EXE-owned loaded-game UI queries

ANALYST C4a; provider family. Game logic stays in the in-process core.
The test inputs name explicit underlying state; they do not assert that the
owner's first frame already had that state. CORPUS aliases/hashes are in
`../c4a-provenance.md` and the callsite source manifest.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-STATE-01 | BINARY | UI-C4A-SELECTION | UI.GetHeadSelectedUnit returns exactly one Lua result: nil if there is no selected unit or it is delayed-death; otherwise the unit is pushed through the DLL script-system utility. No selected unit is not a fabricated Unit with ID -1. |
| C4-STATE-02 | BINARY | UI-C4A-SELECTION | UI.GetSelectedUnitID returns one integer, selected-unit ID when a selection object exists and -1 when it does not. Its examined path does not apply the delayed-death filter used by GetHeadSelectedUnit. Do not make the two queries aliases with identical filtering. |
| C4-STATE-03 | BINARY | UI-C4A-SELECTION; CORPUS CvDllScriptSystemUtility.cpp:67-78 | UI.GetHeadSelectedCity obtains the current selected-city interface and invokes the DLL's city-push bridge, returning one result. The public bridge pushes nil for a null city and the real city binding otherwise. |
| C4-STATE-04 | BINARY | UI-C4A-SCRATCH-DEAL; CORPUS CvDllScriptSystemUtility.cpp:87-99 | UI.GetScratchDeal returns one core-pushed deal value through the DLL utility. The null route produces nil. The Deal methods used by EUI remain gamecore methods; do not implement a client-owned trade model. |
| C4-STATE-05 | BINARY | UI-C4A-VIEW | InStrategicView takes zero arguments and returns one boolean: false without a game view; otherwise true exactly for render mode 2. With an invalid argument count it diagnoses and returns zero results. GetGameViewRenderType takes zero arguments and returns the current view mode, or integer 0 without a view; invalid arity also returns zero results. |
| C4-STATE-06 | BINARY | UI-C4A-GAME-STATE | UI.IsLoadedGame forwards its native loaded-game flag as one boolean. UI.GetCurrentGameState returns one native application-state integer, or -1 if there is no current application state. This is not Game.GetGameState from the DLL and must not use that enum by name similarity. |
| C4-STATE-07 | BINARY | UI-C4A-INTERFACE-MODE; UI-C4A-CITY-SCREEN | UI.GetInterfaceMode returns one integer from the native interface-mode query. UI.IsCityScreenUp returns one boolean from native city-screen state. Do not derive either solely from whether a Unit or City object exists. The exact loaded values remain profile inputs. |
| C4-STATE-08 | BINARY | UI-C4A-CORE-BUSY; C6O-BUSY-01/02 (../c6o-ui-scheduling.md) | Global IsGameCoreBusy takes no arguments; invalid arity diagnoses and returns zero results. Outside the designated UI thread or without its provider it returns one false. Otherwise the native predicate requires asynchronous updates enabled and a positive signed counter in the selected backend; the worker backend also requires a worker. C6o identifies the predicate and two idle reads, not its value in every AI callback or returned-choice window. Do not substitute an always-false provider or infer phase values from Lua guards alone. |
| C4-STATE-09 | BINARY | UI-C4A-UNIT-ICONS | On the numeric unit-type route, GetUnitPortraitIcon returns two values: portrait index then atlas name. With no owner override selected it looks up Units.IconAtlas/PortraitIndex by ID. GetUnitFlagIcon analogously uses UnitFlagAtlas/UnitFlagIconOffset. No valid ID/row yields -1 and an empty string, not nil/zero results. Owner-specific overrides and userdata inputs are separate routes. |
| C4-STATE-10 | CORPUS | EUI UnitPanel.lua:2001-2050,2436 | The no-selection display path hides the selected-unit Panel/Actions, with city-selection handling separate; the context's city/unit ribbons may still draw. An empty entire bottom/side UI is not the contractual meaning of no selected unit. |
| C4-STATE-11 | CORPUS | MiniMapPanel.lua:150-163,656-679; TopPanel.lua:3109-3134; EUI option DB identity | Loaded HUD reads map/grid/yield/resource/recommendation, small-UI, help and EUI ribbon/clock settings. Reuse C2-OPTIONS/C2-MOD storage semantics with the selected game profile. Cold-menu defaults are not measured loaded values. Clock=1 and ribbon settings in the snapshot are DATA inputs, not permission to edit owner preferences. |
| C4-STATE-12 | CORPUS | EUI TopPanel.lua:161,1129-1146; NotificationPanel.lua:865-871; EUI_core_library.lua | Deal, active-player, team and database consumers require coherent providers sharing the loaded game. Capturing a provider function value is not the same as calling it; do not initialize fake gameplay globals just to satisfy an alias read. |
| C4-STATE-13 | UNKNOWN | MEASURE-C4A-API; MEASURE-C4A-STATE | Capture loaded return values/arity for remaining UI.*, input modifiers, options, world hooks, notification/deal helpers, icon owner overrides and selection changes reached before first frame. The complete lexical frontier is m2-exe-api-calls.json; it is not completely resolved by these bounded rules. |
| C4-STATE-14 | UNKNOWN | MEASURE-C4A-FRAME | Establish actual no-selection, interface mode, view mode, city-screen/modal state, active player, camera and turn/date at the accepted phase. Do not hardcode the desired acceptance state as proof the native load produces it. |


## C4c addendum

C4-PROVIDERS-05–07 restates the selection/deal wrappers with an explicit pre/post-load boundary: query the real current provider, use core push bridges, preserve one-result nil routes, and do not turn missing bridges or Loaded=false into a fake null deal. C4-PROVIDERS-01–04 adds GetActivatedMods and the two separate PreGame seed reads. Phase values and bridge lifetime remain CL4/measurement dependencies.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4e addendum

C4-SESSION-03/10 retain a real WaitingForRemotePlayers producer; C4-SESSION-11 reads the real stored mouse-over pair. C4-CALLBACKS-06/07 export GridToWorld before capture, with four-result shape and C6-owned loaded conversion. Missing bridges are not valid zero/no-map states.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
