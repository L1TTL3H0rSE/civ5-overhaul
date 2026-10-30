# C3c independent C++ / Win32 / D3D11 client

## Игра одной командой (C5y → C5z)

**C5z — основной игровой цикл PASS, задача ещё не завершена (30 октября 2026).** Дважды пройден оригинальный MainMenu
→ импорт Rome T128 → LoadScreen/Continue → обычный End Turn до T129 → движение воина → Fortify клавишей F → T130
→ Save Game → Exit Game → свежий процесс → загрузка сохранённого T130 → Exit Game. Все четыре процесса штатно
завершились и закрыли ядро; журналы решений совпали. Первый цикл использовал header-кандидат, второй выбрал
опубликованный cl30-r1 без `--bundle` / `--bundle-dir`, с тем же EXE и теми же native-файлами. Замеры выполнялись
в отдельных приватных `--data` / `--saves`, с уже подготовленным EXE. Пики commit первого/второго процесса —
8029/8159 МиБ в обоих циклах, запас до лимита 8192 — 33 МиБ. [Квитанция, хэши и превью](../stand/evidence/c5z-primary-20261030.json).

Обязательные проверки M1/707/P2/M2/M3 на этом EXE, C5x T140/save/reload/repeat и LA1 ещё не закрыты.
Миникарта и городские баннеры в мире отсутствуют, значки метаданных SaveMenu остаются неизвестными;
визуальная приёмка C6y, универсальная генерация H6 и совпадение изображения с оригиналом этим прогоном не подтверждены.

```
python client\tools\play.py
```
(или двойной клик по `client\tools\play.cmd`). Команда печатает пакет (старший `clNN`, затем старшая ревизия `clNN-rN` в E:\civ5-bundles, SHA256SUMS
проверяется; временные candidate-пакеты не выбираются), каталог данных (`E:\civ5-play\clNN`) и папку сейвов (`E:\civ5-play\saves`), при первом запуске на пакете
готовит входы и собирает клиент (~5 мин), ждёт шлюзы памяти/диска и свободный слот ядра (чужие процессы не трогает).

**Что вы увидите.** Окно клиента с оригинальным главным меню: **Single Player → Load Game →** ваш сейв **→ Start →**
экран загрузки (**Continue**) → мир под оригинальным HUD. Дальше играете сами: левый клик — выбор юнита/кнопки, правый
клик — ход выбранного юнита, края экрана и стрелки — камера, колесо — масштаб. Проверенная горячая клавиша — F
для предложенного Fortify; остальные действия ограничены поддержанными маршрутами ядра.
**Next Turn** — ход ИИ (окно рисует прогресс, ввод принимается после него), окна выбора (производство, наука, события,
дипломатия) — оригинальные. При первом запуске в Load Game появляется приватная копия вашего сейва (Rome, T128).
Она выбирается через то же меню; после сохранения рядом появится сейв клиента.

**Сейвы.** Меню (правый верхний угол) → **Save Game** → имя → Enter; **Load Game** там же. Автосейв — каждый чётный ход
(«AutoSave T…», 20 последних). Папка — `--saves` (по умолчанию `E:\civ5-play\saves`); сейвы привязаны к пакету: после
нового пакета clNN старые сейвы в Load Game откажут (сообщение красной полосой).

**Как выйти.** Крестик окна, или Меню → **Exit Game** (ядро закрывается корректно; Меню → Main Menu возвращает в главное
меню). Параметры: `--save ИМЯ` (сразу этот сейв), `--save путь\к\файлу.Civ5Save` (импорт сейва оригинала), `--saves`,
`--bundle clNN`, `--data`, `--memory-cap-mb` (8192), `--mode measure` (путь замеров M3/M4 с кадрами). Кадры и снимки в
режиме игры не пишутся; журнал игры — `c5z-play-journal.jsonl` в каталоге прогона, лог — `E:\civ5-play\clNN\play-*.log`.
Ограничения: принять сделку ИИ (Accept) пока нельзя, кнопки «Требовать»/«Что хочет ИИ» не работают, клик в мире
обрабатывается за 1–8 с ([вопросы](spec/c5z-open-questions.md)).
Проверка без человека (ядро, ~30 мин): `python client\tools\play_smoke.py --data … --saves … --label s1`.
Проверка обёртки (T1, ~1 с): `python -m unittest client.tools.test_play`.

<!-- C5n -->
**C5n - PARTIAL, CL17 then CL18 (from 23:29), IMPLEMENTER 14a.** The resume rows are delivered from a contract table only. `RESUME_CONTRACT` in m2_bridge.cpp holds the CL18 INTERIM direct rows and is applied in stream order. The frame rules follow CL18: dirty bits are coalesced through the 37-bit table, a native selection change sets UnitInfo dirty, `InterfaceModeChanged` is delivered only on a change, and `civ5core_ui_cycle_frame` runs once per idle frame with the owner's AutoUnitCycle. Every delivered row has a receipt that names each listener, its file:line and whether it completed. `UI.LookAt`/`LookAtSelectionPlot` are recorded as map-line camera requests; the M3 HUD has no camera move. On cl18 the canonical script completes through the original controls. TopPanel reads `Turn: 129`. The End Turn button makes the first selection (1002, no command). Then: Fortify 1002, CycleLeft to 1758, Fortify, CycleLeft to 1003, Fortify, and End Turn (`end_turn`) reaches H130, the T130 mandatory choice. Actions are 5/5, and each fortify submits one command. The final C5b audit still lists original callback failures, which are engine window admissions plus `Network.SendUpdateCityCitizens`, so the run status stays BLOCKED. [Evidence](../stand/evidence/c5n-m3.json), [limits](spec/c5n-open-questions.md).
<!-- /C5n -->

