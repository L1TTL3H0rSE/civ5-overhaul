# U1 — installed mod set fixes, 2026-10-09

Fix 1 установлен в **Gedemon's YnAEMP v25** и проверен офлайн. Fix 2 —
**NEEDS_SCREENSHOT**, UI не изменён. Игровая приёмка остаётся за владельцем.

Рабочая ветка: `codex/U1`, только локальный коммит. Основание: запрос U1 и
`civ5-plan.md`, «Мандат», §0 п.8. DLL/exe, сохранения, config.ini, шрифты,
лаунчер и код host/stand/runtime не менялись. Единственная запись вне MODS и
этого worktree — запрошенный `civ5/host/work/pipeline/U1/impl-status.md`.

## Почему v25

В `Civ5ModsDatabase.db` у ID `36e88483-48fe-4545-b85f-bafc50dde315`
Enabled/Activated = 1/1 для v25 и 0/0 для v22. Каталог `Yet not another map pack`
содержит отключённую v22; обе версии имеют собственные Lua, а не только карты.
Опция MajorPlacement и удаление non-TSL majors присутствуют именно в v25.
Правка v22 не исправила бы последний активный набор владельца.

Корень изменённого мода:
`C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS\Gedemon's YnAEMP v25`.

## Изменения

- `GameSetup/YnaemSetup.lua`: непосредственно перед `SerialEventStartGame`
  случайные активные major-слоты получают уникальные цивилизации из существующей
  `GetPlayableCivInfo()` — той же функции, которая наполняет pulldown и учитывает
  TSL выбранной карты и фильтр культур. Ручные, закрытые и observer-слоты не
  меняются; ручные цивилизации исключены из случайного пула. При нехватке
  кандидатов запуск останавливается с пояснением в tooltip кнопки Start и Lua.log.
  Убран неработающий путь `UPDATE Civilizations SET ...Playable = 0`.
- Для Only TSL minors в движок передаётся **заданный**, а не максимальный счётчик.
  `GetMaxMinor()` использует существующий `MinorCivHasTSL`: учитывает также
  `MinorCivilizations_YnAEMP` и не считает несколько записей одного типа дважды.
- `LUA/YnaemLoading.lua`: до размещения стартовых юнитов сохраняет подходящих TSL
  minors, затем заменяет остальных через `Game.ChangeMinorPlayer` на ещё не
  использованных TSL minors. Выбор проверяет прежние правила минимальной дистанции
  и координаты, включая Bosphorus. Резервирование клеток предотвращает коллизии;
  старые флаги стартовых клеток очищаются отдельно от переноса игрока. Имена/типы
  не меняются до успешного подбора всего набора. Успешный путь оставляет пустой
  `ToRemove` и ровно запрошенное число ГГ.
- `LUA/YnaemInGame.lua`: удалён последующий блок уничтожения non-TSL majors,
  чтобы сохранить ручные выборы. Добавлена остановка финализации после явной
  ошибки TSL-подбора вместо последующего скрытого удаления ГГ.

Оба новых пути выбора включаются только при соответствующем Only TSL. В режимах
Random and TSL / Totally random сохраняется прежний путь размещения minors;
случайные major-слоты остаются движку. XML, Defines и Functions менять не пришлось.
Существующая более ранняя правка и `.bak` у `YnaemFunctions.lua` не затронуты.

### Seed и доступные API

Frontend не имеет инициализированного game/map RNG. Для majors используется
`math.randomseed(Network.GetMapRandSeed())` перед выборкой без возвращения:
это **Lua PRNG с seed карты из движка**, не `Game.Rand` и не неинициализированный
`math.random`/`os.time`. Пул предварительно сортируется по ID. Одинаковый seed,
карта, фильтры и ручные слоты дают одинаковое разрешение random-слотов.
При загрузке minors выбираются непосредственно через **`Map.Rand`**.
Детерминизм всего старого мода не заявлен: его не относящийся к этой правке
resource-код содержит прежние `math.random`.

API проверены статически, без запуска exe:

- В установленном DX11 exe регистрация PreGame содержит `GetNumMinorCivs` и
  `SetNumMinorCivs`; имён `SetMinorCiv`, `SetMinorCivType`, `GetMinorCivType` нет.
  Наличие C++ `CvPreGame::setMinorCivType` не означает наличие Lua PreGame API.
