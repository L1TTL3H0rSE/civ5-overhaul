# tools/pipeline — скрипты ведения пайплайна (перенесены из scratchpad Fable 19 октября)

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
