# Handoff, 11 октября (R1–R10, V1–V3, U1–U2, B2–B5, A1–A3, CL0–CL2, C0–C3, R11, BV1, C2b, C3b, C2c, A4b, A4c, C3c–C3g, C2d–C2f, C4a, S1a, CL3, S1b, C4b, C5a, C6a, C4c, S1c, C6b, CL4, C6c, C6d, C4d, C6e, C4e, C6f, C4f, C7a, R12, C4g, CL5, C4h, CL6, C5c, C4j, C4i, C4l, C6h, C5b, CL7, C5e, C4m, C4o, C7c, CL8, C5d, C4p, C4q, C4r, CL9, C4s, C4t, C6i, CL10, C5f, CL11, A5, C4u, C7d, C5g, CL12, CL13, C5h, D1, CL14, C5i, CL15, C5j, CL16, C5k, C5l, CL17, C5m, C5p, C6j, CL18, C4v, C5n, A6 r5c, CL19, C6k, C5o, C6l–C6z (Astra), CL20, C5q, CL21, C5r, C6y, CL22, CL23, C5s, CL24, C5t, CL25, C5u, CL26, S2a, RG1, CL28, S2b, LG1, LA1, C5v, CL27, CL29, C5w, Q1, C5y, T1, CL30, C5x слиты; установлена DLL V1+V2+V3 `4e861bb0…`; сейв v2; 17 x64-патчей, 11 x86; клиент C++/D3D11: меню визуально как в игре, 45/45 контекстов, 707/707 векторов, пиксельный PASS M1 ждёт замера Astra; x64-ядро работает в процессе клиента и делает ход (CL3: команды, конец хода, события, сейв v2; CL5: интерактивный ход с ожидающими решениями, M3 и десять ходов M4 на ядре); BV1 Bevy измерен на 2D, стек карты решит 3D-замер S1; HUD на настоящем ядре: вся родная поверхность UI зарегистрирована, все 22 аддина исполняются (C4h), полных контекстов 119/125, 22/22 аддина исполняются, 20 завершаются (C4m); движковые поставщики для HUD — дата, PreGame, классы боя, выбор (CL6); контракты M3 (C5a), стратегического вида (C6a) и M4 (C7a) готовы; стратегический вид в клиенте — снимок клеток и ресурсы, первый ход юнита из клиента (C6b), стратегическая карта — местность, реки, границы, города, юниты, туман и клик → ход юнита (C6c–C6f, объявленная камера); 3D-сцена готова на C++ (S1b) и Bevy (S1c), парный замер S1d — на тихой машине; опись всей родной поверхности UI exe для M2 готова (C4g); словарь игрока расширен: торговые пути, великие люди, покупки, религия, города, шпионаж (CL7); идут волны 1–2 роадмапа (план §6a): CL9 слита (обязательные выборы, сейв/загрузка, текст IGE, Tutorial), CL10 слита (чтения экрана лидера во время ожидания), C5f слита (клиент на CL10, M3 упирается в GetOpinionTable), A5 слита (эталон HUD настоящей игры в Full HD: первое решение M3 — диалог Наполеона сразу после загрузки; числа верхней панели совпадают; нет правой ленты цивилизаций, уведомлений, текстуры миникарты и мира), C4u слита (фазы эталона, 21 пробел HUD с привязкой к источникам, handoff из 13 пунктов), C7d слита (сохранение/загрузка через оригинальные меню на T128: перезагрузка, холодная загрузка и quicksave равны), A6 отложена (перехват RenderDoc работает, BC1 замерен; мешают окна владельца и память), C5g слита (диалог Наполеона через оригинальный LeaderHeadRoot на экране, M2 120/125; ответ отвергают Deal.ClearItems и GetEspionageSpies в окне ожидания), CL12 слита (ClearItems/GetEspionageSpies допущены, пять подписчиков состояния 12 завершаются, контракт автопродолжения хода, host exe), CL13 слита (28 чтений внутри ответа допущены, оба ответа 9 0 / 16 0 приняты, gamecore перелинкован с текстом Франции, пакет cl13, регрессии 66/0/94), C5h слита (автопродолжение хода через оригинальную ActionInfoPanel, Back принят на cl13, Refuse входит в ответ и упирается в чтение черновой сделки после ClearItems, C4u H01–H03/H05), CL14 слита (очистка сделки в ответе в оригинальной точке, `16 0` принят, нативный хвост R129 → T130, пакет cl14, регрессии 20/2/138), C5i слита (оба решения через оригинальный UI на cl14, холодный шлюз C7d, C4u H04/H06/H07, Q4 — OpenSaveData на рабочей копии), C5j слита (R129 внутри возвращённого выбора, живые отказы 4/4, повтор равен до R129; клик закрыт выходом лидера, чтениями выбора и RandomVCPopup без GameplaySetActivePlayer), CL16 слита (выход после ответа и чтения окна выбора допущены, GameplaySetActivePlayer при загрузке как временный контракт, проба до H130, регрессии 47/0/113, пакет cl16), C5k слита (на cl16 выход завершается, RandomVCPopup спрятан событием загрузки, уведомление 324 отвечено, CityView Рима открыт, список производства пуст; M2 119/125 — InfoCorner), C5l слита (M2 120/125 восстановлен, C7d PASS на cl16; список производства пуст из-за HexToWorld без растра высот — не движок), CL17 слита (список EUI CityView и клик Library в окне выбора допущены, проба до H130, контракты updateCityScreen и попапа типа 16, TopPanel T129, регрессии 64/3/93, пакет cl17), C5m слита (правило 130, список построен, Library отвечена `production_push 1 4 BUILDING_LIBRARY`, ход возвращён в T129; стоп — недоставленные строки возврата хода), CL18 слита (контракт возврата хода, AutoUnitCycle = 0 у владельца — первый выбор делает кнопка End Turn, проба fortify ×3 → End Turn → H130, пакет cl18, регрессии 50/0/110), C5n слита (один ход M3 через оригинальный UI на cl18: Library, выбор 1002 кнопкой End Turn, fortify ×3 с CycleLeft, End Turn → H130 дважды, повтор равен; 59 оригинальных отказов остаются — NotificationPanel 1403, UnitPanel 486, CityView 2731/2766), CL19 слита (одна таблица возврата 32 строки, 7 правок потока за civ5core_ui_enable_c5p_stream, 20 допусков T129, проба до H130, пакет cl19), идут C5o r2 (клиент: M3 без клиентских отказов, атрибуция остальных, H08 по C4v, подготовка M4) и C6k (аналитик: растр высот, стадия размещения кусков, камера и очереди событий из двух полных дампов памяти игры на простое T129, снятых Astra A6 r5c по решению 139; RenderDoc при загрузке мира падает в обоих режимах — маршрут закрыт); решения 139/142: защищённые функции читаются из памяти запущенной игры и из отдельной NoCEG-копии exe для исследования (рабочая установка не меняется, бинарники/дампы вне git); аналитики C5p (26/32 строк продюсеров событий BINARY, таблица 37 dirty-битов, автоцикл, [0,−1] подтверждено, тайминг updateCityScreen и поля попапа исправлены) и C6j (6/11 стадий высоты, размещение кусков за защищённой заглушкой, Z 0/7 — нужен проход GridToWorld при владельце) слиты и CL17 (движок: построение списка CityView в окне выбора, контракт updateCityScreen, TopPanel T129) ; CL15 слита (15 допусков в окне возвращённого выбора, проба проходит R129 → Library → fortify → End Turn до T130 через установленный Lua, Goodbye не кликать, регрессии 48/0/112, пакет cl15) (завершение: сохранение/загрузка через оригинальные меню на T128, run 1 PARTIAL не принят); CL11 слита (Unicode-регистр, GetOpinionTable допущен, клиент на её пакете доходит до Game.GetTutorialLevel) (Unicode-регистр, GetOpinionTable) (чтения PreGame и оценка сделки во время ожидания) и завершение M3; верхняя панель показывает настоящие числа (C5d); клиентский Lua во время ожидающего решения работает в ядре (CL8); окна M4 законтрактованы (C7c); причина пустой верхней панели найдена — Locale.ToNumber идёт через форматтер ядра (C4o); сторона exe в дипломатии ИИ законтрактована, оба решения T128 сопоставлены (C5e); мировой базис карты и выбор клетки в 3D законтрактованы (C6h); контракты для 22 из 32 оставшихся контекстов M2 готовы (C4l); art-реестры и правила VFS модов вычислены по данным владельца (C4j); поведение хода в exe для M3/M4 законтрактовано (C5c, 200 векторов); REA — необязательный инструмент аналитика (RP1, C5c); ждут A5 (эталон M2 на настоящей игре) и A6 (захват кадра RenderDoc для пиксельного PASS M1))

**2026-11-03: feature freeze and gameplay goal pause remain.** Decision 188 authorizes implementation and harmless checks of the [workflow reset plan](docs/plans/2026-11-03-workflow-reset.md); current progress and next action live there. No client edits, builds, game or GPU runs. Preserve the retained tooltip-fixture candidate and evidence; its CPU exit0 still needs semantic acceptance, and its full selftest remains unexecuted. Historical next-step instructions below do not lift the freeze.

Tooltip gate staging completed, exit0/no stop; exact private profiles/binaries/T128 and frozen inputs verified. Root evidence: `D:/civ5-remote-20261101/astra-acceptance-20261101/resumed-m2-20261102/tooltip-gate-prep-completion-review.json`. Six phase configs independently reviewed. CPU test passed; full selftest failed on an unsupported synthetic Image SetVoid1 call. Failure preserved in `resumed-m2-20261102/tooltip-selftest-first-failure-review.json`; test-only correction independently accepted, later gates unexecuted. New isolated tooltip-fixture preparation completed18.078s/exit0; exact inputs checked, full build completed267.718s/exit0 and independently accepted; evidence `tooltip-fixture-build-evidence-01`, canonical `tooltip-fixture-build-review.json`. Gate staging admission pending; corrected selftest unexecuted. Failed candidate unchanged. Current storage70.444GiB+5GiB reserve within100GiB.

## Текущий статус: работа возобновлена, 2 ноября

Фича-фриз снят решением 184; владелец дал отмашку и возобновил goal решением 185. Текущий вход — [AGENTS.md](AGENTS.md),
активный план — [продолжение игрового клиента](docs/plans/2026-11-02-playable-continuation.md); организация процесса завершена.
Текущий кандидат прошёл шесть предварительных проверок, M3 и обычный цикл сохранения/свежей загрузки. Живая own3D-приёмка не пройдена: сетка и значки ресурсов уже отображаются, но подсказки при наведении отсутствуют.
Current display-init candidate: build,six gates,M3 and ordinary19/19 save/fresh-reload independently accepted. First live3D failed tooltip acceptance: world now loads; grid/resources/yields toggle and city banners render. Normal menu exit0,T128,1217.328s,9698samples,peak8524099584B; inputs unchanged,core closed,processes gone. Root receipt D:/civ5-remote-20261101/astra-acceptance-20261101/resumed-m2-20261102/display-init-3d-manual-first-root-review.json SHAba1f236d898c7420eeefe2c0d48202ea85f0427d9fac939f04207adffe8abf32 links independent failure review and four full native captures. Tooltip production fix independently reviewed (including real Windows focus cancellation); exact9-file overlay staged at D:/civ5-remote-20261101/playable-3d-tooltip-source. Preparation accepted19.5s,152samples,exact3profiles/30copies/privateT128. First tooltip build failed after199.719s at missing m2DrawIncluded declaration; terminal/source/build retained,92objects hashverified. ExactoneCPP correction reviewed/staged; inventoryv2SHA2810420391647e0a4844d2f636f8c1f9072b302418968375c83100ef6004e008,derivedprepSHA4cffac6c8ce41870f9b968f631ce71b0dccfb4bda1e083df4ece7c3821e662b1. Incremental recovery finished77.062s,exit0/no stop,621samples/186507264B peak,126objects/127commands,92reused34compiled,freshAMD64 link. EXE5e474f3d114866df3a3c48b02a3b63e2163da3f97bcd21e0b95bfae1efe13370;rootbuildreview39cfc6bd51feb503fdf71d03a47a336ab3b25ca8bd243d6b96f51c9cb0d01f8f. Build independently accepted; canonical D:/civ5-remote-20261101/astra-acceptance-20261101/tooltip-build-review.json SHAffbf491d2c1c308b9b30eba82d4be5d649682a225cefe42bb21399baebe3fc7f. Preparation not rerun; new native tests unexecuted. Frozen display-init source/build/failure retained. No unchanged retry or reload admission. LoadScreen diagnostic independently classified as inherited across8 ordinary passes; compacted pre-close call evidence remains an explicit limitation. Next: independent patch review,new qualification,complete live3D/save/reload,repeat,T140/LA1. Read-only pool diagnosis complete,cause unproven;100GiB D artifact envelope and other guards unchanged;repomix untouched.

## Возобновление без Claude, 29 октября

**Текущий приоритет, решение 181 (1 ноября):** два параллельных результата — C5z на текущем клиенте/опубликованном пакете и собственный игровой textured3D с общей камерой/видимостью. Старый основной C5z цикл принят дважды; Q14 также закрывает старый plain T140/reload, но current-product/save-UX/world-camera/repeat остаток проверяется отдельно. Исполнитель `codex/play-cycle-delivery-20261101` закрывает portable PLAY на удалённом D и существующую приёмку; `codex/play-3d-delivery-20261101` — отдельный игровой provider/рендер на видимых данных, без T129 table. Native/compiler/GPU только remote. Bevy, native pixel parity и H6 сняты с общего критического пути. Material02 snapshot-input edge принят, active texture/UV draw не заявлен; новый original-renderer разбор не нужен собственному стилю. Startup-phase02 подготовлена, но не запущена; G0 сравнивается с отдельным Windows research profile, не задерживает эти два результата.

**1 ноября — повторная пара M2 без наблюдателя запросов принята.** На том же клиенте `9f52ab7` и ядре, уже слитых в `3c6de89`, переход камеры на тех же 15 шагах занял **144.704 → 42.863 с** (−70.38%). Проверены реальные камера/GPU, высоты, видимые клетки, callbacks, legal/observation и журналы команд; независимая приёмка runtime и отдельная визуальная приёмка рельефа пройдены. Это одна диагностическая пара, не FPS или производственный benchmark. Отсутствие наблюдателя не доказывает пустые listeners; полного deferred snapshot после фокуса нет. Различия кадров сохранены: верхняя полоса и анимация уведомлений; полной HUD/animation parity нет. Осталось 14.381 с UI tick и 13.425 с pump в этом режиме; новые оптимизации из этих чисел автоматически не назначены. В 3D отдельно замкнут измеренный raster → remap → retained material list двух тайлов T129; следующая зависимость — texture payload/UV/blending. Генератор H6 и квалификация его исходного состояния остаются отдельной задачей. [Evidence](stand/evidence/c6-client-idle-audit-20261101.json).

**1 ноября — удалённый исполнитель и возврат к 3D (решение 180).** Основной и рабочий ПК
разделены по подтверждённым профилям/IP в PIPELINE.md; чат «Уточнить тест» получает прямые
задания. Общая цель снова активна; отметка о паузе ниже относится к состоянию 30 октября.
Preflight рабочего ПК: RAM31.88 GiB, available9.56, commit33.22/61.88, headroom28.66;
это измерение подготовки, не вечный допуск. На D создан отдельный root; Taildrop передал
exact cold-client fixture, проверенный получателем (720 файлов), затем переносимый
LLVM19/SDK7/VC9/Lua и UI-overlay. CL30-R1 runtime/VP/T128 квалифицирован для описанного ниже прогона.
Удалённое выполнение теперь проверено: cold self-test клиента `f6d63c18…` завершился exit0,
без gamecore, пик private4.09GiB, минимум системного commit headroom33.05GiB.

По 3D сверено: старый C6y projection stop уже устранён C5s, исторический ban05 рисовал ROME;
сам ландшафт не рисуется. Поэтому повторной реализации C6y нет. Из двух принятых idle-dumps
повторно извлечён полный исторический растр 10880x7808 (169902080 bytes), одинаковый в обеих
выборках. Это новый пригодный вход для ограниченного surface consumer: публичные
`client/spec/c6k-surface-snapshot.md/.json`, payload вне Git на E. Независимое review проверило
его SHA, 15 sentinel-точек и все19588 центров отдельной индексацией; c6k/c6n negative self-tests PASS.
G0/H6 для этого снимка не требуется. Исполнитель `10799bc` добавил отдельное D3D11-превью
`client/s2/preview/`: измеренный растр → участок65x65 →8192 треугольника → камера C6n → GPU кадр.
Один удалённый запуск принят как диагностический результат: exit0, пик237MiB, PNG1914x1051
побайтно равен RGBA; визуально видны горы и перепады высот0..42.639217. Независимое review
закрыло две правки (градация по высоте, подпись шага индексов); геометрия/камера не подменялись.
Свидетельства: `E:/civ5-remote-transfer-20261101/frame-10799bc/`, подробности — §8eu плана.
Следующий сквозной результат теперь получен: `031155e` (merge `398514a`) рисует ограниченный
ландшафт вместе с настоящим HUD в квалифицированном T129. Явный opt-in
`--c6-surface-snapshot <payload-dir>` требует обычный `--m2 --m2-resume`, 1914x1051/scale1.
Живая маска из `c6MeasuredBinding` содержит144 видимые клетки; patch пересекает52. GPU получил
8867 отсечённых треугольников — ровно независимый расчёт другим алгоритмом. Три кадра записаны;
Astra просмотрела frame3: видны рельеф, диагностические зазоры клеток, HUD и ROME. Четыре
реальных ответа CityBanner совпали с таблицей; Rome65,33 с исходным Z+35 даёт (957,435.03959).
Камера C6n общая для мира и HUD; живые фаза/очередь проверяются перед кадром, GPU-состояние
HUD восстанавливается с readback, финальный read-only check PASS, core close PASS.
Новая сборка и cold self-test exit0; один terrain+HUD run на pinned CL30-R1 (не CL31) завершился
exit2 с отдельными UI-ошибками, пик private3.75GiB, минимум commit headroom33.22GiB.
Полная приёмка UI остаётся открытой: FontIcons_DLC_07, сохранённый абсолютный путь карты,
MPList/session provider и ранее недоступные addin-контексты CameraView/Ynaem/Line SetColor.
Пути2429 активных ModFiles перенесены в отдельной session DB; независимое сравнение всех
15 таблиц и1868 импортов PASS. Исходные DB/игра/сейв не менялись; DATA/userdata восстановлены
из cold fixture. Raw camera берётся из pinned payload: Git-переводы строк не меняют её пин.
Свидетельства: `E:/civ5-remote-transfer-20261101/terrain-m2-evidence-031155e/`, независимая
приёмка — `E:/civ5-terrain-ui-20261101/acceptance/`. Это принятый bounded diagnostic consumer;
интерактивный мир, активная native-сетка,
материалы/FOW и совпадение с оригиналом не приняты; нельзя смешивать T129 с существующим S2 T128
или расширять центр-only C6y API. Универсальный H6 остаётся отдельным результатом.

**1 ноября — переносимый GameMenu принят, следующий вход G0.** `bc36da3` (merge `d5f612f`)
добавляет только явную привязку сохранённого идентификатора карты к DATA-файлу с размером/SHA;
сейв и ядро не переписываются. Новый EXE `de9ac102…` прошёл полную сборку/cold self-test и один
M2+terrain run: GameMenu завершился, два настоящих чтения EuroGiant дали version12/166x118 и
исторический SHA `cef5c38b…`. Два недостающих pinned font-файла закрыли TradeLogic,
SimpleDiploTrade, DiploCurrentDeals и EspionageOverview. Lua failures12→5: MPList/session,
CameraView timer, YnaemDefines/YnaemInGame и InfoAddict Line SetColor остаются. Exit2 не скрыт;
интерактивная навигация GameMenu не проверялась. Terrain144 visible/8867 triangles/ROME,
read-only и core-close сохранены; root и независимый reviewer посмотрели кадр. Свидетельства:
`E:/civ5-remote-transfer-20261101/map-preview-m2-bc36da3/`, приёмка —
`E:/civ5-terrain-ui-20261101/map-preview-acceptance/`. 69 удалённых лёгких команд PASS;
локально merged client/tools98 и patch x86 11/x64 17 PASS. Полное Git-дерево merge совпало с candidate.

Для универсального H6 первая зависимость остаётся реальным входом G0, а не новой функцией.
На remote подтверждены Windows UI и CDB x86 version smoke; настоящий Documents/Civ5 профиль
не содержит CP и выбранного сейва, настройки отличаются. Подготовлены полные9 mod trees,
3INI, T128 и2cacheDB: `g0-userdata/civ5-g0-userdata.zip` (SHA `89516bae…`,2398 файлов);
получатель проверил архив в inbox, в реальные Documents его не распаковывали. EUI190 файлов
подготовлены отдельно в `g0-eui/`. Локальные23 input pins совпали с run09; это не remote G0.
Два аналитика подтвердили только статическую осуществимость process-local изоляции двух
пользовательских корней. Startup-only probe ещё НЕ подготовлен/НЕ запущен: до него нужно
зафиксировать постановку наблюдений до первого continue, учёт четырёх аппаратных мест и
наблюдение окончательных native roots/реальных config/cache путей. Частные выводы и review —
`E:/civ5-terrain-ui-20261101/next-g0/`; клиентским реализаторам они не передаются.
Оригинальная игра на remote не запускалась, реальный профиль/установка не менялись, генерация0/7.

**1 ноября — CameraView проходит прежний сбой, heartbeat ещё не доставлен.**
`405f9ec` (merge `7bccfda`) исправляет отсутствующие нестроковые metadata keys у Lua-таблиц
контролов. Настоящий CPK Timer создаётся, CameraView завершает свой chunk и регистрирует
SetShutdown/SetPostInit; после прогона вызван его настоящий shutdown. PostInit не доставлен,
SetUpdate отсутствует — это следующая конкретная зависимость, а не принятый работающий таймер.
Lua top-level failures 5→4; прежние callback diagnostics не изменились. Полная сборка и cold
selftest прошли; один M2 сохранил read-only/core-close, terrain/HUD/Rome и 144 видимых клетки.
Source и consumer/visual review PASS в этом объёме. Evidence и приёмка:
`E:/civ5-remote-transfer-20261101/control-metadata-m2-405f9ec/`,
`E:/civ5-terrain-ui-20261101/camera-timer-diagnosis/runtime-405f9ec-acceptance.md`.
Динамические camera events, движение/zoom и полноценный viewport publisher ещё не приняты.

**Продолжение принято: `c77181f`, merge `c5a88ee`.** Настоящий CameraView Timer теперь
получает PostInit, внутри него ставит SetUpdate, выполняет три update и отправляет три
RespondViewPlots; настоящий YieldIconManager обрабатывает все три без ошибок. Однократная
доставка, замены, очистка Lua references после вызова и ошибка callback проверены в cold.
Full build/cold, обязательные регрессии, независимые source и runtime/visual review PASS.
Рельеф/HUD/Rome и read-only сохранены; четыре прежних Lua failures не скрыты. Контракт и
приёмка — `client/spec/camera-postinit-delivery.md`,
`E:/civ5-terrain-ui-20261101/camera-postinit-acceptance/runtime-c77181f-acceptance.md`.
Следующая зависимость — настоящий producer камеры/границ обзора и порядок его доставки.
CameraViewChanged/PlotEnterView/PlotLeaveView в этом прогоне отсутствуют; динамический viewport
ещё NOT RUN. Ответ `{}` в JSON не доказывает пустой набор из-за sparse numeric keys.

**Камера: следующая зависимость уточнена (§8ey).** Чистые handoff
`client/spec/camera-event-producer.md`, `camera-view-bounds.md` и `camera-first-delivery.md`
связывают текущую рендерную V, расчёт границ из V/P/world basis и сравнение всех 64 байтов
retained state. Независимый review принял этот ограниченный результат; эталон границ прочитан
из двух C6n dumps одного load, а не получен формулой. Для расчёта не нужны G0/H6 или высоты.
Первый V после регистрации слушателя не доказан. Принятый load initializer запрашивает фокус
на столице через очередь; клиентские UI.LookAt/LookAtSelectionPlot пока только записывают запрос.
Следующий опыт должен связать этот вход с eligibility 3D-контроллера и доставкой выбранному
CameraView. Снимок неподвижной камеры не заменяет переход; force при подписке не добавлять.
Нового client implementation или визуальной приёмки viewport этот handoff не заявляет.

**1 ноября — реальный focus и потребители приняты (§8fb).** `67deaa2` связывает
right-click Antium в настоящем CityRibbon → Plot/измеренный terrain Z → normal queue →
одну ordinary camera → GPU/WorldAnchors/V/bounds → CameraView/YieldIconManager.
На удалённом ПК движение завершено: 13 поколений, 15 шагов, 173 Enter/77 Leave,
итоговые 96 клеток, два неактивных шага без событий. Full legal/commands и входные
save/data неизменны, core-close PASS; прежние 4 chunk/87 callback failures не увеличились.
Три кадра просмотрены: Rome и рельеф смещаются согласованно, Antium появляется у цели,
оригинальный UI рисует yield icons. Все 32 float GPU-buffer и проекции якорей проверены.
Это bounded T129, не полный 3D-мир: прежний участок рельефа уходит ниже viewport при
фокусе Antium; вне него чёрный фон, native materials/FOW и другие состояния не приняты.
Начальный load focus/registration ordering остаётся отдельно UNKNOWN.
Измеренный следующий барьер — 167.20s diagnostic focus, из них pump116.79s и tick34.34s;
сама camera0.093s, HUD draw0.170s суммарно. Сначала локализовать принудительные обновления
в существующем frame path; не менять часы/physics/guards и не расширять H6 ради этого.
Квитанция: `stand/evidence/c6-focus-20261101.json`; raw evidence/reviews —
`E:/civ5-terrain-ui-20261101/camera-event-analysis/focus-consumer-acceptance/`.

**1 ноября — покрытие видимого T129 расширено и визуально принято (§8fc).**
`73f4a3b` заменяет прежний малый участок одной статической сеткой для всех 144 видимых
клеток того же снимка. Реальный переход Rome → Antium теперь заканчивается над рельефом;
root просмотрел три кадра с HUD/yield icons. Независимая проверка фактически загруженных
CPU-байтов принимает 28,224 треугольника, скрытые клетки исключены. Camera GPU readback,
якоря, все 6 изменившихся CameraView batches и реальные потребители PASS; новых ошибок нет.
Это закрывает прежний разрыв покрытия под Antium, но не native materials/FOW, другие
состояния или универсальный H6. Проверка CPU mesh не является GPU vertex readback.
Тяжёлые build/cold/regression/M2 выполнены только удалённым исполнителем; session read-only
и core-close PASS. `8593608` измерил frame pump без изменения cadence/guards: из 173.49s
focus 106.97s занимает notification ABI (реальный Update + полный audit snapshot),
34.55s — tick. Это локализация, не ускорение. Короткий core-only PERF=1 замер принят
в §8fd: три реальных notification Update заняли23.8187116s, из них inclusive snapshot
23.818425200s. Все четыре полных снимка byte-identical принятому73, legal/observe и
закрытие ядра PASS. Это не M2/PERF=0 speedup. Следующая зависимость — квалифицировать
неизменённую пересборку сохранённого CL30-R1 ядра (закрыто в §8ff); свежие границы команд/решений
обязательны перед изменением idle-аудита. Квитанция замера:
`stand/evidence/c6-notification-audit-cost-20261101.json`.
Квитанция: `stand/evidence/c6-surface-coverage-20261101.json`. Предыдущие ограничения
§8fb о малом fixed patch заменены этим результатом; initial-load ordering остаётся UNKNOWN.

**1 ноября — запросы высоты ускорены без изменения 3D-результата (§8fe).**
`03fa42f` оставляет полное свежее чтение ядра для потенциально положительных высот,
но отказывает заведомо скрытым/некорректным точкам по загруженной таблице (Q-115).
В реальном Antium focus те же204 результата получены с72 actual phase reads и132
статическими отказами; tick34.55→15.77s, весь focus173.49→150.69s в двух этих прогонах.
Рельеф byte-identical принятому73, GPU camera/якоря/реальные потребители и три кадра
приняты, состояние и закрытие ядра сохранены. Главная задержка остаётся в полном
notification snapshot103.82s; универсальный мир/materials/FOW не приняты.
`1892971` исправляет только ожидание исключения в focused live harness.
Квитанция: `stand/evidence/c6-height-static-refusal-20261101.json`.

**1 ноября — воспроизводимая база ядра для следующего исправления (§8ff).**
Историческая пересборка CL30-R1 (`dd24980d`) и отдельная сборка актуальных исходников
main `fae04f8` (`b688abae`) прошли тот же Post128 → T129 с France Back/Venice Refuse
и три реальных обновления уведомлений. Все четыре снимка и наблюдения совпали с
принятым эталоном, состояние/уведомления/закрытие сохранены. Три CL31-изменения main
сохранены; устаревший ignored `host/stubs.h` не использовался — правильные 157 capture
блоков воспроизведены текущим генератором в памяти. Это снимает блокер сборочной базы,
но не принимает весь CL31/state41. Дальше — opt-in перенос idle audit к свежим полным
границам команд/решений с сохранением настоящих Update, отказов и save proof.
На этой базовой проверке политика ещё не была реализована; дополнительного ускорения
или новой визуальной приёмки эти core-only прогоны не доказывают. Квитанция:
`stand/evidence/c6-core-default-baselines-20261101.json`.

**1 ноября — bounded T129 idle-audit интеграция и 3D-результат приняты (§8fg).**
Компонент ядра, connected rejection pair и normal runtime/state/query review приняты
независимо; root визуально проверил три candidate focus-кадра. `9f52ab7` включает
политику только явным `core.ui_idle_audit_deferred=true` до load; default остаётся off,
query observer — отдельная необязательная тестовая опция. Connected default step4 =
candidate pre4 = step4 побайтно по snapshot/observation/audit; ID4 rejected без
исполнения, next5, четыре Update. Во всех девяти query lists фактически нет listeners.
Normal instrumented pair:15 шагов172.1867878→66.8141186s;204 height outcomes совпадают
между парой и accepted03,72 phase reads в каждом, одинаковые mesh/GPU camera0/1/13/
anchor projections, шесть membership batches/final96. World pixels вне overlays
совпали: before/settled различаются только y0..32; during также row33 и notification
x1570..1870/y499..674 (exclusive right/bottom1871/675). Общая верхняя граница — top34;
полная HUD/animation parity не заявлена. Query dispatch154836→148820, общий ordered
stream147692:19 default blocks по376 удалены,3 setup blocks добавлены; два observed
шаблона, первый не T129, неоднозначность alignment не доказывает internal call timing.
Notification ABI105.113606→0.0007756s; effects writeJson с disk gate25.9383062→25.6461911s,
tick18.4960551→18.238253s. Это вложенные фазы, их нельзя складывать с общим focus.
Diagnostic serialization/write25.65s и fresh-height tick18.24s измерены с query observer;
это расходы диагностического прогона, не доказанный production bottleneck. Следующий
выбор надо подтвердить подходящим режимом, а не назначать production fix по этим числам.
66.8s всё ещё медленно; это одна instrumented pair, не FPS/production/universal speed.
Непустые listeners, materials/FOW/initial-load ordering вне приёмки. Универсальная
генерация — отдельный трек с первой недостающей входной зависимостью; H6 не блокирует
уже принятую C6y. Квитанция: `stand/evidence/c6-client-idle-audit-20261101.json`.

На remote собрана независимая копия оригинального runtime: все 12984 файла сверены,
моды/сейв/EUI размещены в частных каталогах, установленные файлы не менялись.
Изоляция исполнения не доказана. Найдено сохранённое свидетельство отказа CDB ставить
hardware points на initial-loader stop; повторять этот опыт нельзя. Пустые roots при CT
также не доказывают отсутствие прежнего lookup: есть обычные пути сброса кэша.
Phase-only probe теперь допущен, выполнен на remote и закрыт (§8ez): получен первый CT после initial stop,
кандидат main stack DXDiag/WMI и два пустых текущих cached roots. Есть unwind warning;
одной пустоты недостаточно для доказательства отсутствия прежнего lookup/reset. Обычные startup
side effects были явно допущены, перенаправления userdata не было. Все 43 записанных profile
records до/после равны; это ограниченный набор INI/cache, не доказательство изоляции профиля.
Плановое завершение подтверждено CDB EXIT_PROCESS и retained OS handle; наблюдатель и оболочка
закрылись. Частный пакет: `E:/civ5-terrain-ui-20261101/next-g0/startup-phase-01/`;
raw closure: `E:/civ5-remote-transfer-20261101/g0-startup-closure/`. G0/reference ещё отсутствуют.
Независимое scope/closure review принято с этими пределами; историческая identity CDB
не записана, её не заменяет финальная проверка имени процесса.

**Слияние по просьбе владельца, 30 октября:** C5z `d09de63` и CL31 `0142f77` объединены
в `9c825bf` (C5z merge `db2b6b5`). Это отдельное поручение слить и отправить исходники; общая цель
остаётся на паузе. Независимое review объединённого дерева не нашло блокирующих ошибок;
устранены только конфликт нумерации QUIRKS (CL31 теперь Q-108–111) и неверная ссылка Q-105.
На объединённом HEAD прошли все 71 обязательная лёгкая команда, 13 CL31 static tests и 2 actual-Lua
теста. 41 skip и 1 expected failure сохранены, native gates ими не подменены. Полная сборка
пересобрала все 120 объектов; новый EXE `f6d63c18…964e6` прошёл холодный C++ self-test,
включая autosave intent/ручной receipt и LA1 installer; gamecore не загружался.
Квитанции: `E:/civ5-astra-resume-20261029/integration-20261030/checks/receipt.json`
(SHA256 `a37083e6f4a9bb09c9a37e20291a0268dc89ac8b7ac130c7ce88e6bb6baec920`) и
`E:/civ5-astra-resume-20261029/integration-20261030/client-build/receipt.json`
(SHA256 `1b44e3d9e0ecd7a5d6779794e8b28146706ec99be2d25d380b6b7f1418686dce`).
Полный auto/manual-save цикл на новом EXE ещё NOT RUN; прежние primary/T140 proofs относятся
к прежним байтам. Реальный CL31 consumer T143 после исправления и T160/save/reload ещё не приняты.
Полная приёмка C5z/CL31 и визуальная C6y не закрыты. Default bundle остаётся `cl30-r1`.
Для GitHub работает одноразовый SSH HostName по A-записи внешнего DNS с HostKeyAlias=github.com;
настройки сети и git не менялись. Ниже сохранена история предыдущих этапов.

**Пауза по просьбе владельца, 30 октября 08:35Z:** «Закругляйся и дай апдейт че сделал».
Новых запусков не делать до возобновления. C5z source `d09de63` прошёл независимое review и static71;
полная новая сборка/C++ self-tests/игровая проверка исправления autosave ещё не запускались.
Архивы двух старых собственных групп созданы и проверены writer-ом: 13,104 файла/16 определений ссылок,
`E:/civ5-c5z-20261021/resume-20261030/autosave-intent-01/retention/receipt.json`. Ничего не удалено;
независимая проверка архивов и отдельный root release для удаления ещё впереди, освобождённый объём 0.
CL31 prefix04 остановлен только по owner stop: собственный native PID12412 завершён после проверки identity,
supervisor6228 сам вышел, оба отсутствуют. Последний полный переход T134→T135; TechTree/Construction PASS.
T140/T143/T160/save/reload в этом проходе не достигнуты, core close не заявляется. Прерванный prefix не заменяет
новый полный прогон от квалифицированного T128. Все журналы сохранены. Последние документы main пока локальные:
push дважды отказал из-за DNS `github.com`; настройки сети не менялись.