<!-- C5m -->
**C5m - PARTIAL, CL16 then CL17, IMPLEMENTER 14a.** Decision 130 is implemented. The world provider answers `HexToWorld`/`GridToWorld` with the computed c6h XY and an **explicitly unresolved Z** when a loaded basis has no composed raster: null in the client, NaN in Lua, `w` = 1, and never a substituted height. World-position sinks (`SetWorldPosition`, `SetWorldPositionVal`, `SetHexPosition`) that receive it keep XY, are not projected and draw nothing. Traces write it as `UNRESOLVED-Z`. **UNRESOLVED-Z ledger class:** each issue and consumption is counted per context with Lua file:line (`m2-effects.json` → `unresolved_z`), and `c4h_observe` keeps that context out of `complete` (`ledger_class`, `unresolved_z` count). M2 stays 120/125, with CityBannerManager (7) UNRESOLVED-Z. No consumer branches on Z, and the sentinel reaches no engine native. Two client gaps on the same path stay UNKNOWN and are not invented: a nil `SerialEventHexHighlight` color (null payload) and an overflowing Meter percent (draws nothing). On cl16 the list builder stopped at the engine's refusal of `Game.IsUnitRecommended`. **On CL17** (core a2cc6a3b) the client delivers `ui.updateCityScreen` as `SerialEventCityScreenDirty()`, delivers the Lua-fired `SerialEventExitCityScreen` synchronously, and reads `ui.RemoveNotification` by its engine names (`iID`/`ePlayer`). The production list builds, the original Library button submits exactly `production_push 1 4 BUILDING_LIBRARY` (`ok`, flags equal to the plain click), and the continuation reaches T129 idle. It stops there: no unit is head-selected and the turn-start/selection/dirty callbacks have no qualified Lua mapping, so UnitPanel stays hidden. Actions are 1/5, H130 is NOT RUN, and TopPanel is NOT RUN (still Turn 128). [Evidence](../stand/evidence/c5m-m3.json), [limits](spec/c5m-open-questions.md).
<!-- /C5m -->
<!-- C5l -->
**C5l - PARTIAL, CL16, IMPLEMENTER 14a.** C5k's stop reproduces on cl16 (2/2, leave completed, RandomVCPopup hidden, `notification_activate 324`, `city_select 65 33`, empty selection list). M2 is back to **120/125**: InfoCorner's `PDButton` exists in the loaded InfoCorner.xml (inside PullDown `ButtonData`), and the client now registers ButtonData IDs as the owner's controls. The empty list is traced to EUI `UpdateCityViewNow`, which runs on the first CityView frame after the city screen opens (no synthetic refresh). It stopped at CityView.lua:2376 `SetText(nil)` (fixed per C4-HANDLES-17), and now stops at 2382 → 1823 `HexToWorld`: the client's world provider refuses without the composed terrain raster (MEASURE-C6H-HEIGHT; no flat/zero height by contract), one line before the production list is built. This is a client renderer measurement gap, not an engine refusal. Library, actions and H130 are NOT RUN (0/5). TopPanel at R129 still shows Turn 128: no read is refused, but the engine's `ui.setDirty` bits have no contracted Lua mapping (C5-DIRTY-05). Build-01 gates: M1 707/707, P2 8f206612, SV 915/22/131, 7 suites, C7d accept/fresh PASS and manual/quick/fresh equal. [Evidence](../stand/evidence/c5l-m3.json), [limits](spec/c5l-open-questions.md).
<!-- /C5l -->
<!-- C5k -->
**C5k - PARTIAL, CL15 then CL16, IMPLEMENTER 14a.** C5j build 04 reproduces on cl15 (2/2, T129 mandatory choice, R129 frame `330991a8…`, LeaderHeadRoot.lua:370 refused, refusals 4/4). On CL16 (core 312bc742, from 11:24) the leave completes and the HUD is on top; `civ5core_load_active_player` is delivered once at load to the 75 `GameplaySetActivePlayer` listeners, so RandomVCPopup hides itself; the original production notification submits exactly `notification_activate 324` inside the choice response; the engine's `ui.AddPopup` reaches `SerialEventGameMessagePopup`, and EUI CityView calls `UI.DoSelectCityAtPlot`. The core then selects Rome (`city_select 65 33`), and the original CityView draws. It stops there: EUI's production selection list is empty, so there is no Library button (0/5 actions, H130 NOT RUN). Also prepared: an R129 dry run of every later control, a `production_push` flags check against `handleBuildOrder` (plain click → 4), and an Escape refusal for a completed leave. Build-01 (cl15) gates: M1 707/707, P2 8f206612, SV 915/22/131, M2 120/125, 7 suites, C7d accept/fresh PASS and manual/quick/fresh equal; the repeat is equal at R129. [Evidence](../stand/evidence/c5k-m3.json), [limits](spec/c5k-open-questions.md).
<!-- /C5k -->

<!-- C5j -->
**C5j - PARTIAL, CL14, IMPLEMENTER 14a.** While a returned mandatory choice is pending, original clicks run inside `civ5core_lua_choice_response`. The CL9-wrapped `UI.ActivateNotification`/`UI.RemoveNotification`/`Game.CityPushOrder` natives are kept for that answer. The callback pump delivers the engine's copied notification payload without the refused cache, input and update calls, and End Turn accepts a returned T130 choice as H130. Two boundaries stop R129 before any click: LeaderHeadRoot.lua:370 `SetLeaderHeadRootUp(false)` is refused during the choice, so the leftover leader panel stays on top (engine), and VP's RandomVCPopup addin, never hidden without a load-time `GameplaySetActivePlayer`, takes HUD clicks below y=30. Live C5e refusals (stale, wrong speaker, duplicate, Escape) submit nothing; the repeat is equal through R129. 0/5 actions, H130 NOT RUN. [Evidence](../stand/evidence/c5j-m3.json), [limits](spec/c5j-open-questions.md).
<!-- /C5j -->

<!-- C5i -->
**C5i - PARTIAL, CL13 then CL14, IMPLEMENTER 14a.** The C5h boundary reproduces on every build: the original Back commits `diplomacy_choice 9 0`, the original TradeLogic Refuse enters `pending_response` with `diplomacy_choice 16 0`, and the engine refuses NotificationPanel.lua:1526 under the staged ClearItems on CL13. On CL14 (builds 07/08) the original Refuse is answered too (2/2); the continuation then returns pending a T129 mandatory production choice, which the driver does not yet answer inside the response (0/5 actions, H130 NOT RUN). A second run from the same input is equal through that Refuse boundary (checkpoints, frames, requests, callbacks). C4u: LuaEvents now reach listeners in registration order and an XML `ToolTip` is the control's localized tooltip string, so the original gather/sort builds A5's 11 action-row cells, Corporations ... World Congress, at x 1422..1917 (H07). A Label extent change reflows its parent Stack, which separates the two city-ribbon rows (H06). `Modding.OpenSaveData` binds a working copy of the loaded save's embedded database, so InfoAddict Hooks (row entry and "Check InfoAddict" button) and the Squads turn-end listener complete (C5h Q4). H04 records T128 notification ownership: empty native cache, no duplicates. H08 is not changed; the clock is recorded NOT SYNCHRONIZED. With Squads' save hooks working, its QuickSave leaves the GameMenu open and the C7d driver continues from it; manual/quick/fresh are equal on build 06 (only CurrentTime differs, as in C7d). M1 707/707, P2 8f206612, SV 915/22/131, M2 120/125, seven suites. [Evidence](../stand/evidence/c5i-m3.json), [limits](spec/c5i-open-questions.md).
<!-- /C5i -->
<!-- C5h -->
**C5h - PARTIAL, CL12 then CL13, IMPLEMENTER 14a.** The client's load scheduler continues the Post-turn T128 save with no posted input (CL12 contract). The engine's real `ui.PublishActivePlayerTurnEnd` reaches the original ActionInfoPanel during AI frames, so R1 NEXT TURN becomes PLEASE WAIT / "Processing Turn For ..." and the run stops on France, with a UTC phase timeline. On CL13 the original Back commits `diplomacy_choice 9 0`, "The Netherlands" text matches A5, and the original TradeLogic offer from Venice renders. The original Refuse reaches `pending_response`, which the engine refuses on NotificationPanel's nested scratch-deal reads under staged ClearItems: **1/2 answers, 0/5 actions, R129/H130 NOT RUN**. Client fixes: LeavingLeaderViewMode is delivered at the returned boundary, the driver hit test matches `UI::mouse`, and two image-UV rules (C2-DEFAULTS-05, C2-TEXTURE-02) restore the leader ribbon portraits/badges, the France badge and city production portraits (C4u H03/H05). M1 707/707, exact P2, SV 1068 unchanged, M2 120/125, C7d manual/quick/fresh equal. [Evidence](../stand/evidence/c5h-m3.json), [limits](spec/c5h-open-questions.md).
<!-- /C5h -->

