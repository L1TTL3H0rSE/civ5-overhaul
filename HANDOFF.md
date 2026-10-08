# Handoff, 2026-10-08 (после P3.4, локальная реализация)

## Состояние

- P3.4 (`codex/P3.4` от `main@30970b9`, исправления ревью `6a50051` + `0399803`): приёмка PASS / инвентарь PARTIAL; x86 174/174 TU и 0 unresolved; x64 172/174, не измерены CvEspionageClasses:7833 и CvTacticalAI:9395; 485 символов = Database 46 + Localization 16 + FireWorks 76 + lua51 42 + CRT 0 + прочие 305, срез DB покрывает 18; ICv 432 метода, 93 реализованы, 204 вызываются без реализации (48 noop +156 unsupported); закрыт пропуск входов: 3848 хешей, 687 реально прочитанных файлов / 697 compile/parse, включая 24 ранее пропущенных; 503 tracked-входа совпали с Git blob/CRLF в каждом запуске; два запуска из чистого коммита и 4 x64-компиляции совпали, 15/15 тестов и аудит PASS, игровых процессов 0; `stand/evidence/p34-x64-inventory.json`, `host/work/p34-prov-final/`, `host/work/p34-prov-repeat/`; локальные коммиты, без push/merge; требуется повторное независимое ревью перед P3.5. SHA256 скрипта (CRLF): `ddfb003b170552af51e5bca7749807fa8ce95cb4c4b18410c85ffbed64330a94`; `p34-prov-final`: result `8d699c866e2f2314f616291425e15a12d7b05e5f7e29f1a503b0f1e70e820fbc`, inputs `1fe00327eb58ad81bc262821a84b89d7654a9edeeea9774f9537b160f98bbc54`; `p34-prov-repeat`: result `8d699c866e2f2314f616291425e15a12d7b05e5f7e29f1a503b0f1e70e820fbc`, inputs `1fe00327eb58ad81bc262821a84b89d7654a9edeeea9774f9537b160f98bbc54`; старый digest 8ed0d984… остаётся неподтверждённым и не переименован; ограничение P3 для demangled reference blocks в symbols() описано в REPORT.
- P3.3: локальная `codex/p33-bind-reset` от чистого `main@07937f4`; production `49f1079`,
  корпус/тесты `0fcc2a4`. Push/merge не выполнялись. Реальный prerequisite-кэш VP проходит через UTF-8
  Bind обеих перегрузок, Reset/TryReset и heap Results на x86 Firaxis и статическом x64 SQLite 3.7.17.
  Однокомандная DB-приёмка: 282 процесса, все 8 gates PASS, first diff null; независимые тесты 19/19 PASS.
  До реализации тот же потребитель явно не линковался на четырёх новых методах. Наблюдения оригинальной
  DLL (включая Reset=false/code8 против TryReset=true/code8 и Close, финализирующий statements) — верх REPORT.
  Исправлено несовпадение STL-настроек DB-потребителя с VP PCH. Заголовки, SQLite, Rust и пины неизменны.
  Helper A: корпус/отрицательные тесты; B: read-only ревью и проверка артефактов, блокеров нет.
  Реальная регрессия: `stand.test_real` 2/2 без SKIP/BLOCKED, 62 процесса, execution/pins/repeatability PASS;
  Австрия 3 batch +3 Rust conformance PASS к сохранённому эталону. Stock-дефект в этом прогоне не проявился,
  но остаётся открытым. Rust не менялся, его fake-наборы повторно не запускались.
  Доказательства: `stand/evidence/p33-database.json`, `host/work/p33/`; измерения и границы — верх REPORT.
  Следующая отдельная задача после согласования — P3.4; x64 backend ещё не подключён к движку.
