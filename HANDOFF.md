# Handoff, 2026-10-09 (R1 iteration 3: локальная, BLOCKED)

**R1, итерация 3 — BLOCKED; локально на codex/R1 от cf8dc82, код aeab181, VP 69d6eb9.** Реальный en_US Localization Lookup/String/toUTF8 обработал 738 запросов по 510 ключам; каждый ключ/результат записан, 61 неизвестный запрос возвращает видимый ключ по открытому fallback GetLocalizedText. Плейсхолдеров не встретилось, форматтер не подменён. Закрыты GetBool(name), SubType/Subtype, SingleResult с первым Step после Bind и один x64 VP guard для отсутствующего, неиспользуемого TradeRouteInvulnerable (в patch теперь 8 hunks с причинами). Следующий отказ: Database::Results::ColumnPosition.missing [RouteBuilderCostMod] в CvPolicyEntry::CacheResults; в Policies нет колонки, значение участвует в политике/стоимости дорог/сериализации, контракт отсутствующего числового поля не описан — ноль не подставлялся. DoGameStarted не достигнут. Два свежих финальных x64-процесса: exit 78, побайтно одинаковые summary-журналы (8 391 запись, 1 018 826 событий, SHA256 259a485905489ff0e8e3ec368a7854129f0470212016d5d0ed460e17c8490377). Summary включается только CIV5_R1_JOURNAL_SUMMARY=1; полный журнал остаётся дефолтом. Четыре native-проверки и финальный --db-read PASS, 3 063 файла VP-эталона и защищённые входы неизменны. Игра/x86/Rust/stand.test_real не запускались; установленная игра, saves, fixtures, pins, engine_policy и main не менялись, кроме заказанного ignored impl-status.md. Нужен доказанный контракт отсутствующего numeric-поля либо обоснованное отдельное решение по совместимости данных/исходника; не обходить отказ. Подробности и все попытки — верх host/REPORT.md, stand/evidence/r1-x64-init.json и r1-x64-blocker.json. Без push/merge.

**История: проверка Fable 2026-10-09 (игра закрыта):** финальные бинарники R1 прогнаны дважды — журналы идентичны (103 947 записей,
`29d90d00…`), `Bind(int,int)` пройден, следующий отказ — `Localization::Lookup(const char*)`;
`stand/evidence/r1-x64-final-check.json` в версии `cf8dc82` (текущий файл уже описывает итерацию 3). Слито в `main` по решению владельца. Отправной точкой итерации 3 был адаптер `Lookup`
по реально запрашиваемым ключам (мандат §4). Решение владельца 9 октября: изолированные x64-прогоны во время его игры разрешены; запрет x86-движка/стенда/Rust-сессии
во время игры остаётся (мандат §0 п. 9).

## Состояние

- **Работа приостановлена решением владельца 8 октября (вечер).** Действующий документ — `civ5-plan.md`, раздел
  «Мандат»: цель — играемая игра на VP, не эмулятор Firaxis; граница совместимости первой версии; классификация
  различий; два трека (R — x64-ядро, B — замкнутый цикл наблюдение→действие) и четыре вехи; проекты заданий R1 и B1.
  Конвейер, пачка P3.4–P3.6, автослияние и обращения к моделям не возобновлять без отдельного решения владельца;
  прежняя инструкция «убрать P3.4 из state.json и запустить драйвер» **не действует**.
- `main` = `origin/main` = `63035e6` + локальный коммит мандата (не опубликован): P3.0–P3.3 слиты, конвейер и
  пустая очередь на месте. Ветка `codex/P3.4` = `origin/codex/P3.4` = `01c37f4` — **не слита**: инвентаризация
  x64 (x86 174/174 TU, 0 нерешённых; x64 172/174, `min`/`max` с `size_t` в `CvEspionageClasses.cpp:7833`,
  `CvTacticalAI.cpp:9395`; 485 нерешённых: Database 46 (18 покрыты), Localization 16, FireWorks 76, lua51 42,
  CRT 0, прочее 305 — разбор в мандате §4). Три ревью — `stand/evidence/reviews/P3.4-review-{1,2,3}.md`;
  `<root>`-фикс парсера начат в `01c37f4`, evidence/REPORT после него не перевыпущены — последняя правка
  непроверена, прежнее измерение 485 проверено. Ограниченное завершение — мандат §5.
