# Работа с проектом

## Текущая работа

2026-11-23, 13:00 MSK owner stop. Work is paused after the current handoff until the owner resumes. The [unit and preview handoff](docs/plans/2026-11-23-playable-unit-figures.md) records real client visibility, the private launcher and the next original Warrior integration. [C12](OPEN-ITEMS.md) tracks the loading screen displaying the gameplay HUD before Continue.

2026-11-23: [Playable 3D and the original map options](docs/plans/2026-11-23-playable-yield-icons.md). Client `2bb706d` passed the full original-menu turn, save and fresh reload. Yield Icons disappear and return at the same camera after loading T130. Resources, grid preference and gameplay state are preserved. The ordinary launcher is `E:/civ5-overnight-20261123/yields-player/Play-T130.ps1`. Use `E:/civ5-preview` for standalone scenes.

2026-11-23: [Connected relief and water](docs/plans/2026-11-23-connected-relief.md). The earlier client at `1f224b8` passed the original T128–T130 save/reload cycle and shows connected hills, smoother water, grounded towns, original city banners and unit selection in Rome. That build first exposed the yield restoration defect addressed above.

2026-11-23: [Playable settlements and C5z acceptance](docs/plans/2026-11-23-playable-settlements.md). The published settlements client at `e850393` completed the original-menu T128-to-T130 cycle with diplomacy, production, movement, fortification, manual save, exit and fresh 3D reload. Its exact save/reload observations match. The stock driver at `2d49550` respects the SaveMenu name limit. The separate T130 visual check shows three façades below Rome's HUD and working city and Warrior selection.

2026-11-23: [3D map and preview handoff](docs/plans/2026-11-23-playable-map-readability.md). T130 has accepted yield sizing, visible forests and viewport-scaled starting zoom. The original Rome banner and Warrior selection work on `3b32334`. Use the [standalone D3D11 preview](client/preview/README.md) for terrain and framing iterations and the real client for original HUD, input and gameplay.

2026-11-23: the [x64 playthrough and local launch command](docs/plans/2026-11-17-overnight-playable-x64.md) record the accepted CL30 R2 playable 3D cycle. The original menus, M and right-click movement, required choices, T130 save and fresh same-mode reload work on the qualified client at `bd59c26`. The corrected C5z driver at `dbd7648` passed its 19 admission checks. The ordinary player launcher also advanced to T131, saved separately and reloaded T131 in a fresh process. The owner resumed local execution on November 22. Keep one heavy workload at a time.

2026-11-10 historical pause: pause after committing and pushing the accepted B14 work. No new development, builds, game/native/GPU runs or agent tasks until the owner resumes. This supersedes the earlier local-execution authorization below. Accepted results and frozen evidence remain preserved.

2026-11-10 owner update: local work and necessary native/GPU/game checks are explicitly resumed; the PC is available for scoped parallel work. This supersedes the November 3 execution freeze below. The goal object's status is unchanged. Preserve one heavy workload at a time, resource guards, frozen evidence and independent acceptance. The model allocation at the end of this file applies to new work.

Earlier accepted scoped result: [CityView production acceptance in B14](docs/plans/2026-11-10-cityview-production-acceptance.md). Original Archer selection, native queue update and cleared production requirement are independently accepted. Full C5z remains open; the model benchmark stays complete.

### Historical November 3 checkpoint (superseded by the update above)

- Фича-фриз восстановлен владельцем 2026-11-03 (решение 187). Goal остаётся на паузе. Разработка клиента, сборки, native/GPU/игровые прогоны запрещены до явного возобновления владельцем.
- Текущий [workflow reset](docs/plans/2026-11-03-workflow-reset.md): инфраструктура реализована, безопасные проверки пройдены. Статус `blocked` — реальный пилот ждёт явного возобновления владельцем. Фича-фриз, запрет сборок и игры сохраняются; игровой goal не возобновляется.
- [Игровой план](docs/plans/2026-11-02-playable-continuation.md) сохранён, статус `blocked` из-за фриза. Последний кандидат tooltip-fixture собран и принят независимо; CPU-процесс завершился с exit 0, его итоговая семантическая приёмка ещё не оформлена. Полный selftest этого кандидата не запускался. Исходники, сборки, результаты и чужие изменения сохранить.
- Сначала читай этот файл и текущий план. История и доказательства — только по нужной области. [PIPELINE.md](PIPELINE.md) описывает кооперацию; [civ5-plan.md](civ5-plan.md), §0, хранит решения владельца.
- Старые записи о снятии фриза или разрешении продолжать не отменяют решение 187. Завершение организационного плана само по себе не снимает фриз и не возобновляет goal.

## Планы без отдельных аппрувов

- Все новые планы и обновления действующих планов пиши на английском: заголовки, цели, границы, шаги, проверки, статусы и итоги. Исторические записи не переводи массово. Общение с владельцем остаётся на русском.
- Для многошаговой работы создавай `docs/plans/YYYY-MM-DD-topic.md`. Мелкая правка внутри текущей задачи не требует нового плана.
- Создавай, уточняй и выполняй планы автономно в пределах запроса владельца. Отдельные approve/select, ревью плана и разрешение каждого шага не нужны.
- План не расширяет полномочия: ограничения ресурсов, сохранность данных, clean room и правила публикации сохраняются.
- Один активный план на связный результат. Независимая параллельная задача допустима в разрешённых границах; укажи владельца и файлы.
- Статусы: `planned`, `active`, `blocked`, `done`, `superseded`. Блокировка содержит причину и условие продолжения.
- План содержит цель, границы, исходное состояние, шаги, проверки, критерии готовности и следующий шаг.
- Обновляй план после содержательного результата, изменения подхода, блокировки и перед передачей работы. Не после каждого вызова инструмента.
- `done` означает выполненные критерии. Завершение процесса, WIP-коммит и совпадение с baseline не означают игровую приёмку.
- Завершённые планы остаются по прежним путям. Активную ссылку обновляй здесь; историю в новые планы не копируй.

