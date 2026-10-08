# Handoff, 2026-10-08 (после Rust state validation и его ревью)

## Состояние

- `main` = `0ea0b35` (P3.0 + ревью + пины) + Codex `codex/runtime-state-validation` (тесты `b4fcb68`, guard `5124606`,
  docs `62c4a39`) + коммит ревью (фикстуры `-text`, перепин хеша `tiny_hill_capitals.lua`). Ветки `codex/*`, `work/*`,
  `review/*` и worktrees (`civ5-p15-*`, `civ5-p2*-*`, `.codex\worktrees\*`, `host/work/runtime-state-validation/real-checkout`)
  больше не нужны — удалять по желанию владельца (`git worktree remove`, `git branch -d`).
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
5. P3.0 — честная, но тавтологичная проба (I386 .lib не линкуется под AMD64); P3.1 (x64-срез Database read-only) не
   начата. `host/x64_probe.py --out <новый каталог>`.
6. Мелочи: `ICv*` обёртки в error-путях `checkAction` не освобождаются; `test_session.RealSession.
   test_fixed_batch_and_session_share_existing_checkpoints` дублирует `test_real` для `tiny_map_move_turn`.

## Следующая задача (одна)

P3.1: минимальный read-only x64-срез Database (open, Execute/Step, typed reads, close) на одинаковых частных копиях
базы, сравнение построчно с настоящей x86-библиотекой через существующий хост. Выбрать границу по `host/x64_probe.py`
(реальный заголовок `CvGameDatabase.h`, импорт `Database::Connection::Execute`); не начинать перенос VP, клиент и
сеть. Приёмка: одна команда, три свежих процесса, одинаковые типизированные строки на `host/work/modded.db` (копия)
для фиксированного набора запросов, отрицательный контроль (повреждённая копия → ошибка, не пустой результат).

## Правила, которые остаются в силе

Не патчить exe и не обходить CEG; игру не запускать самому (in-game проверки — Astra); не трогать установленную DLL,
моды, 4K-лаунчер, шрифты, сейвы (только копии, sha256 в отчёт); VP-изменения — только как минимальный tracked patch
в отдельном дереве; хост никогда не на живой базе; таймаут убивает только своё дерево процессов; no-op только с
причиной в `engine_policy.txt`; «не проверено» писать как NOT RUN/BLOCKED/NOT_CHECKED; push/merge — по отдельной
команде владельца.