- Установленная игра: DLL `MODS\(1) Community Patch\CvGameCore_Expansion2.dll` = наша сборка VP 5.4.6 (`23fb48dd…`),
  `config.ini` без AILogging, сейвы в `ModdedSaves\single` целы. По решению владельца (мандат §0 п. 8) исправлен
  `MODS\(3a) VP - EUI Compatibility Files\ImprovedTopPanel\TopPanel.lua`: `os.clock()` → `(os and os.clock() or 0)`
  в строках 13 и 3275 (в Lua игры нет `os`, ошибка обрывала обработчик `SequenceGameInitComplete`); было
  `bfffdd0a…` (сохранено как `TopPanel.lua.bak`), стало `1161b88f…`. Партия на 20 цивилизаций 8 октября:
  32-битный процесс дошёл до 3.6/4 ГБ адресного пространства, интерфейс мерцал — измерено лаунчером
  (`civ5_uiscale.log`); это продуктовое обоснование трека R.
- Полный отчёт по P3.1–P3.3 и ревью — `host/REPORT.md`; evidence — `stand/evidence/`.

## Что лежит вне git (нужно для реальных прогонов)

| Что | Где | Хеш |
|---|---|---|
| stock DLL (установленная = `toolchain/out`) | `C:\Dev\_Personal\_Mods\civ5\toolchain\out\CvGameCore_Expansion2.dll` | `23fb48dd…` |
| plot-init DLL (`host/vp_plot_init.patch`) | `C:\Dev\_Personal\_Mods\civ5-vp-runtime\clang-output\Release\CvGameCore_Expansion2.dll` | `eb49c208…` |
| P15 trace DLL (`host/vp_trace.patch`) | `C:\Dev\_Personal\_Mods\civ5-vp-p15\clang-output\Release\CvGameCore_Expansion2.dll` | `05e6743a…` |
| эталон оригинального клиента (Австрия) | `stand/runs/p15-reference-bundle/` (`provenance.json` kind `independent-original-client`, `decision.log`) | см. REPORT.md P1.5 |
| fixture-сейв Австрии | `stand/runs/20261007-162151-load-1/AutoSave_Initial_0000 BC-4000.Civ5Save` | `664f4120…` |
| Rust 1.99 portable | `C:\Dev\_Personal\_Mods\civ5-p2-rust\runtime\toolchain\rust` (`cargo` не в PATH; сборка — `runtime/README.md`) | — |
| собранный клиент (из текущего `main`) | `runtime/target/debug/civ5-runtime.exe` (сборка: `runtime/README.md`, portable cargo) | — |
| базы | `host/work/modded.db`, `host/work/localization.db` | `91a08161…`, `38fcd7bb…` |
| SQLite 3.7.17 amalgamation (архив, sqlite3.c, sqlite3.h) | `toolchain/sqlite-3071700/` | `022ef41b…`, `38286d91…`, `d00d21c5…`; полные пины и URL в `host/x64_probe.py`, команда загрузки в CONTRACT |

`stand/runs/` — с 9 октября junction на `D:\civ5-runs` (на C: было 100 ГБ за два дня: каждый прогон копирует обе базы).
Чистка 9 октября: удалены 1473 каталога без ссылок; оставлены 126 — `p15-*` (эталон Австрии), fixture-сейв
`20261007-162151-load-1`, каталоги из provenance пинов и всё, на что ссылаются evidence/ревью/HANDOFF (список —
`host/work/runs-keep.json`). `host/work/`: удалены мои `*-review-fable*`/`*-review-probes*` и `runtime-state-validation/`
(старый checkout; воспроизводимо из git); `p3x/final-native`, `p34-*`, `r1/` сохранены.

## Команды

    python host/build.py                                   # хост, LLVM19 + SDK7.0/VC9, как DLL
    python -m unittest stand.test_stand stand.test_pins stand.test_diagnostics stand.test_decision_trace stand.test_session stand.test_city stand.test_policy stand.test_work stand.test_combat stand.test_multi_city stand.test_observation -v
                                                           # pure + реальные P0/P1 (test_stand.RealEngine), ~2 мин
    set CIV5_REAL=1
    set CIV5_DLLS=<stock>;<plot-init>;<p15>
    set CIV5_AUSTRIA_REFERENCE_DIR=stand/runs/p15-reference-bundle
    python -m unittest stand.test_real -v                  # все 8 сценариев: 3 batch + 3 Rust, full vs final-only, ~12 мин
    set CIV5_SESSION_REAL=1 & set CIV5_CITY_REAL=1
    python -m unittest stand.test_session.RealSession stand.test_city.RealCity -v            # негативные сессии, stock
    set CIV5_SESSION_DLL=<plot-init> & set CIV5_POLICY_REAL=1 & set CIV5_WORK_REAL=1 & set CIV5_COMBAT_REAL=1 & set CIV5_DEVELOPMENT_REAL=1 & set CIV5_OBSERVATION_REAL=1 & set CIV5_POLICY_EXPERIMENT=stand/scenarios/tiny_map_policy_completion_plot_init.json
    python -m unittest stand.test_policy.RealPolicy stand.test_work.RealWork stand.test_combat.RealCombat stand.test_multi_city.RealDevelopment stand.test_observation.RealObservation -v

