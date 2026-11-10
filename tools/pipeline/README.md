# tools/pipeline — скрипты ведения пайплайна (перенесены из scratchpad Fable 19 октября)

Текущий порядок и ссылка на действующий план: [AGENTS.md](../../AGENTS.md).
Фича-фриз сохраняется; команды игровых прогонов ниже не являются разрешением на запуск.

## Fixed tooltip delivery route

`tooltip_delivery.py` owns one route: preparation → fresh build → private gate preparation →
CPU → complete selftest → 707 vectors → M1 → SV → M2. It has no configurable command graph,
cache, daemon or per-phase approval loop. External historical helpers remain unchanged.

Fresh preparation pins the Python running `manifest` and PowerShell 7 found on PATH
(or `--powershell <exe>`). Use `manifest --bundle-dir <existing-cl30-r1-directory>`
when the verified bundle is on another drive; its approved digest and 18-file verification remain required.

Safe infrastructure check during the freeze:

```text
python -B -m unittest discover -s tools/pipeline -p test_tooltip_delivery.py -v
```

The tests use temporary fixture files and harmless Python children. On Windows they exercise
real Job Objects: resource/conflict/pause stopping of an owned child and grandchild, survival
of an unrelated process, observer recovery and kill-on-close after supervisor loss. Resource
samples and conflict triggers are directed test inputs; no game, compiler or GPU is launched.

After explicit owner resumption, generate one immutable description from the existing reviewed
source inventory/review and current P/G reference artifacts. Paths below are arguments, not
instructions to execute while frozen:

```text
python -B tools/pipeline/tooltip_delivery.py manifest --source-inventory <actual-inventory.json> --source-review <independent-review.json> --run <fresh-report-directory> --name tooltip-candidate-01
python -B tools/pipeline/tooltip_delivery.py run <fresh-report-directory>/manifest.json --execute-after-owner-resumption
python -B tools/pipeline/tooltip_delivery.py observe <fresh-report-directory>/manifest.json
python -B tools/pipeline/tooltip_delivery.py pause <fresh-report-directory>/manifest.json
```

For the retained tooltip-fixture pilot, add `--retained` and use `--name tooltip-fixture-01`.
This imports only its exact P/B/GP/CPU artifacts, verifies source/build/independent-review and
resource bindings, and stops for the outstanding CPU semantic review. It never treats the
retained CPU exit code as completed acceptance. Fresh mode requires absent source output,
data and saves, and always performs a fresh build. No object reuse is claimed.

The manifest freezes code, source, interpreter, baseline and helper snapshot identities before
execution. Phase commands and subsequent output bindings are generated automatically. Changed
source/binary/profile/fixture inputs stop dependent work; expected hashes are never refreshed
in place. Each phase has immutable result JSON and artifact snapshots, while `report.json` is
the single current result: commands, hashes, raw inherited failures, differences, timing,
decisions, blockers and outstanding requirements. `FIRST_SIX_MACHINE_COMPLETE` is preliminary
qualification; independent final acceptance, M3, ordinary/manual reload and full live3D
C5z/save/camera/visibility/T140/LA1 acceptance remain explicit outstanding work.

The runner preserves 8 GiB/process, 6 GiB commit headroom, C:30 GiB/D:100 GiB free floors,
the 100 GiB retained envelope with a 5 GiB forecast reserve, and one owned workload.
Historical source/output/junction/save/evidence and toolchain guards are consumed from frozen
helper/plan snapshots. Their expected identities are not reconstructed or edited between phases.

Routine exact comparisons continue without model decisions. The native raw artifact set,
diagnostics and PNGs must match the accepted display-init baseline, except explicit path and
qualified DISK diagnostic normalization. Context failure ledgers, M2 core/focus/teardown,
vector accounting and inherited SV outcome identities cannot be waived. New diagnostic,
tree or visual differences stop at `REVIEW_REQUIRED`; incomplete outputs or resource failures
stop as failures. An independent reviewer supplies a single bundle, passed with `run --review`:

```json
{
  "candidate_id": "<manifest candidate_id>",
  "run": "<exact manifest run>",
  "worker": "implementer",
  "reviewer": "independent reviewer",
  "phases": {
    "selftest": {
      "result_sha256": "<immutable results/selftest.json hash>",
      "differences": ["<exact reported difference>"],
      "decision": "ACCEPT",
      "reason": "<classification of these exact artifacts>"
    }
  }
}
```