<!-- C5g -->
**C5g - PARTIAL, CL11, IMPLEMENTER 14a.** Original France DiscussionDialog shows Napoleon, FRIENDLY and Back over a flat backdrop with the right ribbon; original processing labels now render. Full dispatch still refuses native `Deal.ClearItems` and `GetEspionageSpies`: **0/2 answers, 0/5 actions; R129/H130 and full M3 repeat NOT RUN**. M1 707/707, self-test, exact P2 and all 1068 inherited SV outcomes are retained; M2 is 120/125, and C7d manual/quick/fresh load gates pass after the LoadScreen parent/owner fixes. [Evidence](../stand/evidence/c5g-m3.json), [limits](spec/c5g-open-questions.md).
<!-- /C5g -->


<!-- C7d -->
**C7d run 4 — DONE for T128 idle persistence on frozen CL10.** Final client `d3d8d0eceaa82eb7fcb6ebb4742c0b38674bc0138ac7f13f9d25dbc059400436` passes original SaveMenu/LoadMenu, all three reload equality comparisons, refused-overwrite protection and private deletion; owner-folder listings are unchanged. M1 707/707, self-test, exact P2, SV 1068, M2 119/125, contract suites and C5f boundary are kept. Four P2 frames/previews were inspected. Menu icon/caption gaps remain documented. Played rounds, round autosave and the global quickload hotkey are NOT RUN. [Evidence](../stand/evidence/c7d-saveload.json), [limits](spec/c7d-open-questions.md).
<!-- /C7d -->

**C5f — PARTIAL, frozen CL10, IMPLEMENTER 14a.** Tutorial settings are supplied from a private verified INI copy before load; CL4/CL6/CL8 and CL9/CL10 root installers run before contexts. M2 is **119/125** (was 117), IGE excluded; M1 707/707, self-test, exact P2 and SV 1068 outcomes are preserved. XML `: upper` is supported and AI listener failures are isolated and copied explicitly. The first original leader callback now reaches `GetOpinionTable`, which CL10 refuses while pending: **0/2 decisions, 0/5 actions; full UI M3 and R129/H130 parity NOT RUN**. See [evidence](../stand/evidence/c5f-m3.json) and [remaining contracts](spec/c5f-open-questions.md).

<!-- C4t -->
**C4t - DONE (bounded client implementation), IMPLEMENTER 14a, pinned CL8.** M2 is **117/125** (was 116); **21/22 addins execute, 19 complete**. One ID/version exclusion policy removes IGE from client activation/VFS/addins without changing installed DATA or the core registry. TextureBar now submits independent primary/second crops through the qualified sampling/blending path; the three T128 BuildMeters use heights **19/52/17**, and row 103 keeps its ten Bars. M1 707/707, self-test, exact P2 `8f206612...`, SV 915/22/131 and the exact C5d T128 first-leader boundary are kept. C4s: **136 PASS / 0 FAIL / 5 NOT RUN**, plus two GPU mip checks. Six P2 captures/previews were inspected: no IGE or overlapping TopPanel values; only the wall clock changes in T128. [Evidence](../stand/evidence/c4t-m2.json), [remaining IDs and limits](spec/c4t-open-questions.md).
<!-- /C4t -->

<!-- C4r -->
**C4r — PARTIAL, IMPLEMENTER 14a, pinned final CL8.** M2 is **116/125** (was 115); 22/22 addins execute, 20 root chunks complete. TopPanel numeric values no longer overlap; the raw 142-unit IGE caption still intersects resources. Scroll ratio, DDS companion fallback and SP Network reads pass their client-Lua cases, exposing later deal-provider/TextureBar stops; the native locale guard remains. C4q execution: 147 PASS / 0 FAIL / 5 NOT RUN. M1 707/707, self-test/P2 `8f206612…`, SV 915/22/131 and C5d's exact T128 first-dispatch boundary are retained. The 119-context target is not met. [Evidence](../stand/evidence/c4r-m2.json), [remaining IDs and limits](spec/c4r-open-questions.md).
<!-- /C4r -->

<!-- C4p -->
**C4p — PARTIAL, IMPLEMENTER 14a, relaunch r2, pinned final CL8.** M2 is **115/125** (was 110), preserving every inherited complete context; 22/22 addins execute and 20 root chunks complete. Gains: 14/37/77/78/118. Covered F10, tint/palette, era portraits, CL8 numeric patterns, declared Denmark/Mongol Paks and normal-mode ArtInfo are exercised through original Lua/DATA. M1 remains 707/707, self-test/P2 `8f206612…`; C4 1607/0/233 and SV 915/22/131 are retained. The first T128 leader-dispatch boundary remains engine-owned; no UI answer or gameplay action is claimed. All run data and previews use E:. [Evidence](../stand/evidence/c4p-m2.json), [remaining causes and visual limits](spec/c4p-open-questions.md).
<!-- /C4p -->

<!-- C5d -->
**C5d — PARTIAL, IMPLEMENTER 14a, relaunch r3, pinned CL8.** Fresh gates preserve M1 707/707, self-test, P2 `8f206612…`, SV 1068 outcomes and M2 **110/125** with all inherited 106 and 22 executed addins. T128 TopPanel numbers and 85 native locale checks pass. Original leader dispatch repeats the CL8 refusal at `PreGame.GetLeaderName(9)`: **0/2 UI answers, 0/5 actions; R129→H130 and client/standalone parity NOT RUN**. The first-pending state difference is now proved to be exactly the CL8 23-byte Demographics cache delta, without normalization. New runs/previews stay on C:. [Evidence](../stand/evidence/c5d-m3.json), [gaps](spec/c5d-open-questions.md).
<!-- /C5d -->

<!-- C4m -->
**C4m — PARTIAL, pinned CL6.** Ordinary M2 improves from 95 to 106/125; 22 addins execute, 20 complete. M1 707/707, all 1068 inherited SV outcomes and C5b's exact T128 pending boundary remain. C4l/C6h behavior: 319 PASS, 44 NOT RUN. Three-frame P2 captures are stable; TopPanel overlap, loaded anchors and clipped minimap legend remain unresolved. [Evidence](../stand/evidence/c4m-m2.json), [remaining IDs and contracts](spec/c4m-open-questions.md).
<!-- /C4m -->