**Продолжение 30 октября:** после ожидания аппаратной диагностики владелец прямо возобновил работу
командой «Работай». Сборки и native-прогоны выполнять последовательно, с приоритетом приёмки C5z;
пока C5z исправляется и проверяется по исходникам, свободный слот использует существующая CL31,
с прежними ресурсными гейтами и лимитом клиента 8192 MiB. Это не вывод об исправности оборудования.
Лёгкие обязательные проверки C5z `319332f`
и CL31 `f5aa89c` завершены 29 октября; native-пропуски не объявлены PASS.
Квитанции: `E:/civ5-c5z-20261021/checks-20261029-01/summary.json` и
`E:/civ5-cl31-20261021/work/mandatory-static-final-20261029/final-receipt.json`.
У CL31 повторён только client/tools после подготовки отсутствующего ignored `client/out` на E:;
первичный FAIL сохранён. Следующий содержательный этап обеих задач — сборки и игровая приёмка ниже.

**C5z, 30 октября:** новая сборка `0c9d3a52…` и холодный native self-test прошли. Приёмка нашла и закрыла
ошибку smoke-отправителя при DPI 175%: координаты повторно масштабировались. В `407f364` отправитель
использует DPI context окна; отдельный receiver proof подтвердил точные DOWN/UP, один оригинальный callback
и переход в SinglePlayer. Полный `candidate-02` прошёл оригинальные меню, импорт T128, обычный переход
на T129 и реальное перемещение юнита 1758 `[67,31]` → `[68,31]`. Далее блокер: горячие клавиши вставляют
JSON-массив в Lua `ipairs`, вызывая syntax error до dispatch; T130/save/reload/равный повтор не выполнены.
Пик этого процесса 8030 MiB при лимите 8192, exit 0 после отмены smoke, core close подтверждён; это не
штатный выход через меню и не общий PASS. Превью мира/перемещения просмотрены, визуальная приёмка C6y
этим не закрыта. Квитанция: `E:/civ5-c5z-20261021/resume-20261030/candidate-02-root-failure-review.json`.
Исправление обоих hotkey consumers принято по исходникам в C5z `384d45b`: Lua table literal, штатный
EndTurn для следующего готового юнита и точный положительный ответ ядра на приказ (одного журнала команд
недостаточно). Независимое ревью и холодный native self-test прошли; новый EXE `18e8237d…` проверен по
152 входам сборки и 120 объектам. Квитанция: `E:/civ5-c5z-20261021/resume-20261030/hotkey-01/root-build-review.json`.
Полный `candidate-03` на этой identity прошёл: оригинальный T128 → T129 → движение 1758 `[68,31]` →
F/Fortify с точным ответом ядра `ok` → T130 → SaveMenu → menu exit → свежий процесс → LoadMenu/T130 →
menu exit; оба core close подтверждены, пики 8029/8159 MiB. Исходные журналы и сейв проверены отдельно:
`E:/civ5-c5z-20261021/resume-20261030/hotkey-01/candidate-03-root-review.json`. Превью T130 и SaveMenu
просмотрены; пустая миникарта, отсутствие world city banners и неизвестные metadata icons в SaveMenu
не объявлены визуальным PASS. Байтово тот же bundle опубликован как `E:/civ5-bundles/cl30-r1`;
новый launcher выбирает его по умолчанию. `default-01` без bundle override также прошёл полный цикл:
четыре разных процесса, одинаковые EXE/native identity и все 52 hash-поля профиля; raw decisions `[16,0]`
обоих циклов равны побайтно, пики повторились 8029/8159 MiB. Root и независимый evidence review приняли
именно primary pair, без новых findings. Квитанция: `E:/civ5-c5z-20261021/resume-20261030/hotkey-01/primary-pair-root-review.json`.
Свежие 71 обязательная static-команда `384d45b` прошли, 407 исходных pins неизменны; 41 native/opt-in skip
не объявлен PASS: `E:/civ5-c5z-20261021/checks-20261030-01/summary.json`. Product merge выполнен позднее, см. запись выше.
Пункт 5 C5z (T140/save/fresh+same-process reload/repeat), обязательные gates и LA1 остаются отдельно.
Существующий `c5g_check` включает M1/707/P2 до M2/M3; отдельный M1-дубль не нужен. Команды продолжения:
`E:/civ5-c5z-20261021/resume-20261030/post-primary-m4-execution-note.md`.
Оставшийся LA1 client gap уточнён по старому пункту 5: `ada34f2` устанавливает 21 уже опубликованную enum-константу
и проверяет реальные свежие Lua-таблицы. Независимое source review, отдельная сборка `8382ad41…` и холодный native
self-test PASS; root проверил 152 входа, 120 объектов и фактические EXE/Lua modules. Квитанция:
`E:/civ5-c5z-20261021/resume-20261030/la1-enums-01/root-build-review.json`.
Приёмка `384d45b/18e8237d` остаётся исторической. На новой сборке `t140a` уже прошёл M1 707/707, P2 ×3
`8f206612…`, M2 120/125 с core close; addins 21 executed / 19 completed из target22, не все приняты.
SV 915/22/131 и 14 schema-команд сохранены. Plain M3 завершён до H130, M4 прошёл 10 ходов до T140;
исторический production_push T138 принят ядром, C5b audit: 28 actions, path/AI failures 0, старые listener failures сохранены.
Ручной сейв T140 `a58265cc…` опубликован через SaveMenu; observation до/после записи равны, core close подтверждён,
полный OS peak 6940.16 MiB. Но save UX PARTIAL: на экране остаётся ошибка `native autosave request delivery was not
enabled before load`. Plain M3 не включает доставку перед load, хотя его SaveMenu loop затем её опрашивает.
Wrapper exit0 и m4-ui PASS не закрывают эту ошибку. Root квитанция и просмотр кадра:
`E:/civ5-c5z-20261021/resume-20261030/la1-enums-01/m4-t140/a/root-review.json`.
На замороженных `ada34f2/8382ad41` fresh+same-process reload именно этого сейва через LoadScreen завершён: обе
генерации PASS/core close, native exit2 по конвенции wrapper, OS peak4355.59 MiB. Все три сравнения observation/UI/HUD
и 15 присутствующих hash-bound journals равны; root отдельно хэшировал реальные файлы всех трёх состояний.
hud_controls различаются только CurrentTime — без нормализации и без pixel-parity claim. По одному прежнему
InfoAddictHooks.lua:52 listener failure при LoadScreen сохранено. Квитанция:
`E:/civ5-c5z-20261021/resume-20261030/la1-enums-01/m4-t140/a/reload-root-review.json`.
Независимое evidence review подтвердило этот ограниченный результат без новых findings. Это приёмка сохранённых
байтов, не неисправного save UX. C5z `d09de63` исправляет включение autosave до load для фактического m3-save intent
и ложный PASS: требуется именно названный manual receipt без оставшейся ошибки, auto receipt не подходит.
Независимое source review и все 71 обязательная лёгкая проверка прошли; root проверил 407 source pins и 71 log hash.
Квитанция: `E:/civ5-c5z-20261021/checks-20261030-03/receipt.json`. После owner pause отдельно разрешённое слияние
прошло полную сборку и новые C++ self-tests (см. выше); реальный auto/manual save на новом EXE ещё NOT RUN.
План отдельного out и InGame readback:
`E:/civ5-c5z-20261021/resume-20261030/la1-enums-01/build-and-readback-plan.md`.
C5x требует оба T140-варианта, plain и `--sv-camera`; детали существующего world runner в
`E:/civ5-c5z-20261021/resume-20261030/la1-integration-scope-20261030.md`. Demand/equalization/human Trade — CL32,
не новая задача CL31. Endgame/kick/observer не принимаются через одни константы или искусственные события.
CL31 build03 `8d46820a…` и 273 header cases прошли, manifest 17 файлов проверен; собственный игровой
`state31-20261030-prefix03` начат с original T128 и завершён с FAIL на T143, T160/save/fresh reload/state41 NOT RUN.
Его собственный T140 `state_step_36.bin` совпал с принятым baseline побайтно (`0db5dc64…`, 51,366,007 bytes);
root связал его с реальным end_turn seq35/reply36 и native snapshot T140:
`E:/civ5-astra-resume-20261029/cl31-prefix03-t140-root-review.json`. На T143 SocialPolicyPopup получает
`table index is nil` после 21 native call и нуля refusals. Точно эта ошибка и raw before/after были в prefix02,
где прежний census ошибочно ставил PASS; новое fail-closed прекращение не ослаблять. Статическая локализация:
для PolicyBranchTypes.EraPrereq=NULL consumer читает GameInfoTypes[nil], а probe harness делает rawset с nil-ключом.
Узкое исправление lookup `0142f77` и actual-harness nil/known/missing tests прошли независимое source review;
ядро build03 неизменно, реальный consumer ещё не принят. Свежие 71 lightweight checks прошли без смены skips.
Terminal receipt: `E:/civ5-cl31-20261021/work/prefix03-terminal-20261030.json`. Все процессы prefix завершены;
После C5z reload тяжёлый слот передан prefix04: он запущен 30 октября 08:10:31Z на `0142f77/build03` с original T128,
fresh census/memory/storage и deadline10:00:27Z. Маршрут T140 → реальный T143 → T160/save → serial fresh reload;
Этот prefix затем прерван по owner stop выше; first41 не допущен. Log: `E:/civ5-cl31-20261021/work/state31-20261030-prefix04.out`. Для prefix04 освобождены только
44 производных step-файла после двух проверок ZIP/member SHA/CRC/size; T139/T140/T143, named raw и evidence
сохранены. `E:/civ5-cl31-20261021/work/state31-20261030-prefix03/derived-state-steps-retention.json`: actual task29.53 GiB,
проекция полного prefix04+reload с запасом38.90/40 GiB. Архив и manifest сохраняют все удалённые байты.
Квитанция сборки: `E:/civ5-astra-resume-20261029/cl31-build03-root-review.json`.
Старый счётчик task=0 в shared wrapper относится к CL13; явный real-STORAGE gate CL31 измерил 26.16 GiB
из 40 перед header. Перед следующей тяжёлой фазой повторить именно текущий гейт CL31.

После повторного отключения ПК около 14:54 оба незавершённых native-прогона прерваны; старые PID больше не живы.
C5z attempt5/build11 прошёл MainMenu → LoadMenu → исходный T128 → Continue → T129 → SaveMenu → штатный выход
первого процесса. Движение в этом проходе не выполнено: все исходные юниты имели moves=0, smoke пробовал движение
только до End Turn. Свежий второй процесс загрузил сохранённый T129, но успешный выход и полный повтор не подтверждены;
его итоговые файлы и хвост журнала памяти обнулены. Сохранять исходные повреждённые файлы, не объявлять их PASS.
Разбор движения: `E:/civ5-astra-resume-20261029/c5z-attempt2-movement-review.json`. Следующая приёмка — явный обычный
переход на следующий ход при исчерпанных юнитах, фактический move, ещё один ход, save/exit/fresh reload и равный повтор.

Исходники C5z зафиксированы в `319332f`: smoke переходит к обычному следующему ходу при moves=0 и проверяет
реальный move по команде и итоговой клетке. Равный повтор требует одинакового клиента и полного native bundle
во всех четырёх процессах; default launcher выбирает также ревизии `clNN-rN`. Два замечания независимого ревью
исправлены, bounded source review PASS. Новая сборка и два полных цикла ещё не выполнены; общий пакет не опубликован.

CL31 first41 остановился на T164; состояние 41 не измерено. Принятый same-producer T160, сохранение, mods, raw-состояния,
build02 и frozen probe sources после отключения повторно проверены и целы:
`E:/civ5-cl31-20261021/work/recovery-20261029-after-powerloss.json`. Они остаются проверенной точкой для build02;
повреждённый first41 не заменяет её. В CL31 `f5aa89c` принят bounded source fix: подготовка участников scratch-сделки
допускает state41 с прежними проверками, исключение Q100 ограничено текущей цепочкой MODDER_7/CityEventPopup.
Независимое ревью PASS; root receipt: `E:/civ5-astra-resume-20261029/cl31-q100-parties-source-acceptance.json`.
Следующий build03 должен квалифицировать собственный T160/save/fresh reload, затем полный state41, пять отрицательных
случаев, переход к тому же speaker в state13 и отдельный terminal answer. Сейв build02 не объявлен совместимым с build03.
Полные C5z/CL31, визуальная приёмка C6y и универсальный H6 остаются отдельными незакрытыми результатами.

Зависимость C5z принята отдельно в `79df8ed`: существующий header service теперь возвращает измеренный `GameType`
исходного layout8-сейва. Независимое ревью `6e59ad2` без замечаний; реальный export прошёл 22 положительных и
251 отрицательный случай без core_open. Обязательные host/stand/bench/play, launcher, 31 contract suite/self-test
и наложение x86/x64-патчей прошли; native opt-in suites этим не объявляются выполненными. Квитанция:
`E:/civ5-astra-resume-20261029/header-acceptance/acceptance.json`. Кандидат cl30+header остаётся у C5z, не опубликован
как общий bundle. Host → клиент → меню и визуальная приёмка ещё открыты; полный C5z не принят. Контракт поля:
`client/spec/c7c-handoff.md`, Original layout-8 header GameType. Универсальный H6 к этому допуску не относится.

A01/run09 прерван после физического Esc, остановившего Computer Use. Оба ожидаемых API-return наблюдения получены
(Restart AL0, Init AL1); Mods/выбранная загрузка/G0 не выполнялись. Исследовательский процесс завершён отдельной
операцией отмены по точной identity; CDB EXIT, retained OS exit `0xc6f00001` и outer release подтверждены.
Все 23 входа до/после неизменны; удалён только собственный неизменный AppID, чужой RG1 PAUSE сохранён.
Это не сбой игры и не результат генерации. Квитанция: `E:/civ5-astra-resume-20261029/g0-run-09/root-closure.json`.

Цель подтверждена active по прямому указанию владельца (решение 179). Отдельные реализаторы Codex продолжают
сохранённые C5z (`codex/C5z`, клиент) и CL31 (`codex/CL31`, ядро); Astra координирует и принимает результаты,
сохраняя отдельную аналитическую роль. Новая волна ещё не принята: сначала play/save/reload C5z и завершение
CL31, затем CL32/C8a и S2c. RG1 после перезагрузки не работает, PAUSE установлен; его прежние цифры и PID
не означают активного прогона. Запуски задач проходят свежие гейты 113/118; подкачка Z: 8 ГиБ выделено,
48 ГиБ максимум на момент возобновления. Исходные результаты 21 октября не перезаписывать.

## Восстановление после сбоя компьютера, 29 октября

Проверено чтением: main `89ff040`, 27 зарегистрированных рабочих копий, Git fsck без ошибок целостности.
Три последних аналитических коммита пока локальны. Сохранены отдельный Git bundle всех refs, полная копия
Git metadata, незакоммиченные/неигнорируемые файлы рабочих копий, брифы, статусы, почта и последние результаты
C5z/CL31: `E:/civ5-recovery-20261029-131446/RECOVERY.md`. Восстановление bundle в отдельный bare-репозиторий
и применимость всех трёх tracked WIP-патчей к восстановленным базам проверены. Большие ignored-данные целиком не дублировались.

C5z (`9ec00f7`, ещё 7 изменённых файлов) и CL31 (`7ae98a5`, ещё 6 изменённых и 1 новый файл) оборвались до
`impl-status.md`; старые PID и ожидавшиеся часы запуска недействительны. Последний C5z journal имеет нулевой хвост,
финального smoke-отчёта нет; CL31 state31-05 оборван на T170. Это не принятые результаты. CL32/C8a имеют брифы,
но признаков запуска не найдено. Последний опубликованный пакет — cl30, все 17 файлов совпали с SHA256SUMS.
Выборочная проверка C6y, S2 supplement18 и аналитических пакетов подтвердила прежние хэши; их границы приёмки не расширены.

Продолжение: отдельным реализаторам довести существующие C5z (play/save/reload) и CL31, затем CL32/C8a (Trade/A04).
Последнее письмо Fable дополнительно назначило art-continent провайдер CL32, передачу в S2 — S2c.
Аналитик сохраняет отдельную роль и потребительскую приёмку. Продуктовые сборки/прогоны в ходе восстановления не запускались.

## T1 — проверки пути запуска владельца, 21 октября (DONE, ветка codex/T1)

`python -m unittest client.tools.test_play`: 21 тест за ~1 с, без ядра, сборки и сети, данные во временном каталоге на E:.
Покрыты выбор пакета clNN и проверка SHA256SUMS, правило junction client/out, порядок prepare → build → шлюзы → клиент,
сев сейва, `--memory-cap-mb`, `--mode measure`, итог m4-ui и хранение прогонов. Проверены и режимы PLAY в c5h_prepare,
sv_gate и c7d_fonts, а без PLAY — прежний список worktree. В play.py исправлено 5 дефектов. Главный из них: junction на
другой корень останавливал запуск, и при каждом новом clNN его пришлось бы удалять вручную; теперь он перенаправляется.
Остальные: пустой каталог пакетов, пустой или битый SHA256SUMS, чужие каталоги в runs, отсутствие m4-ui.json. Подробно —
в host/REPORT.md «T1».

## C5x — M4 на cl27, память, LA1, 21 октября (PARTIAL, ветка codex/C5x)

M4 закрыт до T140 на cl27: 10/10 ходов через оригинальный UI (`--sv-camera`), сейв на T140 через GameMenu → SaveMenu.
Стоп T138 — клиентский: клик производства в CityView подаёт `production_push` и `UI.SelectCity` следующего города
(строка 60); второй город отвечается в его CityView. По пути — заставки (TechAwardPopup встаёт в очередь после полной
таблицы PopupPriority) и клики только-UI внутри возвращённого выбора (QUIRKS Q-010). Перезагрузка T140 падает 0xC0000005
в начале поколения 0 (Q7), повтор, прогон без камеры и гейты c5g не прогнаны. Память: H130 4,69 → 3,44 ГБ, рост
171 → 126 МБ/ход, пик 7,6 → 6,9 ГБ; плато ≤ 4 ГБ не достигнуто (4,4 ГБ на T139). LA1: PopupPriority 70/70, QueuePopup nil → 0
(Q-003), Keys 38/38, дыр клиента 3/7, «CL-запрос» — client/spec/c5x-open-questions.md Q1. Отчёт: host/REPORT.md «C5x».

**Аналитический ответ C5x Q2 (21 октября):** определён переход Root Trade → исходный DiploTrade:
подготовка сделки ядром, его настоящая реплика, затем существующий `AILeaderMessage(AI,3,speech,15,-1)`.
Ответ и приёмочные случаи — [c5e-human-trade.md](client/spec/c5e-human-trade.md). Снят пробел семантики вызова,
но интеграция открыта: ядро пока не допускает этот переход, а обёртка клика требует терминальный ответ.
Нужна операция навигации с сохранением запроса и scratch; state4/41 не подменяют human Trade. Реальный клик,
проверка потребителя и визуальная приёмка пока NOT RUN; host/client реализация аналитиком не менялась. Fable назначил
ядро CL32, клиент C8a; C5z продолжает play/save-load. После пакета CL32 — потребительская приёмка Astra.


**A04 / C5t Q3, 21 октября:** исправлено предположение о правом клике: принятый VP WorldView уже содержит
plain/Shift-обработчик, а обе Game.SelectionList-функции зарегистрированы в текущем C5z. Дублирующая реализация
не нужна. Открыты допуск/учёт прямой команды, обновление снимка мира и резервное движение после ошибки/раннего
выхода Lua. [C5t Q3](client/spec/c5t-open-questions.md) задаёт следующий сквозной опыт с существующим чтением очереди.
Снята неопределённость загрузки WorldView в одном прогоне; в сохранённой трассе правый release не зафиксирован. Исходный каталог
прогона стал недоступен до независимого повторного чтения, сохранены извлечения и хэши. Независимое ревью касается
исходного маршрута и границ доказательств; интеграция правого клика и визуальный результат пока NOT RUN. Пробу берёт C8a;
первичные результаты сохраняются до приёмки Astra в `E:/civ5-moved/probes/a04`.


**S2, 21 октября — следующие необходимые входы:** [C6i handoff](client/spec/3d/c6i-handoff.md) уточнён после
потребительского readback и отдельных независимых ревью. 13 оставшихся A07-строк не участвуют в текущем видимом
T128; следующий вопрос G03 — выбранная whale-модель и поведение её отсутствующего trigger, без нового supplement.
Для art-continent найден конкретный провайдерный пробел: getter уже есть, но host/живой снимок не передают поле,
а S2 сохраняет null. Нужны видимое поле, совместимая новая выборка и передача потребителю; старые v2-данные,
скрытые клетки и границы returned-decision сохраняются. Реализация и новый сквозной замер ещё открыты.

## C5w — утечка памяти клиента, 20–21 октября (PARTIAL, ветка codex/C5w)

Замер, разложение и исправление роста памяти клиента в M4 (решение 166). Журнал `client/out/c5w-memory.jsonl` (private,
GPU через DXGI, Lua, кэши, J-журналы, кучи) и постоянный гейт `CIV5_CLIENT_MEMORY_CAP_MB` (8192 по умолчанию, exit 86 с
причиной; пик — в квитанциях c5j_dev/c5g_check/c5g_m4_run). Причины: история событий ядра в `effects` (+386 МБ за ход ИИ),
журнал вызовов Lua (609 МБ после загрузки), неотданная память кучи MSVCR90 (1,2–2,9 ГБ), целые FPK (472 МБ), копии XML узлов;
ядро не течёт (civ5core64 ≈ 0, gamecore +69 МБ). После исправлений (сжатие журнала, выгрузка истории на диск, Segment Heap,
отображение FPK): T128 4,06 → 2,39 ГБ, H130 7,33 → 4,68 ГБ, рост между ходами ~1055 → ~168 МБ/ход, пик на T13x 7,3 ГБ
(внутри ходов ИИ), M4 8/10 без стопа по памяти; цель ≤ 4 ГБ и плато не достигнуты (остаток — client/spec/c5w-open-questions.md
Q3–Q5). Сейв/перезагрузка T140 и пункты LA1 — C5x. Отчёт: host/REPORT.md «C5w».


## Q1 — реестр QUIRKS.md заполнен задним числом, 21 октября (DONE, ветка codex/Q1)

Статика, решение 168: в `QUIRKS.md` 98 строк (добавлено 89: DLL 24 / exe 58 / Lua-UI 4 / данные 3; тронет геймплей да 25 /
нет 52 / неизвестно 12; повторяем 26 / отклонились 63). Каждый VP-патч — своя строка (Q-010…Q-025); Q-027 — три набора
правил VP (x86 V3 5 патчей, проверка x86 11, ядро x64 21). Сводка и 11 кандидатов на починку после играбельной игры — под
таблицей; с «да» (только решением владельца) — Q-017, Q-027, Q-044, Q-078 (прокладка GameEvents x86-хоста выходит из
TestAll/TestAny досрочно). Проверка формата `python tools/quirks_check.py` (+ `tools/test_quirks_check.py`, 3 OK) —
новые строки §9a проверять ею. Черновики обхода — `E:\civ5-q1-20261021`.

## C5y — запуск одной командой, 21 октября (ветка codex/C5y)

`python client\tools\play.py` (или `client\tools\play.cmd`): последний пакет `clNN` из E:\civ5-bundles с проверкой
SHA256SUMS, данные в `E:\civ5-play\clNN` (client/out — junction туда), подготовка через `c5h_prepare.py` (хук
`CIV5_PLAY_ROOT` в sv_gate/c5h_prepare/c7d_fonts, код не скопирован), сборка клиента при первом запуске, шлюзы памяти/диска
и слота ядра (ждёт, чужое не завершает), затем оригинальный LoadMenu → сейв → LoadScreen → мир под HUD (`--m4 fresh`).
Первый запуск на пустом корне один раз создаёт ручной сейв из копии сейва владельца через GameMenu → SaveMenu (`--m4 save`).
`CIV5_CLIENT_MEMORY_CAP_MB` (8192) передаётся; читает его клиент только после слияния C5w. Ограничения клиента (без правки
client/src): корень приватных сейвов зашит (используется `E:\civ5-c7d-20261016\saves`), игрового цикла после загрузки нет —
окно закрывается, кадры пишутся всегда. Вопросы: client/spec/c5y-open-questions.md; хэши: stand/evidence/c5y-play.json.

## CL30 — прогонщик RG1 на cl27, замеры строк 70–79 и пакет cl30, 21 октября (PARTIAL, движок)

**Прогонщик RG1 работает** (отсоединённый, pid 19896, данные `E:\civ5-cl30-20261021\regress`, проба `host/cl30_probe`, пакет
cl27 по хэшу): сверка «прогонщик = regressions.py» на `unit-build_remove_forest` — PASS = PASS, 22 поля sha256 равны (6 различий —
журналы с именем каталога и замеры памяти); прошло строк PASS 9 / FAIL 0 / NOT RUN 151 к статусу (в очереди 150, оценка 6.9 ч); правило окна `<data>/UNTIL` по типичной длине строки (решение
170 (c), тест). PAUSE этого прогонщика — `C:\Dev\_Personal\_Mods\civ5-cl30\stand\regress\PAUSE` (живёт, пока жив worktree).
**Долгая партия T130→T160 PASS** на cl30 (state30-05): новые блокирующие окна — городское событие T139 и политика T143 — 0 отказов,
состояние равно; сейв T160 + перезагрузка равны по строке 47; клик уведомления T139 меняет сериализуемое состояние, поэтому T140
клиентского пути `0db5dc64…`, а не `a9ef66f3…` пути политики. **Строки:** 77 (CityView 5/5), 78 (лидер 24/24), чтения 70/71/72/74/75/76
(39/39, внутри ответа 23/23), 79 подтверждена для политики и TechTree; попапы 70/71/72/75/76 и шпионские/игровые события — NOT RUN
(не встретились до T160). **Строка 59: TechPanel 0 отказов** (`HasReachedEra` — любое int32). Исправления по замеру: проверка шпиона
(PRECONDITION VP, QUIRKS Q-010), чтения CL29 внутри ответа клика, перевыбор ответа после переписи. **trade-gift:** PASS, результат равен прежнему (те же 28 ходов, команды, ответы и конечное состояние; перезагрузка равна); копий 24 → 1, аудитов 41 → 1; 2354 → 1774 с (−220 с за вычетом 360 с ожидания памяти в старом прогоне).
Пакет `E:\civ5-cl30-20261021\host-out\cl30` (civ5core64 `82f9ea1b…`, остальное = cl27), 17/17.

---

## S2b — статический остаток S2a, 20 октября (DONE, ветка codex/S2b)

G02/G03/G04/A07 из реестра P1 — данные и проверки в `client/s2/s2b.py`, без рендера и ядра. **G02:** все три файла
диагностированы по индексу установленной игры и модов (46 327 имён, все таблицы FPK) — под точным ключом нет ни одного, действие
загрузчика — пропуск с причиной; у оливы есть переставленный близнец `pil_olive_trees_diff.dds` (импорт VP, не алиас), Gibraltar H —
только в Shared-таблице (в пакетной — Euro_Mountain_Base_H), триггер кита не поставлен нигде. **G03:** только видимые плоты — 7 типов
улучшений на 16 плотах, дороги на 6; 341 строка лэндмарков с пометкой отношения к ресурсу (выбора нет), дороги — `Road_*` из
RoadsandRails_new.gr2 и мосты; **кандидатов 278, неразрешённых 23** (18 — строки БД вне C6i, 2 — G02, 3 — пробел индекса C6i:
loose .ftsxml в DLC/Shared/Buildings есть на диске). **G04:** 2 правила — поколение наблюдения в каждом файле знаний и X-wrap =
`flags & 1` (сейв решает). **A07:** 5/36 замкнуто каталогами C6i, 31 — вне каталога (их FXSXML установлены). Тесты
`client/s2/test_s2b.py` 10 OK; данные `E:\civ5-s2b-20261020\out`; вопросы `client/s2/s2b-open-questions.md` (10).

---

## LG1 — карта появления окон долгой партии, 20 октября (DONE)

`stand/longgame/windows.py` строит карту из modded.db, правил VP и карты CL28 (`stand/evidence/lg1-window-map.json`,
README с таблицей окно → условие → ход → сейв). 80/80 окон с условием, 68 с оценкой хода, 12 NOT REACHABLE (строка 76
голосование ООН: NOTIFICATION_DIPLO_VOTE в VP не создаётся; строка 75 Майя — владелец играет Римом), 12 — только после
T189 (Конгресс ~T216 по ИИ / T257 по владельцу, археология ~T323, идеология, эпоха Средневековья — граница T184–T203).
Порядок для CL29/CL30 и C5w: 78, 79, 80 → 77 → 73, 83 → 74 → 71, 81, 82, 84 → 70 → 72. Сейвы: строки 70, 73, 77, 79, 80,
81, 82, 84 закрыты существующими сейвами/лабами (все на astra-cl0 T139); новые лабы нужны для 71 (захват боем), 72, 74
(шпионское событие), 78 (неувиденные сообщения ИИ), 83 (новая эпоха, своё чудо).

---

## LA1 — константы и перечисления оригинального Lua против клиента, 20 октября (DONE, статика)

`host/lua_audit/constants.py` (+ `la1_gaps.py`, тесты 5 OK), evidence `stand/evidence/la1-constants-audit.json`, порядок
правок для C5w — `host/lua_audit/la1-handoff.md`. Вход CL28 (259 файлов). **Таблиц 66, ключей читается 934; nil у клиента 83**
(+18 nil и в оригинале: остатки BE, опечатки), **в блокирующих окнах 8 имён / 10 окон**: `PopupPriority` задан на 17 из 70
значений — `SocialPolicy` (политики, идеология, пантеон, религия, археология), `eUtmost` (ChooseFreeItem), `DiploVote`,
`VoteResults` (Конгресс), `GenericPopup` (судьба города) идут в `QueuePopup` как nil — стоп TechTree повторится; полная
таблица — `client/spec/c7c-popup-data.json`. Плюс расхождение с контрактом: `QueuePopup` по C2-POPUP-02 берёт
`lua_tointeger` (nil → 0), клиент — `luaL_checknumber`. Нет таблиц `GameViewTypes` (InGame.lua:1307), `EndGameTypes` (экран
конца партии), `NetKicked` — значения нужны контрактом от аналитика. `Keys`: 38 ключей Win32 (WorldView.lua:189 падает на
каждой клавише при моде Squads). 45 таблиц DLL и 5 таблиц из БД полны. **65/65 клиентских дыр CL28 разобраны**: 21 уже
имеют провайдер (CL28 их не увидел), в партии 15 клиентских, 8 через ядро, 4 — замер; E25: 2/3 разрешены
(`CanRangeStrikeAt` — City и Unit по-настоящему). Коммиты локально на codex/LA1.

## S2a — подготовка S2 без выбора стека, 20 октября (DONE)

Шаги 1–3 порядка работ C6i (`client/spec/3d/c6i-handoff.md`) сделаны как данные и проверки в `client/s2/`, без кода рендера
и без решения S1d. **Шаг 1:** базис C6h (Z вверх, чётность нечётных рядов, 166×118, без wrap; заголовок EuroGiant прочитан),
семь якорей с наземной Z = `null`, одна точка конверсии осей (`to_renderer`: `native-z-up` / `y-up-rh`), векторов **111/111 PASS**
(c6h-world, c6h-pick3d, c6i owner_anchor/source_height). **Шаг 2:** знания из квалифицированного наблюдения CL5 T128 игрока 0
(`obs_initial_p0.json`, байт в байт равно отдельному хосту): **видно 204 / скрыто 2800 / не открыто 16 584**, у скрытых только
запомненные владелец/улучшение/дорога. **Шаг 3:** ID через `modded.db` клиента (0 ошибок; теги совпадают с C6i, в лэндмарках
36 строк БД вне каталога C6i), **кандидатов 253, неразрешённых 3**, арт-континент — явный запрос (нет в наблюдении). Тесты
`client/s2/test_s2a.py` 10 OK; данные сохранены в `E:\civ5-moved\s2a` (хэши сверены после переноса); доказательства: stand/evidence/s2a-summary.json; вопросы
(12): client/s2/s2a-open-questions.md; отчёт: host/REPORT.md «S2a».

---

**RG1 (прогонщик регрессий, 20 октября, PARTIAL):** `stand/regress/runner.py` — отсоединённый прогонщик очереди регрессий: очередь, порядок и прогон строки берёт из `regressions.py` самой пробы (по строке за партию через `--only`), ждёт память 4096 МБ через `host/memory_gate.py` перед каждым нативным стартом, пишет ledger до и после каждой строки (длительность, ожидание памяти отдельно от времени ядра), переживает обрывы (перезапуск = продолжение; живое ядро дожидается, второе не запускает), ограничивает свой объём на E: 40 ГиБ и после строки оставляет только отчёты. Слот: пока есть файл PAUSE (по умолчанию `stand/regress/PAUSE`), новая строка не стартует; `<data>/STOP` — выход после текущей строки; сам прогонщик ничего не убивает. Сводка — `status.py`, evidence — `report.py`. Тестов 6/6; сухой прогон на подставном ядре с двумя обрывами и PAUSE — PASS. Настоящий ряд NOT RUN: проба cl26 работает только из удалённого worktree `civ5-cl26`; первый настоящий пакет запускает лид после CL27 (команда в `stand/regress/README.md`).

---

## CL28 — статический аудит Lua API долгой партии, 20 октября (DONE, движок)

Инструмент `host/lua_audit/audit.py` (тест `test_audit.py`) прошёл весь оригинальный Lua UI, который загружает клиент (183 контекста `client/spec/m2-contexts.json` + корни экрана лидера), с include-замыканием: 259 файлов, 2 663 имени, 19 199 мест. Провайдеры взяты из исходников: регистрации VP, списки окна в host/core, установленные ядром UI/Network/Locale, литералы клиента. В возвращённом выборе без провайдера 1 206 имён (движок 1 141, клиент 65; 1 123 из них — родные VP, которые работают вне окна). Карта окон: 80 (20 блокирующих); в собственных файлах блокирующих окон 70 имён без провайдера, ещё 182 — только во включаемых (в основном подсказки InfoTooltipInclude). Строки-проекты 70–84 в host/CONTRACT.md (не допущены, нативного замера не было). Сверка с CL10 и строками 48–60 — 1 расхождение (строка 50, вызов вне окна). Evidence: `stand/evidence/cl28-lua-api-audit.json`; подробности — host/REPORT.md «CL28». Нативное ядро не запускалось, сборок не было.

## Astra — работа возобновлена 20 октября (решение 161)

