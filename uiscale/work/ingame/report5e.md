Отчёт 5e — [report5e.md](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/report5e.md). Проверка 07.10.2026, 13:24–14:02 МСК.

Вылет на Mods → Next не воспроизвёлся: все три прохода завершились успешно. QuickSave загрузился дважды, выполнены три хода, новая партия создана. Основные проверки всех семи шагов — PASS. Обнаружены два дефекта интерфейса, перечисленные в конце.

1. **PASS — запуск и активация модов.** Игра запущена кнопкой Play в библиотеке Steam. Выполнено Main Menu → Mods → Next → Single Player. Галочки модов не менялись. После конфигурации открылось меню игры с модами; аварийного закрытия не было, повторный запуск не потребовался. Снимки: [5e_00_mods.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_00_mods.jpg), [5e_00_configuring.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_00_configuring.jpg), [5e_00_mods_ready.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_00_mods_ready.jpg).

2. **PASS — загрузка QuickSave.** Через Single Player → Load Game выбран QuickSave: «Roman Empire - Augustus Caesar», «06.10.2026 2:58», «135 Turns - Current Era: Classical Era». Карта загрузилась, верхняя панель показывает «Turn: 135 625 BC». Ошибок и аварийного закрытия не было. Снимок: [5e_01_loaded.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_01_loaded.jpg).

3. **PASS — подсказка Forge.** Открыт Rome, указатель удерживался над Forge более двух секунд. Подсказка читаемая, название и параметры здания отображаются корректно. Первые две инструкции, с объединёнными переносами строк:

   > LEFT CLICK adds an additional item to the end of the production queue.
   >
   > CTRL + LEFT CLICK adds an additional item in front of the production queue.

   Далее видны «FORGE», «Built in 0 Cities, Building in 1 City», «Science: +1», «Engineer Slots: 1». Стоимость — 161 производства / 140 золота, содержание — 1 золото; в списке — «11 Turns». Сырых ключей локализации в подсказке не обнаружено. Экран города закрыт. Снимок: [5e_02_tooltip.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_02_tooltip.jpg).

4. **PASS — три завершения хода.** Последовательность: **135 → 136 → 137 → 138**, даты **625 BC → 600 BC → 575 BC → 550 BC**. Торговые предложения Attila, Catherine и Enrico Dandolo отклонены кнопкой Refuse. В диалоге Casimir выбран первый вариант: «Sorry, we prefer to go it alone.». В событии наводнения Antium выбран первый вариант «Endure the floods.». Уведомления закрыты, приказ ожидающим юнитам пропустить действие отдан. После третьего хода верхняя панель показывает «Turn: 138 550 BC»; четвёртый ход не завершался. Зависаний и ошибок не было. Снимок: [5e_03_turns.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_03_turns.jpg).

5. **PASS — повторная загрузка и подсказка.** Выполнено Esc → Exit to Main Menu → Mods → Next → Single Player → Load Game. Загружен тот же QuickSave Augustus Caesar, 135 ходов. Карта снова открылась на «Turn: 135 625 BC». В Rome подсказка Forge после наведения исправна: «FORGE», «Built in 0 Cities, Building in 1 City», стоимость 161 производства / 140 золота, содержание 1, «Science: +1», «Engineer Slots: 1». Значения совпадают с первой загрузкой. Снимок: [5e_04_reload_tooltip.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_04_reload_tooltip.jpg).

6. **PASS — новая партия и подсказка здания; дополнительный дефект пустого производства описан ниже.** После Exit to Main Menu снова выполнено Mods → Next → Single Player → Set Up Game. Проверены Continents и Duel; остальные исходные параметры не изменялись: Augustus Caesar / Rome, Immortal, Epic. Новая партия загрузилась, основан Rome на ходу 0. Снимок настроек: [5e_05_setup.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_05_setup.jpg).

   Подсказка Monument после наведения более двух секунд исправна. Видны «MONUMENT», «Built in 0 Cities, Building in 0 Cities», «Culture: +2», «Great Work of Art or Artifact slots: 1». Стоимость — 97 производства / 90 золота; в списке — «17 Turns». Снимок: [5e_05_newgame_tooltip.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_05_newgame_tooltip.jpg).

   Верхняя панель после основания города: «Turn: 0 4000 BC»; культура / Policies — +1, рядом 78. Подсказка содержит «Progress towards SOCIAL POLICY», прогресс 0.00 / 78.00 и «Culture Per Turn.» со значением +1.00. Happiness — «100% (8/0)»; в городе Happiness 8, Unhappiness 0. Подсказка счастья начинается «Your approval rating is at least 50%.». Надписей Policies OFF, Happiness OFF и сырых ключей локализации в проверенных элементах нет. Снимки: [5e_05_policies.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_05_policies.jpg), [5e_05_happiness.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_05_happiness.jpg).

7. **PASS — завершение игры.** Выбрано Esc → Exit to Windows → Yes без сохранения. В 14:02 МСК окно Civilization V отсутствует в списке окон, Steam показывает кнопку Play. Снимок: [5e_06_closed.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_06_closed.jpg).

Запуск выполнен только через Steam; обе загрузки и новая партия — через Mods. Моды и настройки не менялись. Ручное сохранение, перезапись и удаление сохранений не выполнялись. Окон ошибок не появлялось. Созданы только этот отчёт и 13 снимков с префиксом 5e_ в указанной папке. Лимит 50 минут соблюдён.

Обнаруженные проблемы, от более серьёзной к менее серьёзной:

1. **Наложение элементов списка цивилизаций справа.** На карте загруженной партии таблица имён и очков перекрывает вертикальный список портретов, значков и чисел. Некоторые подписи и числа накладываются друг на друга. Видно после первой загрузки, на ходу 138 и после повторной загрузки. Примеры: [5e_01_loaded.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_01_loaded.jpg), [5e_03_turns.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_03_turns.jpg). Причина по интерфейсу не установлена.

2. **Некорректная подсказка пустого производства в новом Rome.** До выбора производства подсказка показывает «will be built in 99+ Turns.», «Progress: 0/2,147,483,647» со значком производства и «No Production». Название строящегося объекта отсутствует, срок и предельное число вводят в заблуждение. Подсказка самого Monument при этом исправна. Снимок: [5e_05_empty_production.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5e_05_empty_production.jpg).
