# Handoff, 2026-10-09 (R1 слита: инициализация x64 до CacheResults, PARTIAL)

**V1, 9 октября — DONE, `codex/V1`.** Разобраны 149 кандидатов: 115 без явной инициализации,
18 хвостов массивов, 16 несериализуемых предупреждений; 10 исправлены, 135 категория 4,
четыре сетевых/replay-поля категория 5 с отдельными следующими пробами. Аудит: 141 класс,
3 065 ссылок сериализации; LLVM19 clang-tidy 172 TU, семь pure-тестов PASS. Патч
`host/vp_state_init.patch` — десять присваиваний с причинами, включает plot-init; source commit
`8bf6999f` в `C:/Dev/_Personal/_Mods/civ5-vp-v1` (`codex/V1`), реализация `4e4341f`.
DLL `host/out/v1/CvGameCore_Expansion2.dll` (I386, ≤4 jobs), SHA256
`08310d6397e54d9ecc6fa26866cdd55a0a3b29213abea5c8dd8bc1253ccf4014`.
Before: три stock-сценария ×3 PASS; исторический map FAIL не воспроизвёлся в единственной серии,
raw players расходился. After: все восемь ×3 PASS execution/исходные pins/raw map; raw players
тоже совпал во всех checkpoints. Исключение STOCK_MAP_DEFECT для fixed DLL не требуется и оставлено
без изменений. Полный `python -m unittest stand.test_real -v`: два метода PASS без skips,
62 процесса (48 batch/Rust +14 full/final) на исторических stock/plot-init/P15; V1 отдельно
проверена через копии метаданных с её SHA, без изменения семантических ожиданий. Австрийский эталон
не менялся. В полном suite stock city batch воспроизвёл raw-map FAIL (одна тройка); тест
принял его через прежний STOCK_MAP_DEFECT. У V1 все 24 повтора строгие PASS.
Факты/команды/ограничения — `stand/evidence/v1-state-init.json`, исходный аудит и логи —
`stand/evidence/v1-state-audit.zip`, upstream-текст — `mods/upstream/vp_state_init.md` (PR не открыт).
Старые сохранения не очищаются; побайтовая стабильность всего game/teams не заявлена. Игра не
запускалась; process gate соблюдён, защищённые входы не менялись, push/merge не выполнялись.

**R3, 9 октября — PARTIAL: интерактивная приёмка и pins PASS, финальная регрессия FAIL.** В `codex/R3`:
`1682c76` stdio `--interactive`, `074e7c8` engine-backed choices/mandatory v2, `809dc27` terminal с
фактами движка, `de5b664` подключение B1, `d7c49b4` аудит закрытых observer-слотов. Два свежих эпизода
`stand/bench/r3-1`, `r3-2`: по 30 ходов, 187 команд, 0 отказов, конец `turn_limit`, terminal `alive`,
побайтно одинаковые step-журналы (`367d574f…`). Отдельный реальный отказ research с причиной позволил
продолжить ту же сессию: found и close PASS. 12 файлов v1 побайтно совпали с прежним host. Исходные
49+7+10 Rust fake и новые 9+5 PASS; 40 Python boundary/agent/stand и 35 прежних runner/pins/diagnostics PASS. Все прежние guard'ы сохранены;
пины/фикстуры не менялись. Перед каждым x86 запуском tasklist; открытая игра и чужие x86-прогоны
ожидались, игра не запускалась. `stand.test_real`: один serial-запуск, 1 PASS/1 FAIL без пропусков, 48 fixed-action
прогонов с execution/pins PASS и 14 full/final контролей PASS; все 62 запуска прошли tasklist gate.
FAIL на строке 76: stock `tiny_map_city_five_turns`, между batch/session отличаются только
`state_hash.map` в 9 снимках; существующее исключение для stock покрывает повторы внутри режима,
но не межрежимную проверку. Эталоны и проверки сохранены, повторный real-запуск не делался.
Доказательства — `stand/evidence/r3-interactive.json`, верх `host/REPORT.md`; реальные победа/поражение
не проверены, ограничения прежних gameplay guard'ов остаются. Только локальные коммиты, без push/merge.