Владелец снял паузу. C6y остаётся принятой в своём snapshot scope; новая реализация не запускается.
Перед run04 сверен main `56ea239`: Fable ведёт C5w (сначала утечка памяти); CL27/CL29 приостановлены. Аналитический приоритет —
фактический вход G0 для сквозного воспроизведения высот; параллельный вопрос — родное управление
стратегической камерой (C5u Q5). Клиентские файлы и действующие брифы Fable остаются в его владении.
Появившиеся после C6y карта и баннеры C5s/C5t учитываются как отдельный принятый результат.
**Первый результат возобновления:** в реальном исследовательском процессе подтверждена постановка точки G0,
но загрузка сейва не началась: окно NoCEG недоступно для управления; G0 не получен. Собственная сессия
закрыта с подтверждённым OS exit, входные файлы неизменны. По камере независимое ревью подтвердило
статический путь edge events → controller → strategic refresh. Дополнительно проверены Lua-обработчики стрелок
в WorldView и отдельная native wheel-ветка; прежняя гипотеза exe-only для стрелок исправлена. Реальная доставка,
численная калибровка и видимый результат ещё открыты.
Краткий ответ для C5w — `client/spec/c5u-open-questions.md`, Q5. Нового контракта или клиентской реализации нет.
В отдельной research copy исправлен документированный шаг настройки: resolver NoCEG сохранён в резервной копии,
на его место возвращена исходная подписанная Valve Steam API DLL; EXE неизменён. **Run02 завершён:** после
прямого gate 11 GiB процесс поставил G0 и вышел с OS code 0 до меню/загрузки; точка не сработала, генерация 0/7.
Steam одновременно записал relaunch и запустил отдельный installed DX9, закрытый из главного меню через Exit.
Оба выхода подтверждены удерживаемыми дескрипторами; принудительного завершения не было. После закрытия
из 23 закреплённых источников content-хэши изменились только у двух cache DB (resources 57→42, features 25
прежние); это не эффективное состояние выбранного сейва и не повод восстанавливать кэш. Независимое review
подтвердило failed acquisition. **Run03 завершён и независимо проверен:** с development AppID input только
в research copy запущенный исследовательский DX11-процесс дошёл до собственного главного меню. Прямые измерения
после проверенных imported calls: RestartAppIfNecessary — AL=0 (при EAX=0x2200), SteamAPI_Init — AL=1.
Обычный Exit/Yes и удерживаемый дескриптор подтвердили OS exit 0; временный AppID удалён после проверки
точных байтов. Из 23 источников снова изменились только две cache DB, resources остались 42. Сейв и G0
не загружались/не снимались; генерация 0/7. Следующая недостающая зависимость — фактическое состояние
выбранного сейва, эффективных модов, модулей и БД перед G0.
**Run04 выполнен и закрыт — failed acquisition:** после завершения C5w b04 и свежего gate
(direct 10 724 MiB ≥ 6144) исследовательский процесс поставил process-wide one-shot G0. До наблюдаемого
меню/selected Load процесс завершился с `0x8000DEAD`; перед этим CDB записал `SetContext failed 0x80070005`.
G0 не наблюдался и не захвачен; успешная постановка не доказывает последующее распространение точки на потоки.
Причина завершения не установлена. Retained OS exit подтверждён, CDB закрыт после EXIT_PROCESS,
временный AppID удалён. Из 23 источников изменились только две cache DB. Независимое outcome review закрыто.
Ранее неполный фильтр процессов пропускал Fable `client.exe`; проверка пути исправлена и отдельно проверена
до запуска. Пересечения с b04 не было. Готов также независимо проверенный offline adapter для новой пары
дампов, но actual G0 и same-session final reference отсутствуют; генерация 0/7. Module-resident каталог
не объявляется доказательством active GameContext, старые высоты не являются oracle. Первая недостающая
зависимость — рабочий путь получения состояния выбранного сейва. Повторный запуск не назначен;
новых задач не начато. Evidence: `E:\civ5-astra-resume-20261020\g0-run-04\note.md` и `outcome-review/review.md`.
Последующий статический разбор и независимое review подтвердили явный `ExitProcess(0x8000DEAD)` в обоих EXE,
но фактический вход в этот путь не наблюдался. Сравнение run03/run04 не доказывает причинность SetContext.
**Run05 выполнен и закрыт — acquisition снова FAILED до selected Load.** В живом процессе проверены
полные байты статического пути выхода и его import slot; обе аппаратные точки приняты, но при
EXIT_PROCESS `0x8000DEAD` остались несработавшими. Это не исключает вызов функций: фактическая доставка
точек не квалифицирована. Retained OS exit, закрытие CDB и удаление своего AppID независимо проверены;
из 23 источников снова изменились только две cache DB. G0 и новый final reference отсутствуют.
Ближайшее полезное наблюдение — запись исключения и стек первого C++ EH фактического primary-потока
с проверкой стадии; прежний опыт без изменений не повторять. Это ещё не наблюдение exit caller.
Run05 прошёл даже строгий direct gate (11 691 MiB); нехватка памяти как причина не установлена.
Допуск учитывает подтверждённое расширение Z: по решению 169; решение о собственном запуске Astra принимает по текущим ресурсам и процессам.
Evidence: `E:\civ5-astra-resume-20261020\g0-run-05\note.md` и `outcome-review/review.md`.
**Run06 выполнен и полностью закрыт 21 октября:** после маркера завершения инициализации впервые сняты
запись исключения фактического primary-потока, один диагностический стек (8 кадров с предупреждением unwind)
и 256 проверенных байтов стека. Это новый вход для разбора startup blocker; до selected Load процесс снова
сам завершился с `0x8000DEAD`. На остановленном primary прочитаны регистры обеих аппаратных точек;
к выходу обе остались несработавшими. Наблюдение не доказывает последующую доставку точек или exit caller.
Фильтр EH восстановлен, подтверждённое first-chance событие продолжено как not-handled; затем получены
EXIT_PROCESS, retained OS exit и освобождение внешней оболочки. Принудительного завершения не было;
свой AppID удалён после проверки байтов. Из 23 источников изменились только две cache DB.
По прямому указанию владельца Astra самостоятельно допустила эту попытку параллельно точным наблюдённым
C5x/CL30 процессам: проверены модули, RG1 PAUSE/отсутствие running rows и физическая память ≥8 GiB.
Z действительно настроен 8–48 GiB; учтён рост до лимита, а не предположение о фиксированных 8 GiB.
Чужие процессы/PAUSE не менялись; тихая машина и performance acceptance не заявлены.
G0, эффективное состояние выбранного сейва и новый final reference всё ещё отсутствуют; генерация 0/7.
После run06 ближайшая зависимость — квалифицировать загруженные байты/IAT найденного throw-участка и фактическое
продолжение после EH либо caller завершения. Причина выхода пока не установлена; идентичный повтор не назначен.
Evidence: `E:\civ5-astra-resume-20261020\g0-run-06\note.md`, `result.json` и `outcome-review/review.md`.
Run07 (21 октября) квалифицировал 396 загруженных байтов, IAT и фактическую SEH-запись; затем наблюдал
вход и возврат её обработчика на том же первичном потоке. Полные ограниченные снимки показали EAX=0,
ExceptionFlags 1→0 и обнуление сохранённых Dr0/Dr1/Dr7; остальные байты снятых ER/CONTEXT не изменились.
Сохранённый CONTEXT отделён от текущих регистров отладчика: восстановление контекста Windows и путь
после него не наблюдались. Затем процесс завершился с 8000DEAD; причина выхода и его caller неизвестны.
G0, новый reference и квалифицированное состояние генерации не получены (0/7). Попытка закрыта без
принудительного завершения, собственные AppID и RG1 PAUSE удалены. Независимое outcome review — scoped PASS;
фактический порядок EXIT/exited → qd → retained OS receipt → outer release явно отделён от неточной
формулировки proposal. Восстановление контекста/фактическое продолжение и caller выхода остались неизвестны;
это не условие следующей попытки получить выбранное входное состояние. Evidence: `E:\civ5-astra-resume-20261020\g0-run-07\note.md`, `result.json`,
`outcome-review/review.md` и `outcome-review/pins.json`.
**Run08 (21 октября) дошёл до главного меню, acquisition закрыта с UI_CONTROL_UNAVAILABLE.**
Оба ранних API-return one-shot фактически сработали и снялись (Restart AL=0, Init AL=1); G0 через startup
не переносился. После них установлен узкий фильтр загрузки ядра; два фактических pre-menu события базового
Expansion2 продолжены без G0. Главное меню сохранено, но открыть Mods не удалось: инструмент дважды
не активировал окно, затем не доставил клики Mods и обычного Exit. Это не доказательство зависания игры,
отказа активации модов или отсутствия позднего LD: Mods→Next вообще не начат. Причина прежних выходов
8000DEAD не установлена; сравнение запусков не является причинным A/B.
Собственная попытка прекращена по отдельному проверенному lifecycle amendment с точной identity на одном
удержанном caller handle; CDB EXIT/exited → qd → retained OS `0xC6F00001` → outer release подтверждены.
Флаги неизменённого observer `cancel_requested=false`/`NOT_EVALUATED` описывают его собственные действия,
а не штатный выход: итог связан с отдельным external-cancel receipt. AppID и собственная RG1 PAUSE удалены;
прогонщик Fable продолжил работу. Из 23 файлов изменились только две cache DB. Ближайшая зависимость —
работающее управление окном для фактических Mods→Next/выбранного Load; поздняя остановка и G0 ещё не проверены.
Нового reference нет, генерация 0/7; C6y остаётся отдельным принятым снимком. Evidence:
`E:\civ5-astra-resume-20261020\g0-run-08\note.md`, `result.json`, `main-menu.png`, `cleanup-review/code-review.md`.
Каталог C6i уже закрывает четыре существующих trigger-запроса: неизменённый G03 даёт 20 вместо 23 unresolved.
Дополнение 18 моделей принято в offline-интеграции: Fable применил два обновления ожиданий test_s2b,
main `791f2fd` проверен с квалифицированной DB — 20 тестов реального S2-потребителя без пропусков и все
67 обязательных combined checks PASS (существующие skips/expected failure перечислены в receipt).
Предыдущий полный CLI (20→2 unresolved, A07 5→23 из 36) применим по неизменным данным/коду/DB; повторно
в этом раунде не запускался. Evidence: `E:\civ5-catalog-20261020\model-final-20261021-130520\acceptance.json`.
Native art binding, выбор строки, эффекты и визуальная приёмка остаются открыты. Разбор LocationSelect с конкретным callback/list-state пробелом опубликован
в `client/spec/c5t-open-questions.md`, Q3; текущий C6f fallback сохранён. Все обязательные combined checks PASS.
Ответ на три таблицы LA1 — `client/spec/la1-exe-enums.md` и `.json`: 21 точное целое значение,
включая все 16 ключей реальных Lua-потребителей. Source/consumer review независимо подтвердило значения;
границы свежих таблиц и обычного destination исправлены по замечаниям. Это вход для C5x:
клиентская установка таблиц, доставка событий и видимый результат остаются NOT RUN.
S2b Q3 Gibraltar закрыт как source/consumer ответ в `client/spec/3d/c6i-handoff.md`: обе TerrainDef сохранены,
Shared имеет только conditional C4j admission; packed heightmap и compiled piece channels не подменяют
missing Generic heightmap. Native table→row→resource load остаётся необходимым наблюдением перед material binding.
Короткое уточнение опубликовано `ece90c0`, независимое review и обязательные combined checks прошли.

## C5u — клиент на cl24/cl25, 20 октября (PARTIAL)

**TechTree на T134 кликабелен: причина была в клиенте.** Перепись кнопок в окне T134 показала, что локальные переменные
TechTree (`g_activePlayer`, наука включена) равны чтениям активного игрока по всем 82 техам, а 68 TechButton несут левый
клик. Но `techtree.xml` (и `eventchoicepopupcity.xml`) не числился в экранном HUD (`m2Ownership`), поэтому открытое
дерево не рисовалось и `find()` его кнопки отвергал. Клик внутри возвращённого выбора идёт через движковый CL9
`Network.SendResearch` (строка 55). На cl24 M4 8/10 (T130–T137, Optics через TechButton). **T138 — CL-запрос (Q3):**
EUI CityView.lua:1189 вызывает `UI.SelectCity`, которого нет ни в клиенте, ни в ядре cl24/cl25. Гейты build-07 PASS
(M1 707/707, P2 ×3, SV 915/22/131, схемы 14/14, M2 120/125, M3 → H130; R129/H130 = C5s/C5t; аудит 0). **cl25:** клик
по карте выбирает укреплённого воина 1758, правый клик подаёт ход (карта → команда YES); снимок знаний внутри
возвращённых решений читается заново (`stale_in_decision` 0 из 44 кадров). Сейв на T137 и перезагрузка (свежий процесс
и в том же процессе) равны, повтор w25 = w25b (37 контрольных точек). Камера (п. 4) NOT RUN. Вопросы: client/spec/c5u-open-questions.md; доказательства:
stand/evidence/c5u-m4.json; отчёт: host/REPORT.md «C5u».

**CL27 (движок, 20 октября, PARTIAL):** запросов C5v **0/0** (файл вопросов появился в 20:17: Q1–Q4 — клиентские правки и вопросы аналитику, CL-запроса нет; `UI.SelectCity` по пути клиента клиент ещё не замерил). Регрессии **PASS 11 / FAIL 0 / NOT RUN 149** (партия 1 с unit-build_remove на бинарниках cl26; cl5-canonical обрезан сроком допуска после 37 мин ожидания памяти; партия 2 не запускалась — сессия стояла с 20:44 до 22:40, вероятно пауза сессии). Длинные строки — почти целиком ожидания памяти (клиент C5v ~9.8 ГБ commit); trade-gift — 28 ходов ИИ с проверками каждый ход; предложения в host/core/README.md «CL27». **Перезагрузка T140-сейва state26-01 на cl26: YES** (состояние `4f048e3b…` = перезагрузка CL25, наблюдение равно); повторная пара NOT RUN. **TechPanel (строка 59): не 0** — `Game.GetBuildingYieldChange/Modifier`, `Player.GetScalingNationalPopulationRequired` допущены, перепись 63/63, состояние равно; дальше `Player.HasReachedEra` (12). M4 на cl27 до T140: `a9ef66f3…`, сейв и перезагрузка равны (строка 47). Пакет `E:\civ5-cl27-20261020\host-out\cl27` (civ5core64 `7d65bc4d…`, остальное = cl26 по хэшу) — в `E:\civ5-bundles` не копировал.

**CL26 (движок, 20 октября, PARTIAL):** регрессии **PASS 13 / FAIL 0 / NOT RUN 147** за две партии (каждая — отдельная фоновая команда без обёртки): прерванная в CL25 trade-embassy-duplicate теперь PASS, затем trade-gift, trade-gold, trade-gpt, trade-malformed, trade-t139-accept и семь unit-build — PASS; партия 1 на бинарниках cl25, партия 2 на cl26. **C5u Q3 (CL-запрос, строка 60):** `UI.SelectCity` в возвращённом выборе производства реализован — внутри ответа ставится в очередь и после принятого ответа выполняется как общий `city_select` (выбранный город, экран города, родной запрос производства при пустой очереди), `UI.LookAtSelectionPlot` допущен в окне; **замер NOT RUN** (на пути пробы в T138 у второго города очередь не пуста). **TechPanel (строка 59): не 0** — `GetBuildingProductionNeeded` (Player/City), `GetBuildingClassCount/Making` допущены, перепись 56/56, состояние равно; ошибка `Locale.Lookup` была следствием nil от отказов и ушла; дальше `Game.GetBuildingYieldChange`, `GetBuildingYieldModifier`, `GetScalingNationalPopulationRequired`. M4 на cl26 до T140: состояние `a9ef66f3…` (= CL24/CL25), сейв записан, перезагрузка NOT RUN (прогон остановлен лимитом фоновой команды). Пакет `E:\civ5-cl26-20261020\host-out\cl26` (civ5core64 `ec212765…`, остальное = cl25 по хэшу) — в `E:\civ5-bundles` не копировал.

## C5t — клиент на cl23/cl24, 20 октября (PARTIAL)

**Стадия 3: стратегический вид стал миром живой сессии M3/M4.** Карта (местность, туман, границы, реки, города, юниты)
рисуется под оригинальным HUD в каждом кадре M3/M4. После каждой команды она обновляется из свежего снимка знаний
команды; внутри возвращённого решения рисуется последний снимок (он помечен). Покрыто 5 ходов, 11 слоёв. Баннеры
CityBannerManager проецируются в стратегическом виде без Z (правило C4l, калибровка CAMERA-04 на клетках (0,0)/(1,1)):
Рим и Кумы нарисованы над своими городами. Клик по карте выбирает юнита через оригинальный InGame `ClickSelect` →
`UI.LocationSelect`. Хода нет: ядро не предлагает `move_to` для укреплённого или спящего юнита (CL-запрос Q4, строка
57 CL24 — проект), а кнопки Wake в UnitPanel нет. Аудит 0, R129/H130 = C5s во всех восьми прогонах. **cl24
использован:** стоп движка в TechTree снят, но M4 = 4/10. Все кнопки TechTree теряют клик в
`RefreshDisplayOfSpecificTech` (Q5); это сторона клиента, следующий замер — по кнопкам. Сейв T140, перезагрузки и
повтор на cl24 — NOT RUN; гейт M2 — NOT RUN. Вопросы — [c5t-open-questions.md](client/spec/c5t-open-questions.md),
отчёт — host/REPORT.md «C5t».


## C5s — клиент на cl22, 20 октября (PARTIAL)

Строки CL22 проведены в клиенте. **Окно ответа лидера (строка 48)** работает так: после ответа на T131 клиент читает
`CL22.LeaderReplyOpened`, доставляет реплику Венеции «Fantastic.» в оригинальный DiscussionDialog и закрывает окно его
кнопкой Back (`UI.RequestLeaveLeader`, без команды), после чего ход продолжается. **Выход 78 на T132 закрыт (строка 50):**
`GetRecommendedWorkerPlots` возвращает клетку (66,38). **Аудит C5b на cl22 = 0.** **M4 идёт через оригинальный UI
T130 → T134:** производство, оба диалога T131/T133, приказы юнитам. На T134 его останавливает движок: в окне
возвращённого выбора исследования ядро отказывает `Player.GetCivilizationBuilding` (TechButtonInclude.lua:154) слушателю
показа TechTree, и кнопки технологий остаются без колбэков. Сейв на T133 (последний ход перед остановкой) сделан через оригинальное меню. Перезагрузка в свежем процессе и в том же процессе дала равное состояние; повтор двух прогонов тоже равен. По пути исправлены три клиентские ошибки: тип блокировки
после продолжения, доставка колбэков перед уведомлением, `PopupPriority.InGameUtmost`. **Стадия 3 начата:** в
квалифицированном снимке T129 измеренная камера C6n (именованная фикстура) проецирует якоря, и оригинальный
CityBannerManager впервые рисует баннер города — «ROME» в центре экрана. В пути M3/M4 баннеры (47) создаются, строки
1833 и ветка после 1597 выполняются. CL-запросов 10, первый блокирует M4. Вопросы —
[c5s-open-questions.md](client/spec/c5s-open-questions.md), отчёт — host/REPORT.md «C5s».

## Astra — C6y принята в ограниченном снимке; новые задачи на паузе

---

**CL25 (движок, 20 октября, PARTIAL):** запросы C5t закрыты 2/2. **Q4 (строка 57 теперь действует):** ход выбранной укреплённой/спящей/на страже головы — как родной selectionListMove (`PushMission(MOVE_TO)` очищает очередь и будит юнит): `move_to`/`move`/высадка предлагаются и принимаются для такого юнита (`moveHeadReady`), skip/found/build/атаки — по-прежнему только ReadyToSelect; замер T140 на финальном пакете: укреплённый воин 1002 `move_to` и спящий рабочий 1628 `move` — сдвинулись, проснулись. **Q1 (строка 58):** чтения снимка клиента `sv_snapshot.lua` допущены внутри возвращённого обязательного выбора и окна лидера (командные чтения — только для слота команды, без debug; `UI.GetHeadSelectedUnit` в окне лидера) — снимок в T130 и T131: 0 отказов, состояние не меняется, так что `stale_in_decision` больше не нужен. **TechPanel (строка 59): не 0** — `GetTradeBuildingModifier`, `IsWorldWonderClass`, `GetStartEra`, `GetNumTimesAccomplishmentCompleted` допущены, дальше подсказка здания упирается в `GetBuildingClassMaking`, `GetBuildingClassCount`, `GetBuildingProductionNeeded` (не допущены). **M4 до T140 на финальном пакете и повтор:** state25-03 и state25-04 равны, T140 `a9ef66f3…` (= CL24), сейв/перезагрузка равны. Регрессии **PASS 2 / FAIL 1 / NOT RUN 157**: партия стартовала в 11:30 (за 3 ч до дедлайна), в 12:46 лимит фоновых задач сессии остановил обёртку очереди и партию с ней — строка trade-embassy-duplicate прервана и записана FAIL (прерывание, не дефект). Пакет `E:\civ5-cl25-20261020\host-out\cl25` (civ5core64 `ed4fb2a2…`, остальное = cl24 по хэшу) — в `E:\civ5-bundles` не копировал (шаг ведущего). C5t Q5 (кликабельность TechTree у клиента) — не запрос к движку; наша проба по-прежнему видит 82 кнопки.

**CL24 (движок, 20 октября, PARTIAL):** стоп M4 клиента на T134 снят на движке: проба теперь ставит сам EUI TechTree и проходит T134 по пути клиента (клик NotificationPanel → `notification_activate` → попап CHOOSETECH → обработчик TechTree с полным обновлением TechButtonInclude → клик TechButton → `research_choice TECH_CONSTRUCTION`): **0 отказов** на финальном пакете (state24-04: GetCivilizationBuilding 231, GetSpecificUnitType 182, AnyoneHasWonder 155 чтений), M4 через TechTree до T140 с сейвом/перезагрузкой — state24-02 (бинарники build-01), на финальном build-02 — до T135 (state24-04, сейв/перезагрузка равны). Запросы C5s закрыты **9/9** (строки 55–56; вызов CultureOverview 1796 — `Player.GetOthersGreatWorks`); чтения с индексами — только с проверкой границ. Остаток: слушатель TechPanel дальше упирается в подсказку здания (`GetTradeBuildingModifier`, `IsWorldWonderClass`, не допущены; M4 не блокируют). Регрессии **PASS 9 / FAIL 0 / NOT RUN 151** из 160 (из 131 непрогнанных в CL23: 9 / 0 / 122; партия cl24-batch-1 07:37–09:10, позже требуемых 2,5 ч до дедлайна — сначала шёл финальный прогон state24-04). Новый запрос C5t Q4 (08:52, ход укреплённого/спящего юнита) — NOT RUN, проект в строке 57. Пакет `E:\civ5-cl24-20261020\host-out\cl24` (civ5core64 `3348ee8d…`, остальное = cl23 по хэшу) — для C5t (решение 155) его ещё надо скопировать в `E:\civ5-bundles` (шаг ведущего).

**CL23 (движок, 20 октября, PARTIAL):** запросы C5s закрыты 1/10: раздел Q5 «CL requests» появился в 04:12 и прочитан в 04:31, уже после пакета, пары и регрессий (наблюдатель искал только «CL-запрос»); закрыт запрос 3 (GetTurnYear); остальные девять — NOT RUN, разбор для допуска в строке 54; запрос 1 (`Player.GetCivilizationBuilding`, TechTree) **останавливает M4 клиента на T134** — первый приоритет следующей задачи движка. `Game.GetTurnYear` допущен в возвращённом выборе (строка 52): последний отказ InfoAddict 1 → 0, по всем семи цепочкам 0 отказов, состояние T140 то же `f60016c3…`. Повторная пара на финальном пакете (строка 53): state23-04 и state23-05 по пути клиента до T140 с сейвом и перезагрузкой — **равны** (T140 `f60016c3…`, перезагрузка `d0e24a4f…`); первая попытка state23-03 остановилась на T132 по дедлайну хода после девяти ожиданий памяти (параллельная C5s) и исключена. Окно ответа (строка 48) обобщено: записи говорящего из завершающего ответа всегда образуют окно и встают в голову FIFO, прочие сохраняют порядок; на пути владельца такие формы не возникают (у всех четырёх ответов M4 FIFO пуст до ответа) — пробы нет. Регрессии: 29 PASS / 0 FAIL / 131 NOT RUN (из 108 непрогнанных в CL22: 29 PASS, 79 NOT RUN — бюджет; 52 PASS-строки CL22 не прогонялись). Пакет `E:\civ5-cl23-20261020\host-out\cl23` (civ5core64 `bfc8c00c…`, остальное — cl22 по хэшу); в `E:\civ5-bundles` не копировался.

**CL22 (движок, 19 октября, PARTIAL):** путь клиента M4 на движке проходит T132 и T133 и доходит до **T140** с контролами CL20
(state22-05, пакет `E:\civ5-cl22-20261019\host-out\cl22`, civ5core64 `cbdb95e9…`; сейв T140 и перезагрузка равны по правилу строки 47).
`ICvUserInterface::GetSelectedUnits` реализован (строка 50: рабочий 1628 → 66,38; поселенец 3531 → 74,31 73,32 61,37; выхода 78 нет).
Ответ лидера после принятого выбора **доставляется, а не съедается** (строка 48): окно ответа, `civ5core_lua_dispatch_pending` отдаёт
«Fantastic.» (состояние 12) в DiscussionDialog, контрол клиента — **BackButton** (`UI.RequestLeaveLeader`, без команды, затем
`CL8.LeavingLeaderViewMode`); недоставленный ответ снимается при продолжении. Для C5s: после `civ5core_lua_pending_response` читать
`CL22.LeaderReplyOpened` из `civ5core_ui_drain_callbacks`, вызвать dispatch, дождаться клика BackButton, затем продолжать.
InfoAddict допущен с замером (строка 49: 80 записей replay-данных, хэш состояния их включает); баннеры 0/2 (строка 51, C6y без
TeamCityBanner); регрессии 52 PASS / 0 FAIL / 108 NOT RUN. Отчёт: host/REPORT.md «CL22», host/core/README.md «CL22».

## Текущий приоритет Astra — интеграция C6y, 19 октября

C6y подключает измеренные высоты к реальному world provider и исходному
CityBannerManager в квалифицированном T129/CL20. Сборка `c865a80` совмещена
с принятой C5r; согласованные Fable reply4/reply5 блоки и ветки C5r сохранены.
[Приёмка и pins](client/spec/c6y-integration-acceptance.md): ordinary integrated5
даёт 1 измеренный XYZ и 15 отказов скрытым точкам; значение доходит до скрытого
`SVRangeStrikeButton.Anchor` на строке 1009. Projection/visibility всё ещё
отсутствует, callback не достигает обычного TeamCityBanner1041. Кадры и draw
manifests подтверждают конкретный визуальный блокер; размещение world labels
не принято. Таблица остаётся данными одного снимка, универсальный H6 не заявлен.

GameMenu104 восстановлен: resumed contexts 116, отдельно plain M2 — точный
принятый набор 120 без потерь. M1/P2, прежний SV baseline и M3 до H130 проверены:
2 решения/5 действий, тот же один M3-path отказ UnitPanel1988 при обязательном
выборе. Pending observation совпало с публичным C5r; исходный сейв сохранён,
core закрыт. Все обращения к высотам в M3 (101) остаются UNRESOLVED-Z. Полный исходный M3
trace C5r по опубликованному пути отсутствует; полного равенства списков команд
не заявляем, собственные 13 команд и доступные anchors зафиксированы отдельно.
Независимое ревью завершено без замечаний; обязательные проверки не ослаблены.

Решение 152: текущие задачи завершаются, новые пока не запускаются. Тест отмены
собственного исследовательского процесса завершён с подтверждённым OS exit,
но acquisition FAILED — вход G0 не получен. Результаты текущих исследований
сохранены со своими границами; новых fixture/game запусков, исследовательских
волн и новой реализации нет. После доставки C6y аналитический трек на паузе
до нового указания владельца.

## C6z — принято покрытие заданных треугольников, 19 октября

[c6z-triangle-coverage.md](client/spec/c6z-triangle-coverage.md) задаёт
упорядоченные XY/index triples → покрытые координаты и barycentric bits.
Сохранены R53 lower bound, точный double-порог площади, отдельные RN32,
накопление факторов, unsigned Y, отсутствие X clipping и повторные рёбра.
29 полных примеров, 40 отказов, 16 отрицательных self-tests.

Независимое ревью выявило и закрыло ошибку округления на границе minimum
normal; проверены 80 дополнительных случаев, 16 signed rounding accepts,
10 arithmetic rejects, 25 domain rejects и 33 semantic corruptions.
Изолированный suite hook проверен отдельно. **67/67 команд PASS**, 31 набор
и self-tests; host/stand/bench/play 67/148/65/31 с native skips,
патчи x86 11 / x64 17. Пять точных файлов закреплены pins; итог — §8ds.

Геометрия, реальные группы/порядок задач, storage/remap/material и live FPU
остаются внешними условиями; генерация именованных raw16 — 0/7.
C6y отдельно прошёл независимое data/receipt/provider review на реальных
CL20 receipts T129, но shared UI connections, визуальная приёмка и final
gates ещё ожидаются. C6z не меняет клиентский продукт или движок.

## C6x — приняты заданные последовательности изменения высот, 19 октября

[c6x-height-updates.md](client/spec/c6x-height-updates.md) связывает исходный
raw16 и явно упорядоченные, уже прошедшие coverage события с промежуточными
float-битами и каждой записью low16. Сохранены отдельные RN32 операции, порядок
сумм, нижнее ограничение веса без верхнего, truncation и повторные записи.
36 полных примеров, 42 отказа входа, 12 self-test corruptions. Покрытие пикселей,
входные треугольники и реальный порядок событий остаются внешними условиями.
Нулевой вес не является пропуском: 512 из 65536 слов уменьшаются на единицу.

Независимое source/numeric/public review без замечаний; изолированный suite
hook проверен отдельно. **65/65 команд PASS**, 30 наборов и self-tests,
host/stand/bench/play 67/148/65/31 с native skips; патчи x86 11 / x64 17.
Пять файлов закреплены pins; итог — §8dr. Генерация именованных raw16 — 0/7.
Измеренный snapshot-провайдер C6y запущен от принятого C5q main в отдельном
worktree. Его runtime/визуальная приёмка не входит в C6x; engine: none.

## C5r — клиент на cl20, 19 октября

Строки 29/30 CL20 проведены в клиенте: busy-предикат движка больше не перекрывается нативным `Globals.IsGameCoreBusy`,
а `Network.SendUpdateCityCitizens` — функция движка. Аудит C5b на cl20 снизился с 4 до 1; остался UnitPanel 1988 (движок).
M2 — 120/125. Выход 78 — тоже движок: на T132 при выборе рабочего InGame вызывает `GetRecommendedWorkerPlots`, DLL вызывает
`GetSelectedUnits` интерфейса exe, а ядро его не реализует (`r1_unsupported`). Поэтому M4 на cl20 — 2/10 (T130–T131,
стоп T132). Сейв через оригинальное меню на T132 сделан; перезагрузка в свежем процессе и в том же процессе дала равное
состояние, повтор тоже равен. Контролы состояний T133–T139 из CL20 описаны в сухом прогоне, добавлен выборщик городского
события. Пакет cl21 появился в 19:44, но исправления FIFO лидера (CL22) и `GetSelectedUnits` в нём нет, поэтому M4 до
T140 — NOT RUN. Вопросы — [c5r-open-questions.md](client/spec/c5r-open-questions.md).

## C6w — принята композиция классов пикселей, 19 октября

[c6w-class-mask.md](client/spec/c6w-class-mask.md) связывает заданные начальные
4096 байт, целочисленные линии и точки заливки с полной картой классов и журналом
записей/стека. 30 полных примеров, 32 отказа входа, 12 отрицательных self-tests.
Поддержаны периоды до 16384, включая 10880×7808; сохранены порядок обхода,
нормализованные точки от линий, исходные явные точки и заключительная замена 4→2.
Геометрия, начальные данные, размер прохода и нормальное завершение заданы извне.

Независимое source/numeric/public/hook review без замечаний. **63/63 команд PASS**,
29 наборов и self-tests, host/stand/bench/play 67/148/65/31 с native skips,
патчи x86 11 / x64 17. Пять файлов совпадают с reviewed pins; итог — §8dp.
Генерация именованных raw16 остаётся 0/7. Измеренные высоты ждут принятого C5q
main и reply3 Fable, world provider/context-7, engine: none. Приватные условные
проекции размещений и точек заливки не расширяют эту приёмку.

## C6v — принята композиция размещения и пикселя, 19 октября

[c6v-pixel-composition.md](client/spec/c6v-pixel-composition.md) связывает
заданные записи размещения, направленные прямоугольники, упорядоченные вхождения
в tile, исходные texels и H8/H9 в один проверяемый ledger. 24 примера, 30 отказов
входа, 53 проверки повреждения. Поддержан main builder при заданных преобразованиях,
классах H7 и арифметическом профиле; low-memory equivalence и owner-entry UNKNOWN.
Повторы сохраняются, лимит вхождений проверяется. Генерация именованных raw16 — 0/7.

Исправлена опечатка C6j: bits смещения `3e70fcf1` согласованы с уже использованным
числом 0.23533989489078522. Источник проверен независимо; validator теперь отвергает
расхождение decimal/bits. Это не доказательство живого состояния поля.

Независимое source/public/hook review без замечаний; **61/61 команд PASS**,
28 наборов и self-test, host/stand/bench/play 67/148/65/31 с native skips,
патчи x86 11 / x64 17. Семь файлов совпадают с reviewed pins; итог — §8do.
Измеренные высоты ждут принятого C5q main и reply3 Fable; world provider/context-7,
engine: none. Приватные условные расчёты H6/H7 не расширяют эту приёмку.

## C6t/C6u — принята аналитическая волна, 19 октября

[c6t-delta-source.md](client/spec/c6t-delta-source.md) уточняет чтения времени,
локальное uint32 вычитание и передачу уже заданного конечного float через
достигнутые вызовы. Уменьшение счётчика сбрасывает базу вычитания в ноль.
16 примеров, 33 отрицательные проверки. Частота кадров, исходные float-биты,
живое окружение FPU и исполнение Lua callbacks остаются UNKNOWN.

[c6u-coast-topology.md](client/spec/c6u-coast-topology.md) задаёт пять операций
на переданных значениях: классификацию, направления, выбор соседей, обход
корректных замкнутых циклов и число вызовов трёх явных jitter rand-sites.
47 примеров, 32 отказа входа, 14 отрицательных проверок. Открытые цепочки
исключены после сверки исходных инструкций; завершение фоновых стадий,
состояние на входе H6 и полный расход RNG не доказаны. Генерация — 0/7.

Независимые source/public/integration reviews без оставшихся замечаний.
**59/59 команд PASS**, 27 наборов и все self-test; host/stand/bench/play
67/148/65/31 с native skips, патчи x86 11 / x64 17. Итоги — §8dm/8dn.
Измеренные высоты по-прежнему ждут принятого main после C5q, область
world provider/context-7, engine: none. Новые исследования на E: не расширяют
область принятых контрактов и не являются runtime-проверкой клиента.

## CL21 — движок, 19 октября (PARTIAL)

Поле перезагрузки названо: `CvCity::m_aiStaticCityYield[YIELD_FOOD]` Женевы (2131 → 2106) — кэш урожая, который
пересчитывает post-load шаг загрузки (`RecalculateLandmasses`, как в exe); тот же шаг в продолжающейся игре даёт
побайтно равный дамп — правило, строка 47. UnitPanel 1988 в выборе T130: следующее чтение `Game.CanHandleAction`, затем
геттеры портрета/статов и `UI.GetUnitFlagIcon` — допущены (строка 45; на финальном пакете 1 102 вызова, 0 отказов, состояние не меняется). C6o Q1 — выбор по всему списку через
`CanWork/CanFound` (строка 35); Q2 — карта busy по окнам, 4 строки INTERIM (36–41); Q3 — отчёт о различиях dirty/насоса без
переупорядочивания (42–44). Цепочки вне M3: допущены 3/4 с замером (CityBannerManager 1597 — 0 отказов, ветка 1833 в пробе недостижима; TechHelpInclude 677 `HasTech`; CultureOverview 1679); InfoAddict не допущен — его DataManager пишет `SetReplayDataValue`, нужна договорённость о записи в окне. Регрессии 32 PASS / 0 FAIL / 128 NOT RUN (из 117 непрогнанных в CL20 — 32 PASS, 85 NOT RUN по бюджету; 43 PASS CL20 не перепрогонялись). Пакет `E:\civ5-cl21-20261019\host-out\cl21`
(civ5core64 `33612e8b`, остальное от cl20 по хэшу). Подробно: host/REPORT.md «CL21», host/core/README.md «CL21».