**C5b — BLOCKED, IMPLEMENTER 14a, pinned CL6.** The guarded player_v1 adapter, bounded action/input providers and own-window original-control driver are implemented, but strict loading stops at the first native T128 diplomacy decision: the pending original-Lua popup/answer bridge is unavailable. **0/5 human actions; R129→H130 and client/standalone parity NOT RUN.** Full M2 improves to **95/125**, preserving all inherited 93 and 22 executed addins; M1 remains 707/707, self-test and P2 `8f206612…`; SV remains 915/22/131 of 1068. The separate CL5 wire replay reaches H130, without qualifying the original UI. See [evidence](../stand/evidence/c5b-m3.json) and [gaps](spec/c5b-open-questions.md).

<!-- C4i -->
**C4i — PARTIAL, pinned CL6, IMPLEMENTER 14a.** Baseline 30/125 → bound 78/125 → final 93/125 clean lifecycles; 22/22 addins executed, 19 root chunks completed (descendant failures retained). C4: 1607 PASS / 2 FAIL / 231 NOT RUN of 1840, including C4j's 75 new vectors. M1 stays 707/707, self-test and P2 `8f206612…`; SV stays 915/22/131 of 1068. Owner M2 pixels are **NOT VERIFIED**. See [evidence](../stand/evidence/c4i-m2.json) and [remaining gaps](spec/c4i-open-questions.md).
<!-- /C4i -->
**C4h — PARTIAL, pinned CL5.** All ten native areas were addressed before the first fresh M2 generation. The final T128 load and T129 resume each have 30/125 clean context lifecycles and 22/22 executed addins (11 top-level completions); PreGame, core hooks, localization and renderer/provider gaps remain explicit. C4 is 1522 PASS / 5 FAIL / 238 NOT RUN of 1765; SV preserves its measured baseline 915/22/131 of 1068; M1 remains 707/707, self-test PASS and `8f206612…`. Owner M2 pixels are **NOT VERIFIED**. See [C4h evidence](../stand/evidence/c4h-m2.json) and [named gaps](spec/c4h-open-questions.md).

## C6f strategic layers and clicks

`--sv` shares C4d's qualified CL4 bundle and its single Lua. At the declared
T129 camera it draws terrain plus **14 river junctions, 76 border pieces,
168 fog masks, 2 city bases and 2 units (6 primitives)**. Full-hex fog and
terrain grid inset preserve knowledge limits; native labels, unknown unit
representatives and route meshes stay omitted. Exact picking is **64/64**;
`--sv-click-test` selects Warrior 1002 through CL4 and moves it from (68,32)
to (69,32) through the existing CL3 route, with core readback and frames.
`--sv-live` keeps the own window open for the same bounded map-click path.
C6 is **937 PASS / 0 FAIL / 131 NOT RUN of 1068**; M1 remains **707/707** and
`8f206612…`; C4 remains **181/3/32 of 216**. Native conformance is
**NOT VERIFIED until A6**. See [evidence](../stand/evidence/c6f-strategic-layers.json)
and [provider limits](spec/c6f-open-questions.md). Reproduce with
`python client/tools/sv_profile.py`, a fresh `c4b_check.py <step> --no-core`,
then `python client/tools/sv_check.py <fresh-run> --already-checked --camera client/out/sv-camera.json --read-check --click-test`.

---

## C4f third M2 pass — PARTIAL

C4e exports, current option reads, typed controls, SQL identifiers, explicit
AlphaAnim state/steps and bounded HUD providers are implemented. The unchanged
corpus reaches **78/125 clean in-game contexts through capture; 77/125 including
shutdown**. InGame now stops at `ClearHexHighlightStyle` before all 22 addins;
TopPanel, notifications and unit/minimap providers retain the exact
[next frontiers](spec/c4f-open-questions.md). **C4: 407 PASS / 3 FAIL / 59 NOT RUN
of 469; C6: 345 / 0 / 723 of 1,068** on this launch branch. Final M1 is
**707/707**, self-test PASS, three `8f206612…` P2 frames; the intermediate M1
regression and its fix are retained. `c4b_check.py <fresh-step> --resume`
captures the qualified T128 remainder at T129 without enabling strategic view.
T128/T129 core numbers and native notifications are recorded separately from
the incomplete visible HUD. Three frames per turn, full pixel comparisons,
control values, source/build hashes and gate logs are in
[c4f-m2.json](../stand/evidence/c4f-m2.json); ignored owner previews are under
`host/work/astra/20261011-c4f/`. M2 conformance remains **NOT VERIFIED**.

## C4d second M2 pass — PARTIAL

The M2/SV deployment now uses the qualified **CL4** bundle, including its
single `r1_lua.dll` (`71bec276…`). Native UI installation precedes callback
drains. The client attaches `InitLuaFramework` to its root and forwards the
DLL's scratch Deal, real selection objects, input state, ordered notification
occurrences and pending-renderer minimap requests. Missing `VPUI_loader` and
PreGame seed access remain errors. No texture handle or notification history
is manufactured.

C4c's bounded XML/import/Common indexing, Grid auto-size, activated mods,
font fallback, inline-icon geometry, shared MapModData and widget rules are
implemented. The eager corpus reaches **65/125 clean in-game contexts**;
all **569 selected include chunks** execute, with **81/109 paired chunks**
completed. Four include lookups still fail on unqualified source winners.
The 22 addins remain NOT RUN because InGame initialization stops at
`InGame.lua:197` (`MouseEvents.PointerUp`). The paired Lua files for all three
main panels complete, but their init callbacks stop: TopPanel at
`TopPanel.lua:3081` (`SetTextureSizeVal`), NotificationPanel at
`:633` (`SetColor`), UnitPanel at `:916` (`GetOffsetY`). Their remaining
contracts are in [c4d-open-questions.md](spec/c4d-open-questions.md).

**C4: 181 PASS / 3 FAIL / 32 NOT RUN of 216.** New C4c families contribute
113 PASS / 0 FAIL / 19 NOT RUN; the original 68/3/13 result is retained.
The three failures belong to isolated panel-bootstrap, minimap-resource and
symbolic selected-unit probes; real CL4 bridge checks are reported separately.
**M1: 707/707**, self-test PASS and all three P2 hashes remain `8f206612…`.
**C6: 135 PASS / 0 FAIL / 90 NOT RUN of 225**; SV logic is retained, with
additional disk gates before native audit snapshots and large journal batches.
Execution and repeatability are separate from **M2 conformance: NOT VERIFIED**
without the independent Astra reference.

The first-frame HUD is still incomplete: TopPanel's update body has not
supplied its real-core numbers, and both Meter draws retain UNKNOWN raster
behavior. The visible text/value list, context failures, source identities,
frame comparisons, bridge observations and build/gate hashes are retained in
[c4d-m2.json](../stand/evidence/c4d-m2.json). Full diagnostics are ignored
`client/out/m2-*`; own-frame previews, including `m2-owner-1917x1060.png`,
are under ignored `host/work/astra/20261011-c4d/`.