**B1, 9 октября — PARTIAL, ветка `codex/B1`, реализация `1848955`.** Добавлены детерминированный Python-агент,
проверка точных ключей/типов до передачи входа процессу и `stand/bench/run_episode.py`, использующий существующий
stand/Rust для bootstrap. 30 тестов PASS (17 новых + 13 session/observation). Эпизоды `stand/bench/b1-1` и `b1-2`
с N=30/K=12 и `--observe-players 0,1` закончились `stuck` на ходе 0: по 0 отправленных команд агента и отказов
host, побайтно одинаковые журналы остановки. В каждом три успешные checkpoint-only Rust-сессии; это **не приёмка
30 ходов**. Буквальный запрет чужих ID останавливает передачу уже начального легального контакта варваров 63
(нужно уточнить, разрешены ли видимые/встреченные чужие сущности `player_v1`). Независимый блокер: Rust заранее
читает весь `--actions`, внешнего пошагового входа нет. Заявки треку R: R-B1-01 интерактивный Rust observe/act/close
с сохранением guard'ов; R-B1-02 видимые варианты research/production/policy; R-B1-03 явный terminal/defeat.
Host/VP/Rust, фикстуры и пины не менялись; перед каждым x86 запуском проверен tasklist, игра не запускалась.
Доказательства и полные SHA — `stand/evidence/b1-bench.json`, ограничения — `stand/bench/README.md`, верх
`host/REPORT.md`. Политика отказа: завершить эпизод, без повторов/случайного автодействия. Живой LLM не запускался.

**R1 продолжено вручную по явному разрешению владельца: код 60d3dd4, отдельное VP-дерево c4be938, обе ветки codex/R1.** WorldBuilder-глобалы изолированы; настоящий ICvWorldBuilderMapLoader::Preload для .civ5map пишет символ и завершает процесс с 78. Все 173 VP TU пересобраны (≤4 jobs); host/VP/собственная общая r1_sqlite.dll — AMD64. Последний запуск прошёл загрузку DLL, контекст, обе БД, узкий bootstrap Localization и CvGlobals::Init, дошёл до CacheResults: отказ ?Bind@Results@Database@@QEAA_NHH@Z (99,375 записей, 4 ICv callback). Bind(int) уже реализован и проверен нативно, но следующий символ на текущей сборке ещё не измерен. DoGameStarted не достигнут; два свежих совпадающих журнала текущей сборки пока NOT_RUN. Четыре проверки и --db-read финального хоста прошли; x86 host preprocessing и 3,063 файла эталона неизменны. Семь hunks с причинами — host/vp_x64.patch; последовательность отказов/ошибок, точные хеши разных сборок и ограничения — верх host/REPORT.md, stand/evidence/r1-x64-*.

**Проверка Fable 2026-10-09 (игра закрыта):** финальные бинарники R1 прогнаны дважды — журналы идентичны (103 947 записей,
`29d90d00…`), `Bind(int,int)` пройден, следующий отказ — `Localization::Lookup(const char*)`;
`stand/evidence/r1-x64-final-check.json`. Слито в `main` по решению владельца. Следующая итерация R1 — адаптер `Lookup`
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

Идут вручную (Codex → приёмка Fable → merge по результату): R1 (x64-ядро, итерация 3, `codex/R1`), R3 (интерактивная
граница по запросам B1, `codex/R3`, мандат §8a), U1 (правки установленных модов: YnAMP TSL-пул и двойная панель цив,
`codex/U1`, патчи в `mods/`), V1 (аудит неинициализированных сериализуемых полей VP, `codex/V1`, патч
`host/vp_state_init.patch`, фикс-дерево `civ5-vp-v1`). B1 слита (`901ca92`): агент/раннер готовы, эпизод ждёт R3. Решение владельца (мандат §0): R1 и B1 запускаются **параллельно вручную** (Codex делает → Fable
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
