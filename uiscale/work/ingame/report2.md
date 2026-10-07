Отчёт сохранён: [report2.md](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/report2.md). Игровая проверка: 07.10.2026, 10:56–11:10 МСК, в пределах 50 минут.

**Результат:** QuickSave дважды вызвал аварийное завершение до появления карты. Новая партия запустилась, город основан; подсказка здания содержательная, но с необработанным текстовым ключом. Игра закрыта.

1. **FAIL — загрузка сохранения.** Все три запуска выполнены кнопкой Play в библиотеке Steam. В Video подтверждено `UI size: 2`; настройки не менялись. В списке `Sort by Last Modified` первым выбран `QuickSave`: `Augustus Caesar - Roman Empire`, `06.10.2026 2:58`, `135 Turns - Current Era: Classical Era`. После Load Game в обеих попытках появился экран `Configuring Game Data... Please Wait.`, затем диалог `Game Crash`: в **10:59:44** и **11:03:14**. Карта не появилась. После первого сбоя игра запущена заново через Steam, повторно выбран тот же QuickSave; после второго сбоя выполнен новый запуск для шага 6. Снимки: `2_00_ui_size.jpg`, `2_00_save_selection.jpg`, `2_01_crash.jpg`, `2_01_crash_dialog.jpg`, `2_01_retry_crash.jpg`, `2_01_retry_crash_dialog.jpg`. Снимка `2_01_loaded.jpg` нет, поскольку загрузка не завершилась.

2. **NOT DONE — город в сохранении.** Из-за сбоя шага 1 открыть город и проверить исходную подсказку невозможно. `2_02_tooltip.jpg` не создан.

3. **NOT DONE — три хода.** End Turn в сохранённой партии недоступен: карта не загрузилась. Номера ходов до/после на игровой панели не получены. Число 135 прочитано только в описании сохранения и не подтверждает выполнение ходов. `2_03_turns.jpg` не создан.

4. **NOT DONE — выход из загруженной партии в главное меню.** Обе попытки закончились аварией раньше этого шага.

5. **NOT DONE — повторная загрузка в том же процессе.** Повторная попытка шага 1 была после перезапуска приложения и не заменяет эту проверку. Подсказка после выгрузки партии не проверена; `2_04_reload_tooltip.jpg` не создан.

6. **FAIL — дефект текста подсказки; запуск новой партии и основание города выполнены.** После третьего запуска открыт Single Player → Set Up Game. Изначально стояла `Giant Europe.Civ5Map`, Huge; размер этой карты не открывался. Выбрана стандартная `Continents`, затем минимальный доступный размер `Duel`: `2 players with 4 City States.` Остальные показанные настройки сохранены: Augustus Caesar/Rome, Immortal, Epic. Нажаты Start Game → Begin Your Journey → Found City; основан Rome. В открывшемся городе список производства находился слева. После наведения на Monument более двух секунд сохранён `2_05_newgame_tooltip.jpg`; настройки партии — `2_05_newgame_setup.jpg`.

   Первая строка подсказки: **“Add an additional item to the end of the”**. Полное вступление: “Add an additional item to the end of the production queue (up to six items). Only one item at a time will be produced.” Далее присутствуют `MONUMENT`, `Culture: +2`, `Maintenance: -1`, стоимость и описание: “The Monument increases the Culture of a city, speeding the growth of the city's territory and the civilization's acquisition of Social Policies.” В цитате описания опущена графическая пиктограмма перед Culture.

   Подсказка не пустая, название и эффекты есть; `99+ Turns` и `Progress: 1/2,147,483,647` не появились. Однако отдельной строкой отображается **`TXT_KEY_EUI_BUILT_IN_X_CITIES`**. В верхней панели также видны `Policies: OFF`, `Happiness: OFF`, `000 (+000)`; номер хода не отображается. Эта новая партия создана в свежем процессе, поэтому результат не проверяет ошибку после выгрузки предыдущей партии.

7. **PASS — выход в Windows.** Город закрыт кнопкой Return, затем Esc → Exit to Windows → Yes. Подтверждение: “This will close Civilization V without saving your game. Are you sure you want to do this?” После выхода окна Civilization V и Game Crash отсутствуют, Steam снова показывает Play. Снимки: `2_06_exit_confirmation.jpg`, `2_06_closed.jpg`. Ручное сохранение, перезапись и удаление сохранений не выполнялись.

**Точные цитаты ошибок.** В обоих диалогах:

> The game has crashed for an unknown reason.

Диалоги также содержат общее предупреждение:

> Exhaustion of memory address space may cause crashes.

Одинаковые диагностические поля:

```text
Exception: 0xe06d7363 (Unknown Exception)
Location (in file): KERNELBASE.dll+0x0016a2d4
Location (live memory): 0x77a8aed4+0x0016aed4
DLL-Version: Release-5.4.6-0-g17d682767 Clean
Configuration: RELEASE
```

Первая попытка:

```text
Time: 10:59:44 07/10/2026
Minidump: CvMiniDump_20261007_105944_5.4.6-0-g17d682767_Release.dmp
```

Повторная попытка:

```text
Time: 11:03:14 07/10/2026
Minidump: CvMiniDump_20261007_110314_5.4.6-0-g17d682767_Release.dmp
```

Полный текст обоих диалогов, включая справочные рекомендации и показатели памяти, сохранён на `2_01_crash_dialog.jpg` и `2_01_retry_crash_dialog.jpg`. Указанные имена дампов прочитаны из диалогов; сами дампы и журналы не исследовались. Сообщение об Unknown Exception не устанавливает причину аварии, срабатывание защиты или исчерпание памяти.

**Проблемы, от наиболее серьёзной:**

- Воспроизводимый сбой при загрузке первого QuickSave: две попытки, два аварийных завершения до карты.
- Поэтому устойчивость на трёх ходах и ошибка подсказок после выгрузки/повторной загрузки в одном процессе остались непроверенными.
- В подсказке Monument новой партии отображается необработанный ключ `TXT_KEY_EUI_BUILT_IN_X_CITIES`.
- Верхняя панель новой партии показывает `000 (+000)`, OFF для политик/счастья и не показывает номер хода. Причина этих показаний не установлена.
