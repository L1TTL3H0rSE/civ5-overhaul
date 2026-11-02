# tools/pipeline — скрипты ведения пайплайна (перенесены из scratchpad Fable 19 октября)

Текущий порядок: [AGENTS.md](../../AGENTS.md) и [план организации](../../docs/plans/2026-11-02-workflow.md).
Фича-фриз сохраняется; команды игровых прогонов ниже не являются разрешением на запуск.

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
