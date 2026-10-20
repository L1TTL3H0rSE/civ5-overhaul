# LA1 → C5w: константы, перечисления и клиентские дыры оригинального Lua

Источник: `stand/evidence/la1-constants-audit.json` (инструмент `host/lua_audit/constants.py`, правки ручных пометок —
`host/lua_audit/la1_gaps.py`). Вход тот же, что у CL28: 259 Lua-файлов контекстов m2Ownership + корни экрана лидера,
include-замыкание, лексер клиента. Статика по коду main `f03b30d`; ничего не запускалось.

## Что уже есть и что трогать не нужно

- **45 таблиц DLL** (`CvLuaEnums.cpp`: ButtonPopupTypes, InterfaceModeTypes, YieldTypes, DomainTypes, OrderTypes, TaskTypes,
  GameMessageTypes, ActionSubTypes, GameOptionTypes, DiploUIStateTypes, TradeableItems …) приходят в каждый контекст как
  глобалы ядра (`civ5core_lua_attach` → `RegisterScriptLibraries`; `lua_host.cpp:523` копирует `coreGlobals` после констант
  клиента, так что таблица DLL перекрывает клиентскую с тем же именем). Все ключи, которые читает UI, есть — кроме
  ключей Civ BE (`YIELD_ENERGY`, `TRADE_ITEM_ENERGY…`, `FEATURE_MIASMA`), которые nil и в оригинальной игре.
- **Строятся из БД:** `GameInfoTypes` (DLL `pRegisterTypesInfo`), `GameInfoActions`, `NotificationTypes` (из
  `Notifications`), `MissionTypes` (из `Missions`), `GameDefines`. Ключи сверены с БД владельца
  (`Civ5DebugDatabase.db`, sha256 в evidence): 6 ключей не найдены (BE-остатки `AFFINITY_TYPE_*`,
  `ENERGY_INTEREST_PRINCIPAL_MAXIMUM`, `TUTORIAL`, `RESOURCE_SAILORS`) — nil и в оригинале.
- **ContextPtr:** 16 методов, все с обработчиком в клиенте.
- **Клиентские таблицы без дыр:** MouseEvents, KeyEvents, ButtonStates, SystemUpdateUIType, ContentType, YieldDisplayTypes,
  GameTypes, GameStateTypes, SlotClaim, SlotStatus; InfoCornerID — два ключа (`GP`, `Resources`) пишет сам Lua (InfoCorner.lua).

## Порядок правок клиента (блокирующие окна сначала)

### 1. `PopupPriority` целиком — блокирует 9 окон

Клиент задаёт 17 из 70 значений (`ui.cpp:1409–1415`: 12; `lua_host.cpp:427–431`: 5, только в профиле `private_saves`).
Полная таблица — `client/spec/c7c-popup-data.json` `priorities` (контракт, BINARY UI-C7C-POPUP-ENUM); значения 17 уже
заданных с ней совпадают (0 расхождений). nil-ключи, которые читает UI, — **29**; в блокирующих окнах:

| Окно (CL28) | Ключ | Место | Значение |
|---|---|---|---|
| SocialPolicyPopup | `SocialPolicy` | SocialPolicyPopup.lua:264 (EUI: `local PopupPriority = PopupPriority`) | 25 |
| ChooseIdeology | `SocialPolicy` | ChooseIdeologyPopup.lua:58 | 25 |
| ChoosePantheon | `SocialPolicy` | ChoosePantheonPopup.lua:36 | 25 |
| ChooseReligion | `SocialPolicy` | ChooseReligionPopup.lua:127 | 25 |
| ChooseArchaeology | `SocialPolicy` | ChooseArchaeologyPopup.lua:52 | 25 |
| ChooseFreeItem | `eUtmost` | ChooseFreeItem.lua:125 | 68 |
| DiploVotePopup | `DiploVote` | DiploVotePopup.lua:109 | 48 |
| LeagueOverviewPopup (Конгресс) | `VoteResults` | LeagueOverview.lua:79/80 | 53 |
| PuppetCityPopup (судьба города, GenericPopup) | `GenericPopup` | PuppetCityPopup.lua:138, GenericPopup.lua:15 | 28 |

Информационные окна (заставки, обзоры) — остальные 21 ключ: GenericPopup ещё в 3 окнах (LeagueSplash, DeclareWarPopup,
EspionageOverview), SocialPolicy ещё в 7 (CultureOverview, ReligionOverview, TradeRouteOverview, международный путь,
новый дом торговца, порт адмирала, EspionageOverview), WonderPopup, NewEraPopup, GoldenAge, GreatPersonReward, TechAward,
NaturalWonderPopup, GoodyHut, BarbarianCamp, TextPopup, VictoryProgress, WhosWinning, Demographics, EconOverview,
MilitaryOverview, DiploOverview, NotificationLog, AdvisorCounsel/Info/Modal, CityStateDiplo, LeaderHeadPopup,
LoadGameScreen, Civilopedia, EndGameMenu.