This is an exception binding, not a generic REVIEWED flag or permission to skip a gate.
A changed result/candidate invalidates it. A pause file remains until the owner explicitly
resumes; remove only that named file after resumption. Observation timeouts require `observe`,
not another launch. A live owner or remaining owned process blocks duplication. Unknown/partial
attempts and failures stay intact and cannot be restarted in place: diagnose, review the changed
input and create a fresh run. The runner never stops a foreign PID.

Timing distinguishes wall time, measured phase time and unallocated time; the latter is not
claimed as coordination overhead. Automatic transitions record zero intermediate decisions;
review exceptions record reviewer/reason/result identity. No quota polling is performed.
The infrastructure tests do not prove the post-resumption pilot or lift the feature freeze.

## Повторяемый запуск C2 vectors

Используйте существующий `client/tools/run_vectors.py`, без копии скрипта под каждый запуск.
После снятия фриза — внутри действующего supervisor с прежними проверками ресурсов и входов:

```text
python client/tools/run_vectors.py --client <client.exe> --profile <profile.json> --install <game-directory> --mods <mods-directory> --output <new-results-directory> --timeout 600 --quiet
```

`--output` требует новый каталог и сохраняет stimuli, результаты, stderr, `summary.json` и `run.json`.
`--quiet` выводит одну JSON-строку со статусом, счётчиками, ошибкой входов и ссылкой на доказательства.
В `run.json` записаны команды, коды выхода и SHA256 runner, клиента, профиля, спецификаций и выходных логов.
Полный запуск по-прежнему требует 707 исходов в 27 семействах. `--family` — диагностическое подмножество.
`CHECKS_PASSED` относится только к выбранной проверке; игровая приёмка явно `NOT_ASSESSED`.
Код выхода 0 — проверка пройдена, 1 — несовпадения/неполный набор, 2 — изменившиеся входы.
Последний код останавливает прежние потребители, допускающие 0/1 ради учёта несовпадений.

`--timeout` ограничивает один дочерний процесс на семейство. Общий deadline, Windows Job,
контроль потомков, commit/RAM, диска и неизменности остальных входов остаются у внешнего supervisor.
При таймауте текущая семья получает FAIL, частичный вывод сохраняется; следующие семьи проверяются
в пределах общего deadline. Таймаут не запускает повтор. По умолчанию каталог и подробный stdout прежние.

Проверка runner без клиента, игры, GPU и fixtures владельца:

```text
python -m unittest discover -s client/tools -p test_run_vectors.py -v
```

## Исторические средства кооперации

| Скрипт | Назначение |
|---|---|
| `launch_claude.py <TASK> <worktree>` | безголовая сессия Claude Code (Opus 5.5) с брифом `host/work/pipeline/<TASK>/brief.txt`; пишет `impl.pid/.log` |
| `launch.py <TASK> <worktree> [brief] [flags]` | сессия Codex (`codex exec`); для Astra добавить `--enable computer_use`, запускать из главного репозитория |
| `myjob.py <pid>` | проверка, что сессия вне job-объекта запускающего (`in MY job: False`) |
| `union_report.py <file>` | конфликт HANDOFF/REPORT → объединение (наше, затем их) |
| `merge_cv.py <file>` | конфликт `client/tools/contract_vectors.py` → объединение наборов (`choices`) |
| `prune2.py --run <worktree…>` | уборка только названных worktrees слитых задач (снимает junction'ы, защищает живые сессии) |
| `freeze.py suspend|resume <pid>` | заморозка/возобновление дерева процессов сессии (5-часовое окно); resume столько же раз, сколько suspend |
| `codex_limit.py` | недельный процент и баланс кредитов Codex из журнала сессий |
| `elev.py <pid…>` | не повышен ли процесс (Steam должен быть без прав администратора для Astra) |
| `expand_pf.py [MB]` | принудительное расширение pagefile Z: (решение 118) |
| `disk_guard.py <roots-file>` | страж диска для живых сессий (PID'ы через пробел в `guard-roots.txt`) |
| `commit_gap.ps1` | трекер разрыва commit каждые 5 минут (`commit_gap.jsonl`) |
| `pipes.py` | список именованных каналов Codex/Computer Use |
| `plan_edit_template.py` | шаблон правки плана: раздел перед `### 9a. `, решение после предыдущего номера, H1 HANDOFF |

Пути в скриптах рассчитаны на `C:\Dev\_Personal\_Mods\civ5` и `E:\`. Порядок приёмки задачи — HANDOFF.md, раздел «Handoff для Astra».
