Контрольный прогон без исправления выполнен 07.10.2026, 15:02–15:30 МСК. Отчёт: [report6c.md](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/report6c.md).

**Все семь шагов — PASS.** Forge после обеих загрузок и Monument в новой игре показывают нормальные подсказки. Выход прошёл без диалога ошибки. Обнаружены две отдельные проблемы интерфейса, перечисленные ниже.

1. **PASS — запуск и Mods.** Игра запущена кнопкой PLAY в Steam. Пройдено Main Menu → Mods → Next → Single Player, галочки модов не менялись. Все три перехода Mods → Next за прогон завершились успешно. [6c_00_mods.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_00_mods.jpg).

2. **PASS — первая загрузка QuickSave.** Выбрано сохранение Augustus Caesar, 135 turns, от 06.10.2026 2:58. Карта загрузилась без падения; верхняя панель: Turn 135, 625 BC. Повтор после сбоя не потребовался. [6c_01_loaded.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_01_loaded.jpg).

3. **PASS — Forge в Rome.** После наведения более двух секунд подсказка читается нормально. Первые строки: «LEFT CLICK adds an additional item to the end of the production queue.» и «CTRL + LEFT CLICK adds an additional item in front of the production queue.» Далее: «FORGE», стоимость 161 производства / 140 золота, Maintenance 1, «Built in 0 Cities, Building in 1 City», Science +1, Engineer Slots 1. В списке — «11 Turns». Экран города закрыт. [6c_02_tooltip.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_02_tooltip.jpg).

4. **PASS — без смены ходов.** End Turn не нажимался: сохранение оставалось на ходу 135, новая игра — на ходу 0. Ручные сохранения не создавались, сохранения не перезаписывались и не удалялись.

5. **PASS — повторная загрузка.** После Exit to Main Menu снова пройдено Mods → Next → Single Player → Load Game. Тот же QuickSave загрузился без ошибки. В Rome подсказка Forge нормальная: те же первые строки, стоимость 161 / 140, Maintenance 1 и «11 Turns». [6c_04_reload_tooltip.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_04_reload_tooltip.jpg).

6. **PASS — новая игра и верхняя панель.** После следующего Exit to Main Menu снова пройдено Mods → Next. Параметры: Continents, Duel; остальные оставлены как были — Rome / Augustus Caesar, Immortal, Epic. [6c_05_setup.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_05_setup.jpg). Основан Rome. Подсказка Monument нормальная, начинается теми же двумя инструкциями управления очередью. Далее: «MONUMENT», стоимость 97 производства / 90 золота, «Built in 0 Cities, Building in 0 Cities», «Culture: +2», «Great Work of Art or Artifact slots: 1». В списке — «25 Turns». [6c_05_newgame_tooltip.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_05_newgame_tooltip.jpg). Верхняя панель: Turn 0, 4000 BC; Policies — прогресс 0.00 / 78.00, культура +1.00 за ход; Happiness — 100% (8/0). В подсказке счастья: «7 from Difficulty Level.» и «1 from Local Sources in Cities (Religion, Buildings, etc).» [6c_05_policies.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_05_policies.jpg), [6c_05_happiness.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_05_happiness.jpg).

7. **PASS — выход.** Выполнено Exit to Windows → Yes. Диалог Game Crash не появился. Окно Civilization V исчезло; в Steam снова доступна PLAY. Игра закрыта. [6c_06_closed.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_06_closed.jpg).

Проблемы, от более серьёзной к менее серьёзной:

1. При наведении на пустой круг текущего производства в новом Rome показаны «will be built in 99+ Turns.», «Progress: 0/2,147,483,647» и «No Production». Название предмета отсутствует, отображается предельное целое значение. Это отдельная подсказка пустого производства; подсказка Monument выше корректна. [6c_05_empty_production.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_05_empty_production.jpg).
2. После загрузки QuickSave справа список игроков со счётом и именами накладывается на портреты и другие показатели. Наложение наблюдалось после обеих загрузок; видно на [6c_01_loaded.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/6c_01_loaded.jpg).

Падений на Mods → Next, загрузках и выходе в этом прогоне не наблюдалось. Созданы отчёт и 10 снимков с префиксом 6c_. Проверка проведена через интерфейс Steam и Civilization V; библиотека и настройки модов не изменялись.