**Правка:** загрузить все 70 строк контракта в `constants()["PopupPriority"]` (без условия профиля), один источник —
c7c-popup-data.json; тест: `m3_popup_tests.cpp` уже сверяет с c5e — добавить сверку со всей таблицей c7c.

**Второе расхождение с контрактом (то же место):** surface-контракт `UIManager.QueuePopup` (C2-POPUP-02,
`m2-ui-surface-native-01.json`) — приоритет по `lua_tointeger` (nil → 0), а клиент берёт `luaL_checknumber`
(`lua_host.cpp:1267`), т. е. на nil падает. Оригинал с nil (ключи, которых нет и в перечислении: `GreatWorkPopup`
в GreatWorkPopup.lua:39, `Priority_GreatPersonReward` в SetCityName/SetUnitName) ставит окно с приоритетом 0. Нужны обе
правки: таблица (правильный порядок очереди) и конверсия по контракту (nil-ключи оригинала).

### 2. Блокирующие окна — клиентские дыры CL28 в своих файлах

| Имя | Окно | Что делает (по Lua и публичным заголовкам VP) | Что делать клиенту |
|---|---|---|---|
| `UI.UpdateCityScreen` | CityView (производство) — покупка клетки | перерисовать экран города после `Network.SendCityBuyPlot` | `Events.SerialEventCityScreenDirty` (транспорт бита 21 в m2_bridge.cpp) после ответа ядра; проверить в замере строки 77 |
| `UI.OnHumanDemand` | LeaderHeadRoot (R6) — «Требовать» | экран требования; ответ ИИ — `ICvDealAI1::DoHumanDemand` | состояние экрана лидера → торговля в режиме требования, ответ через маршрут окна лидера CL8/CL25; замер (строка 78) |
| `UI.OnHumanOpenedTradeScreen` | LeaderHeadRoot — «Торговать» (после `Players[ai]:DoTradeScreenOpened()`) | показать DiploTrade для этого ИИ | чисто клиентское: открыть DiploTrade (маршруты C5e) |
| `UI.ChangeStartDiploRepeatCount` | LeagueOverview (Конгресс) :1043; также DiploGlobalRelationships, MPList | `ICvDLLUserInterface::ChangeStartDiploRepeatCount`: счётчик UI | прибавить к полю `start_diplo_repeat_count` (m2_nativeui.cpp его уже читает) |
| `UI.AddPopup` | EUI.Root, NotificationPanel, CityStateDiploPopup; WorldView, TopPanel | поставить нативный попап типа `Type` (доставка — `SerialEventGameMessagePopup`) | очередь попапов клиента; путь `ui.AddPopup` ядра уже есть (m2_bridge.cpp:680) — тот же для вызова из Lua |
| `UI.DoWhatDoesAIWant`, `UI.DoWhatWillAIGive` | DiploTrade (через TradeLogic include) | ИИ дополняет сделку (`ICvDealAI1::DoEqualizeDealWithHuman`) | вызов ядра через маршрут сделки окна лидера; замер на сейве с открытой торговлей |

Остальные блокирующие окна (TechTree, SocialPolicyPopup, ChooseIdeology/Pantheon/Religion/FreeItem/FaithGreatPerson,
EventChoicePopup, EspionageChoicePopup, ChooseMayaBonus, TechPanel) своих клиентских дыр не имеют; их дыры — движок (CL28 70–84).

В блокирующих окнах есть ещё `Keys.H`, `Keys.VK_LEFT`, `Keys.VK_RIGHT` (CityView.lua:414–420, сравнения): горячие клавиши
экрана города молча не работают — не стоп, см. п. 4.

### 3. Таблицы, которых нет совсем (индексирование nil — ошибка в месте вызова)

| Таблица | Где | Когда |
|---|---|---|
| `GameViewTypes` (GAMEVIEW_NONE/STANDARD/STRATEGIC) | InGame.lua:1307 `OnGameViewTypeChanged` | при каждой смене вида (стратегический вид) — ошибка в обработчике InGame |
| `EndGameTypes` (Technology, Domination, Culture, Diplomatic, Time, Loss, Tutorial1–5) | EndGameMenu.lua:145–224; DiploCorner.lua:532 (отладочная кнопка) | конец партии — экран победы/поражения не откроется |
| `NetKicked` (BY_HOST, NO_HOST) | NetworkKickedPopup.lua, InGame.lua:1288 (только если игрока кикнули) | мультиплеер |

Значения — таблицы exe, в VP и публичных заголовках их нет (VP только упоминает `GameViewTypes.GAMEVIEW_NONE` в
CvDllGame.cpp:479). Значения нужно получить контрактом от аналитика (Astra, client/spec) — не угадывать. GameViewTypes
согласуется с C4-RENDERAPI-02 (режимы 1/2 у SetGameViewRenderType), но это вывод, не контракт.

### 4. `Keys` — 38 ключей, которые UI читает, а клиент не задаёт (задано 6)

