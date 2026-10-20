"""LA1 part 2: CL28's 65 client-side gaps and its 3 ambiguous receivers, annotated by hand.

Every entry is read from the calling Lua (sites in the evidence), VP's public headers (CvDllInterfaces.h,
ICvDLLUserInterface.h) and client/src or host/core as they stand on main f03b30d — never from exe analysis.
kind: уже есть (a provider exists; CL28's literal scan missed it) | клиент (pure client effect) | ядро (a command or
read through an existing core route) | замер (the effect is not derivable here: a stub is not allowed, measure first).
scope: партия (reachable in a single-player long game) | вне партии (FrontEnd, multiplayer lobby, hotseat) |
отладка (DebugMenu, IGE, tutorials).
"""


def g(kind, scope, where, effect, action):
    return dict(kind=kind, scope=scope, where=where, effect=effect, action=action)


PG = 'host/core/lua_bridge_pregame.cpp CL6_PREGAME_READERS'
GAPS = {
    # ---------------------------------------------------------------- blocking windows first (CL28 map)
    'UI.UpdateCityScreen': g('клиент', 'партия', 'CityView (blocking: production) — BuyPlotAnchorButtonClicked, after '
                             'Network.SendCityBuyPlot + SendUpdateCityCitizens',
                             'redraw the city screen with the bought plot (the exe re-sends the city-screen dirty update)',
                             'post Events.SerialEventCityScreenDirty (the m2_bridge.cpp CL18 transport of bit 21, '
                             'CityScreen_DIRTY_BIT) after the core applied the purchase; no core call of its own; confirm the '
                             'redraw in the CityView measurement (row 77)'),
    'UI.OnHumanDemand': g('ядро', 'партия', 'LeaderHeadRoot (blocking: R6 diplomacy) — Demand button',
                          'open the demand trade screen for the AI (exe sets the deal mode; the AI answers via '
                          'ICvDealAI1::DoHumanDemand when the demand is sent)',
                          'switch the leader screen to the demand trade state (client), answer through the existing CL8/CL25 '
                          'leader-window route; measure the leader-state transition (row 78)'),
    'UI.OnHumanOpenedTradeScreen': g('клиент', 'партия', 'LeaderHeadRoot (blocking: R6) — Trade button, after '
                                     'Players[ai]:DoTradeScreenOpened()',
                                     'show the DiploTrade context for that AI (the DLL part is already DoTradeScreenOpened)',
                                     'client leader-screen state: open the trade sub-screen (LeaderHeadRoot → DiploTrade, C5e routes)'),
    'UI.ChangeStartDiploRepeatCount': g('клиент', 'партия', 'LeagueOverview (blocking: Congress) :1043, DiploGlobalRelationships, '
                                        'MPList — before DoBeginDiploWithHuman',
                                        'ICvDLLUserInterface::ChangeStartDiploRepeatCount: increment the UI counter the leader '
                                        'screen reads (UI.GetStartDiploRepeatCount)',
                                        'add iChange to the client field start_diplo_repeat_count (m2_nativeui.cpp stems already '
                                        'read it); no core call'),
    'UI.DoWhatDoesAIWant': g('ядро', 'партия', 'DiploTrade / TradeLogic (blocking leader window) — "What do you want?"',
                             'the AI fills the current deal with what it asks for (ICvDealAI1::DoEqualizeDealWithHuman family)',
                             'core call through the leader-window deal route (cl8/cl25 deal answers); measure on a save with an '
                             'open trade screen; no client stand-in'),
    'UI.DoWhatWillAIGive': g('ядро', 'партия', 'DiploTrade / TradeLogic — "What will you give me?"',
                             'the AI fills its side of the deal (ICvDealAI1::DoEqualizeDealWithHuman family)',
                             'as DoWhatDoesAIWant'),
    'UI.ClearSelectionList': g('ядро', 'партия', 'CityBannerManager:813 (city banner click; also seen in blocking-window '
                               'includes)', 'ICvDLLUserInterface::ClearSelectionList: drop the unit selection',
                               'route to the core selection (lua_bridge_state.cpp:227 already clears it for SelectUnit(-1,-1)); '
                               'client mirror of the selection list'),
    # ---------------------------------------------------------------- the long game, outside the blocking windows
    'UI.AddPopup': g('клиент', 'партия', 'WorldView (BUTTONPOPUP_TEXT on blocked moves), TopPanel:3149, CityStateDiploPopup:855',
                     'queue a native popup of that Type (dispatched to Lua as SerialEventGameMessagePopup)',
                     'client popup queue: deliver the table as Events.SerialEventGameMessagePopup (m2_bridge already handles '
                     'the core-side ui.AddPopup row at :680 — reuse that path for the Lua call)'),
    'UI.CanDoInterfaceMode': g('ядро', 'партия', 'WorldView:373/463 (action buttons → interface mode)',
                               'head unit can enter that interface mode (CvUnit::CanDoInterfaceMode)',
                               'expose the core adapter predicate (lua_bridge_adapters.h:223 CanDoInterfaceMode) as the UI read'),
    'UI.CanPlaceUnitAt': g('ядро', 'партия', 'InGame:183, WorldView:758/1090 — INTERFACEMODE_PLACE_UNIT click',
                           'whether the pending placed unit (free unit from a reward) may go on the plot',
                           'core read; measure: which save reaches PLACE_UNIT (VP free-unit placement)'),
    'UI.ClearPlaceUnit': g('замер', 'партия', 'InGame:175, WorldView:752/1084 — after placing',
                           'clear the pending unit to place', 'measure with CanPlaceUnitAt/GetPlaceUnit on the same save'),
    'UI.GetPlaceUnit': g('замер', 'партия', 'InGame:174, WorldView:751/1083', 'the pending unit to place (nil when none)',
                         'measure; until then the PLACE_UNIT mode must not be entered (no nil stand-in)'),
    'UI.SendPathfinderUpdate': g('клиент', 'партия', 'InGame:597, WorldView:616/826/751/1169 — mouse over plot in move mode',
                                 'refresh the path preview for the selected unit (Events.UIPathFinderUpdate)',
                                 'client path preview (sv_path) on demand'),
    'UI.IsCameraMoving': g('клиент', 'партия', 'WorldView:664/809 — right-click move while scrolling',
                           'camera is panning', 'client camera state (C02 edge pan speed): true while the camera moves'),
    'UI.GetNumHistoricDeals': g('ядро', 'партия', 'DiploCurrentDeals (diplomacy overview, player-opened)',
                                'ICvGameDeals::GetNumHistoricDeals(player)', 'core read (deal history)'),
    'UI.LoadHistoricDeal': g('ядро', 'партия', 'DiploCurrentDeals:62/196/222/247',
                             'ICvGameDeals::GetHistoricDeal(player, i) into the UI deal (UI.GetScratchDeal)',
                             'core read into the client scratch deal'),
    'UI.LoadProposedDeal': g('ядро', 'вне партии', 'TradeLogic:454/459 — OpenPlayerDealScreen (human↔human proposals)',
                             'ICvGameDeals::GetProposedDeal(from, to) into the UI deal', 'multiplayer only; core read later'),
    'UI.HasAdvisorMessageBeenSeen': g('клиент', 'партия', 'TutorialEngine:614 (advisor tutorial)',
                                      'per-profile "seen" flag of an advisor message', 'client user-profile flag store'),
    'UI.SetAdvisorMessageHasBeenSeen': g('клиент', 'партия', 'Advisors:35', 'store the seen flag',
                                         'client user-profile flag store (pair with HasAdvisorMessageBeenSeen)'),
    'UI.GetInterfaceModeDebugItemID1': g('клиент', 'отладка', 'WorldView:267/315/364/410 — debug placement modes',
                                         'debug item chosen in DebugMenu', 'client debug state; only DebugMenu sets it'),
    'UI.GetInterfaceModeDebugItemID2': g('клиент', 'отладка', 'WorldView:274–290/371–387', 'second debug item',
                                         'client debug state'),
    'UI.DebugKeyHandler': g('клиент', 'отладка', 'DebugMenu:400', 'forward keys to the exe debug handler',
                            'not needed for the long game'),
    'UI.ExitGame': g('клиент', 'партия', 'GameMenu:475 (in-game menu "Exit"), ExitConfirm:19',
                     'quit the application', 'client shutdown (close the core, then the window)'),
    'UI.SaveMap': g('замер', 'партия', 'SaveMapMenu:27/75 (in-game menu)', 'save the map (WorldBuilder map file)',
                    'out of scope until a map-save contract exists; no stub'),
    'UI.GetReplayInfo': g('замер', 'партия', 'ReplayViewer:1196 (end of game / Hall of Fame)',
                          'read a replay file', 'needs a replay contract (CL22 replay write exists in the core)'),
    'Modding.DeactivateMods': g('клиент', 'партия', 'ReplayViewer:1021 (back to the main menu)', 'deactivate mods',
                                'client mod state on leaving the game'),
    'PreGame.HasPassword': g('клиент', 'вне партии', 'ChangePassword:107, PlayerChange:85 (hotseat)',
                             'player slot has a password', 'hotseat only'),
    'PreGame.TestPassword': g('клиент', 'вне партии', 'ChangePassword, PlayerChange (hotseat)', 'check the password',
                              'hotseat only'),
    'Modding.CanLoadCloudSave': g('клиент', 'вне партии', 'LoadMenu:378 (Steam cloud tab)', 'cloud save compatible',
                                  'not needed (no cloud saves)'),
    'PreGame.SetLoadFileName': g('клиент', 'партия', 'LoadMenu:52/58 (in-game load)', 'select the save to load',
                                 'client load flow (C09 one-command start); FrontEnd provider exists only without a core'),
    'PreGame.ReadActiveSlotCountFromSaveGame': g('клиент', 'вне партии', 'LoadMenu:71/74 — multiplayer host from a save',
                                                 'slot count from the save header', 'multiplayer only'),
    'Locale.LookupLanguage': g('клиент', 'партия', 'OptionsMenu:302/305/310 (UI_4K, reachable from the in-game menu)',
                               'look a key up in another language', 'client Locale with a language argument'),
    'Locale.SetCurrentLanguage': g('клиент', 'партия', 'OptionsMenu:562, YnaemInGame:28',
                                   'switch the text language (YnAEMP re-sets the current one at load)',
                                   'client Locale: accept the current language (no-op equality is the YnAEMP case; '
                                   'a real switch reloads text)'),
    'Locale.SetCurrentSpokenLanguage': g('клиент', 'партия', 'OptionsMenu:1092', 'switch the audio language',
                                         'client audio option'),
    'Modding.GetInstalledMods': g('клиент', 'партия', 'YnaemDefines:25 (YnAEMP add-in at load)',
                                  'list of installed mods', 'client mod registry (CL10 ModProperties copy has it)'),
    # ---------------------------------------------------------------- providers that already exist (CL28 literal miss)
    'UI.SetGridVisibleMode': g('уже есть', 'партия', 'MiniMapPanel:179/520', 'grid on/off',
                               'client m2_yield.cpp:14 nativeYieldCall (native session)'),
    'UI.SetResourceVisibleMode': g('уже есть', 'партия', 'MiniMapPanel:181/594', 'resource icons on/off',
                                   'client m2_yield.cpp:15'),
    'UI.SetYieldVisibleMode': g('уже есть', 'партия', 'MiniMapPanel:180/581', 'yield icons on/off', 'client m2_yield.cpp:16'),
    'UI.RefreshYieldVisibleMode': g('уже есть', 'партия', 'YieldIconManager:606/609', 're-apply the yield option',
                                    'client m2_yield.cpp:16'),
    'UI.ToggleGridVisibleMode': g('уже есть', 'партия', 'InGame:124 (G key)', 'toggle the grid', 'client m2_yield.cpp:14'),
    'UI.IsCityScreenViewingMode': g('уже есть', 'отладка', 'IGE_ProductionPopup:59', 'city screen opened read-only',
                                    'client m2_nativeui.cpp stems (city_screen_viewing_mode)'),
    'UI.SetBusy': g('уже есть', 'отладка', 'IGE_Window:53', 'busy cursor',
                    'client m2_nativeui.cpp:84 (listed with no effect; IGE only)'),
    'PreGame.GameStarted': g('уже есть', 'партия', 'TurnStatusBehavior:37, SaveMenu, StagingRoom', 'game has started',
                             PG+' :42 (core PreGame global)'),
    'PreGame.GetEra': g('уже есть', 'партия', 'GameMenu:306/309, SaveMenu', 'start era', PG+' :31'),
    'PreGame.GetGameType': g('уже есть', 'партия', 'SaveMenu:111/116', 'game type', PG+' :39'),
    'PreGame.GetLoadFileName': g('уже есть', 'вне партии', 'MPGameOptions, StagingRoom', 'loaded save name', PG+' :29'),
    'PreGame.GetMaxTurns': g('уже есть', 'вне партии', 'MPGameOptions, StagingRoom', 'max turns', PG+' :30'),
    'PreGame.GetMultiplayerAIEnabled': g('уже есть', 'вне партии', 'StagingRoom', 'MP AI slots', PG+' :21'),
    'PreGame.GetNumMinorCivs': g('уже есть', 'вне партии', 'MPGameOptions', 'city-state count', PG+' :32'),
    'PreGame.GetTeam': g('уже есть', 'вне партии', 'StagingRoom', 'slot team', PG+' :6'),
    'PreGame.IsCivilizationKeyAvailable': g('уже есть', 'вне партии', 'StagingRoom', 'civ DLC available', PG+' :19'),
    'PreGame.IsPrivateGame': g('уже есть', 'вне партии', 'StagingRoom', 'private lobby', PG+' :33'),
    'PreGame.IsReady': g('уже есть', 'вне партии', 'StagingRoom', 'slot ready', PG+' :20'),
    'PreGame.CanReadyLocalPlayer': g('уже есть', 'вне партии', 'StagingRoom:682', 'may press ready', PG+' :35'),
    'PreGame.SetMapOption': g('уже есть', 'вне партии', 'MPGameOptions:964/1123', 'set a map option',
                              'client m2_settings.cpp:31 (FrontEnd provider, no core attached)'),
    'PreGame.SetPitbossTurnTime': g('уже есть', 'вне партии', 'MPGameOptions:865', 'pitboss timer',
                                    'client m2_settings.cpp:19 (FrontEnd provider)'),
    # ---------------------------------------------------------------- multiplayer lobby only
    'UI.GetMapPlayers': g('клиент', 'вне партии', 'MPGameOptions:350', 'players of a map script', 'multiplayer setup only'),
    'Modding.ActivateAllowedDLC': g('клиент', 'вне партии', 'StagingRoom', 'activate DLC allowed in the lobby', 'MP only'),
    'PreGame.GetCivilizationPackageTextKey': g('клиент', 'вне партии', 'StagingRoom:675', 'DLC package name', 'MP only'),
    'PreGame.IsDLCAllowed': g('клиент', 'вне партии', 'MPGameOptions:1158', 'DLC allowed', 'MP only'),
    'PreGame.SetDLCAllowed': g('клиент', 'вне партии', 'MPGameOptions:1162/1167', 'allow DLC', 'MP only'),
    'PreGame.Reset': g('клиент', 'вне партии', 'StagingRoom:1078', 'reset the setup', 'MP only'),
    'PreGame.SetReady': g('клиент', 'вне партии', 'StagingRoom', 'set slot ready', 'MP only'),
    'PreGame.SetSlotClaim': g('клиент', 'вне партии', 'StagingRoom', 'claim a slot', 'MP only'),
    'PreGame.SetTeam': g('клиент', 'вне партии', 'StagingRoom:391', 'set slot team', 'MP only'),
}

AMBIGUOUS = {
    'Area|Plot.IsWater': dict(resolved=True, receiver='Plot', reason='IGE_StrategicMap.lua:148–149: '
                              '`local other = Map.PlotDirection(...)` → `other:IsWater()` — a Plot (IGE add-in, idle)'),
    'City|Unit.GetOriginalOwner': dict(resolved=True, receiver='City', reason='VictoryProgress.lua:1151: '
                                       '`pOriginalCapital = pPlayer:GetOriginalCapitalPlot():GetWorkingCity()` — a City'),
    'City|Unit.CanRangeStrikeAt': dict(resolved=False, receiver='City and Unit',
                                       reason='a real runtime alternative, not a lexer artifact: Bombardment.lua:34/44 '
                                       '`thingThatCanActuallyFire` = head selected City or Unit (:79, :202 likewise); '
                                       ':127 and WorldView.lua:862 are Units. Both VP natives are needed (idle state, '
                                       'engine side)'),
}