Reproduce with `python client/tools/c4d_profile.py`, then
`python client/tools/c4b_check.py <fresh-step>` (build, all M1 checks, M2).
For a second fresh core process on that exact checked executable use
`python client/tools/c4b_check.py <fresh-repeat> --no-build --reuse-m1 <fresh-step>`.
Run `python client/tools/run_c4_vectors.py` and
`python client/tools/sv_check.py <fresh-sv> --already-checked --camera client/out/sv-camera.json --read-check`.
Memory/disk gates wait without deleting artifacts; large runs use private D:
junctions. These commands require the already qualified local inputs.

## C6b strategic-view checkpoint — PARTIAL

`--sv` borrows the existing M2 core/Lua owner, resumes the copied Post T128
through CL3's recorded Back/Refuse choices, and reaches human-active **T129,
player/team 0, year -775**. The map snapshot contains 19,588 canonical plots:
3,004 revealed, 144 visible and 16,584 unexplored. Hidden current facts and
the full-world event stream are not used as map presentation.

This is **resource primitives plus the inherited partial HUD**, not a complete
strategic map. All 29 visible resource plots are accounted for: 12 drawn and
17 outside the explicit diagnostic viewport, zero resource refusals. Seven
additional VP DDS identities are qualified against the actual CL3 DATA and
eligible mounts, through the existing loaders. C6a's assets, vectors and pins
are unchanged. Terrain, rivers, features/relief, improvements, cities, units,
borders/fog/routes, minimap, anchors and previews remain undrawn. The restored
native camera, hit geometry and GPU pipeline still require A6.

**C6: 135 PASS / 0 FAIL / 90 NOT RUN of 225**, including all 53 ART and 24 HEX
bounded cases. **M1: 707/707**, self-test PASS, unchanged P2 `8f206612…`.
**C4: 68 PASS / 3 FAIL / 13 NOT RUN**, unchanged from C4b. HUD: 24/125 clean
in-game contexts; scratch-deal/selection/minimap bridges remain blocked.
Two independent T129 loads produce identical plot/observation/legal data and
six identical P2 frames, SHA256
`a73c6fede7615e5f9a7cb2d01c87d636934d01c0c7a31cbbd8d1591c3b876606`.
Native conformance is **NOT VERIFIED**. The 90 unexecuted vector cases and
13 UNKNOWN rules are not passes.

The original C6b `--m2` profile selected the **CL3 bundle** (same public
CL2 entry points and Lua hash `b40e1ed6…`); it keeps the original T128 HUD
behavior. `--sv-command-check --core-only` is a separate disposable experiment:
an exact current CL3 request moves Warrior1002 `(68,32) → (69,32)`; stale turn
is refused before submission. Melee/ranged requests have no naturally present
target and remain NOT RUN. Native selection, hover/pick and mouse-to-command
integration are not supplied by this experiment. Read-only native path queries
preserve player observation, plot facts and the legal sequence.

With the retained private profiles/copies present, use fresh run names:

```powershell
python client/tools/sv_check.py capture1 --camera client/out/sv-camera.json --read-check
python client/tools/sv_check.py capture2 --already-checked --camera client/out/sv-camera.json --read-check
python client/tools/sv_check.py commands1 --already-checked --core-only --commands --read-check
python client/tools/c4b_check.py hud1 --no-build
python client/tools/run_c4_vectors.py
```

`sv_m1_inputs.py` restores the accepted private C4b M1 DATA; `sv_profile.py`
hash-checks/copies the pinned CL3 bundle and prepares both loaded profiles.
The camera file must explicitly declare its diagnostic provenance; it is not
an inferred native camera. Expectations stay in Python and never enter the EXE.

C6b recovery adds the **C: ≥10 GB gate** to preparation/build/run/archive
drivers and each own-client write of at least 1 MiB, including every P2 PNG.
Below it, or below the existing **6144 MB free-commit** gate, wait 60 seconds
and log; nothing is killed or deleted. Large run workspaces and archives use
`D:/civ5-c6b-20261011-relaunch/runs/`, with ignored junctions under this worktree.
Core runs use their real D: cwd and private `client/out` copies. The existing
writable-DB/reparse guards are unchanged. `test_sv_gate.py` checks the disk
boundary, locale, recorded wait, relocation and refusal of a protected path.

See [evidence](../stand/evidence/c6b-strategic-view.json),
[open questions](spec/c6b-open-questions.md), [report](../host/REPORT.md), and
the ignored own-frame preview `host/work/astra/20261011-c6b/index.html`.
Final diagnostics are mirrored to `client/out/sv-*.json`; complete receipts
are in `client/out/sv-runs/`. The interrupted disk-full pass is NOT RUN.

## C4b M2 checkpoint — PARTIAL

The client now loads the real CL2 x64 core and the owner's verified T128 save
copy in the same process, attaches the core to the Lua root before context
creation, and renders three stable P2 frames at 3834x2120. The world is empty.
**24/125 in-game contexts complete cleanly**, plus ToolTips separately.
The visible frame remains partially initialized; it is not M2 acceptance.

**M1: 707 PASS / 0 FAIL**, self-test PASS, three unchanged P2 frames
`8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`.
**C4: 68 PASS / 3 FAIL / 13 NOT RUN**. Numeric progress and transport fixtures
are distinct from core producers and pixel conformance, which is NOT VERIFIED.

After the existing private M1 profile is present, run these sequentially from
the repository root. Use new checkpoint names on each invocation:

```powershell
python client/tools/c4b_profile.py
python client/tools/c4b_check.py hud1
python client/tools/run_c4_vectors.py
python client/tools/c4b_check.py hud2 --no-build
python client/tools/c4b_report.py client/out/m2-hud1 --repeat client/out/m2-hud2
```

The check driver explicitly builds with `--lua-dir client/out/core`, verifies
that the deployed Lua DLL matches the CL2 bundle, sets the three required core
environment variables, and checks M1 before loading a core. The ordinary
`client/build.py` default is unchanged. Each core run gets fresh writable
DB/text copies under `client/out/core/runs/`; the frozen EXE inputs and save
remain unchanged. Compiler, linker, runtime shader and core loads use the
6144 MB free-commit gate. Do not overlap a build and a running client.

Diagnostics and source/parent/hash ledgers stay under ignored `client/out/`.
The run exits 2 when retained UI diagnostics remain; C4 runner exits 1 for
its three actual failures. Current own frames all hash to
`f4ecd397273a86e4e67460bd112505063ff1f66947be954f5e147d9c2598e2c6`.
The first frontier is the absent scratch-deal push bridge (67 calls), followed
by source-order, minimap, bootstrap/event and control-raster contracts. See
[questions](spec/c4b-open-questions.md), [evidence](../stand/evidence/c4b-m2.json),
[report](../host/REPORT.md) and ignored `host/work/astra/20261011-c4b/` previews.

## C3g provider checkpoint