## Контекст и Caveman

- Пиши кратко; планы — на английском, общение с владельцем — на русском. Caveman сохраняет английский язык планов, условия, отрицания, единицы, статусы, точные команды и ссылки.
- Текущий план хранит состояние и решения; подробные логи и доказательства остаются по ссылкам.
- Новое сообщение не требует полного повторного чтения. Перечитывай изменённое, утраченное, противоречивое или необходимое для решения.
- Для сжатия выбранного Markdown используй `caveman:caveman-compress` по инструкции установленного плагина. В локальной доработке текст сжимает текущий агент; скрипт готовит вход, проверяет результат и сохраняет файл. Отдельный CLI или API по умолчанию не вызывается.
- Сейчас выбран файл `docs/plans/2026-11-02-workflow.md`; это не разрешение массово отправлять историю и приватные доказательства.
- Сжатие сохраняет резервную копию вне репозитория. После сжатия сравни смысл с оригиналом; не принимай потерянные запреты, условия и критерии.
- Не запускай компрессор после каждой правки. Сначала убери повторения; компрессор нужен при накоплении лишнего текста.
- Недоступный компрессор не блокирует планирование. Отметь ограничение; не подменяй провайдера и не заявляй успешное сжатие.

## Выполнение и проверки

- Используй существующие команды и supervisor. Не создавай копию скрипта под каждый путь или запуск.
- Короткие машинные проверки могут повторяться автоматически. Для тяжёлого повторного запуска назови изменённый вход, новую гипотезу или нерешённый риск.
- Повтор той же ошибки без новых данных требует локализации причины, а не ещё одного полного прогона.
- Независимое ревью существенного кода и приёмки сохраняется. Повторное ревью нужно при изменении, новых данных или открытом риске.
- Полные обязательные проверки выполняются перед заявлением о завершении. Диагностический smoke не заменяет приёмку.
- Не очищай, не stash-ь и не перезаписывай чужие изменения. Не трогай Sunshine, Moonlight и выбранный Tailscale exit node.
- Файлы repomix принадлежат владельцу: `.repomixignore`, `repomix-output.md`, `repomix-stats.txt`, `repo-overview.md` и другие связанные файлы. Не меняй, не удаляй, не добавляй в коммиты и не публикуй их. Они не мешают работе. Для staging выбирай только свои конкретные файлы, без `git add .` или `git add -A`.
- Итог: результат, проверки, ограничения, следующий шаг. Коммит и публикация — в пределах явного разрешения владельца.

## Model and inference allocation

Owner-approved on 2026-11-10. Use this allocation for new work; it changes compute selection, not file ownership, clean-room boundaries, resource limits or acceptance requirements.

| Work | Model | Reasoning effort |
| --- | --- | --- |
| Task coordination and ordinary implementation | `gpt-6.1-sol` | `medium` |
| Complex C++/Lua integration, engine state or save handling | `gpt-6.1-sol` | `high` |
| Independent review of ordinary changes | `gpt-6.1-sol` | `high` |
| Unknown original behavior, unresolved causal analysis, critical safety/correctness review | `gpt-6-astra` | `high` |
| Game-window interaction and visual verification | `gpt-6.1-terra` | `medium` |
| Bounded log extraction and mechanical edits with explicit checks | `gpt-6-luna` | `low`; `medium` if reasoning is needed |
| Process waiting, hashes and deterministic checks | Existing scripts | No model decision |

- Use Standard speed where selectable. Fast/Ultrafast are not defaults; use them only when the owner explicitly prioritizes latency over quota. Do not conflate speed with reasoning effort or claim an unavailable setting was changed.
- Select model and effort explicitly for new delegated work where supported. Give a compact brief with exact inputs, owned files, constraints and acceptance criteria; do not fork the entire conversation by default. Preserve useful running work.
- Escalate for a concrete unresolved question: Sol Medium to High, then Astra High when warranted. XHigh/Max require an identified hard reasoning problem; Ultra is not a default and is not needed merely to retain explicitly scoped parallel work. Record the reason briefly in the existing task checkpoint, without a separate approval workflow.
- One implementer owns the result through required checks and fixes. An independent reviewer checks assumptions, connected consumers and material risks; independence does not require a different model. Repeat review only for changes, new evidence or an unresolved risk.
- Let the existing runner handle deterministic transitions. Read bounded summaries and relevant deltas; inspect full logs only for a concrete question. Root should not duplicate completed worker/reviewer analysis without a new reason.
- When waiting for agents, use `wait_agent(timeout_ms=600000)` (10 minutes). It may return early on an agent update or user input. Do not replace this with repeated status/list calls, short polling, or messages asking whether work is finished. Inspect the result when notified; query sooner only for a concrete blocker, intervention or owner request. A timeout alone is not a reason to repeat analysis or review.
- Keep all mandatory checks and real consumer/visual acceptance. Never replace a measured result with a model verdict, weaken a guard to reduce inference, or infer subscription savings directly from token prices.
- These are repository instructions, not an automatic change to the current chat or global Codex settings. If the requested model/control is unavailable, state the actual choice and use a supported alternative appropriate to the risk.

Basis checked 2026-11-10: [model selection](https://developers.openai.com/api/docs/guides/model-selection), [reasoning controls](https://learn.chatgpt.com/docs/models), [Codex usage and speed](https://learn.chatgpt.com/docs/pricing). This allocation is a project starting point, not a benchmark-proven ranking for Civ5.