## C6r/C6s — принята аналитическая волна, 19 октября

[c6r-root-order.md](client/spec/c6r-root-order.md) связывает выбранные действия
и прямые вызовы enclosing root entry: ранняя отдельная очередь, busy-проверка
перед gameplay, затем intermediate/serial и отдельно gated state/helper pair.
14 примеров, 22 отрицательные проверки. Вызов consumer не доказывает доставку;
полный UI-frame, callback traversal и busy внутри AI остаются открыты.

[c6s-save-scalar.md](client/spec/c6s-save-scalar.md) квалифицирует pinned T128
save против двух same-load T129 dumps. Среди выбранных полей одна разница
FOREST→none; все 20 740 производных scalar cells совпадают. Независимо проверены
framing, все 19 588 плотов, ресурсные количества и границы/хвост карты. Точный
writer DLL, H6-entry, непрямые изменения и pre-H6 RNG не доказаны; генерация 0/7.
16 пар, 9 malformed/scope отказов, 17 отрицательных проверок.

Ревью без оставшихся замечаний; **55/55 команд PASS**, 25 наборов и self-test,
host/stand/bench/play 67/148/65/31 с native skips, патчи x86 11 / x64 17.
Уточнения для Fable — [c6o-open-questions.md](client/spec/c6o-open-questions.md);
новый root entry отличается от local pump C6q. Измеренные высоты по-прежнему
ждут принятого C5q main, world provider/context-7, engine: none.
Итоги — §8dj/8dk. C6t/C6u зарезервированы для следующего ограниченного анализа;
приватные исследования не расширяют принятую область C6r/C6s.

## C6p/C6q — принята аналитическая волна, 19 октября

[c6p-h6-inputs.md](client/spec/c6p-h6-inputs.md) задаёт scalar writer масок и
тегов H6, начальную занятость и координаты бордюра. Все 19 588 клеток и 25 типов
особенностей независимо проверены в двух T129-idle дампах; производная сетка
20 740 клеток отделена от неизвестного состояния на входе H6. 49 валидных
примеров, 13 отказов входа, 14 отрицательных проверок. Генерация высот — 0/7.

[c6q-event-routing.md](client/spec/c6q-event-routing.md) уточняет маршруты:
проверенные AI-status/AI Call используют intermediate, native ActivePlayerTurnStart
и UI-thread ScoreDirty — gameplay. Заданы normal drain/swap/reentry,
синхронизация при непустом полном delivery buffer и доставка только нового
суффикса gameplay. 24 примера, 25 отрицательных проверок. Полный кадр,
record lifecycle, завершение синхронизации и busy в AI callbacks остаются открыты.

Прежнее утверждение C5p об одной общей очереди исправлено в Markdown, JSON и
schema-векторе; порядок теперь ограничен одной очередью и допущенным batch.
Для Fable — [c6o-open-questions.md](client/spec/c6o-open-questions.md), включая
CL-запрос об уточнённых маршрутах. Это не полная замена текущего scheduler.

Независимые ревью обоих контрактов и интеграции без оставшихся замечаний.
Приёмка: **51/51 команда PASS**, 23 набора и все self-test, host/stand/bench/play
67/148/65/31 с native skips, патчи x86 11 / x64 17. Логи — E:, исходные данные
и адреса вне git. Реализатор измеренных высот по-прежнему ждёт main после принятого
C5q; world provider/context-7, engine: none. C6r/C6s зарезервированы и защищены
для следующего аналитического блока. Итоги — §8dh/8di.

## C6m/C6n/C6o — принята аналитическая волна, 19 октября

Три контракта прошли независимое ревью и общую приёмку: 47/47 команд PASS,
21 набор векторов и все self-test. Приватные источники остаются на E:;
игра, клиент, движок и NoCEG этой волной не запускались.

- **C6m:** [c6m-placement.md](client/spec/c6m-placement.md) — H6 для заданных входов:
  порядок, четыре ориентации, маски/занятость, случайные перестановки. В этом
  профиле H6 получает 170×122 с бордюром, а не логические 166×118; 21 924 anchors,
  33 105 235 явных shuffle draws. 59 примеров, 10 отрицательных проверок.
  Входное состояние RNG и генерация семи высот остаются неизвестны (0/7).
- **C6n:** [c6n-camera.md](client/spec/c6n-camera.md) — связанная камера T129-idle,
  матрицы и viewport 1914×1051 из двух дампов одной загрузки. 14 аналитических
  проекций, 15 отрицательных проверок. Это не измеренные пиксели родных контролов,
  не начальный кадр и не камера всех игровых фаз.
- **C6o:** [c6o-ui-scheduling.md](client/spec/c6o-ui-scheduling.md) — selection-list
  Work/Found, native busy predicate, pending dirty merge и локальные правила
  очередей. 41 пример, 16 отрицательных проверок. Полный UI-frame schedule,
  условия допуска сообщений и busy внутри фаз ИИ остаются UNKNOWN.

Для Fable: [c6o-open-questions.md](client/spec/c6o-open-questions.md) — CL-запросы
и границы существующей interim-политики; нет требования вслепую менять весь
порядок кадров или отвечать busy=true во всех AI callbacks. Реализатор высот
получает [c6k-height-handoff.md](client/spec/c6k-height-handoff.md), начинает с
принятого main после C5q и владеет world provider/context-7. Нового экспорта
движка этот бриф не требует. C6p/C6q защищены для следующей аналитической волны;
сессии Fable и их файлы не затронуты. Результаты и ограничения — §8de–8dg.

## C6l intake — аналитический трек Astra, 19 октября

Решение 145 принято: Fable ведёт CL20/C5q, Astra — аналитику и бриф реализатора
измеренных высот. C6l: вход владельца проверен, прежний целевой переход H6
определён; семантика размещения ещё UNKNOWN. Повторное чтение обоих исходных
дампов подтвердило все 19 588 raw16/XYZ записей C6k. Добавлен отсутствовавший
`--suite c6k`: точные хэши/арифметика/10 опорных точек, 12 отрицательных проверок;
все 18 наборов и их self-test PASS. Это два снимка одного состояния после одной
загрузки; генерация H6, другие состояния и UI не проверены.
Для реализатора: [c6k-height-handoff.md](client/spec/c6k-height-handoff.md).
Область и пробелы прошлой приёмки: [c6l-intake.md](client/spec/c6l-intake.md).
Камера и очереди C6k не были поставлены; ссылки на отсутствующие документы
не являются результатами. Приёмка C6l завершена: независимое ревью без замечаний,
41/41 команд проверок PASS (67/148/65/31 unit tests с явными native skips,
патчи x86 11 / x64 17, 18 наборов и self-test). Fable подтвердил владение
аналитическими чекерами и границу реализации высот: после принятого C5q,
world provider и обработка context-7; текущий C5q не расширяется.
Последующая волна C6m/C6n/C6o принята; её результаты и ограничения указаны выше.

---