**DONE for the declared profile: 45/45 contexts; 707 PASS / 0 FAIL / 0 NOT RUN,
all actual outcomes.** SQLite REAL uses double; the two EUI color vectors pass
with unchanged expectations/tolerance. SMTP cache presence and named label
palettes, bounded DATA map previews, computed mod eligibility and cold load
enums complete the seven former blockers. No rendering code was changed.

96/96 includes and 47/47 invoked callbacks complete; ToolTips is separate.
41/45 contexts are diagnostic-free: EULA plus 12 hidden-map text diagnostics
remain explicit. No unknown provider remains. All three final P2 frames match
C3f SHA256 `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`.
Owner M1/Astra source/GPU/pixel acceptance remains **NOT VERIFIED**.

After copying the required retained DB snapshots into own `client/out/data`:

```powershell
python client/tools/c3c_profile.py
python client/tools/c3g_check.py new-check
python client/tools/c3g_report.py
```

Each checkpoint uses a new directory name. `--no-build` repeats all checks
against the current executable. Compiler/linker and runtime shader gates wait
in 60-second intervals below 6144 MB free commit. Frozen vector DATA remains
distinct from the drifted runtime Debug snapshot; do not edit snapshots or
vectors to conceal drift. Profile owner parity remains unverified. Credential
values are neither read nor stored; deferred cloud/save/update/commit callbacks
are NOT RUN. The historical C3f/C3e sections below retain their original counts.

See [evidence](../stand/evidence/c3g-m1.json), [open questions](spec/c3g-open-questions.md)
and [full report](../host/REPORT.md). The report records per-route completion,
all step commits, intermediate failures, DATA identities and memory gates.

## C3f rendering pass

**STATUS: PARTIAL. P2: FAIL.** 648 PASS / 2 FAIL / 0 NOT RUN of 650; max 103, RGB RMSE 3.312341, 261563 pixels >2/255. All seven menu-label diagnostic offsets are zero; VersionNumber remains zero.

Declared profile: **Expansion2 / PC**, BaseGame MainMenu XML `24182a32…`, Grid9Detail140. Source eligibility, clipping/draw order and GridButton caption arithmetic follow the C2e handoff; 169/169 new C2e vectors pass. The two remaining GAMECORE color failures and 38/45 context closure remain C2f scope. Runtime alpha/gamma/blend/BC1 output was not tuned to the reference.

After the required hash-named DB copies are present in own `client/out/data`, reproduce with:

```powershell
python client/tools/c3c_profile.py
python client/tools/c3f_check.py new-check
# Existing triplets: unchanged 45 A4c regions, no registration/masks/resampling
python client/tools/c3d_measure.py --dir host/work/astra/20261010-c3f/step6
```

`c3f_check` builds through the memory gates, runs all 650 vectors and self-test, then captures three `--physical 3834x2120 --m1 --screenshot` frames. Each cycle must use a new directory name. `--no-build` repeats checks against the existing executable. `a4_compare` retains its normal source-tree mode; `c3d_measure` supplies the unchanged frozen regions directly. The reference inputs repeat the authorized A4b frame, not a fresh native stability observation. The named `step6` evidence can be re-audited with `python client/tools/c3f_report.py` while its executable/source hashes remain current.

See [questions](spec/c3f-open-questions.md), [evidence](../stand/evidence/c3f-m1-pixels.json), [full report](../host/REPORT.md) and the ignored `host/work/astra/20261010-c3f/preview.html`. Actual native source and GPU pipeline UNKNOWNs prevent P2 PASS.

## C3e provider pass

**PARTIAL: 38/45 eager contexts complete; 479 PASS / 2 FAIL of 481.** All 481
vectors have actual outcomes in 27 families, including all 91 C2d additions.
All 96 includes complete; 24 UI member captures are distinguished from zero
gameplay invocations, and eight scratch-deal calls return one nil. All 40
invoked callbacks complete. There are 37 diagnostic-free eager contexts;
ToolTips completes separately and does not change the denominator of 45.

Implemented cold-menu InStrategicView and Path, bounded en_US Locale,
read-only audio knobs, tooltip support/state and indexed instances. The seven
unfinished contexts reach four explicit boundaries: eager Options SMTP-cache
setter, real non-Lua map preview, nonempty CanEnableMod status and GameTypes
exposure in the two load screens. The remaining two color vectors return
float32-derived components that exceed unchanged decimal expectations at the
unchanged 1e-9 tolerance. See [provider questions](spec/c3e-open-questions.md),
[evidence](../stand/evidence/c3e-m1.json) and [REPORT](../host/REPORT.md).

Runs explicitly select the existing `C3c-cold-menu-profile-1` named fixture.
Frozen, hash-named vector DATA copies remain separate from the drifted live
Debug snapshot. No owner profile or expectation was fabricated. Windows ICU
72.1.0.4 is the declared en_US backend; full native ICU parity is NOT VERIFIED.
Final own P2 (3834x2120) PNG is `fda8f35d...`, unchanged versus C3d. Renderer,
layout, clipping, sampling and text placement were not changed. Owner M1
acceptance and pixels remain **NOT VERIFIED**.

After the build, self-test and full vector run below, regenerate the final
own capture and checked evidence with:

```powershell
python client/tools/c3e_capture.py
python client/tools/c3e_report.py
```

The capture tool explicitly supplies `client/out/c3c-profile.json`; it records
executable/profile identities and timestamps. The report rejects stale capture
outputs, missing/duplicate vector outcomes and disagreement with expectations.

## C3d P2 measurements

**PARTIAL / FAIL; 0 of 9 pixel discrepancies closed.** All nine gated rebuilds
retain A4c's 577881 pixels >2 and label offsets -24 / -8. Each ran all 390
vectors with unchanged 387 PASS / 3 GAMECORE-exposure FAIL, then captured three
stable frames. Renderer/layout observations now include last-draw incoming
and child clips, image/grid source/destination rectangles, texture extent and
text origin/baseline, plus layout inputs. These are own-client observations.
No layout, shader, clipping or source-selection behavior was tuned.

To re-measure the retained final triplet against the unchanged A4c rectangles:

```powershell
python client/tools/c3d_measure.py --dir host/work/astra/20261010-c3d/a4c-09
```

The directory contains three read-only reference copies, three own frames
named `own-p2-1.png` through `own-p2-3.png`, and `own-p2-tree.json`. The wrapper
uses `a4_compare` with all 45 fixed regions from the committed A4c evidence;
its original CLI remains compatible. No AA rim, registration or masks are
introduced. See [questions](spec/c3d-open-questions.md),
[evidence](../stand/evidence/c3d-m1-pixels.json) and [REPORT](../host/REPORT.md).
Current native source/caption/clip/raster gaps prevent a justified pixel fix.

**MainMenu shown and RestoreUI complete; overall M1 remains PARTIAL.**
The unchanged FrontEnd/MainMenu run on the named cold-menu fixture. Of 45
attempted contexts, 22 finish paired Lua and registered callbacks, 23 fail;
21 are diagnostic-free. All three SetCivNames default-name flows complete.
All 20 EUI core includes finish ResetCache against SQLite data, and the former
20 Map.GetPlot lookups are absent because Game/Map are absent. EUI's separate
InStrategicView exposure/color-representation uncertainty remains a blocker.