- Предыдущий этап: `main` = `origin/main` = `051dd2a` (+ ревью `07937f4` сверху): P3.2 `codex/p32-sqlite-parity` от `main@f6483c8`,
  код `f4a7180`, тесты `673424e`. Ревью Fable: прогон воспроизведён (156 PASS), 16 тестов, 20 проб вне корпуса без
  расхождений, `stand.test_real` 16/16 (stock FAIL только по `state_hash.map`, как ожидается).
  SQLite 3.7.17 статически собрана в AMD64 без патча исходника; 156 DB-only запусков PASS, включая
  backend_identity и точные сообщения ошибок. 16 независимых тестов PASS; старый system backend на тех же
  входах даёт FAIL. Из исключений остались pointer_bits/module.
  Доказательства — верх REPORT, `stand/evidence/p32-database.json`.
  Реальная регрессия P3.2: `stand.test_real` 2/2 без SKIP, 62 процесса; execution/pins/repeatability PASS,
  Австрия 3 batch + 3 Rust conformance PASS к прежнему эталону. Stock FAIL не проявился, но не закрыт.
  Rust не менялся; fake-наборы в этом запуске не повторялись по границе задачи.
- При завершении ревью P3.1 `main` = `origin/main` = `58b8096`: P3.1 (`codex/p31-database-slice`: тесты `a24981c`, нативный Database-срез
  `e93437d`, CLI `46cb5c3`/`e391abc`, evidence `d537816`) + ревью Fable `58b8096`. 78 DB-only процессов x86 Firaxis /
  AMD64 system SQLite, 13 тестов; сборка, хеши и границы — верх REPORT и `stand/evidence/p31-database.json`.
  Ревью (верх REPORT): прогон воспроизведён, `stand.test_real` 16/16 PASS на пересобранном хосте, 20 проб вне
  корпуса; срез принят в заявленных границах, найдены расхождения версий SQLite (находка 7 ниже).
- Регрессия P3.1: Rust fake 49+7+10 PASS; `stand.test_real` 2/2 без SKIP (62 headless-процесса).
  Execution/pins PASS; stock city batch снова даёт известный repeatability FAIL только по raw map.
  Австрия: 3 batch + 3 Rust conformance PASS; 3 обратных контроля baseline правильно дают FAIL/exit 1.
  Новых прогонов оригинала нет; журнал — `host/work/p31/real.log`, подробности — верх REPORT.
- До P3.1 `main` = `f58f3a1`: `0ea0b35` (P3.0 + ревью + пины) + Codex `codex/runtime-state-validation` (тесты `b4fcb68`, guard `5124606`,
  docs `62c4a39`) + коммит ревью (фикстуры `-text`, перепин хеша `tiny_hill_capitals.lua`). Ветки `codex/*`, `work/*`,
  `review/*` и worktrees (`civ5-p15-*`, `civ5-p2*-*`, `.codex\worktrees\*`, `host/work/runtime-state-validation/real-checkout`)
  относятся к прежним этапам; их удаление — только по отдельному запросу владельца. Активная ветка P3.1
  и её worktrees/dоказательства в этот исторический перечень не входят.
- Установленная игра не менялась: DLL `MODS\(1) Community Patch\CvGameCore_Expansion2.dll` = наша сборка VP 5.4.6
  (`23fb48dd…`, 2026-10-07 13:24), `config.ini` без AILogging, 10 сейвов в `ModdedSaves\single` целы.
- Полный отчёт ревью и находки — верх `host/REPORT.md`; план — `civ5-plan.md` (таблица P0–P4, «Ближайшие шаги»).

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

`stand/runs/` (~900 каталогов, несколько ГБ) и `host/work/*-baseline/`, `host/work/runtime-state-validation/` — локальные
доказательства; `p15-*` под `stand/runs/` нужны для Австрии, остальное можно чистить.
Фикстуры `host/fixtures/*.lua` теперь `-text` в `.gitattributes`: байты в checkout = байты в git, и пины сценариев
хешируют именно их (раньше `tiny_hill_capitals.lua` после `git checkout` переставал совпадать со своим пином, и Codex
обходил это частной копией).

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

## Открытые находки (по важности)

1. **Stock VP 5.4.6: `CvPlot::reset` не инициализирует `m_iFreeMoveAcross`** (сериализуется, влияет на стоимость хода в
   своей территории). Воспроизводится: разный `state_hash.map` между свежими процессами уже на `snap_initial`
   (`tiny_map_policy_completion`, сегодня и `tiny_map_city_five_turns`). Фикс — `host/vp_plot_init.patch` (1 строка).
   Стоит отправить upstream в VP; до этого новые сценарии пиновать на plot-init DLL.