Движок — строго по одному процессу стенда за раз (DLL держит именованный mutex, входы копируются, но сравнения
между прогонами идут по каталогам одного запуска).

Пины: `python stand/pins.py --experiment stand/scenarios/<name>.json --run-dir <отревьюенный прогон> --reviewed-by <кто>`
переснимает `<name>.pins.json`. Переснимать только с прогона, который посмотрели глазами, и никогда — чтобы
«позеленить» упавший прогон: разница с пином = регрессия, пока не доказано обратное.

## Статусы, как их читать

`execution` (стадии, журнал команд, схема) | `pins` (регрессия к отревьюенному прогону на той же DLL/данных) |
`repeatability` (3 свежих процесса, включая сырые хеши map/support) | `trace_repeatability` | `conformance` (только
эталон оригинального клиента) | `coverage`. Любой FAIL — exit 1. Для трёх stock-сценариев `repeatability` может падать
только по `state_hash.map` (ниже), `test_real` принимает ровно это.

## Открытые находки (классификация — мандат §3)

1. `CvPlot::m_iFreeMoveAcross` не инициализируется — legacy-дефект (кат. 3): фикс `host/vp_plot_init.patch`
   входит в наши правила, регрессия по трём свежим процессам; отправить upstream.
2. Guard'ы Rust-сессии содержат условия фикстур, а не законы игры (урон только из боя; research/production обязаны
   продвигаться, `runtime/src/main.rs:486`) — для произвольной партии нужны законные альтернативы или явный
   `unsupported`; не отключать.
3. `stand/decision_trace.py:40-43` молча выбрасывает `P15 rng` строки между решениями (кат. 1, эффекта на текущих
   логах нет).
4. Conformance Австрии к оригиналу: map/support байт в байт после `landmasses`; game/teams/players — PARTIAL;
   по мандату полное совпадение не требуется — остаётся исследовательским результатом.
5. Корпус SQLite P3.2 (строки ошибок, края INT64, `printf`) — документированные различия (кат. 4), не условие продукта;
   версия SQLite — по сопровождению и недоверенным входам.
6. P3.4: `<root>`-символы парсера (кат. 1) — завершить ограниченно (мандат §5).
7. Мелочи: `ICv*` обёртки в error-путях `checkAction` не освобождаются; `test_session.RealSession.
   test_fixed_batch_and_session_share_existing_checkpoints` дублирует `test_real` для `tiny_map_move_turn`.

## Следующие задачи

Проекты заданий — мандат §7 (R1: x64-ядро, сборка и инициализация) и §8 (B1: детерминированный агент на
`player_v1`). Решение владельца (мандат §0): R1 и B1 запускаются **параллельно вручную** (Codex делает → Fable
принимает → владелец решает про merge), без конвейера; `stand/pipeline_queue.json` пуст. Реальные прогоны VP —
по одному и не во время игры владельца (DLL держит именованный mutex; сборка x64 грузит CPU).

## Правила, которые остаются в силе

Не патчить exe и не обходить CEG; игру не запускать самому (in-game проверки — Astra); не трогать установленную DLL,
моды, 4K-лаунчер, шрифты, сейвы (только копии, sha256 в отчёт); VP-изменения — только как минимальный tracked patch
в отдельном дереве; хост никогда не на живой базе; таймаут убивает только своё дерево процессов; no-op только с
причиной в `engine_policy.txt`; «не проверено» писать как NOT RUN/BLOCKED/NOT_CHECKED; push/merge — по отдельной
команде владельца. Автослияние конвейера приостановлено (мандат §9); пины не переснимать, исторические тесты не
ослаблять; изменения VP — только tracked-патчи, эталонная x86-сборка отдельно; Vox Deorum — вне задач.
Установленный набор модов: доказанные дефекты чинятся только по явной просьбе владельца, с `.bak` и sha256 здесь;
установленная DLL — отдельное явное решение на каждую замену.