Behavior vectors: **387 PASS / 3 FAIL**, 390 in 25 families. All 291 earlier
expectations pass unchanged. The three failures concern EUI color components;
no expectation or tolerance was changed. Native loader checks: **728 PASS**.
The 202 C3b diagnostics become **123**, including new explicit UNKNOWNs.
This is an implementation result, not owner-profile or reference acceptance.

The screenshot shows the industrial background, BNW logo, seven English menu
buttons, central ornamental frame and version `1.0.3.279` at 3840×2160 / scale 2.
Its SHA256 `7f1a77cf…` equals C3b's frame. Handler progress alone does not change
these pixels. See [C3c evidence](../stand/evidence/c3c-m1.json),
[REPORT](../host/REPORT.md), [handoff](spec/m1-main-menu-contract.md) and
[remaining measurements](spec/c2c-unresolved.md).

## Build and profile

Run from the repository root in PowerShell:

```powershell
python client/build.py
python client/tools/c3c_profile.py
client/out/client.exe --self-test --profile client/out/c3c-profile.json
```

Builds offline with the existing LLVM 19 / VC9 / SDK 7.0 toolchain, AMD64 VC90
CRT, system D3D11, d3dcompiler_47 and winsqlite3. Defaults use the sibling
`civ5/toolchain`, our own `civ5-r10/host/out/x64/r1_lua.{lib,dll}` and VP Lua51
headers. No Firaxis binary is opened, linked or loaded; no engine is initialized.
`--toolchain`, `--lua-dir`, `--lua-include` select existing local paths.

Before every compiler/linker and runtime shader compiler, free commit must be
at least 6144 MB. A lower result logs a 60-second wait, then retries, without
killing processes. Every reading/wait is retained in
`client/out/memory-gates.jsonl`; `build.json` records source hashes, commands,
exit codes and executable hash. This run recorded 210 readings, 198 admissions
and 12 waits of 60 seconds; minimum admitted free commit was 8078.10 MB.

`c3c_profile.py` retains the C3b mount declarations and freezes
`client/out/c3c-profile.json`. Its schema is **C3c-cold-menu-profile-1**, name
**C3c-debug-snapshot-runtime-fixture-v1**, owner parity **NOT VERIFIED**:

| Field | Meaning |
|---|---|
| database / localization / history | Immutable DATA copy under out/data, source identity, SHA256; localization also declares en_US |
| data_reads / copy_inputs | Original read identities and user-store source/copy hashes |
| settings.UserSettings | Whitelisted INI load inputs, with declared types |
| advanced_settings | Five persisted history tables; diagnostic snapshot of the same hashed history DB |
| file_availability | Hashed map-file availability; no map execution/loading |
| pregame_bounds / initial_pregame | Open-VP computational fixture, 64 initialized slots and global state; installed DLL parity unknown |
| provider_state.committed_options / cached_options | Separate objects keyed by getter name without _Cached; initialization equality is a fixture choice |
| provider_state.desktop | GetSystemMetrics in system-DPI-aware context, 3840×2160 in this run |
| provider_state.mode_list | Full ordered fixture list of six-result mode tuples; 1280×720, 1920×1080, 3840×2160, 60 Hz |
| provider_state.aa_samples / medium_leaders_allowed / gpu_decode | Declared capabilities, not owner measurements |
| provider_state.smtp_credential_present | Fixture false; no credential provider read or secret exported |
| provenance | DATA versus computational/display/cache/capability assumptions and owner parity limits |

The fixture's valid selected index is **2**. Owner FSResID **146** is retained
only as `provenance.persisted_FSResID`, never paired with the fixture list.
Missing required INI fields, database tables, columns or constants fail with a
profile/schema diagnostic. No missing value becomes a successful empty query
or universal zero. The Debug DB is a last-game snapshot, not a captured live
FrontEnd connection. Regenerating a profile reads current DATA. Vector runs reuse the already frozen
hash-named copies; absent copies are prepared through the same loader. Any hash
drift is an error, not permission to rewrite the vectors.

## A4c measured physical viewport

Use `--physical 3834x2120` for owner profile P2. It declares the physical
client/backbuffer size, not the outer window; omission keeps **3840x2160**.
The accepted form is lowercase `WxH`, positive integers up to 16384 per axis.
At scale 2, logical dimensions are `ceil(W/2), ceil(H/2)`, while projection
remains exactly 2: P2 is **1917x1060**, and odd 3839x2159 is 1920x1080.
M1, XML inspection and the rendering probe use this size; corpus vectors keep
their declared input dimensions.

```powershell
client/out/client.exe --install "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V" --mods "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS" --profile client/out/c3b-profile.json --physical 3834x2120 --m1 --screenshot host/work/astra/20261010-a4c/own-p2-1.png --dump-tree host/work/astra/20261010-a4c/own-p2-tree.json --dump-providers host/work/astra/20261010-a4c/own-p2-providers.json
python client/tools/a4_compare.py --dir host/work/astra/20261010-a4c --physical 3834x2120 --own-prefix own-p2
```

A4c's current 390-vector run is **291 PASS / 99 FAIL**, exactly as on launch
main; the 99 new C2c cases are not yet implemented by this C3b baseline.
They were executed and retained, not skipped. P2 pixel comparison is **FAIL**;
see [evidence](../stand/evidence/a4c-m1-comparison.json) and the
[measured C3d discrepancies](spec/a4c-c3d-discrepancies.md).

## Capture M1
The existing mount trace retains 23 eligible descriptors and six UI/import
mounts, 2156 indexed root entries, reverse priority traversal, exact include
order and selected source hashes. Cached enabled mods are not mounted as active
FrontEnd imports. `client/m1-inputs.json` and every public contract/vector remain
unchanged. No game DATA bytes enter git.

The mod DB and three user stores are copies beneath `client/out/data` and
`client/out/userdata`. Modding.OpenUserData enforces that boundary, including
reparse-point rejection. The M1 run writes no store values or owner options.

## Providers and execution

DB.Query returns restartable row iterators; CreateQuery retains a reusable
bound cursor. GameInfo uses callable table userdata and shared ID/Type row
caching; rows retain the specified NULL/boolean/float and metatable semantics.
GameDefines is a lazy data lookup. EUI.GameInfoCache remains unchanged Lua and
runs its PRAGMA/query/cache builder on these primitives. Read-only SQL is
required; boolean table-filter coercion and exotic column cases remain UNKNOWN.

The pre-game adapter loads INI, then advanced history, then current quick
options/version **before FrontEnd construction**. MainMenu reloads that shared
state through the real LoadPreGameSettings call. It retains -1/random, empty
name overrides, all 64 slots and named option sets. No Game, Map, Players or
Teams namespace is installed in the cold profile.