2. **Закрыто в `5124606`: пропуски Rust state validation.** Checkpoint/close сравнивают полные обязательные
   смысловые корни независимо от player observations; отсутствие combat/city_health больше не отключает проверки.
   HP стороннего юнита при атаке и необъяснённый урон/исчезновение своего юнита на ходе отвергаются по новому
   суффиксу событий. Before/after: 60 прежних ложных PASS стали отказами, 40 прежних отказов и 16 законных
   контролей сохранены на одинаковых входах. Подробности текущих fake/real прогонов — верх REPORT и
   `stand/evidence/runtime-state-validation.json`; сырые хеши и stand-пины не ослаблены. Ревью подтвердило: все
   пять проб (сдвиг юнита на checkpoint, +40 урона на end_turn, +50 стороннему при атаке, пропавший юнит с
   отключёнными/включёнными боевыми секциями) дают `fail` с конкретным путём; fake 49+7+10 и `test_real` на
   свежесобранном клиенте зелёные. Известный предел guard: урон своего юнита без события боя от не-боевых источников
   (fallout, атриция) будет отвергнут — таких фикстур сейчас нет.
3. `stand/decision_trace.py:40-43` молча выбрасывает `P15 rng` строки между решениями (README обещает обратное); на
   текущих логах эффекта нет.
4. P1.5 conformance Австрии: после `--post-load landmasses` блоки map и support совпадают с клиентом байт в байт на ходах
   0 и 1; остаётся PARTIAL по game/teams/players (VP пишет неинициализированные байты/указатели) и по непокрытым
   RNG/AI/Lua. Новых прогонов оригинального клиента не было; для новых сценариев conformance NOT_CHECKED.
5. P3.0 сохраняет x64 link BLOCKED на исходной I386 import library. P3.1 обходит только эту выбранную границу:
   нативное read-only чтение через выбранные методы Database проверено против реальной x86 DLL;
   это ещё не x64-симуляция и не замена полного ABI. `host/x64_probe.py --read-db host/work/modded.db --out <новый каталог>`.
6. Мелочи: `ICv*` обёртки в error-путях `checkAction` не освобождаются; `test_session.RealSession.
   test_fixed_batch_and_session_share_existing_checkpoints` дублирует `test_real` для `tiny_map_move_turn`.
7. **Закрыто в P3.2 (`f4a7180`) в расширенном корпусе:** вместо system SQLite 3.51.1 статически используется
   неизменённая 3.7.17 с семью измеренными опциями; +2^63, большие REAL/sum/text дают тот же INT64_MIN,
   printf отвергается на prepare/1. Пустой/comment-only SQL теперь возвращает false/0 с закрытым соединением.
   Source ID, опции, версия и формулировки ошибок сравниваются без исключений. Совпадение произвольного SQL
   или полного ABI этим не доказано; Bind/Reset остаётся вне среза.

## Следующие задачи: конвейер

Очередь — `stand/pipeline_queue.json` (пачка 1: P3.4 x64-инвентаризация, P3.5 остальные методы Database, P3.6
Localization; полные разделы в `civ5-plan.md`). Запуск: `python stand/pipeline.py` (dry-run: `--dry-run`).
Драйвер: Codex реализует на `codex/<id>` → независимый Codex-ревьюер в `../civ5-review-<id>` пишет
`host/work/pipeline/<id>/review.md` с `VERDICT:` → при PASS драйвер делает ff-merge и push → следующая; стоп после
3 слитых задач (ревью Fable) или по стоп-сигналу (см. план, «Конвейер»). Состояние — `host/work/pipeline/state.json`.

## Правила, которые остаются в силе

Не патчить exe и не обходить CEG; игру не запускать самому (in-game проверки — Astra); не трогать установленную DLL,
моды, 4K-лаунчер, шрифты, сейвы (только копии, sha256 в отчёт); VP-изменения — только как минимальный tracked patch
в отдельном дереве; хост никогда не на живой базе; таймаут убивает только своё дерево процессов; no-op только с
причиной в `engine_policy.txt`; «не проверено» писать как NOT RUN/BLOCKED/NOT_CHECKED; push/merge — по отдельной
команде владельца, кроме веток очереди конвейера: их сливает и пушит драйвер по `VERDICT: PASS` независимого ревью
(решение владельца 8 октября 2026).
