Проверка brief4 выполнена 07.10.2026, 11:35–12:09 МСК, в пределах 50 минут. Отчёт: [report4.md](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/report4.md). Игра закрыта.

1. **PASS — запуск через Steam и Mods.** В Video подтверждено «UI size: 2». Открыт Mods, существующие отметки не менялись. Предупреждение о модах не появилось. Отмечены: «(1) Community Patch (v. 151)», «(2) Vox Populi (v. 17)», «(3a) VP - EUI Compatibility Files (v. 1)», «(3b) 43 Civs Community Patch (v. 1)», «(4a) Squads for VP (v. 1)», «(5) Modpack Maker for VP (v. 1)», «Gedemon's YnAEMP (v. 25)», «InfoAddict (v. 22)». Не отмечены «Ingame Editor (v. 39)» и «Yet (not) Another Earth Maps Pack (v. 22)». После Next конфигурация загрузилась, появилось меню Single Player. Скриншоты: [4_00_ui_size.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_00_ui_size.jpg), [4_00_mods.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_00_mods.jpg), [4_00_mods_bottom.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_00_mods_bottom.jpg), [4_00_mods_loaded.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_00_mods_loaded.jpg).

2. **PASS — первая загрузка QuickSave через Mods.** Выбрано самое новое сохранение в списке: «QuickSave», «Roman Empire - Augustus Caesar», «06.10.2026 2:58», «135 Turns - Current Era: Classical Era». После загрузки и Continue Your Journey появилась карта: «Turn: 135», «625 BC». Аварии не было. Скриншоты: [4_01_save_selection.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_01_save_selection.jpg), [4_01_loaded.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_01_loaded.jpg).

3. **PASS — подсказка здания после первой загрузки.** Открыт Rome, указатель удерживался над Forge более двух секунд. Первая отображаемая строка дословно: «LEFT CLICK adds an additional item to the end»; следующая: «of the production queue.». Далее видны «FORGE», стоимость, «Maintenance: 1», «Science: +1», «Engineer Slots: 1» и эффекты. Подсказка содержательная, не пустая; «99+ Turns» и «1/2,147,483,647» отсутствуют. Экран города закрыт. Скриншот: [4_02_tooltip.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_02_tooltip.jpg).

4. **PASS — три завершения хода.** Начальный ход 135 (625 BC), конечный 138 (550 BC). Трижды нажата Next Turn; ожидающим приказа юнитам дано Do Nothing. Торговые диалоги закрывались Refuse, диалог Казимира — первым ответом «Sorry, we prefer to go it alone.» и затем Back. Для события «Event in Antium: Floods» выбран первый вариант «Endure the floods.» и OK. На ходу 138 закрыты уведомления, при требовании исследования выбран верхний доступный вариант «Drama and Poetry». Переходы завершились без аварии. Скриншот: [4_03_turns.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_03_turns.jpg).

5. **FAIL — повторная загрузка; NOT DONE — подсказка после неё.** Через игровое меню выполнен Exit to Main Menu без сохранения. В том же процессе открыт обычный Single Player → Load Game, выбран тот же QuickSave с датой 06.10.2026 2:58 и 135 ходами. Повторного входа в Mods на этом шаге не было, согласно маршруту brief4. Во время «Configuring Game Data... Please Wait.» появился «Game Crash». Карта не появилась, поэтому оценить подсказку после повторной загрузки невозможно. Скриншоты: [4_04_reload_selection.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_04_reload_selection.jpg), [4_04_reload_crash.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_04_reload_crash.jpg), [4_04_reload_crash_dialog.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_04_reload_crash_dialog.jpg). Файл 4_04_reload_tooltip.jpg не создан: соответствующего экрана не было.

   Основные строки диалога дословно:

   > The game has crashed for an unknown reason.
   > Exception: 0xe06d7363 (Unknown Exception)
   > Location (in file): KERNELBASE.dll+0x0016a2d4
   > Location (live memory): 0x77a8aed4+0x0016aed4
   > Time: 11:58:46 07/10/2026
   > Minidump: CvMiniDump_20261007_115846_5.4.6-0-g17d682767_Release.dmp
   > DLL-Version: Release-5.4.6-0-g17d682767 Clean

   Полный диалог сохранён на скриншоте. Упоминание ограничений памяти в нём не устанавливает причину этой аварии. После OK процесс завершился.

6. **PASS по целевому критерию подсказки — новая игра; обнаружены отдельные дефекты интерфейса.** После аварии игра заново запущена через Steam. Single Player → Set Up Game: «Map Type: Continents», «Map Size: Duel». Остальные предложенные параметры оставлены: Augustus Caesar — Rome, Immortal, Epic. Основан Rome, открыт экран города, выполнено наведение на Monument более двух секунд. Подсказка proper по определению brief4: название и эффекты есть, пустоты и «99+ Turns ... Progress: 1/2,147,483,647» нет. Первая строка: «Add an additional item to the end of the». Начальный текст полностью: «Add an additional item to the end of the production queue (up to six items). Only one item at a time will be produced.». Далее видны «MONUMENT», «Culture: +2», «Maintenance: -1», стоимость 60 производства / 380 золота и описание эффекта. Однако присутствует строка «TXT KEY EUI BUILT IN X CITIES» — в таком виде она отображается на экране. На верхней панели также сохранялись «Policies: OFF», «Happiness: OFF», «000 (+000)» и отсутствовал номер хода. Скриншоты: [4_05_newgame_setup.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_05_newgame_setup.jpg), [4_05_newgame_tooltip.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_05_newgame_tooltip.jpg), [4_05_newgame_hud.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_05_newgame_hud.jpg). Из-за аварии это проверка в новом процессе, а не проверка сохранения состояния интерфейса после повторной загрузки.

7. **PASS — выход в Windows.** Нажаты Esc → Exit to Windows → Yes, без сохранения. Окно игры исчезло из списка окон; в Steam снова показана кнопка «PLAY». Скриншот: [4_06_closed.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/4_06_closed.jpg).

Ручных сохранений, перезаписи или удаления сохранений не выполнялось. Отметки модов и UI size не менялись. Созданы только этот отчёт и 15 скриншотов с префиксом 4_ в заданной папке. Игровые скриншоты получены инструментом в размере 2559×1439, поэтому они не являются снимками 3840×2160 для оценки резкости пиксель в пиксель.

Проблемы, от наиболее серьёзных:

- **Высокая:** повторная загрузка QuickSave через обычное Single Player → Load Game завершилась аварией до карты. Первая загрузка через Mods была успешна. Это наблюдаемая разница маршрутов; причина сбоя не установлена.
- **Средняя:** в новой партии верхняя панель показывает «Policies: OFF», «Happiness: OFF» и «000 (+000)», номер хода отсутствует. Состояние сохранилось после основания города и закрытия его экрана.
- **Средняя:** в загруженном QuickSave справа накладываются два списка лидеров/очков; имена, числа и значки перекрываются. Видно на снимках первой загрузки и хода 138.
- **Низкая:** в подсказке Monument отображается «TXT KEY EUI BUILT IN X CITIES» вместо нормальной фразы.
- **Низкая, визуальное наблюдение:** у ряда круглых значков ресурсов на карте заметны тёмные прямоугольные подложки. Без эталонного изображения принадлежность этого эффекта масштабированию не установлена.