**CL20 — PARTIAL, ENGINE (Claude Code, Opus 5.5), 19 October.** The engine side of the last cl19 M3 refusals, 5/5: (a) `IsGameCoreBusy` as an engine predicate (`civ5core_ui_core_busy`, `civ5core_lua_install_core_busy`; true inside AI-progress callbacks — NotificationPanel defers its reads, 0 refusals in 44+45 AI frames; install it before the contexts load, NotificationPanel.lua:64 caches it); (b) `city_update_citizens CITY -1 -1 -` → ResponseUpdateCityCitizens, installed as `Network.SendUpdateCityCitizens` (R129 CityView enter: ok, 0 changed bytes, Library unchanged at sequence 7); (c) `Unit.IsDead`/`GetID` in the returned choice (UnitMemberOverlay 1,022 → 0); (d) `UI.CanSelectionListWork/Found` (Units.WorkRate/Found of the selected unit; INTERIM, exe rule not inspected); (e) `Deal.ClearItems` in non-trade leader states (state hash equal). M4 on the engine: **T130 → T140, 10/10**, every decision by a contract row (production ×4, research, city event, states 28/13/4/12), save at T140, fresh-process reload: observation equal, state dump differs in one int32 in the players section (2131 → 2106, not identified). Repeat equal. Unchanged client: H130, audit 4 left — 3 client wiring (install the busy predicate before contexts; keep the engine `Network.SendUpdateCityCitizens`), 1 engine (UnitPanel update in the T130 choice past 2002). Regressions 43 PASS / 0 FAIL / 117 NOT RUN. Bundle E:\civ5-cl20-20261019\host-out\cl20 (civ5core64 `f0ff9ffa`, civ5host64 `f32a7043` rebuilt; rest CL19's). Status: host/work/pipeline/CL20/impl-status.md.

**C5q (19 октября, Claude Code / Opus 5.5, PARTIAL, пакет cl19; cl20 к сроку не появился).** M4 — 3/10 ходов (T130 → T133).
Первое состояние без отправляемого контрола: T133, игрок 14, состояние 13 (`BLANK_DISCUSSION_MEAN_HUMAN`). Контрол по контракту
есть (R11: DiscussionDialog Button1 «Sorry» → `diplomacy_choice 14 1`), но движок не отдаёт сообщение лидера: в очереди CL8 первым
стоит ответ Венеции на ход T131 («Fantastic.»), который никто не забирает. Нужна правка в CL20 (Q1 в `client/spec/c5q-open-questions.md`).
Сейв на T133 через оригинальный SaveMenu, загрузка в новом процессе и перезагрузка в том же процессе через LoadMenu — равны.
Повтор M3+M4 равен (хэши R129/H130 как у C5o). Гейты: M1 707/707, P2 ×3, SV, M2 119, сьюты 36/36. Аудит C5b на cl19 — 4 (движок).
Отчёт — `host/REPORT.md` «C5q», статус — `host/work/pipeline/C5q/impl-status.md`.

## Handoff для Astra (19 октября, 10:50) — состояние, инструменты, следующие задачи

**Почему этот раздел.** Утром 19 октября классификатор безопасности модели остановил три реплики Fable (05:42, 09:28, 10:30) и сессию
C6k r2 на Opus 5.5 — на темах аналитического трека (решения 139/142). Это автоматическая остановка вывода, не отказ; вся работа слита и
запушена. Владелец переводит управление пайплайном на Astra (Codex). Ниже — всё, что нужно, чтобы продолжить с того же места.

**Состояние main (HEAD после этого коммита; origin в синхроне).**
- **M3 (стадия 1 роадмапа §6a):** один ход через оригинальный UI на пакете cl19 без клиентских отказов (§8dc): загрузка → автопродолжение →
  France Back → Venice Refuse → уведомление 324 → CityView → Library → T129 → End Turn выбирает 1002 → fortify ×3 с CycleLeft → End Turn →
  H130; повтор равен по хэшу состояния. Остались 4 отказа на стороне движка (Q4–Q6, Q11 в `client/spec/c5o-open-questions.md`).
- **M4 (стадия 2):** 3/10 ходов (T130 → T133) через оригинальный UI; сейв/перезагрузка NOT RUN.
- **Высоты рельефа:** `client/spec/c6k-height-table.json` — MEASURED z по центрам всех 19 588 плотов (§8db); клиент ещё отвечает
  неразрешённым Z (правило 130) — снять для центров плотов в C5q. Стадия размещения кусков: `client/spec/c6k-placement.md`.
- **Движок:** пакет cl19 (`E:\civ5-bundles\cl19`, таблица контракта возврата 32 строки, 20 допусков T129, §8da). Контракты —
  `host/CONTRACT.md`, `host/core/README.md`.
- **A6 (Astra + RenderDoc):** захват при загрузке мира невозможен (три аварии, §8cz); для главного меню (Part A) работает; данные A6 r5c —
  `E:\civ5-a6-20261016\analysis\memory` (вне git). Автосейвы владельца возвращены из бэкапа (манифест 63/63).
- **Сессии: C5z (клиент: режим игры и падение перезагрузки сейва, с 13:45), CL31 (движок: попапы на лабах, партия T160 → T189, строки 80–84, с 13:02) на Opus 5.5; прогонщик регрессий RG1 (отсоединённый, из worktree civ5-cl30) — трек Fable (решения 162–178; приёмки — только §8 с решения 177); аналитика — трек Astra (решение 161; почта `host/work/pipeline/mail`, решение 178); CL22, CL23, C5s, CL24, C5t, CL25, C5u, CL26, S2a, RG1, CL28, P1, S2b, LG1, LA1, C5v, CL27, CL29, C5w, Q1, C5y, T1, CL30, C5x приняты, пакет cl30.**
  исторические. Ветки codex/C5o, codex/C6k, codex/CL19 слиты.
- **Лимиты:** Claude — 5-часовое окно и недельные (см. `/usage` в приложении); Codex — `python tools/pipeline/codex_limit.py` (used_percent
  недельного и баланс кредитов из журнала сессий; кредиты не тратить — решение 137).

**Следующие задачи (в порядке ценности; брифы на диске, не в git):**
1. **CL20** (движок, 5 ч) — `host/work/pipeline/CL20/brief.txt`: допуски/команды по Q4 (предикат IsGameCoreBusy для колбэков хода ИИ),
   Q5 (`city_update_citizens` → ResponseUpdateCityCitizens), Q6 (`Unit.IsDead` в возвращённом выборе), Q11 (`UI.CanSelectionListWork/Found`),
   Q12 (`Deal.ClearItems` на черновой сделке вне окна торговли); M4 на движке — десять ходов, сейв, загрузка; регрессии; пакет cl20.
2. **C5q** (клиент, 6 ч) — `host/work/pipeline/C5q/brief.txt` (ЧЕРНОВИК, оборван; дописать по §8db/§8dc и c5o-open-questions): провайдер мира отвечает z по таблице C6k для центров плотов (контекст 7,
   класс UNRESOLVED-Z только для нецентровых запросов), M4 с T133 до десяти ходов на cl19 → cl20, сейв/перезагрузка через оригинальные
   меню, аудит C5b 4 → 0 на cl20.
3. **Аналитик по решению 142** (бриф пишет Astra по `client/spec/c6k-placement.md` «Route that stays open», §9b «шаблон для аналитических
   брифов»; входы — на `E:\civ5-noceg` у владельца): стадия размещения кусков H6 с проверкой по семи raw16 из таблицы, камера на
   простое (C6-CAMERA3D-08/09), точка выгрузки очереди (C5p UNKNOWN), правило CanSelectionListWork/Found. Артефакты вне git.
4. **A6 Part A** (Astra + RenderDoc, только главное меню, бриф-r2 часть A) — когда понадобится пиксельный PASS M1.
5. **При владельце:** A5 в 4K; после A6 удалить `m2ref-T128-613bc25e.Civ5Save` из `ModdedSaves\single`.

**Как запускать (инструменты — `tools/pipeline/`, README там же).**
- Worktree задачи: `git worktree add C:\Dev\_Personal\_Mods\civ5-<t> -b codex/<T> main`; каталог данных `E:\civ5-<t>-<дата>\{out,astra,analysis}`;
  junction'ы `client\out`, `host\work\astra` (аналитикам ещё `host\work\analysis`) через PowerShell `New-Item -ItemType Junction`, проверить
  LinkType до запуска. Бриф — `host/work/pipeline/<T>/brief.txt`.
- Запуск Claude Code (Opus 5.5): `python tools/pipeline/launch_claude.py <T> <worktree>` (безголовый `claude -p`, WMI-переход, пишет
  `impl.pid/.log`); Codex/Astra: `python tools/pipeline/launch.py <T> <worktree> brief.txt --enable computer_use` (из главного репозитория).
  `python tools/pipeline/myjob.py <pid>` должен печатать `in MY job: False`. Наблюдатель: цикл `tasklist //FI "PID eq N"` раз в 60 с.
- Статус: `host/work/pipeline/<T>/impl-status.md` (первая строка STATUS, вторая — счётчики) — пишется в конце сессии.
- Приёмка: `git merge-tree --write-tree --name-only main codex/<T>` → `git merge --no-commit` → конфликты HANDOFF/REPORT —
  `python tools/pipeline/union_report.py <file>` (наше, затем их), дубли H1 убрать (`awk` по `^# Handoff`), для `contract_vectors.py` —
  `merge_cv.py`; тесты: `python -m unittest discover -s host|stand|stand/bench|stand/play -p "test_*.py"` (67/148/65/31),
  `python host/check_v3_patches.py` (x86 11 / x64 17; перед этим убрать `host/work/v3/apply-x86|x64`), все наборы
  `python client/tools/contract_vectors.py --suite <s>` (список в `choices`), `--self-test`; push с двумя попытками (DNS).
- Уборка только слитых задач: `python tools/pipeline/prune2.py --run <worktree…>` (снимает junction'ы, потом удаляет worktree; живые сессии
  защищены), каталог на E: — сначала снять внутренние junction'ы (`[IO.Directory]::Delete`), потом `Remove-Item -Recurse`. Превью
  принятых задач — `E:\civ5-moved\previews\<t>`, пакеты — `E:\civ5-bundles\<tag>` (проверка `sed 's/\r$//' SHA256SUMS | sha256sum -c`).
- Лимиты: 5-часовое окно Claude — читать `"five_hour":{"utilization":X}` из `impl.log` живых сессий; на 85 % — `python tools/pipeline/freeze.py
  suspend <pid>` до сброса, потом `resume` (столько же раз, сколько suspend). Codex — `codex_limit.py`; при 95 % — файл STOP в каталоге astra
  задачи (кооперативная остановка, бриф r5c (g)).
- Память/диск: решения 113/118 (6144 МБ до сборки, 4096 до старта нативного процесса, 1024 внутри; учёт расширения pagefile Z:), 99 (данные
  только на E:, C: — ничего, D: — ничего), 124 (служба RunSwUSB отключена владельцем — свободный commit ~10 ГБ).
- После любой загрузки сейва владельца в оригинале (Astra): вернуть два автосейва из `E:\civ5-a5-20261016\saves-before\auto\` и проверить
  `sed 's/\r$//' saves-before.sha256 | sha256sum -c --quiet` в `ModdedSaves\single` (63 файла).

**Правила, которые действуют (коротко, номера — §0):** 14/22/139/142 — источники исследовательских данных и разделение аналитик/реализатор
(§9b, шаблон там); 99 — диск; 113/118 — память; 130 — неразрешённая Z до измеренной таблицы (снимать по C6k для центров); 133/134/137 —
токены (недельные до 100 %, не упираться в 5-часовое; кредиты Codex не тратить); 143 — уборка только по именам, новый worktree сразу в
список защищённых; никаких success-заглушек, непроверенное = NOT RUN, новые файлы ≤ 1 МиБ, сессии коммитят локально, слияние и push — тот,
кто ведёт пайплайн.


**A6 r5 — run 5c PARTIAL (19 October 2026, ANALYST 14a).** Both RenderDoc routes with ref-all OFF crashed at load completion (`0xE06D7363`, then direct x86 `0xC0000005`); their own OK buttons closed two dialogs and all associated processes exited. The authorized unhooked run completed Back/REFUSE, two full-memory D1 dumps and one idle PNG, strategic-view round trip, then normal exit without saving (0). Its idle HUD was T129 / 775 BC, not T128. Zero GPU captures, 0/7 measured Z, no raster/camera/SV capture or repeat; C5o keeps decision 130 / UNRESOLVED-Z. [Report](client/spec/r5-a6-world-measurements.md) and [C5o/C6k/CL19+ handoff](client/spec/r5-a6-handoff.md) carry hashes and boundaries; dumps remain private and unanalysed beyond module listing. All 17 suites and self-tests PASS (5,285 inherited vectors); `a6` rejects 23 corrupt reports, adds zero measured vectors. Two game-written autosaves changed; reference save and protected INI/launcher hashes stayed unchanged. No restore, kill, push or merge. Capture work stopped after the authorized fallback was exhausted.

<!-- CL19 -->
**CL19 — PARTIAL, ENGINE (Claude Code, Opus 5.5), 19 October.** host/CONTRACT.md now has ONE resume table: CL18's interim rows re-stated against C5p's exe producer rows — 32 rows BINARY 14 / CORRECTED 12 / INTERIM 6, plus the 37-bit dirty table (28 BINARY / 9 CORRECTED). The engine publishes what the table needs behind an opt-in, `civ5core_ui_enable_c5p_stream`: the exe's nested setDirty/selection records (makeInterfaceDirty, setInterfaceMode change → CL19.InterfaceModeChanged, ClearSelectionList → CL19.UnitSelectionCleared, selectUnit forwarding, updateCityScreen bits), a new `civ5core_ui_flush_dirty` (exe flush order, 18 suppresses 21, ScoreDirty from setDirty itself, turn-change drop) and C5p's auto-cycle gates in `civ5core_ui_cycle_frame`. The T129 path now has 0 engine refusals (UnitPanel ribbon reads and TopPanel's IsObserver admitted in the returned choice). Probe state19-06 and its repeat on the final core 802c7421: equal, fortify 3/3, End Turn → T130, raw pairs 0 bytes; the client must call `civ5core_ui_set_city_screen(0)` after the Library response. Unchanged client: BLOCKED at CycleLeft as CL18 (it delivers no table rows yet — C5n/C5o). Regressions 49 PASS / 0 FAIL / 111 NOT RUN. Bundle E:\civ5-cl19-20261019\host-out\cl19 (only civ5core64 new). Status: host/work/pipeline/CL19/impl-status.md.
<!-- /CL19 -->

---

<!-- C5o -->
**C5o — PARTIAL, IMPLEMENTER 14a, Claude Code Opus 5.5, 19 October, runs 1–2, cl18 + cl19.** One M3 turn through the original UI on both bundles. C5b audit: cl18 59 → 58, cl19 58 → 4. Run 1: the Lua-fired CityView exit runs inside the Library response. Run 2: the client follows CL19's resume table when the core exports `civ5core_ui_enable_c5p_stream`. Per frame it drains, runs the cycle frame at idle, then `civ5core_ui_flush_dirty`; it delivers the direct rows; row 22 is the only AIProcessing producer. That takes NotificationPanel 1403 from 54 to 2. The remaining 4 belong to the engine (CL20): 2 × NotificationPanel 1403 (busy predicate inside AI-progress callbacks; the original returns at `IsGameCoreBusy()` before any read), 1 × UnitPanel 2002 `unit:GetID()` in the T130 returned choice, 1 × `Network.SendUpdateCityCitizens` (no command). UnitMemberOverlay 568 `unit:IsDead()` ×1022 refuses outside the audit. Gates on cl19 (build-13): M1 707/707, P2 `8f206612` ×3, SV unchanged, suites 34/34, M3 2/2 + 5/5 → H130, repeat equal (H130 state `a0c26a88`, the same as on cl18), refusals 4/4. M2 is 119/125 on cl19: InGame's `OnUnitSelectionCleared` (CL19 row 16) calls `UI.CanSelectionListWork`, which has no provider (CL20/analyst). H08 by the C4v rule: PASS except Turn/Date ink ±1 px; clock NOT SYNCHRONIZED by rule. M4: T130 → T133 through the original controls (3/10 at the deadline): production takes the first CityView item; returned diplomacy is answered with the control the contract names (R6 state 28 Button1); a worker gets Sleep. Status: host/work/pipeline/C5o/impl-status.md.
<!-- /C5o -->

<!-- C4v -->
**C4v — DONE (analyst rows; 2 rows stay UNKNOWN with boundaries), ANALYST 14a, Claude Code Opus 5.5, 19 October.** Static analysis of CivilizationV_DX11.exe (sha256 5676bbd7…27bf; Ghidra 11.0.3 headless on a copy of C5p's analysed project, 6 gated JVM starts) and of lua51_Win32.dll (os.date only), plus hashed font/page/TopPanel DATA, for the H08 area "text layout and fonts". Results (`client/spec/c4v-text.md/.json`, `contracts/C4-TEXT.md`, 17 rows: BINARY 7 / DATA 6 / CORPUS 2 / UNKNOWN 2; suite `contract_vectors.py --suite c4v`, 25 vectors; all 16 suites and self-tests PASS): the ggxml loader requires spacing/ascent/descent/texture extent, ascadj defaults to 2, and never reads fudgeadv/count/glyphs@height/originx; glyph advance is float a+b+c, padded quad/UV as C2-TEXT-03, only the space glyph loses its padding; line step = trunc((asc+desc)×1.2f) in x87 chop mode (equal to the client's double formula for every base 0..199); no kerning (the `.kern` string is unreferenced, no .kern files); a style is ≤3 baked layer pages with no offsets. TwCenMT has ASCII + Latin-1 only (Cyrillic draws as spaces) and proportional digits. At scale 1 the owner's UI_4K/Fonts is empty, so the 1x pages come from UITextures.fpk (60 hashed), P2 keeps x2: A5 must be compared with a scale-1 render on 1x pages. At 1914×1051 the C4q stack rules reproduce A5's Turn/Date/clock ink exactly and five TwCenMT14 counters within ±2 px (vectors `c4v.top.info/diplo/a5check`). Clock: EUI `os.date('%H:%M')` every update tick (owner option DB Clock=1, no ClockMode), local time through MSVCR90 _localtime64, C locale; A5's 23:46/23:54 at 20:46/20:54 UTC confirm UTC+3 local time. The clock width (37..40 units) shifts the whole right cluster, so the comparison is SYNCHRONIZED only at equal local minutes. Rows that move M1 P2 `8f206612…`: 0. UNKNOWN: ReduceOnTruncate / system-font path / U+00A0 padded quad; native bounds of top-panel images and icons. H08 note added to `c4u-handoff.md`; open questions in `c4v-open-questions.md`. No protected stub was hit; the game was not launched; dumps and decompilation stay in E:/civ5-c4v-20261019/analysis.
<!-- /C4v -->

<!-- C5p -->
**C5p — DONE (analyst rows; 6 rows stay UNKNOWN with boundaries), ANALYST 14a, Claude Code Opus 5.5, 18 October.** Static analysis of CivilizationV_DX11.exe (sha256 5676bbd7…27bf, Ghidra 11.0.3 headless, own project on E:) traced the ORIGINAL producers of the turn/event-flow callbacks: the exe's UI vtable follows ICvDLLUserInterface.h order, every turn/dirty/popup/notification event goes through one FIFO gameplay queue keyed by a type id, and a registrar gives the type → Lua name map. Results (`client/spec/c5p-event-producers.md/.json`, 32 rows: BINARY 26 / UNKNOWN 6; suite `contract_vectors.py --suite c5p`, 32 vectors): Publish*TurnStart/End → the same-named zero-arg events at call time; PlayerTurnStatus 0/1 → AIProcessingStarted/EndedForPlayer(player, tag≤63) with no exe filter; SetEndTurnBlockingChanged(prev,new) → EndTurnBlockingChanged(prev,new) without dedupe; UpdateEndTurn = PublishEndTurnDirty → SerialEventEndTurnDirty(); the complete 37-bit dirty table (12 bits post at the next interface flush in a fixed order, Score posts inside setDirty, CityInfo synchronous and suppressing CityScreen, 21 bits without Lua transport; false cancels, repeats coalesce, turn change drops); setCycleSelectionCounter arms the auto cycle, whose first unblocked update calls CvGame::UpdateSelectionList (the DLL picks the head unit) — the exe itself never emits UnitSelectionChanged(true); UI.SelectUnit omitted flags = false; setInterfaceMode → InterfaceModeChanged(old,new) only on change; GameplayUnitShouldDimFlag → UnitShouldDimFlag(owner,unit,dim). Load: one GameplaySetActivePlayer(active,−1) from the world-view graphics init, before every SetupGraphical unit/city event — **CL16 interim [0,−1] confirmed**. updateCityScreen posts nothing directly: CityScreenDirty arrives at the next flush via bit 21 (CL17 timing corrected). Popup type 16: Data4 = iFlags, Data5 = 0, Priority = 10000 (CL17 'nil' corrected). UNKNOWN: queue drain point/cross-queue order, non-UI-thread setDirty merge, load order vs SequenceGameInitComplete/LoadScreenClose, TURN_STEP name, SpecificCityInfoDirty field 3, popup Choice1..3. Contract rows updated in place: C5-DIRTY-05, C5-SELECT-07 (BINARY) + C5-DIRTY-06, C5-SELECT-08 (UNKNOWN), m3 Q05/Q06/Q08 closure, m2 GameplaySetActivePlayer. Open questions and C5n/CL18 instructions: `client/spec/c5p-open-questions.md`. No protected stub was hit; the game was not launched; dumps and decompilation stay in E:/civ5-c5p-20261018/analysis.
<!-- /C5p -->

---

<!-- C6j -->
**C6j — PARTIAL, ANALYST 14a (Claude Code, Opus 5.5), 18 October; static only, no game or engine run.** For the implementer: [c6j-height.md](client/spec/c6j-height.md) / [.json](client/spec/c6j-height.json), vectors [c6j-worldz.json](client/spec/contract-vectors/c6j-worldz.json) (suite `c6j`, 49 vectors, 15 rules, 12 resolved). **Decision 130's sentinel stays for every plot: no named plot has a derived Z (0/7).** The load-time terrain height is: seed = the save's mapRandomSeed (T128: 386486090) → terrain-thread `srand`; compiled `TerrainPiecesLibrary.fxsb` v20 wins; its run-length rows decode exactly (heights = vertically flipped loose `_H.dds` for 283/299 pieces; 16 wonder pieces differ, compiled governs); per texel `S += f32(f32(H·K1) − c)·f32(w/255)`, `W += f32(w/255)` from `S=0, W=f32(1e-6)` with class gating; store `raw16 = trunc((S/W + c)·65535)` (uncovered sample = 15423, not 0); read from 16×16 blocks, then C6-WORLD-05. What the world provider may compute now: nothing new for Z — the stage that chooses, places, rotates and orders pieces is entered through a protected stub and was not followed. What it must keep: XY from c6h (0.003 tolerance; the matrix bits are d3dx9_42.dll imports), mode = IsWrapX ? 1 : 0 (owner 0, translation −1,−2,3), and the exe-native tail (C6-WORLDZ-13). How to replace the sentinel: one owner-present sweep of `GridToWorld` over all 19,588 plots (and `HexToWorld` for the seven named plots), repeated after a second load; each binary32 z maps to exactly one raw16 (C6-WORLDZ-15), so the provider can then answer measured Z at exactly those plot centres, from a hashed table, and keep the sentinel for any other XY. Contract rows C6-WORLD-09/10 updated in place (still UNKNOWN); open questions in [c6j-open-questions.md](client/spec/c6j-open-questions.md).

---

<!-- CL18 -->
**CL18 — PARTIAL, ENGINE (Claude Code, Opus 5.5), 18 October.** The interim resume contract is in host/CONTRACT.md (top); every row is INTERIM until an owner-present measurement. It maps the turn-start, end-turn, dirty-bit (complete 37-bit table), interface-mode, dim-flag and selection callbacks to their Lua events, with order and coalescing per native frame. Drain the frame until `[]`: the R129 frame is 6,180 records and holds the T129 activation. There is one new idle ABI, `civ5core_ui_cycle_frame` (the exe's cycle counter → the DLL's `UpdateSelectionList` with the user's AutoUnitCycle). The owner's `AutoUnitCycle = 0` means no unit is head-selected at T129, which is the original state. The original End Turn button ("A UNIT NEEDS ORDERS") selects 1002, and UnitPanel CycleLeft then selects 1758, then 1003. Probe `state18-04` on the final core 005f3b0d: fortify 3/3 through the original controls, End Turn → T130, TopPanel "Turn: 129", every raw pair 0 bytes. The engine also adds `UI.SelectUnit` per C5-SELECT-02 and answers `IsProcessingGameCoreMessages` with false (before, it was a stub that ended the process). Q7 is admitted: `Unit.MovesLeft`, plus a staged in-response `SelectUnit`, measured with `--last-selected`. The unchanged client stops at CycleLeft. It delivers no contract rows, and it runs CityView's exit listener after the response. Regressions: 50 PASS / 0 FAIL / 110 NOT RUN (CL17's 3 FAIL rows 3/3 PASS). Bundle: E:\civ5-cl18-20261018\host-out\cl18 (civ5host64/gamecore/Lua/SQLite/zlib are CL17's, by hash; no VP patch). Status file: host/work/pipeline/CL18/impl-status.md.
<!-- /CL18 -->

---

<!-- C5n -->
**C5n — PARTIAL, IMPLEMENTER 14a, CL17 then CL18 (from 23:29), 18–19 October.** The client delivers the resume rows from a contract table. It stayed empty on cl17, where every T129 row was recorded NOT RUN with its stream position. On cl18 it holds CL18's INTERIM rows and frame rules: direct events in stream order, dirty bits coalesced through the 37-bit table, a native selection change as UnitInfo dirty, and the idle `civ5core_ui_cycle_frame` with the owner's AutoUnitCycle (0). TopPanel reads `Turn: 129`, and End Turn reads `A UNIT NEEDS ORDERS`. The whole canonical script then runs through the original controls: the End Turn button selects 1002 (no command), Fortify 1002, CycleLeft to 1758, Fortify, CycleLeft to 1003, Fortify, then End Turn. That submits `end_turn` and reaches **H130** (the T130 mandatory choice); no `end_ready_units` is produced. 5/5 actions, one command each, live refusals 4/4. M1 707/707, P2 8f206612, SV 915/22/131, M2 120/125. The final C5b audit still lists 59 original callback failures (engine window admissions, `Network.SendUpdateCityCitizens`, and the CityView exit listener outside the response), so the run status is BLOCKED. Repeat-02 is equal at R129, every intermediate checkpoint and H130, and the state hash is equal too. C7d accept/fresh PASS, and manual/quick/fresh are equal (CurrentTime only). [Evidence](stand/evidence/c5n-m3.json), [limits](client/spec/c5n-open-questions.md).
<!-- /C5n -->

<!-- C5m -->
**C5m — PARTIAL, IMPLEMENTER 14a, CL16 then CL17 (from 17:22), 18 October.** Decision 130 is implemented: the world provider returns the c6h XY with an explicitly unresolved Z (NaN in Lua, never a number, never drawn), and the M2 ledger class UNRESOLVED-Z counts each issue and consumption with file:line. M2 stays 120/125, with CityBannerManager 7 UNRESOLVED-Z. On cl16 CityView got past HexToWorld but its list stopped at the engine's `Game.IsUnitRecommended` refusal. On CL17 the client added the city-screen refresh delivery (`SerialEventCityScreenDirty`), the synchronous `SerialEventExitCityScreen` and the `RemoveNotification` payload names. The list then builds, the original Library button answers `production_push 1 4 BUILDING_LIBRARY` (`ok`) and the turn resumes to T129 idle (1/5 actions). It stops at unit selection: UnitPanel is hidden because no unit is head-selected, and the turn-start/selection/dirty callback mappings are Q-gated, so none were invented. Fortify ×3, End Turn and H130 are NOT RUN; TopPanel is NOT RUN. For CL17: `UI.GetLastSelectedUnit` is non-nil in the client, so `Unit.MovesLeft` (CityView.lua:2765) is refused inside the answer. [Report](host/REPORT.md#c5m)
<!-- /C5m -->

<!-- C5l -->
**C5l — PARTIAL, IMPLEMENTER 14a, CL16 (cl17 never appeared), 18 October.** C5k's stop reproduces. M2 is back to 120/125: InfoCorner's `PDButton` is in the loaded XML inside PullDown `ButtonData`, and the client now registers those IDs. EUI CityView's `UpdateCityViewNow` does run on the first CityView frame. It first stopped at CityView.lua:2376 `SetText(nil)` (fixed: nil becomes empty, C4-HANDLES-17). Now it stops at 2382→1823 `HexToWorld`, which our world provider refuses without the composed terrain raster (MEASURE-C6H-HEIGHT). That is one line before the production list is built, so there is still no Library button: 0/5 actions, H130 NOT RUN. No engine refusal is in that chain. For CL17 (off the M3 path), YieldIconManager.lua:523/552 `Map.GetPlot`/`PlotXYWithRangeCheck` are refused in the choice window. TopPanel at R129 still shows Turn 128: the `ui.setDirty`→Lua mapping is UNKNOWN (C5-DIRTY-05). Build-01 gates: M1 707/707, P2, SV 915/22/131, 7 suites; C7d accept/fresh PASS, manual/quick/fresh equal. The repeat is equal at R129 (only the clock pixels differ); live refusals 4/4. [Evidence](stand/evidence/c5l-m3.json), [open questions](client/spec/c5l-open-questions.md).
<!-- /C5l -->

<!-- CL17 -->
**CL17 — PARTIAL, ENGINE, 18 October.** The CityView production list in the returned T129 choice.
(1) EUI CityView builds its list only from `SerialEventCityScreenDirty`. The engine's request is `ui.updateCityScreen` (published by `DoSelectCityAtPlot`). Delivered and ticked, the chain makes 4225 natives; `Game.IsUnitRecommended`/`IsBuildingRecommended` (advisor marks, CityView.lua:1298) were refused and are now admitted. Result: 0 refused, 0 bytes, 18 buttons including Library (1, 47).
(2) The original Library click stages exactly `production_push 1 4 BUILDING_LIBRARY`. Its auto-close tail needed the new `UI.ClearSelectedCities` (staged until the answer is accepted), the new `UI.GetLastSelectedUnit`, and admitting `UI.GetHeadSelectedUnit`. The probe reaches T130.
(3) TopPanel at T129 shows "Turn: 129" and blocking type 2 (production).
(4) CONTRACT: `ui.updateCityScreen` maps to `SerialEventCityScreenDirty()` plus a context tick. The type-16 popup's Choice/Data4/Data5/Priority are not CvPopupInfo fields, so they stay nil.
(5) The unchanged client stops at the same empty list: it retains `ui.updateCityScreen` and never reaches a list native. Delivering it is C5l's work, together with `UI.SetCityScreenViewingMode` and the Lua-fired `SerialEventExitCityScreen`.
Bundle `E:/civ5-cl17-20261018/host-out/cl17` (core a2cc6a3b…, host aad40cd3…). Regressions: **64 PASS / 3 FAIL / 93 NOT RUN** on the final bundle (one native slot, two batches: 14:16–16:06 and 16:06–17:15 local). Rows CL16 did not reach: 64 PASS, 3 FAIL, 46 NOT RUN; CL16's 47 PASS rows: 0 PASS, 0 FAIL, 47 NOT RUN (budget; cl2 missing inputs). The 3 FAIL rows had not been run since CL13, so this is their first run since then. `cl9-choice-research_free` and `cl9-readbacks` fail in their own allowed-native list check at `Game.GetResourceUsageType`. That read is in `cl12CallbackReads`, which `cl16WindowRead` admits in the choice window since CL16; it is not a CL17 change. The rows' expected lists predate that admission. `cl9-mandatory-checkpoint` fails with "Gameplay journal presence differs across continuation". The causes are NOT VERIFIED within the budget and need a re-run on cl16 to attribute.
<!-- /CL17 -->
<!-- CL16 -->
**CL16 — PARTIAL, ENGINE, 18 October.** The R129 window on the engine side.
(1) The original leave after the accepted Refuse now completes at the returned mandatory boundary: `SetLeaderHeadRootUp(false)` is admitted when the engine has already left. LeaderHeadRoot dequeues with no input; 0 bytes.
(2) The civ list (`GetEspionageSpies` at 1403, `HasMadeProposal`) and the TopPanel update (64 getters) run in the window: 3201 and 683 natives, 0 refused, 0 bytes. In AI progress only `UI.IsPopupUp` is added.
(3) `GameplaySetActivePlayer` at load: the DLL never publishes it at a single-player load, and the exe producer is not established. Interim ABI `civ5core_load_active_player` returns `[0,-1]`; delivered, it hides RandomVCPopup, 0 bytes.
(4) The probe reaches T130 through the installed Lua. The unchanged client gets past the leader panel, with nothing refused at R129; it is blocked by RandomVCPopup until it delivers the new event (C5k).
Bundle `E:/civ5-cl16-20261018/host-out/cl16` (core 312bc742…). Regressions: **47 PASS / 0 FAIL / 113 NOT RUN** on the final bundle (one native slot, two batches of ≤105 min): CL14's 20 PASS rows that CL15 never reached 20/20 PASS; CL15's 48 PASS rows 27 PASS, 21 NOT RUN (budget); the 92-row remainder NOT RUN (budget; cl2 missing inputs).
<!-- /CL16 -->

<!-- C5k -->
**C5k — PARTIAL, IMPLEMENTER 14a (Claude Opus 5.5), CL15 → CL16, 18 October.** On cl15, C5j build 04 reproduces exactly: 2/2 decisions, T129 mandatory choice, R129 frame `330991a8…`, refusals 4/4, repeat equal at R129. Build-01 gates: M1 707/707, P2 8f206612, SV 915/22/131, M2 120/125, 7 suites, C7d accept/fresh PASS and manual/quick/fresh equal. CL16 appeared at 11:24 (17/17 sums verified, only civ5core64 changed). On it, through the unchanged Lua: **the leave completes** (OnLeavingLeader 370/372) and the HUD is on top. **`civ5core_load_active_player` is delivered once at load** to the 75 GameplaySetActivePlayer listeners, and **RandomVCPopup hides itself** (RandomVCPopup.lua:97). The original Production notification inside `civ5core_lua_choice_response` submits exactly **`notification_activate 324`**. The engine's `ui.AddPopup` (CHOOSEPRODUCTION, Rome) now reaches `SerialEventGameMessagePopup`, and EUI CityView calls `UI.DoSelectCityAtPlot` → core `city_select 65 33` (Rome selected, production requested); the original CityView draws. Stop: EUI's production selection list has no item buttons, so the Library click has no control: **R129 answered NO, 0/5 actions, H130 NO**. Final exe 97e67331 (build-02, cl16): M1 707/707, P2, SV, suites kept; M2 119/125 — InfoCorner lost (its original GameplaySetActivePlayer listener fails at InfoCorner.lua:61, Q8); C7d and repeat on cl16 NOT RUN. Live refusals 4/4 on cl16 (Escape now on the HUD). H08 is measured only; the clock stays NOT SYNCHRONIZED. [Evidence](stand/evidence/c5k-m3.json), [questions](client/spec/c5k-open-questions.md) (Q7 = the CL16 stop).
<!-- /C5k -->

<!-- CL15 -->
**CL15 — PARTIAL, ENGINE, 18 October.** R129 through the original Lua. In the returned T129 mandatory choice the client's refresh ABI calls (ui_read, hud_ui, notification cache/update/push, ui_set_input) are admitted outside a transaction (0 changed bytes each; C5i's "cannot reenter" stop), and `civ5core_lua_pending_response` answers a returned mandatory choice with exactly one original call. Final-bundle probe `state15-19`: installed NotificationPanel `GenericLeftClick` → `notification_activate 324`; CityView's popup handler → `UI.DoSelectCityAtPlot` (`city_select 65 33`); `UpdateCityViewNow` 783 natives, 0 refused, 0 bytes (after admitting key state, `GetUnitPortraitIcon`, `GetHeadSelectedUnit`, `Plot.GetWorkingCity`); `handleBuildOrder` → `production_push 1 4 BUILDING_LIBRARY`; resume, fortify ×3, End Turn → **T130**. Goodbye after the committed Refuse: refused, 0 commands, 0 bytes — do not click (the Refuse already left the leader view). Unchanged client: `9 0`/`16 0` accepted, R129 refresh completes, stops at its own checkpoint reading `state_step_3.bin` (no binary state dumps in the client environment; client work). Bundle `E:/civ5-cl15-20261018/host-out/cl15` (core 9f3ac812; gamecore/Lua/SQLite/zlib/host exe reused from cl14). Regressions: **48 PASS / 0 FAIL / 112 NOT RUN** on the final bundle (one native slot, two batches): cl8-refusals PASS (CL12-profile allowance for `UI.HasMadeProposal`), trade-accept-hostile PASS, all 15 cl9-choice rows CL14 skipped PASS; CL13's 66 PASS rows: 31 PASS, 0 FAIL, 35 NOT RUN; CL13's 94 NOT RUN rows: 17 PASS, 0 FAIL, 77 NOT RUN (111 by budget, cl2 missing inputs). Batch 1 was stopped at 05:35 local by the agent shell's 2-hour background limit (its in-flight row cl7-case-city_liberate is NOT RUN there and PASS in batch 2). Details: `host/REPORT.md` CL15, `stand/evidence/cl15-r129-chains.json`.
<!-- /CL15 -->

<!-- C5j -->
**C5j — PARTIAL, IMPLEMENTER 14a (Claude Opus 5.5), CL14, 18 October.** C5i build 08 is reproduced exactly (2/2 decisions, all decision frames byte-equal). The R129 stage now runs inside the returned T129 mandatory choice. Original clicks go through `civ5core_lua_choice_response` (CL9 natives kept for the answer), the callback pump is pending-safe, and the production notification (id 324) reaches the original NotificationPanel. Two boundaries stop it there. (1) Engine: after the Refuse, the original `OnLeavingLeader` calls `UI.SetLeaderHeadRootUp(false)` (LeaderHeadRoot.lua:370), which is refused during the mandatory choice, so Venice's "Anything else?" panel stays on top. The original needs no Goodbye; Goodbye hits the same refusal. (2) VP's `RandomVCPopup` addin stays visible without the load-time `GameplaySetActivePlayer` (contract UNKNOWN), so its full-screen ConsumeMouse box takes every HUD click below y=30. **R129 answered NO, 0/5 actions, H130 NO.** Live C5e refusals 4/4 (stale, wrong speaker, duplicate, Escape → `OnClose`; 0 commands each). The repeat is equal through R129. C7d accept/fresh PASS, manual/quick/fresh equal. M1 707/707, P2 8f206612, SV 915/22/131, M2 120/125. H08 not changed. CL15 (appeared 06:02, only civ5core64 changed) leaves both boundaries unchanged; gates are kept on it. Next: engine admissions Q1/Q2 and a load-time `GameplaySetActivePlayer` or addin-visibility contract (Q4). [Evidence](stand/evidence/c5j-m3.json), [questions](client/spec/c5j-open-questions.md).
<!-- /C5j -->

<!-- CL14 -->
**CL14 — PARTIAL, ENGINE, 17 October.** The original TradeLogic Refuse completes. The staged state-4 ClearItems now clears the scratch deal at the original point (before DequeuePopup) with a backup restored on refusal. NotificationPanel's cleared-deal reads (`IsPossibleToTradeItem`, 1526/1531/1543/1560) and the minor-row `CanMajorBullyGold` are admitted inside the response; mutations, second clear/answers and deal-taking cache reads still refuse atomically. Final-bundle native probe: raw pairs 0 bytes, exact scratch restore, `diplomacy_choice 16 0` accepted, T129 mandatory_choice, standalone replay equal; the native R129 tail (DoSelectCityAtPlot, original CityView Library, 3 fortifies, End Turn) reaches **T130**. The unchanged client gets **9 0 and 16 0 accepted** and the continuation returns T129 mandatory_choice, where its own M3 loop stops (expects only diplomacy; client work). Bundle `E:/civ5-cl14-20261017/host-out/cl14` (core 7bc2ce11, gamecore reused from CL13 5acc5e02). Memory gate decision 118. Regressions on the final bundle (one native slot): **20 PASS / 2 FAIL / 138 NOT RUN** (CL13's 66 PASS rows: 7 PASS, 0 FAIL, 59 NOT RUN; CL13's 94 NOT RUN rows: 13 PASS, 2 FAIL, 79 NOT RUN); FAIL: cl8-refusals, trade-accept-hostile. Details: `host/REPORT.md` CL14, `stand/evidence/cl14-refuse-chain.json`.
<!-- /CL14 -->

---

<!-- C5i -->
**C5i — PARTIAL, IMPLEMENTER 14a (Claude Opus 5.5), CL13 → CL14, 17–18 October.** On CL13 the M3 script stops at the engine boundary C5h found (Refuse refused at NotificationPanel.lua:1526). CL14 appeared at 23:57: on it the original Back and Refuse are both committed (**2/2 answers**), and the continuation returns at T129 still pending a mandatory production choice (`notification_activate 321..`); the driver's R129 stage is refused there ("core calls cannot reenter an engine operation") — **0/5 actions, H130 NO**; next is answering that choice inside `pending_response` through the original notification/CityView. Repeat runs are equal through the Refuse boundary; C7d manual/quick/fresh equal on builds 06 (CL13) and 08 (CL14); the CL14 repeat is equal through the answered Refuse. C4u H07 (11 action-row cells in A5 order, LuaEvents registration order + localized XML ToolTip), H06 (Stack reflow on Label extent change), H04 (T128 notification ownership recorded, empty) and C5h Q4 (`Modding.OpenSaveData` working copy; InfoAddict Hooks/Squads complete) are done; H08 not changed. M1 707/707, P2 8f206612, SV 915/22/131, M2 120/125. Next: run the unchanged driver on CL14 (CL14 is already installed in `E:\civ5-c5i-20261017`; CL13 core and profile receipts are in `cl13-core-aside`). [Evidence](stand/evidence/c5i-m3.json), [questions](client/spec/c5i-open-questions.md).
<!-- /C5i -->
<!-- CL13 -->
**CL13 — PARTIAL, ENGINE, 17 October.** The original Back/Refuse answer transactions complete: inside `civ5core_lua_pending_response`, `UI.HasMadeProposal`/`UI.IsAIRequestingConcessions` are readable and, after the staged state-4 ClearItems, non-Deal reads of the DequeuePopup chain remain (scratch-deal arguments, Deal receivers, mutations still refuse atomically). The final-bundle native probe answers `9 0` and `16 0` through the installed DiscussionDialog/TradeLogic OnBack bodies with the nested NotificationPanel/Tutorial chain and reaches T129 mandatory_choice; in-response raw pairs change 0 bytes and the standalone replay is byte-equal. The unchanged client built from this worktree gets Back **accepted (9 0)** and reaches (16,4), where its own C5B-CONTROL check finds no REFUSE match even with the trade screen fully drawn (client-side, C5h); R129/H130 not reached. `civ5core_open`/`load_save` now gate at 4096 MB (decision 113) with explicit, logged refusals. The 43-civ gamecore is relinked with CL12's nested-text fix: the delivered France message equals the original "The Netherlands" sentence. Full bundle `E:/civ5-cl13-20261017/host-out/cl13` (for `E:/civ5-bundles/cl13`). Regressions on it (one slot): **66 PASS / 0 FAIL / 94 NOT RUN** (CL11's 78 PASS rows: 66 PASS, 12 NOT RUN by budget). Details: `host/REPORT.md` CL13, `stand/evidence/cl13-response-window.json`.
<!-- /CL13 -->

<!-- C5h -->
**C5h — PARTIAL, IMPLEMENTER 14a (Claude Opus 5.5), CL12 → CL13, 17 October.** Automatic post-load continuation YES: the client loader schedules `end_turn_interactive` with no posted input. The engine's `ui.PublishActivePlayerTurnEnd` drives the original ActionInfoPanel from NEXT TURN to PLEASE WAIT (R1 → R1′, UTC timeline in evidence) and the run stops on France (9,12). CL12: Back was refused inside `pending_response` (nested LeaderHeadRoot/NotificationPanel reads). **CL13 (bundle appeared 15:10 UTC):** Back commits `diplomacy_choice 9 0`, the text reads "The Netherlands", and the Venice (16,4) trade screen renders. After two client fixes (LeavingLeaderViewMode at the returned boundary; driver hit test equal to `UI::mouse`), the original Refuse reaches `pending_response`. The engine refuses NotificationPanel.lua:1526's scratch-deal read under staged ClearItems ("a staged ClearItems refuses reads of the uncleared scratch deal"): **1/2 decisions, 0/5 actions, H130 NO**; the next engine task. C4u H03/H05: two image-UV fixes restore the 14 leader portraits with badges, the France badge and the city production portraits. M1 707/707, P2 8f206612, SV 915/22/131, M2 120/125, C7d gates equal. Evidence `stand/evidence/c5h-m3.json`; gaps `client/spec/c5h-open-questions.md` (Q1–Q9).
<!-- /C5h -->

<!-- CL12 -->
**CL12 — PARTIAL, ENGINE, 17 October.** State-12 scratch ClearItems and recipient GetEspionageSpies are admitted; final native/standalone qualification has 12 raw pairs, **0 changed serialized bytes**, both original responses and T129 mandatory choice. All five state-12 subscribers complete in the unchanged client; provisional P2 reaches state-4 Refuse (1/2 answers), final FHD hits Back but its nested UI read invalidates the response (0/2). The private C7d font remedy restores 707/707 M1 vectors, but capture and full client R129/H130 are not accepted. For this Post-turn T128, frame-only standalone evidence qualifies immediate end_turn_interactive as automatic-load continuation, with actual end-turn events driving PLEASE WAIT. The host exe is rebuilt; the frozen package retains CL11 GameCore because the 8192 MiB link gate was unavailable, omits its missing matching PDB, and does not yet contain the nested-text fix (five library vectors PASS). Closed final-bundle regression ledger has **5 PASS / 2 FAIL / 153 NOT RUN**; prior 78-PASS coverage is incomplete. No client/vp-src edit, original game/binary access, installed-data edit, push or merge. [Report](host/REPORT.md#cl12), [contract](host/core/README.md#cl12), [evidence](stand/evidence/cl12-state12.json). Final process disposition, gate waits, hashes and resource limits are in the requested CL12 status.
<!-- /CL12 -->

<!-- C5g -->
**C5g - PARTIAL, CL11, IMPLEMENTER 14a.** First `(9,12)` France diplomacy draws through original LeaderHeadRoot/DiscussionDialog, with FRIENDLY, native speech, Back and the right ribbon on a flat backdrop (no 3D leader). Original EUI_context initializes its helpers; bounded native AI callbacks advance the original processing animation. Full delivery still refuses TradeLogic's state-12 `Deal.ClearItems` and NotificationPanel's `GetEspionageSpies`; the native owner must qualify these calls before an answer is safe. Counts: **0/2 decisions, 0/5 actions; R129/H130 NOT RUN**. Final build 5 retains M1 707/707, self-test/exact P2, SV 1068 outcomes, M2 120/125 and C7d manual/quick/fresh reload gates. Two reached pending command snapshots are byte-identical; this is not full-turn repeatability. [Evidence](stand/evidence/c5g-m3.json), [open questions](client/spec/c5g-open-questions.md). Role boundary complied with; no original game, Computer Use, private analysis or original Firaxis binary inspection, and no push/merge.
<!-- /C5g -->


**C4u — DONE (ANALYST 14a), 17 October.** A5 reference phases and UTC capture identities are documented; proposed M2 parity is the first available R1 HUD and R2 France leader overlay, since neither native load idles at T128. **21 ordered gap groups: 16 M2, 3 stage3/C6, 2 stage4/S-track; all 21 mapped to source/presentation owners; 13 handoff items.** The registry distinguishes C4t 117/125 from C5f 119/125, completed-but-missing artwork/addin entries, existing live clock, and provisional notification ownership. All 13 schema suites and 13 self-tests PASS (5,179 existing vectors), zero vectors added. The M2 contract received only an appended A5 measurement addendum; native P2, sealed regions/compositing and live M3 remain unqualified. No game/client/engine run, Computer Use, binary inspection, pixel redistribution, push or merge. [Phases](client/spec/c4u-reference-phases.md), [gaps](client/spec/c4u-hud-gaps.md), [JSON](client/spec/c4u-hud-gaps.json), [handoff](client/spec/c4u-handoff.md), [open measurements](client/spec/c4u-open-questions.md).

**A5 run 6 — PARTIAL, 16 October UTC / 17 October local report.** Authorized scale-1 wrapper reached the full Mods screen with Next at **1914×1051 physical and logical units, DPI 96**. **2/2 loads; six cursorless PrintWindow references plus three early HUD frames.** Both first captured HUDs show **T128 / 800 BC**, then automatic remainder leads to the same un-dismissed France diplomacy dialog; load 2 also records **PLEASE WAIT / Processing Turn For Morocco**. **No settled idle turn or T129 observed.** Both reference triplets are animated/unstable; all ten P2 region hashes are INAPPLICABLE. Side-by-side inspection finds matching visible main top-panel numbers, but missing C4t civilization ribbon, black minimap, different city/unit treatments and extra native action icons. Both games and launchers exited normally, code 0. Input, three ini files and launcher ini/code/wrapper hashes unchanged; the game changed only one file in the 63-file saves manifest: `auto/AutoSave_Post_0128 BC-0800.Civ5Save`. Nothing restored. Load 2 used a fresh process to avoid dismissing the popup; first-load transient hover and tool-routing deviations are documented. [Evidence](stand/evidence/a5-m2-reference.json).

**A5 run 5 — BLOCKED, 16 October.** Fresh game PID 8288 reached the Mods list immediately after one click; the previous stall did not recur. At client **1914×1051 / DPI 96**, unchanged launcher scale **2** gives logical **957×526**: the Mods Next/Back footer is clipped outside the visible client. No supported Next keyboard/accessibility route was found. **0/2 loads; no T128/T129 or HUD reference.** Eight mods were enabled; IGE v39 and YnAEMP v22 were disabled, with no checkbox changes. Exited normally: game and launcher code 0, neither remains. All 63 saves, three ini files and launcher/config hashes are unchanged from run-5 preflight. All 15 existing game logs were copied and hashed after exit; 11 were written during this launch. Settings, Docker and concurrent sessions were left untouched. [Evidence](stand/evidence/a5-m2-reference.json).

**A5 run 4 — PARTIAL, 16 October.** Adopted PID 27792 and completed a 20-minute CPU/responding watch: 41 samples, CPU 1261.234375 → 2466.4375 seconds, Responding=false throughout, CPU increasing at every sample. **The run-4 hang criterion was not met; the run-3 hang assessment is superseded.** No run-4 input, relaunch or kill. **0/2 loads; no T128/T129 phase or HUD reference.** Actual client 1914×1051, DPI 96, per-monitor aware, launcher scale 2 / logical 957×526; not P2. Docker covered the game from 19:50 UTC with no input-tick change. All 63 saves, three ini files and launcher/config hashes are unchanged from adoption. Game and launcher remain alive; after-exit checks remain outstanding. [Evidence](stand/evidence/a5-m2-reference.json).

**A5 run 3 — BLOCKED, 16 October.** Adopted surviving game PID 27792 at the main menu; no second launch. After an initial idle >5 min pause, two Mods clicks left the main menu unchanged and Windows reported Not responding. It remained unresponsive for more than ten minutes. **0/2 loads; no T128/T129 finding or HUD reference.** Actual client 1914×1051, DPI 96, per-monitor DPI awareness, launcher scale 2 / smooth 1 (logical 957×526), not P2. All 63 saves and all three ini hashes are unchanged from run3 adoption. Game and launcher remain alive; ordinary exit and after-exit log copies/checks are outstanding. No kill or settings change. [Evidence](stand/evidence/a5-m2-reference.json).

**A5 run 2 — BLOCKED, 16 October.** Computer Use and PrintWindow pre-test work; the owner-launcher game survived the first minute. Stopped before load after external desktop activity (cursor/foreground change and Windows Quick Settings, with zero Astra UI input; actor not identified). **0/2 loads; no M2 reference or T128/T129 conclusion.** Game client measured 1914×1051 / DPI 96, not P2. At 19:24:01 UTC all 63 saves, config.ini, UserSettings.ini and launcher retained hashes; GraphicsSettingsDX11.ini changed (window resolution 3840×2160 → 1920×1080), without an Astra edit or restoration. Game PID 27792 and launcher PID 28812 remain running; ordinary exit and post-exit logs/checks are outstanding. [Evidence](stand/evidence/a5-m2-reference.json).

<!-- C7d -->
**C7d run 4 — DONE for T128 idle persistence, IMPLEMENTER 14a, frozen CL10.** Original SaveMenu publication, LoadMenu list/header/sort/filter, same-process reload, fresh-process LoadMenu → LoadScreen → Continue and QuickSave-row reload pass on client `d3d8d0eceaa82eb7fcb6ebb4742c0b38674bc0138ac7f13f9d25dbc059400436`; all three comparison JSONs have `equal=true`. Cancelled/failed overwrite preserves the old hash; private deletion and identical owner-folder metadata listings pass. M1 707/707, self-test, exact P2 `8f206612…`, SV 1068 (915/22/131), M2 119/125, default/m4/c7c suites and C5f's first pending leader boundary are kept. Run 4 changed the hard-coded resource gate and fixed visible Continue hit routing; both source changes were rebuilt and requalified, with all 117 linked source inputs verified. Four required P2 frames and 1917×1060 previews were directly inspected. Empty menu icons, cold-era localization keys, SaveMenu's `0 Turns` detail and black minimap remain visual gaps; no original pixel-parity claim. No played rounds; private 2/20 autosave trigger and global quickload hotkey remain NOT RUN. [Evidence](stand/evidence/c7d-saveload.json), [limits](client/spec/c7d-open-questions.md).
<!-- /C7d -->

<!-- C5f -->
**C5f — PARTIAL, IMPLEMENTER 14a, pinned CL10.** M2 **119/125** (was 117), 21 addins executed / 19 complete, IGE excluded. The owner settings copy removes the fatal TutorialLevel startup gap; NotificationPanel, RelationsPanel and GameMenu complete. M1 707/707, self-test, exact P2 `8f206612...`, SV 915/22/131 and six contract suites/self-tests are kept. First `(9,12)` reaches original DiscussionDialog `InfoTooltipInclude.lua:4482`, then CL10 refuses `Player.GetOpinionTable` while pending: **0/2 original leader answers, 0/5 original R129 actions**. CL11 owns the next engine boundary; no partial-handler click or fabricated answer. Full client R129/H130 parity and Astra game reference remain NOT RUN. [Evidence](stand/evidence/c5f-m3.json), [gaps](client/spec/c5f-open-questions.md).
<!-- /C5f -->

<!-- CL11 -->
**CL11 (ENGINE, codex/CL11): PARTIAL.** Unicode 5.1 full case mapping **33/33 C7c**
(earliest fitting tested version, not unique binary proof); pending
`Player.GetOpinionTable` **ADMITTED**, including three accumulators and optional
callback, **0 changed raw bytes**; ModProperties SQL/schema fix **PASS**.
Final bundle `E:/civ5-cl11-20261016/host-out/cl11`; regressions **78 PASS / 1 FAIL / 81 NOT RUN of 160**,
former 87 NOT RUN first, one native slot. Unchanged client: M1 **707/707**, exact
P2 retained; M3 reaches T128 `TutorialEngine.lua:543 -> Game.GetTutorialLevel`
then native exit 78, **0/2 answers, 0/5 actions**, M4 NOT RUN. Client integration
remains C5f's work; its frozen CL10 bundle was untouched. [Evidence](stand/evidence/cl11-case-opinion.json),
[contract](host/core/README.md#cl11), [client boundary](host/cl11_probe/client.md).
<!-- /CL11 -->

<!-- C6i addendum -->
**C6i — PARTIAL, ANALYST 14a; implementers receive client/spec only.** Renderer-agnostic normal 3D map contract for original Civ5 appearance, independent of S1d's stack choice: **47 rules (35 established, 12 UNKNOWN), 185 vectors in six families**. DATA covers terrain pieces/materials/coasts, water assets, route/bridge parts, FOW settings and every terrain/feature/resource table row, with 4,074 hashed file identities. Static derivations establish bicubic gates/basis, bounded CPU grid/index arithmetic and specialized forest art/batching. **0/6 areas fully settled:** loaded terrain composition and owner mesh admission, shaders/light/water, native joins, FOW transitions and placement retain explicit measurement gates. S2 can start world/knowledge/assets/bounded mesh work after S1d; 1:1 image acceptance remains NOT RUN. All 13 suites/self-tests pass; 150 inherited vector files are byte-identical. Ghidra11 29 batches, REA 0 native queries, zero gate waits; no game/engine run or CL10 implementation change. [Contract](client/spec/3d/c6i-contract.md), [S2 handoff](client/spec/3d/c6i-handoff.md), [UNKNOWNs](client/spec/3d/c6i-unresolved.md), [provenance](client/spec/3d/c6i-provenance.md).
<!-- /C6i addendum -->

<!-- C4t -->
**C4t - DONE (bounded client implementation), IMPLEMENTER 14a, pinned CL8.** M2 is **117/125** (was 116); **21/22 addins execute, 19 complete**. One ID/version exclusion policy removes IGE from client activation/VFS/addins without changing installed DATA or the core registry. TextureBar now submits independent primary/second crops through the qualified sampling/blending path; the three T128 BuildMeters use heights **19/52/17**, and row 103 keeps its ten Bars. M1 707/707, self-test, exact P2 `8f206612...`, SV 915/22/131 and the exact C5d T128 first-leader boundary are kept. C4s: **136 PASS / 0 FAIL / 5 NOT RUN**, plus two GPU mip checks. Six P2 captures/previews were inspected: no IGE or overlapping TopPanel values; only the wall clock changes in T128. [Evidence](stand/evidence/c4t-m2.json), [remaining IDs and limits](client/spec/c4t-open-questions.md).
<!-- /C4t -->

<!-- C4s addendum -->
**C4s — PARTIAL, ANALYST 14a; implementers receive client/spec only.** TextureBar constructor/XML defaults, independent primary/second crop windows, all directions, rounding, UVs, shadow tint/order and direct Size/Offset behavior are qualified. Bar is a different class; C4r row103 stays complete. Native point/wrap, the conditional clipped smooth path, shader tint/alpha and normal screen UI blend are qualified. Meter defaults are rechecked; owner resources/dispatch, GPU output precision and radial pixels retain UNKNOWNs. Three new computational families: **34 rules (30 resolved), 141 vectors**; all 12 suites/self-tests pass and all 147 inherited vector files (4,853 vectors) remain byte-identical. No game/engine or renderer run; M2 stays the retained **116/125**. Ghidra11: 21 headless batches, MAXMEM3G, all analysis on E:, zero gate waits. REA native analysis was not started because its live wrapper points temporary projects outside the task analysis root on C:; empty bundle saved and session closed. Three local deliverable commits on `codex/C4s`, no push/merge, no CL9 code changes. [Contract](client/spec/c4s-contract.md), [handoff](client/spec/c4s-handoff.md), [gaps](client/spec/c4s-unresolved.md), [provenance](client/spec/c4s-provenance.md).
<!-- /C4s addendum -->


<!-- CL10 -->
**CL10 — PARTIAL, ENGINE, `codex/CL10`.** The audit covers 456 operation names / 2582 sites in 34 selected files. Eight native PreGame getters and three pure native reads are admitted in the audited windows; eleven original cache-writing calls retain their native effects in returned UI windows. The final engine probe answers both T128 decisions and reaches R129: all 44 before/after snapshots and final R129 match standalone replay exactly, without normalization. The 22 diplomacy and 11 marked mandatory readings each change 0 serialized bytes; this does not prove unchanged nonserialized caches. The unchanged C5d client stops during T128 HUD initialization at TutorialEngine.lua:543 / Game.GetTutorialLevel, because its CL9 tutorial service is unconfigured: 0/2 original answers, 0/5 actions. Final native regressions: **73 PASS / 0 FAIL / 87 NOT RUN of 160**. Full Unicode case, complete GetOpinionTable effects and the named unreached CL9 paths remain unqualified. [Evidence](stand/evidence/cl10-pending-reads.json), [source audit](host/cl10_probe/audit.md), [client trace](host/cl10_probe/client-check.md), [core contract](host/core/README.md#cl10).
<!-- /CL10 -->

<!-- C4r -->
**C4r — PARTIAL, IMPLEMENTER 14a, `codex/C4r`, pinned final CL8.** Fresh M2 **116/125** (was 115); 22/22 addins execute, 20 root chunks complete. Row 103 numeric value overlap is fixed; raw IGE (142 logical units) still covers resources. Rows 16/19/20 pass their contracted client cause but expose native deal/TextureBar dependencies; row 71 keeps the required fatal-call guard. Remaining IDs: **7, 16, 19, 20, 35, 71, 76, 104, 110**; target 119/125 is not met. M1 707/707, self-test/P2 `8f206612...`, SV 915/22/131 and the exact C5d T128 observation/first leader stop are kept. C4q client execution: 147/0/5; unverified cases remain NOT RUN. Five local row commits; all run data/previews on E:, no push/merge. [Evidence](stand/evidence/c4r-m2.json), [gaps](client/spec/c4r-open-questions.md), [report](host/REPORT.md#c4r).
<!-- /C4r -->

<!-- C4q -->
**C4q addendum — PARTIAL, ANALYST 14a, `codex/C4q`; implementers receive `client/spec` only.** Five bounded M2 cause contracts, 103 overlap **FOUND**: reversed Stack/offset placement and ordinary Bar pieces, zero-height Scroll ratio/chrome, missing texture-index fallback, actual ordinary-SP Network reads, exact RelationsPanel missing argument. [Contract](client/spec/c4q-contract.md), [handoff](client/spec/c4q-handoff.md), [unresolved](client/spec/c4q-unresolved.md), [provenance](client/spec/c4q-provenance.md). Seven families, 37 rules (30 resolved/7 UNKNOWN), 152 vectors; all 11 suites/self-tests pass document checks; 140 inherited vector files byte-identical. M2 remains 115/125. Native pixels, independent IGE placement and safe CL8 locale acceptance remain open. Ghidra11 27 invocations; REA 6 static/session calls, failed deep admission, evidence saved and session closed. Gates passed, zero waits; no game/engine run, no push/merge.
<!-- /C4q -->

<!-- C4p -->
**C4p — PARTIAL, IMPLEMENTER 14a, relaunch r2, pinned final CL8.** M2 is **115/125** (was 110), preserving every inherited complete context; 22/22 addins execute and 20 root chunks complete. Gains: 14/37/77/78/118. Covered F10, tint/palette, era portraits, CL8 numeric patterns, declared Denmark/Mongol Paks and normal-mode ArtInfo are exercised through original Lua/DATA. M1 remains 707/707, self-test/P2 `8f206612…`; C4 1607/0/233 and SV 915/22/131 are retained. The first T128 leader-dispatch boundary remains engine-owned; no UI answer or gameplay action is claimed. All run data and previews use E:. [Evidence](stand/evidence/c4p-m2.json), [remaining causes and visual limits](client/spec/c4p-open-questions.md).
<!-- /C4p -->

<!-- C5d -->
**C5d — PARTIAL, IMPLEMENTER 14a, relaunch r3, pinned CL8.** Fresh gates preserve M1 707/707, self-test, P2 `8f206612…`, SV 1068 outcomes and M2 **110/125** with all inherited 106 and 22 executed addins. T128 TopPanel numbers and 85 native locale checks pass. Original leader dispatch repeats the CL8 refusal at `PreGame.GetLeaderName(9)`: **0/2 UI answers, 0/5 actions; R129→H130 and client/standalone parity NOT RUN**. The first-pending state difference is now proved to be exactly the CL8 23-byte Demographics cache delta, without normalization. New runs/previews stay on C:. [Evidence](stand/evidence/c5d-m3.json), [gaps](client/spec/c5d-open-questions.md).
<!-- /C5d -->

**CL9 r4 — PARTIAL, ENGINE M4, `codex/CL9`.** The disposable snapshot restores 196/196 IGE rows with unchanged gameplay tables; historical SQL-action execution remains open. Tutorial has a measured copied-setting service. Original mandatory answer mappings cover 19 kinds/24 variants, with eight named NOT RUN kinds and separate popup-producer/readback evidence. H131 same/fresh-process reload and H132 continuation preserve exact observations and persisted gameplay journals; native postTurn AutoSave requests reach safe boundaries. On three measured rounds, `CIV5_CL9_FAST_JOURNAL=1` reduces mean AI-turn C ABI time from 14.536 to 9.034 s with byte-equal gameplay results. Use `host/out/cl9/cl9-snapshot.json` for the shared snapshot identity. These are attached engine-harness results; client M4 acceptance remains C7b. See [core ABI](host/core/README.md#cl9), [reconciled gaps](host/cl9_probe/reconciled-m4.md), [report](host/REPORT.md#cl9) and [engine evidence](stand/evidence/cl9-m4-engine.json). All new run output is on E:; frozen D: bundles remain inputs.

**C7c addendum — PARTIAL, ANALYST14a, `codex/C7c`. Implementers receive `client/spec` only.** [Contract](client/spec/c7c-contract.md), [per-window handoff](client/spec/c7c-handoff.md), [provenance](client/spec/c7c-provenance.md): save/load4/4, choice12/12, splash/turn10/10, M2 tail4/4 bounded contracts; nine named engine dependency groups. Native save/list/header/cloud returns, Unicode case, popup answers/acknowledgements and the four remaining M2 providers are specified. Eight families,87 groups (79 resolved/eight UNKNOWN),277 vectors; all ten suites/self-tests pass document checks and132 inherited vector files are byte-identical. No game/engine/UI or ten-turn execution. Ghidra11:14 launches; REA:one closed static session,31 retained records. Threshold admissions passed, but three early memory-gate rechecks violated the60-second cadence; exact waits are disclosed. Native file-list/source indexing, live acceptance and [other proposals](client/spec/c7c-unresolved.md) remain open. No monitor; no push/merge.

**C4o addendum — PARTIAL, ANALYST 14a, `codex/C4o`. Implementers receive `client/spec` only.** [Contract](client/spec/c4o-contract.md): **ToNumber SAME-FORMATTER**, exact CL7 double/form1 route; **11 of19 primary recorded causes contracted**, all19 [dispositions](client/spec/c4o-handoff.md), six partial/open and two correctly deferred. IGE text cause **FOUND**: all196 English rows absent from the pinned localization snapshot; engine database build/activation owns the fix. Seven families,41 rules (34 resolved/seven UNKNOWN),347 new vectors; all nine suites/self-tests pass as document checks, all4077 inherited vectors retained (132 families/4424 total). No new game/engine/client/context/pixel execution. Button boolean/color, F10 hotkey, named-palette misses and era-only art are contracted; tutorial names ICvEngineUtility1::GetTutorialLevel exactly. TextButton/layout, loaded services and [other limits](client/spec/c4o-unresolved.md) remain. Reused18 Ghidra11 batches and17 REA evidence records with matching hashes;28 failed fresh memory gates, no new analyzer opened, own wait ended and REA remains closed. [Validation](client/spec/c4o-validation.json), [provenance](client/spec/c4o-provenance.md).


**C5e addendum — PARTIAL, ANALYST 14a, `codex/C5e`. Implementers receive `client/spec` only.** [Original AI diplomacy contract](client/spec/c5e-contract.md) and [hashed mappings](client/spec/c5e-diplo.json): **1 of 5 areas settled, both T128 decisions mapped**, 35 rules (30 resolved/five UNKNOWN), 112 new vectors. Speaker9/state12 uses original Discussion Back → choice0; the next speaker16/state4 uses Trade Refuse → choice0. Native dispatch/leave queues, exact bounded answer calls, source labels and CL5 interactive resume are specified. The second offer's optional controls, total UI delivery order, pending-safe provider/hook closure and acknowledgement lifecycle remain [unqualified](client/spec/c5e-unresolved.md). All eight suite/self-tests pass as document checks (125 families/4077 vectors); all 120 inherited vector files are unchanged. No game/engine/client/attached Lua ran and C5b remains 0/5 human UI actions. Eight Ghidra11 batches, REA bundle 29 records saved before successful close, zero gate waits, no monitor. [C5b handoff](client/spec/c5b-handoff.md#c5e-addendum--c5b-resume-ui-and-the-two-t128-decisions-12-october-2026), [C7b handoff](client/spec/c7b-handoff.md#c5e-addendum--q-diplo-and-q-human-wait-12-october-2026), [provenance](client/spec/c5e-provenance.md).

<!-- C4m -->
**C4m — PARTIAL, IMPLEMENTER 14a, pinned CL6.** M2 **95 to 106/125**, 22/22 addins executed, 20 root chunks completed. C4 **1607 PASS / 0 FAIL / 233 NOT RUN of 1840** (two explicit supersessions); C4l **193/0/29 of 222**, C6h **126/0/15 of 141** (13 DATA-reader checks). M1 707/707, self-test and P2 `8f206612…`, SV 915/22/131 of 1068, and the exact C5b T128 pending observation are preserved. TopPanel overlap/number formatting, loaded city/unit anchors and native HUD pixels remain unresolved; ordinary minimap initialization still fails at the hotkey localization provider. See [evidence](stand/evidence/c4m-m2.json), [report](host/REPORT.md#c4m) and [remaining IDs](client/spec/c4m-open-questions.md).
<!-- /C4m -->

**CL8 — ENGINE, PARTIAL, `codex/CL8`, relaunch r3 (14–15 October, Moscow).** Both real T128 decisions are answered through original Lua handlers; synchronous GameEvents, bounded AI progress, shared city selection, victories and Locale grouping have final-bundle owner-copy measurements. Demographics.GetMilitaryMight reproduces the exact pending player-hash difference without normalization. Final one-slot regressions: **88 PASS / 0 FAIL / 35 NOT RUN of 123**; the 33 CL7 preparation-failed rows are individually resolved in [CL8 evidence](stand/evidence/cl8-attached-client.json). See [contract](host/core/README.md#cl8) and [report](host/REPORT.md#cl8). Frozen CL6 and client sources are unchanged; full client M3/rendered-context acceptance remains NOT RUN.

**C6h addendum — PARTIAL, ANALYST 14a, `codex/C6h`. Implementers receive `client/spec` only.** [Native world contract](client/spec/c6h-contract.md) and [hashed owner results](client/spec/c6h-world-basis.json): 2 of 5 areas settled, 25 rules (20 resolved/five UNKNOWN), 141 isolated vectors. Native padded XY basis, grid/hex shapes, raster-height arithmetic, camera/anchor projection and normal 3D hover on the Z=12 plane are specified. EuroGiant and the T128 map record both show **166×118, no X/Y wrap**, contrary to the brief's X-wrap assumption. Rome/neighbour XY and constructor/startup matrices are computed; loaded Z and the complete owner camera remain [UNKNOWN](client/spec/c6h-unresolved.md). All seven suite/self-tests pass, inherited 1840/303/1068/191/200/222 and all 117 old vector files are unchanged. No engine/game/client ran; no context or native pixel PASS is added. 18 Ghidra11 passes, REA bundle 107 records saved before close, zero gate waits, no monitor. [C4l handoff addendum](client/spec/c4l-handoff.md#c6h-addendum--native-world-basis-and-the-remaining-loaded-provider), [provenance](client/spec/c6h-provenance.md).

**C4l addendum — PARTIAL, ANALYST 14a, `codex/C4l`. Implementers receive `client/spec` only.** [Handoff for all 32 contexts](client/spec/c4l-handoff.md): 22 recorded causes/dispositions covered, including two correctly deferred NOT RUN children; 54 rules (46 resolved/eight UNKNOWN), 222 isolated vectors. Rich-text grammar/inline geometry, C6 hover/anchors, dynamic GameEvents aggregation/CL bridge, SP services, receiver mapping, owner icon fallback and the Modding second include index are contracted. `Under Construction` correction is DONE with two explicit supersessions and unchanged old vector bodies. Ten rows retain [world/CL/PAK/art-mode dependencies](client/spec/c4l-unresolved.md). All six suite/self-tests pass; existing 1840/303/1068/191/200 counts are preserved. No game/client/engine ran and no new lifecycle/pixel PASS is claimed. REA's 145-record bundle was saved and the session closed; 15 Ghidra11 runs, zero gate waits, no monitor. [Provenance](client/spec/c4l-provenance.md).

**C5b addendum — BLOCKED, IMPLEMENTER 14a, `codex/C5b`, pinned CL6.** M3: **0/5** human actions; strict original-UI loading stops at the first T128 diplomacy decision, whose pending Lua popup/answer bridge is unavailable. No recorded answer is injected. Guarded commands, original action/input routes and the own-window driver are implemented; actual R129→H130 UI execution, client/standalone parity and phase frames remain **NOT RUN**. Full M2 is **95/125**, preserving all C4i 93 and 22 executed addins; M1 707/707, self-test/P2 and SV 915/22/131 remain unchanged. The separate CL5 replay reaches H130, but does not qualify the UI. Next dependencies are pending Lua, synchronous GameEvents, Button color, number formatting and complete city/popup delivery; see [evidence](stand/evidence/c5b-m3.json), [report](host/REPORT.md#c5b) and [gaps](client/spec/c5b-open-questions.md).

**C5c addendum — PARTIAL, ANALYST 14a, codex/C5c.** [Turn-flow contract](client/spec/c5c-contract.md): 56 resolved rule groups, seven UNKNOWN groups, 200 new vectors across seven isolated families. One of five areas is statically settled within its bounded timer scope; popup persistence, global event scheduling, input synchronization and full load/error lifecycle retain [measurement proposals](client/spec/c5c-unresolved.md). Native popup queue/ack, blocker ownership, route-specific modifiers, timer bridge and autosave arithmetic are contracted for C5b/C7b, who receive client/spec only. All original vector totals remain 1765/303/1068/191; all suite/self-tests pass as document checks. No game/engine ran. REA evidence was exported and the session closed; zero gate waits. [Provenance](client/spec/c5c-provenance.md).

**C4j addendum — PARTIAL, ANALYST 14a, `codex/C4j`. Implementers receive `client/spec` only.** [The handoff](client/spec/c4j-handoff.md) supplies all six fresh ArtInfo algorithms and hashed owner results for an explicit scale/count profile; the nine-mod query/action sequences, 22-addin order and source rules resolve **55/59** distinct import/packed collision keys and **374/382** corpus include sites. One all-match include has a known prefix; seven sites and four physical FPK-container winners retain [UNKNOWN proposals](client/spec/c4j-unresolved.md). The new **32 rules / 75 vectors** pass schema validation: default **1840** retains all previous 1765, and 3D/SV/M4 remain **303/1068/191**, with all self-tests passing. Actual graphics mode, the additional include index, native parity and owner HUD pixels remain unverified. No game, client or engine was run; CL6-02/03 remain unavailable as engine providers. [Provenance and limits](client/spec/c4j-provenance.md) distinguish DATA derivations from observations.

<!-- C4i -->
**C4i — PARTIAL, pinned CL6, IMPLEMENTER 14a.** Baseline 30/125 → bound 78/125 → final 93/125 clean lifecycles; 22/22 addins executed, 19 root chunks completed (descendant failures retained). C4: 1607 PASS / 2 FAIL / 231 NOT RUN of 1840, including C4j's 75 new vectors. M1 stays 707/707, self-test and P2 `8f206612…`; SV stays 915/22/131 of 1068. Owner M2 pixels are **NOT VERIFIED**. See [evidence](stand/evidence/c4i-m2.json) and [remaining gaps](client/spec/c4i-open-questions.md).
<!-- /C4i -->

---

**CL7 — ENGINE, `codex/CL7`, 12 October.** Frozen CL6 ledger **82/82 PASS**; final-bundle vocabulary **38/40 groups** with legal/refused native actions and exact standalone replay; localization **338 real calls PASS** against the 435-source audit. `civ5core_player_state` and `civ5core_localize` are additive; the private bundle is `D:\civ5-cl7-20261012\out\cl7`. The final 123-row one-slot matrix is **77 PASS / 33 FAIL / 13 NOT RUN**. The 33 failures are R12 input-preparation errors before native loading; inputs and preflight are repaired, but these native repetitions remain NOT RUN. Both CL4 repetitions pass; the first pre-load failure is retained. Culture bomb/raze, dynamic forms, GP choosers, unavailable Steam statistics and refusal-only journal presence, and regression preparation remain named CL7 limits. See [evidence](stand/evidence/cl7-vocabulary.json), [contract](host/core/README.md#cl7) and [report](host/REPORT.md#cl7). C4i stays on the unchanged frozen CL6 bundle; client sources and C4j work are untouched.
**C4h — PARTIAL, IMPLEMENTER 14a, `codex/C4h`.** All ten native areas were implemented together before fresh M2 generation. Final/repeated T128 and T129 resume: **30/125** clean lifecycles, **22/22** addins actually executed, **11/22** top-level completions; the fixed CL5 baseline was 76/125 (historical attempted-context ledger 77/125). C4: **1522 PASS / 5 FAIL / 238 NOT RUN** of 1765; SV retains 915/22/131 of 1068, M1 707/707 and `8f206612…`. Five actual CL5 command adapters accepted exact native tuples on a disposable T129 copy; policy had no legal candidate. Missing PreGame/hooks/localization/world and other providers remain [named gaps](client/spec/c4h-open-questions.md). The 125/125 target and owner M2 pixel conformance are **not achieved/NOT VERIFIED**; [evidence](stand/evidence/c4h-m2.json) separates execution, repeatability, bounded conformance and coverage.

---

**CL6 — PARTIAL, ENGINE, `codex/CL6`, 11 October.** The private
`D:\civ5-cl6-20261011\out\cl6` bundle returns real T128/T129 dates (`800 BC` /
`775 BC`), adds loaded PreGame reads and native-order combat infos, qualifies
city-screen/semaphore and existing selection/notification/dirty delivery, and
handles two real introductions in one native update one decision at a time
with exact standalone parity. Nine additive exports are in the
[CL6 contract](host/core/README.md#cl6). Six native ArtInfo registries and the
all-nine loaded UI mod/entry-point/include-winner registry remain unavailable
(CL6-02/03); typed SQL rows and descriptor candidates are diagnostics only.
Final one-slot regressions: 49 PASS, zero FAIL, 33 NOT RUN. CL2/CL3/CL4 pass;
R12 and CL5 aggregate qualification remains incomplete (CL6-06). See the
[CL6 report](host/REPORT.md#cl6) and
[bounded evidence](stand/evidence/cl6-hud-providers.json). No original game,
VP patch, client edit, deletion, forced process termination, push or merge. The C4h/CL5
bundle and owner inputs remain unchanged; client HUD acceptance is NOT RUN.

**CL5 — PARTIAL, ENGINE, `codex/CL5`, 11 October.** Additive interactive end turn
returns `pending_decision` on the opening thread, accepts ordinary player_v1
answers and resumes the suspended native stack without a human deadline.
The final x64 bundle passes the canonical engine M3 Library/three-fortify prefix,
all 10 M4 rounds H130→H140 (seven pauses: two diplomatic and five mandatory;
four dialogues including resume), exact standalone observation/gameplay-journal parity, same/fresh-process
v2 UI readback and separate H141 continuation. Native notification, research
free/steal/queue, production flags/queue, unit automation/grouping and choice
handlers are additive; [CONTRACT](host/CONTRACT.md) gives exact tuples.
All 26 command-pair groups and CL2/CL3/CL4 final-bundle regressions pass. The
Final R12 qualification is 46/47 PASS. The six-turn trade-edit retry reaches
T133 but fails on the unchanged processing
deadline; its 57 completed boundaries match standalone, not a full PASS. Unknown/simultaneous diplomacy,
bounded group input, historical text provenance and timer-enabled coverage remain
CL5-01…06; client UI acceptance is NOT RUN. An inherited synthetic timeout test
violated no-kill, and initial cleanup removed empty test directories; no engine
or original game process was killed. See [CL5 report](host/REPORT.md#cl5) and
[bounded evidence](stand/evidence/cl5-interactive-turn.json). No VP patch, client
edit, push or merge; owner-source/copy hashes remain unchanged.

**C7a — DONE for the first ANALYST contract pass under 14a, `codex/C7a`, 11 October.**
[M4 contract](client/spec/m4-ten-turns-contract.md): accepted M3 H130 → H140,
ten UI turns, private save v2, same/fresh-process reload and exact host replay
equality. C7b receives [client/spec only](client/spec/c7b-handoff.md).
49 interaction rows (41 2D / 6 world / 2 3D); 9 new C7 families, 64 rules
(55 bounded resolved / 9 UNKNOWN), 191 schema-validated vectors. Command map:
20 mapped groups (8 provisional R12 extensions), 18 ABI gaps, 7 client and
4 world providers, 2 separate 3D groups. Default/3d/sv remain 1332/303/1068;
all four suite self-tests pass. R12 is pinned, PARTIAL and provisional until
CL4 merge/requalification. Human callback waiting, pending-dialog reads,
remaining choices/automation/notifications and save/reload UI are explicit
[open questions](client/spec/c7a-unresolved.md). No game/core/client execution;
M4 playability and native/Astra conformance are NOT RUN, not a PASS. Owner save
folders remain read-only without the owner's word; every client save write
must use its private directory. [Provenance](client/spec/c7a-provenance.md).

**C4g addendum — ANALYST closure deliverables under 14a, `codex/C4g`.** The address-free [native UI surface](client/spec/m2-ui-surface.json) enumerates 1,458 entries in 63 areas and all 50,746 calls in 435 M2 source identities: 39,096 static ownership resolutions, 3,984 receiver candidates, 7,666 UNKNOWN with proposals. Nine new families add 144 qualified rules, 11 UNKNOWN rows and 433 vectors; default validator 1765, 3D 303, SV 1068 and self-test PASS (schema only). [C4h handoff](client/spec/c4h-handoff.md) groups one implementation pass by native area and names CL/provider dependencies; expected 125/125 contexts and 22/22 executed addins is conditional, not measured. C4f remains 77/125 and 0/22; native behavior and owner pixels NOT RUN/NOT VERIFIED. C4h receives client/spec only; [limits and provenance](client/spec/c4g-provenance.md), [unresolved clauses](client/spec/c4g-unresolved.md).

**C6f — DONE for bounded IMPLEMENTER deliverables under 14a, `codex/C6f`, 11 October.**
`--sv` now shares C4d's qualified CL4 bundle and single Lua. Qualified river
junctions (14), border pieces (76), full-hex fog masks (168), city bases (2)
and unit primitives (6 for 2 representatives) draw over C6d terrain. Picking
is 64/64; own-window clicks select Warrior 1002 via CL4 and move it
(68,32) → (69,32) via CL3, verified from the core. C6: **937/0/131 of 1068**;
M1 **707/707**, self-test and `8f206612…` retained; C4 **181/3/32 of 216**.
For Fable/C4f: all new implementation is `client/src/sv_*`; the sole shared
source hook is the `sv_click.h` include and `svInteract(...)` call in
`m2.cpp` after strategic captures. No host implementation changes. Native
labels, unqualified representatives, route geometry and A6 pixels remain
open: [questions](client/spec/c6f-open-questions.md),
[evidence](stand/evidence/c6f-strategic-layers.json). Native conformance:
**NOT VERIFIED until A6**; inherited HUD failures are unchanged.

**C4f — PARTIAL, third M2 IMPLEMENTER pass under 14a, `codex/C4f`, 11 October.**
C4e exports/options/session, typed controls/data, explicit animation and bounded
HUD provider rules advance capture-clean in-game contexts from 65/125 to 78/125;
including shutdown the final result is 77/125. All 22 addins remain NOT RUN at
`InGame.lua:570`; TopPanel real-number update and notification initialization
retain new named contract/provider frontiers. C4 **407 PASS / 3 FAIL / 59 NOT RUN
of 469**, C6 **345 / 0 / 723 of 1,068**; final M1 **707/707**, self-test and P2
`8f206612…` restored (intermediate failed build/checkpoint retained). T128 and
resumed T129 each have three P2 frames, native values/notifications and control
manifests; raw frame stability is reported separately. No `sv_*`, host
implementation, `main.cpp`, `build.py`, `render.h` or `common.*` edits. Exact CL4
bundle and role boundary retained; no push/merge. Evidence:
[c4f-m2.json](stand/evidence/c4f-m2.json); [next frontier](client/spec/c4f-open-questions.md).
Owner M2 conformance remains **NOT VERIFIED** pending Astra.

**R12 integration — PASS; overall R12 PARTIAL.** Local merge of main `62801c0` into `codex/R12` (`8c57592`), fresh offline 43-civ/two-job bundle. CL2 unchanged caller: 42/42 HUD, eight exact T128/T139 files and unchanged 16 MiB retained-growth bound PASS. CL3 T129/T130 with save/reload and standalone PASS. CL4 bridges, native getters and two-process callback repeat PASS. All 34 unit/build legal/refusal pairs and all 12 original trade cases plus a short Edit check pass with CL4 enabled in core and ordinary host replay; all nine R11 tuples accepted, native hostile assistance 0→−225/no war. Organic continuation stays PARTIAL as previously measured; no new Congress/promotion coverage. Failed integration attempts remain in [evidence](stand/evidence/r12-owner-game.json); [report](host/REPORT.md), [caller](host/r12_cl4_probe.py). Local commits only; no push, original game launch or x86-engine run. Status: `host/work/pipeline/R12/impl-status.md`.

**C6e — DONE for bounded ANALYST deliverables under 14a, `codex/C6e`, 11 October.**
C6f receives `client/spec` only. Forty resolved rules and nine explicit
UNKNOWNs cover unit/city draw consumers, river atlas topology and anchors,
owner borders/colors, full-hex fog masks, grid composition and float32
screen-to-plot picking. Cold-load core memory is limited to per-team
owner/improvement/route; hidden terrain/feature history is not supplied.
Road/rail mesh generation, full unit representative/art-history selection,
native city-label policy/metrics and GPU profile/coverage remain gated.
SV schema: **1,068 = 435 unchanged + 633 new vectors**; default **1,079**
and 3d **303**, all self-tests pass. No renderer/game/core was run; native
conformance remains **NOT VERIFIED**, A6 still awaits Steam restart without
admin. Contracts: [c6e-contract](client/spec/c6e-contract.md); ordered
[C6f handoff](client/spec/c6f-handoff.md); minimal
[A6 additions](client/spec/c6e-unresolved.md) and
[provenance](client/spec/c6e-provenance.md). Local commits `8cc22f4` and
`7087bfa`; the third delivery hash is in the C6e pipeline status.



**C4e — ANALYST, third M2 contract pass under 14a, `codex/C4e`, 11 October.**
[Contract](client/spec/c4e-contract.md) and [ordered C4f handoff](client/spec/c4f-handoff.md)
cover all 149 C4d cold/T129 frontier rows with bounded rules or explicit UNKNOWN proposals.
Eight new families add 75 rules (9 UNKNOWN) and 253 vectors: default 1332,
3d 303 and sv 435 plus all self-tests pass; original vectors are unchanged.
PointerUp=583 closes the early addin statement; typed control/animation methods,
SQL PreReqTech resolution, VPUI support-context creation and callback causes are
contracted. Source winners, session/R12/C6 inputs and A6 owner pixels retain named
gates. C4d's 65/125 context result is inherited, not rerun. C4f receives client/spec
only; no game, engine, client or core was launched. See [limits/provenance](client/spec/c4e-provenance.md).

**C6d — DONE for bounded IMPLEMENTER deliverables under 14a, `codex/C6d`, 11 October.**
The CL3 T129 strategic frame now draws 73 qualified visible terrain plots,
9 features, 20 relief sprites and 12 inherited resource icons at the
**declared test camera** `C6c-declared-C6b-camera-v1`; 71 other visible plots
are offscreen, 2,860 hidden-revealed and 16,584 unexplored plots are omitted.
River supplied-cell UV, grid inset and conditional wonder suppression are
implemented; real river topology stays unresolved. C6: **345 PASS / 0 FAIL /
90 NOT RUN of 435**; M1 **707/707**, self-test and `8f206612…` kept after every
build. Native conformance remains **NOT VERIFIED until A6**. The only shared
renderer edit is one `SvPipeline` friend declaration in `render.h`;
`m2.cpp`, `lua_host.*`, `main.cpp` and `build.py` are unchanged. Fable should
retain C6d's CL3 bundle and named camera input when reconciling C4d's CL4 HUD.
Receipts: `stand/evidence/c6d-strategic-terrain.json`; questions:
`client/spec/c6d-open-questions.md`; ignored owner preview:
`host/work/astra/20261011-c6d/preview.png` (1917x1060).

**C6c — DONE for ANALYST deliverables under 14a, `codex/C6c`, 11 October.**
Normal strategic terrain is now drawable at an explicitly declared camera
on qualified visible plots: six-vertex/four-triangle hex, 222x256 dimensions,
continuous map-space UV, grid inset, ordinary feature/wonder/relief quads and
normal shader/sampler/blend/depth semantics. Added 28 rules (21 bounded resolved,
7 UNKNOWN) and 210 vectors; SV 435, default 1079 and 3d 303 plus all self-tests
PASS for schema/references; analytical checks PASS, native/client execution
NOT RUN. C6d receives **client/spec only**: [contract](client/spec/c6c-contract.md),
[handoff](client/spec/c6d-handoff.md), [minimal A6 plan](client/spec/c6c-unresolved.md),
[provenance](client/spec/c6c-provenance.md). Native restored P2 camera, full
river/route/border/fog topology and cold-load hidden terrain history remain
UNKNOWN; conformance NOT VERIFIED. A6 needs Steam restarted without admin by
the owner, then BASE → CAMERA → missing LAYERS → FOG, reusing captures.
Local commits `fff7fb0` (contracts) and `0e35183` (handoff); this paragraph
belongs to the third report commit, whose hash is in the owner status. No game/engine run, download, push/merge,
memory/disk wait or monitor. [REPORT](host/REPORT.md); owner status
`C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/C6c/impl-status.md`.


**C4d — PARTIAL, `codex/C4d`, 11 October.** The second M2 pass attaches the pinned CL4 UI/framework bridges and implements C4c's bounded rules. **65/125** clean in-game contexts; all 569 selected include chunks complete (four source-selection failures remain), and the TopPanel/NotificationPanel/UnitPanel paired files complete but their init callbacks fail at the next contracted frontier. The 22 addins remain NOT RUN behind `InGame.lua:197`. **C4 181 PASS / 3 FAIL / 32 NOT RUN of 216; C6 135/0/90 of 225; M1 707/707**, self-test and `8f206612…` retained. Two M2 processes produce six identical P2 frames `09cb2cdf…`, identical context ledgers and eight matching native snapshot/observation pairs. `--sv` reaches T129 and preserves read-only checks/resource coverage; real notification delivery exposes `BranchResetAnimation` at NotificationPanel:651. The owner HUD is incomplete; **conformance NOT VERIFIED** without Astra. Gates observed no waits; a shared disk-log append race is retained explicitly and the writer now uses a tested lock. 14a complied; local slice commits only, no push/merge. [Evidence](stand/evidence/c4d-m2.json), [questions](client/spec/c4d-open-questions.md), [README](client/README.md), [REPORT](host/REPORT.md); own preview `host/work/astra/20261011-c4d/m2-owner-1917x1060.png`, owner status `C:\Dev\_Personal\_Mods\civ5\host\work\pipeline\C4d\impl-status.md`.

**C4c — DONE for the ANALYST deliverables under 14a, `codex/C4c`, 11 October; recovered after the disk-full interruption.** All C4b questions have bounded rules or explicit UNKNOWN measurement proposals: six new families, 51 rule groups and 132 vectors; fresh validation PASS 1079 default / 303 3d plus both self-tests, all 947 original default vectors preserved. Provider call/nil rules, Grid auto-size, XML recovery, conditional import/Common indexing, font/icon geometry and shared MapModData identity are contracted. Actual source order/phase and Meter/TextButton pixels remain measured gates; CL4 owns the real core bridges. C4d receives **client/spec only**: [contract](client/spec/c4c-contract.md), [ordered handoff](client/spec/c4d-handoff.md), [A6 requests and unresolved gates](client/spec/c4c-unresolved.md), [provenance](client/spec/c4c-provenance.md). No game/engine run, push or merge; M2 conformance remains NOT VERIFIED.

**C6b — PARTIAL, `codex/C6b`, resumed 11 October after C: filled.** Real CL3 human-active T129, one core/shared Lua; active-team snapshot 19,588 plots, 3,004 revealed, 144 visible. Contracted resource layer: 12 drawn / 17 offscreen / 0 refused of 29 visible; seven extra VP DDS qualified against CL3 DATA, C6a pins unchanged. Other strategic map layers remain undrawn; HUD 24/125. C6 **135 PASS / 0 FAIL / 90 NOT RUN**; M1 **707/707**, self-test and `8f206612…` kept; C4 **68/3/13**, `--m2` explicitly on CL3. Two independent loads and six exact P2 frames `a73c6fed…`; snapshot/observation/legal bytes also repeat. Isolated native path read leaves state unchanged; exact legal move Warrior1002 (68,32)→(69,32) works, stale-turn refusal works; no melee/ranged target, actual selection/picking remains blocked. **Conformance NOT VERIFIED:** diagnostic camera, missing terrain/layers/CL4 bridges and A6 reference. Disk/memory gates and D: run junctions preserve existing DB guards; interrupted run NOT RUN, no artifacts deleted. Shared hooks: common, lua_host, main, m2, build and C3g/C4b drivers; remaining code new sv_* files. 14a complied, local commits only. [Evidence](stand/evidence/c6b-strategic-view.json), [README](client/README.md), [questions](client/spec/c6b-open-questions.md), [REPORT](host/REPORT.md), ignored preview `host/work/astra/20261011-c6b/`. Owner status: `host/work/pipeline/C6b/impl-status.md`.

**CL4 — DONE for engine deliverables, `codex/CL4`, 11 October.** Native scratch Deal, Unit/City/Plot selection, core UI inputs, independent notification/callback stream, renderer-owned minimap request and native client-root framework bootstrap are qualified. Two CL4 processes: 44 snapshot/observation files and both callback journals byte-identical; DLL getters and five standalone replay boundaries PASS. Unchanged CL2: 42/42 HUD, 8 byte comparisons and original lifetime/memory bounds PASS. Unchanged CL3: 52 T129 and 56 complete T130 byte comparisons PASS. Use `host/work/cl4/qualified-bin-4/`; large evidence is behind the D: run junction. C4d still needs R12 command/notification input routes, a renderer-provided minimap resource and resolution of the absent `VPUI_loader`; full unchanged HUD/M2/M3 acceptance is NOT RUN. [ABI and C4d frontier mapping](host/core/README.md#cl4), [evidence](stand/evidence/cl4-core-bridges.json), [REPORT](host/REPORT.md); full status: `host/work/pipeline/CL4/impl-status.md`.

**CL3 — DONE for engine deliverables, `codex/CL3`, 11 October.** Additive commands/legal queries, bounded turns, native event queue and save v2 pass: T128→T129 plus a complete scripted T129→T130 round, fresh-core reloads and identical standalone-host observations. CL2 unchanged caller: 42/42 HUD and 8 snapshot/observation byte comparisons PASS; both deadline controls PASS. Native events: 43854/79568; zero unsupported entries. Client M3/UI acceptance and original-exe event mapping remain NOT RUN. No client edits. [ABI](host/core/README.md), [evidence](stand/evidence/cl3-turn-in-process.json), [REPORT](host/REPORT.md); full status: `host/work/pipeline/CL3/impl-status.md`.

**S1b — DONE for steps 1–5, codex/S1b, resumed 11 October after reboot.** Isolated C++/D3D11 S1-3D-v1: **303/303**, scene audit PASS for small/heavy at P2 and 1080p; eight repeatable lossless captures and actual GPU skin readback (all 50 heavy palettes). M1 **707/707 kept** and three exact `8f206612…` frames; M2 NOT VERIFIED (absent). Added 3,531 source lines + 1,282 reused unchanged; EXE 1,306,624 bytes, full own+VC90 assembly accounting 3,078,756 bytes; cold/no-op/incremental build medians 27.421/0.087/3.434 s under concurrent load. No new external dependencies. Relaunch memory gates 225 checks/zero waits; prior interrupted waits retained separately. 14a complied, protected sources/spec unchanged, local commits only. **S1d campaign NOT RUN; smoke timing NOT VALID — interference; stack NO DECISION.** [Evidence](stand/evidence/s1b-cpp-scene.json), [README](client/s1/README.md), [REPORT](host/REPORT.md), [native UNKNOWNs](client/s1/OPEN-QUESTIONS.md). Owner status: `C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/S1b/impl-status.md`.

**C4b — PARTIAL after the 11 October reboot, `codex/C4b`.** Real CL2 x64 core loads T128/player0/map166x118 in the client and attaches the same CL2 Lua root before contexts. 24/125 in-game contexts complete cleanly, ToolTips separate. C4 68 PASS / 3 FAIL / 13 NOT RUN; M1 707/707, self-test and P2 `8f206612…` kept. Two fresh loads reproduce the context ledger and three stable own P2 frames `f4ecd397…`, with empty world and partial XML/default HUD. First frontier: 67 UI.GetScratchDeal failures; public ABI lacks Deal/object/callback bridges. Source-order, minimap, event, control-raster and Astra gates remain; conformance NOT VERIFIED. Interrupted run is NOT RUN; original stop commit kept; unfinished questions reviewed and completed. 14a complied, local commits only. [Evidence](stand/evidence/c4b-m2.json), [report](host/REPORT.md), [questions](client/spec/c4b-open-questions.md), own ignored preview `host/work/astra/20261011-c4b/`. Full ledger/status is the authorized main-worktree `host/work/pipeline/C4b/impl-status.md`.

**C5a — first M3 contract pass delivered, ANALYST under 14a, `codex/C5a`, 11 October.** C5b receives **client/spec only**: [one-turn acceptance](client/spec/m3-turn-contract.md), [action inventory](client/spec/m3-turn-actions.json), [command map](client/spec/m3-command-map.json), [ordered handoff](client/spec/c5b-handoff.md), [questions](client/spec/c5a-unresolved.md) and [provenance](client/spec/c5a-provenance.md). 109 action groups: 88 2D-complete / 21 world-dependent; 205 command rows: 15 bounded mappings / 176 ABI gaps in 12 groups / 6 client and 8 map providers. Eight C5 families contain 60 rule groups (40 CORPUS, 1 DATA, 11 BINARY, 8 UNKNOWN) and 156 new vectors. Schema/reference checks: 947 default and 303 3D PASS, both self-tests PASS; all original 791+303 vectors byte-identical. Acceptance separates L128 load, R129 resume and H130 after one human turn; fortify, UI state, notification and production-flag gaps still block the canonical script. Strategic-map choice remains the owner's. Eight bounded static UI passes, memory waits 0. No game/engine/client run; runtime conformance NOT RUN. Overall qualification PARTIAL; documentary pass complete. See the top C5a section in [REPORT](host/REPORT.md); owner status: `host/work/pipeline/C5a/impl-status.md`.


**C6a — PARTIAL for native strategic-view compatibility; first ANALYST pass delivered, `codex/C6a`, 11 October.** The M3 map contract is the strategic view under decision 62. [Contract/P2 acceptance](client/spec/sv-contract.md), [C6b handoff](client/spec/c6b-handoff.md), [command map](client/spec/sv-command-map.json), [A6 capture plan/open gates](client/spec/c6a-unresolved.md), [provenance](client/spec/c6a-provenance.md). Seven new C6 families: 67 rules (31 CORPUS, 3 DATA, 20 BINARY, 13 UNKNOWN), 225 vectors schema-validated; existing 791 C2/C4 and 303 S1 vectors and their 84 contract/vector files unchanged. Conditional closure: 415 files / 20,016,423 bytes, including 337 DDS; ArtDefine_StrategicView has 274 rows. Command map: 52 routes, 3 bounded CL3 mappings / 26 command gaps, plus four engine-provider requests. Twenty bounded native evidence areas; 9 memory gates, 0 waits, MAXMEM 3G. 302/302 original identities rechecked unchanged. No game/engine execution or A6 captures; native behavior, repeatability and pixels NOT RUN. C6b receives client/spec only; C5a turn ownership and C4b implementation files untouched. Local commits only, no push/merge; full status: `C:\Dev\_Personal\_Mods\civ5\host\work\pipeline\C6a\impl-status.md`.

**S1c — DONE for authorized implementation/accounting, `codex/S1c`.** 303/303 actual vectors PASS (0 FAIL/ERROR/SKIP), scene audit and P2/1080p captures PASS. Final fresh-directory EXE repeats 303/303 and the identical heavy P2 PNG. Stock Bevy GPU skinning/direct instancing exercised; 50 distinct heavy palettes, exact 76,274 / 2,502,244 Vulkan GPU primitives. Three cold/five no-op/five incremental builds PASS; medians 1080.719 / 0.941 / 39.278 s, all NOT VALID — interference. Disk-full attempt retained; recovery preserved all file hashes. Own code: 4,012 new + 1,139 reused lines; EXE 121,854,464 bytes; 301 resolved Windows packages. BV1 unchanged: 189 PASS / 1 original promotion FAIL, 728 loader PASS, partial menu preserved. S1d NOT RUN, stack NO DECISION; native UNKNOWNs and full M1 acceptance gap remain. 14a complied; local commits only. [Evidence](stand/evidence/s1c-bevy-scene.json), [README](client-bevy/S1-README.md), [limits](client-bevy/S1-OPEN-QUESTIONS.md).

**C3g — DONE for the declared-profile provider checkpoint, `codex/C3g`, 10 October.** 45/45 eager contexts and 707/707 actual vector outcomes PASS (0 FAIL, 0 NOT RUN); 96/96 includes, 47/47 callbacks, ToolTips separate. Diagnostic-free 41/45: EULA plus 12 hidden-map text diagnostics remain explicit; provider failures 0. SQLite REAL stays double; both EUI color vectors pass unchanged. Options SMTP presence-only cache, DATA map previews, computed mod eligibility and cold LoadMenu enums close all seven contexts. Final P2 `8f206612…` is byte-identical to C3f. Owner M1/Astra source/GPU/pixels NOT VERIFIED; deferred update/cloud/save/commit callbacks NOT RUN. 14a complied, memory gates passed, no push/merge. [Evidence](stand/evidence/c3g-m1.json), [questions](client/spec/c3g-open-questions.md), [REPORT](host/REPORT.md); owner status: `host/work/pipeline/C3g/impl-status.md`.

**C3f — PARTIAL / P2 FAIL, codex/C3f, 10 October.** All six rendering handoff steps executed: **648 PASS / 2 FAIL / 0 NOT RUN of 650**, all 169 C2e additions pass. Three stable own P2 frames `8f206612…`; RMSE 24.274441 → 3.312341, px>2 577881 → 261563; all seven menu-label offsets zero. Expansion2/PC selects BaseGame XML; ordinary parents no longer clip ornaments/separators, GridButton caption draws last. Contexts unchanged 38/45, includes96/96, callbacks40/40; two GAMECORE float32 failures remain C2f scope. Native source/Common-art and GPU PIPELINE/BC1 questions remain open; no alpha/gamma/blend tuning. Memory gates 238, waits 29×60 s, no kills; 14a complied, local commits only, no push/merge. [Evidence](stand/evidence/c3f-m1-pixels.json), [questions](client/spec/c3f-open-questions.md), [REPORT](host/REPORT.md); full owner status: host/work/pipeline/C3f/impl-status.md.

**CL2 — DONE for the engine slice, `codex/CL2`, 10 October.** `civ5core64.dll` now opens the x64 VP core in the caller process and attaches its real native libraries to a caller-owned shared `r1_lua` state. T128/T139 probe: **42/42 values match fresh host; 34/34 available R11 values match**, four fields per save NOT RECORDED historically. Two close/reopen cycles PASS: retained growth 7.57 MiB within the predeclared 16 MiB bound, closed handles 131/131. Final load times 19.986/16.244 s; private samples 195366912/207290368 bytes. All 17 x64 patches unchanged/PASS; four normal-host snapshots are byte-identical to baseline. 448 memory gates, zero waits. [ABI/integration](host/core/README.md), [evidence](stand/evidence/cl2-core-in-process.json), [REPORT](host/REPORT.md). Close caller Lua before core; one owner thread/core/state. Deep registration allocation failure remains FAIL/exit78. Full unchanged HUD and M3 are NOT RUN; client callbacks/commands/turn integration remain. Client files untouched; local five-deliverable commits only, no push/merge; full IDs in owner `host/work/pipeline/CL2/impl-status.md`.

**C3e — PARTIAL, `codex/C3e`, 10 October.** All 481 vectors have actual outcomes: **479 PASS / 2 FAIL**; all 91 new C2d vectors pass. Fresh closure is **38/45 complete**, 37 diagnostic-free, 40/40 invoked callbacks and 96/96 includes; ToolTips is separate. InStrategicView restores color component tables, but Rome/minor retain float32-vs-decimal mismatches without changed expectations. Seven contexts stop at the eager Options SMTP setter, non-Lua map preview, nonempty CanEnableMod status or LoadMenu's GameTypes global. [Questions](client/spec/c3e-open-questions.md), [evidence](stand/evidence/c3e-m1.json), [REPORT](host/REPORT.md). Final own P2 hash `fda8f35d...` is unchanged versus C3d; owner M1 acceptance/pixels NOT VERIFIED. No draw/layout/clip/sampler/text-placement change. Memory gate: 210 checks, 46 waits of 60 s, minimum admission 6284.375 MB; no kills. Final self-test and 47 Python tests pass; the earlier callsite self-test failure and its fix are retained. Frozen DATA preserved despite live drift. 14a complied; local step commits only, no push/merge. Full per-route ledger and commit IDs are in owner `host/work/pipeline/C3e/impl-status.md`.

**C3d — PARTIAL / P2 FAIL, codex/C3d.** Nine measured discrepancy investigations, zero pixel discrepancies closed: 577881 px >2, RMSE 24.274441; six labels -24 px, Exit -8 px. Added actual draw/layout observations and fixed 45-region comparison; all ten own triplets match A4c byte for byte. Each rebuild ran 390 vectors: 387 PASS / 3 unchanged GAMECORE-exposure FAIL. Concrete own clipping cause established for separators and outside ornaments, but native clip inheritance is uncontracted; other source/caption/raster questions are in [c3d-open-questions](client/spec/c3d-open-questions.md). No guessed offsets, source substitutions or tolerance changes. [Evidence](stand/evidence/c3d-m1-pixels.json), [REPORT](host/REPORT.md), progress in `client/out/c3d-progress.md`; labelled previews ignored under `host/work/astra/20261010-c3d/`. 14a complied; no game/engine/Computer Use/Firaxis inspection. Local commits only; full final IDs, checks and memory gate counts in owner C3d status.

**A4c - PARTIAL / FAIL, 10 October, `codex/A4c`.** P2 3834x2120 / logical 1917x1060 is rendered through new `--physical`; default 3840x2160 PNG is unchanged. Three own/reference frames are each stable. Unshifted/unmasked comparison: max255, RGB RMSE24.274441, 577881 pixels >2/255. Six labels are 24px high, Exit 8px high; version bounds match. Nine measured findings quantify top ornament, trims, six missing separators, layout and sampling/color for C3d. All 390 vectors ran: 291 PASS / 99 FAIL, identical to untouched launch main; C3c was not read or touched, so all-PASS requirement remains unmet. AA rim NOT APPLIED; native source/provider/geometry gates unverified. Memory gates49, min7776.914MB, zero waits; one own-DLL-lock build attempt retained then retried successfully. 14a complied: no game/engine/Computer Use, private analysis, Firaxis binaries or .env. Five local commits only, no push/merge; complete IDs in owner A4c status. [Evidence](stand/evidence/a4c-m1-comparison.json), [C3d discrepancies](client/spec/a4c-c3d-discrepancies.md), [REPORT](host/REPORT.md); PNGs/previews remain ignored.

**A4b — PARTIAL / NOT VERIFIED, 10 October, `codex/A4b`.** Computer Use restored; owner-authorized launcher → Mods/Next → Back/Back → ordinary MainMenu captured, then Exit/Yes completed with 0x0 and no game/launcher remaining. Three lossless reference PNGs are identical (`a331d009…`), actual client **3834×2120**, DPI144, scale2, version1.0.3.279. Three own C3b-profile captures are identical (`7f1a77cf…`) at **3840×2160**, exit2/202 diagnostics each. Contract viewport gate stops cross-client metrics/diff/offsets; no resize, crop or tolerance relaxation. Own top ornament/frame trims/separators visibly differ; preview is illustrative only. Exactly six profile output paths relocated; protected hashes 6/6 unchanged. A small compare-report status defect fixed with a synthetic regression; both tools self-tests PASS. Extra capture memory gate did not pass: after nine minutes of waits, sequential screenshot capture was classified lightweight; heavy build/launch/own/comparison gates passed. Native source/provider/geometry/AA/current-vector gates remain unverified. [Evidence](stand/evidence/a4b-m1-reference.json), [REPORT](host/REPORT.md); ignored PNG/preview directory `host/work/astra/20261010-a4b/`; final full commit IDs in owner `host/work/pipeline/A4b/impl-status.md`. Local commits only; C3c untouched.

**C3c — PARTIAL, `codex/C3c`, 10 октября; стек C++/Win32/D3D11 по решению 37.** MainMenu shown и RestoreUI завершились. Общая M1-приёмка PARTIAL: 22/45 paired-контекста завершены, 21 без диагностик; 23 paired и 24/96 include не завершились. Векторы 387 PASS / 3 FAIL во всех 25 семействах; прежние 291 PASS сохранены. Loader 728 PASS. Диагностики 202→123. Три стабильных кадра побайтно совпадают с C3b. SetCivNames 3/3 и EUI ResetCache 20/20 завершились; Map.GetPlot не достигнут благодаря правильному cold-menu guard. Новая граница: InStrategicView/цветовые векторы, Locale.ToLower/Compare/GetSupportedLanguages, tooltip setters, BuildInstanceForControlAtIndex, Path и EULA Unicode; последующие Options audio/language NOT RUN. Именованный DATA+runtime fixture, owner parity NOT VERIFIED; stores только копии, записей 0. Порог памяти ≥6144 MB соблюдён: 210 проверок, 12 ожиданий по 60 s, минимум допуска 8078.10 MB. 14a соблюдена: без analyst artifacts/Firaxis binaries/.env/game/engine и изменений защищённых входов; A4b не затронута. Девять локальных коммитов по порядку handoff, без push/merge; self-review, не независимая приёмка. [README](client/README.md), [evidence](stand/evidence/c3c-m1.json), [REPORT](host/REPORT.md); полный статус — owner `host/work/pipeline/C3c/impl-status.md`.

**A4 — BLOCKED / NOT VERIFIED, 10 October, `codex/A4`.** Computer Use native pipe failed on three attempts including a session reset; the original game was not launched. Offline client build succeeded; three 3840×2160/scale-2 M1 frames are byte-identical (`7f1a77cf…`), exit 2/202 diagnostics each. All 291 vectors PASS; two stdlib capture/comparison tools and synthetic checks delivered. Steam PrintWindow capture works; BitBlt returned black, retained as a failed test. No reference, original profile/provider/source/rect assertions, pixel difference or label offsets are established; AA rim NOT APPLIED. Protected hashes unchanged, no game/launcher remains, no push/merge. [Evidence](stand/evidence/a4-m1-reference.json), [REPORT](host/REPORT.md); owner pipeline status at `host/work/pipeline/A4/impl-status.md`. Resume the authorized game route only with working Computer Use.

**C3b — первый видимый кадр получен, M1 PARTIAL, `codex/C3b`, 10 октября.** Неизменённые FrontEnd/MainMenu Lua дошли до кадра C++/Win32/D3D11: промышленный фон, логотип BNW, семь кнопок и версия 1.0.3.279; 3840×2160, scale 2. Все **291/291 вектор в 21 семействе**, включая promotions-expired, **728 loader checks** и **38 Python tests** PASS; 13 DDS pixel-decode остаются UNSUPPORTED. Все 45 eager-контекстов попытаны, 26 не завершились; **575→202 диагностики**, полная таблица 27 меток сохранена. Следующий scope: OptionsManager, PreGame.LoadPreGameSettings/GetCivilization, Game/Map + DB/GameInfo, LuaEvents и оставшиеся text/locale UNKNOWN. Providers используют объявленный synthetic profile; stores — копии под client/out, записей при инициализации нет. Это результат реализации, не reference acceptance. 14a соблюдена; игра/engine не запускались, analyst artifacts/Firaxis EXE/DLL/.env не читались; Bevy и защищённые входы не менялись. Memory gate ≥6144 MB перед каждым compile/link и shader compile: 180 проверок, минимум 13084.14 MB, ожиданий 0. Только локальные коммиты, без push/merge; self-review, не независимая приёмка. [README](client/README.md), [C3b evidence](stand/evidence/c3b-m1.json), [REPORT](host/REPORT.md); полный статус — owner `host/work/pipeline/C3b/impl-status.md`.

**BV1 — PARTIAL, `codex/BV1`, 10 October; comparison delivered, no stack decision.** Bevy 0.20.0/Rust GNU cold/warm builds **452.956/0.781 s**, binary **101,492,224 bytes**; 416 locked/298 downloaded crates, **39.854 MB** archive payload. All builds passed the 8192 MiB commit gate without waits, jobs=4. Final Vulkan/RTX 3060 Ti startup **1.716640 s**, 300-frame median **6.249650 ms**, private memory **693,553,152 bytes**; existing C3 re-measured **0.766928 s / 20.943750 ms / 309,121,024 bytes** (C3 includes Sleep(16), not a GPU-throughput comparison). D3D12 also rendered an identical PNG. Same C3 frontier: **189 PASS/1 FAIL**, **728 loader PASS**, pixel decoding UNSUPPORTED for 13 DDS samples; **2,282-node tree and 95-chunk Lua trace equal**, same 575 diagnostics. PNG is background plus warning, no buttons/logo: UI.GetVersionInfo and UI.CheckForCommandLineInvitation still block unchanged startup. C++/D3D11 stays working until owner decision. [Assessment](client-bevy/ASSESSMENT.md), [evidence](stand/evidence/bv1-bevy-spike.json), [report](host/REPORT.md). 14a complied: no analyst/Firaxis binaries/game/engine/C2b access, protected-input changes, shared-toolchain writes, kills, push or merge. Owner pipeline status is the only persistent outside-tree output; an initial synthetic ETW test fixture used OS Temp, was removed, and the test was corrected to ignored out. Downloads have URL/SHA256. Self-review only; original-client acceptance, gamecore FFI and map/43-civ work NOT RUN.

**C3 — PARTIAL, `codex/C3`, 10 October.** Offline own C++/Win32/D3D11 AMD64 client builds and captures 3840×2160 at scale 2. The unchanged XML tree and all 45 eager Lua contexts are attempted; **M1 is not achieved**: UI.GetVersionInfo and UI.CheckForCommandLineInvitation lack supplied contracts/defaults and fail loudly. The PNG shows the installed industrial background plus diagnostic text, **no menu buttons/logo**. Contract vectors **189 PASS / 1 FAIL** (promotion function blocked), native C1 loader checks **728 PASS**; 13 DDS samples remain pixel-decode UNSUPPORTED despite header PASS. Missing log: **575 entries / 27 distinct labels**, finite startup coverage. [README](client/README.md), [C3 report](host/REPORT.md), [evidence](stand/evidence/c3-m1-spike.json). 14a complied: no analyst artifacts or Firaxis binaries read, no game/engine, installation, protected-input changes, download, push or merge. Owner status is the sole outside-tree write. Self-review only; reference capture/comparison and M3 gamecore coverage NOT RUN. Additional public provider/Instance/bridge contracts are needed.

**R11 — PARTIAL, 10 октября, `codex/R11` (локально, не слито).** Реальная копия Europe Giant/20 цивилизаций проходит финальный x64/43-civ sweep:42 файла/41 SHA, все требуемые load-стадии PASS, медиана20.664с. Два независимых T128→138 (112 команд) и T139→152 (29 команд; первые10 ходов24) совпадают во всех девяти PATHS и журналах на каждом ходе. v2 T149 дважды загружен: T149…152 равны прямому прогону. Среднее полного цикла B1: T128≈58.3с/ход, T139≈16.7с/ход; память реальной партии ≈200→414MiB PrivateUsage хоста на139/149, не чистый DLL heap и не вычитаемая часть памяти CL1. R-CL1-02 закрыт явным continue_mission с прежним strict guard; сохранённый BUILD_ROAD наблюдается до завершения. Исправлены callbacks/дипломатия/registry и точный proof возврата культуры за проигранное чудо; два VP-патча: четвёртый аргумент Great Diplomat и восстановление Worlds.EstimatedNumCities132 вместо0, которое убирает деление на ноль T136. R11-11 освобождает временные ICvGame/Player-обёртки; память замерена при одинаковых девяти PATHS и игровых журналах; calls.jsonl между сборками отличается добавленными ReleaseGameCoreLock. Открыты R11-04 Accept/counteroffer и R11-09 враждебный ответ; события/Конгресс/повышения как обязательный выбор в этих окнах не достигнуты. Один ранний ошибочный probe через inherited containment завершил свой host — нарушение сохранено; финальный owner-game использует EOF без kill. 17/11 source patch checks,18 исторических x64 процессов,6 Rust unit+100 protocol и75 Python PASS; один NOT RUN и один исторический expected failure не названы PASS. [Evidence](stand/evidence/r11-owner-game.json), [варианты и отказы](stand/evidence/r11-blockers.json), [отчёт](host/REPORT.md), [контракт](host/CONTRACT.md); точные коммиты обоих репозиториев — в owner R11 impl-status.md. Игру/x86 не запускали, не устанавливали; защищённые входы/пины целы, без push/merge. Self-review, не независимая приёмка.

**CL1 — PARTIAL, 10 октября, `codex/CL1`.** CL0-сессия T129→139 разобрана: **340 client-only внешних C++ входов** (35 классов, **3 014 082,4 вызова/раунд / 33 641,640/с**) и **591 дополнительный Lua binding** из 626 наблюдавшихся; UI-контексты счётчики не различают. Все 4982 записи имеют totals/дельты; пять контрольных + 78 периодических карт памяти: PrivateUsage **2571,645→2620,281 MiB**, крупнейший блок **759,438→596,938 MiB**. Live heap gamecore по дрейфующим счётчикам не измерим. Копия `613bc25e…` на B4 x64/43 civ отказала с exit 78, `FDataStream::Read.string_length [5648,1868963955,50291095]`. Самый поздний загрузившийся fallback среди проверенных копий — **T42**, **177,527 MiB PrivateUsage** (10 живых мажоров/3 ГГ, другой состав и ход). После двух ходов **NOT RUN**: интерактивный guard фиксирует изменение Worker moves при отказе end_turn, batch тоже отказывает (`1 skips, 1000 presses`). Все отказы сохранены, guard'ы не менялись; исходную T129-партию и fallback вычитать нельзя. [Таблица решений и отчёт](host/REPORT.md), [evidence с sha256](stand/evidence/cl1-client-session.json), [проект §8l для Fable](host/work/pipeline/CL1/plan-8l.md). 10 модульных тестов PASS и сверка сырых счётчиков/хешей; self-review CL1/Ponytail, без выбора А/Б. CL1 не запускала игру, не устанавливала DLL и не меняла код клиента/движка; только локальные коммиты. Исторические записи V3/CL0 ниже описывают их прежнюю стадию подготовки.

**R10 — engine changes measured, overall PARTIAL, `codex/R10`.** Save v2 now preserves the real missing builder assignments plus R8's proven caches/lifecycle/UI fields; two fresh Huge43 continuations pass all nine PATHS and both complete DLL writers (ordinary and expanded v2) at all 12 checkpoints. Final cache-restoration gate: PASS. Official x86 reproduces scores 2171→2161 and 1535→1525 in both reloads (clean exits); its straight run reaches 105 then retains the R4-07 teardown crash. Three separate VP patches fix espionage append (x64 + Austria x86), trait initialization and80-entry team reset; S1/S6/M2 byte repeats pass. Fixed32-bit CvGame name hashes load owner47 completely. Rivers remain visible-only; new citizen-needs/city getters preserve old economy meanings. Both final x64 builds, Python/Rust and native B3 controls pass; final six-scenario stand.test_real: PASS. B4's eight supported recipes repeat; M1 remains turn44 outside20..40 and S4 remains approved skip. The historical R1 NULL-Text assertion still fails against the R4 contract. One early x64 full-journal run was killed by the inherited600-second runner timeout: explicit constraint violation/FAIL retained, no foreign/game process killed. No installation/game/download/deletion/push/merge; old pins and protected files unchanged. [Evidence](stand/evidence/r10-engine.json), [report](host/REPORT.md), and owner `host/work/pipeline/R10/impl-status.md` contain exact commands, bytes, commits and limits. Self-review only.


**V3 — DONE, 9 October, `codex/V3`: verified V1+V2+V3 x86 installation candidate, not installed.**
Candidate: `C:\Dev\_Personal\_Mods\civ5-v3\host\out\v3\CvGameCore_Expansion2.dll`; SHA256 `4e861bb0b31298ed325902d7437535fdb715d7e5fda1b2fd5949c5be9dc43d37`.
VP `8b854145820fb2317dd708da78350f06d9eb37dd` adds only the R9 unit-name getter fix to V2: `.c_str()` of the live table entry or NULL.
I386 native control V2 FAIL / V3 PASS; real x86 named-unit triple: V2 0/3/0 truncated Lookups, V3 0/0/0.
Eight V2 scenarios ×3 batch + ×3 Rust, 14 full/final diagnostics, three Austria/tail loads, 12 trait-cache processes,
V1 raw repeatability and every retained V2 candidate semantic checkpoint/gameplay journal PASS; all nine x64 patches apply.
After installation at closed game, unique unit names can no longer be corrupted by reuse of this freed temporary buffer.
Nothing changes in save format or load semantics; already corrupted saved names are not repaired.
Fable installs after acceptance: game closed, previous V2 DLL retained as `.bak-v2-07c7374c` alongside the file (preserve existing backups), record SHA256 in `mods/hashes.json`.
Rollback with game closed: rename that V2 `.bak-v2-07c7374c` back to `CvGameCore_Expansion2.dll`.
V3 did not touch the installed game or create its backup. [Evidence](stand/evidence/v3-name-lifetime.json),
[upstream PR text](mods/upstream/unit_name_lifetime.md), top [report](host/REPORT.md).
Exact checks/commands and commits: `C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/V3/impl-status.md`.
Self-review only; no x64 rebuild, original-client launch, push or merge.
**CL0 (`codex/CL0`) — headless preparation ready; original-client session NOT RUN.** Final I386/LLVM19/43-civ measurement DLL: `host/out/cl0/CvGameCore_Expansion2.dll`, SHA256 `81e258bd9ce510a6910318b2491d92c211cf653cc93bdace71f390bed63e52dc`, build ID `cl0-fc377593-20261009-r2`. Dedicated VP commits `b775e937` (unchanged lifetime prerequisite) and `cef5fa8e` (instrumentation), based on V2 `fc377593`. The measurement patch is outside the unchanged nine production patches/order. Two fresh V2 and two fresh final-CL0 x86 processes have identical nine PATHS at ten checkpoints and identical gameplay journals. The ten-turn headless baseline observes 180 external C++ entries, 51 Lua bindings and one export; markers 1–10 and shutdown are present. Tiny-map turn-zero PrivateUsage: x86 CL0 198.832 MiB; x64 R9 105.660 MiB, with different dependency profiles, so this is not a client-memory prediction. See [combined evidence](stand/evidence/cl0-client-surface.json), top [REPORT](host/REPORT.md), and the exact [Fable/Astra procedure](host/work/pipeline/CL0/game-session.md). Fable must install/restore separately; Astra alone launches the owner's game, measures menu/load/turns 1/5/10 and saves under the new name `astra-cl0-20261009`. No game installation or launch occurred in CL0; no fork is selected or built. The requested status is at `host/work/pipeline/CL0/impl-status.md` and the explicitly authorized main-tree status path. Self-review only, not independent acceptance.

R9 (`codex/R9`) — DONE: R7-01 was measured inside VP's `CvUnitEntry::GetUnitNames`: it returns a destroyed temporary `CvString` buffer, which `std::string::_Copy` reuses and overwrites with a leading NUL while constructing the consumer's local name. The sanitizer then removes that NUL. The owner-approved conditional VP exception is used for the one-getter [lifetime patch](host/vp_unit_name_lifetime.patch), returning the live table entry's `c_str()`; apply it to the private VP source before rebuilding. Before: 3/13 fresh 50-turn processes affected, 51 truncated Lookups. After: 0/13; two additional full 50-turn journals are byte-identical (6,558,900,509 bytes each), all nine PATHS agree at 51 checkpoints, kept sizes at 40/50 agree, and six unchanged pin scenarios ×3 pass. Exact native ownership controls fail before/pass after. Both 173-TU AMD64 builds complete. [Evidence](stand/evidence/r9-name-key.json), top [report](host/REPORT.md), and [contract](host/CONTRACT.md) record hashes, pointers, process counts and limitations. No save/load code or protected-input changes; no game/x86 launch, download, deletion, installation, push or merge. Raw-state byte identity and save/load remain outside this proof. Ponytail self-review, not independent acceptance.
**B5 — DONE, 9 October, `codex/B5` (rule commit `73ded0b`).** The mandatory-only promotion rule (§8f) passes the loaded Austria copy in two fresh x64 processes: 30 turns / 176 commands each, identical journals. `play.py` writes a verified v1 at turn 5; two fresh continuations each play 30 additional turns to 35 / 180 commands, also identical. All four fog audits PASS, zero refusals, clean exits; no new R-B5 request. The x64/Rust profile was copied read-only from R6 after source/hash comparison. Corrected combat/combat native B3 and 25 pure tests PASS; no real models. Preliminary 600-second timeout failures are retained; accepted pairs use 1800 seconds with N/K unchanged. Full hashes, commands and scope: [B5 evidence](stand/evidence/b5-loaded-b1.json), top [REPORT](host/REPORT.md), and `host/work/pipeline/B5/impl-status.md` (also written to the owner's requested main-worktree status path). R8 remains NOT RUN. Local commits only, no push/merge.
**R8 - PARTIAL, 9 October, codex/R8.** Commit0 passes both x64 builds, six historical fixtures and merged R6/R7 checks. Native v1 diagnostic history is implemented and qualified: two fresh Huge43 and combat reloads are byte-equal immediately in all nine PATHS. First raw difference is replay-message byte5712; seven espionage vectors double43->86 (category3). Actual danger-cache preservation fixes movement101; longest-trade-map preservation fixes gold105 and gives nine-PATH equality100..105 in two fresh reloads. Lifecycle/order preservation gives complete DLL-byte equality immediately100. Wonder flavor, UI selection and boredom-cache controls remove their measured continuation differences. Remaining first field at101 is player22 builder route score, byte24479951 (plot8344:2171/2161); player38 also differs, with worker Homeland state0/10. Preserving the Homeland update flag does not fix it. Raw continuation remains FAIL, category5; no category4 acceptance. Probe-free rollup and a measured uninitialized-trait constructor fix are isolated controls, not promoted DLL changes. Exact R9 lifetime patch is a recorded research dependency. Findings, final control results and reproduction: [REPORT](host/REPORT.md), [evidence](stand/evidence/r8-reload.json), [R8 tools](host/r8/README.md). No game/x86 launch, protected-file changes, downloads, deletions, push or merge. Owner pipeline status is the sole authorized outside-worktree write.

R7 (`codex/R7`): performance measurements complete; integration PARTIAL because inherited `host.cpp` has duplicate `GameplayEraChanged` outside R7 scope. On the explicit preserved R4 host, uninstrumented Huge/43 turns 41–50 improve 10.208 → 2.611 s/turn with recorded, differing load. Every 50-turn run matches all nine PATHS at 51 checkpoints; O2 and rejected cache each pass six historical scenarios × three processes. Recommend the separate R7 profile (every 10 + final, summary/persistent) with the existing O1 default. O2 is semantically qualified but speed gains vary; counter cache was rejected after paired results reversed. Default interval 1 and O1 remain. Per-item measurements, binary hashes, limitations and candidates: [REPORT](host/REPORT.md), [evidence](stand/evidence/r7-perf.json). R7-01 is an unresolved category-5 name/localization truncation in original O1 and one cache repeat: nine PATHS match but serialized size differs by one byte. No full-state reproducibility claim. R6 integration and long-game reload determinism remain NOT RUN. No game/x86 launch, protected-file changes, deletions or push.
**R6 — PARTIAL, 9 October, `codex/R6` from `8e45df3`; local commits only.** Commit 0 fixed the merged duplicate `GameplayEraChanged` and retained both callback journals. Both full 173-TU x64 builds and the final 43-civ/standard host rebuilds PASS. Events now expose native legal localized options and accept `event_choice`; exact Sonnet step-80 movement refuses before a native detour, then skip/save work. Native nonzero unhappiness/yield comparisons, x86/x64 article parity, Congress proposals and both friendship responses PASS. Diplomacy keeps the enclosing turn pending and preserves all Rust completion guards; both answers also pass after loading a v1 checkpoint. Six historical scenarios (46 x86 engine processes), 31 play tests, Rust 4+94, big-game/pins and native B3 frozen-state tests PASS. B1's two journals match through 14 turns, then mandatory promotion blocks the unchanged policy: >=30 turns is NOT PASS and no promotion rule was added. The unchanged historical native fault test fails because its settler/warrior stacking move is legal even on Commit 0. Casimir is classified as an unsupported older layout with a measured pregame four-byte shift; exact legacy-field identity remains unknown. Other diplomacy, including measured state 12, and clean budget exhaustion during a pending dialog remain gaps. Evidence and limits: [R6 loaded play](stand/evidence/r6-loaded-play.json), top [report](host/REPORT.md), [contract](host/CONTRACT.md), and owner's `host/work/pipeline/R6/impl-status.md`. No binary analysis or provider calls; an implicit Git promisor-fetch attempt failed DNS and downloaded nothing. This is self-review, not independent acceptance.

**R4 iteration 2 — PARTIAL, 9 October, `codex/R4`.** Fresh repaired x64 runs reach 100/105 with clean exits; all nine paths match each other and official x86 at 101 checkpoints (0–100). Registry input is derived and hashed. R4-09 was a pre-existing x86 readiness-refresh omission, fixed without repinning. The x64 turn-zero treasury underflow is fixed as category 3 with a separate profile. Save100 → load →105 executes, and two reloads repeat exactly, but gameplay diverges from uninterrupted play at 101; deterministic save/reload remains FAIL. Official x86 completes 105 then crashes in teardown; no OOM or turn ceiling was established. Isolated 41–50 means: x64 8.50 s versus x86 1.84 s, with flags unchanged. Full tables, classifications and evidence: top [host/REPORT.md](host/REPORT.md) and [r4-big-game.json](stand/evidence/r4-big-game.json). Commits and remaining work: owner's `host/work/pipeline/R4/impl-status.md`. No deletions; cleanup retains the final three runs. Local commits only.

**B4 — PARTIAL, iteration 2, 9 октября, `codex/B4` от merged `04fd679`.**
R6 закрыл R-B4-01; x64 пересобран из ветки (173 VP TUs), Rust — offline. Получены 10 v1
состояний с observation/rendered/meta: все native load/audit и single-decision PASS; 7 byte-repeat
PASS, S1/S6/M2 FAIL (14/22/17 байтов блока team 3, причина не установлена). S1 опирается на
видимые coast/hills/resources/terrain, river gap остаётся R-B4-02; S4 пропущен по разрешению,
S5 — pop 4 с поселенцем. M2 — ход 20, пять технологий. Единственный discovery-рецепт даёт
второго поселенца на ходе 44; кандидат проверен, но вне диапазона 20–40 и не опубликован.
Owner 0030/0042 вошли в библиотеку; 0047 отказал `Read.short_read [39866909,4,1]` до observation;
astra загрузился с audit PASS, но без единственного pending decision. Оригиналы/копии целы.
Ни один загруженный save не потребовал event_choice: event-26 path в B4 NOT EXERCISED.
41 focused tests PASS; полный library suite FAIL по M1 и трём raw repeats. Host/build/runtime/B1,
guards/pins/исходные fixtures не менялись; моделей, игры, x86, push/merge не было.
Таблица, SHA256 и команды: [states README](stand/bench/states/README.md),
[evidence](stand/evidence/b4-states.json); статус: `C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/B4/impl-status.md`.

**V2 — DONE, 9 октября, `codex/V2`, кандидат V1+V2 не установлен.**
`C:/Dev/_Personal/_Mods/civ5-v2/host/out/v2/CvGameCore_Expansion2.dll` (I386, 43 civs), SHA256
`07c7374c43cc7d81d8651190901b290d730f87f54671c577c5173424e29a7fde`. Десять V1-инициализаций + обе R2-правки; четыре неперекрывающихся
патча, x86 source equality и полный x64 apply-check PASS (x64 rebuild NOT RUN). Исторический
`stand.test_real`: 2 метода, 62 процесса, без skips, PASS; V2 отдельно прошёл ту же полную матрицу:
48 batch/Rust + 14 full/final, исходные девять PATHS/журналы и raw map/support/players PASS без stock-исключения.
Австрия 6/6, ещё 3 x86 tail-пробы: `m_abHasMet[64..79]` нули, активные байты сохранены. Испания
(`TRAIT_SEVEN_CITIES`) и Рим: по 3 save/load-пары, флаги восстановлены из сохранённых массивов,
массивы побайтно равны. P15 trace проверен исторической DLL; в установочном кандидате его нет.
Для уже запущенной игры — никаких изменений. После будущей установки владельцем новые/reset-объекты
получат V1-инициализацию; существующие сейвы сохраняют игровые значения, кроме канонизации двух групп
служебных байтов R2: хвостов team-флагов и трёх derived trait-флагов. Баланс/ИИ не меняются; прочий старый
V1-мусор в сейвах не исправляется. Откат при закрытой игре: переименовать прежнюю `.bak` обратно
в `CvGameCore_Expansion2.dll`; установка и создание `.bak` здесь не выполнялись.
Все x86-запуски ожидали чужие процессы. Игра, сохранения владельца, пины, fixture/reference/vp-src,
policy и fake_host не изменены; скачиваний/push/merge нет. Evidence: `stand/evidence/v2-state-fixes.json`,
`host/work/v2-inputs.zip (ignored, sha256 f8bf4583a02c5b5f…)`, верх `host/REPORT.md`; локальные коммиты — в
`C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/V2/impl-status.md`. Это self-review, не независимая приёмка.

**B3 — DONE (fake-server qualification), 9 октября, `codex/B3` от `6f9afa4`.** Семь пунктов —
отдельными локальными коммитами: статический cache breakpoint, frozen probes без отправки команд,
plan до 300 символов при K=4, model/boundary с исходными причинами, метрики повторов, operating point
и обязательный `--mixed` для разных настроек, `--preflight` с одним count/messages и clean close.
62 pure/fake теста PASS; одна загрузка копии v1 на скопированном R5 x64 — audit PASS, host exit 0,
0 игровых команд, сейв и наблюдение не изменились. Финальный probe CLI: три model ID × три canned
ответа, 18 loopback запросов, одинаковые байты входа/префикса, canary scan PASS, без нового движка.
Реальные модели/экономия кэша/native preflight — NOT RUN, расходы провайдера $0; `.env` не читался.
B1/guard/engine/VP/fixtures/pins не изменены, игра/x86/download/push/merge не запускались.
Неоднозначные отказы остаются unclassified; local legality не обещает принятие движком. Старый
round-1/2 replay не поддерживается новым config v2. Команды и пределы: B3 в `stand/bench/README.md`,
`stand/evidence/b3-harness.json`, верх `host/REPORT.md`; подробный статус с коммитами —
`C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/B3/impl-status.md`. Приёмка владельцем NOT_ASSESSED.

**R5 iteration 2 — PARTIAL, 9 октября, `codex/R5` от `2571892`.** x64 и Rust реально собраны;
R-H1-03/04/05 прошли native проверки: измеренная замена research/production, точный delayed decay,
individual policy, project/process, Survivalism I из legal list, ranged attack и structured refusal
на занятую клетку с последующим skip/save. Austria v2/shared audit и play save → reload → 3 хода PASS;
H1: 10 ходов/63 команды, побайтно равные журналы. B1 с неизменённым `decide`: два свежих процесса,
по 5 ходов/26 команд, одинаковые журналы и clean close; обязательное событие 26 не даёт выполнить
30-ходовую приёмку. R-H1-02: 6979 native getter comparisons PASS, но ненулевое unhappiness ещё
не получено; часть yield entries тоже оставалась нулевой. Rust 4 + 86 PASS, Python 85/32 skipped,
целевые 46 PASS, точная real H1 regression PASS; gated `stand.test_real` — шесть сценариев PASS.
Коммиты: `5921eb7`, `886f910`, `cc9308d`, `6005b44`, `70f9708`, `7d824b4`. Ограничение x86 было
нарушено автозапуском legacy unittest без gate и остановкой собственного host в hang-тесте;
этот запуск исключён из приёмки, последующая real suite прошла с gate. Чужие процессы не тронуты.
Два дополнительных x64 запуска с полным trace завершены runtime по таймауту; успешная пара B1
отдельна. Игра не запускалась, protected fixtures/pins/tests не ослаблены, push/merge/download нет.
Точная выполненная команда, профильные хеши и ограничения: верх `host/REPORT.md`,
`stand/evidence/r5-loaded-play.json`; внешний статус —
`C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/R5/impl-status.md`. Owner acceptance NOT_ASSESSED.

**B2 iteration 2 — DONE (fake qualification), 9 октября, `codex/B2`.** x64 пересобран из ветки
через `host/build_x64.py`, шесть существующих VP-патчей reverse-check PASS; toolchain и Lua cache
использованы без скачиваний. Native unittest PASS: 3 хода реального B1 + malformed/out-of-choices,
HTTP 429, настоящий отказ `move destination not applicable`, byte-exact replay и budget stop.
Отдельный CLI `--agent llm --api-base <fake>`: 10 реальных x64 ходов, 63 команды B1,
replay побайтно равен (`aaef5e786a86af86…`). Все 7 зачётных x64 сессий прошли observation audit,
host exit 0 и canary scan; 49 Python тестов PASS. Новые хеши отличаются от старого R2 final-trace:
ветка включает save-v1/save-count `e66cf00`, сборочные PE/PDB/time поля; подробное сравнение в evidence.
30-ходовая оценка по размерам реальных renderer/K=4 prompt текстов (`ceil(UTF-8 bytes/4)`, cache-write,
без cache hits): Haiku $0.067603, Sonnet $1.352062,
Opus $2.704125; это token proxy, точная Claude токенизация/мышление/кэш ещё
не измерены. Реальные модели **NOT RUN**: команды владельца — Haiku medium, Sonnet medium, Opus low;
Fable исключён. B1 rules/allowlist, guards/pins/fixtures неизменны; `.env`, game/x86/API не трогались,
spend $0, push/merge нет. Evidence: `stand/evidence/b2-live.json`, верх `host/REPORT.md`, сохранён
`host/work/b2-native-tests.json`; команды/лимиты/коммиты — reference `host/work/pipeline/B2/impl-status.md`.

**H1 — PARTIAL, 9 октября, `codex/H1` от `d228245`.** Готов минимальный Python/stdlib терминальный
клиент `stand/play/` на том же Rust transport/journal, только `player_v1` v2 и приватная en_US база.
Запуск из `C:/Dev/_Personal/_Mods/civ5-h1`:
`python stand/play/play.py --host host/out/x64-final-trace/civ5host64.exe --fixture tiny_map.lua --player 0`.
x64 пересобран из источников ветки с существующими R2-патчами. B1 и финальный scripted stdin:
10 ходов, 63 команды, побайтно равный журнал `a6eab066…`, город/выбор research/production/end turn
и save v1 PASS; checksum/сжатие/turn/player/identity проверены, reload не заявлен. Реальный отказ
движения в воду показан с причиной, повтор не отправлен, следующая команда и clean close/save PASS.
36 Python + 9 Rust interactive fake PASS. Владелец ещё не играл; каждому сеансу копируется пять
вопросов из `PLAYTEST.md`, ответы не вычисляются. R-H1-01 блокирует Austria/v1 load в observation mode;
R-H1-02 — отсутствующие orders/growth/economy поля; R-H1-03 — смену незавершённых research/production;
R-H1-04 — individual policy/project/process actions. R-H1-05: реальный ход на занятую клетку завершил
host ошибкой effect-check без сейва; клиент теперь отказывает занятым целям до отправки, нужен
nonfatal preflight в R без ослабления guards. Полная приёмка H1 не завершена. Ничего не установлено
в игру; host/VP/Rust guards, fixtures/pins/reference не менялись, game/x86 не запускались, push/merge нет.
Evidence: `stand/evidence/h1-play.json`, верх `host/REPORT.md`; controls/limits: `stand/play/README.md`.
Итоговый локальный коммит и заявки — `C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/H1/impl-status.md`.

**R2 — DONE в объёме итерации 3, 9 октября, `codex/R2`.** Начальный чистый HEAD = main:
`8737a60`; реализация `e66cf00`, только локальные коммиты. Austria: batch **3/3** и Rust session **3/3**
на финальном `host/out/x64-save-final`: execution, все девять semantic PATHS, callback-журналы,
required original-client projection и P15 trace/conformance/repeatability — PASS.
Map и support побайтно равны оригинальным сейвам на 9/9 checkpoints каждый; game/teams/players
и whole-state original conformance остаются **PARTIAL**, категория 4, без обещания полного равенства.

Свой save v1 готов: `--save-out <new-file>` на final checkpoint; `--mode load --save <file>` читает
v1 либо прежний `.Civ5Save`. Header фиксирует версии/хеши runtime, host, DLL, DB, text, fixture,
правила/моды, ход/игрока и ссылку на commands journal; payload — настоящие потоки DLL + zlib.
Три независимые тройки save на ходу 1 → load и ход 2 → непрерывный ход 2 (**9 свежих процессов**):
все девять semantic PATHS равны сразу после загрузки и после хода; resave/ancestry PASS.
24 native decoder + 4 publication + 20 stream checks, 9 pure stand tests и живой отказ при неверном
ходе в корректно checksummed header — PASS. Найдены и исправлены uint32/size_t64 counts в pregame
и 14 espionage writers (категория 2); прежние неудачные попытки сохранены.

Оставшийся блокер итерации: **нет**. Ограничения: проверен названный turn-1/turn-2 сценарий, без
предшествующей combat/city-damage истории host; cross-build/architecture migration не поддержана,
journal/parent saves нужны для replay. Шесть new-game сценариев предыдущей итерации остаются
квалификацией их записанного бинарного профиля, а не новыми прогонами этого профиля.
VC90 x64 CRT (`MSVCR90.dll`, `MSVCP90.dll`) — Windows WinSxS 9.0.30729.9635, не поставляется сборкой;
актуальные пути/хеши проверены. Документация: `host/CONTRACT.md`, `host/save_format.md`.

Начало 06:13:37 UTC, квалификация завершена 06:54:36 UTC, лимит 09:13:37 UTC. Игра/x86 engine/Cargo
не запускались; 3,090 защищённых файлов, исходные бинарники и main не менялись. Compile jobs: 1,
скачиваний/push/merge нет. Evidence: `stand/evidence/r2-save-v1.json`, верх `host/REPORT.md`;
внешний `host/work/pipeline/R2/impl-status.md` содержит итоговые локальные коммиты. Это self-check.

**R2 — PARTIAL; iteration 2 DONE, 9 октября, `codex/R2`.** Начальный HEAD = main: `c02216fe`.
Коммиты реализации: `d7ea9df`, `c8dcf44`, `b3a8501`, `e24a1ce`, `fd2728e`, `0a34c20`, `4aa90a4`, `ed67377`; только локальные.

- `tiny_map_move_turn` (batch): 3/3 полных PASS.
- `tiny_map_move_turn` (Rust session): 3/3 полных PASS.
- `tiny_map_city_five_turns` (batch): 3/3 полных PASS.
- `tiny_map_city_five_turns` (Rust session): 3/3 полных PASS.
- `tiny_map_policy_completion_plot_init` (batch): 3/3 полных PASS.
- `tiny_map_policy_completion_plot_init` (Rust session): 3/3 полных PASS.
- `tiny_map_worker_farm` (batch): 3/3 полных PASS.
- `tiny_map_worker_farm` (Rust session): 3/3 полных PASS.
- `tiny_map_combat_promotion` (batch): 3/3 полных PASS.
- `tiny_map_combat_promotion` (Rust session): 3/3 полных PASS.
- `tiny_hill_two_city_fifty_turns` (batch): 3/3 полных PASS.
- `tiny_hill_two_city_fifty_turns` (Rust session): 3/3 полных PASS.
- `austria_skip_turn` (batch): 1/1 полных PASS.

Объем итерации 2: DONE; полный мандат R2: PARTIAL (свой save format v1 еще не готов).
Austria: execution/pins/required original-client projection/direct P15 trace PASS; map/support равны на 3/3 checkpoint, whole-state PARTIAL.
Граница: No remaining blocker within iteration 2. Full R2 remains PARTIAL: own save format v1 is not implemented or qualified; Austria whole-state conformance remains PARTIAL beyond the required projection.
Фактические профили DLL и все неуспешные попытки сохранены; pins, fixture save и original-client bundle не менялись.
CRT: `MSVCR90.dll` и `MSVCP90.dll`, VC90 x64 `/MD`, версия 9.0.30729.9635 из
`C:\WINDOWS\WinSxS\amd64_microsoft.vc90.crt_1fc8b3b9a1e18e3b_9.0.30729.9635_none_08e2c157a83ed5da\`.
Manifest запрашивает 9.0.21022.8, установленная SxS policy выбирает указанную версию; сборка DLL не распространяет.
Игра/x86 engine не запускались; Cargo, push и merge не выполнялись. Подробности: `host/REPORT.md`, `stand/evidence/r2-x64-play.json`.

**R2 iteration 1, 9 октября — PARTIAL, `codex/R2`.** Код `7617cb8`, `b6ed37d`, `06f6738`, `5754697`.
tiny_map_move_turn (batch): PASS; tiny_map_city_five_turns (batch): PASS; tiny_map_policy_completion_plot_init (batch): PASS; tiny_map_move_turn (Rust session): PASS; tiny_map_city_five_turns (Rust session): PASS; tiny_map_policy_completion_plot_init (Rust session): PARTIAL. Legacy CLI тоже 3/3 PASS. Полные тройки совпадают с неизменными x86 semantic pins;
semantic snapshots и callback-журналы повторяются. Закрыты различия категорий 1/2/3; VP patch — 8 hunks.
Stopped at the reserved manual execution deadline (03:15:32 UTC), within the three-hour limit. No additional scenario was launched. Rust policy has one complete PASS and one explicitly timed-out, unqualified repeat. Граница: Qualification/time boundary, not an unresolved code symbol: finish three fresh Rust policy processes, then worker_farm, combat_promotion and tiny_hill_two_city_fifty_turns. Austria import and save format v1 remain deferred. Austria и свой save format отложены.
Игра/x86-движок не запускались. Нарушение границы: offline Cargo обновил ignored `.global-cache`
соседнего `civ5-p2-rust`; tracked дерево осталось чистым, дальнейших сборок с этим CARGO_HOME нет.
Evidence: `stand/evidence/r2-x64-play.json`, верх `host/REPORT.md`; это self-check, не независимая приёмка.

**V1, 9 октября — DONE, `codex/V1`.** Разобраны 149 кандидатов: 115 без явной инициализации,
18 хвостов массивов, 16 несериализуемых предупреждений; 10 исправлены, 135 категория 4,
четыре сетевых/replay-поля категория 5 с отдельными следующими пробами. Аудит: 141 класс,
3 065 ссылок сериализации; LLVM19 clang-tidy 172 TU, семь pure-тестов PASS. Патч
`host/vp_state_init.patch` — десять присваиваний с причинами, включает plot-init; source commit
`8bf6999f` в `C:/Dev/_Personal/_Mods/civ5-vp-v1` (`codex/V1`), реализация `4e4341f`.
DLL `host/out/v1/CvGameCore_Expansion2.dll` (I386, ≤4 jobs), SHA256
`08310d6397e54d9ecc6fa26866cdd55a0a3b29213abea5c8dd8bc1253ccf4014`.
Before: три stock-сценария ×3 PASS; исторический map FAIL не воспроизвёлся в единственной серии,
raw players расходился. After: все восемь ×3 PASS execution/исходные pins/raw map; raw players
тоже совпал во всех checkpoints. Исключение STOCK_MAP_DEFECT для fixed DLL не требуется и оставлено
без изменений. Полный `python -m unittest stand.test_real -v`: два метода PASS без skips,
62 процесса (48 batch/Rust +14 full/final) на исторических stock/plot-init/P15; V1 отдельно
проверена через копии метаданных с её SHA, без изменения семантических ожиданий. Австрийский эталон
не менялся. В полном suite stock city batch воспроизвёл raw-map FAIL (одна тройка); тест
принял его через прежний STOCK_MAP_DEFECT. У V1 все 24 повтора строгие PASS.
Факты/команды/ограничения — `stand/evidence/v1-state-init.json`, исходный аудит и логи —
`stand/evidence/v1-state-audit.zip`, upstream-текст — `mods/upstream/vp_state_init.md` (PR не открыт).
Старые сохранения не очищаются; побайтовая стабильность всего game/teams не заявлена. Игра не
запускалась; process gate соблюдён, защищённые входы не менялись, push/merge не выполнялись.

**R3, 9 октября — PARTIAL: интерактивная приёмка и pins PASS, финальная регрессия FAIL.** В `codex/R3`:
`1682c76` stdio `--interactive`, `074e7c8` engine-backed choices/mandatory v2, `809dc27` terminal с
фактами движка, `de5b664` подключение B1, `d7c49b4` аудит закрытых observer-слотов. Два свежих эпизода
`stand/bench/r3-1`, `r3-2`: по 30 ходов, 187 команд, 0 отказов, конец `turn_limit`, terminal `alive`,
побайтно одинаковые step-журналы (`367d574f…`). Отдельный реальный отказ research с причиной позволил
продолжить ту же сессию: found и close PASS. 12 файлов v1 побайтно совпали с прежним host. Исходные
49+7+10 Rust fake и новые 9+5 PASS; 40 Python boundary/agent/stand и 35 прежних runner/pins/diagnostics PASS. Все прежние guard'ы сохранены;
пины/фикстуры не менялись. Перед каждым x86 запуском tasklist; открытая игра и чужие x86-прогоны
ожидались, игра не запускалась. `stand.test_real`: один serial-запуск, 1 PASS/1 FAIL без пропусков, 48 fixed-action
прогонов с execution/pins PASS и 14 full/final контролей PASS; все 62 запуска прошли tasklist gate.
FAIL на строке 76: stock `tiny_map_city_five_turns`, между batch/session отличаются только
`state_hash.map` в 9 снимках; существующее исключение для stock покрывает повторы внутри режима,
но не межрежимную проверку. Эталоны и проверки сохранены, повторный real-запуск не делался.
Доказательства — `stand/evidence/r3-interactive.json`, верх `host/REPORT.md`; реальные победа/поражение
не проверены, ограничения прежних gameplay guard'ов остаются. Только локальные коммиты, без push/merge.

**B1, 9 октября — PARTIAL, ветка `codex/B1`, реализация `1848955`.** Добавлены детерминированный Python-агент,
проверка точных ключей/типов до передачи входа процессу и `stand/bench/run_episode.py`, использующий существующий
stand/Rust для bootstrap. 30 тестов PASS (17 новых + 13 session/observation). Эпизоды `stand/bench/b1-1` и `b1-2`
с N=30/K=12 и `--observe-players 0,1` закончились `stuck` на ходе 0: по 0 отправленных команд агента и отказов
host, побайтно одинаковые журналы остановки. В каждом три успешные checkpoint-only Rust-сессии; это **не приёмка
30 ходов**. Буквальный запрет чужих ID останавливает передачу уже начального легального контакта варваров 63
(нужно уточнить, разрешены ли видимые/встреченные чужие сущности `player_v1`). Независимый блокер: Rust заранее
читает весь `--actions`, внешнего пошагового входа нет. Заявки треку R: R-B1-01 интерактивный Rust observe/act/close
с сохранением guard'ов; R-B1-02 видимые варианты research/production/policy; R-B1-03 явный terminal/defeat.
Host/VP/Rust, фикстуры и пины не менялись; перед каждым x86 запуском проверен tasklist, игра не запускалась.
Доказательства и полные SHA — `stand/evidence/b1-bench.json`, ограничения — `stand/bench/README.md`, верх
`host/REPORT.md`. Политика отказа: завершить эпизод, без повторов/случайного автодействия. Живой LLM не запускался.

## История: handoff 2026-10-09 (R1 iteration 4: локальная, DONE)

**R1, итерация 4 — DONE до DoGameStarted; локально codex/R1, код b7e08f1, VP 91fe5e6.** Реальный x86 Database-пробник установил контракт отсутствующего именованного столбца: numeric=0, bool=false, text=NULL, GetValue(int&) пишет 0; геттеры ставят error 25, HasColumn=false/ColumnPosition=-1 не меняют ошибку. Имена чувствительны к регистру, Step/Reset не ломаются; 56 случаев / 566 шагов x86/x64 совпали. Адаптер сохраняет каждый missing-column marker; удалены недоказанное folding и лишний VP guard TradeRouteInvulnerable. Также измерены named Localization references, Count и integer SelectAt; реализованы реальные Analyze/memory stats, FLua references/protected calls и aligned allocation. Общие Lua DLL и /MD CRT устранили воспроизведённые межмодульные аварии; x64 IAT больше не обрезает адрес callback. Два свежих финальных процесса: exit 0, DoGameStarted, побайтно одинаковые summary-журналы (65,720 записей, 3,625,768 событий, SHA256 f11c34a7891cc996563857a05bf29235cc9ee689df69a721f05594699b55909a). Следующего unsupported на пути R1 нет; 223 оставшихся символов сохраняют abort-only поведение. Шесть native-проверок и финальный --db-read PASS; 672137 consumer и 1489075 host x86-токенов совпали с baseline. Семь VP hunks с причинами, reverse-check PASS. Игра/x86-движок/Rust не запускались; x86 были только библиотечные пробы. Защищённые входы и другие worktree не менялись, main — только заказанный ignored impl-status.md. Evidence/все отказы и аварии — верх host/REPORT.md и stand/evidence/r1-x64-init.json. Без push/merge. Следующая веха — отдельный R2: настоящий ход и импорт сейва; сейчас они не проверены.

**История: проверка Fable 2026-10-09 (игра закрыта):** финальные бинарники R1 прогнаны дважды — журналы идентичны (103 947 записей,
`29d90d00…`), `Bind(int,int)` пройден, следующий отказ — `Localization::Lookup(const char*)`;
`stand/evidence/r1-x64-final-check.json` в версии `cf8dc82` (текущий файл уже описывает итерацию 3). Слито в `main` по решению владельца. Отправной точкой итерации 3 был адаптер `Lookup`
по реально запрашиваемым ключам (мандат §4). Решение владельца 9 октября: изолированные x64-прогоны во время его игры разрешены; запрет x86-движка/стенда/Rust-сессии
во время игры остаётся (мандат §0 п. 9).

## Состояние

**A1 (Astra, 9 октября, вечер) — DONE:** игра с установленной DLL V1+V2 загружается и играет (3 хода, сейв, выход 0); YnAEMP U1
подтверждён в игре (20/20 из TSL Европы); новая запись playlog; Lua-ошибки классифицированы в плане §0 п.17 (одна —
доисторический дефект v25, кандидат U2). Статус и парсер сейва: `host/work/pipeline/A1/impl-status.md`.
**B2, раунд 1 живых моделей — сделан (9 октября, Fable).** Haiku 5.5 medium / Sonnet 5.5 medium / Opus 5.5 low сыграли
10 / 9 / 25 ходов за $0.05 / $1.02 / $4.53 и все упёрлись в три отказа подряд: повышение разведчика вне поддержанного списка
(R-H1-04) и повторные приказы после `skip` (R-H1-02). Fable 5.1 через API не запускается (решение владельца). Запуск:
из worktree с x64-профилем `python stand/bench/run_episode.py <имя> --agent llm --model <id> --effort <уровень> --turns 30
--max-usd <N> --env-file C:\Dev\_Personal\_Mods\civ5\.env`; ключ `CLAUDE_API_KEY` в `.env` (в `.gitignore`), replay —
`--replay <каталог>`. Evidence `stand/evidence/b2-live-round1.json`; каталоги `host/work/b2-round1/`. Раунд 2 — после R5.

- **Работа идёт вручную по мандату** (`civ5-plan.md`, «Мандат» §0–§10): Codex делает → Fable принимает → merge по
  результату. Конвейер/автослияние приостановлены; очередь пуста.
- `main` = `origin/main` (9 октября ~02:30): слиты B1 (`901ca92`), U1 (`ef4b84a`), **V1** (`b6d9f49`), **R3** (`58cb224`).
  На `main` пересобраны `runtime/target/debug/civ5-runtime.exe` (`08ea580a…`) и `host/out/civ5host.exe`; fake-наборы
  session/state-guard/observation/interactive/observation_v2 — OK.
- **R3 (интерактивная граница) — готово.** `session --interactive`, `player_v1` v2 (`choices`/`mandatory`/`terminal`
  из геттеров движка, v1 байт-в-байт), аудит скрытой информации расширен. B1-агент сыграл два эпизода по 30 ходов,
  187 команд, 0 отказов, одинаковые журналы (`stand/evidence/r3-interactive.json`). Единственный FAIL в `test_real` —
  stock-дефект `state_hash.map` на `tiny_map_city_five_turns` по пути batch-vs-session (`stand/test_real.py:76`), который
  `STOCK_MAP_DEFECT` не покрывал; с DLL V1 причина исчезает.
- **V1 (аудит неинициализированных полей VP) — готово.** 149 кандидатов: 10 исправлены (`host/vp_state_init.patch`:
  `CvPlot::m_iFreeMoveAcross`, `CvPlayer::m_iTotalArtsyAid`, три флага `CvPlayerTraits`, `CvPlayerCulture`
  opinion/ideology ×3, два поля уведомлений), 135 — категория 4 с причинами, 4 — категория 5. С DLL V1 все 8 сценариев
  × 3 процесса повторяемы по сырым `state_hash.map` **и** `players`; полный `test_real` PASS. DLL:
  `C:\Dev\_Personal\_Mods\civ5-v1\host\out
1\CvGameCore_Expansion2.dll` (`08310d63…`), дерево `civ5-vp-v1`,
  PR-текст `mods/upstream/vp_state_init.md`. Архив аудита — `host/work/v1-state-audit.zip` (`3adbd3e5…`, вне git).
  **Установка в игру — по явному слову владельца** (§0 п.8): одной заменой вместо plot-init.
- **R1 (x64-ядро)** — итерация 4 идёт (`codex/R1`, не слита): инициализация прошла `CvGlobals::Init`, здания,
  handicaps, дошла до `CvPolicyEntry::CacheResults`; блокер — чтение отсутствующей колонки `RouteBuilderCostMod`
  (есть только в коде DLL) → измеряется контракт Firaxis для отсутствующих именованных колонок на x86, затем x64.
- **U1** — YnAMP TSL-пул установлен в активный v25 (патчи `mods/patches/`, `.bak`, хеши в `mods/hashes.json`); в игре
  не проверено. «Двойная панель» — это встроенный Score List игры (Options → Interface → Score List), не дефект.
- x64-хост (R10, 15 патчей) загружает реальные сейвы владельца: T128 и T139 (Европа Giant, 20 цивилизаций) за 20 с, unsupported нет — с summary-журналом (`CIV5_R1_JOURNAL_SUMMARY=2`); с полным `calls.jsonl` загрузка не укладывается в 40 минут.
- **Трек C (свой клиент, решение 27):** C0 — каталог API UI-фреймворка exe и XML-схема (`client/spec/ui-*.md/json`, 3797 записей, 41 тип контролов, 30 семейств UNKNOWN для C2); C1 — инвентарь ассетов, контракт fpk, форматы DDS/ggxml/ANI, замыкание M1/M2 (`client/spec/asset-*`, `fpk-*`, `texture-*`, `ui-asset-closure.*`); инструменты `client/tools/*.py` с тестами; сырые дампы C0 в `host/work/c0-catalog-raw.zip`. C2 (контракт M1) идёт.
- Установленная игра: DLL `4e861bb0…` (V1+V2+V3, поставлена 10 октября по слову владельца, проверена в игре A3; измерительная DLL CL0 `81e258bd…` стояла только на время сессии 02:11–02:5x и возвращена, квитанции в `host/work/pipeline/CL0/game-session/` — `host/work/pipeline/A3/impl-status.md`, playlog `stand/playlogs/2026-10-10-000519.md`; прежняя V1+V2 `07c7374c…` → `.bak-v2-07c7374c`, `23fb48dd…` → `.bak-23fb48dd`, официальная `65b26615…` → `.bak`; откат — переименовать при закрытой игре), `TopPanel.lua` исправлен (`1161b88f…`,
  `.bak`), три файла YnAEMP v25 исправлены (хеши в `mods/hashes.json`). Сессии владельца — `stand/playlog.py`.

## Что лежит вне git (нужно для реальных прогонов)

| Что | Где | Хеш |
|---|---|---|
| stock DLL (установленная = `toolchain/out`) | `C:\Dev\_Personal\_Mods\civ5\toolchain\out\CvGameCore_Expansion2.dll` | `23fb48dd…` |
| plot-init DLL (`host/vp_plot_init.patch`) | `C:\Dev\_Personal\_Mods\civ5-vp-runtime\clang-output\Release\CvGameCore_Expansion2.dll` | `eb49c208…` |
| P15 trace DLL (`host/vp_trace.patch`) | `C:\Dev\_Personal\_Mods\civ5-vp-p15\clang-output\Release\CvGameCore_Expansion2.dll` | `05e6743a…` |
| эталон оригинального клиента (Австрия) | `stand/runs/p15-reference-bundle/` (`provenance.json` kind `independent-original-client`, `decision.log`) | см. REPORT.md P1.5 |
| fixture-сейв Австрии | `stand/runs/20261007-162151-load-1/AutoSave_Initial_0000 BC-4000.Civ5Save` | `664f4120…` |
| Rust 1.99 portable | `C:\Dev\_Personal\_Mods\civ5-p2-rust\runtime\toolchain\rust` (`cargo` не в PATH; сборка — `runtime/README.md`) | — |
| собранный клиент (из текущего `main`) | `runtime/target/debug/civ5-runtime.exe` (сборка: `runtime/README.md`, portable cargo) | — |
| базы | `host/work/modded.db`, `host/work/localization.db` | `91a08161…`, `38fcd7bb…` |
| SQLite 3.7.17 amalgamation (архив, sqlite3.c, sqlite3.h) | `toolchain/sqlite-3071700/` | `022ef41b…`, `38286d91…`, `d00d21c5…`; полные пины и URL в `host/x64_probe.py`, команда загрузки в CONTRACT |

`stand/runs/` — с 9 октября junction на `D:\civ5-runs` (на C: было 100 ГБ за два дня: каждый прогон копирует обе базы).
Чистка 9 октября: удалены 1473 каталога без ссылок; оставлены 126 — `p15-*` (эталон Австрии), fixture-сейв
`20261007-162151-load-1`, каталоги из provenance пинов и всё, на что ссылаются evidence/ревью/HANDOFF (список —
`host/work/runs-keep.json`). `host/work/`: удалены мои `*-review-fable*`/`*-review-probes*` и `runtime-state-validation/`
(старый checkout; воспроизводимо из git); `p3x/final-native`, `p34-*`, `r1/` сохранены.

## Команды

    python host/build.py                                   # хост, LLVM19 + SDK7.0/VC9, как DLL
    python -m unittest stand.test_stand stand.test_pins stand.test_diagnostics stand.test_decision_trace stand.test_session stand.test_city stand.test_policy stand.test_work stand.test_combat stand.test_multi_city stand.test_observation -v
                                                           # pure + реальные P0/P1 (test_stand.RealEngine), ~2 мин
    set CIV5_REAL=1
    set CIV5_DLLS=<stock>;<plot-init>;<p15>
    set CIV5_AUSTRIA_REFERENCE_DIR=stand/runs/p15-reference-bundle
    python -m unittest stand.test_real -v                  # все 8 сценариев: 3 batch + 3 Rust, full vs final-only, ~12 мин
    set CIV5_SESSION_REAL=1 & set CIV5_CITY_REAL=1
    python -m unittest stand.test_session.RealSession stand.test_city.RealCity -v            # негативные сессии, stock
    set CIV5_SESSION_DLL=<plot-init> & set CIV5_POLICY_REAL=1 & set CIV5_WORK_REAL=1 & set CIV5_COMBAT_REAL=1 & set CIV5_DEVELOPMENT_REAL=1 & set CIV5_OBSERVATION_REAL=1 & set CIV5_POLICY_EXPERIMENT=stand/scenarios/tiny_map_policy_completion_plot_init.json
    python -m unittest stand.test_policy.RealPolicy stand.test_work.RealWork stand.test_combat.RealCombat stand.test_multi_city.RealDevelopment stand.test_observation.RealObservation -v

Движок — строго по одному процессу стенда за раз (DLL держит именованный mutex, входы копируются, но сравнения
между прогонами идут по каталогам одного запуска).

Пины: `python stand/pins.py --experiment stand/scenarios/<name>.json --run-dir <отревьюенный прогон> --reviewed-by <кто>`
переснимает `<name>.pins.json`. Переснимать только с прогона, который посмотрели глазами, и никогда — чтобы
«позеленить» упавший прогон: разница с пином = регрессия, пока не доказано обратное.

## Статусы, как их читать

`execution` (стадии, журнал команд, схема) | `pins` (регрессия к отревьюенному прогону на той же DLL/данных) |
`repeatability` (3 свежих процесса, включая сырые хеши map/support) | `trace_repeatability` | `conformance` (только
эталон оригинального клиента) | `coverage`. Любой FAIL — exit 1. Для трёх stock-сценариев `repeatability` может падать
только по `state_hash.map` (ниже), `test_real` принимает ровно это.

## Открытые находки (классификация — мандат §3)

1. `CvPlot::m_iFreeMoveAcross` не инициализируется — legacy-дефект (кат. 3): фикс `host/vp_plot_init.patch`
   входит в наши правила, регрессия по трём свежим процессам; отправить upstream.
2. Guard'ы Rust-сессии содержат условия фикстур, а не законы игры (урон только из боя; research/production обязаны
   продвигаться, `runtime/src/main.rs:486`) — для произвольной партии нужны законные альтернативы или явный
   `unsupported`; не отключать.
3. `stand/decision_trace.py:40-43` молча выбрасывает `P15 rng` строки между решениями (кат. 1, эффекта на текущих
   логах нет).
4. Conformance Австрии к оригиналу: map/support байт в байт после `landmasses`; game/teams/players — PARTIAL;
   по мандату полное совпадение не требуется — остаётся исследовательским результатом.
5. Корпус SQLite P3.2 (строки ошибок, края INT64, `printf`) — документированные различия (кат. 4), не условие продукта;
   версия SQLite — по сопровождению и недоверенным входам.
6. P3.4: `<root>`-символы парсера (кат. 1) — завершить ограниченно (мандат §5).
7. Мелочи: `ICv*` обёртки в error-путях `checkAction` не освобождаются; `test_session.RealSession.
   test_fixed_batch_and_session_share_existing_checkpoints` дублирует `test_real` для `tiny_map_move_turn`.

## Следующие задачи

Идут вручную (Codex → приёмка Fable → merge по результату): R1 (x64-ядро, итерация 3, `codex/R1`), R3 (интерактивная
граница по запросам B1, `codex/R3`, мандат §8a), U1 (правки установленных модов: YnAMP TSL-пул и двойная панель цив,
`codex/U1`, патчи в `mods/`), V1 (аудит неинициализированных сериализуемых полей VP, `codex/V1`, патч
`host/vp_state_init.patch`, фикс-дерево `civ5-vp-v1`). B1 слита (`901ca92`): агент/раннер готовы, эпизод ждёт R3. Решение владельца (мандат §0): R1 и B1 запускаются **параллельно вручную** (Codex делает → Fable
принимает → владелец решает про merge), без конвейера; `stand/pipeline_queue.json` пуст. Реальные прогоны VP —
по одному и не во время игры владельца (DLL держит именованный mutex; сборка x64 грузит CPU).

## Правила, которые остаются в силе

**Анализ бинарников разрешён (владелец, 9 октября, день):** Ghidra/IDA/модели над оригинальными exe и библиотеками как clean-room-источник спецификации — результат только как измеримые контракты, тесты и наши реализации; дампы, декомпилят, защищённые секции и базы анализа — вне git (`host/work/analysis/`). Применять там, где измерение или явный вход не закрывают блокер (первые кандидаты: реестр активированных модов, unsupported из R4, «прочие» символы P3.4). Exe не патчить, CEG не обходить. Стандартный блок ограничений брифов — план §9a. **14a (владелец, 9 октября, поздний вечер; план §9b):** для трека клиента анализ разрешён системно по областям (UI-фреймворк exe, форматы ассетов, порядок загрузки), с разделением сессий: аналитик пишет контракт и тесты, реализатор видит только их; требование владельца — UI клиента визуально 1 в 1 с текущей игрой (решение 21).

Не патчить exe и не обходить CEG; игру не запускать самому (in-game проверки — Astra); не трогать установленную DLL,
моды, 4K-лаунчер, шрифты, сейвы (только копии, sha256 в отчёт); VP-изменения — только как минимальный tracked patch
в отдельном дереве; хост никогда не на живой базе; таймаут убивает только своё дерево процессов; no-op только с
причиной в `engine_policy.txt`; «не проверено» писать как NOT RUN/BLOCKED/NOT_CHECKED; push/merge — по отдельной
команде владельца. Автослияние конвейера приостановлено (мандат §9); пины не переснимать, исторические тесты не
ослаблять; изменения VP — только tracked-патчи, эталонная x86-сборка отдельно; Vox Deorum — вне задач.
Установленный набор модов: доказанные дефекты чинятся только по явной просьбе владельца, с `.bak` и sha256 здесь;
установленная DLL — отдельное явное решение на каждую замену.
