Проверка brief5 после очередной пересборки: **FAIL — Mods → Next не пройден**. Первая попытка завершилась Game Crash, единственный повтор — Assertion Failed. Во второй попытке игру закрыл кнопкой Cancel. Игра закрыта, дальнейшие проверки прекращены.

Отчёт: [report5c.md](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/report5c.md). Проверка интерфейса: 07.10.2026, 12:40–12:48 МСК.

1. **FAIL — запуск и Mods → Next.** Оба запуска через Steam → Play дошли до главного меню. В Mods галочки не менял: [5c_00_mods.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5c_00_mods.jpg). После Next в обеих попытках отображалось «Configuring Game Data... Please Wait.». Меню Single Player после настройки модов не появилось.

   Первая попытка: [5c_00_configuring.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5c_00_configuring.jpg), затем [5c_01_crash.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5c_01_crash.jpg). В Game Crash указано:

   > The game has crashed for an unknown reason.
   >
   > Exception: 0xc0000005 (Access Violation)
   >
   > Location (in file): MSVCR90.dll+0x00052fd4
   >
   > Location (live memory): 0x6b463bd4+0x00053bd4
   >
   > Time: 12:42:42 07/10/2026
   >
   > Minidump: CvMiniDump_20261007_124242_5.4.6-0-gdcb33a65_Release.dmp
   >
   > DLL-Version: Release-5.4.6-0-gdcb33a65 Dirty
   >
   > Configuration: RELEASE

   Закрыл диалог через OK, дождался исчезновения игры и сделал один повтор через Steam → Play → Mods → Next. Снимок настройки: [5c_00_retry_configuring.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5c_00_retry_configuring.jpg). В 12:46:58 обнаружен диалог Assertion Failed, сохранённый в [5c_01_retry_assertion.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5c_01_retry_assertion.jpg). Точные строки:

   > An error in the code has occurred.
   >
   > Message: Integer Define Value not found for LAND_TERRAIN
   >
   > Expression: bSuccess
   >
   > File: C:\Dev\_Personal\_Mods\civ5\vp-src\CvGameCoreDLL_Expansion2\CvGlobals.cpp
   >
   > Line: 7196
   >
   > Cancel - Exit the game.
   >
   > OK - Continue playing. This warning will not be shown again in the current session.

   Во второй попытке самопроизвольное закрытие не наблюдалось: выполнение остановилось на Assertion Failed. По правилу brief.md об остановке при неожиданной ошибке нажал Cancel — выход из игры; продолжение через OK не проверял.

2. **NOT DONE — QuickSave, Augustus Caesar, 135 ходов.** До Load Game не удалось дойти. Сохранение не выбиралось, карта не загрузилась.

3. **NOT DONE — Rome и подсказка Forge.** Город не открывался; текст и исправность подсказки не проверены.

4. **NOT DONE — три хода.** End Turn не нажимался; номера ходов до и после не наблюдались.

5. **NOT DONE — повторная загрузка и подсказка.** Первичная загрузка недоступна, этот сценарий не начат.

6. **NOT DONE — новая партия Continents/Duel.** Проверка остановлена после ошибки во второй попытке. Партия не создавалась; подсказка, номер хода, Policies и Happiness не проверены.

7. **PASS — игра закрыта.** После Cancel окна игры и её диалогов исчезли, Steam показывает PLAY. Подтверждено в 12:48:12 МСК: [5c_06_closed.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/5c_06_closed.jpg).

Созданы report5c.md и шесть снимков 5c_*. Снимки карты, ходов и подсказок не созданы, поскольку соответствующие экраны недоступны. Предыдущие материалы не изменялись. Запускал только через Steam, галочки модов и настройки не менял, ручных операций с сохранениями не выполнял. Файлы DLL, исходники, журналы и minidump не открывал; технические строки выше прочитаны только из диалогов игры.

Проблемы, по серьёзности:

- **Блокирующий Game Crash при Mods → Next:** Access Violation в MSVCR90.dll+0x00052fd4, время 12:42:42. Причина по одному диалогу не установлена.
- **Assertion Failed при повторном Mods → Next:** отсутствует Integer Define Value для LAND_TERRAIN, CvGlobals.cpp:7196. Игра закрыта через Cancel; все проверки внутри партии остались невыполненными. Общая причина двух ошибок не установлена.
