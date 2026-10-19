"""plan_edit147.py -> section 8da (CL19 accepted PARTIAL), decision 143 (CL19 bundle; the worktree-prune accident, recovery, relaunch of C5o/C6k), HANDOFF H1."""
from pathlib import Path
import re

root = Path(r'C:\Dev\_Personal\_Mods\civ5')
p = root / 'civ5-plan.md'
lines = p.read_text(encoding='utf-8').split('\n')
assert not any(l.startswith('### 8da. ') for l in lines)
assert not any(l.startswith('143. ') for l in lines[:1560])
n = next(i for i, l in enumerate(lines) if l.startswith('### 9a. '))
lines[n:n] = """### 8da. CL19 слита (19 октября, утро, PARTIAL): одна таблица контракта возврата по C5p, 20 допусков T129, проба до H130, пакет cl19

Движок на Opus 5.5, 4,8 ч (00:21–05:07). **Таблица возврата в host/CONTRACT.md — одна, 32 строки:** BINARY 14 / CORRECTED 12 / INTERIM 6
(каждая строка CL18 пересмотрена по C5p с ссылкой на её id); таблица dirty 28 BINARY / 9 CORRECTED. Исправлено по C5p: порядок сброса и
коалесценция, ScoreDirty внутри setDirty для true и false, CityInfo подавляет CityScreen, потеря несброшенных бит при смене хода,
InterfaceModeChanged только при смене через вторую очередь, exe не публикует UnitSelectionChanged(true) на UI.SelectUnit,
updateCityScreen → бит 21 при следующем сбросе, поля попапа 16 (Data4 = iFlags, Data5 = 0, Priority 10000), 16 бит makeInterfaceDirty,
UnitSelectionCleared у ClearSelectionList, setCanEndTurn → EndTurnDirty, ворота цикла C5P-SELECT-02. INTERIM: точка выгрузки, межочередной
порядок, слияние не-UI-потока, TURN_STEP, поле 3 SpecificCityInfoDirty, Choice1..3, IsProcessingMessages, постановка Q7. **Семь
аддитивных правок потока** за опциональным экспортом `civ5core_ui_enable_c5p_stream` (без него — поток CL18): биты makeInterfaceDirty,
событие смены режима, ClearSelectionList, записи forwarding selectUnit (bClear из Lua), биты updateCityScreen + SELECTION, новый
`civ5core_ui_flush_dirty`, ворота cycle_frame + UpdateTestEndTurn. **20 допусков пути T129:** Player.GetUnitByID и UI.GetSelectedUnitID
(UnitPanel 486–487), 14 геттеров Unit и 3 Plot ленты (415–481), Player.IsObserver (TopPanel 3183) — 0 отказов в каждом доставленном
кадре и клике пробы. **Проба state19 (ядро 802c7421):** загрузка, кадр R129 (6 180 записей, 4 490 нативов, 0 отказов, TopPanel «Turn:
129»), выбор города через сброс, Library, `civ5core_ui_set_city_screen(0)` после ответа (закрытие exe на SerialEventExitCityScreen —
без него ворота цикла стоят), End Turn → 1002 fortify, CycleLeft → 1758, → 1003, End Turn → T130; одна команда на действие; повтор
равен. Неизменённый клиент — до T129-простоя, затем CycleLeft BLOCKED (клиент не включает поток C5p — C5o). **Регрессии 49 PASS / 0
FAIL / 111 NOT RUN** (одна нативная щель, две партии 02:33–05:03). **Пакет `E:\\civ5-bundles\\cl19`** (civ5core64 802c7421…, host
aad40cd3…, остальное из cl18 по хэшу; 17/17). Ограничения: IncrementFirstTimeSelected (поле сейва) не воспроизведён; цепочки
UnitFlagManager/CityBannerManager пробой не измерены; 21 ожидание памяти в регрессиях (минимум 1 198 МБ внутри процесса). **Моя
приёмка:** конфликт REPORT совмещён; host 67, stand 148, bench 65, play 31 — OK; патчи 11/17; 17 наборов векторов PASS; worktree и
`E:\\civ5-cl19-20261019` удалены (13 внутренних junction'ов сняты).
""".split('\n')
s = next(i for i, l in enumerate(lines) if l.startswith('142. '))
e = next(i for i in range(s, s + 40) if lines[i].startswith('### 1. '))
lines[e:e] = """143. (19 октября, 05:30) **CL19 принята (§8da), пакет cl19 выложен в 05:08.** **Инцидент 05:11 — моя ошибка:** скрипт уборки worktrees
   работал по принципу «всё, чего нет в списке KEEP», а новые worktrees C5o и C6k я в список не внёс — при уборке CL19 он снял их junction'ы
   и снёс оба каталога из-под живых сессий. Ветки целы (codex/C5o — 6 коммитов: выход из CityView внутри ответа Library, отказов 59 → 58
   на cl18, H08 по правилу C4v, P2 сохранён, повтор равен, подготовка M4 — 1/10 ходов; codex/C6k — 0 коммитов, но все скрипты и массивы
   raw16 на E:), данные на E: целы, потерянных незакоммиченных файлов не найдено (остаток дерева C5o побайтно совпал с веткой). Сессии
   остановлены, worktrees восстановлены из веток с junction'ами, **C5o r2 и C6k r2 перезапущены в 05:20 на свежем 5-часовом окне**
   (C5o: слить main, пересобрать на cl19, включить поток C5p по таблице CL19, аудит C5b cl18/cl19, M4; C6k: перепроверить таблицу по
   дампам и коммитить каждый результат). Скрипт уборки переписан: только явно названные цели, защищённый список, отказ при живой сессии,
   ссылающейся на путь. Правило себе: новый worktree → сразу в список, уборка — только по именам.
""".split('\n')
p.write_text('\n'.join(lines), encoding='utf-8')
h = root / 'HANDOFF.md'
l = h.read_text(encoding='utf-8').split('\n')
a0 = 'C5m, C5p, C6j, CL18, C4v, C5n, A6 r5c слиты;'
if a0 in l[0]:
    l[0] = l[0].replace(a0, 'C5m, C5p, C6j, CL18, C4v, C5n, A6 r5c, CL19 слиты;', 1)
else:
    print('skip list')
m = re.search(r'идут CL19 \(движок: сверка контракта возврата с C5p, допуски T129, регрессии\), C5o \(', l[0])
if m:
    l[0] = l[0][:m.start()] + 'CL19 слита (одна таблица возврата 32 строки, 7 правок потока за civ5core_ui_enable_c5p_stream, 20 допусков T129, проба до H130, пакет cl19), идут C5o r2 (' + l[0][m.end():]
else:
    print('skip clause')
h.write_text('\n'.join(l), encoding='utf-8')
print('ok')