Options has the complete contracted cached getter table, the four current
getters, desktop/window result arities, capabilities, SMTP masking and bounded
resolution-cache synchronization. Apply/commit/reset operations remain separate
unsupported callbacks. Hidden Options currently stops at the uncontracted
Locale.GetSupportedLanguages lookup before its later audio calls; their
execution is **NOT RUN**, not implied by getter-vector results.

Text supports the bounded named-key upper forms without a dummy argument,
missing positional argument as empty evaluated form plus diagnostic, literal
and named colors, reset versus pop, real icon/font lookup, NEWLINE, LegalScreen
copyright glyphs and Obscure stars in the EditBox's actual font. GetText keeps
the raw string. EULA curly quotes, mixed-font alignment, wider Unicode and IME
remain outside the bounded text contract.

LuaEvents dispatches synchronously, does not replay the early InstalledPanel
calls, and has no CallImmediate. SystemUpdateUI keeps distinct queue records.
Programmatic check/edit/slider/pulldown changes do not synthesize interaction
callbacks. Trace sequences show ActivateDLC return, settings reload return,
cursor restore, MainMenu's own post, shown return, explicit fixture queue drain
and RestoreUI entry/exit. This establishes the own-client order, not native
frame scheduling or DLL-triggered rebuild events.

## Capture and accounting

```powershell
client/out/client.exe --install "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V" --mods "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS" --profile client/out/c3c-profile.json --m1 --screenshot client/out/m1.png --dump-tree client/out/m1-tree.json --dump-providers client/out/m1-providers.json
python client/tools/c3c_report.py
```

M1 screenshot mode uses a hidden own window and the exact D3D11 backbuffer,
without hover/click input, pointer, masks, resampling or overlays. After a
600 ms settle it records `m1.png`, `m1-2.png`, `m1-3.png` at least 600 ms apart
in the same process, with QPC timestamps and hashes. The report reuses A4's PNG
decoder and strict RGB stability comparison. Exit **2** means an explicit
partial result; exit 1 is fatal. Exit 0 alone cannot qualify owner acceptance.
Without --screenshot the own window is visible and runs until closed.

- `m1-tree.json`: geometry, ownership, visibility, initialization and selected sources.
- `m1-providers.json` / `m1-calls.json`: calls, arguments, typed results/arity or diagnostics, callback entry/exit sequences.
- `m1-contexts.json`: all 45 paired attempts and 96 includes, source/XML hashes, generation, completion, failure stage, callbacks and diagnostics. Lua completion and diagnostic-free status are separate.
- `m1-lua.json`: exact paired/include execution records and failure text.
- `m1-events.json`: shown/post/RestoreUI observations and synchronous/queued event records.
- `m1-provider-state.json`, `m1-pregame.json`, `m1-provider-effects.json`: caches, all slots, both settings-load stages, activation and side effects.
- `m1-missing.json`: every direct, global-exposure, XML, callback and cascade diagnostic, including hidden contexts.
- `m1-mounts.json`, `m1-assets.json`, `m1-include-list.json`, `m1-unresolved-includes.json`: ordered mounts, source winners, read identities and include candidates.
- `m1-profile.json` / `m1-stability.json`: measured own viewport/device, three frame identities/timing and A4-equivalent RGB stability; byte comparison to C3b.
- `m1-comparison.json`: every one of C3b's 12 remaining labels (202 records), new labels/providers, context counts and artifact hashes.

## Verification and remaining frontier

```powershell
python client/tools/run_vectors.py
client/out/client.exe --loader-tests --install "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V" --mods "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS" --profile client/out/c3c-profile.json > client/out/loader-results.json
python -m unittest discover -s client/tools -p 'test_*.py'
python client/tools/contract_vectors.py --self-test
python client/tools/contract_vectors.py
```

The vector executable receives only IDs and input stimuli; expected values and
comparison tolerances stay in Python. Missing results are FAIL, never skipped.
The old ENV supplied-gamecore vector retains its explicit isolated test profile,
which is distinct from cold M1. `--family` is a diagnostic subset and overwrites
the summary; final evidence must use a full 390-vector run.

**387 PASS / 3 FAIL**; failed vectors are GAMECORE-exposure missing-civilization
color fallback, Rome colors and minor colors. EUI tests `InStrategicView ~= nil`
to select its Color representation. Its cold exposure is uncontracted; the
fixture leaves it absent and logs UNKNOWN. EUI finishes with packed numeric
colors instead of the vector's Civ5 component tables. No callable success stub
or substituted EUI.Color fixes this discrepancy. A new analyst contract is
needed; native float conversion versus decimal color expectations also needs
review once that branch is specified.

The inherited SetToolTipString/SetToolTipType storage-only adapters now reject
cold-profile calls explicitly: C2-TOOLTIP is not contracted. The separately
contracted NET-menu localized tooltip assignment remains available.

Other reached blockers are Locale.GetSupportedLanguages, Locale.ToLower,
Locale.Compare, BuildInstanceForControlAtIndex, SetToolTipString, Path.GetFileName and EULA
Unicode wrapping. Exact sites/cascades are in the evidence. Unreached audio
knob/language APIs remain NOT RUN under C2-OPTIONS-menu-14. Later navigation,
input/IME, SQL edge cases/cache rebuilds, MapModData identity, native activation/
event timing and live owner data/display/cache/source selection remain UNKNOWN.

Loader totals: 147 FPK packages, 441 entry digests, 117 DDS headers, 12 ggxml and
11 tile pairs = 728 PASS. Pixel decoding is separately 104 PASS / 13 UNSUPPORTED.
44 Python checks pass; schema checks cover 390 vectors/25 families plus 29
rejection cases. Schema validity is not behavioral conformance.

No original game/engine run, reference pixel comparison, installation, download,
push or merge occurred. The 14a boundary was respected: no analyst artifacts,
.env or Firaxis EXE/DLL inspection; no protected input or other-worktree changes.
The only authorized outside-tree write is the C3c pipeline status. Final review
is implementer/Ponytail self-review, not independent acceptance. All-hidden and
owner M1 acceptance remain blocked; unverified native/reference work is NOT RUN.

C6d adds qualified visible strategic terrain, feature/wonder and relief quads
on the CL3 snapshot at `C6c-declared-C6b-camera-v1` (**declared test camera**,
3834x2120 RGBA8 UNORM, one sample). Its T129 frame draws 73 terrain plots,
9 features, 20 relief sprites and 12 inherited resource icons; hidden plots
are omitted. River supplied-cell UV and grid inset are implemented, while
real river joins remain gaps. `sv_c6d_setup.py` preserves the accepted CL3
inputs; `sv_c6d_tests.py` checks knowledge barriers and actual GPU readback.
C6 is 345 PASS / 0 FAIL / 90 NOT RUN of 435; M1 remains 707/707 and
`8f206612…`. See [C6d evidence](../stand/evidence/c6d-strategic-terrain.json)
and [open questions](spec/c6d-open-questions.md): native conformance is
**NOT VERIFIED until A6**, and C4d owns the separate CL4/HUD work.