- `Network.GetMapRandSeed`: строка VA `0xA6CDA0`, регистрация `0x76D7E6`,
  обработчик `0x5828C0` вызывает слот `0x118` интерфейса ICvPreGame1 —
  `mapRandomSeed()` (68-й собственный метод + 2 метода ICvUnknown).
- Локальные неизменённые исходники VP `Release-5.4.6`:
  `CvGameCoreDLL_Expansion2/Lua/CvLuaGame.cpp` регистрирует `ChangeMinorPlayer`;
  `CvGame.cpp:11294` меняет тип minor и цвет через PreGame;
  `CvMinorCivAI.cpp:4723` читает тип из PreGame.
  `CvGame.cpp:201-202` инициализирует Map/Game RNG при `CvGame::init`, после launch.
- `CvPlayer.cpp:17809` не снимает `IsStartingPlot` со старой клетки;
  `CvLuaPlot.cpp:1378` экспортирует `Plot:SetStartingPlot`. Это учтено в патче.

Live-дамп таблиц PreGame и Game не делался: условие задания запрещает запуск игры.
Проверка поведения UI/API в живом процессе остаётся частью приёмки.

### Ограничение вместимости

Разные TSL-типы не гарантируют достаточного числа совместимых позиций. При
невозможности продолжить подбор с заданной дистанцией код восстанавливает флаги
клеток и выдаёт ошибку `Only TSL` в Lua.log; он не уменьшает счётчик и не ослабляет
дистанцию. Это жадный подбор, а не полный поиск комбинаций: на тесной карте
может потребоваться меньшая дистанция/число ГГ. После такой ошибки **начать новую
игру** с изменёнными параметрами; продолжение частично загруженной партии не
считается успешным результатом. Полный поиск не добавлен, пока он не понадобится
для конкретной карты. Несовпадение числа созданных движком minors с заказанным
также является явной ошибкой.

## Проверки

`python mods/test_u1.py` компилирует все три установленных файла и исполняет
assert-проверки через родную `lua51_Win32.dll` в 32-bit PowerShell. Из
`uiscale/test_launcher.py` извлекается только helper компиляции; сам лаунчер не
импортируется и не запускается. Негативные контрольные примеры подтверждают,
что синтаксические ошибки и Lua assertions действительно доходят до проверки.

Проверены: 20 слотов; human/AI/hotseat/manual/non-TSL; резервирование ручных типов;
closed/observer; отсутствие дубликатов; смена карты; недостаточный и пустой пул;
ноль minors; независимость двух Only TSL; оба выключенных режима; одинаковый seed;
сохранение пригодных minors; замена non-TSL; восстановление после нехватки клеток;
запрет последующего удаления после ошибки; перенос флагов стартовых клеток.

`fixtures/europe.lua` — небольшой снимок координат EuroGiant из установленной
базы: **20 major-типов и 35 minor-типов** (base + extension tables). Проверка с
оригинальными `CheckVicinity` и `GetStartingPositionMinorCiv` на заглушке Map
успешно выбирает **20 majors + 20 minors**, дистанция Minimum. Рельеф, реальные
юниты, UI и полный загрузчик движка заглушкой не моделируются.

Патчи применены и обращены в отдельном временном каталоге: SHA-256 совпал
побайтово, включая CRLF и отсутствие финального newline. Затем проверены уже
установленные файлы. Журнал: [verification.txt](verification.txt).
Самопроверка Ponytail: только три существующих Lua, без новой зависимости,
общего framework, полного комбинаторного поиска или изменений UI наугад.

## Резервные копии и SHA-256

Каждый исходник сохранён рядом как `<имя>.bak` через создание нового файла;
существующих `.bak` для этих трёх файлов не было. Перед каждой записью `tasklist`
подтвердил отсутствие `CivilizationV*.exe`. Полные пути, патчи, before/after и
backup сохранены в [hashes.json](hashes.json). Все `.bak` имеют hash `before`.

| File (relative to the active mod root) | SHA-256 before / `.bak` | SHA-256 after |
|---|---|---|
| `GameSetup/YnaemSetup.lua` | `b820a1c13ec01cd3908451c7666d05cd2f9ca01398f1e53b991ae3ac9d7b4821` | `8eec2a6c7c4afc20a710e645b7cd30eca51fe2c21d3cd331f77e9a088bac78e0` |
| `LUA/YnaemLoading.lua` | `62c4946c24039f746a95d8a23065e1eb2f17e114ecf24c12cb2e5af993b4d979` | `f62f374a04f06d6893e8731885eaff0eb3f29bf1a30960056a3a59b82702567e` |
| `LUA/YnaemInGame.lua` | `bc9071b4680e27658a82d820a62040491086a86e1b6f6ed2c3d94e98d2c38de8` | `0c754d9f358adfafbea0ff5370b1e91a5b243451f050be37e5cb8588cfbf850b` |