Значения — публичные коды Win32 (WinUser.h VK_*; буквы и цифры — ASCII). Ошибку даёт только сравнение порядка:
**WorldView.lua:189 `wParam >= Keys["0"] and wParam <= Keys["9"]`** при включённом моде Squads (`(4a) Squads for VP` в
списке модов) — ошибка на каждое нажатие клавиши в WorldView. Остальное — `==` (молча false): камера стрелками и
PageUp/PageDown/+/- (WorldView.lua:90–179), NUMPAD-повороты (WorldView.lua:340/435), `A`/`G`/`Z`/`VK_OEM_3` в InGame,
`H`/стрелки в CityView, F-клавиши IGE, SquadNames. Правка: дополнить `c["Keys"]` значениями Win32 для всех 38 (список —
`tables[Keys].nil_client` в evidence); `VS_OEM_MINUS` (DebugMenu) — опечатка оригинала, не задавать.
`Mouse.eLclick` (CommonBehaviors.lua:78) — опечатка оригинала (`eLClick`), nil и там.

### 5. Остальные клиентские дыры CL28 (65 всего; по `la1_gaps.py`)

- **Уже есть (21):** CL28 искал литерал `"UI.X"` и пропустил провайдеры: `UI.Set/Toggle/RefreshGrid|Resource|YieldVisibleMode`
  (m2_yield.cpp nativeYieldCall), `UI.IsCityScreenViewingMode`, `UI.SetBusy` (m2_nativeui.cpp), 12 чтений PreGame из X-макроса
  ядра `CL6_PREGAME_READERS` (lua_bridge_pregame.cpp: GameStarted, GetEra, GetGameType …), `PreGame.SetMapOption/SetPitbossTurnTime`
  (m2_settings.cpp, FrontEnd без ядра). Делать нечего; проверить в замере.
- **В партии, клиент (15):** `UI.SendPathfinderUpdate` (превью пути, sv_path), `UI.IsCameraMoving` (состояние камеры C02),
  `UI.Has/SetAdvisorMessage(HasBeen)Seen` (флаги профиля), `UI.ExitGame`, `PreGame.SetLoadFileName` (загрузка из меню,
  C09), `Locale.LookupLanguage/SetCurrentLanguage/SetCurrentSpokenLanguage` (OptionsMenu из игрового меню; YnaemInGame:28
  ставит текущий язык при загрузке), `Modding.GetInstalledMods` (YnaemDefines:25 при загрузке), `Modding.DeactivateMods`
  (выход из ReplayViewer), `UI.UpdateCityScreen`, `UI.OnHumanOpenedTradeScreen`, `UI.ChangeStartDiploRepeatCount`, `UI.AddPopup`.
- **В партии, ядро (8):** `UI.CanDoInterfaceMode` (адаптер ядра уже есть: lua_bridge_adapters.h:223), `UI.CanPlaceUnitAt`,
  `UI.ClearSelectionList` (lua_bridge_state.cpp:227), `UI.GetNumHistoricDeals`/`UI.LoadHistoricDeal` (`ICvGameDeals`),
  `UI.OnHumanDemand`, `UI.DoWhatDoesAIWant/DoWhatWillAIGive`.
- **Замер (4), заглушка недопустима:** `UI.GetPlaceUnit`/`UI.ClearPlaceUnit` (режим PLACE_UNIT — бесплатный юнит),
  `UI.SaveMap`, `UI.GetReplayInfo` (конец партии; в ядре есть запись реплея CL22).
- **Вне партии (14: лобби MP, hotseat, облако) и отладка (3):** список в evidence, для долгой одиночной партии не нужны.

## Неоднозначные получатели CL28 (E25) — 2 из 3 разрешены

- `Area|Plot.IsWater` → **Plot** (IGE_StrategicMap.lua:148: `Map.PlotDirection(...)`).
- `City|Unit.GetOriginalOwner` → **City** (VictoryProgress.lua:1151: `...:GetWorkingCity()`).
- `City|Unit.CanRangeStrikeAt` — **оставлено**: настоящая альтернатива во время выполнения (Bombardment.lua:34/44 —
  выбранный город или юнит), нужны оба натива VP; дыра движка, не клиента.

## Ограничения

- Статика: достижимость мест не доказана; `uses` (compare/argument/index/other) — по соседним токенам.
- Таблицы exe без контракта (Keys, Mouse, EndGameTypes, GameViewTypes, NetKicked): что ключ есть в exe — вывод из того, что
  оригинальный UI его читает; исключены только явные опечатки.
- Клиентские таблицы распознаются по трём формам C++ (`c["T"]["K"] =`, `parseJson`, цикл по массивам) в ui.cpp,
  environment.cpp, lua_host.cpp; новая форма записи (например, загрузка из JSON) потребует правки `client_constants`.
- БД для сверки — кэш владельца от 19 октября (VP включён), а не снимок профиля клиента.