## Повторное применение и откат

Закрыть игру. Запустить PowerShell, затем задать пути:

```powershell
$repo = 'C:\Dev\_Personal\_Mods\civ5-u1'
$mod = "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS\Gedemon's YnAEMP v25"
$changes = Get-Content -LiteralPath "$repo\mods\hashes.json" -Raw | ConvertFrom-Json
$patches = @($changes | ForEach-Object { Join-Path $repo $_.patch })
$tasks = tasklist /FI 'IMAGENAME eq CivilizationV*' /FO CSV /NH
$tasks
if ($LASTEXITCODE -ne 0 -or ($tasks -match 'CivilizationV.*\.exe')) { throw 'Close Civ5 first' }
```

**Применить** только к исходным файлам с hash `before`. Проверить всю тройку до
записи, сохранить отсутствующие резервные копии; существующие `.bak` не трогать:

```powershell
foreach ($c in $changes) {
    if ((Get-FileHash -LiteralPath $c.path).Hash -ne $c.before) { throw "Unexpected source: $($c.path)" }
    if ((Test-Path -LiteralPath $c.backup) -and (Get-FileHash -LiteralPath $c.backup).Hash -ne $c.before) {
        throw "Different backup; preserve it and stop: $($c.backup)"
    }
}
git -C $mod apply --check -- $patches
if ($LASTEXITCODE -ne 0) { throw 'Patch check failed' }
foreach ($c in $changes) {
    if (-not (Test-Path -LiteralPath $c.backup)) { [IO.File]::Copy($c.path, $c.backup, $false) }
}
git -C $mod apply -- $patches
if ($LASTEXITCODE -ne 0) { throw 'Patch apply failed' }
foreach ($c in $changes) {
    if ((Get-FileHash -LiteralPath $c.path).Hash -ne $c.after) { throw "Hash mismatch: $($c.path)" }
}
python "$repo\mods\test_u1.py"
```

**Откатить** только неизменённую установленную тройку с hash `after`:

```powershell
foreach ($c in $changes) {
    if ((Get-FileHash -LiteralPath $c.path).Hash -ne $c.after) { throw "Later edits found: $($c.path)" }
}
git -C $mod apply --reverse --check -- $patches
if ($LASTEXITCODE -ne 0) { throw 'Reverse check failed' }
git -C $mod apply --reverse -- $patches
if ($LASTEXITCODE -ne 0) { throw 'Reverse failed' }
foreach ($c in $changes) {
    if ((Get-FileHash -LiteralPath $c.path).Hash -ne $c.before) { throw "Hash mismatch: $($c.path)" }
}
```

`.bak` после отката оставить. После обновления мода несовпадение hash означает
остановку: сначала проверить новую версию, не применять старый патч силой.

## Что подтвердить владельцу в игре

1. Включена именно v25. Новая Europe (Giant), 20 major-слотов, оба Only TSL;
   оставить AI случайными, вручную выбрать несколько цивилизаций, включая
   hotseat-слот при его использовании. После полной загрузки остаётся 20 majors,
   random-участники входят в список TSL, нет повторов; ручные выборы сохранены.
2. 20 ГГ, дистанция Minimum: после финализации действительно 20 живых ГГ,
   все из списка карты, без сообщения об уничтожении на первом ходу.
   У заменённых ГГ правильные имя, цвет, тип/бонус и стартовое положение.
3. Проверить 0 ГГ и меньшее число ГГ. Затем отдельно Random and TSL / Totally
   random для majors и minors: обычные random-слоты и прежнее размещение работают.
4. Сменить карту; список кандидатов должен смениться. При избытке random-слотов
   кнопка Start не запускает игру, tooltip объясняет нехватку. При тесном подборе
   ГГ проверить Lua.log на `Only TSL`; такая партия не является принятым тестом.
5. Сравнить два старта с одним доступным игровым seed и теми же параметрами:
   набор random-majors одинаков. Никакие настройки seed/config.ini U1 не менял.
6. Для Fix 2 нужен полный скриншот с двумя видимыми списками, их заголовками,
   иконками и правым краем экрана; указать режим игры и открытый overview.
   Кандидаты, пути, опции и все InGameUIAddin: [ui-inventory.md](ui-inventory.md).
