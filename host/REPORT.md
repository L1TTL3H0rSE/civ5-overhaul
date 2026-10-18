# CL18

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 18 October 2026, branch codex/CL18 from 65f41eb.**
The final bundle is `E:\civ5-cl18-20261018\host-out\cl18`: civ5core64 `005f3b0d`. civ5host64 `aad40cd3`,
CvGameCore_Expansion2 `5acc5e02`, r1_lua `6811db72`, r1_sqlite and zlib1 are CL17's, by hash. No VP patch, no gamecore
relink.

- **Interim resume contract** (host/CONTRACT.md top, every row INTERIM, from vp-src and the installed consumers):
  - `PublishActivePlayerTurnStart` → `ActivePlayerTurnStart()`;
  - `SetEndTurnBlockingChanged(prev, new)` → `EndTurnBlockingChanged(prev, new)`;
  - `UpdateEndTurn`/`PublishEndTurnDirty` → `SerialEventEndTurnDirty()`;
  - `setDirty(bit, true)` → one coalesced transport per bit per frame. The complete 37-bit table has 10 bits with
    a transport; `false` cancels;
  - `setInterfaceMode` → `InterfaceModeChanged(old, new)` only on a change;
  - `GameplayUnitShouldDimFlag` → `UnitShouldDimFlag(owner, id, dim)`;
  - a native selection change → `SerialEventUnitInfoDirty`, after which UnitPanel emits `UnitSelectionChanged` itself;
  - the cycle counter → the new idle ABI `civ5core_ui_cycle_frame` (the DLL's `UpdateSelectionList` with the
    user's AutoUnitCycle).
- **The frames.** C5m's "resume" callbacks are two native frames:
  - The **R129 frame** (6,180 records, more than one 4096-record pull) already holds the T129 activation:
    `PublishActivePlayerTurnStart`, `setCycleSelectionCounter(1)`, `SetEndTurnBlockingChanged(-1, 2)`.
  - The **resume frame** (9 records) holds `SetEndTurnBlockingChanged(2, 3)`, `UpdateEndTurn` and 5 dirties.
- **Head unit.** The owner's `AutoUnitCycle = 0` turns both the DLL's and ActionInfoPanel's auto-selection off. At T129
  idle there is no head unit, which is the original state. The first selection is the original End Turn button
  (`A UNIT NEEDS ORDERS` → `GetFirstReadyUnit`), which selects **1002**. UnitPanel CycleLeft then selects 1758, then
  1003. With AutoUnitCycle on, ActionInfoPanel would pick 1002 and the DLL's `findUnit(0,0)` would pick 1003.
- **Probe `state18-04`** (final core): Library `production_push 1 4 BUILDING_LIBRARY`, then resume, then
  **fortify 3/3**. Each fortify is the original click, one command, through the original controls. **End Turn →
  T130 YES.** **TopPanel `Turn: 129` YES**, both at R129 and at idle. Every raw pair is 0 bytes. The only refusal is
  UnitPanel's ribbon `Player.GetUnitByID` at R129 (window).
- **Engine.** Besides the ABI, there are three changes:
  - `UI.SelectUnit` follows C5-SELECT-02 (the unit alone = replacement);
  - `IsProcessingGameCoreMessages` returns false (it was an unsupported stub, and the End Turn click ended the
    process);
  - `window_reads` in `civ5core_choice_lua_operations`.
- **Q7 ADMITTED.** `Unit.MovesLeft` is admitted in the choice window. The exit listener's `UI.SelectUnit` inside
  the response is staged and applied after `ok`. Measured in `state18-05` (`--last-selected`): 1002 is head-selected
  at T129, then T130.
- **Unchanged client** `cl18-m3-01` (exe `6e9cf757`). It reaches 2/2 answers, the notification, the Library and T129
  idle, then stops BLOCKED at C5B-CONTROL CycleLeft (no head unit; it delivers no contract rows). Its exit listener
  passes `MovesLeft` but runs after the response, so `SelectUnit` refuses there. This is client work (C5n).
- **Regressions:** **50 PASS / 0 FAIL / 110 NOT RUN** on the final bundle (one native slot, batches cl18-batch-1 and cl18-batch-2b, each within 110 minutes). CL17's 3 FAIL rows: 3 PASS, 0 FAIL. CL17's 93 unreached rows: 47 PASS, 0 FAIL, 46 NOT RUN. CL17's 64 PASS rows: 0 PASS, 0 FAIL, 64 NOT RUN (budget; cl2 missing inputs). The CL17 FAIL causes were stale expectations. The cl9-choice and cl9-readbacks refusal inventories did not know the CL16 window reads (`window_reads`, additive) or the CL15–CL17 returned-choice ABI/UI admissions. cl9-mandatory-checkpoint compared the CL13 `running-memory-gates.jsonl` admission telemetry as a gameplay journal; CL12 already excludes it the same way.
- **Gates.** Memory: 784 gate records, 0 waits, minimum free commit 5940 MB. Disk: 1693 records, 0 waits, minimum E 388.1 GB, C 109.3 GB. Nothing was killed; Docker untouched; nothing written to C: (besides the worktree) or D:.

[Evidence](../stand/evidence/cl18-resume-callbacks.json) · [contract](CONTRACT.md) · [README](core/README.md#cl18)


# C5m

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), CL16 then CL17 (from 17:22), 18 October 2026.**
Final build-02: exe 772b8bc6…, commit 28fbb09, core cl17 a2cc6a3b. Build-01 (14cb3b2e…, cl16) is recorded too.

- **Reproduction (cl16).** dev00 stops as C5l did: CameraView.lua:129, CityBannerManager.lua:998 and
  CityView.lua:1823 refuse with MEASURE-C6H-HEIGHT, and there is no Library button.
- **Decision 130.** `HexToWorld`/`GridToWorld` return the computed c6h XY and an explicitly unresolved Z
  (null; NaN in Lua; `w` = 1). Nothing is substituted. Sinks that receive it keep XY, are not projected and draw
  nothing: 66 sentinel anchors, 0 nodes drawn under them. The sentinel reaches no engine native, and no consumer
  branches on Z. New ledger class **UNRESOLVED-Z** (per context, file:line). M2 stays **120/125** on both builds:
  CityBannerManager (7) is UNRESOLVED-Z with 97 counts; CameraView (addin 139) is issued 3 and stops later.
- **CityView on cl16.** It passes `UpdateWorkingHexesNow`. A nil highlight color (1843) and an overflowing Meter
  percent (1371) are kept UNKNOWN: null payload, nothing drawn. The list builder then hits the engine's refusal
  of `Game.IsUnitRecommended` (1298).
- **CL17 (verified 17/17; cl16 set aside).** The client delivers `ui.updateCityScreen` as
  `SerialEventCityScreenDirty()` and the Lua-fired `SerialEventExitCityScreen` synchronously, and reads
  `ui.RemoveNotification` by its engine names (`iID`, `ePlayer`).
  - The list builds: units 10, buildings 6, wonders 1.
  - The original Library button (voids 1, 47; CityView.lua:1178) submits exactly
    `1 6 129 human_active 0 1174 production_push 1 4 BUILDING_LIBRARY` → `ok`. Flags equal the plain click's.
  - The continuation resumes `ok` to T129 idle (775 BC). **1/5 actions.**
- **Stop.** The fortifies need a selected unit, and there is no live original selection control. No unit is
  head-selected, so UnitPanel is hidden, and ActionInfoPanel still says PLEASE WAIT. The engine's
  `PublishActivePlayerTurnStart`, `SetEndTurnBlockingChanged`, `UpdateEndTurn` and `setDirty` callbacks have
  only Q-gated Lua mappings (Q05/Q06/Q08). Fortify ×3, End Turn and H130: NOT RUN.
- **For CL17.** `UI.GetLastSelectedUnit` is non-nil in the client session, so `Unit.MovesLeft`
  (CityView.lua:2765) is refused inside the Library response. The answer is unaffected.
- **TopPanel.** NOT RUN: CL17 names no `ui.setDirty` mapping. At T129 idle it shows Turn 128.
- **Gates (build-02).** M1 707/707, self-test, P2 8f206612 ×3, SV 915/22/131, 7 suites + self-tests. C7d
  accept (3 generations) and fresh PASS, owner listing unchanged, manual/quick/fresh equal (CurrentTime only).
  Live refusals 4/4.
- **Repeat (repeat-02).** Equal at R129, Library and T129-idle: observation, legal, UI, HUD, state at R129,
  commands and refusals. Core requests are equal without pid; calls differ only in Localization. Frames differ
  only in the clock area. H130 NOT RUN.

[Evidence](../stand/evidence/c5m-m3.json) · [open questions](../client/spec/c5m-open-questions.md)

# C5l

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), CL16, 18 October 2026.** Continues C5k on bundle cl16
(core 312bc742…). Build-01 (exe 03f684c0…, commit a4ef4b4):

- **M2 restored to 120/125.** InfoCorner.lua:61 indexes `Controls.PDButton`. The loaded InfoCorner.xml declares
  it at line 18, inside PullDown `ButtonData`, so it is not missing from the source: the client's construction
  left ButtonData IDs out of the owner's controls. Fixed on the client side; data unchanged.
- **Empty production list: traced.** The list is built by EUI `UpdateCityViewNow` → `UpdateCityProductionQueueNow`.
  CityView's own load-time `SetUpdate` request triggers it on the first frame after the city screen opens, so
  no synthetic refresh is needed. It failed at CityView.lua:2376: `SetText(nil)` was refused by our control
  (fixed per C4-HANDLES-17). It now fails at 2382→1823 `HexToWorld`: the client has no composed terrain raster
  (MEASURE-C6H-HEIGHT), and the contract forbids substituting a height. The engine refuses nothing in this
  chain. Library, `production_push`, fortifies, End Turn and H130 are NOT RUN.
- **For CL17 (off the M3 path).** YieldIconManager.lua:523 `Map.GetPlot` and :552 `Map.PlotXYWithRangeCheck` are
  refused in the returned choice window.
- **TopPanel at R129: Turn 128.** It has 0 refusals, and its frame update completes. Its refresh flag is set only
  by dirty events, and the client does not map the engine's `ui.setDirty` bits to them (C5-DIRTY-05 UNKNOWN).
- **Gates.** M1 707/707, self-test, P2 8f206612 ×3, SV 915/22/131, 7 suites + self-tests. C7d: accept 3
  generations PASS, fresh PASS, manual/quick/fresh equal (CurrentTime only), owner listing unchanged.
- **Repeat.** repeat-01 is equal at R129 (observation, legal, state, commands, refusals; core requests
  without pid; 131 Localization calls lines; frame differs only in the clock-anchored top-right stack).
  Live refusals 4/4.

[Evidence](../stand/evidence/c5l-m3.json) · [open questions](../client/spec/c5l-open-questions.md)

---

# CL17

**PARTIAL — ENGINE, 18 October 2026 (Claude Code, Opus 5.5).** CL17 is the engine side of the R129
production answer: what EUI CityView needs, inside the returned mandatory choice, to build its
selection list and to answer from the original Library button ([contract](core/README.md#cl17)).
The C ABI is unchanged. Evidence: [cl17-cityview-list.json](../stand/evidence/cl17-cityview-list.json).

1. **Why C5k's list was empty.** EUI CityView builds the list only from
   `Events.SerialEventCityScreenDirty` (CityView.lua:2722). The core's request for it is
   `ui.updateCityScreen`, published by `DoSelectCityAtPlot` together with ClearSelectionList,
   selectCity, CityScreenChanged(up) and CityScreenEntered. The client retains that request and never
   runs it. Delivered and ticked in the probe, the list chain made 4225 native calls, 103 distinct.
   Two were refused: `Game.IsUnitRecommended` and `Game.IsBuildingRecommended` (the advisor marks,
   1298). Their refusal aborted the update at the first item.
   - Admitted as choice-window reads, with the advisor range checked; `IsProjectRecommended` is
     admitted with them.
   - Result: 0 refused, **0 bytes**, 18 buttons, Library at voids (1, 47).
2. **The original click.** The Library button's `Mouse.eLClick` runs inside the choice response and
   stages exactly `production_push 1 4 BUILDING_LIBRARY`. Its auto-close tail (ExitCityScreen ->
   CityView's exit listener) needed three engine changes:
   - `UI.ClearSelectedCities` is new. It is staged and applied only after the accepted answer.
   - `UI.GetHeadSelectedUnit` was refused by the reentry check; it is now admitted as a read.
   - `UI.GetLastSelectedUnit` is new, backed by the adapter's tracked last selection. It is nil here.

   Then come resume, fortify ×3 and End Turn: probe `state17-08` reaches **T130** on the final binaries.
3. **TopPanel at T129.** In the returned choice, CurrentTurn reads "Turn: 129" (775 BC). The End Turn
   state is blocking type 2 (production) with notification 324. Nothing is refused and nothing was
   admitted for it.
4. **Contract.** `ui.updateCityScreen` maps to `SerialEventCityScreenDirty()`, followed by the context
   update. For the type-16 popup, the fields are from vp-src: CvPopupInfo has no
   Choice/Data4/Data5/Priority, so nil is the contract. Both are in [CONTRACT](CONTRACT.md); the exe
   mapping is not established.
5. **Unchanged client.** The client was built from this worktree (`cl17-m3-01`, final bundle). It
   gets 2/2 decisions and the production notification, and CityView opens. It is then BLOCKED at
   `C5B-CONTROL` (Button 1/47: 0 matches). The cause: `ui.updateCityScreen` is still "retained; city
   renderer NOT RUN", and no list native was reached. The client work for C5l:
   - deliver that request;
   - provide `UI.SetCityScreenViewingMode`;
   - dispatch the Lua-fired `SerialEventExitCityScreen` synchronously.

   Library and H130 through the client: NO.

Bundle `E:/civ5-cl17-20261018/host-out/cl17`: civ5core64 `a2cc6a3b…` and civ5host64 `aad40cd3…` are
rebuilt (host.cpp includes the changed adapter header). Gamecore, Lua, SQLite and zlib are CL16's by
hash. No VP patch.

Regressions: **64 PASS / 3 FAIL / 93 NOT RUN** on the final bundle (one native slot, two batches: 14:16–16:06 and 16:06–17:15 local). Rows CL16 did not reach: 64 PASS, 3 FAIL, 46 NOT RUN; CL16's 47 PASS rows: 0 PASS, 0 FAIL, 47 NOT RUN (budget; cl2 missing inputs). The 3 FAIL rows had not been run since CL13, so this is their first run since then. `cl9-choice-research_free` and `cl9-readbacks` fail in their own allowed-native list check at `Game.GetResourceUsageType`. That read is in `cl12CallbackReads`, which `cl16WindowRead` admits in the choice window since CL16; it is not a CL17 change. The rows' expected lists predate that admission. `cl9-mandatory-checkpoint` fails with "Gameplay journal presence differs across continuation". The causes are NOT VERIFIED within the budget and need a re-run on cl16 to attribute.

# CL16

**PARTIAL — ENGINE, 18 October 2026 (Claude Code, Opus 5.5).** At the R129 production choice the
engine stopped C5j's client in three places, and one load event was missing. CL16 measures and
resolves all four on the engine side ([contract](core/README.md#cl16)).

1. **The leave after the accepted answer.** `UI.SetLeaderHeadRootUp(false)` is admitted at the returned
   mandatory boundary (LeaderHeadRoot.lua:370/361), only when the engine has already left. The installed
   `OnLeavingLeader` now dequeues LeaderHeadRoot with no input: 2 natives, 0 refused, 0 commands,
   **0 bytes**. The original order is kept: the leave is delivered at the boundary, and nothing is moved
   before it.
2. **Choice-window reads.**
   - NotificationPanel `UpdateCivListNow`: `GetEspionageSpies` on the active player (1403),
     `UI.HasMadeProposal` and the CL12 reads. 3201 natives, 0 refused, **0 bytes**.
   - TopPanel per-frame update and `UpdateTopPanelNow`/`ScanGP`: 64 getters. 683 natives, 0 refused,
     **0 bytes**.
   - AI progress: only `UI.IsPopupUp` is admitted. TopPanel's mid-AI-turn game reads stay refused,
     because there is no boundary at which to measure them. Step dumps 1..10 are byte-equal with and
     without the progress ticks.
3. **GameplaySetActivePlayer at load.** The DLL's only producer is `CvGame::setActivePlayer`, and it
   fires only when the player changes and graphics are initialized, which is never true at a
   single-player load. The original first-load producer is therefore exe-internal and **not
   established**. Interim: the new `civ5core_load_active_player` returns `[0,-1]`. Delivered at load,
   it reaches 4 listeners with 12 natives, 0 refused and **0 bytes**, and RandomVCPopup →
   `SetHide(true)`.
4. **Probe.** The installed Lua runs on the final core (`state16-04`, PASS): leave, civ list, TopPanel,
   then the CL15 chain `notification_activate 324` → `city_select` → CityView →
   `production_push 1 4 BUILDING_LIBRARY` (y=4 equals the original `not CtrlKeyDown()`, bAppend) →
   resume → fortify ×3 → End Turn → **T130**.

Unchanged client (`cl16-m3-02`, client's own environment):

- Both answers are accepted and the R129 checkpoint is taken.
- The leader panel is gone (all leave listeners complete), and nothing is refused at R129.
- It is blocked at the Production button, which RandomVCPopup occludes: the client does not deliver the
  new load event yet. TopPanel still shows Turn 128, because no update request is delivered at R129.
- Both are client work (C5k). Production click, Library and H130 through the client: NOT reached.

Bundle `E:/civ5-cl16-20261018/host-out/cl16`: civ5core64.dll
312bc742385b0b49032e82db0e3a23b79c3c2d3525dfd5791c0f242120fc4d90. Everything else is reused from cl15
by hash, and no VP patch is added. Regressions: **47 PASS / 0 FAIL / 113 NOT RUN** on the final bundle (one native slot, two batches of ≤105 min): CL14's 20 PASS rows that CL15 never reached 20/20 PASS; CL15's 48 PASS rows 27 PASS, 21 NOT RUN (budget); the 92-row remainder NOT RUN (budget; cl2 missing inputs)

---

# C5k

**PARTIAL — IMPLEMENTER 14a, 18 October 2026 (Claude Code, Opus 5.5), bundles cl15 then cl16.**
cl15 (dev01, build-01, repeat-01): C5j build 04 reproduced exactly (`9 0`/`16 0`, T129 mandatory choice,
R129 frame `330991a8…`, LeaderHeadRoot.lua:370 refused, notification 324 occluded by RandomVCPopup, live
refusals 4/4); repeat equal at R129 (journals differ only by core pid and Localization lookups of the random
load tip). Build-01 exe c731c18c… gates: M1 707/707, self-test 0, P2 8f206612, SV 915/22/131, M2 120/125, suites
default/c5e/c4o/c7c/c4q/c4s/m4 PASS, C7d accept/fresh PASS, manual/quick/fresh equal (CurrentTime only).
cl16 (E:/civ5-bundles/cl16, appeared 11:24 local; core 312bc742…, the other 16 files equal to cl15; dev02–dev07):
leave completes (all five LeavingLeaderViewMode listeners, LeaderHeadRoot 370/372), no popup left; the
load's `civ5core_load_active_player` (CL16 interim contract) reaches 75 listeners in registration order and
RandomVCPopup hides itself; original NotificationPanel Production → exactly `notification_activate 324`
(choice response, reply ok); `ui.AddPopup` (type 16, Data1 1174) → `Events.SerialEventGameMessagePopup` (only
the CvPopupInfo fields; Choice/Data4-5/Priority UNKNOWN, nil) → EUI CityView `UI.DoSelectCityAtPlot` → core
`city_select 65 33` (selected 1174, production_requested); original CityView draws. Stop: EUI's selection list
(BuildingButtonStack/UnitButtonStack) has 0 item buttons, so `production_push` cannot be clicked. 0/5 actions,
H130 NOT RUN. Client changes: storage plumbing, R129 dry run, production-flags check (expects
`production_push 1 4 BUILDING_LIBRARY`, equal to CL15's probe), Escape refusal on the HUD, load active-player
delivery, AddPopup mapping, choice-command outcome from the reply envelope, city selection confirmed from the
core journal. Evidence `stand/evidence/c5k-m3.json`; questions `client/spec/c5k-open-questions.md` (Q7).

# CL15

**PARTIAL — ENGINE, 18 October 2026 (Claude Code, Opus 5.5).** R129 through the
original Lua. At the T129 mandatory production choice the client's refresh ABI
calls (`ui_read`, `hud_ui`, notification cache/update/push, `ui_set_input`) were
refused ("core calls cannot reenter an engine operation", C5i build 08); they
are now admitted in the returned choice window outside a transaction (10 raw
pairs, **0 changed bytes**). `civ5core_lua_pending_response` now answers a
returned mandatory choice with exactly one staged original call. CityView's
choice-window reads add the key state, `GetUnitPortraitIcon`,
`GetHeadSelectedUnit` and `Plot.GetWorkingCity` (each found refused by the probe
or the source, then admitted).

Final-bundle native probe `state15-19` (core 9f3ac812…, exit 0, **PASS**): the
installed NotificationPanel `GenericLeftClick` submits exactly
`notification_activate 324`; the native activation queues `ui.AddPopup`
(BUTTONPOPUP_CHOOSEPRODUCTION, Data1 1174); the installed CityView popup handler
calls `UI.DoSelectCityAtPlot` (`city_select 65 33`, city screen up); CityView's
full `UpdateCityViewNow` runs 783 native calls (73 names) with **0 refusals and
0 changed bytes**; the installed `handleBuildOrder` submits exactly
`production_push 1 4 BUILDING_LIBRARY` inside `pending_response`; the resume
reaches T129 `human_active`; fortify 1002/1003/1758 (UnitPanel predicate
`Game.CanHandleAction(MISSION_FORTIFY)` true) and End Turn
(`Game.CanDoControl(CONTROL_ENDTURN)` true) reach **T130** (`mandatory_choice`,
blocking_type 2). Goodbye (LeaderHeadRoot `OnClose`) after the committed Refuse:
refused at `UI.RequestLeaveLeader`, **0 commands, 0 bytes** — the Refuse already
left the leader view; the client should not click it.

Unchanged client (built from this worktree, build-05 core): `9 0` and `16 0`
accepted, the continuation returns T129 and the R129 refresh now completes; it
stops at its own R129 checkpoint reading `state_step_3.bin` (binary state dumps
are not enabled in the client environment). Client notification/CityView/
fortify/H130: NOT reached (client work).

Bundle `E:/civ5-cl15-20261018/host-out/cl15` (for `E:/civ5-bundles/cl15`):
civ5core64.dll 9f3ac8125765246b8035d86599bc8fa493897d70882f8a472138a06194b28153;
civ5host64.exe 09310030…, CvGameCore_Expansion2.dll 5acc5e02…, r1_lua 6811db72…,
r1_sqlite 2e6fcab7…, zlib1 cb7ab378… reused from CL14 by hash. Regressions:
**48 PASS / 0 FAIL / 112 NOT RUN** on the final bundle (one native slot, two batches): cl8-refusals PASS (CL12-profile allowance for `UI.HasMadeProposal`), trade-accept-hostile PASS, all 15 cl9-choice rows CL14 skipped PASS; CL13's 66 PASS rows: 31 PASS, 0 FAIL, 35 NOT RUN; CL13's 94 NOT RUN rows: 17 PASS, 0 FAIL, 77 NOT RUN (111 by budget, cl2 missing inputs). Batch 1 was stopped at 05:35 local by the agent shell's 2-hour background limit (its in-flight row cl7-case-city_liberate is NOT RUN there and PASS in batch 2).

---

# C5j

**PARTIAL — IMPLEMENTER 14a, 18 October 2026 (Claude Code, Opus 5.5), CL14 bundle** (`civ5core64`
7bc2ce11…, civ5host64 09310030…, gamecore 5acc5e02…, r1_lua 6811db72…; SHA256SUMS verified; no
cl15 bundle had appeared before 06:02; cl15 is
treated in the last bullet). Inputs were rebuilt with C5i's recipe
(`CIV5_C5H_BUNDLE=cl14 c5h_prepare.py`) into `E:\civ5-c5j-20261018`.

- **Reproduction (build 01):** C5i build 08 exactly: Back `diplomacy_choice 9 0`, Refuse
  `diplomacy_choice 16 0` (2/2), T129 `pending_decision`/`mandatory_choice`, blocking_type 2. The
  four decision frames are byte-equal to build 08; only the pre-leader progress frames differ (wall
  clock).
- **R129 inside the choice (implemented):** while a returned mandatory choice is pending, an
  original click runs in `civ5core_lua_choice_response`. The CL9-wrapped natives
  (`UI.ActivateNotification`, `UI.RemoveNotification`, `Game.CityPushOrder`) are kept for it, and
  their `choice_commands` become the command rows. The callback pump makes no raw-input,
  notification-update or HUD-refresh calls there. `civ5core_ui_notifications` is refused ("core
  calls cannot reenter an engine operation"), so the engine's copied `ui.AddNotification` payload is
  delivered instead. NotificationPanel then receives 323 and 324 ("Rome is ready for a new
  construction project."), and the R129 checkpoint/frame is taken inside the choice. After the
  answer, End Turn accepts a returned T130 mandatory choice as H130.
- **Leftover leader panel (engine boundary, CL15):** the original Refuse already leaves the leader
  view (TradeLogic.lua:607-608 `DequeuePopup` + `RequestLeaveLeader`). The engine's
  LeavingLeaderViewMode then reaches `OnLeavingLeader`, where `UI.SetLeaderHeadRootUp(false)`
  (LeaderHeadRoot.lua:370) is refused: "CL9 UI operation refused during a mandatory human choice".
  `DequeuePopup` (372) never runs, and the panel stays on top of the production notification
  (`C5B-CONTROL … void1 324: 0`). Goodbye is not needed by the original, and `OnClose` (361) hits the
  same refusal. 0 commands either way.
- **Second blocker (client contract):** VP's InGameUIAddin RandomVCPopup is never hidden, because no
  load-time `GameplaySetActivePlayer` is delivered (UNKNOWN in m2-event-sequence.md). Its
  `BGBlock_ClearTopBar` ConsumeMouse box takes HUD clicks below y=30, so the button is occluded even
  after the panel is gone (dev-06).
- **Live C5e refusals 4/4:** stale and wrong-speaker stamps at France, a duplicate of the committed
  Back, and Escape at the leftover root (InputHandler 516 → `OnClose`, refused at 361). Each submits
  0 commands, and the native sequence is unchanged.
- **Repeat:** a second full run from the same input is equal through R129: checkpoint observation
  and state hashes, the R129 frame, the leftover-panel record, refusals and the final boundary. The
  Refuse prefix is equal field by field.
- **Not reached:** R129 answer, 0/5 actions, H130. **H08** is not changed (Q6).
- **CL15 (appeared 06:02):** SHA256SUMS verified; only civ5core64 changed (9f3ac812…). The cl14 core is
  set aside. On cl15 the same exe (build 04) reaches the same R129 boundary: LeaderHeadRoot.lua:370
  is still refused, RandomVCPopup still occludes, and the live refusals are 4/4. M1/SV/M2 and the
  suites are kept; C7d results are in evidence. CL15 did not target these admissions (Q1/Q2/Q4).
- **Kept:** M1 707/707 + self-test, P2 8f206612, SV 915/22/131, the seven suites with self-tests,
  M2 120/125 (gained 1, none lost), C7d accept (3 generations) and fresh PASS with manual/quick/fresh
  equal (CurrentTime only), owner listing unchanged. These gates ran on build 02 (5818643…) and again on the final
  source, build 03 (client.exe f75bbd219660f862…, adds the C5B-CONTROL rejection diagnostics). Repeats
  `c5j-repeat-02` and `c5j-repeat-03` are both equal through R129. Previews are in
  `host/work/astra/20261018-c5j`; hashes are in evidence.

# CL14

**PARTIAL — ENGINE, 17 October 2026 (Claude Code, Opus 5.5).** The original TradeLogic
Refuse now completes inside `civ5core_lua_pending_response`. The staged state-4
`ClearItems` clears the UI scratch deal at the original point (TradeLogic
`OnBack` clears before `DequeuePopup`). A `CreateDeal`+`CopyFrom` backup is
restored on any refusal. The nested NotificationPanel `UpdateCivListNow` reads
of the cleared deal (`IsPossibleToTradeItem` at 1526/1531/1543/1560) are
admitted, and so is the minor-row `CanMajorBullyGold`
(CityStateStatusHelper.lua:203). Variant choice: an eager clear can be measured
as equal without re-deriving CvDeal rules, because the reads run on the real
native object in the original state.

Final-bundle native probe `state14-08` (exit 0): inside the answerless state-4
response the scratch deal has 0 items. `IsPossibleToTradeItem(gold)` is true
for all 13 met majors, against false for all 13 on the filled deal: without the
clear the ribbon's gold column would differ. The raw pair (50,357,477-byte
snapshots) has **0 changed bytes**, and the scratch dump after the refusal
equals the dump before. Nine atomic refusals change 0 bytes each: ChangeGold,
wrong recipient/arity, AddGoldTrade, a second ClearItems,
GetTotalValueToMe(deal), wrong-speaker close, duplicate close and a second leave.
The 12 CL12 window pairs and the state-12 response pair are again 0 bytes.
Installed TradeLogic `OnBack` is **accepted: `diplomacy_choice 16 0`**, with the
nested chain values inside the answer equal to those of the refused response.
The run reaches T129 mandatory_choice (blocking_type 2), and the standalone
replay is byte-equal. The native R129 tail admits everything on the path with
no new admission: DoSelectCityAtPlot, the original CityView
`Game.CityPushOrder(Library)` via the choice response, the continuation, three
fortifies and End Turn. It reaches **T130**.

Unchanged client (client.exe 877a0e5f..., built from this worktree, final core
7bc2ce11): Back accepted (9 0), Refuse accepted (16 0), all ten leader-message
subscribers complete. The continuation returns T129 mandatory_choice, where the
client's own M3 loop stops ("C5d unexpected decision: null"; it expects only
diplomacy decisions while `m3_pending`). Client R129 actions/H130: NOT reached
(client work).

Bundle `E:/civ5-cl14-20261017/host-out/cl14` (for `E:/civ5-bundles/cl14`):
civ5core64.dll 7bc2ce11188a1ccc639576939c26e40f41959eab01a177ad519c5f23c8ae2568,
civ5host64.exe 093100307f698ada080bcc92eed65d96c70a403a4a42fc67113fca415f9e405e.
CvGameCore_Expansion2.dll 5acc5e02..., r1_lua 6811db72... and r1_sqlite
2e6fcab7... are **reused from CL13 by hash**; their sources are unchanged, so
there is no relink. Memory gate decision 118 is in `host/memory_gate.py`.
Regressions on the final bundle (one native slot): **20 PASS / 2 FAIL / 138 NOT RUN** (CL13's 66 PASS rows: 7 PASS, 0 FAIL, 59 NOT RUN; CL13's 94 NOT RUN rows: 13 PASS, 2 FAIL, 79 NOT RUN); FAIL: cl8-refusals (a pre-CL12 expectation that `pcall(UI.HasMadeProposal, 0)` refuses; since CL12/CL13 it is a listed callback read for the pending recipient, and CL14 does not touch it) and trade-accept-hostile (the engine's own open check refused at 4044 MB before GameCore loaded, after the Python gate admitted on pagefile room; the gate now also requires raw 4096 for open/load). All seven cl8-* and 13 trade-* rows ran. 15 cl9-choice rows stopped at the harness's bundle-path assertion (CIV5_CL14_BUNDLE unset) before any native step: NOT RUN, raw FAIL receipts kept.

---

# C5i

**PARTIAL — IMPLEMENTER 14a, 17–18 October 2026, CL13 then CL14** (`civ5core64` e80edbea…,
gamecore 5acc5e02…, r1_lua 6811db72…, civ5host64 2ccc4575…). Inputs were rebuilt with C5h's
recipe (`CIV5_C5H_BUNDLE=cl13 c5h_prepare.py`) into `E:\civ5-c5i-20261017`; CL14 had not appeared
at `E:\civ5-bundles\cl14` until 23:57; builds 07/08 then ran on CL14 (civ5core64 7bc2ce11…,
civ5host64 09310030…, gamecore/r1_lua unchanged; SHA256SUMS verified; CL13 core set aside).

- **CL14 (builds 07/08): 2/2 answers.** The original Refuse now commits `diplomacy_choice 16 0`
  with all original callbacks complete. The continuation returns at T129 `human_active` but still
  pending a mandatory production choice (`blocking_type 2`, `notification_activate 321..`); the
  driver's R129 stage refreshes UI outside the response and is refused ("core calls cannot reenter
  an engine operation"). 0/5 actions, H130 NOT RUN. Venice's "Anything else?" panel stays up.
  A CL14 repeat is equal through the answered Refuse and the T129 continuation; C7d accept/fresh
  and manual/quick/fresh equality also pass on build 08.

- **M3 boundary (unchanged, engine):** on all six builds the original Back commits
  `diplomacy_choice 9 0`; the continuation stops on the Venice (16,4) offer; the original
  TradeLogic Refuse (TradeLogic.lua:517) enters `pending_response` with `diplomacy_choice 16 0`;
  DiploTrade.lua:34 and Tutorial complete, then LeaderHeadRoot.lua:485 → NotificationPanel.lua:1526
  is refused ("a staged ClearItems refuses reads of the uncleared scratch deal"). No command is
  submitted. **1/2 answers, 0/5 actions, R129/H130 NOT RUN.**
- **Repeat:** builds 03, 05 and 06 repeated from the same input are equal through the Refuse boundary
  (build 04 was observed equal before its run storage was pruned; its row is NOT RUN in evidence)
  (Back and Venice checkpoints, legal/UI/observation, France/answer/Venice frames, requests,
  callbacks).
- **C4u H07:** LuaEvents were dispatched grouped by context address, so NotificationPanel read the
  shared gather table before the addins appended. Registration order plus the localized XML
  `ToolTip` gives A5's 11 cells in A5 order at x 1422..1917 (P2 logical).
- **C4u H06:** a Label extent change reflows its parent Stack; the city-ribbon rows go from −10
  (overlap) to a +5 gap, centers 20 apart.
- **C5h Q4:** `Modding.OpenSaveData` binds a working copy of the core's `Civ5SavedGameDatabase.db`;
  mod SQL is admitted only there. InfoAddict Hooks and the Squads turn-end listener complete; the
  "Check InfoAddict" button now appears on the France screen as in A5. Squads' QuickSave hook
  leaves the GameMenu open, and the C7d driver continues from it.
- **H04:** T128 notification cache is empty, NotificationPanel's rebroadcast returns, and no
  Add/Remove rows arrive. **H08:** not changed; clock recorded NOT SYNCHRONIZED.
- **C7d gates (build 06):** accept (3 generations), fresh-process LoadMenu/LoadScreen, manual,
  quick and fresh equality true (observation/UI/HUD and hash-bound journals; CurrentTime differs as in
  C7d), owner listing unchanged. Builds 03–05 failed accept on the store-write/QuickSave issues above.
- **Kept:** M1 707/707 + self-test, P2 8f206612, SV 915/22/131, the seven suites with
  self-tests, M2 120/125 (gained 1, none lost on the final build). Memory gates now apply
  decision 118 (Z: expansion).

# CL13

**PARTIAL — ENGINE, 17 October 2026.** The original answer transactions of
both T128 decisions now complete inside `civ5core_lua_pending_response`.
`UI.HasMadeProposal`/`UI.IsAIRequestingConcessions` are readable in the response
(CL12's stop at NotificationPanel.lua:1591), and after the staged state-4
`ClearItems` the DequeuePopup hide/show chain keeps its non-Deal reads
(22 NotificationPanel reads, recipient GetEspionageSpies, three Tutorial reads,
CL8 pure reads) unless an argument is the uncleared scratch deal. Final-bundle
native probe `state13-03` exit 0: answerless responses executing the whole chain
change **0 serialized bytes** (2 raw pairs, values equal to the same reads
outside the response); the 12 CL12 window-read pairs are again 0 bytes; refused
calls (wrong recipient/arity, ChangeGold, scratch GetNumItems after clear) still
invalidate atomically; installed VP DiscussionDialog `OnBack` submits
`diplomacy_choice 9 0`, EUI TradeLogic `OnBack` submits `diplomacy_choice 16 0`,
both with the nested chain run inside DequeuePopup, then **T129
mandatory_choice, blocking_type 2**. The standalone host replay is byte-equal.

The unchanged client built from this worktree (client.exe
606fa14b…f7b7) on the final bundle (`cl13-m3-01`, FHD physical): the five
state-12 subscribers complete, the original Back is clicked and
`civ5core_lua_pending_response` **accepts 9 0**; (16,4) is reached and its five
subscribers complete. It stops before Refuse: DiploTrade/CancelButton is shown,
enabled and labelled REFUSE in the tree but the frame draws no text, so the
client's rendered/unoccluded control check finds 0 matches (font input, not an
engine refusal). A rerun after the existing C7d x2 font selection (private CL13 profiles only, `cl13-m3-02`) draws the whole trade screen, including REFUSE and ACCEPT, yet the client's C5B-CONTROL check still reports 0 rendered/enabled/unoccluded matches for `diplotrade.xml/CancelButton`. This is the unchanged client's own control matching (C5h), not an engine refusal: no pending-callback failure and no response refusal is recorded. **Client R129/H130: NOT reached** (stops at (16,4) before Refuse).

`civ5core_open`/`civ5core_load_save` now refuse below **4096 MB** (decision 113)
instead of a flat 6144, with an explicit error, stderr line and
`CIV5_ENGINE_MEMORY_LOG` rows (all 4096 checks of this task admitted). The
43-civ gamecore is relinked with CL12's nested-text fix: integrated native
String/Locale vectors 5/5, and the client's delivered France message equals the
original "Your friendship with The Netherlands is an example to us all, …".
The 6144 link gate waited 57 logged minutes (free commit down to 541 MB) and
opened when the Z: pagefile grew (CommitLimit 43,028 → 48,840 MB).

The full bundle `E:/civ5-cl13-20261017/host-out/cl13` has six binaries, five
PDBs, four import libraries, manifest, build.json and bare-name SHA256SUMS.
One-slot final-bundle regressions: **66 PASS / 0 FAIL / 94 NOT RUN (93 by the admission budget, `cl2` missing its seven baseline binaries); CL11's 78 PASS rows: 66 PASS, 0 FAIL, 12 NOT RUN; 59 of CL12's 153 NOT RUN rows now PASS and CL12's two FAIL rows PASS**. Patch check PASS (script:
11 x86 / 17 x64; build applied the 21 tracked x64 patches in order); no new
patch, no vp-src/client edits. Evidence: `stand/evidence/cl13-response-window.json`.

---

# C5h

**PARTIAL — IMPLEMENTER 14a, 17 October 2026, CL12 bundle, then CL13** (`civ5core64`
bec12fd3…, frozen CL11 gamecore f57f1ae7…). The inputs were rebuilt from the
surviving CL11 client runtime with C7d's private-save, Pak and x2-font recipe;
C7d/C5g storage had been removed after their merges.

- **Automatic continuation (CL12 contract): YES.** The loader's scheduler calls
  `end_turn_interactive` right after the transient R1 HUD, with no posted input.
  During AI frames the one reentrant copied drain delivers the engine's
  `ui.PublishActivePlayerTurnEnd` to the original `Events.ActivePlayerTurnEnd`
  listeners: ActionInfoPanel changes NEXT TURN → PLEASE WAIT at the second AI
  callback, and TurnProcessing shows "Processing Turn For …". Other rows are
  deferred, in order, to where the engine-queued rows would have gone. The run
  stops on France (9,12), and all five subscribers complete.
- **Answers: 0/2.** The original Back (VP DiscussionDialog.lua:783) enters
  `pending_response` with `diplomacy_choice 9 0`. Inside it, LeaderHeadRoot.lua:485
  show(false) and NotificationPanel's EUILeaderHeadRoot ribbon refresh hit the
  engine refusal "core calls cannot reenter an engine operation" after the last
  ribbon row. The response returns 0 and no command is consumed. The refused
  native method is not named in our trace; CL12 correlates it to response-time
  `UI.HasMadeProposal` (CL13). TradeLogic Refuse, R129 actions and H130: NOT RUN.
- **Repeat:** a second run from the same input is equal up to the boundary
  (pending legal/UI/observation, France frame, dispatch, refused request and
  callbacks). R129/H130 equality: NOT RUN.
- **C4u H03/H05:** normalized image windows had a never-set 0×0 source extent
  (C2-DEFAULTS-05 says Size), and SetTexture did not renormalize against the newly
  bound atlas (C2-TEXTURE-02). With both fixed, R2 shows all 14 leader portraits
  with civ badges and the France badge, and R1′ shows the Rome/Antium/Cumae
  production portraits, unit status pips and the processing civ icon.
- **CL13 rerun (bundle appeared 15:10 UTC; civ5core64 e80edbea…, gamecore
  5acc5e02…).** M1/P2/SV/M2/suites unchanged. Back now commits `diplomacy_choice 9 0`
  (one sequence), the France text reads "The Netherlands", and the continuation
  stops on the Venice (16,4) offer, which renders through the original TradeLogic.
  Two client issues blocked Refuse. (a) The copied `CL8.LeavingLeaderViewMode`
  was delivered in the answered-but-suspended window, where the engine refuses
  `UI.SetLeaderHeadRootUp`, so LeaderHeadRoot never dequeued and hid DiploTrade's
  parent. It is now delivered right after the continuation returns, before the next
  leader message. (b) The driver's target prediction clipped to every ancestor,
  while draw/`UI::mouse` clip only ScrollPanels; Refuse's stack sits below its parent
  Grid. Then the original Refuse (TradeLogic.lua:517) enters `pending_response`
  with `diplomacy_choice 16 0`, and the nested NotificationPanel ribbon refresh
  (NotificationPanel.lua:1526) is refused: "a staged ClearItems refuses reads of
  the uncleared scratch deal". **1/2 decisions, 0/5 actions; R129/H130 NOT RUN** —
  next engine task.

- **C7d gates (build 06):** accept (3 generations), fresh-process LoadMenu/LoadScreen, manual,
  quick and fresh equality true (observation/UI/HUD and hash-bound journals; CurrentTime differs as in
  C7d), owner listing unchanged. Builds 03–05 failed accept on the store-write/QuickSave issues above.
- **Kept:** M1 707/707 and self-test, P2 8f206612 ×3, SV 915/22/131, the seven
  schema suites with their self-tests, M2 120/125 (gained context 1), and C7d
  manual/quick/fresh equal on builds 01 and 03 with the owner listing unchanged.

# CL12

**PARTIAL — ENGINE, 17 October 2026.** State-12 scratch ClearItems and the
recipient's GetEspionageSpies are admitted. The final-package native probe
`state12-04` and its standalone host replay exit 0: **12 raw before/after pairs,
0 serialized bytes changed**, identical standalone values/files. The nonempty
scratch fixture removes its one item. The owner spy table is empty; populated
composition has source qualification, not runtime coverage. The audit also
qualifies the actually reached NotificationPanel, scratch-participant,
concessions and Tutorial continuations. Unsupported calls and invalid responses
retain explicit, atomic refusals.

Native execution of the original OnClose and OnBack bodies submits
`diplomacy_choice 9 0` and `diplomacy_choice 16 0`, then reaches **T129,
mandatory_choice, blocking_type 2**. This is separate from unchanged-client
acceptance. Provisional P2 `cl12-native-05` completes both five-subscriber
dispatches with zero pending callback failures and the first original Back command;
Refuse fails its rendered-caption check because the active x2 font page is
absent. Final-package FHD `cl12-native-06-fhd` completes state-12 dispatch but
fails Back's response transaction after its click reaches the original handler.
The nested LeaderHeadRoot/NotificationPanel update reaches the currently refused
response-time UI.HasMadeProposal read, invalidating the response. The provisional
run also logged these nested callback failures, although its command committed.
This source-correlated engine boundary is not a missed-coordinate finding and
requires separate qualification. It retains scale 2 and is not A5 scale-1
parity. The existing C7d font recipe subsequently verifies all 60 stored x2
pages against both asset manifests and selects them only in private profiles.
The subsequent real M1 driver has 707/707 vectors and self-test exit 0, but its
three-frame capture is still unqualified: the launch omitted CIV5_C7D=1 and
waits at the legacy 6144 MiB shader gate. Future launches select the existing
decision-113 policy; the running process is not patched or killed. **Client
R129/H130 remain NOT RUN.** See the final evidence for the process disposition.

The nested-text source fix and five library vectors produce the full France
sentence with **The Netherlands** and preserve literal/missing-key behavior.
The changed formatter object is **not linked into the delivered gamecore**;
integrated native/Locale equality and delivered-message acceptance are NOT RUN.
The frozen gamecore still emits the raw key.

The Post-turn T128 frame-only control omits CONTROL_ENDTURN and records zero
sendTurnComplete calls, versus one in the ordinary driver, in both attached
core and standalone host. Their shared raw boundaries through both decisions
and T129 match. UpdateTestEndTurn remains in the control, but sends no completion
message in this run. This establishes the bounded C5h contract: immediately
schedule the existing end_turn_interactive after this Post-turn load, without
waiting for another user End Turn input; resume after original answers and
route actual active-player-turn-end events/state to the original HUD's NEXT
TURN → PLEASE WAIT → France sequence. load_save itself starts no hidden loop.
Arbitrary mid-turn saves and the closed executable's internal scheduler are
not qualified; direct turn-flag lab reads are also NOT RUN.

The frozen package at `E:/civ5-cl12-20261017/host-out/cl12` contains six AMD64
binaries, four matching PDBs, three import libraries, manifest, build.json and
SHA256SUMS. civ5host64.exe is rebuilt. GameCore retains accepted CL11 bytes
because its 8192 MiB link gate never admitted the rebuild; its matching PDB is
unavailable. Separate unchanged CL11-line host/core/Lua/SQLite rebuilds are
**not bit-identical** to the recorded CL11 identities. zlib is copied unchanged,
not rebuilt. Build receipts identify retained objects and do not claim a fresh
full VP compilation or infer that timestamp differences explain every byte.

The closed one-slot final-bundle ledger records **5 PASS / 2 FAIL / 153
NOT RUN**; all 78 prior CL11 PASS rows have inputs, but their acceptance is not
preserved until freshly verified. The two failed attempts treated the new
PID/time/free-commit journal as gameplay; the explicit CL12 comparator now
retains its identities as diagnostics. They remain failed attempts until
separate corrected executions pass. Only CL2 lacks seven declared baseline
binaries; other NOT RUN rows reflect scheduling/admission limits. The queue
yields before its first caller DLL load for foreground engine qualifications.
The non-engine M1 waited concurrently. Its waiting Python parent and the older
pre-load retry worker were held only before engine admission, leaving final-02
as the sole eligible GameCore queue. Both holds released automatically after their
admission deadlines, with ResumeThread previous count 1 in each receipt. No engine/client
thread is suspended or process killed. Missing inputs, incomplete runs and provisional bundles never become PASS.

Patch application is PASS, 12 x86 / 21 x64 tracked patches, with no new patch or
vp-src change. Client/client-bevy sources, installed data, saves, fixtures and
pins are unchanged. No original executable/Firaxis DLL or game/RenderDoc window
was opened, inspected, patched or launched; no download, push or merge.
The task's E storage stays below 40 GiB, with C >=30 GiB and E >=100 GiB gates.
Compile/link admission is 6144 MiB, or 8192 for GameCore; native starts require
4096 and running-engine checks 1024. The frozen core also retains inherited
6144 MiB open/load_save guards. Twenty-seven attempts stopped at the open guard
before GameCore loaded: their raw FAIL receipts are retained, while the CL12
ledger classifies these proven unrun cases as NOT RUN. The runner again waits
before these guarded calls. Logged waits and final physical usage are
in [the bounded evidence](../stand/evidence/cl12-state12.json), with complete
receipts under host/work/cl12. Identical completed raw outputs are hardlinked
with preserved SHA256 values and paths. The final Ponytail review is the
implementer's self-review, not independent review. [Exact contract](core/README.md#cl12),
[source audit](cl12_probe/audit.md), [reproduction](cl12_probe/README.md).

# C5g

**PARTIAL - CL11, IMPLEMENTER 14a, 17 October 2026.** The first real France decision is visible through unchanged LeaderHeadRoot / DiscussionDialog, but complete delivery fails: **0/2 original answers, 0/5 actions; R129/H130 and full-script repeat NOT RUN**. No partial callback was answered.

The client supplies sealed C5e priorities 63/64/65 and the correct InGame identity, so original EUI_context/EUI_tooltip_library publish their helpers. The original leader foreground replaces the ordinary HUD over a flat black backdrop, without a 3D scene. All five leader subscribers execute; DiscussionDialog and LeaderHeadRoot complete. TradeLogic:401 native ClearItems during state 12 and NotificationPanel:1403 native GetEspionageSpies remain refused. No subscriber is skipped, no deal or answer is fabricated, and no native guard is bypassed.

Original update/animation callbacks retain CL8's bounded coroutine, including nested events; failures are recorded and rethrown. Literal Cycle="once" now uses existing Once endpoint semantics. Nine captured frames show original Processing Turn For labels, including Morocco and France. NEXT TURN still does not become PLEASE WAIT; native read/session failures, reentrant updates and flush order remain gaps. The inherited production loader's end_turn_interactive route does not qualify the original automatic-load scheduler.

Final build 5 retains M1 **707/707**, self-test exit 0 and all three exact P2 hashes **8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d**. M2 is **120/125**, 21 addins executed / 19 complete. All 1068 SV records equal baseline (915 PASS, 22 FAIL, 131 NOT RUN). Default/c5e/c4o/c7c/c4q/c4s/m4 schema suites and their self-tests pass. C7d manual/quick/fresh gates pass with exact observation/UI/HUD and hash-bound present-journal equality; all accepted generations close normally. Build-3 wrong LoadScreen parent and build-4 missing container owner failures are retained, then fixed in build 5 without changing original Lua. Inherited C7d untested cases remain unqualified.

Two build-5 command-boundary snapshots match in all **50,350,267 bytes**, with identical snapshot JSON, observation, commands and present gameplay journals. calls.jsonl differs in three original random-tip records; core_requests.jsonl differs in one PID field. Raw files are retained without normalization. These snapshots precede leader dispatch and establish neither callback purity nor full-turn equality.

All 24 final-run/repeat P2 previews and both A5 side-by-sides were inspected. Napoleon/FRIENDLY and Back occupy the corresponding lower-center panel. The native Netherlands key adds wrapping; the France badge and ribbon portraits are empty, the ribbon retains a 747-unit clip, and InfoAddict is absent. World/minimap are black and city production icons/labels remain wrong. Scale-1 A5 comparison is qualitative, not native P2 pixel parity.

Runs/previews stay under the task's E: junctions. Verified hardlinks reclaim identical completed-run artifacts while preserving bytes and paths; active runs and private saves are excluded. Standalone CL11 host is absent, so parity is NOT RUN. IMPLEMENTER 14a boundary complied with: no original game, x86 engine, Computer Use, private analysis, original Firaxis binary inspection, .env read, downloads or owner-file modification; only supplied CL11 modules were hashed/loaded. Native code, existing specs, fixtures, pins and contract_vectors.py are unchanged. Local codex/C5g commits only, no push/merge. [Evidence](../stand/evidence/c5g-m3.json) records hashes, traces, resource gates and limits; [open questions](../client/spec/c5g-open-questions.md) identify the remaining work.

# C4u

**DONE — analytical deliverables, 17 October 2026; ANALYST 14a.** Branch `codex/C4u`, launch base `d575102fdda28952450124ba7472c781d102a433`. The first A5 real-game reference is converted into a phase contract, 21 ordered gap groups and 13 implementer handoff items. This is not M2 pixel acceptance or a live client qualification.

- Phases: R0 loading, transient R1 T128/NEXT TURN, automatic R1-prime PLEASE WAIT/AI processing, R2 France discussion. Both native loads never idle at T128. Capture UTC intervals and nine original PrintWindow hashes are exported. First available R1 is the HUD target; R2 is the leader target.
- Gap registry: **16 M2 + 3 stage3/C6 + 2 stage4/S-track**, all 21 mapped to original Lua/control or explicit non-Lua scene presentation owners. Each has source/hash, provider and data dependencies, completion/failure evidence, source-derived UI-unit geometry, acceptance and UNKNOWN measurement proposal.
- Important corrections: final C4t is **117/125**, C5f **119/125**. NotificationPanel already completes in C5f; InfoAddict/Squads/Vassal are completed addins. C4t already binds production/pip/mission textures and updates its clock. Lower R2 small rows likely belong to city-state MinorStack; separate notification payload membership remains UNKNOWN.
- Visual scope: R1/R2 geometry and semantics are specified without redistributing pixels. No sealed A5 region masks, independent composite plate, synchronized time/hover, native P2 comparison or original Back execution is claimed. C5f's first-decision boundary and the M1 707/707 regression gate are retained.
- Validation: all **13 schema/reference suites + 13 self-tests PASS**, checking **5,179** existing vectors. Zero vectors/tool-code changes. The pre-existing M2 contract is an unchanged prefix; only the A5 measurement addendum was appended. All new git files are below 1 MiB; gap JSON is approximately 284 KiB. Historical live SV/native-ledger FAIL/NOT RUN counts are preserved, not relabelled by schema results.
- Source limits: read-only installed Lua/XML through own loaders and existing contract/evidence text. All overlapping installed source hashes match C4a. The requested C4g private UI archive is absent; tracked public C4g/native-surface exports were used instead. Exact native runtime source/atlas winners, notification IDs and internal state remain UNKNOWN.
- Role/scope: no source implementation, game/client/engine launch, Computer Use, executable/Firaxis DLL inspection, download, installed mod/save/config edit or game-pixel copy. Scratch stays in the E: analysis junction. A6 and C7d-r2 processes/windows/outputs were not touched. Main workspace remains read-only except the explicitly requested pipeline status file; no .env read. Local commits only, no push/merge.

Deliverables: [phases](../client/spec/c4u-reference-phases.md), [gaps](../client/spec/c4u-hud-gaps.md), [JSON](../client/spec/c4u-hud-gaps.json), [handoff](../client/spec/c4u-handoff.md), [A5 contract addendum](../client/spec/m2-hud-contract.md#c4u-addendum--a5-measurement-addendum-to-7), [open questions](../client/spec/c4u-open-questions.md).

Commit sequence: `0edd14e` phases; `fff7b3a` gap registry; `2c1328d` handoff/addendum; the fourth C4u commit adds this report, the HANDOFF paragraph and open questions. Exact final commit IDs and status are recorded in the requested `host/work/pipeline/C4u/impl-status.md` in the main workspace.

Self-review: the specification preserves source ownership and existing rules, distinguishes measured facts from source-derived geometry and UNKNOWNs, and adds no speculative vectors or implementation machinery. The private C4g note gap and live/P2 acceptance limits remain explicit.

# A5

**PARTIAL — run 6, Full-HD scale-1 native capture.** Two loads reached the allowed first-popup stopping state. Six required client-area PrintWindow PNGs and three extra early HUD PNGs were captured, plus loading transitions, two side-by-side comparisons and a labelled 1280×720 preview. This is useful phase/visual evidence, **not a stable idle M2 acceptance reference**.

First action: 2026-10-16 20:26:23 UTC; 90-minute deadline: 21:56:23 UTC. Native UI work ended 20:57:26 UTC. All r6 artifacts are under `host/work/astra/20261016-a5/` (E: junction), with hashes in [evidence](../stand/evidence/a5-m2-reference.json). No capture-tool defect, code change, push or merge.

| Observation | Load 1 | Load 2 |
|---|---|---|
| Game / launcher PID | 12348 / 7864 | 19040 / 21836 |
| Load click UTC | 20:46:02.589 | 20:53:34.434 |
| Continue UTC | 20:46:57.795, visible button | 20:54:51.965, supported Return |
| First captured HUD UTC | 20:46:58.249 | 20:54:52.684 |
| First captured turn/date | T128 / 800 BC / NEXT TURN | T128 / 800 BC / NEXT TURN |
| Automatic processing | France appears by 20:47:10.696 | 20:54:55.123: PLEASE WAIT, Processing Turn For Morocco; France by 20:55:03.535 |
| First idle human turn | Not established | Not established |
| Popup | Napoleon the Mighty of France, FRIENDLY | Same leader, mood and text |
| Normal game exit observed | 20:49:06.705, code 0 | 20:56:03.214, code 0 |
| Normal launcher exit | 20:49:07.779, code 0 | 20:56:04.153, code 0 |

The dialog praises friendship with The Netherlands and offers Back; it was not dismissed or answered. No T129, Venice or later decision was observed. Prior CL0 reaching T129 remains historical evidence. The new finding is that a T128 HUD is visibly available before automatic remainder, but its NEXT TURN label does not establish settled idle state. C4t's idle T128 target is not phase-equivalent to the native stopping state. Times above are sampled presentation observations, not instrumented first-render/event timestamps.

Actual profile at both Mods menus and loaded states: client `[0,0,1914,1051]`, screen origin `[3,26]`, GetDpiForWindow 96, awareness 2 (per-monitor), desktop 1920×1080, effective scale 1. Logical units are inferred from measured client plus the verified unpatched scale-1 branch. They are approximately P2's 1917×1060 units (3×9 smaller), at half P2's UI pixel scale; physical size is not exact P2 3834×2120. Next is fully visible; neither Mods click stalled. The ten region declarations contain membership, not sealed physical support: **HUD-TOP, HUD-NOTIFICATIONS, HUD-ENDTURN, HUD-UNIT, HUD-INFO, HUD-TECH, HUD-DIPLO, HUD-MINIMAP-FRAME, HUD-IGE-BUTTON and HUD-TRANSIENT-GUARD all have INAPPLICABLE/null hashes**. No guessed rectangles, masks or resampling were used for reference stability/hashes.

Both required triplets show animated France/horse/background, not a clean HUD. Load 1 pairwise changed pixels: 1,134,870 / 1,238,842 / 1,041,079 of 2,011,614. Load 2: 1,410,481 / 1,576,600 / 1,311,388. Between first popup images: 1,563,299 changed pixels, RGB RMSE 17.8176. `a4_compare.py` raw RGB metrics are retained in `r6-stability.json`; individual declared-region stability cannot be certified without geometry. Every required frame is lossless 1914×1051 PrintWindow, cursorless, with more than 500 ms between captures. Pointer `[362,11]` is outside client, client-relative `[359,-15]`.

| Load/frame | UTC start | SHA256 |
|---|---|---|
| 1/1 | 2026-10-16T20:47:11.383287+00:00 | `8f1c6d0d0f8e0691a647f08d6367b3b194c4c0970adfa8c4153c3662b7bbe74d` |
| 1/2 | 2026-10-16T20:47:12.235186+00:00 | `86e079e862ac10996171347b142e95c97515a597b69fda52e7db3067b9658adb` |
| 1/3 | 2026-10-16T20:47:13.076418+00:00 | `275d80a02159a2af3fcb446f6eaf81e457bff85ec8d9729416cb0265b44989bb` |
| 2/1 | 2026-10-16T20:55:04.210776+00:00 | `a01fb3d424e0f3b06b9b342e6652a6169bfd4d239dd9db7f424ebbcdad435dd5` |
| 2/2 | 2026-10-16T20:55:05.057487+00:00 | `56adfc5f2588ad693826104192f57dcf1aeb33526741971f9b7c833d36b6fd4c` |
| 2/3 | 2026-10-16T20:55:05.894233+00:00 | `850c13fdf6f8882fbebec626eb2b1569b5b57c368389eaf5b2f2e4b545af48b8` |

Visible HUD inventory (transient first HUD, then modal):

- **HUD-TOP:** Science +16 (small 7), culture +12 (small 36), faith +16 (small 30), gold +14 and 62, happiness 96% (27/14), golden diamond 290, supply fist 3/13. Right cluster: badge 187, tourism +0, resource icons with 2/0/2, trade 0/1, Turn 128, 800 BC; clock 23:46 on load 1 and 23:54 on load 2. Icon names not independently queried.
- **HUD-UNIT:** Left city ribbon: Rome, Antium, Cumae, production portraits and counters. Four round unit entries at lower left, a visible 3 counter and small red/blue status pips; bottom >>> control. No large selected-unit detail/action panel is visible. Exact selected unit/selection state UNKNOWN; nothing deselected.
- **HUD-NOTIFICATIONS:** Full right-side leader/civilization ribbon with portraits, scores, treasury/trade/resource icons and scrollbar. Notification icons at lower right remain visible during the France dialog. Membership/identities are not a typed notification trace.
- **HUD-ENDTURN:** NEXT TURN in first presented T128 HUD; second load automatically changes to PLEASE WAIT without input. No End Turn click.
- **HUD-INFO / HUD-TECH:** Upper-left double-chevron selector. No expanded TechPanel or large InfoCorner child panel visible in captured HUD.
- **HUD-DIPLO:** Upper-right round action row includes dollar, swap arrows, globe, building, InfoAddict graph, shield, scroll, handshake, castle, trophy and flag imagery. Exact control/provider names not inferred from icon shapes alone.
- **HUD-MINIMAP-FRAME:** Bottom-right gold/teal frame below End Turn, adjacent round buttons, populated minimap with land, borders/cities and camera outline. Minimap texture is outside declared frame-pixel scope.
- **HUD-IGE-BUTTON:** No IGE button visible; installed IGE v39 is unchecked in the Mods list. This is an observed profile difference, not an IGE rendering failure.
- **HUD-TRANSIENT-GUARD:** Load 2 explicitly shows Processing Turn For Morocco and PLEASE WAIT while still T128/800 BC. Both loads then show the un-dismissed France diplomacy dialog. Settled idle state gate NOT MET.
- **World and hover:** Normal 3D view centered on Rome coast, terrain, fog, water, yields/resources and city banners. No camera movement or strategic-view toggle. Early load-2 frame 3 has Coast / Output: 2 food tooltip despite OS pointer being outside client. Internal hover state is therefore not certified clear.
- **Animation / time:** Water/fog and UI progress/status change in transient HUD. France/horse/background animate across popup references. Clock is live; no frozen time, masks, hidden panels or frame normalization used.
- **Active player:** Selected save/loading screen identifies Augustus Caesar / Roman Empire; Roman cities and purple Roman HUD visible. Typed active-player ID and internal turn ownership are not read.

Step-7 inspection uses `r6-side-by-side-popup.png` for the first required reference and `r6-side-by-side-hud-printwindow.png` for the cursorless second-load transient HUD. Each panel is 1917×1060; native 1914×1051 is slightly upsampled with BOX, so calling it a downscale would be incorrect. Originals are retained. C4t was read only from `E:\civ5-moved\previews\c4t-HUD-T128.png`, SHA256 `b8aa79e689c7be7575218a45a9b46f24462046f73857b77c2f354e9df65a4f91`; no standalone copy. `r6-side-by-side-hud.png` additionally shows the first-load Sky diagnostic, which includes a cursor. `r6-preview-1280x720.png` is labelled and visually checked. Qualitative differences:

- **State and phase:** C4t is labelled T128 idle. Native T128 is available transiently, then resumes turn processing and enters France diplomacy without End Turn input. The first required reference is the blocking animated France dialog, not an idle HUD. It hides most ordinary HUD while C4t continues to show it.
- **Visible top-panel numbers:** Native transient HUD and C4t agree on +16 science, +12 culture, +16 faith, +14 gold rate, 62 gold, 96% happiness (27/14), 290, 3/13, small 7/36/30, badge 187, +0 tourism, resource 2/0/2 and 0/1 trade; both read Turn 128 / 800 BC. Native clock 23:46 or 23:54 differs from C4t 14:31. C4t core receipt additionally has culture total 481 and faith total 725; these totals are not visible here and were not verified in native UI.
- **Right civilization / notification ribbon:** Native has a full vertical civilization ribbon, leader portraits, score/treasury rows, trade/resource icons and scrollbar. C4t has no such ribbon. Native lower-right notification stack is prominent during diplomacy; C4t does not show the equivalent stack in its idle screenshot.
- **Left city ribbon:** Both anchor Rome, Antium and Cumae at the upper left. Native uses production/building portraits; C4t shows green gear imagery. C4t labels/counters are more crowded and overlap more visibly than native rows.
- **Unit ribbon:** Both show four round lower-left unit entries and a 3 counter, but native has small status pips/treatments which change from red to blue during processing; these treatments are absent from C4t. Neither image has an expanded selected-unit action/detail panel.
- **Upper-right buttons:** The round action row is at the same general anchor, but native has more icons and a different sequence. InfoAddict graph, handshake and castle imagery visible in native are absent from the C4t row.
- **End Turn and minimap:** Gold/teal frame and NEXT TURN button have broadly similar logical size and bottom-right placement. Native changes to PLEASE WAIT during automatic processing; C4t remains NEXT TURN. Native minimap is populated; C4t content is black. The terrain texture is outside HUD-MINIMAP-FRAME scope, but its absence is visibly recorded.
- **Fonts and colors:** Both use broadly similar gold/teal framing and white/yellow/magenta/green text. Native scale 1 uses launcher-provided original fonts; C4t city rows have different spacing and crowded counters. Family, glyph AA and exact color parity are not established by a slightly resized qualitative comparison.
- **Corners / companions:** Upper-left selector and lower-left chevrons exist in both; no expanded TechPanel/InfoCorner or IGE button is visible. Native diplomacy adds Check InfoAddict... and the Back dialog control. IGE is disabled in the observed mod profile.
- **World plate:** Native shows Rome coast terrain, water, fog, yields/resources and city banners; C4t world is black. World pixels are outside M2 HUD pixel scope. No independent world plate or separated HUD layer was obtained.

Enabled mods as shown: Community Patch v151, Vox Populi v17, VP-EUI Compatibility v1, 43 Civs Community Patch v1, Squads for VP v1, Modpack Maker for VP v1, Gedemon's YnAEMP v25, InfoAddict v22. Ingame Editor v39 and Yet (not) Another Earth Maps Pack v22 are unchecked. No checkbox changes. Mods-in-use display order is recorded, but is not proof of include/activation order.

Wrapper and launcher main/called file writers were read before launch. Pending Wanted was absent; scale/smooth config keys existed. The scale-1 branch starts unpatched. `PYTHONDONTWRITEBYTECODE=1` was set only in the child environment to avoid import caches in the game folder. Launcher ini stayed `951dca6e6e797edf4ea6caa306157d0caaf26998311403a5fde6ad00a20f1b51` before and after both starts. Launcher code, smooth helper and wrapper are unchanged. Permitted normal writes were log append, UI_4K/Fonts refresh and userdata Scale (read back as 1). No claim that every game file is unchanged. Launcher log for this run (local UTC+3):

```text
23:42:55 A5 run 6 (Fable): ini scale 2 overridden to 1 in memory for the 1920x1080 desktop; ini untouched
23:42:55 launch: ["Z:\\SteamLibrary\\steamapps\\common\\Sid Meier's Civilization V\\CivilizationV_DX11.exe"], scale 1, smooth
23:42:55 scale 1, starting unpatched
23:49:07 game exited, code 0x0
23:50:41 A5 run 6 (Fable): ini scale 2 overridden to 1 in memory for the 1920x1080 desktop; ini untouched
23:50:41 launch: ["Z:\\SteamLibrary\\steamapps\\common\\Sid Meier's Civilization V\\CivilizationV_DX11.exe"], scale 1, smooth
23:50:41 scale 1, starting unpatched
23:56:04 game exited, code 0x0
```

Input SHA256 `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff` remains unchanged. Manifest SHA256 `eceebe8d3b7d98c89041a74b8102c28257e867cbffefb21afcfd9f5f2f88ad15`; 63 saves before/after, no new or deleted files. The game changed `auto/AutoSave_Post_0128 BC-0800.Civ5Save`: baseline `678a87a39670b0649c15af0e8959c117857123affbdf6745523334d5d53325a9`, after load 1 `123ee3dfde64d2c1cf4d2b01c8516d298d561e98f257425824efdde2afa60662`, after load 2 `f6fdecab645f2d7ea332c6683f2063be2f5ae2aa182213c84b277a56f5a2078a`. No restoration/deletion. All three ini hashes are unchanged in r6: config `22de2b1e0f3f4693eb68907b2b38dcd3d04ea9db821b5239578eda10a80ecb4d`, UserSettings `251e8ba822d061f2e3f8b97d3a4ef47ec784d859b73f45c10e4b3082cf2cb40f`, GraphicsSettingsDX11 `cf51ef42dfd71a0dd1cf4bb2e04b03edddae3a7226c963826ba9e279c5ad8f6a`. Run-2 graphics drift predates r6. Fifteen existing logs were copied and hashed after each exit; 14 per start have mtimes during that launch, Gamecore.log is old. No game or launcher process remains in the final check.

Deviations and limits: native sky.list_windows succeeded before app input, but the first attempted route used browser-only cua and failed with `cua.listWindows is not a function`; the literal first-action sequence was not met. Non-game PrintWindow and both tool self-tests passed after supplying the required PID. Free-commit wait took 15 samples from 20:28:26 to 20:42:31, then launch admission passed at 6180.21 MB. Initial second-launch admission failed before process creation; the next passing check was earlier than the requested 60-second cadence, with final admission 6220.375 MB. Disk gates passed. First-load Continue left the pointer at its loading-button position until title-bar parking 12.472 s later, so that transient HUD is not hover-clean. Load 2 parked before Return, but a Coast tooltip still appeared in early frame 3; internal hover state is not certified. To avoid dismissing the diplomacy popup, both exits used title-bar X and the native no-save confirmation; repeatability is across fresh processes, not the specified Main Menu route. Game ExitTime was invalid/unavailable, so observation times and launcher logs are used; raw 1601 receipt is retained, not treated as a real timestamp. Optional Options was skipped. No owner-input pause, gameplay command, save action, process kill, binary inspection, injection, live-process memory read, download or Steam setting/agreement action. Docker and C7d/CL11 untouched. Polling cannot identify every physical key.

Mechanism proposals:

- **MEASURE-C4A-SOURCES — mechanism BLOCKED:** In a separately authorized analysis session, qualify an existing read-only native logging/debug surface for activated mod ordering, paired XML/Lua winners, include order and context lifetimes. Enabled rows establish neither activation nor include order.
- **MEASURE-C4A-EVENTS — mechanism BLOCKED:** Qualify an existing read-only event logger against m2-event-sequence.md: producer, emission/delivery ordinal, typed payload, context and frame boundary. Lua.log is not proof of a complete event sequence.
- **MEASURE-C4A-STATE/CORE/API/MINIMAP/ASSETS/CONTROLS — mechanism BLOCKED for typed native values:** First prove that a permitted read-only observer provides the requested loaded-state fields. Pixels establish visible UI facts only.
- **MEASURE-C4A-REGIONS — NOT READY:** After a reachable accepted loaded state, resolve source/control instance raster support and clipping, seal physical geometry and hash it before comparison. Current file declares memberships, not usable rectangles.
- **MEASURE-C4A-COMPOSITE — mechanism BLOCKED:** Separately qualify a reversible native UI-visibility route or authorized HUD-layer capture for an independent world plate. No plate was synthesized from a HUD image.
- **MEASURE-C4A-FRAME — PARTIALLY OBSERVED; idle target unresolved:** Use the captured transient T128 -> automatic AI remainder -> France boundary to correct the idle assumption. Choose a separately declared modal baseline, or obtain explicit authorization for the pending diplomatic responses before a future T129 idle capture. This run does not dismiss them.
- **MEASURE-C4A-TIME — OBSERVED ANIMATION; deterministic time mechanism BLOCKED:** Qualify a permitted observation of presentation/frame clock and animations before stable-pixel acceptance. Preserve live clock and animation here; do not hide or mask differences.

Runs 2–5 evidence and timeline are preserved in `r6-prior-r5-evidence.json` and the current evidence's prior_history. Their environment differences from A4b are historical inputs, not established causes. Final local commit ID and verification result are recorded in `r6-impl-status.md`, `r6-commit-receipt.json` and the expressly requested main-checkout `host/work/pipeline/A5/impl-status.md`.


## Previous A5 run 5 report (historical)

**A5 run 5 — BLOCKED, 16 October.** Fresh game PID 8288 reached the Mods list immediately after one click; the previous stall did not recur. At client **1914×1051 / DPI 96**, unchanged launcher scale **2** gives logical **957×526**: the Mods Next/Back footer is clipped outside the visible client. No supported Next keyboard/accessibility route was found. **0/2 loads; no T128/T129 or HUD reference.** Eight mods were enabled; IGE v39 and YnAEMP v22 were disabled, with no checkbox changes. Exited normally: game and launcher code 0, neither remains. All 63 saves, three ini files and launcher/config hashes are unchanged from run-5 preflight. All 15 existing game logs were copied and hashed after exit; 11 were written during this launch. Settings, Docker and concurrent sessions were left untouched.

The blocked control is Next, before activation/configuration and the mods main menu. Screenshots show the list reaching the bottom of the physical client; the footer is absent. The launcher log explicitly warns that logical 957×526 is below 1024×768 and some screens will not fit. Read-only inspection of installed ModsBrowser.lua/XML found only Escape navigation and mouse callbacks for Next, and a 960×650 logical grid. Computer Use accessibility exposed only window chrome. No off-screen click, key guess, resize, setting change, direct callback or injected mechanism was attempted. The next action for the owner is to approve/provide a profile in which Next is visible; this session does not change that profile.

The ten-minute unresponsive branch is NOT APPLICABLE: Mods appeared in under one second and Responding=true was observed afterwards. One responsive CIM counter sample is retained; there is no 20-second hang pair because no hang occurred. The game was therefore exited normally under step 9 rather than left running under conditional rule (a).

Measured profile: desktop 1920×1080, client rect [0,0,1914,1051], origin [3,26], GetDpiForWindow 96, DPI-awareness enum 2 (per-monitor aware), scale 2, smooth 1, launcher logical 957×526. This is NOT P2 (3834×2120, DPI 144, logical 1917×1060). Mods main-menu and after-load profile stages were NOT REACHED.

First idle turn/date/phase, active player, selected unit and its panel, top-panel values, notifications, unit/action panel, minimap, end-turn text, EUI/InfoAddict additions and animations: NOT OBSERVED. No decision popup or save prompt was encountered; the ordinary exit confirmation was answered Yes. HUD stability/repeatability are NOT RUN. All ten region hashes are INAPPLICABLE/NOT COMPUTABLE: no loaded HUD, incompatible profile, and no sealed physical raster geometry in m2-hud-regions.json. Null hashes are retained per region rather than invented crops. Pointer parking is NOT REACHED; only menus were used.

Step 7 side-by-side and difference list are NOT RUN because step 5 never succeeded. The C4t preview was not read, copied, resized or compared; no false HUD comparison was substituted. The labelled 1280×720 preview is diagnostic only and preserves the original screenshots. Optional Options capture was skipped.

Enabled as shown: Community Patch v151, Vox Populi v17, VP - EUI Compatibility v1, 43 Civs Community Patch v1, Squads for VP v1, Modpack Maker for VP v1, Gedemon's YnAEMP v25, InfoAddict v22. Disabled as shown: Ingame Editor v39, Yet (not) Another Earth Maps Pack v22. No checkbox changed; the list is not proof of loaded activation/include order.

Input SHA256: 613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff. Saves manifest SHA256: eceebe8d3b7d98c89041a74b8102c28257e867cbffefb21afcfd9f5f2f88ad15. Before and after exit: 63 files; new=[], changed=[], deleted=[]. Run-2 GraphicsSettingsDX11.ini drift predates this run; it was not restored. No game/mod/save/ini/launcher file was edited by Astra; the game wrote its own logs. Ini, launcher and log SHA256 values are in the evidence and r5-* receipts. No remaining CivilizationV or civ5_uiscale process.

Compared with A4b (10 October): desktop 3840×2160/DPI144 became 1920×1080/DPI96 while scale remained 2; client 3834×2120 became 1914×1051. A4b reached Next/configuration/mods menu with nine enabled mods; run 5 shows IGE disabled (eight enabled), an additional observed difference. Windows updates KB5127647 (14 October), KB5127648 and KB5127690 (15 October) are currently installed. Steam restarted: current PID18488 created 19:05:18 UTC on 16 October; non-elevated status is the owner's/Fable's verification, same PID observed here. Docker Desktop PID19400 started 19:49:56 UTC and was foreground before game activation; it was not moved or closed. MODS.7z exists in MODS, 8,071,667 bytes; the owner reports placing it there today, but its retained filesystem timestamps are 4 July 2024. Its bytes were hashed, not extracted. These differences are inputs for the owner's check, not causes established by this run.

Historical timing qualifications: the addendum describes the prior busy interval as approximately 50 minutes and force-stop at 20:13 UTC. The retained first Mods click is 19:32:09.598 UTC; the launcher records prior exit at 20:14:04 UTC (about 42 minutes). These source differences remain explicit. The addendum calls the run-3 early declaration about five minutes; retained run-3 final capture is 19:43:30, about 11 minutes after the first click. Run 4's 20-minute watch and continuous CPU growth supersede that hang classification. No original-client root cause is inferred.

Computer Use list_windows succeeded as the first native action after tool discovery/required skill reading. PrintWindow non-game pre-test was visually inspected and non-black; both existing capture/compare self-tests PASS. No capture/tool defect or implementation change. Activation initially timed out but foreground inspection confirmed the game activated; fresh window selection and screenshot recovered safely without repeating activation. A scratch variable error and exit-watcher parser error caused no additional game input; both were corrected before dependent work. PowerShell timestamp conversion initially mis-selected log copies; the final Python copy/hash pass copied all 15 logs and independently classifies 11 by UTC mtime. Evidence records these limited tooling deviations.

No external input pause, owner Escape, unexpected game-state change, or Steam login/update/agreement prompt was observed. The recorded Escape was Astra's supported Mods Back action. Input ticks/cursor coordinates are captured around actions, but polling cannot identify every physical key. No orders, world hover, camera movement, End Turn, save, download, binary inspection, process kill, injection or live-process memory read. Only queried process/window counters and existing files. Original and concurrent processes/windows were not otherwise touched.

All new run data are r5-* under host/work/astra/20261016-a5 → E:. Compare self-test scratch was redirected there; originals from runs 2–4 are preserved. The three requested tracked documentation/evidence files and the expressly requested main-checkout impl-status.md are reporting exceptions to the run-data placement rule. No push/merge. Owner's 90-minute limit was not exhausted; continuation requires an authorized visible-Next profile.

Timeline (UTC):

- Run 2 | 2026-10-16T19:21:27Z | Launcher started game PID 27792; survived 65.17 s. No UI input in run 2. [launch-1.jsonl]
- Run 2 | 2026-10-16T19:22:25Z | External cursor/foreground activity and Windows Quick Settings observed; stopped under original physical-input rule. [stop-observation.json]
- Run 2 | 2026-10-16T19:24:01Z | 63 saves unchanged; GraphicsSettingsDX11.ini changed by the application from 3840x2160 to 1920x1080; game left alive. [stop-time-checks.json]
- Run 3 | 2026-10-16T19:29:11Z | Adopted surviving PID 27792 at main menu; initial settling pause. [r3-adopt-main-menu.json]
- Run 3 | 2026-10-16T19:32:04Z | Idle exceeded 300 s; initial pause completed. [r3-ui-events.jsonl]
- Run 3 | 2026-10-16T19:32:09.598Z | First MainMenu Mods click. [r3-ui-events.jsonl]
- Run 3 | 2026-10-16T19:32:32.295Z | Second Mods click after unchanged main menu; subsequent Not responding state. [r3-ui-events.jsonl]
- Run 3 | 2026-10-16T19:43:30.409Z | Final run-3 screenshot and BLOCKED report; 0 loads; no kill. Prior early hang interpretation superseded by run 4. [r3-ui-events.jsonl]
- Run 4 | 2026-10-16T19:46:05.9414844Z | Adopted PID 27792 still unresponsive, CPU 1226.0625 s; no run-4 input. [r5-prior-run4-evidence.json]
- Run 4 | 2026-10-16T19:46:40.7176408Z | Started 41-sample, 30 s interval CPU/responding watch. [r4-loading-watch.jsonl]
- Run 4 | 2026-10-16T20:06:40.7234063Z | 20-minute watch ended: CPU 1261.234375 -> 2466.4375 s; Responding false in every sample; CPU never flat; PARTIAL, process left alive. [r4-loading-watch.jsonl]
- Run between 4 and 5 | 2026-10-16T20:13:00Z | Owner/Fable reported force-stop of PID 27792 after about 50 minutes busy; ~175 KB/s reads, disks idle, no log writes, no subscriptions/journal. [User run-5 addendum; not independently measured by run 5]
- Run between 4 and 5 | 2026-10-16T20:14:04Z | Existing launcher log reports prior game exit code 0x1 at 23:14:04 local. This differs from the owner-reported 20:13 UTC; both retained. [r5-launcher-after-exit.log]
- Run 5 | 2026-10-16T20:15:03.960Z | First native action sky.list_windows PASS; no game window. Preflight later confirms no game or launcher process. [r5-first-windows.json]
- Run 5 | 2026-10-16T20:16:19.9423008Z | Launch admission failed before Start-Process; free commit 6120.75 MB. Waited one 60-second interval. [r5-memory-wait.jsonl]
- Run 5 | 2026-10-16T20:17:20.2227261Z | Free commit 6167.12109375 MB; passed. Immediate launch recheck 6195.73828125 MB. [r5-memory-wait.jsonl; r5-launch-1.jsonl]
- Run 5 | 2026-10-16T20:17:24.4581623Z | Fresh ordinary launcher start PID 6328, game PID 8288 at 20:17:24.5687657Z. Survived first-minute watch; no retry. [r5-launch-1.jsonl]
- Run 5 | 2026-10-16T20:18:40.111Z | Single MainMenu Mods click; Mods list visible by 20:18:41.008Z, responsive at 20:18:59. No ten-minute unresponsive wait condition. [r5-ui-events.jsonl; r5-mods-list-profile.json]
- Run 5 | 2026-10-16T20:19:09.303Z | Lower list inspected via scrollbar; eight enabled and two disabled. Next footer outside visible client area. [r5-04-mods-lower-list.json]
- Run 5 | 2026-10-16T20:19:51.044298Z | PrintWindow retained clipped client as diagnostic evidence; no HUD load or reference. [r5-mods-clipped-client-1.json]
- Run 5 | 2026-10-16T20:20:44.4109858Z | Ordinary MainMenu Exit -> Yes closed game with code 0; launcher exited code 0 at 20:20:44.9487332Z. [r5-ordinary-exit.json]
- Run 5 | 2026-10-16T20:20:54.035266+00:00 | No game/launcher remains; all 63 saves, three ini files and launcher/config unchanged. After-exit logs copied and hashed. [r5-after-exit-checks.json; r5-final-protected.json; r5-after-exit-log-hashes.json]

Mechanism proposals:

- MEASURE-C4A-SOURCES: mechanism BLOCKED. In a separately authorized analysis session, qualify an existing read-only native logging/debug surface for activated mod ordering, paired XML/Lua winners, include order and context lifetimes. Enabled rows establish neither activation nor include order.
- MEASURE-C4A-EVENTS: mechanism BLOCKED. Qualify an existing read-only event logger against m2-event-sequence.md: producer, emission/delivery ordinal, typed payload, context and frame boundary. Lua.log is not proof of a complete event sequence.
- MEASURE-C4A-STATE/CORE/API/MINIMAP/ASSETS/CONTROLS: mechanism BLOCKED for typed native values. First prove that a permitted read-only observer provides the requested loaded-state fields. Pixels establish visible UI facts only.
- MEASURE-C4A-REGIONS: NOT READY. After a reachable accepted loaded state, resolve source/control instance raster support and clipping, seal physical geometry and hash it before comparison. Current file declares memberships, not usable rectangles.
- MEASURE-C4A-COMPOSITE: mechanism BLOCKED. Separately qualify a reversible native UI-visibility route or authorized HUD-layer capture for an independent world plate. No plate was synthesized from a HUD image.

---

# C7d

**Run 4: DONE for the requested T128 idle persistence slice — IMPLEMENTER 14a, codex/C7d, frozen CL10.** All acceptance below is measured in run 4 on client `d3d8d0eceaa82eb7fcb6ebb4742c0b38674bc0138ac7f13f9d25dbc059400436`. No played turn is credited.

The launch binary `38b4097dfa58219af9542a3bcca31983d8d7c05644378161c2b7e6b117d66d84` was verified first. Its hard-coded 6144 MiB runtime shader gate required the authorized run-4 gate change in `render.cpp`, plus the 4096 MiB process-start check in `sv_gate.py`. The first reload then exposed a shared mouse-routing bug: visible LoadScreen Continue lay outside its ordinary Stack bounds and the click reached Minimap. `ui.cpp` now follows the existing draw clipping rules; its self-test covers visible out-of-stack input and a clipped ScrollPanel. Each native source change was rebuilt and requalified. The final link uses 117 verified source/object inputs, including `m4_input.cpp`: render and then UI were recompiled in two incremental builds; 116 verified objects were reused per build. Original full-build and incremental provenance are retained. No native source changed after the final baseline.

**Same-binary baseline PASS.** `r4-baseline-02` preserves M1 **707/707**, self-test, three P2 frames `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`, SV **1068 = 915 PASS / 22 inherited FAIL / 131 NOT RUN**, ordinary M2 **119/125** (21 addins execute / 19 complete), and default/m4/c7c validators plus self-tests. C5f still stops at the first pending leader callback, `InfoTooltipInclude.lua:4482` / `GetOpinionTable`, with zero decisions/actions and observation hash `10fcc5255c6bd088f603b55d442fd0e1fefc035d48950c218500c3d96d7f1b1c`. The baseline aggregate's PARTIAL and SV command exit 1 reflect these inherited boundaries, not a new regression.

| Step | Final-binary run and measured result |
|---|---|
| 2 | `r4-reload-02`: original SaveMenu publication; LoadMenu header/list/sort/filter; same-process LoadScreen/Continue; PID 26244, handles 1→2, both close successfully. `c7d-same-equality.json`: **equal=true**. |
| 3 | `r4-fresh-01`: cold original LoadMenu selects the exact step-2 checkpoint, then LoadScreen/Continue; distinct PID 34400, clean close. `c7d-fresh-equality.json`: **equal=true**. |
| 4 | `r4-accept-01`: original QuickSave and LoadMenu QuickSave-row reload; PID 29116, handles 1→2→3, all close successfully. `c7d-quick-equality.json`: **equal=true**. Cancelled/failed overwrite, confirmed sibling, invalid CON refusal and private delete pass. |
| 5 | GameMenu, SaveMenu, LoadMenu and completed after-reload P2 frames, each 3834×2120, have 1917×1060 previews and direct visual inspection. Hashes are in evidence. |

Equality covers exact observation, native UI state, game HUD values and every present hash-bound gameplay journal (the header exposes `city_damage.jsonl`). Raw HUD `CurrentTime` changes and excluded call traces remain recorded. Quick reload additionally records an empty `commands.jsonl` before versus absent after; CL9 explicitly excludes command/request ledgers from restored gameplay journals. No normalization, new tolerance, complete raw-journal equality or independent 25-name absence audit is claimed. Fresh and same-process receipts compare the same original manual publication; QuickSave uses the later generation-1 publication.

The refused-overwrite old checkpoint remains byte-identical at SHA256 `770a6889fcc6b2dce887aee995b4ef46eae400ace7279e4d008f74b39e7c92b7`. Deletion removes the selected private checkpoint and its three companions, with no catalog reference left. No preexisting private content file changed or disappeared; only `manual/list.json` changed. Owner Saves (18 entries) and ModdedSaves (67) metadata listings are exactly equal before/after. This separate requested audit opens no owner save contents and is not an OS-wide access audit.

Visual inspection: the three menus fit P2 and their main text/actions are readable. Selected LoadMenu metadata shows T128 and the expected Roman identity. The accepted after-reload image has no loading/modal dim layer and displays the strategic map and T128 HUD. Remaining gaps are empty portrait/setup icons, a green setup square, cold `TXT_KEY_ERA_1` / `TXT_KEY_ERA_0`, SaveMenu's selected-save `0 Turns` detail despite its T128 native header, and a black minimap. Decorative map art is not a checkpoint preview. The failed-overwrite frame visibly reports that the old entry was retained. Original-game pixel parity and native camera restoration are not claimed.

Resources: actual gate waits **0**; compiler/linker 6144 MiB, native start 4096 MiB, running-client 1024 MiB. There were 4 compiler/linker, 8 start and 132 runtime memory checks. Minimum recorded free commit at these gates was 8125.80 / 7474.42 / 4039.21 MiB respectively; separate runtime samples reached 3001.19 MiB. No below-1024 unwind was exercised. Final resource snapshot stores **27637967829 bytes (25.74 GiB)** under the private root; C free 108.00 GiB and E free 404.92 GiB. Closed superseded artifacts were losslessly compressed with verified hashes. No own native process remains.

Role boundary complied with: no host analysis, Firaxis EXE/DLL inspection, original-game launch, x86, Computer Use, RenderDoc/window control, Docker changes, downloads, `.env`, host-code changes or script-to-core calls. Input targets only our HWND. Frozen CL10 and the private imported save were reverified. Large outputs remain on private E:, no new D: artifacts; main checkout is read-only apart from the explicitly requested pipeline status. Local commits only, no push/merge. Final scope/Ponytail self-review is not independent review.

M3/M4 played rounds, the private 2/20 completed-round autosave trigger, global quickload hotkey and additional hostile-input cases remain NOT RUN. [Evidence](../stand/evidence/c7d-saveload.json), [open questions](../client/spec/c7d-open-questions.md).

# C5f

**PARTIAL — IMPLEMENTER under 14a, codex/C5f, frozen CL10.** Client integration only; no host code changes. M1 707/707 and exact P2 `8f206612...` kept, self-test PASS; SV 1068 keeps 915 PASS / 22 FAIL / 131 NOT RUN. Six requested contract suites and their self-tests pass. **M2 119/125** (was 117); IGE excluded, 21 addins execute / 19 complete.

The client now configures TutorialLevel from a verified private settings copy before save load, then attaches the ordered CL4 UI, CL6 HUD, CL8 providers and CL9/CL10 choices/ModProperties services before creating contexts. Original TutorialEngine passes its settings read. NotificationPanel and RelationsPanel complete on CL10; XML `: upper` handling closes GameMenu. Unicode case remains an explicit contained core refusal. GetHostID for a present SP session lacks a qualified contract; the absent VPUI loader and advisor-history service remain explicit gaps.

The original first leader callback passes the previously refused PreGame reads, then fails at CP InfoTooltipInclude.lua:4482 (`Player.GetOpinionTable`) while pending. The native decision is unanswered: **0 of 2 original-control decisions; 0 of 5 R129 actions**. Full UI M3, R129/H130 client parity and post-turn TopPanel checks are **NOT RUN**. AI progress invokes original listeners on the native bounded coroutine, records their individual failures, renders, and rethrows diagnostics for native copying; it supplies no replacement native values.

The separate existing CL5 canonical wire replay on the same CL10 inputs reaches R129 and H130, including both recorded choices, Library and the three fortifies; this is standalone evidence, not client action credit. Detailed repeated-prefix comparisons, exact CL8 might-cache byte qualification, HUD values, build hashes and inspected P2/preview identities are in [C5f evidence](../stand/evidence/c5f-m3.json). Remaining IDs are in [C5f open questions](../client/spec/c5f-open-questions.md). The world/minimap remain black and the failed leader frame has no visible answer panel. **3D leader: NOT RUN. Astra real-game reference: NOT RUN (Steam elevated; original launch prohibited).**

Role boundary complied with: no host analysis, Firaxis binary inspection, original game, Computer Use, x86 or installed DATA mutation. Original game/mod sources are unchanged and read through client loaders. Local commits only; no push/merge. Resource receipts retain gate checks and all attempts on E:.

---

# CL11

**PARTIAL — bounded ENGINE delivery on codex/CL11.** Case mapping and installer
fix PASS; pending `Player.GetOpinionTable` ADMITTED with **0 changed raw bytes**.
The unchanged client still stops during T128 initialization; M3/M4 acceptance
is not claimed. Final regressions: **78 PASS / 1 FAIL / 81 NOT RUN of 160**.

- **Case mapping:** official Unicode 5.1.0, 33/33 C7c vectors, 21 additional
  explicit cases, eight complete table corpora, 37 Lua checks and 35 refusals.
  Ten candidate versions were checked; 5.1 through 7.0 fit. 5.1 is the earliest
  tested fit, not a uniquely identified embedded version. UTF-8/UTF-16 full
  casing resolves text keys first, does not normalize, and retains strict
  malformed UTF-8/NUL refusal. Generator, compact table and download hashes
  are committed. Production active dictionary remains en_US; other locale
  rules are qualified through the scoped formatter lab.
- **Opinion composition:** 183 direct diplomacy methods / 388-name source
  closure plus review of calls into other game objects; three scenario accumulators and the
  optional civilization-filtered registry callback. Both real T128 leader
  windows pass with owner and marked optional DB copies, original close/back
  handlers through T129, and twenty complete zero-byte snapshot pairs. Each
  final run checks 3340 native/UI callback refusals, 54 embedding refusals and
  44 progress callbacks. Self-review added explicit dispatcher/response
  reentry guards; the final rebuilt bundle was requalified. A literal optional
  Description is qualified; arbitrary new parameterized metadata retains the
  inherited initial-load formatter refusal.
- **ModProperties:** malformed table/schema/view refusal, registration retry,
  real prepare/both-bind/step errors, lock recovery and post-install schema
  change checks PASS. No-match is false; SQL failures are errors.
- **Unchanged client:** 876 source files copied to E and hash-checked around
  build/run; no worktree client edits/junctions. Build PASS, M1 707/707,
  45/45 contexts, self-test and three exact P2 frames PASS. Final M3 loads and
  attaches T128, then stops at `TutorialEngine.lua:543 -> Game.GetTutorialLevel`
  (native exit 78, driver exit 1), with **0/2 answers and 0/5 actions** completed.
  C5f owns the missing tutorial/provider integration and XML formatter routing.
- **Regressions:** all 87 CL10 NOT RUN rows lead the single-worker matrix;
  their final counts are {'PASS': 78, 'FAIL': 1, 'NOT RUN': 8}.
  Every declared input is checked before admission. 78 PASS / 1 FAIL / 81 NOT RUN of 160. Safe historical
  tests: 40 PASS; 237 tests in modules containing cleanup/termination lifecycles
  are named NOT RUN. This is a conservative module-level exclusion. Parent/child
  receipts, final hashes and historical validators are checked by the ledger.
- **Regression failure `trade-edit-full`:** native turn deadline exceeded.
  T133: 94735 ms against 90000 ms; free commit 7786.113 MiB, CPU busy 47.71%. The existing limit is unchanged; the cause of the overrun is unqualified.

All existing exports remain: core 72 -> 73, own gamecore 25 -> 26, Lua 123
unchanged. The two additions are opt-in laboratory entries; the production
permission delta is the separately published `callback_reads` entry. No VP
patch is added; ordered source patch checks PASS (x86 source only, x64 source).
No original-game/Firaxis/analyst binary was read or executed, no x86 engine
was run, and frozen CL10, owner inputs, fixtures, pins and other worktrees
were not modified. Local commits only; no push/merge. Self-review is not an
independent review.

Admission: minimum admitted free commit **6418.02 MiB**;
minimum observed including waits **1661.67 MiB**.
**36 waits / 2160 seconds**. Final private E
usage **39.872 GiB**; C free **109.14 GiB**, E free
**366.59 GiB**. One native slot, jobs ceiling 2, required 6144/8192
MiB memory and C 30/E 100 GiB disk thresholds, 60-second waits retained.

[Contract](CONTRACT.md), [core integration](core/README.md#cl11),
[case audit](cl11_probe/case.md), [opinion audit](cl11_probe/opinion.md),
[installer audit](cl11_probe/mods.md), [client trace](cl11_probe/client.md),
[complete evidence and named NOT RUN rows](../stand/evidence/cl11-case-opinion.json).

<!-- /CL11 -->

# C6i

**PARTIAL — ANALYST under 14a, codex/C6i; implementers receive client/spec only.**
Original Civ5 normal-view rendering contract, renderer-agnostic for the S1d-selected stack; enhanced graphics remain deferred. **0 of 6 areas fully settled; 47 rules (35 established, 12 UNKNOWN), 185 vectors.**

| Area | Established subset | Remaining native gate |
|---|---|---|
| Terrain surface | C6h basis; 300 source descriptors/1,200 masks, 299 compiled names; bicubic gate/basis; bounded CPU grid and alternating-diagonal indices | Loaded composition, selected pieces, active owner cell partition/steps, seams and coast conversion |
| Materials/light | Two 41-row material tables, map/spec/height candidates, scale/projection; light and fog assets | Native blend/UV/normal/specular, default sun/ambient and distance equation |
| Water | CoastStyles/characters, water/river/foam dependencies and core lake semantics | Surface Z, color/depth/transparency, animation and foam geometry |
| Rivers/routes | Core edge/flow semantics, actual observation fields, road/rail/bridge parts and decal groups | Curves, widths, confluences, joins, draping and crossings |
| FOW | Core state domains, viewer knowledge boundary, 18 fluid-fog settings and cloud assets | Normal-view masks/darkening, transitions and cold-load art cache |
| Features/resources | All 25 feature/57 resource rows, 631 landmark candidates, 515 FXSXML closures, specialized forest art and batch arithmetic, ice/icon tables | Art-continent provider, native variants, placement, density and contour rules |

The current read-only DB identity differs from C6h's historical cache; the nine matching installed mod descriptors do not override current client activation or C4t's IGE exclusion. Source identities/candidates are not loaded draw choices. The owner INI requests advanced GPU=0; the qualified bicubic path cannot alone reproduce that profile. Every UNKNOWN has a specific owner-assisted A6/RenderDoc proposal with discriminating cases.

Validation: all **13 suites and their self-tests PASS**; **150 inherited vector files / 4,994 vectors remain byte-identical**. C6i checks catalog/schema/provenance/coverage plus **58 bounded arithmetic cases**. No game, engine or renderer run, no native pixel PASS. Ghidra 11.0.3: **29 headless batches, MAXMEM3G** on the E: junction; **36 gates, zero failures/waits**. REA **0 native queries**: wrapper scratch/heap configuration conflicted with task constraints, so it was left unchanged; empty evidence bundle saved before close_binary. No monitor started or process killed. No host implementation, pins, fixtures, reference bundle, installed data or CL10 changes; local commits only, no push/merge.

[Contract and catalog entry](../client/spec/3d/c6i-contract.md), [S2 build order](../client/spec/3d/c6i-handoff.md), [unresolved ledger](../client/spec/3d/c6i-unresolved.md), [source/tool/validation evidence](../client/spec/3d/c6i-provenance.md).

<!-- /C6i -->

# C4t

**C4t - DONE (bounded client implementation), IMPLEMENTER 14a, pinned CL8.** M2 is **117/125** (was 116); **21/22 addins execute, 19 complete**. One ID/version exclusion policy removes IGE from client activation/VFS/addins without changing installed DATA or the core registry. TextureBar now submits independent primary/second crops through the qualified sampling/blending path; the three T128 BuildMeters use heights **19/52/17**, and row 103 keeps its ten Bars. M1 707/707, self-test, exact P2 `8f206612...`, SV 915/22/131 and the exact C5d T128 first-leader boundary are kept. C4s: **136 PASS / 0 FAIL / 5 NOT RUN**, plus two GPU mip checks. Six P2 captures/previews were inspected: no IGE or overlapping TopPanel values; only the wall clock changes in T128. [Evidence](../stand/evidence/c4t-m2.json), [remaining IDs and limits](../client/spec/c4t-open-questions.md).

Remaining context IDs: **7,16,20,35,71,76,104,110**. Radial Meter and original-client pixel/resource precision remain explicit. The supplementary historical C4 sweep is 1606/1/233: its only failure is the retained unavailable C4j ModsDB identity; no pin or fixture was rewritten. Five isolated source-branch C4s vectors are NOT RUN; actual independent owner BuildMeter calls are recorded. SV captures are byte-identical; T128 frame 3 changes 191 pixels only inside CurrentTime (14:31 to 14:32). The HUD-only world/minimap, crowded left labels, city banners and declared SV camera remain visible limitations.

All own core runs were serial. External CL10 started after successful admission checks during M3/SV, so global exclusivity is not claimed. No process was killed. E usage **13.16 GiB**; memory/disk waits **0**, recorded process waits **840 s**. Implementer/Ponytail self-review, not independent acceptance. Two local part commits; no push/merge.

<!-- /C4t -->

# C4s

**PARTIAL — ANALYST 14a, `codex/C4s`; implementers receive client/spec only.**
TextureBar is FOUND at control/submission level: default Right, initialized
full source despite p=q=0, four-direction crop, independent second percent,
shadow enable/tint/order, logical UV normalization and direct Size/Offset
mutation. Native point/wrap, conditional clipped smooth lookup, shader
tint/alpha and normal screen UI blending are qualified; owner resource/dispatch
and final GPU precision remain open. Bar is a separate Box-based class; Meter defaults/half geometry are
rechecked, with radial raster still open.

- Row19: three BuildMeters need per-instance q and setter history; p=0 alone
  does not authorize hiding or empty success. Both measured FrameButtons
  candidate pairs are logical64x256. No owner q or package winner was invented.
- Row103: retain C4r's completed Bar submissions; no second context gain.
  Rows13/28 retain their Meter radial gate. No new M2 run: **116/125** is the
  inherited receipt, not a C4s result.
- Three computational families, **34 rules / 30 resolved / 141 vectors**.
  Every resolved rule has >=3 cases. All 12 suites and all 12 self-tests pass;
  **147 old vector files / 4,853 vectors byte-identical**. Document validation
  and boundary/source self-checks only; no native or client renderer execution.
- Ghidra11.0.3: **21 completed headless batches**, MAXMEM3G. All project/raw
  artifacts stay in the E: analysis junction. **Zero gate waits**; minimum
  free commit20,924.59 MiB, C113.14 GiB, E482.13 GiB. REA: zero opened targets
  or native queries; live wrapper temp path is outside the task root on C:.
  Empty get_evidence_bundle saved and close_binary succeeded. No monitor left.
- No game/engine, patch, CEG, process-memory read, download/npm, fixture/pin,
  asset/mod/save/launcher, main or concurrent CL9 code changes. Three local
  deliverable commits; no push/merge. Requested pipeline status is written
  separately under C4s in the owner's main checkout.

[Contract](../client/spec/c4s-contract.md) ·
[row handoff](../client/spec/c4s-handoff.md) ·
[unresolved](../client/spec/c4s-unresolved.md) ·
[provenance](../client/spec/c4s-provenance.md).

---

# CL10

**CL10 — PARTIAL, ENGINE, `codex/CL10`.** The audit covers 456 operation names / 2582 sites in 34 selected files. Eight native PreGame getters and three pure native reads are admitted in the audited windows; eleven original cache-writing calls retain their native effects in returned UI windows. The final engine probe answers both T128 decisions and reaches R129: all 44 before/after snapshots and final R129 match standalone replay exactly, without normalization. The 22 diplomacy and 11 marked mandatory readings each change 0 serialized bytes; this does not prove unchanged nonserialized caches. The unchanged C5d client stops during T128 HUD initialization at TutorialEngine.lua:543 / Game.GetTutorialLevel, because its CL9 tutorial service is unconfigured: 0/2 original answers, 0/5 actions. Final native regressions: **73 PASS / 0 FAIL / 87 NOT RUN of 160**. Full Unicode case, complete GetOpinionTable effects and the named unreached CL9 paths remain unqualified. [Evidence](../stand/evidence/cl10-pending-reads.json), [source audit](cl10_probe/audit.md), [client trace](cl10_probe/client-check.md), [core contract](core/README.md#cl10).

- PreGame values match idle/pending/44 AI callbacks/marked mandatory choice; all 39 other installed PreGame operations refuse. Cache probes refuse 3324 unlisted native operations at each diplomacy pause, 3343 during progress, 3081 at mandatory choice, and all 55 cache-call hook attempts.
- Idle deal queries use actual ICvGameDeals1. Mod properties use a read-only supplied database, including active UI-only mods. Missing formatter arguments return one empty string plus a diagnostic. ASCII case conversion is supplied; non-ASCII refuses. The positive native proposal fixture is NOT RUN, and the unchanged client has not adopted the new Modding installer.
- Self-review found an unqualified Modding error path: SQL prepare/bind/step failure currently returns false like no match; the installer does not validate ModProperties schema. Malformed-schema/SQL-error refusal is NOT RUN and needs a follow-up fix.
- CL5 canonical on this final bundle passes command M3, ten human turns through T140, standalone replay and its reload assertions. These command-driven results do not establish original-client control acceptance.
- Client build/M1: 707/707, 45/45 contexts, self-test 0, stable P2 `8f206612...`; tracked client sources unchanged. Final core load: 10.833 s, 310128640 private bytes / 297222144 working-set bytes after load, not a peak. The frozen C4i whole DB blob is absent; current selected SQLite rows/order and source hashes are qualified separately. Client R129, Library, three fortifies, End Turn, H130 and full client replay are NOT RUN.
- GetOpinionTable remains refused at EUI_tooltip_library.lua:718 / InfoTooltipInclude.lua:4482, reached from LeaderHeadRoot.lua:191 GetMoodInfo. Its complete transitive effects are NOT RUN; this is a potential pending barrier, not the observed client exit. Capture/OCC/legacy liberation, full CityView/project purchase, endgame/Maya producers and M4-G10/G11 remain bounded as documented.
- Gates: minimum free commit 15970.2 MiB, C 110.942 GiB, E 432.915 GiB; 0 recorded waits / 0 s. Retained task data 55.509 GiB on E:. Eleven initial Python cache directories (about 833 KiB) briefly used C:; they were moved with hash verification and junctions. All retained run data/build output/copies are on E:. One native slot, jobs ceiling 2; owner-save copies and reference inputs retained.
- Pure checks: 40 PASS. The 237 checks in inherited modules with cleanup/termination lifecycles are individually NOT RUN in evidence. Patch application: 12 x86-source / 21 x64-source patches PASS, no x86 engine run and no new VP patch. Earlier failures and fixes are retained separately from final-bundle receipts.

The first CL9 private-refusal/checkpoint attempts failed before save load because the inherited tutorial-settings copy was missing from CL10 preflight. The input list and private copy were corrected; both first-attempt receipts and the follow-up ledger are retained, with final counts using the latest completed result per row.

The first CL8 provider attempt also exposed a Python loop variable shadowing the newly used CLI options. The loop variable was renamed without changing its assertions; its retry and initial failure are retained.

That harness edit occurred while CL8 city was running: its body passed, but the unchanged ledger correctly invalidated the row because the shared provider-test input hash changed. CL8 city is therefore repeated with frozen harness files; its first result is not counted as PASS.

Final combined source/guard/provenance and Ponytail review is a self-review, not independent review. No original executable inspection or launch, installed-data edits, downloads, cleanup deletion, process termination, push or merge. Existing C ABI exports and ordinary standalone behavior retain their meaning; the measurement protocol is opt-in. A read-only PE check retains every existing named export in all six AMD64 binaries; ordinal-only clients are outside the qualified ABI. Local delivery commits are listed in evidence; the final documentation commit and complete audit table are in the requested main-worktree `host/work/pipeline/CL10/impl-status.md`.

# C4r

**PARTIAL — IMPLEMENTER 14a, `codex/C4r`, pinned final CL8.** Fresh baseline
115/125 becomes **116/125**, preserving all inherited completed contexts.
22/22 addins execute; 20 root chunks complete, with descendant failures retained.
The requested 119/125 target is **not met**. See [evidence](../stand/evidence/c4r-m2.json)
and [explicit gaps](../client/spec/c4r-open-questions.md).

- **103:** Stack axis-anchor normalization, signed offsets/flow, reversed extents
  and ordinary Bar Box pieces implemented. TopPanel text-value rectangles do not
  intersect. The frozen C4q geometry has 611-unit stacks, 626-unit bars and Menu
  at x=1879; clock width can change the live right-stack positions. The separate
  raw `TXT_KEY_IGE_IGE` caption is 142 units wide and still covers resources.
- **16:** zero/zero ScrollPanel ratio is 0; automatic chrome, finite clamping and
  retained values pass 20/20 Lua cases. Original source takes offset 18, then
  reaches `UI.HasMadeProposal` at NotificationPanel.lua:1591. A real native deal
  provider is required; the context remains incomplete.
- **19:** independent companion VFS lookup and missing/invalid-index base fallback
  pass. The exact selected CP Blank.dds loads as a transparent 1x1 texture. All
  original lifecycle phases complete, but three BuildMeter TextureBars expose
  `UNKNOWN C4-PROGRESS-11 raster/crop/shadow`; the row stays incomplete.
- **20:** explicit ordinary-SP member map `{0}`, local ping -1 and empty joining
  collections pass 21/21 Lua cases. Owner MPList reads connected(1)=false, then
  stops at `UI.ProposedDealExists`. Its later player-0/ping/hot-join reads are
  NOT RUN in that context; no empty deal state is fabricated.
- **71:** 10/10 client-Lua formatter cases return exactly one empty string plus a
  diagnostic for the missing argument. Production formatting already did this.
  C4q requires retaining the pinned CL8 fatal-call guard; native completion is
  NOT RUN until a safe host receipt exists.

Remaining IDs: **7, 16, 19, 20, 35, 71, 76, 104, 110**. Rows 7/35/104 retain
engine ownership; 76/110 remain source-deferred. C5D-PREGAME-PENDING is untouched.
Each accepted row binary has M1 **707/707**, self-test exit 0, P2 `8f206612...`,
SV **915 PASS / 22 FAIL / 131 NOT RUN** with unchanged per-ID outcomes, C4
**1607/0/233**, and all default/C4o/C7c/C4q schema suites/self-tests passing.
Final C4q execution is **147 PASS / 0 FAIL / 5 NOT RUN**: full FPK rescan and four
generic manager fallback cases are unexecuted coverage, not passes. The exact
C5d T128 observation `10fcc525...` and first speaker 9/state 12 dispatch failure
at GameplayUtilities.lua:24 remain, with zero answers/actions.

All six final P2 frames (3834x2120) were inspected through 1917x1060 previews;
each triple is pixel- and PNG-stable. The ordinary T128 world field/minimap are
black. The declared-camera SV capture shows terrain/resources/borders/cities/
units, while its minimap remains black and partly reveals the underlying map.
Both keep the raw IGE collision, cramped left city labels and absent BuildMeter
draws/city banners. SV uses a diagnostic camera with city banners disabled;
restored native placement/fog/pixels remain unqualified. Complete visible
control lists with values, actual geometry and all frame hashes are in evidence.
T128 PNG `3a073011...`, preview `e01cd428...`; SV PNG `bf414424...`, preview
`ce8ff02d...`. The SV read-only receipt retains T128, no commands/resume, and
unchanged protected inputs. All output occupies **18.313 GiB** on E:; no gate
waits, minimum free commit **17930.5 MiB**, C: **62.719 GiB**, E: **475.945 GiB**.

Five separate local row commits; no push/merge. All run data and previews stay
on E:. IMPLEMENTER role boundary complied with: no host analysis reads,
Firaxis binary inspection, original game, x86 engine, Computer Use, downloads,
installed-data edits or private .env reads. Only the explicitly requested
impl-status.md is written in the main worktree. Original GPU/pixel equivalence
is NOT RUN; self-review is not an independent review.

# C4q

**PARTIAL — ANALYST 14a, `codex/C4q`; implementers receive `client/spec` only.**
Five bounded M2 cause contracts; row 103 overlap **FOUND**. M2 remains **115/125**.
The deliverables are [contract/data](../client/spec/c4q-contract.md),
[per-row handoff](../client/spec/c4q-handoff.md),
[unresolved proposals](../client/spec/c4q-unresolved.md) and
[provenance](../client/spec/c4q-provenance.md).

- 103: native Stack axis-anchor normalization, signed flow, reversed padding,
  extent union and draw placement; 20 font sizes match retained C4p exactly;
  ordinary colored Box pieces qualify the ten Bar submissions. The frozen
  scenario puts Menu at x=1879,y=0 and computes bar widths 626. Original pixels
  remain unmeasured; IGE's separate placement still intersects resource-image
  rectangles, so no whole-HUD overlap-free acceptance is claimed.
- 16: zero/zero Scroll ratio is 0, automatic chrome hidden, finite values clamp
  and survive resize; original Lua takes offset 18. Zero step arithmetic remains open.
- 19: missing companion index accepts the selected base DDS at 1x1, unpaired,
  marker retained. Independent companion VFS lookup; fresh 147 FPK tables and
  loose sources contain no Blank-index.dds. No substitute asset.
- 20: connection map semantics; successful ordinary SP startup contains member 0,
  so connected(0)=true, absent members=false, ping=-1, empty hot-join=false.
- 71: exact source key plus one enemy string misses 2_Num; native returns one
  empty string after diagnostic. Current CL8 guard stays until a safe host receipt.

Seven computational families, 37 rules (30 resolved/7 UNKNOWN), 152 new vectors.
All 11 suites and all 11 self-tests pass schema/reference checks. All 140 inherited
vector files (4701 vectors) remain byte-identical; no UI/game execution implied.
Ghidra 11.0.3: 27 invocations/74 completed export records, private project on E,
MAXMEM=3G. REA: 6 static/session calls; deep request rejected the junction during
admission; complete evidence saved, close succeeded. All 29 gates passed, zero
waits; minima free commit 22650.01 MiB, C 65.31 GiB, E 508.66 GiB.
No monitor, kills, downloads, game/engine/native DLL run, fixture/pin/data changes,
CEG or live memory. CL9 untouched. Three local commits; no push/merge.
The provenance records two recovered Ghidra inspection limitations and a helper
bytecode cache moved into the analysis directory without deletion.

# C4p

**PARTIAL — IMPLEMENTER 14a, `codex/C4p`, relaunch r2, pinned final CL8.**
Fresh main/C5d baseline is 110/125; final original-Lua/DATA M2 is **115/125**,
preserving all inherited 110. Gained rows **14/37/77/78/118**. All 22 addins
execute; 20 root chunks complete. Remaining IDs are **7,16,19,20,35,71,76,103,104,110**.

F10, Button RGBA, palette fallback, era portraits and CL8 grouping/literal-percent
receivers execute. Eligible declared Denmark and Mongol Paks supply their exact
DATA; ArtInfo is built from actual SQL/seven hashed XML sources with flags2 and
scale/count 1/1. All six registries match C4j plus C4l's explicit correction.
Original art startup mode remains unobserved. Inherited TextButton bounds and
the original stack/reanchor/bar-width sequence are verified; no source injection.

M1 **707/707**, self-test and three P2 `8f206612…` hashes remain. C4 is
**1607 PASS / 0 FAIL / 233 NOT RUN of 1840**; SV is **915/22/131 of 1068**,
unchanged. Default/c4o/c7c suites/self-tests pass as schema validation only.
Final executable is `b302e72314ea1c397f15d69b256ad1d23703f98719ad3e236c51d442586638e2`.
All 134 current build inputs match. One Lua and the CL8 install order are retained.

The exact C5d T128 pending observation remains
`10fcc5255c6bd088f603b55d442fd0e1fefc035d48950c218500c3d96d7f1b1c`.
First leader dispatch still stops at `GameplayUtilities.lua:24 ->
PreGame.GetLeaderName(9)`. **0 UI answers / 0 actions**; C5D-PREGAME-PENDING,
later decisions and turn/parity acceptance are not C4p completions.

All six P2 previews were personally inspected: three normal HUD and three SV,
1917x1060 previews from 3834x2120 originals, each phase byte/pixel stable.
There are **93 drawn viewport HUD controls per frame**, with values and hashes
in evidence and per-frame JSON. Normal hash `8cf1e9ca…`; SV hash `2d023cab…`.
SV is a read-only T128 capture: resume NOT CALLED, no commands, state unchanged,
with the inherited declared C6 camera.

Visible numbers include science +16/7, culture +12/36, faith +16/30, gold +14/62,
happiness 96% (27/14), supply 3/13, trade 0/1, resources 2/0/2, tourism +0,
GP 187, Turn 128 and 800 BC. **Full HUD/no-overlap acceptance is not met**:
normal world and minimap are black, SV minimap is empty, city-name banners and
progress bars are absent, turn/resources overlap raw `TXT_KEY_IGE_IGE`, and
notification border markers are superposed. Original-game pixel comparison is NOT RUN.

Independent later causes remain: zero-height scroll ratio (16), BC-tagged
Blank.dds's missing required index (19), real Network.IsPlayerConnected state
(20), CL8 locale missing argument (71), and explicit raster/stack limits (103).
Engine-owned 7/35/104 and deferred 76/110 remain. See the precise contracts and
next measurements in [C4p gaps](../client/spec/c4p-open-questions.md).

Resource policy is C>=30/E>=100 GiB and free commit>=6144 MiB; all own heavy/native
steps were serial. 258 memory/736 disk admissions, **zero actual waits**; minima
19998.66 MiB free commit, C65.90/E513.67 GiB. Owned E file allocation is about
12.815 GiB, below 80 GiB. Existing E junction retained; new runs/previews and status
bytes are on E. The requested main-tree status path is a file symlink.

14a complied: no host analysis, Firaxis binary inspection, original game, x86,
Computer Use, downloads, protected edits, deletion, process killing, push or merge.
All failed setup/test attempts are retained and distinguished from completed runs.
Review is implementer/Ponytail self-review, not independent acceptance.
[Evidence](../stand/evidence/c4p-m2.json), [previews](work/astra/20261016-c4p/).

# C5d

**PARTIAL — IMPLEMENTER 14a, `codex/C5d`, relaunch r3, pinned final CL8.**
Fresh `r3-base` gates retain M1 707/707, self-test PASS and all three P2 hashes
`8f206612…`; SV retains 915 PASS / 22 FAIL / 131 NOT RUN of 1068.
Default/C5e/C4o suites and self-tests pass. M2 is **110/125**, preserving all
inherited 106; gained rows are 28/30/67/95. All 22 addins execute, 20 complete.

T128 original TopPanel numeric callbacks complete: science +16, gold +14/62,
happiness 96% (27/14), culture +12, faith +16, supply 3/13 and 800 BC.
Native locale checks pass 85/85. There is no client number formatter or
replacement caption. TopPanel's full context remains outside the complete
ledger because its progress-bar raster diagnostics persist. Turn/date overlap
the raw IGE key; lower-right HUD visibility differs between inspected frames.
World/minimap are black in this HUD-only renderer. Leader 3D remains separate,
NOT IMPLEMENTED. Astra original-game reference is NOT RUN; no game was launched.

**M3 remains blocked: 0/2 original UI answers, 0/5 human actions.** Two fresh
prefixes, `r3-base-m3` and `r3-dump`, load all four selected original leader
chunks and reach `(9,12)` without needing foreground focus. Native dispatch
then returns -1: unchanged DiscussionDialog/LeaderHeadRoot reaches
`GameplayUtilities.lua:24 -> PreGame.GetLeaderName(9)`, which CL8 refuses while
pending. No answer, click, default response or continuation is supplied. Both
failure frames lack a leader panel and response controls. Original
TurnProcessing also encounters idle-only `PreGame.IsMultiplayerGame()`:
ten copied AIProgress errors per run, zero rendered AI UI frames; the native
turn still reaches the first decision. The later TradeLogic valuation-cache
boundary remains source-derived, not a measured second-dialogue failure.

The exact first-pending byte exception now **PASSES**: equal 50,350,267-byte
length, exactly the 23 published CL8 offsets, all other bytes equal, and the
entire client dump equals the sealed military-cache reproduction. Observations
match; snapshot JSON differs only at `volatile.state_hash_players`. Both r3
client prefixes repeat byte-for-byte. No normalization is applied. A first
comparison overlapped the still-active writer; its failed receipt is retained
as unqualified. The checker now requires successful native close. This bounded
proof does not qualify client R129/H130 parity, post-turn HUD or the full script.

The interrupted r2 standalone receipt is NOT RUN. The provided CL5 reference
was rerun twice on C:. Both references reach H130; their per-command outcomes,
R129/H130 full snapshot bytes and observation bytes repeat exactly. Each also
matches its separate host replay, including four gameplay journals through H130.
These exact comparisons use no normalization and are recorded in the evidence.
They never count as original-client UI actions. The runner's private-root
containment/freshness checks remain enabled; only the runner's output root is
relocated, with no host source edits. The existing D: input copies remain
hash-preserved. Remaining stage-9 C4o receivers are not attempted before the
required dialogue/action/parity slices complete.

Role boundary complied with: no host analysis, Firaxis executable inspection,
Computer Use, engine/VP/source-Lua/XML changes, shadow gameplay state or direct
gameplay calls from the input driver. The inherited loader resume is explicitly
outside the five human actions. New runs and previews are under worktree
`client/out/c5d-r3` on C:; the old D: directories/junctions are preserved.
New C output is bounded by 5.00 GiB; retained D output is 9.52 GiB and its
file inventory/mtimes are unchanged. R3 records 43 memory and 202 disk samples,
zero waits; minimum free commit 23,858.55 MiB, C 54.64 GiB, D 64.93 GiB.
One native core at a time; no kills, deletions, downloads, push or merge.
[Evidence](../stand/evidence/c5d-m3.json),
[gaps](../client/spec/c5d-open-questions.md).

---

# CL9

**STATUS: PARTIAL — ENGINE M4, `codex/CL9`, relaunch r4.**
The [engine evidence](../stand/evidence/cl9-m4-engine.json),
[choice evidence](../stand/evidence/cl9-mandatory-choices.json),
[core contract](core/README.md#cl9) and
[18-row reconciliation](cl9_probe/reconciled-m4.md) separate measured engine
behavior from client/window acceptance. An in-flight native step is NOT RUN
until its receipt completes.

D1 restored all 196 English IGE strings by applying eight missing XML actions in
declared order to a new disposable snapshot. All 1224 non-localization tables
and schemas compare equal. Nine active mods, 453 declared actions and 22 addins
were audited. The completed historical cache does not prove execution of 281
SQL declarations; two declared files are absent. Dynamic addin database effects
and an exhaustive replay of missing SQL actions remain open. The published
snapshot identity is shared by the core and client; no installed mod or pinned
snapshot was changed.
The pinned localization database itself lacks the IGE rows; extraction and
formatting preserve that omission. Why the historical merged cache omitted
those actions cannot be established without its missing execution history.
The six non-localization metadata tables in the text DB were also compared:
five are identical; `sqlite_sequence` advances by exactly the inserted language
row counts. The Chinese language table and its index are the only schema additions.
The 102 XML actions with non-language entries are inventoried without proving
their row/schema execution. Raw `Table`/`DeleteMissingReferences` element labels
in the earlier audit are XML directives, not evidence of absent SQL tables.

D2 reads the owner's copied `UserSettings.ini [TutorialSettings] TutorialLevel=0`
and supplies one integer to the original Tutorial Lua. Original TutorialEngine.lua
and standalone readback passed on the final bundle.

D3's final-bundle matrix passes 24 answer variants covering 19 kinds, with eight
named kinds NOT RUN.
The bounded attached-root harness invokes original answer calls/bodies and
compares with standalone `player_v1` execution. It does not qualify full popup
population or rendered client behavior. The readback receipt compares 222 values,
3092 refused native operations, 39 refused ABI calls and raw v2 state before/after
reads. These values cover 188 distinct allowed names; 197 other names have no
direct idle/pending value comparison and remain individually NOT RUN.
Nine native popup producers and separate free/faith reward refusal sets
passed on their recorded D3 binaries. Great person, faith great person and
religion found were additionally repeated on the final bundle: all PASS
(180.6 / 148.3 / 155.9 s). The other six producer proofs retain their archived
D3 identities. Organic T139-T189 reached policy T143 and player event T178; a fresh standalone
replay passed 175 comparisons and exact gameplay journal bytes. Three state-41
to state-13 ACK/prompt pairs are recorded explicitly; the original failed replay
is retained. Early failed lab/producer
attempts remain on disk with their reasons; later passes do not erase them.

D4 supplies private v2 publication, bounded header metadata, verified
original-save import, ordered old-root teardown, fresh-generation loading with
exact gameplay journal companions, and deferred native AutoSave requests.
H131 same/fresh-process reload and H132 continuation passed with exact observations
and persisted gameplay/callback journals, including nonzero production-refund history.
The final-bundle repeat
took 418.722 s (the earlier D4 build took 393.358 s). The marked
mandatory-policy checkpoint and eight private callback refusals also passed.
The real AI-diplomacy boundary refuses six private services and still permits
a healthy H129 save afterward. A separate hash-anchored command-trace check
confirms all fields beyond C7b's required fresh sequence/ID.
Native postTurn AutoSave requests were delivered at healthy boundaries; natural
initial requests and nonzero unit-message history were not reached. See the
[private-save evidence](../stand/evidence/cl9-save-reload.json). Final-bundle
IGE, Tutorial, pending readbacks, all 24 choice variants and both save/reload
scenarios passed. The final one-slot ledger has 37 PASS, 0 FAIL and 93 NOT RUN
of 130 named rows. All 19 primary CL5/CL6/CL7/CL8 rows passed; subsequent command
cases were admitted as time allowed. Frozen CL2 was excluded because its second
database copy precedes its disk gate. The 40 safe historical unit checks passed;
237 cleanup/termination tests remain individually NOT RUN.
Its canonical CL5 scenario also passed ten human turns H130-H140 with v2 reload
in the same process and a separate fresh-process replay. This remains an engine
harness result, separate from rendered-client M4 acceptance.

D5 measured three H129-H132 rounds per mode: end-turn C ABI wall time fell from
12.176 / 12.236 / 19.196 s to 8.131 / 8.168 / 10.802 s (mean 14.536 to 9.034 s,
37.85%). Process CPU moved in the same direction. Nine before/after/profile
comparisons preserve exact observation and gameplay journal bytes. Twelve
SUMMARY/persistent/fast journal controls preserve exact call-journal bytes.
The complete measured harness rounds, including admission and Python policy
work, were 24.897 / 14.251 / 32.675 s before and 16.766 / 10.204 / 20.645 s after
(mean 23.941 to 15.871 s). These have a wider boundary than the C ABI timings.
Profiles identify tens of millions of mostly Fireworks call records as our
dominant overhead; native-update self is about 4 s and includes uncovered
adapters. The 50-90 s range was not reproduced on these rounds. The optimization
is opt-in and changes no gameplay; no pure-DLL CPU attribution is claimed.
See [AI evidence](../stand/evidence/cl9-ai-performance.json).

Outputs use the preserved E: junctions; no new D: output. Gates require C free
>=30 GiB, E free >=100 GiB, combined private E usage <80 GiB and free commit
>=6144 MiB (43-civ link >=8192 MiB). One heavy/native step runs at a time,
compiler jobs budget 2. Failed admission waits are recorded at 60-second cadence.
Interrupted runs and inherited deletion/termination tests remain named NOT RUN.
The final status is also written to the explicitly requested MAIN pipeline path.

# C7c

**STATUS: PARTIAL — ANALYST under14a, `codex/C7c`. Implementers receive
`client/spec` only.** [Contract](../client/spec/c7c-contract.md),
[window handoff](../client/spec/c7c-handoff.md),
[verification](../client/spec/c7c-verification.json),
[UNKNOWN ledger](../client/spec/c7c-unresolved.md),
[provenance](../client/spec/c7c-provenance.md).

**Save/load4/4; mandatory-choice12/12; splash/turn10/10; M2 tail4/4;
nine named engine dependency groups;87 rules,277 vectors.** These are bounded
contracts with explicit gaps, not executed-window or M4 acceptance counts.
The source seal contains226 hashed inputs,35 contexts and recursive include
precedence;56 native save-related providers cover20 include-closure files.

Save/list/header/FILETIME/requirements/delete/cloud/session returns and failure
paths are contracted. Native list keys0…N−1 conflict with source ipairs and
retain a reference proposal. Locale case uses the hash-bound embedded full
Unicode/locale/context path, including expansions and old-version differences.
Original choice messages map to existing CL5/CL7 commands or named gaps;
source-local queue/acknowledgement order is distinct from global delivery.
Ordinary EndGameShow is a typed event, and ordinary razing emits city/replay
messages rather than a new modal. Cards and zoom/fade controls remain2D.

M2 row103 now has the TextButton text-extent/bounds/reanchor contract; row71
the eligible Denmark Pak/DDS identity; row118 reload flags and profile scales;
row95 the exact public float/format path. Actual normal-window pixels, final
art mode and CL9's exact tooltip rerun remain unclaimed. M4-P1 private autos,
healthy v2 publication and exact reload policy remain unchanged.

Eight computational families have79 resolved groups and eight UNKNOWNs.
All ten suites/self-tests pass schema/reference checks;132 inherited vector
files remain byte-identical. No game, engine, original DLL, client preview,
attached Lua, native-context, pixel or ten-turn test ran. Source hashes,
protected paths, new-file sizes and private-address boundary were checked.

Ghidra11.0.3:14 launches with3G heap,13 successful scripts, one corrected
finder compile failure despite process exit0,94 distinct exports. REA:one
static session with31 evidence records, complete bundle saved before successful
close; its Ghidra12.1.4 provider is identified separately. No monitor/analysis
Java remains. Every analyzer/open admission passed8192MiB free commit and all
disk gates passed10/60GiB. **Three early rechecks violated the required60-second
cadence**; one further nominal60-second wait measured59.903s. All samples and
the correction are disclosed; no process was killed or file deleted for space.

Local contract/data commit `ef85d4c`, family/vector commit `09bcc6f`; this
section belongs to the third handoff commit. Only the explicitly requested
final pipeline status is written outside this worktree. No push/merge.

# C4o

**STATUS: PARTIAL — ANALYST under14a, `codex/C4o`. Implementers receive `client/spec` only.** [Contract](../client/spec/c4o-contract.md), [HUD call paths](../client/spec/c4o-hud-paths.json), [all19 context outcomes](../client/spec/c4o-handoff.md), [validation](../client/spec/c4o-validation.json), [UNKNOWN proposals](../client/spec/c4o-unresolved.md), [provenance](../client/spec/c4o-provenance.md).

**ToNumber route SAME-FORMATTER; primary causes covered11 of19; IGE text cause FOUND;41 rules,347 vectors.** EXE ToNumber constructs the literal number expression, supplies a double and renders form1 through the same localization DLL imported by VP. Ghidra11 and independent LLVM/PE derivations establish the route; they do not prove universal parity of the open formatter. The source's first science format aborts TopPanel before its setter and final stack resize. Every active numeric label and the economic/demographic overview paths are mapped to source arithmetic, exact Locale calls and core readbacks. Current CL7 still lacks upper/lower and other named transforms.

IGE's declared English XML has196 rows, all absent from the immutable localization input. The memory-only schema reproduction restores its icon-marked caption; engine database build/activation owns a new snapshot, shared by client/core. NotificationPanel produces false locally for icon entries, and native ordinary Button:SetText clears it. Button SetColor, F10-only hotkey output, named font-palette fallback and all120 era-only unit/team-era DATA projections have bounded contracts. Tutorial's exact engine dependency is ICvEngineUtility1::GetTutorialLevel(void); the pinned CL6 exit78 remains contained.

Seven new computational families contain34 resolved rules and seven UNKNOWNs. All nine suites and self-tests pass schema/reference/provenance checks; all125 inherited vector files/4077 vectors are preserved, for132 families/4424 total. No game, engine, original DLL, client preview, native-context or pixel test ran. Six contexts retain dependencies; Replay/touch remain correctly deferred. TextButton layout, composed world heights, GameEvents, PreGame, the exact float tooltip, a missing mounted atlas and art mode/scale are not replaced by defaults.

Current run:0 new Ghidra11 batches,2 REA status calls and0 deep queries/open calls; retained October12 evidence supplies18 Ghidra11 batches and17 REA records, rechecked against current hashes. There were28 failed memory-gate checks, each below8192 MiB; disk gates stayed above10/60 GiB. The optional fresh-analysis retry was withdrawn and its own foreground wait ended by console interrupt; no monitor remains. REA was closed/not open at final status. No external process was stopped to free resources. Local contract/data commit `2805bbd`, families/vectors commit `49d5175`; this section belongs to the third handoff commit. No push/merge.

# C5e

**STATUS: PARTIAL — ANALYST under 14a, `codex/C5e`. Implementers receive
`client/spec` only.** [Contract](../client/spec/c5e-contract.md),
[source identities and exact mappings](../client/spec/c5e-diplo.json),
[validation](../client/spec/c5e-validation.json),
[UNKNOWN proposals](../client/spec/c5e-unresolved.md),
[provenance](../client/spec/c5e-provenance.md). **Areas settled 1 of 5;
T128 decisions mapped 2 of 2; 35 rules, 112 vectors.**

| Area | Result | Established and remaining limits |
|---|---|---|
| 1 Dispatch | PARTIAL | Five arguments, native first/current/queued-speaker branches, selected 2D contexts, priorities, RootUp and waiting predicates. Total delivery/frame order, entry/exit mode and focus remain unmeasured. |
| 2 Answers | PARTIAL | Exact terminal calls for seven observed states, enum/data domains, conditional labels and bounded one-op answer/edit mappings. Full pending-safe provider closure, other original controls and native T128 valuation are unqualified. |
| 3 Exit/resume | PARTIAL | Native leave no-op/queue/final completion gates, zero-argument Leaving event, Escape handlers and CL5 owner-thread continuation. Actual exit timing, hooks and acknowledgement presentation remain open. |
| 4 Text | SETTLED, bounded | Formatted UTF-8 speech, direct Lua display, XML/localized response labels and exact retained T128 strings. Overlong/other-locale/pixel cases are outside this settlement. |
| 5 Owner T128 vectors | PARTIAL; 2/2 mappings | Speaker9/state12 Discussion Back → recorded choice0; speaker16/state4 Trade Refuse → recorded choice0. Optional second-screen controls and original runtime are not measured. |

The first request is `1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -`; the second
is `1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -`. The first sentence reports
an existing friendship, not a state28 invitation. The second offers reciprocal
open borders and 1 GPT from speaker16 for70 turns. Original AILeaderMessage
text must use native_message, excluding the host's explanatory offer suffix.
Animation/data predictions from public producer code are not recorded callback
fields. C4j source selection is a reconstruction, not a fresh native load trace.

The important CL8 dependencies are atomic interception of original mutators,
pending-safe native reads, enabled UiDiploEvent hooks and acknowledgement
presentation after answers. Raw native mutation followed by player_v1 would
duplicate the operation. A later acknowledgement Back must not answer the next
pending decision. The CL5 interactive deadline excludes human wait; resumption
continues the same owner-thread stack, not a second end_turn command. CL6's
introduction-only cohort does not qualify the general native queue.

Five new families provide 30 resolved groups and five UNKNOWN groups, with
112 vectors. All eight suites and self-tests pass: inherited
**1840/303/1068/191/200/222/141**, new **112**; total **125 families/4077 vectors**.
All 120 inherited vector files are byte-identical to launch. Checks cover
schema, references, provenance and declared coverage, not Lua/native behavior.
No game, engine, client or attached Lua ran. C5b remains **0/5 human UI actions**;
no original-frame, pixel, lifecycle or campaign-coverage PASS is added.

Eight Ghidra11.0.3 batches (MAXMEM=3G), 37 target exports; one static REA session
(Ghidra12.1.4 provider), 29 retained evidence records. Complete bundle saved
before successful close. All 12 gate samples passed, zero waits; minimum free
commit before Ghidra was 9,947.69 MiB, minimum C:/D: free 89.01/142.09 GiB.
No monitor, kill, deletion, dynamic REA, live-memory read, CEG/protection work,
download, npm/npx, registration or push/merge. Installed inputs, saves, fixtures,
pins, reference bundles, vp-src and concurrent C4m/CL8 sources were untouched.
The requested final pipeline status is the sole explicit write outside this
worktree. HANDOFF's H1 is unchanged on line1.

Local commits: **34a248f** contract/data; **4fee8ba** families/validator;
the third handoff/report commit is identified in the final pipeline status.
All binary artifacts remain ignored and private. Implementers consume only
the specifications and the headed C5e addenda in C5b/C7b handoffs.

---

# C4m

**C4m — PARTIAL, IMPLEMENTER 14a, pinned CL6.** M2 **95 to 106/125**, 22/22 addins executed, 20 root chunks completed. C4 **1607 PASS / 0 FAIL / 233 NOT RUN of 1840** (two explicit supersessions); C4l **193/0/29 of 222**, C6h **126/0/15 of 141** (13 DATA-reader checks). M1 707/707, self-test and P2 `8f206612…`, SV 915/22/131 of 1068, and the exact C5b T128 pending observation are preserved. TopPanel overlap/number formatting, loaded city/unit anchors and native HUD pixels remain unresolved; ordinary minimap initialization still fails at the hotkey localization provider.

| Cause group | Implementation and limit | M2 after | Final bounded behavior |
|---|---|---:|---|
| Rich text | Shared bitmap grammar, colors, inline runs and multiline truncation; IDs 1,46,73,85,102 complete. | 100 | 48/48 |
| World delivery / C6h | Renderer mode, yield/hover delivery, absent-water state; native XY/height arithmetic and supplied-matrix WorldAnchor layout. IDs 2,3,6,120 complete ordinary lifecycle; no fabricated loaded Z. | 104 | C4l 40/50; C6h 126/141 |
| GameEvents UI | Dynamic context-local wrappers, shared weak bus, methods and protected aggregation. Engine synchronous bridge remains unavailable; addin root completions 19 to 20. | 104 | 41/53 |
| SP wait / kicked | Production SP session reset, eligible participant wait and 64 kicked flags; IDs 0/15 already complete at C5b baseline. | 104 | 12/16; 4 victory-provider cases NOT RUN |
| BoxButton receiver | ColorBoxButtonControl inheritance and inspectable CTypeName; ID 49 NotificationLogPopup completes. MPList reaches named palette dependency. | 105 | 10/10 |
| Include second pass / deferred | Registered Modding second enumeration and all-match source order; ID 44 GenericPopup completes. Tutorial reaches retained CL6 exit-78 dependency; exact call contained with error. IDs 76/110 stay ordinary deferred NOT RUN. | 106 | 17/20; 3 activation cases NOT RUN |
| Unit art | Shared owner/no-era selection for types 0/83, NULL index fallback and actual registry behavior drivers. Later ordinary Button color and era selection remain unresolved. | 106 | 15/15 |
| Art label correction | UnderConstruction exports Under Construction; 141 changed labels in 56 Improvements rows, other five registries unchanged. Two historical vectors explicitly superseded. | 106 | 10/10 |
| Relaunch capture / storage | Measured glyph submission bounds and per-frame values; read-only --sv-loaded T128 mode; current qualified M2 sources in SV profile; explicit UI-only unit-combat legend stimulus; exact disk gates and NTFS/hard-link accounting. SV/legend callbacks retain 104/125. | 106 ordinary | M1/P2, SV and M3 preserved |

TopPanel `#,##0` remains **C5B-HUD-NUMBERS**: C2-LOCALE-06 leaves general number formatting unknown, C2-LOCALE-12/13 cover percent only, C4-UNICODE-07 requires a qualified formatter, and C4l explicitly retains the grouping patterns. Standalone TextButton bounds are also unqualified; no guessed autosize was installed. Core values are not substituted into controls.

Loaded terrain Z and complete camera/calibration remain unknown. C6h native XY and supplied projection execute, but source city/unit anchors are not drawn: the strategic capture has zero world-anchor submissions. Source-owned flags/yields can complete ordinary initialization while later anchors remain unavailable. The owner map has no X/Y wrap.

The unit-combat legend capture is an explicit source `OnOverlaySelected(7)` stimulus: 27 source rows, but only the title, Recon and a clipped fragment of Archery intersect the viewport. LegendStack measures 200x537 while its intermediate Stack remains 200x24, leaving LegendFrame 260x137 at logical y=962. C4-AUTOSIZE-02 uses current direct-child sizes; rule 04 excludes recursive autosize feedback. Ancestor recalculation and the offset-bearing nested flow need qualification. No arbitrary repositioning or extra Lua CalculateSize was injected. This capture does not qualify normal MiniMapPanel initialization, a colored world overlay, or native pixels.

The final SV and legend captures retain **104/125**, not the ordinary M2 106/125: transition callbacks additionally fail context 0 at InGame.lua:1307 (GameViewTypes remains C2-CONSTANT UNKNOWN) and context 3 at PlotHelpManager.lua:1233 (native strategic resource-hit predicate unavailable). The initial stale-profile SV capture was 87/125 with 19 addin completions; it is retained as a failed attempt, then repeated with the qualified current M2 source profile (104/125, 20 addin completions). Visible-control reports record successful positive-alpha submissions intersecting the clip/viewport; texture transparency, occlusion and native pixel equality are not certified.

Seven contracted rows retain later dependencies; two deferred rows preserve ordinary NOT RUN. The ten C4l-uncovered IDs remain **7,28,67,71,77,78,95,103,104,118**. No contract count, DATA calculation or synthetic behavior vector is counted as context completion. Four earlier provisional C6h constructor/reset constant-only passes are explicitly withdrawn in the final suite.

| ID | Context | Current boundary |
|---:|---|---|
| 7 | InGame/CityBannerManager | MEASURE-C6H-HEIGHT: loaded composed raster unavailable |
| 14 | InGame/WorldView/MiniMapPanel | CL-C4G-LOCALIZATION for localized transforms; literal string rules are computational: provider unavailable for Locale.GetHotKeyDescription (C2-LOCALE-01) |
| 16 | InGame/WorldView/ActionInfoPanel/NotificationPanel | ... - EUI Compatibility Files/LUA/NotificationPanel.lua:1814: bad argument #1 to 'SetText' (string expected, got boolean) |
| 19 | InGame/WorldView/UnitPanel | UNKNOWN SetColor receiver Button |
| 20 | InGame/WorldView/MPList | UNKNOWN named palette outside initialized C2f label contract |
| 28 | InGame/WorldView/InfoCorner/TechPanel | UNKNOWN localization mode textkey |
| 30 | InGame/WorldView/DiploCorner | ... - EUI Compatibility Files/LUA/NotificationPanel.lua:1814: bad argument #1 to 'SetText' (string expected, got boolean) |
| 35 | InGame/WorldView/Tutorial | include execution failed game/Assets/Tutorial/lua/TutorialEngine.lua; game/Assets/Tutorial/lua/TutorialEngine.lua:543: CL6-TUTORIAL-LEVEL: Game.GetTutorialLevel() terminates this CL6 bundle at engine.GetTutorialLevel; C4m c4m-includes exit 78 retained |
| 37 | InGame/TechTree | MEASURE-C4L-UNIT-ART-ERA: only loaded no-era unit art is qualified |
| 67 | InGame/EconomicOverview/EconomicGeneralInfo | CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,##0.00 |
| 71 | InGame/DiploOverview/RelationsPanel | UNKNOWN localization mode textkey; asset absent from eligible mounts: CivSymbolsColor32_DLC_04.dds |
| 76 | InGame/EndGameMenu/EndGameReplay | Source-owned hidden DeferLoad: ordinary NOT RUN |
| 77 | InGame/EndGameMenu/EndGameDemographics | CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,###,###,### |
| 78 | InGame/Demographics | CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,###,###,### |
| 95 | InGame/CultureOverview | ... Vox Populi/Core Files/Overrides/CultureOverview.lua:845: CL6-LOCALIZATION-FLOAT: City.GetYieldRateTooltip(6) terminates this CL6 bundle at PushArgument(float); C4i c4i-vfs exit 78 retained |
| 103 | InGame/TopPanel | CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,##0 |
| 104 | InGame/GameMenu | CL-C4G-PREGAME: shared loaded PreGame interface unavailable: IsVictory |
| 110 | InGame/GameMenu/TouchControlsMenu | Source-owned hidden DeferLoad: ordinary NOT RUN |
| 118 | InGame/DebugMenu/DebugMode_Panel | CL-C4G-ART-DATA: ordered native art registry unavailable |

Final executable: `efdf0106707315fa192f377e683c1f35f248f8de76b8c161b479e1617853c2e3`. C5b pending observation: `10fcc5255c6bd088f603b55d442fd0e1fefc035d48950c218500c3d96d7f1b1c`. Corrected Improvements canonical SHA-256: `1913db1df04007f090ebe018b097dc173905f797993bf336150e4ac5abd7338d`.

HUD captures and values are under ignored `host/work/astra/20261012-c4m/` (junction to D:). Original images stay in private runs.

### T128

Physical 3834x2120; previews 1917x1060. This capture: **106/125** contexts, 22/22 addins executed, 20 completed. Exact three-frame stability: **True**. Differences: `[{"pair": [1, 2], "changed_pixels": 0, "bbox": null}, {"pair": [2, 3], "changed_pixels": 0, "bbox": null}]`.

- Frame 1: `3d70a20647e8ec1f6e9a198f5ad2e9ca4e476f34ae5d036fd22b401395c2bc5a`; preview `6eaf2ce47e8abe9861e732fe436c14b907e63852856df7bca197bf91f986911b`; controls `8e8e7961f38a3340a509dead854e50a57c2f828033e9651414e71eb7f2761c52`.
- Frame 2: `3d70a20647e8ec1f6e9a198f5ad2e9ca4e476f34ae5d036fd22b401395c2bc5a`; preview `6eaf2ce47e8abe9861e732fe436c14b907e63852856df7bca197bf91f986911b`; controls `8e8e7961f38a3340a509dead854e50a57c2f828033e9651414e71eb7f2761c52`.
- Frame 3: `3d70a20647e8ec1f6e9a198f5ad2e9ca4e476f34ae5d036fd22b401395c2bc5a`; preview `6eaf2ce47e8abe9861e732fe436c14b907e63852856df7bca197bf91f986911b`; controls `8e8e7961f38a3340a509dead854e50a57c2f828033e9651414e71eb7f2761c52`.

Visible values artifact: `D:\civ5-c4m-20261012\previews\T128-visible-controls-with-values.json`; SHA-256 `ef1e67432f65f94352743538b87452bba9b05fc0d9b54656a11978e3e7f8d0d7`. It contains all three frames; the last frame has 59 drawn submissions.

### strategic

Physical 3834x2120; previews 1917x1060. This capture: **104/125** contexts, 22/22 addins executed, 20 completed. Exact three-frame stability: **True**. Differences: `[{"pair": [1, 2], "changed_pixels": 0, "bbox": null}, {"pair": [2, 3], "changed_pixels": 0, "bbox": null}]`.

- Frame 1: `56f6f14dd25ccdc4034915c5319cd9a892ae6c3b9f0329d6ae545d41266e21de`; preview `9c2f3bc8316c51a17cd56d33f0b000866ff827043cd4b325f0a4ce62bc08e010`; controls `d3e3831dd257229e877b5232f6f9e32869783e1b101da10a76920151a7c63e59`.
- Frame 2: `56f6f14dd25ccdc4034915c5319cd9a892ae6c3b9f0329d6ae545d41266e21de`; preview `9c2f3bc8316c51a17cd56d33f0b000866ff827043cd4b325f0a4ce62bc08e010`; controls `d3e3831dd257229e877b5232f6f9e32869783e1b101da10a76920151a7c63e59`.
- Frame 3: `56f6f14dd25ccdc4034915c5319cd9a892ae6c3b9f0329d6ae545d41266e21de`; preview `9c2f3bc8316c51a17cd56d33f0b000866ff827043cd4b325f0a4ce62bc08e010`; controls `d3e3831dd257229e877b5232f6f9e32869783e1b101da10a76920151a7c63e59`.

Visible values artifact: `D:\civ5-c4m-20261012\previews\strategic-T128-visible-controls-with-values.json`; SHA-256 `c6ccd4bd408c5f1d88d23e4bce3e0640440da1606576f4fbf4768ec29a605457`. It contains all three frames; the last frame has 59 drawn submissions.

### legend

Physical 3834x2120; previews 1917x1060. This capture: **104/125** contexts, 22/22 addins executed, 20 completed. Exact three-frame stability: **True**. Differences: `[{"pair": [1, 2], "changed_pixels": 0, "bbox": null}, {"pair": [2, 3], "changed_pixels": 0, "bbox": null}]`.

- Frame 1: `d4bc5c2cd2ae040911797fbf0791cf2e6d8ee45e71ee6b4e0023a0eadee99c04`; preview `c40170a6adda616ba2e34b11c6b836a02e85ae48669111ffa64b7470e1ece109`; controls `ac938dbc8908b5eddf117b6fe4ed3c22fb7cf40a53848a2bc7868b3bbd9eae0e`.
- Frame 2: `d4bc5c2cd2ae040911797fbf0791cf2e6d8ee45e71ee6b4e0023a0eadee99c04`; preview `c40170a6adda616ba2e34b11c6b836a02e85ae48669111ffa64b7470e1ece109`; controls `8c323f130071d4be92c9dbd48a9e5e9767e14a074e7e8058d3ec77fbe932ca8a`.
- Frame 3: `d4bc5c2cd2ae040911797fbf0791cf2e6d8ee45e71ee6b4e0023a0eadee99c04`; preview `c40170a6adda616ba2e34b11c6b836a02e85ae48669111ffa64b7470e1ece109`; controls `8c323f130071d4be92c9dbd48a9e5e9767e14a074e7e8058d3ec77fbe932ca8a`.

Visible values artifact: `D:\civ5-c4m-20261012\previews\legend-T128-visible-controls-with-values.json`; SHA-256 `56f7f08001323c6c748ccda1a6d0051961b80e129c315b9323ad3985d05797cb`. It contains all three frames; the last frame has 66 drawn submissions.

IMPLEMENTER 14a: no host/work/analysis, original Firaxis DLL/EXE, .env or forbidden analysis read; no original game, x86 engine, Computer Use, downloads, kills or deletion. No host implementation, client-bevy, vp-src, existing spec, fixtures, pins, reference, installed-game/mod/save, main or other worktree changes. Only the explicitly requested external impl-status.md is written outside this worktree. Game DATA through own loaders. Pinned CL6, one Lua per process. Local codex/C4m commits only; no push/merge.

D: allocated usage: 39.214 GiB of 40; unique logical bytes 47.884 GiB. Existing and six newly compressed completed text artifacts retain their contents; six before/after hashes are in evidence. Gate waits: 0. Previous model-capacity interruption remains NOT RUN; it was repeated, not relabelled.

Legend control manifests differ only in TopPanel/CurrentTime (14:22 to 14:23 between frames 1 and 2); the nine final images remain stable within their three-frame series. Submitted control values are not a certification of unoccluded glyph pixels.

---

# CL8

**STATUS: PARTIAL — ENGINE, `codex/CL8`, relaunch r3, 14–15 October (Moscow).** The six engine
deliverables retain verified owner-copy measurements on the unchanged final x64
bundle. The final one-slot regression ledger is **88 PASS / 0 FAIL / 35 NOT RUN of 123**. The 33 CL7 rows
that previously failed input preparation now have **33/33 PASS** and individual results in
[the evidence](../stand/evidence/cl8-attached-client.json). Fable's process restart
on 14 October interrupted `trade-gpt`; that attempt stays NOT RUN. Its fresh
r3 result is separate. The older interrupted `unit-build_trading_post` and its
successful r2 repetition are also retained. Neither interruption is a gate or engine failure.

| Deliverable | Result and measured scope |
|---|---|
| Pending attached Lua | PASS, both real T128 decisions `(speaker 9,state 12)` and `(16,4)` answered by original LeaderHeadRoot.OnClose and complete TradeLogic.OnBack through one shared answer each; exact R129 standalone observation/gameplay-journal replay. CL5 canonical observation and dated journal boundary are byte-equal; undated mod_queries is a historical prefix comparison only. |
| Synchronous GameEvents | PASS, retained root, typed Call/TestAll/TestAny/int/float aggregation, context teardown and original NotificationPanel hooks. PlayerCanConstruct veto changes actual native eligibility and refuses construction; removing it restores acceptance. |
| AI progress | PASS, 43 bounded successful callbacks, one deliberate instruction-budget error, gameplay-mutation refusals and exact standalone replay. No callback or human deadline during a decision wait. |
| City selection | PASS, original CityView route, shared city_select, actual empty R129 production queue, native blocked/foreign refusals, timer semaphore, unit clearing and standalone equality. |
| Pending snapshot | FOUND: Demographics.GetMilitaryMight updates serialized native might/cache-turn fields. Isolated reproduction changes 23 player bytes from `12e2f2aab57b597d` to C5b's exact `1f2288e10c769211`; observations and bytes outside players match. No normalization or VP patch. |
| Victory vector / numbers | PASS, five loaded victories, PreGame.IsVictory and eight real Locale.ToNumber examples including `#,##0`; malformed inputs refused. |
| Final probe / regressions | 88 PASS / 0 FAIL / 35 NOT RUN of 123; strict receipt verification, complete input admission and named unexecuted rows. 55 nondestructive Python checks PASS. |

The additional refusal run passed 3338 native methods,
65 installed UI/PreGame functions, 18 existing ABI
refusals and 19 additional ABI refusals, plus ui_set_input.
The exact allowed operations and ten additive public C APIs are in
[the core contract](core/README.md#cl8); all 45 prior DLL exports remain present.
The probe-only hook export is not a client API. The unchanged r1_lua DLL exports
remain intact. No rebuild was needed on this relaunch.

NOT RUN rows: `cl7-case-culture_bomb`, `cl7-case-city_raze`, `cl4-b`, `cl3-deadline-telemetry`, `cl6-localization`, `cl6-pregame`, `cl6-data`, `cl6-mods`, `cl5-case-notifications`, `cl5-case-research_queue`, `cl5-case-research_steal`, `cl5-case-production`, `cl5-case-units`, `cl5-case-policy`, `cl5-case-policy_branch`, `cl5-case-promotion`, `cl5-case-ideology`, `cl5-case-ideology_switch`, `cl5-case-pantheon`, `cl5-case-religion_found`, `cl5-case-religion_enhance`, `cl5-case-reformation`, `cl5-case-league_proposal`, `cl5-case-league_proposal_repeal`, `cl5-case-league_vote`, `cl5-case-league_repeal`, `cl5-case-group_move_to`, `cl5-case-build_append`, `cl5-case-skip_append`, `cl5-case-mission_cancel`, `cl5-case-mission_cancel_all`, `cl5-case-production_project`, `cl5-case-production_process`, `trade-gift`, `trade-embassy-duplicate`.

Full original Lua context population/rendering, other diplomacy states, the
actual C5b/C4m integration and M3 acceptance remain NOT RUN. Native getters that
write deal/valuation caches remain refused while pending. Hook-side
Player.AddNotification is the explicit original NotificationPanel exception;
embedding C-ABI reentry from idle-originated hooks is outside the measured
contract. CL7 culture_bomb/city_raze retain their absent legal-candidate limits.
The evidence separates those coverage gaps from successful bounded replay.

R3 recorded gate waits: 29 (1740 scheduled seconds);
lowest admitted free commit 6156.57 MiB
(lowest sample including waits 955.56 MiB).
Private D usage 42.474 GiB; final C/D free 70.45/76.28 GiB.
Every native load remained gated; one native slot, no kill or deletion. Input
and frozen CL6 hashes are unchanged. No original executable, x86 engine,
client/client-bevy edit, VP edit, fixture/pin replacement, download, push or merge.
The sole main-checkout write is the explicitly requested pipeline CL8 status.

# C6h

**STATUS: PARTIAL — ANALYST under 14a, `codex/C6h`. Implementers receive `client/spec` only.**
[Contract](../client/spec/c6h-contract.md), [hashed native basis and owner results](../client/spec/c6h-world-basis.json),
[141 vectors](../client/spec/c6h-vectors.md), [UNKNOWN ledger](../client/spec/c6h-unresolved.md),
[provenance](../client/spec/c6h-provenance.md). **2 of 5 areas settled; 25 rules,
20 resolved / five UNKNOWN.** This is bounded static/data analysis, not renderer execution.

| Area | Result | Qualification |
|---|---|---|
| 1. World basis | SETTLED, bounded static geometry | Integer grid/hex shapes, identity default orientation, odd-row parity, native padded basis, scales/origin, no-wrap and X-wrap paths. Native last-bit precision remains unmeasured. |
| 2. Terrain height | PARTIAL | Unsigned raster arithmetic, bounds and X stride; six source height pieces and coast XML values reproduced. Loaded piece composition, seven named centre Z values and water-surface parameter remain unknown. |
| 3. Camera/anchors | PARTIAL | Constructor defaults, startup 45-degree pitch/near 50, nonlinear zoom, focus-based pan bounds and RH perspective/anchor extent rules. Protected getter boundaries left untouched; complete loaded FOV/far/focus/matrix/viewport not observed. |
| 4. 3D hover | SETTLED, bounded normal-view path | Unproject line, intersect fixed world Z=12, inverse world basis, cube rounding with q/r/s tie priority, signed16 store before event. Actual window conversion and degenerate rays remain measurement boundaries. C6 strategic picking is unchanged. |
| 5. Owner computations | PARTIAL | Verified 166×118 and **wrapX=false,wrapY=false**, three non-collinear XY samples and Rome plus six neighbours, hashed constructor/startup matrices. Named ground Z and complete owner camera are null, not fabricated values. |

The installed EuroGiant flags and saved T128 map independently contradict the
brief's X-wrap assumption. Owner calculations use no wrap; generic wrap vectors
are explicitly supplied profiles. Rome (65,33) computes approximately
(-1120.070801,-1440.926392,Z unknown,1). Static-model tolerance is 0.003 world units;
independent scalar reproduction across 19,588 centres has maximum difference
0.0009699555030238116. This is not a native sampled tuple.

Contexts 2/6/7 receive the [C6h handoff addendum](../client/spec/c4l-handoff.md).
Context 7 still needs real ground Z and the current camera; later yield/unit
anchors retain those dependencies. No C4i/C4l lifecycle count is raised. S1's
Y-up benchmark geometry/camera and all historical C6 vectors remain unchanged.

All seven suite and self-tests pass: inherited **1840 / 303 / 1068 / 191 / 200 /
222**, new C6h **141**. All 117 inherited vector files retain SHA-256. Validation
is schema/reference and separate analytical arithmetic, not native behavior.
First commits: **83b2bf8** basis/owner results; **6917b88** families/vectors/additive
validator. The third handoff/report commit hash is in the requested pipeline status.

18 Ghidra11 passes (3 GiB heap), one REA static session / 107 unique evidence
records; complete evidence bundle saved before successful close. All 21 gate
samples passed; zero waits. No monitor, kill, deletion, game/engine/client launch,
live-memory read, dynamic REA, protection bypass, download, npm/npx or registration.
Installed inputs, saves, fixtures, pins, reference bundle, vp-src and concurrent
C5b/CL7 implementation files were untouched. The explicit external pipeline status
is the sole write in the read-only main worktree. No push or merge.

---

# C4l

**STATUS: PARTIAL — ANALYST under 14a, `codex/C4l`. Implementers receive `client/spec` only.**
[Contract](../client/spec/c4l-contract.md), [per-context handoff](../client/spec/c4l-handoff.md),
[UNKNOWN ledger](../client/spec/c4l-unresolved.md) and [provenance](../client/spec/c4l-provenance.md)
deliver 54 rules (46 resolved, eight UNKNOWN) and 222 vectors in eight new families.
The recorded causes of **22 of 32** C4i frontier rows have bounded contracts/dispositions;
this includes two correctly deferred NOT RUN children and is **not** 22 new runtime completions.
All 32 rows retain expected post-implementation behavior and remaining dependencies.

| Cause group | Contract-covered / rows | Established and limits |
|---|---:|---|
| C4i-RICH-TEXT | 5/5 | Static bitmap grammar, missing/unknown tokens, color stack, escaped bracket, inline metric/wrap/truncate rules; DATA joins 224 icon mappings/four textures/244 colors. Native resource bind and pixels remain MEASURE-C4C-INLINE. |
| CL-C4G-WORLD-C6 | 5/6 | Yield grid delivery and unused radius; strategic hover store/event order; renderer predicate; anchor projection and supplied-basis height/water arithmetic. Actual loaded GridToWorld basis/terrain is still unknown for CityBannerManager and later calls. 3D projection is separate. |
| CL-C4G-GAMECORE-SURFACE | 2/2 | Dynamic per-context wrappers/shared bus, callback/error/ordering boundaries and nine methods; native handled/seed semantics. CL must implement synchronous ICvEngineScriptSystem1 emission into the same runtime. |
| SESSION-REMOTE-WAIT | 1/1 | Session reset and eligible-member wait predicate establish explicit one-participant SP false; no AI-slot substitution. |
| CL-C4G-NETWORK-COMMANDS | 1/1 | IsPlayerKicked reads reset session flags for 0..63 and returns false outside; SP outcome is qualified state. |
| MEASURE-C4G-RECEIVER | 2/2 | BoxButton constructs ColorBoxButtonControl inheriting ButtonControlBase; controls expose CTypeName metatable. No global method grant or environment-guard removal. |
| MEASURE-C4J-INCLUDE-SECOND-PASS | 2/2 | Static identity is the same registered Modding index; independently repeated SQLite 3.7.17 query verifies 1868 rows, 1820 existing identities/48 missing declarations and 260 ordered Lua paths. GenericPopup has 21 matches; TutorialInclude has Expansion2 then Expansion1. Actual execution/activation correlation is not measured. |
| C4i-DEFERRED-CONTEXTS | 2/2 dispositions | Source-owned Replay/Touch Help activation and once-per-generation initialization; ordinary hidden state remains NOT RUN. |
| CL-C4G-UI-SELECTION | 2/2 | No-era owner-art selection and NULL-index fallback yield loaded unit types 0/83 icon pairs; broader era/owner routes retain a proposal. |
| CL-C4G-PREGAME | 0/1 | Public loaded victory-vector getter is specified; GameMenu also needs whitespace-prefixed upper localization. |
| CL-C4G-LOCALIZATION | 0/6 | Exact textkey/ToNumber/positional-argument dependencies retained for CL; RelationsPanel separately needs its DLC04 PAK mount. |
| CL6-LOCALIZATION-FLOAT | 0/1 | CultureOverview's exact float tooltip call requires qualified CL support; no concurrent CL7 bundle is claimed tested. |
| CL6-02 / MEASURE-C4J-ART-MODE | 0/1 | Loaded mode/provider and refresh remain unknown; explicit C4j 1/1 test DATA is not a native owner setting. |

**Under Construction correction DONE.** DATA input is `UnderConstruction`; the binary exporter emits
`Under Construction`. The additive corrected Improvements payload changes exactly 141 labels in 56 rows;
five other hashes are unchanged. Both old C4-ARTREG vectors retain their complete bodies and are marked
superseded in the accepted changelog convention, with new vectors and mapping. No historical FAIL was
silently relabelled. Corrected canonical Improvements SHA256:
`1913db1df04007f090ebe018b097dc173905f797993bf336150e4ac5abd7338d`.

Validation: default **1840**, 3d **303**, sv **1068**, m4 **191**, c5c **200**, c4l **222** all PASS
schema/reference checks and self-tests (68/27/34/28/30/59 rejection cases). All 3602 inherited vector
bodies across 109 documents are unchanged; each new resolved group has >=3 vectors, every computational
family >=10. Direct source recheck: 457 identities. Scope/size/private-reference scans and diff checks pass.
This is analyst/Ponytail self-review, not independent review or behavior-adapter/native acceptance.

Tools: Ghidra11 **15 runs**, MAXMEM=3G, about 141.1 s summed process time; one static REA session with
Ghidra 12.1.4 provider, 145 complete evidence records saved before successful close_binary. Missing early
helper candidates and the failed Ghidra11 unit-row decompile are explicitly recorded; checked REA/assembly
and actual registration paths supply the published rules. EXE SHA256
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
All 21 memory/disk gate samples passed: minimum free commit 10932.02 MiB, C:90.48 GiB, D:189.11 GiB;
zero waits, no deletion/kill and no monitor left. No game/client/engine, original DLL execution, CEG,
live memory, dynamic REA, .env, downloads/npm/npx, REA registration, installed/source/save mutation,
fixture/pin/reference change, push or merge. C5b/CL7 implementation files were untouched.

Local delivery commits: `65189f8` contract/DATA; `6b8e93c` families/vectors/validator/addenda; this
handoff/report commit's final hash is in the requested external pipeline status. Started
2026-10-12 03:57:17 UTC, within the five-hour ceiling. C4i remains historically 93/125 complete,
1607/2/231 PASS/FAIL/NOT RUN of 1840, and owner M2 pixels NOT VERIFIED.

---

# C5b

**STATUS: BLOCKED — IMPLEMENTER under 14a, `codex/C5b`, launch main `48ce06e329118a81682417c6c0c8a62407f0095b`.** M3 is **FAIL: 0/5 human actions through original controls**. Strict loading of the owner Post-T128 copy stops at its first native diplomacy decision, before R129. No answer is defaulted or imported from the standalone probe. The original popup is **NOT RUN**: pinned CL6 permits copied pending observations/legal/UI reads, but retains idle-only guards on ordinary attached Lua/CL4 operations. This prevents the required original Lua popup and response path. Full R129/H130 client/standalone parity and the requested M3 frames remain **NOT RUN**. See [bounded evidence](../stand/evidence/c5b-m3.json) and [named gaps](../client/spec/c5b-open-questions.md).

| Ordered slice | Implementation and measured limit |
|---|---|
| 1 — baseline / M3 dependencies | Main's C4i ledger reproduced: 93/125 and 22 executed addins. Final complete lifecycle is 95/125, preserving every old complete ID; C4l-qualified local SP session reset/wait adds InGame and ActionInfoPanel. Native no-era owner-art lookup advances UnitPanel to an explicit Button:SetColor UNKNOWN. |
| 2 — one adapter | Original provider routes share exact offered player_v1 envelopes, generation/phase/turn/player/sequence checks, single-submit and recursive-submit refusal, and distinct rejected/error/NULL handling. Self-test covers 12 envelope refusals, three unqualified mission/confirmation cases and reply classification. Original human command execution is NOT RUN. |
| 3 — selection / actions | Native predicates remain native; core-facing focus/modifiers synchronize first and stay distinct from UIManager input. Loaded fortify action/mission and selected native owner are validated; original cycle/provider routes use the same adapter. Canonical unmodified input only; confirmations, alternate actions and complete city-selection variant remain unqualified. |
| 4 — events / popups | Raw core and UI streams stay separate. Lua callback traces carry original source/control/handler provenance. Context priority replacement now preserves insertion/hide/show/removal order, with a self-test. The native Type popup queue, synchronous GameEvents, global callback order/coalescing and pending original popup delivery are NOT RUN/unresolved; raw capture does not prove delivery. |
| 5 — end turn | Original end-ready helper uses native ready/linked flags; no eligible unit means its qualified no-op. One interactive end_turn runs on the opening thread. Actual strict loader sends exactly one T128 envelope and stops at pending diplomacy. The original EndTurnButton, AI progress UI and H130 are NOT RUN. Terminal/pending shutdown avoids forbidden idle-only Lua calls and closes the core. |
| 6 — actual input | Driver posts press/release only to its own HWND and shares human windowInput/UI::mouse dispatch. It refuses absent, hidden, disabled, ambiguous or occluded controls, checks original callbacks and exactly one expected command, and retains before/after state. Posted-input self-test passes; all five canonical gameplay controls are NOT RUN. No direct Lua-handler or gameplay-core fallback. |
| 7 — comparison | Provided CL5 wire replay reaches R129/Library/three fortifies/H130 and matches its standalone host at observation/UI/gameplay-journal checkpoints, including v2 reload. It also exercises one rejected notification dismissal, so its wire trace is not claimed as the exact original UI script. Client full-turn parity is NOT RUN. Pending prefix equality/differences and repeatability are recorded separately in evidence. |
| 8 — frames | Actual 3834×2120 L128 diagnostics have verified 1917×1060 previews in ignored `host/work/astra/20261012-c5b/` on private D:. These show default/overlapping HUD text and absent world content. R129, after-action and H130 frames remain NOT RUN; no visual acceptance is claimed. |

The actual loader request is `1 1 128 human_active 0 -1 end_turn -1 -1 -`, transported once through `civ5core_end_turn_interactive`. It returns `pending_decision`, turn 128, phase diplomacy, decision id 1, speaker 9/state 12 and the native Netherlands friendship message. Its recognized recorded answer tuple is retained **without submission**. The original five-action trace therefore consists of five NOT RUN rows: Library in Rome 1174; fortify Warriors 1002/1758 and Pathfinder 1003; End Turn. Notification activation and unit cycling are auxiliary original controls, also NOT RUN.

Final executable: `b459bc0aaf1cb6a3742b69916a8791188e676cdabfe2533ec03ea676ea510f02`. Seven build checkpoints retain **M1 707/707, client self-test exit 0, three unchanged P2 frames `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`, SV 915 PASS / 22 FAIL / 131 NOT RUN of 1068**, and full M2 lifecycle regressions. The final full M2 run has **95/125, 22/22 addins executed, 19 root chunks completed**. Aborted strict M3 lifecycles are not substituted for this full baseline. Default/3D/C5c schema and rejection self-tests pass; these are document checks, not new behavior acceptance.

M3-path residuals: NotificationPanel `GameEvents.SetPopulation.Add` (synchronous aggregation bridge), UnitPanel `Button:SetColor` (unqualified receiver), TopPanel `Locale.ToNumber('#,##0')` (installed-language transform), pending Lua/diplomacy and AI progress, complete `UI.DoSelectCityAtPlot`, and native popup/global scheduling. CityView and the empty winning ProductionPopup chunk complete only the measured L128 lifecycle. Actual TopPanel L128 texts include `Science: OFF`, `Policies: OFF`, `000 (+000)` and `Happiness: OFF`, with no date: they are defaults, not native economy values. R129/H130 original HUD, notifications and unit-panel values are NOT RUN. Standalone observer economy is labelled separately in evidence and never inserted into these controls.

The pinned source `D:\civ5-cl6-20261011\out\cl6` is read-only. Copies of civ5core64 `399c2bb6…`, game core `8879d893…`, r1_lua `a97cb9f7…` and the same `r1_lua.lib` are hash-verified; one Lua per process. Save `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff` is unchanged. All runs use the required journal/performance environment. C4l was consumed only through committed client/spec, with no cherry-pick or modification of its files.

Role boundary complied: no `host/work/analysis`, Firaxis executable/library inspection, original game, x86 engine, Computer Use, downloads, game/mod/save changes, main edits, push or merge. No host implementation, client-bevy, vp-src or existing client/spec changes. Reporting files and the explicitly requested external `host/work/pipeline/C5b/impl-status.md` are the only ownership exceptions. Large run directories and previews use private `D:\civ5-c5b-20261012` junctions; final byte usage, gate samples/waits, hashes and local slice commits are in evidence/status. Early standalone runs lacked per-child D: samples and are retained as preliminary runs; final replay adds caller admission around each published ABI load and standalone launch, without changing host code or command policy. No cleanup or process termination was used. Astra real-game reference: **NOT RUN** (elevated Steam; original launch prohibited).

Self-review, not independent review: scope, failure paths, native predicates, one-submit routing, original-control boundary, artifact identities and preserved regressions were checked. Unqualified M3 behavior is left explicit; no success stubs, shadow gameplay state or substituted original popup answers.

Both final client repetitions have identical pending observations, snapshots and raw core/UI streams. At the common T128 pending boundary the client and CL5 observations agree byte-for-byte, but snapshots differ at `volatile.state_hash_players` (`1f2288e10c769211` versus `12e2f2aab57b597d`). This remains **C5B-PENDING-SNAPSHOT**; its cause and harmlessness are not established. No snapshot normalization or full-state parity PASS is introduced.

Final repetitions are `c5b-ui-a/b` and fully admitted `canonical-10/11`. Both actual L128 full frames hash to `b9cfdfae53d896dc759c423b9ad80786b65e2595cb621c9e0f948844216d9b34`; both half-size previews hash to `58b286a44649f2232473eee1e9cfa514d09e2716f93e535eee22eb67e92cd14c`. Private D: usage is **30.825684 GiB / 40 GiB**. Recorded admission minima: **10513.52 MiB free commit, C: 89.8 GiB, D: 164.8 GiB; zero waits**. The final separate resource sample is C: 90.05 GiB / D: 163.61 GiB. Early C-only replay checks remain labelled preliminary; final receipts add C/D admission at every published core open/load and standalone launch. No native source/binary or replay command policy was changed by the caller guard.

# C5c

**STATUS: PARTIAL — ANALYST under 14a, codex/C5c.** Implementers C5b/C7b receive client/spec only. Documentary deliveries are complete: [contract and manifest](../client/spec/c5c-contract.md), seven new families with 200 vectors, both implementer handoff addenda, [UNKNOWN proposals](../client/spec/c5c-unresolved.md) and [provenance](../client/spec/c5c-provenance.md). There are 63 rule rows: 56 resolved groups and seven UNKNOWN groups. One of five areas is settled within the static positive-duration one-human timer scope; no original runtime or M3/M4 UI acceptance is claimed.

| Area | Established | Still unknown | Tools / rough effort |
|---|---|---|---|
| Q-POPUP | Payload mapping; suppression/duplicate queues; bypass Types; ack/replay; context priority and source show/hide/key paths | Original request persistence, reentrant and global dispatch behavior | REA + Ghidra11 + corpus, about 15 min |
| G07/G12 | Core blocker ring order; old/new-Type event; canEnd/dirty; source waiting/next-unit and synchronous core boundaries | Cross-buffer flush/coalescing and original accepted frame | Ghidra11 + REA corroboration + public source, about 6 min |
| G02 | Native mode toggle/gate; distinct modifier providers; actual move/action/research/production tuples | Input synchronization, stale selection, live source winner | Ghidra11 + REA + corpus, about 5 min |
| Q-TIMER | Separate UI count/game semaphore; interrupt; enabled clock, duration/expiry and display formula | Enabled original presentation and excluded invalid settings | Ghidra11 + REA transport + public source, about 4 min |
| Auto/save/load | Absolute-turn cadence, same-phase retention, Initial rotation, define-based quicksave, wrapper result boundary, context-queue cleanup and partial loader order | Real IO/error surface, full bootstrap/rollback and native request reconstruction | REA + Ghidra11 + corpus, about 12 min |

Effort estimates overlap; they are not isolated benchmarks. REA's first static query took 257.196 s; five successful reused-project Ghidra11 batches took 44.084 s total. Important branches were checked in assembly after pseudocode omissions. REA missing small procedures required Ghidra11 fallback. The exact target hash is 5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf; all 37 source identities matched at final verification, including the nine mod descriptors. The complete REA bundle contains 124 records and is preserved in ignored analyst storage; close_binary succeeded.

Validation: default 65/1765, 3d 8/303, sv 18/1068, m4 9/191 and c5c 7/200 families/vectors all PASS schema/reference checks; self-tests pass 58/27/34/28/30 rejection cases respectively. Existing vectors are unchanged. At least three distinct vectors cover every resolved C5c group and at least ten cover every computational family. UNKNOWN rows never count as passing behavior. Private-reference and new-file-size scans pass. This is self-review, not independent review.

Memory gate was >=8192 MiB free commit before every analyzer start; Ghidra11 used -Xmx3G (MAXMEM=3G cap). C:/D: large-write gates were >=10/60 GiB. Zero waits/rechecks; no deletion, kill or monitor. No game/engine, CEG, live-process memory, dynamic REA, installed corpus/save mutation, .env read, download, npm/npx, REA registration, push or merge. Raw analysis stayed in the ignored analysis tree. Existing M4-P1 private checkpoint policy is preserved despite the newly established original native cadence.

Local delivery commits: 656c341 (contract/manifest), 8c6e309 (families/vectors/validator), followed by this handoff/report commit; the requested pipeline status records its final hash. Work started 01:24:25 UTC on 12 October and finished within the five-hour ceiling.

---

# C4j

## C4j addendum

**STATUS: PARTIAL — ANALYST 14a, `codex/C4j`, 12 October 2026. Implementers receive `client/spec` only.**
The six exe-owned ArtInfo construction algorithms are contracted from corpus,
loaded DATA and bounded static UI areas. Computed normal-profile Lua registries
contain Units **207**, UniqueUnits **67**, UnitMembers **367**, Wonders **76**,
Resources **92**, Improvements **56**. Native attachments and sparse indices
are preserved. The actual session's graphics scale/count mode remains UNKNOWN;
the delivered profile explicitly supplies 1/1. This does not make CL6-02 an
available engine provider.

The nine-mod reconstruction separates native query order from dependency/action
order, reproduces the **22** InGameUIAddin rows independently of the **47**
descriptor declarations, and records all **1868** import rows. It identifies
final winners for **55** duplicate import keys, including the all-missing
DiploList import's EUI fallthrough. Four additional DDS physical-container keys
remain UNKNOWN, giving **55/59** distinct import/packed collisions resolved.
All 12 relevant C4h final failure rows and all M2 source-profile collision rows
are mapped individually. Shared's Common XML/Lua route and Expansion1's Gameplay
TutorialChecks are included; selecting only UI-skin directories is insufficient.

All **382** corpus include sites retain source/hash/line provenance: **374**
derived first-match winners, **one** partial all-match sequence and **seven**
UNKNOWN outcomes. GenericPopup has a 21-path ordinary prefix, with matched paths
separated from VFS-opened source identities. Static code's additional enumeration
pass remains unmeasured; neither a 21-file full native list nor empty returns for
the seven unmatched ordinary patterns are claimed. Current ModsDB has no active
rows; the nine-active profile was reconstructed in memory, without updating it.

| Delivered owner artifact | Raw SHA256 of LF bytes |
|---|---|
| [art-registries.json](../client/spec/art-registries.json), 471393 bytes | `9566c113af659166169ac13a1059d156bebea7d6133db365784d35257bbf7e2e` |
| [vfs-winners.json](../client/spec/vfs-winners.json), 712791 bytes | `d4baedf835a074e6e291683bf1f9a290c41e2dec92b741910cfd1622413f9bef` |

Validation: **32 rules**, **75 new vectors** across C4-ARTREG/C4-VFS; default
schema/reference PASS **1840**, including all inherited **1765**. Existing
3D/SV/M4 remain **303/1068/191** and all four self-tests pass. All **201** inherited
contract/vector Git identities are unchanged. Independent pinned SQLite queries
confirm all **274** unit-member attachment orders; final integrity checks confirm
**1823** hashed input identities and all nine descriptors. These are analyst
derivation/schema checks, not client behavior, native conformance or pixel PASS.

All 34 memory/disk admission samples passed, with **zero waits**. Minimum free
commit/C:/D: were **12587.945 MB / 92.9607 GB / 248.4446 GB**; every Ghidra
headless JVM used MAXMEM=3G. Analysis stayed in ignored UI area directories;
no monitor remains. No game/client/engine launch, installed-file change,
live-memory read, CEG/REA, download, push or merge occurred. C4i/CL7 implementation
was untouched. The requested external pipeline status is the sole write outside
this worktree. This is a combined contract/provenance/Ponytail self-review.

See the [implementation handoff](../client/spec/c4j-handoff.md),
[unresolved measurements](../client/spec/c4j-unresolved.md) and
[provenance ledger](../client/spec/c4j-provenance.md). Native qualification and
owner M2 pixels remain NOT VERIFIED; Astra's elevated-Steam restriction was not
bypassed.

---

# C4i

STATUS: PARTIAL
in-game contexts 93 complete of 125; addins 22 of 22 executed, 19 completed; C4 vectors 1607/2/231 of 1840; SV 1068 kept; M1 707/707 kept

C4i, IMPLEMENTER 14a, codex/C4i. The 125/125 and 22/22 completion targets are not achieved.
Addin completed means the unchanged C4h root-chunk count. Descendant/callback failures are not hidden; full addin lifecycle acceptance is NOT VERIFIED.

Completed roots without observed root/descendant failures: 16 of 22. This does not exercise every possible callback.

| Checkpoint | Complete / 125 | Attempted | Addins executed / 22 | Root chunks complete |
|---|---:|---:|---:|---:|
| baseline | 30 | 124 | 22 | 11 |
| bound | 78 | 124 | 22 | 17 |
| final | 93 | 125 | 22 | 19 |
| t129 | 93 | 125 | 22 | 19 |
| repeat | 93 | 125 | 22 | 19 |

CL6 providers and actual values:
{"status": "PASS", "scope": "CL6 client binding readbacks, blocked and unblocked transitions", "executable": {"bytes": 8878080, "sha256": "8bd720e3ac9c35bf9d91f4a09b7a02bc275bdbeae9a60e53e5204225f72274ae"}, "core": {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-provider-final\\m2-core.json", "bytes": 5593, "sha256": "4f69f0b3672338ef65ecd8f65ab2955e642429c7dde23d7526ca51aaf1b5c913"}, "pregame_methods": 46, "slots": 64, "combat_rows": 27, "date": "800 BC", "seeds_timer": [386486090, 386486090, 0], "pregame_state": {"active_player": 0, "available": true, "end_turn_timer_length": 0, "extension_available": true, "game_options": [{"index": 0, "name": "GAMEOPTION_QUICK_COMBAT", "value": 1}, {"index": 1, "name": "GAMEOPTION_QUICK_MOVEMENT", "value": 1}, {"index": 2, "name": "GAMEOPTION_NO_CITY_RAZING", "value": 1}, {"index": 3, "name": "GAMEOPTION_RAGING_BARBARIANS", "value": 0}, {"index": 4, "name": "GAMEOPTION_NO_GOODY_HUTS", "value": 1}, {"index": 5, "name": "GAMEOPTION_BAD_EVENTS", "value": 1}, {"index": 6, "name": "GAMEOPTION_CIV_SPECIFIC_EVENTS", "value": 1}, {"index": 7, "name": "GAMEOPTION_GOOD_EVENTS", "value": 1}, {"index": 8, "name": "GAMEOPTION_NEUTRAL_EVENTS", "value": 1}, {"index": 9, "name": "GAMEOPTION_TRADE_EVENTS", "value": 1}, {"index": 10, "name": "GAMEOPTION_SIMULTANEOUS_TURNS", "value": 0}, {"index": 11, "name": "GAMEOPTION_DYNAMIC_TURNS", "value": 0}, {"index": 12, "name": "GAMEOPTION_PITBOSS", "value": 0}, {"index": 13, "name": "GAMEOPTION_DISABLE_AI_VICTORY_COMPETITION", "value": 0}, {"index": 14, "name": "GAMEOPTION_DISABLE_AI_ENDGAME_AGGRESSION", "value": 0}, {"index": 15, "name": "GAMEOPTION_NO_LEAGUES", "value": 0}, {"index": 16, "name": "GAMEOPTION_RANDOMIZED_VICTORIES", "value": 0}, {"index": 17, "name": "GAMEOPTION_DISABLE_RESEARCH_AGREEMENTS", "value": 0}, {"index": 18, "name": "GAMEOPTION_RANDOMIZE_CITY_NAMES", "value": 0}, {"index": 19, "name": "GAMEOPTION_NO_ESPIONAGE", "value": 0}, {"index": 20, "name": "GAMEOPTION_ENABLE_VASSALAGE", "value": 1}, {"index": 21, "name": "GAMEOPTION_KEEP_UNMET_PLAYERS_UNKNOWN", "value": 0}, {"index": 22, "name": "GAMEOPTION_CHILL_BARBARIANS", "value": 0}, {"index": 23, "name": "GAMEOPTION_NO_VOLUNTARY_VASSALAGE", "value": 0}, {"index": 24, "name": "GAMEOPTION_ENABLE_TECH_TRADING", "value": 0}, {"index": 25, "name": "GAMEOPTION_PASSIVE_ESPIONAGE", "value": 0}, {"index": 26, "name": "GAMEOPTION_BARB_GG_GA_POINTS", "value": 0}, {"index": 27, "name": "GAMEOPTION_TRANSPARENT_DIPLOMACY", "value": 0}, {"index": 28, "name": "GAMEOPTION_NO_TECH_BROKERING", "value": 1}, {"index": 29, "name": "GAMEOPTION_NO_BARBARIANS", "value": 0}, {"index": 30, "name": "GAMEOPTION_ALWAYS_WAR", "value": 0}, {"index": 31, "name": "GAMEOPTION_ALWAYS_PEACE", "value": 0}, {"index": 32, "name": "GAMEOPTION_ONE_CITY_CHALLENGE", "value": 0}, {"index": 33, "name": "GAMEOPTION_NO_CHANGING_WAR_PEACE", "value": 0}, {"index": 34, "name": "GAMEOPTION_NEW_RANDOM_SEED", "value": 0}, {"index": 35, "name": "GAMEOPTION_LOCK_MODS", "value": 0}, {"index": 36, "name": "GAMEOPTION_COMPLETE_KILLS", "value": 0}, {"index": 37, "name": "GAMEOPTION_RANDOM_PERSONALITIES", "value": 0}, {"index": 38, "name": "GAMEOPTION_POLICY_SAVING", "value": 0}, {"index": 39, "name": "GAMEOPTION_PROMOTION_SAVING", "value": 0}, {"index": 40, "name": "GAMEOPTION_END_TURN_TIMER_ENABLED", "value": 0}, {"index": 41, "name": "GAMEOPTION_DISABLE_START_BIAS", "value": 0}, {"index": 42, "name": "GAMEOPTION_NO_SCIENCE", "value": 0}, {"index": 43, "name": "GAMEOPTION_NO_POLICIES", "value": 0}, {"index": 44, "name": "GAMEOPTION_NO_HAPPINESS", "value": 0}, {"index": 45, "name": "GAMEOPTION_NO_TUTORIAL", "value": 0}, {"index": 46, "name": "GAMEOPTION_NO_RELIGION", "value": 0}, {"index": 47, "name": "GAMEOPTION_NO_CULTURE_OVERVIEW_UI", "value": 0}, {"index": 48, "name": "GAMEOPTION_CULTURE_JFD_ABORIGINAL", "value": 1}, {"index": 49, "name": "GAMEOPTION_CULTURE_JFD_ANDEAN", "value": 1}, {"index": 50, "name": "GAMEOPTION_CULTURE_JFD_BANTU", "value": 1}, {"index": 51, "name": "GAMEOPTION_CULTURE_JFD_BHARATA", "value": 1}, {"index": 52, "name": "GAMEOPTION_CULTURE_JFD_CENTRAL", "value": 1}, {"index": 53, "name": "GAMEOPTION_CULTURE_JFD_CLASSICAL", "value": 1}, {"index": 54, "name": "GAMEOPTION_CULTURE_JFD_COLONIAL", "value": 1}, {"index": 55, "name": "GAMEOPTION_CULTURE_JFD_EASTERN", "value": 1}, {"index": 56, "name": "GAMEOPTION_CULTURE_JFD_EAST_INDIES", "value": 1}, {"index": 57, "name": "GAMEOPTION_CULTURE_JFD_GREAT_PLAINS", "value": 1}, {"index": 58, "name": "GAMEOPTION_CULTURE_JFD_HIMALAYAN", "value": 1}, {"index": 59, "name": "GAMEOPTION_CULTURE_JFD_IRANIAN", "value": 1}, {"index": 60, "name": "GAMEOPTION_CULTURE_JFD_ISLAMIC", "value": 1}, {"index": 61, "name": "GAMEOPTION_CULTURE_JFD_KATUJE", "value": 1}, {"index": 62, "name": "GAMEOPTION_CULTURE_JFD_MANDALA", "value": 1}, {"index": 63, "name": "GAMEOPTION_CULTURE_JFD_MESOAMERICAN", "value": 1}, {"index": 64, "name": "GAMEOPTION_CULTURE_JFD_MESOPOTAMIC", "value": 1}, {"index": 65, "name": "GAMEOPTION_CULTURE_JFD_NORTHERN", "value": 1}, {"index": 66, "name": "GAMEOPTION_CULTURE_JFD_OCEANIC", "value": 1}, {"index": 67, "name": "GAMEOPTION_CULTURE_JFD_ORIENTAL", "value": 1}, {"index": 68, "name": "GAMEOPTION_CULTURE_JFD_PACIFIC", "value": 1}, {"index": 69, "name": "GAMEOPTION_CULTURE_JFD_POLAR", "value": 1}, {"index": 70, "name": "GAMEOPTION_CULTURE_JFD_SAHARAN", "value": 1}, {"index": 71, "name": "GAMEOPTION_CULTURE_JFD_SEMITIC", "value": 1}, {"index": 72, "name": "GAMEOPTION_CULTURE_JFD_SOUTHERN", "value": 1}, {"index": 73, "name": "GAMEOPTION_CULTURE_JFD_STEPPE", "value": 1}, {"index": 74, "name": "GAMEOPTION_CULTURE_JFD_TOTALITARIAN", "value": 1}, {"index": 75, "name": "GAMEOPTION_CULTURE_JFD_WEST_AFRICAN", "value": 1}, {"index": 76, "name": "GAMEOPTION_CULTURE_JFD_WESTERN", "value": 1}, {"index": 77, "name": "GAMEOPTION_CULTURE_JFD_WOODLANDS", "value": 1}], "game_started": true, "game_turn": 128, "game_type": 0, "hotseat": false, "internet": false, "map_options": [{"index": 0, "name": "1", "value": 1}, {"index": 1, "name": "2", "value": 1}, {"index": 2, "name": "4", "value": 2}, {"index": 3, "name": "8", "value": 4}, {"index": 4, "name": "3", "value": 1}, {"index": 5, "name": "6", "value": 0}, {"index": 6, "name": "9", "value": 0}, {"index": 7, "name": "10", "value": 1}], "map_script": "C:\\Users\\Maks\\Documents\\My Games\\Sid Meier's Civilization 5\\MODS\\Gedemon's YnAEMP v25\\EuroGiant.Civ5Map", "map_seed": 386486090, "multiplayer": false, "pitboss_turn_time": 0, "sync_seed": 386486090, "turn_timer": 1}, "selected_pregame_slot": {"civilization": 14, "claim": 2, "human": true, "leader": 2, "nickname": "Player 1", "nickname_displayed": "Player 1", "playable": true, "player": 0, "ready": false, "status": 3, "team": 0}, "combat_infos": [{"Description": "Recon", "ID": 0, "ProviderIndex": 0, "Type": "UNITCOMBAT_RECON"}, {"Description": "Archery", "ID": 1, "ProviderIndex": 1, "Type": "UNITCOMBAT_ARCHER"}, {"Description": "Mounted", "ID": 2, "ProviderIndex": 2, "Type": "UNITCOMBAT_MOUNTED"}, {"Description": "Melee", "ID": 3, "ProviderIndex": 3, "Type": "UNITCOMBAT_MELEE"}, {"Description": "Siege", "ID": 4, "ProviderIndex": 4, "Type": "UNITCOMBAT_SIEGE"}, {"Description": "Gunpowder", "ID": 5, "ProviderIndex": 5, "Type": "UNITCOMBAT_GUN"}, {"Description": "Armored", "ID": 6, "ProviderIndex": 6, "Type": "UNITCOMBAT_ARMOR"}, {"Description": "Helicopter", "ID": 7, "ProviderIndex": 7, "Type": "UNITCOMBAT_HELICOPTER"}, {"Description": "Naval Ranged", "ID": 8, "ProviderIndex": 8, "Type": "UNITCOMBAT_NAVALRANGED"}, {"Description": "Fighter", "ID": 9, "ProviderIndex": 9, "Type": "UNITCOMBAT_FIGHTER"}, {"Description": "Bomber", "ID": 10, "ProviderIndex": 10, "Type": "UNITCOMBAT_BOMBER"}, {"Description": "Naval Melee", "ID": 11, "ProviderIndex": 11, "Type": "UNITCOMBAT_NAVALMELEE"}, {"Description": "Submarine", "ID": 12, "ProviderIndex": 12, "Type": "UNITCOMBAT_SUBMARINE"}, {"Description": "Carrier", "ID": 13, "ProviderIndex": 13, "Type": "UNITCOMBAT_CARRIER"}, {"Description": "Missile", "ID": 14, "ProviderIndex": 14, "Type": "UNITCOMBAT_MISSILE"}, {"Description": "Nuclear Weapon", "ID": 15, "ProviderIndex": 15, "Type": "UNITCOMBAT_NUKE"}, {"Description": "Settler", "ID": 16, "ProviderIndex": 16, "Type": "UNITCOMBAT_SETTLER"}, {"Description": "Worker", "ID": 17, "ProviderIndex": 17, "Type": "UNITCOMBAT_WORKER"}, {"Description": "Work Boat", "ID": 18, "ProviderIndex": 18, "Type": "UNITCOMBAT_WORKBOAT"}, {"Description": "Caravan", "ID": 19, "ProviderIndex": 19, "Type": "UNITCOMBAT_CARAVAN"}, {"Description": "Cargo", "ID": 20, "ProviderIndex": 20, "Type": "UNITCOMBAT_CARGO"}, {"Description": "Missionary", "ID": 21, "ProviderIndex": 21, "Type": "UNITCOMBAT_MISSIONARY"}, {"Description": "Inquisitor", "ID": 22, "ProviderIndex": 22, "Type": "UNITCOMBAT_INQUISITOR"}, {"Description": "Diplomacy", "ID": 23, "ProviderIndex": 23, "Type": "UNITCOMBAT_DIPLOMACY"}, {"Description": "Archaeologist", "ID": 24, "ProviderIndex": 24, "Type": "UNITCOMBAT_ARCHAEOLOGIST"}, {"Description": "Great Person", "ID": 25, "ProviderIndex": 25, "Type": "UNITCOMBAT_SPECIAL_PEOPLE"}, {"Description": "Spaceship Part", "ID": 26, "ProviderIndex": 26, "Type": "UNITCOMBAT_SPACESHIP"}], "isolated_mode6_legend": [{"Color": {"B": 0.20000001788139343, "G": 1, "R": 1}, "Name": "Recon"}, {"Color": {"B": 0.20000001788139343, "G": 0, "R": 1}, "Name": "Archery"}, {"Color": {"B": 0, "G": 0.40000003576278687, "R": 1}, "Name": "Mounted"}, {"Color": {"B": 0, "G": 0, "R": 0.40000003576278687}, "Name": "Melee"}, {"Color": {"B": 0.40000003576278687, "G": 0.6000000238418579, "R": 1}, "Name": "Siege"}, {"Color": {"B": 0, "G": 0.40000003576278687, "R": 0.6000000238418579}, "Name": "Gunpowder"}, {"Color": {"B": 0.40000003576278687, "G": 0.6000000238418579, "R": 0.6000000238418579}, "Name": "Armored"}, {"Color": {"B": 0.20000001788139343, "G": 0.6000000238418579, "R": 0.40000003576278687}, "Name": "Helicopter"}, {"Color": {"B": 0.8000000715255737, "G": 1, "R": 0.40000003576278687}, "Name": "Naval Ranged"}, {"Color": {"B": 0.20000001788139343, "G": 1, "R": 0.6000000238418579}, "Name": "Fighter"}, {"Color": {"B": 0.20000001788139343, "G": 0.8000000715255737, "R": 0}, "Name": "Bomber"}, {"Color": {"B": 0, "G": 0.20000001788139343, "R": 0.20000001788139343}, "Name": "Naval Melee"}, {"Color": {"B": 1, "G": 1, "R": 0.6000000238418579}, "Name": "Submarine"}, {"Color": {"B": 0.8000000715255737, "G": 1, "R": 0.8000000715255737}, "Name": "Carrier"}, {"Color": {"B": 0.40000003576278687, "G": 0.40000003576278687, "R": 1}, "Name": "Missile"}, {"Color": {"B": 1, "G": 0.20000001788139343, "R": 0.40000003576278687}, "Name": "Nuclear Weapon"}, {"Color": {"B": 0.8000000715255737, "G": 0.20000001788139343, "R": 0.8000000715255737}, "Name": "Settler"}, {"Color": {"B": 0.20000001788139343, "G": 0.8000000715255737, "R": 0.8000000715255737}, "Name": "Worker"}, {"Color": {"B": 0.40000003576278687, "G": 0, "R": 0.8000000715255737}, "Name": "Work Boat"}, {"Color": {"B": 1, "G": 0.20000001788139343, "R": 0.8000000715255737}, "Name": "Caravan"}, {"Color": {"B": 0.20000001788139343, "G": 1, "R": 1}, "Name": "Cargo"}, {"Color": {"B": 0.20000001788139343, "G": 0, "R": 1}, "Name": "Missionary"}, {"Color": {"B": 0, "G": 0.40000003576278687, "R": 1}, "Name": "Inquisitor"}, {"Color": {"B": 0, "G": 0, "R": 0.40000003576278687}, "Name": "Diplomacy"}, {"Color": {"B": 0.40000003576278687, "G": 0.6000000238418579, "R": 1}, "Name": "Archaeologist"}, {"Color": {"B": 0, "G": 0.40000003576278687, "R": 0.6000000238418579}, "Name": "Great Person"}, {"Color": {"B": 0.40000003576278687, "G": 0.6000000238418579, "R": 0.6000000238418579}, "Name": "Spaceship Part"}], "hud_before": {"city_screen_blocked": false, "city_screen_up": false, "dirty_bits": [false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, true, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false], "popup_semaphore": 0, "popup_up": false}, "hud_after": {"city_screen_blocked": false, "city_screen_up": false, "dirty_bits": [false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, true, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false], "popup_semaphore": 0, "popup_up": false}, "city_screen_transitions": [{"up": true, "result": 1, "city_screen_up": true, "semaphore": 1}, {"up": true, "result": 1, "city_screen_up": true, "semaphore": 1}, {"up": false, "result": 1, "city_screen_up": false, "semaphore": 0}], "city_screen_blocked_result": 2, "options": {"missing_count": 0, "zero_count": 1, "zero_value": 0}, "engine_mods": [{"id": "8411a7a8-dad3-4622-a18e-fcc18324c799", "name": "(2) Vox Populi", "version": 17}, {"id": "aec5d10d-f00f-4fc7-b330-c3a1e86c91c3", "name": "InfoAddict", "version": 22}, {"id": "d1b6328c-ff44-4b0d-aad7-c657f83610cd", "name": "(1) Community Patch", "version": 151}], "city_blocked": "PASS: documented CL6 laboratory on a disposable copy", "matchmaking_players": [{"playerID": 0, "playerName": "Player 1"}, {"playerID": 1, "playerName": "AI"}, {"playerID": 2, "playerName": "AI"}, {"playerID": 3, "playerName": "AI"}, {"playerID": 4, "playerName": "AI"}, {"playerID": 5, "playerName": "AI"}, {"playerID": 6, "playerName": "AI"}, {"playerID": 7, "playerName": "AI"}, {"playerID": 8, "playerName": "AI"}, {"playerID": 9, "playerName": "AI"}, {"playerID": 10, "playerName": "AI"}, {"playerID": 11, "playerName": "AI"}, {"playerID": 12, "playerName": "AI"}, {"playerID": 13, "playerName": "AI"}, {"playerID": 14, "playerName": "AI"}, {"playerID": 15, "playerName": "AI"}, {"playerID": 16, "playerName": "AI"}, {"playerID": 17, "playerName": "AI"}, {"playerID": 18, "playerName": "AI"}, {"playerID": 19, "playerName": "AI"}], "context_slots": [0, 1, 2, 0, 1, 2, 3, 4, 14, 2], "timer": {"timer_after": {"current_turn_seconds": 16.7008152, "enabled": false, "held_for_human": false, "max_turn_seconds": 630, "owner": "DLL", "pause_delta_seconds": 0, "semaphore": 0, "since_turn_start_seconds": 16.7008209}, "timer_before": {"current_turn_seconds": 16.6362476, "enabled": false, "held_for_human": false, "max_turn_seconds": 630, "owner": "DLL", "pause_delta_seconds": 0, "semaphore": 0, "since_turn_start_seconds": 16.6362534}, "timer_popup_two": {"current_turn_seconds": 16.6364689, "enabled": false, "held_for_human": false, "max_turn_seconds": 630, "owner": "DLL", "pause_delta_seconds": 0, "semaphore": 2, "since_turn_start_seconds": 16.6364746}, "timer_popup_zero": {"current_turn_seconds": 16.6365967, "enabled": false, "held_for_human": false, "max_turn_seconds": 630, "owner": "DLL", "pause_delta_seconds": 0, "semaphore": 0, "since_turn_start_seconds": 16.6366024}}, "artifacts": [{"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-provider-final\\m2-cl6-providers.json", "bytes": 424185, "sha256": "a1a5ab68aaa39974cf24f0e1516a35d6e4be4eefa8c2944a26dc08b220a342e0"}, {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-provider-final\\m2-cl6-provider-check.json", "bytes": 72678, "sha256": "b4fb0520684e905bdacf4cc6c43eb4de90accc60bd3c65b98e9cda027303548e"}], "artifact": {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-provider-final\\cl6-binding-check.json", "bytes": 23792, "sha256": "bebf7639d84cfd8d83dfc4ebbf32cbccc7552431e4d1b1854390cb1220a60997"}}

Engine mod registry is its three actual rows; the nine-active UI DATA profile is separately qualified by C4j. Native activation chronology remains CL6-03 / MEASURE-C4J-ACTIVATION.
C4 launch families (1765): {"PASS": 1534, "NOT RUN": 231, "FAIL": 0}; new C4j families (75): {"PASS": 73, "FAIL": 2, "NOT RUN": 0}.
Two inherited UV failures are fixed; pre-init execution is measured on a real loaded checkpoint. Live-unit/minimap fixture prerequisites are NOT RUN, not repaired by stubs.
Two C4j failures are the Under Construction / UnderConstruction contract conflict (141 selector nodes; diagnostic-only relabelling reproduces the alternate hash). Expectations are unchanged.

Execution / repeatability / bounded conformance / coverage:
{"execution": "EXECUTED PARTIAL: actual shared CL6 and source-owned Lua; captures exit 2 with named unsupported paths and clean core close", "repeatability": "See same-build lifecycle comparison, all three frame hashes per run and unmasked pixel difference", "bounded_conformance": {"c4": {"PASS": 1607, "FAIL": 2, "NOT RUN": 231}, "total": 1840, "owner_pixels": "NOT VERIFIED until the Astra M2 reference"}, "coverage": {"contexts": 93, "denominator": 125, "addins_executed": 22, "addins_root_completed": 19, "addin_denominator": 22, "completed_roots_without_observed_descendant_failures": 16, "full_addin_lifecycle": "NOT VERIFIED; descendant failures remain explicit"}}
{"fixed_lifecycle_signature_equal": true, "core_state_equal": true, "addin_root_outcomes_equal": true, "pixels": [{"frame": 1, "first": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-final2\\m2-frame-1.png", "second": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-repeat2\\m2-frame-1.png", "changed_pixels": 0, "bounding_box": null, "scope": "all RGBA pixels; no region excluded or accepted by masking"}, {"frame": 2, "first": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-final2\\m2-frame-2.png", "second": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-repeat2\\m2-frame-2.png", "changed_pixels": 392, "bounding_box": [3795, 2, 3827, 24], "scope": "all RGBA pixels; no region excluded or accepted by masking"}, {"frame": 3, "first": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-final2\\m2-frame-3.png", "second": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-repeat2\\m2-frame-3.png", "changed_pixels": 392, "bounding_box": [3795, 2, 3827, 24], "scope": "all RGBA pixels; no region excluded or accepted by masking"}], "pixelwise_equal_all_three": false, "boundary": "All RGBA pixels compared without masking. C4i leaves supplied clock/provider state unchanged; native timing is unqualified. Stable own frames are not native acceptance."}

Remaining fixed-ledger contexts grouped by cause:

CL-C4G-NETWORK-COMMANDS: 0
[{"id": 0, "context": "InGame", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "CL-C4G-NETWORK-COMMANDS: provider unavailable for Network.IsPlayerKicked (C4-PROTOCOLS-01)"}, "diagnostics": ["CL-C4G-NETWORK-COMMANDS: provider unavailable for Network.IsPlayerKicked (C4-PROTOCOLS-01)"], "deferred": null}]

C4i-RICH-TEXT: 1, 46, 73, 85, 102
[{"id": 1, "context": "InGame/CivilopediaScreen", "failure": {"api": "Control.SetText", "source": "@mods/(2) Vox Populi/Core Files/Overrides/CivilopediaScreen.lua", "line": 2310, "diagnostic": "UNKNOWN rich-text token [TAB]"}, "diagnostics": ["UNKNOWN rich-text token [TAB]", "@mods/(2) Vox Populi/Core Files/Overrides/CivilopediaScreen.lua: UNKNOWN rich-text token [TAB]"], "deferred": null}, {"id": 46, "context": "InGame/DeclareWarPopup", "failure": null, "diagnostics": ["UNKNOWN MEASURE-C4C-INLINE: mixed-token wrapping/truncation", "UNKNOWN inline icon/font data ICON_RES_ALUMINNUM"], "deferred": null}, {"id": 73, "context": "InGame/MilitaryOverview", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "UNKNOWN rich-text token [LINK=CONCEPT_MOVEMENT]"}, "diagnostics": ["UNKNOWN rich-text token [LINK=CONCEPT_MOVEMENT]"], "deferred": null}, {"id": 85, "context": "InGame/ReligionOverview", "failure": null, "diagnostics": ["UNKNOWN MEASURE-C4C-INLINE: mixed-token wrapping/truncation"], "deferred": null}, {"id": 102, "context": "InGame/LeagueSplash", "failure": null, "diagnostics": ["UNKNOWN MEASURE-C4C-INLINE: mixed-token wrapping/truncation"], "deferred": null}]

CL-C4G-WORLD-C6: 2, 3, 6, 7, 14, 120
[{"id": 2, "context": "InGame/YieldIconManager", "failure": null, "diagnostics": ["CL-C4G-WORLD-C6: native coordinate delivery unavailable; radius outside mode 8 unspecified"], "deferred": null}, {"id": 3, "context": "InGame/PlotHelpManager", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "UNKNOWN C6 mouse-over coordinate provider"}, "diagnostics": ["UNKNOWN C6 mouse-over coordinate provider"], "deferred": null}, {"id": 6, "context": "InGame/UnitFlagManager", "failure": {"api": "InStrategicView", "source": "@mods/(3a) VP - EUI Compatibility Files/LUA/UnitFlagManager.lua", "line": 100, "diagnostic": "CL-C4G-WORLD-C6: loaded renderer is unwired; native absent-view branch is not applicable"}, "diagnostics": ["CL-C4G-WORLD-C6: loaded renderer is unwired; native absent-view branch is not applicable", "@mods/(3a) VP - EUI Compatibility Files/LUA/UnitFlagManager.lua: CL-C4G-WORLD-C6: loaded renderer is unwired; native absent-view branch is not applicable"], "deferred": null}, {"id": 7, "context": "InGame/CityBannerManager", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "UNKNOWN C6-MAP-WORLD provider; loaded map is not no-map"}, "diagnostics": ["UNKNOWN C6-MAP-WORLD provider; loaded map is not no-map"], "deferred": null}, {"id": 14, "context": "InGame/WorldView/MiniMapPanel", "failure": {"api": "InStrategicView", "source": "@mods/(1) Community Patch/Core Files/Overrides/MiniMapPanel.lua", "line": 311, "diagnostic": "CL-C4G-WORLD-C6: loaded renderer is unwired; native absent-view branch is not applicable"}, "diagnostics": ["CL-C4G-WORLD-C6: loaded renderer is unwired; native absent-view branch is not applicable", "@mods/(1) Community Patch/Core Files/Overrides/MiniMapPanel.lua: CL-C4G-WORLD-C6: loaded renderer is unwired; native absent-view branch is not applicable"], "deferred": null}, {"id": 120, "context": "InGame/DebugMenu/Terrain_Panel", "failure": {"api": "Water_SetFlowParameters", "source": "@game/Assets/UI/InGame/TerrainPanel.lua", "line": 30, "diagnostic": "CL-C4G-WORLD-C6: water resource presence unavailable"}, "diagnostics": ["CL-C4G-WORLD-C6: water resource presence unavailable", "@game/Assets/UI/InGame/TerrainPanel.lua: CL-C4G-WORLD-C6: water resource presence unavailable"], "deferred": null}]

SESSION-REMOTE-WAIT: 15
[{"id": 15, "context": "InGame/WorldView/ActionInfoPanel", "failure": {"api": "UI.WaitingForRemotePlayers", "source": "@mods/(1) Community Patch/Core Files/Overrides/ActionInfoPanel.lua", "line": 427, "diagnostic": "UNKNOWN SESSION-REMOTE-WAIT producer"}, "diagnostics": ["UNKNOWN SESSION-REMOTE-WAIT producer", "@mods/(1) Community Patch/Core Files/Overrides/ActionInfoPanel.lua: UNKNOWN SESSION-REMOTE-WAIT producer"], "deferred": null}]

CL-C4G-GAMECORE-SURFACE: 16, 30
[{"id": 16, "context": "InGame/WorldView/ActionInfoPanel/NotificationPanel", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement"}, "diagnostics": ["CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement"], "deferred": null}, {"id": 30, "context": "InGame/WorldView/DiploCorner", "failure": {"api": "GameEvents.PlayerDoTurn.Add", "source": "@mods/(3a) VP - EUI Compatibility Files/LUA/DiploCorner.lua", "line": 523, "diagnostic": "CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement"}, "diagnostics": ["CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement", "@mods/(3a) VP - EUI Compatibility Files/LUA/DiploCorner.lua: CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement"], "deferred": null}]

CL-C4G-UI-SELECTION: 19, 37
[{"id": 19, "context": "InGame/WorldView/UnitPanel", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "CL-C4G-UI-SELECTION: owner art override bridge missing; unit=83 owner=0"}, "diagnostics": ["CL-C4G-UI-SELECTION: owner art override bridge missing; unit=83 owner=0"], "deferred": null}, {"id": 37, "context": "InGame/TechTree", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "CL-C4G-UI-SELECTION: owner art override bridge missing; unit=0 owner=0"}, "diagnostics": ["CL-C4G-UI-SELECTION: owner art override bridge missing; unit=0 owner=0"], "deferred": null}]

MEASURE-C4G-RECEIVER: 20, 49
[{"id": 20, "context": "InGame/WorldView/MPList", "failure": {"api": "Lua chunk", "source": "mods/(1) Community Patch/Core Files/Overrides/MPList.lua", "line": 371, "diagnostic": ".../(1) Community Patch/Core Files/Overrides/MPList.lua:371: attempt to call method 'RegisterCallback' (a nil value)"}, "diagnostics": ["P1 control semantics absent; structural handle only", "@mods/(1) Community Patch/Core Files/Overrides/MPList.lua: .../(1) Community Patch/Core Files/Overrides/MPList.lua:371: attempt to call method 'RegisterCallback' (a nil value)"], "deferred": null}, {"id": 49, "context": "InGame/NotificationLogPopup", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "...mmunity Patch/Kit/UI/Control/CPK.UI.Control.Kind.lua:55: attempt to index local 'meta' (a boolean value)"}, "diagnostics": ["...mmunity Patch/Kit/UI/Control/CPK.UI.Control.Kind.lua:55: attempt to index local 'meta' (a boolean value)"], "deferred": null}]

CL-C4G-LOCALIZATION: 28, 67, 71, 77, 78, 103
[{"id": 28, "context": "InGame/WorldView/InfoCorner/TechPanel", "failure": {"api": "Locale.Lookup", "source": "@mods/(1) Community Patch/Core Files/Overrides/Includes/InfoTooltipInclude.lua", "line": 807, "diagnostic": "UNKNOWN localization mode textkey"}, "diagnostics": ["UNKNOWN localization mode textkey", "@mods/(1) Community Patch/Core Files/Overrides/TechPanel.lua: UNKNOWN localization mode textkey"], "deferred": null}, {"id": 67, "context": "InGame/EconomicOverview/EconomicGeneralInfo", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,##0.00"}, "diagnostics": ["CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,##0.00"], "deferred": null}, {"id": 71, "context": "InGame/DiploOverview/RelationsPanel", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "UNKNOWN localization mode textkey"}, "diagnostics": ["UNKNOWN MEASURE-C4C-INLINE: mixed-token wrapping/truncation", "missing positional argument 2", "UNKNOWN localization mode textkey", "asset absent from eligible mounts: CivSymbolsColor32_DLC_04.dds"], "deferred": null}, {"id": 77, "context": "InGame/EndGameMenu/EndGameDemographics", "failure": {"api": "Locale.ToNumber", "source": "@mods/(2) Vox Populi/Core Files/Overrides/Demographics.lua", "line": 131, "diagnostic": "CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,###,###,###"}, "diagnostics": ["CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,###,###,###", "@mods/(2) Vox Populi/Core Files/Overrides/Demographics.lua: CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,###,###,###"], "deferred": null}, {"id": 78, "context": "InGame/Demographics", "failure": {"api": "Locale.ToNumber", "source": "@mods/(2) Vox Populi/Core Files/Overrides/Demographics.lua", "line": 131, "diagnostic": "CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,###,###,###"}, "diagnostics": ["CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,###,###,###", "@mods/(2) Vox Populi/Core Files/Overrides/Demographics.lua: CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,###,###,###"], "deferred": null}, {"id": 103, "context": "InGame/TopPanel", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,##0"}, "diagnostics": ["CL-C4G-LOCALIZATION: qualified installed localization transform unavailable: ToNumber pattern=#,##0"], "deferred": null}]

MEASURE-C4J-INCLUDE-SECOND-PASS: 35, 44
[{"id": 35, "context": "InGame/WorldView/Tutorial", "failure": {"api": "include", "source": "@game/Assets/UI/InGame/Tutorial.lua", "line": 21, "diagnostic": "include execution failed game/Assets/Tutorial/lua/Tutorial_MainGame.lua"}, "diagnostics": ["MEASURE-C4J-INCLUDE-SECOND-PASS: additional application include index unavailable; ordinary prefix only", "@game/Assets/Tutorial/lua/Tutorial_MainGame.lua: MEASURE-C4J-INCLUDE-SECOND-PASS: additional application include index unavailable; ordinary prefix only", "include execution failed game/Assets/Tutorial/lua/Tutorial_MainGame.lua", "@game/Assets/UI/InGame/Tutorial.lua: include execution failed game/Assets/Tutorial/lua/Tutorial_MainGame.lua"], "deferred": null}, {"id": 44, "context": "InGame/GenericPopup", "failure": {"api": "include", "source": "@game/Assets/UI/InGame/Popups/GenericPopup.lua", "line": 124, "diagnostic": "MEASURE-C4J-INCLUDE-SECOND-PASS: additional application include index unavailable; ordinary prefix only"}, "diagnostics": ["MEASURE-C4J-INCLUDE-SECOND-PASS: additional application include index unavailable; ordinary prefix only", "@game/Assets/UI/InGame/Popups/GenericPopup.lua: MEASURE-C4J-INCLUDE-SECOND-PASS: additional application include index unavailable; ordinary prefix only"], "deferred": null}]

C4i-DEFERRED-CONTEXTS: 76, 110
[{"id": 76, "context": "InGame/EndGameMenu/EndGameReplay", "failure": null, "diagnostics": [], "deferred": "XML DeferLoad; no source-owned show request reached"}, {"id": 110, "context": "InGame/GameMenu/TouchControlsMenu", "failure": null, "diagnostics": [], "deferred": "XML DeferLoad; no source-owned show request reached"}]

CL6-LOCALIZATION-FLOAT: 95
[{"id": 95, "context": "InGame/CultureOverview", "failure": {"api": "Lua chunk", "source": "mods/(2) Vox Populi/Core Files/Overrides/CultureOverview.lua", "line": 845, "diagnostic": "... Vox Populi/Core Files/Overrides/CultureOverview.lua:845: CL6-LOCALIZATION-FLOAT: City.GetYieldRateTooltip(6) terminates this CL6 bundle at PushArgument(float); C4i c4i-vfs exit 78 retained"}, "diagnostics": ["@mods/(2) Vox Populi/Core Files/Overrides/CultureOverview.lua: ... Vox Populi/Core Files/Overrides/CultureOverview.lua:845: CL6-LOCALIZATION-FLOAT: City.GetYieldRateTooltip(6) terminates this CL6 bund"], "deferred": null}]

CL-C4G-PREGAME: 104
[{"id": 104, "context": "InGame/GameMenu", "failure": {"api": "PreGame.IsVictory", "source": "@game/Assets/UI/InGame/Menus/GameMenu.lua", "line": 364, "diagnostic": "CL-C4G-PREGAME: shared loaded PreGame interface unavailable: IsVictory"}, "diagnostics": ["UNKNOWN localization mode  upper", "CL-C4G-PREGAME: shared loaded PreGame interface unavailable: IsVictory", "@game/Assets/UI/InGame/Menus/GameMenu.lua: CL-C4G-PREGAME: shared loaded PreGame interface unavailable: IsVictory"], "deferred": null}]

CL6-02 / MEASURE-C4J-ART-MODE: 118
[{"id": 118, "context": "InGame/DebugMenu/DebugMode_Panel", "failure": {"api": "ArtInfo.unavailable", "source": "@game/Assets/UI/InGame/DebugMode.lua", "line": 197, "diagnostic": "CL-C4G-ART-DATA: ordered native art registry unavailable"}, "diagnostics": ["CL-C4G-ART-DATA: ordered native art registry unavailable", "@game/Assets/UI/InGame/DebugMode.lua: CL-C4G-ART-DATA: ordered native art registry unavailable"], "deferred": null}]

T129 changed/additional failure causes (full separate 125-row ledger retained):
{"C4i-OTHER-OBSERVED": [{"id": 15, "context": "InGame/WorldView/ActionInfoPanel", "failure": null, "diagnostics": ["UNKNOWN MEASURE-C2B-SCROLL: visible ScrollAnim pixels/phase"], "t128_complete": false}], "CL-C4G-GAMECORE-SURFACE": [{"id": 16, "context": "InGame/WorldView/ActionInfoPanel/NotificationPanel", "failure": {"api": "Lua.callback", "source": null, "line": null, "diagnostic": "CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement"}, "diagnostics": ["CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement", "... - EUI Compatibility Files/LUA/NotificationPanel.lua:354: attempt to perform arithmetic on upvalue 'g_maxTotalStackHeight' (a nil value)", "MEASURE-C4G-MOTION: unsupported animation cycle OneBounce"], "t128_complete": false}]}

Additional packed-source boundary:
{"artifact": {"path": "C:\\Dev\\_Personal\\_Mods\\civ5-c4i\\client\\out\\c4i-dlc04-inspection.json", "bytes": 2989, "sha256": "f21cbbad4132a2d5ed7c7c01bcef87d7ec54a4874fbe613ed758b29973dc292e"}, "observation": {"context_id": 71, "context": "InGame/DiploOverview/RelationsPanel", "request": "CivSymbolsColor32_DLC_04.dds", "candidate": "game/Resource/DX9/DenmarkTextures.fpk::civsymbolscolor32_dlc_04.dds", "bytes": 8640, "sha256": "1036c83e154a74ff549b483aa6a7ad1aaf9d7c9b37d49e2a53879b1643f22a90", "status": "NOT RUN: candidate is present; eligible PAK registration/override and selected physical source are not qualified", "proposal": "C4i-DLC04-PAK-MOUNT / MEASURE-C4J-PACKED-PATH"}}
MEASURE-C2D-TOOLTIP: duplicate/multiple-root tooltip declarations remain unqualified. C4i-IGE-CALLBACK: a nonfunction Add argument follows earlier failed includes; no replacement callback is fabricated.
The two absent VPUI_loader.lua diagnostics retain the constructed contexts/environments under C4-PROFILE-06; they are not failed context creation.

Addin root and descendant failures:
{"id": 128, "request": "GlobalCityBombardRange", "completed": 0, "observed_failure_count": 2, "root_or_descendant_failures": ["CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement"]}
{"id": 139, "request": "CameraView", "completed": 0, "observed_failure_count": 2, "root_or_descendant_failures": ["UNKNOWN C6-MAP-WORLD provider; loaded map is not no-map"]}
{"id": 147, "request": "Squads", "completed": 1, "observed_failure_count": 2, "root_or_descendant_failures": ["CL-C4G-DATABASE: save-data provider unavailable"]}
{"id": 149, "request": "YnaemInGame", "completed": 0, "observed_failure_count": 4, "root_or_descendant_failures": ["include execution failed mods/Gedemon's YnAEMP v25/LUA/YnaemDefines.lua", "CL-C4G-MOD-REGISTRY: provider unavailable for Modding.GetInstalledMods (C4-PROTOCOLS-09)"]}
{"id": 151, "request": "InfoAddictInit", "completed": 1, "observed_failure_count": 28, "root_or_descendant_failures": ["include execution failed mods/InfoAddict (v 22)/Lua/InfoAddictLib.lua", "CL-C4G-DATABASE: save-data provider unavailable"]}
{"id": 152, "request": "IGE_Loader", "completed": 1, "observed_failure_count": 7, "root_or_descendant_failures": ["include execution failed mods/Ingame Editor (v 39)/IGE_Controller_Debug.lua", "event Add function", "MEASURE-C4J-INCLUDE-SECOND-PASS: additional application include index unavailable; ordinary prefix only", ".../Ingame Editor (v 39)/BulkUI/IGE_ProductionPopup.lua:39: bad argument #-2 to 'SetSize' (number expected, got nil)"]}

HUD controls WITH VALUES (retained third-frame tree/draw snapshot; defaults are not live core numbers):

t128: within-run STABLE
Independent core date/values: 800 BC; {"culture": 481, "culture_per_turn": 12, "faith": 725, "faith_per_turn": 16, "gold": 62, "gold_per_turn": 14, "happiness": 96, "science_per_turn": 16, "turn": 128, "year": -800}
Stored date controls: [{"id": "CurrentDate", "type": "TextButton", "text": null, "value": 0, "visible": true, "hidden": false, "physical_rect": [3834, 12, 0, 0]}, {"id": "CurrentTurn", "type": "TextButton", "text": null, "value": 0, "visible": true, "hidden": false, "physical_rect": [3834, 12, 0, 0]}]
Visible panel counts: {"TopPanel": 19, "NotificationPanel": 0, "UnitPanel": 0, "MiniMapPanel": 6}
Explicitly unsupported animation branches: []
| Control | Text | Numeric value | Draw result |
|---|---|---:|---|
| MiniMapPanel/ImageBottom | null | 0 | DRAWN |
| MiniMapPanel/StrategicViewButton | null | 0 | DRAWN |
| MiniMapPanel/MapOptionsButton | null | 0 | DRAWN |
| MiniMapPanel/MiniMapGrid | null | 0 | DRAWN |
| MiniMapPanel/MiniMapImage | null | 0 | DRAWN |
| MiniMapPanel/Box#38 | null | 0 | DRAWN |
| ActionInfoPanel/EndTurnButton | null | 0 | DRAWN |
| ActionInfoPanel/EndTurnText | "END TURN" | 0 | DRAWN |
| ActionInfoPanel/Grid#44 | null | 0 | DRAWN |
| InfoCorner/Image#58 | null | 0 | DRAWN |
| InfoCorner/PDButton | null | 0 | DRAWN |
| DiploCorner/CornerAnchor_Espionage | null | 0 | DRAWN |
| DiploCorner/Box#65 | null | 0 | DRAWN |
| DiploCorner/DiploButton | null | 0 | DRAWN |
| DiploCorner/VassalButton | null | 0 | DRAWN |
| DiploCorner/LeagueButton | null | 0 | DRAWN |
| TopPanel/TopPanelBarL | null | 0 | DRAWN |
| TopPanel/Image#73 | null | 0 | DRAWN |
| TopPanel/TopPanelBarR | null | 0 | DRAWN |
| TopPanel/Image#75 | null | 0 | DRAWN |
| TopPanel/SciencePerTurn | "Science: OFF" | 0 | DRAWN |
| TopPanel/CultureString | "Policies: OFF" | 0 | DRAWN |
| TopPanel/FaithString | "" | 0 | DRAWN |
| TopPanel/GoldPerTurn | "000 (+000)" | 0 | DRAWN |
| TopPanel/HappinessString | "Happiness: OFF" | 0 | DRAWN |
| TopPanel/GoldenAgeString | "[ICON_GOLDEN_AGE]" | 0 | DRAWN |
| TopPanel/UnitSupplyString | "000 (+000)" | 0 | DRAWN |
| TopPanel/Label#105 | " " | 0 | DRAWN |
| TopPanel/MenuButton | null | 0 | DRAWN |
| TopPanel/CivilopediaButton | null | 0 | DRAWN |
| TopPanel/CurrentTime | "06:22" | 0 | DRAWN |
| TopPanel/InternationalTradeRoutes | "" | 0 | DRAWN |
| TopPanel/LuxuryResources | "[ICON_TRADE]" | 0 | DRAWN |
| TopPanel/TourismString | "" | 0 | DRAWN |
| TopPanel/InstantYieldsIcon | "[ICON_CAPITAL]" | 0 | DRAWN |
| Window/MainButton | "TXT_KEY_IGE_IGE" | 0 | DRAWN |

Frames and 1917x1060 previews:
{"source": {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-final2\\m2-frame-1.png", "bytes": 32516988, "sha256": "ee1a55c6a37c397f425f6966189ef9e353b39606799c3e8078764f1da8671e14"}, "preview": {"path": "D:\\civ5-c4i-20261012\\previews\\t128-1-1917x1060.png", "bytes": 108706, "sha256": "e1c743192b19cf876eb8eb11e6e7a9f20e351792b8aecb8357da8d0fb4f3a654"}, "qpc_seconds": 14033.6156424}
{"source": {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-final2\\m2-frame-2.png", "bytes": 32516988, "sha256": "ee1a55c6a37c397f425f6966189ef9e353b39606799c3e8078764f1da8671e14"}, "preview": {"path": "D:\\civ5-c4i-20261012\\previews\\t128-2-1917x1060.png", "bytes": 108706, "sha256": "e1c743192b19cf876eb8eb11e6e7a9f20e351792b8aecb8357da8d0fb4f3a654"}, "qpc_seconds": 14091.0661271}
{"source": {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-final2\\m2-frame-3.png", "bytes": 32516988, "sha256": "ee1a55c6a37c397f425f6966189ef9e353b39606799c3e8078764f1da8671e14"}, "preview": {"path": "D:\\civ5-c4i-20261012\\previews\\t128-3-1917x1060.png", "bytes": 108706, "sha256": "e1c743192b19cf876eb8eb11e6e7a9f20e351792b8aecb8357da8d0fb4f3a654"}, "qpc_seconds": 14145.9267127}

t129: within-run DIFFERENT
Independent core date/values: 775 BC; {"culture": 590, "culture_per_turn": 12, "faith": 741, "faith_per_turn": 16, "gold": 76, "gold_per_turn": 14, "happiness": 96, "science_per_turn": 16, "turn": 129, "year": -775}
Stored date controls: [{"id": "CurrentDate", "type": "TextButton", "text": null, "value": 0, "visible": true, "hidden": false, "physical_rect": [3834, 12, 0, 0]}, {"id": "CurrentTurn", "type": "TextButton", "text": null, "value": 0, "visible": true, "hidden": false, "physical_rect": [3834, 12, 0, 0]}]
Visible panel counts: {"TopPanel": 19, "NotificationPanel": 16, "UnitPanel": 0, "MiniMapPanel": 6}
Explicitly unsupported animation branches: [{"instance": "InGame/WorldView/ActionInfoPanel/NotificationPanel", "id": "FingerRoot", "type": "AlphaAnim", "animation": {"alpha": 0.6036825776100159, "pause": 0, "phase": "explicit state; supplied driver delta", "progress": 0.6036825776100159, "ready": true, "reverse": false, "stopped": false}, "render_observation": {"branch_opacity": 0.6036825776100159, "draw_error": {"branch": "MEASURE-C4G-MOTION: unsupported animation cycle OneBounce"}, "draw_status": {"branch": "NOT RUN: unsupported animation"}, "incoming_clip": [0, 652, 1917, 80]}}, {"instance": "InGame/WorldView/ActionInfoPanel/NotificationPanel", "id": "FingerRoot", "type": "AlphaAnim", "animation": {"alpha": 0.6036825776100159, "pause": 0, "phase": "explicit state; supplied driver delta", "progress": 0.6036825776100159, "ready": true, "reverse": false, "stopped": false}, "render_observation": {"branch_opacity": 0.6036825776100159, "draw_error": {"branch": "MEASURE-C4G-MOTION: unsupported animation cycle OneBounce"}, "draw_status": {"branch": "NOT RUN: unsupported animation"}, "incoming_clip": [0, 652, 1917, 80]}}, {"instance": "InGame/WorldView/ActionInfoPanel/NotificationPanel", "id": "FingerRoot", "type": "AlphaAnim", "animation": {"alpha": 0.6036825776100159, "pause": 0, "phase": "explicit state; supplied driver delta", "progress": 0.6036825776100159, "ready": true, "reverse": false, "stopped": false}, "render_observation": {"branch_opacity": 0.6036825776100159, "draw_error": {"branch": "MEASURE-C4G-MOTION: unsupported animation cycle OneBounce"}, "draw_status": {"branch": "NOT RUN: unsupported animation"}, "incoming_clip": [0, 652, 1917, 80]}}]
| Control | Text | Numeric value | Draw result |
|---|---|---:|---|
| MiniMapPanel/ImageBottom | null | 0 | DRAWN |
| MiniMapPanel/StrategicViewButton | null | 0 | DRAWN |
| MiniMapPanel/MapOptionsButton | null | 0 | DRAWN |
| MiniMapPanel/MiniMapGrid | null | 0 | DRAWN |
| MiniMapPanel/MiniMapImage | null | 0 | DRAWN |
| MiniMapPanel/Box#38 | null | 0 | DRAWN |
| ActionInfoPanel/EndTurnButton | null | 0 | DRAWN |
| ActionInfoPanel/Grid#43 | null | 0 | DRAWN |
| ActionInfoPanel/ScrollAnim#44 | null | 0 | FAILED |
| ActionInfoPanel/EndTurnText | "CHOOSE PRODUCTION" | 0 | DRAWN |
| ActionInfoPanel/Grid#47 | null | 0 | DRAWN |
| NotificationPanel/Production | null | 0 | DRAWN |
| NotificationPanel/Image#52 | null | 0 | DRAWN |
| NotificationPanel/AlphaAnim#53 | null | 0 | DRAWN |
| NotificationPanel/ProductionCount | "" | 0 | DRAWN |
| NotificationPanel/Button | null | 0 | DRAWN |
| NotificationPanel/Image#61 | null | 0 | DRAWN |
| NotificationPanel/WonderConstructedAlphaAnim | null | 0 | DRAWN |
| NotificationPanel/Button | null | 0 | DRAWN |
| NotificationPanel/Image#66 | null | 0 | DRAWN |
| NotificationPanel/AlphaAnim#67 | null | 0 | DRAWN |
| NotificationPanel/FlipAnim#68 | null | 0 | DRAWN |
| NotificationPanel/Button | null | 0 | DRAWN |
| NotificationPanel/Image#72 | null | 0 | DRAWN |
| NotificationPanel/WonderConstructedAlphaAnim | null | 0 | DRAWN |
| NotificationPanel/WonderSmallCivFrame | null | 0 | DRAWN |
| NotificationPanel/CivIconBG | null | 0 | DRAWN |
| InfoCorner/Image#84 | null | 0 | DRAWN |
| InfoCorner/PDButton | null | 0 | DRAWN |
| DiploCorner/CornerAnchor_Espionage | null | 0 | DRAWN |
| DiploCorner/Box#91 | null | 0 | DRAWN |
| DiploCorner/DiploButton | null | 0 | DRAWN |
| DiploCorner/VassalButton | null | 0 | DRAWN |
| DiploCorner/LeagueButton | null | 0 | DRAWN |
| TopPanel/TopPanelBarL | null | 0 | DRAWN |
| TopPanel/Image#99 | null | 0 | DRAWN |
| TopPanel/TopPanelBarR | null | 0 | DRAWN |
| TopPanel/Image#101 | null | 0 | DRAWN |
| TopPanel/SciencePerTurn | "Science: OFF" | 0 | DRAWN |
| TopPanel/CultureString | "Policies: OFF" | 0 | DRAWN |
| TopPanel/FaithString | "" | 0 | DRAWN |
| TopPanel/GoldPerTurn | "000 (+000)" | 0 | DRAWN |
| TopPanel/HappinessString | "Happiness: OFF" | 0 | DRAWN |
| TopPanel/GoldenAgeString | "[ICON_GOLDEN_AGE]" | 0 | DRAWN |
| TopPanel/UnitSupplyString | "000 (+000)" | 0 | DRAWN |
| TopPanel/Label#131 | " " | 0 | DRAWN |
| TopPanel/MenuButton | null | 0 | DRAWN |
| TopPanel/CivilopediaButton | null | 0 | DRAWN |
| TopPanel/CurrentTime | "06:31" | 0 | DRAWN |
| TopPanel/InternationalTradeRoutes | "" | 0 | DRAWN |
| TopPanel/LuxuryResources | "[ICON_TRADE]" | 0 | DRAWN |
| TopPanel/TourismString | "" | 0 | DRAWN |
| TopPanel/InstantYieldsIcon | "[ICON_CAPITAL]" | 0 | DRAWN |
| Window/MainButton | "TXT_KEY_IGE_IGE" | 0 | DRAWN |

Frames and 1917x1060 previews:
{"source": {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-t129-final\\m2-frame-1.png", "bytes": 32516988, "sha256": "37fd5576f794f992d9d85e849df329e1d835d09128858bccad8d83a2c65f962c"}, "preview": {"path": "D:\\civ5-c4i-20261012\\previews\\t129-1-1917x1060.png", "bytes": 145507, "sha256": "0faf67e120e450047fd1d416d24f1dd6b223289c2411a6d36bbf7c769c40a736"}, "qpc_seconds": 14553.2205295}
{"source": {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-t129-final\\m2-frame-2.png", "bytes": 32516988, "sha256": "5184eb55338016a8ae57fd77bb6468f3418d9b5ababa5354694de441e74d6b2b"}, "preview": {"path": "D:\\civ5-c4i-20261012\\previews\\t129-2-1917x1060.png", "bytes": 137557, "sha256": "7ceb47f635fc77f6f51f9c4d567a53222e3f95dc5dd35d6622b7bfe7a9ff845e"}, "qpc_seconds": 14606.8830982}
{"source": {"path": "D:\\civ5-c4i-20261012\\runs\\m2-c4i-t129-final\\m2-frame-3.png", "bytes": 32516988, "sha256": "79defd1bcfc786ed09ded07a5cbb93328fca1d4290af797f89587175dcdaf7e1"}, "preview": {"path": "D:\\civ5-c4i-20261012\\previews\\t129-3-1917x1060.png", "bytes": 137869, "sha256": "9a31551db2057e7eb0b4af18fb08a10c517b41cb6bb64ee176ca1b43d99ce599"}, "qpc_seconds": 14658.5329291}

Notification/unit content and minimap legend remain incomplete; a frame image is not a live map texture. CurrentDate null remains null despite the independent real core date.
Previews: own host/work/astra/20261012-c4i/; three 1917x1060 PNGs per capture. Full frames are 3834x2120.
Build hashes and checks after each successful build:
c4b-c4i-baseline: 039bed2c7613002b6acc7dc773b4700a8228e9ebbd87588964ee4a305053905a; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-c4j: 9176513bb41312847b7392ea97da22f86d4337607a89cf00686fe1a72a783993; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-c4j3: 74790206bcac89a86fb7d890af082df1120b56cacc289672e808fbc1c234c3ea; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-final: 2ae3b723ea32972e835fa25269683a0ad2d8517d74d4103d0a6d53248cd71ad2; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-fixes-provider1: fa5513c74baefaead36507ffe5bd390249e934f5a05d5356385811553c0e2d75; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-fixes-provider2: 09035aad3e74150afe04d201904fc05b0351926c22aa2005edd3faf27b51a639; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-motion: 8bd720e3ac9c35bf9d91f4a09b7a02bc275bdbeae9a60e53e5204225f72274ae; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-provider: 78ccda689233db75a1a0ec238a4603f9c3244e42608a27565b386507186e39a0; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-provider2: 6dbb9aed0e15c1bce3abd0c4f8664697e7cfcaaddedae93718503a05deaaac87; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-provider3: f9a7ba3082c415e4dd6e63f623d5f32759ebb4d346a150790397f42e72814bc9; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-vfs: 41be01c1f74c4d2f952d55ef0aed93dee10c76b9f19384d00566748642eafc2d; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
c4b-c4i-vfs2: d473e5b0d68e653f471b2ef9b8b8bf4e108b56bd9ab61dabc9fa230473059526; self-test PASS; M1 707/707 + 3 matching P2 frames; SV {"PASS": 915, "FAIL": 22, "NOT RUN": 131}
Gates:
{"distinct_observations": 2260, "waits": [], "required": {"free_commit_mb": 6144, "free_c_gb": 10, "free_d_gb": 60}, "nominal_wait_seconds": 0, "admitted_minima": {"free_commit_mb": 12255.0625, "free_c_gb": 92.3, "free_d_gb": 211.1}}
Full gate-log hashes and per-build artifacts are in stand/evidence/c4i-m2.json.
D: usage:
{"root": "D:\\civ5-c4i-20261012", "bytes": 32173511716, "gib": 29.963917765766382, "limit_gib": 40, "policy": "Own large run directories and previews on D: through junctions; no deletion or process termination"}
Role boundary:
14a COMPLIED: did not read host/work/analysis anywhere or .env, and did not open, disassemble or inspect Firaxis DLL/EXE. No original game, x86 engine or Computer Use run; no downloads. Installed game/mods/saves, fixtures, pins, reference bundle and vp-src unchanged. No host implementation, client-bevy or existing client/spec edits; only the explicitly requested report/document exceptions. Game DATA used through own loaders; one exact CL6 r1_lua.dll per process. Local codex/C4i commits only, no push/merge; requested main-worktree C4i/impl-status.md is the sole external write.

Local commits at report generation (no push/merge; external status is refreshed after the final commit):
537867d C4i step 1: measure unchanged C4h client on the CL6 bundle
7d83586 C4i step 2: bind CL6 loaded providers and remeasure M2 lifecycles
ae3b61f C4i step 3: execute qualified C4j DATA paths and retain unsupported HUD boundaries
f32c222 C4i step 4: retain T128 T129 HUD captures values and unmasked stability

Limits: named provider/contract gaps in client/spec/c4i-open-questions.md; inherited SV baseline is 915 PASS / 22 FAIL / 131 NOT RUN. No full native/client compatibility or owner pixel PASS is claimed.
Failed builds and core attempts are retained, not counted as passed runs. Exit 78 is CL6 float localization; the first T129 capture stopped on unqualified OneBounce after one frame.
Runtime environment: {"CIV5_R1_JOURNAL_SUMMARY": "2", "CIV5_R1_JOURNAL_PERSISTENT": "1", "CIV5_R7_PERF": "0"}
{"kind": "IMPLEMENTER and Ponytail self-review, not independent native acceptance", "scope": "Shared callers and source selection, provider boundaries, unchanged expected vectors, full fixed ledger, M1/SV regressions, and retained frame readback", "timing_limit": "Frame intervals include large trace serialization; native cadence and accepted-frame phase are NOT VERIFIED", "visual": {"method": "Visual inspection of retained local preview PNGs; no Computer Use or original client", "inspected": [{"path": "D:\\civ5-c4i-20261012\\previews\\t128-3-1917x1060.png", "bytes": 108706, "sha256": "e1c743192b19cf876eb8eb11e6e7a9f20e351792b8aecb8357da8d0fb4f3a654"}, {"path": "D:\\civ5-c4i-20261012\\previews\\t129-1-1917x1060.png", "bytes": 145507, "sha256": "0faf67e120e450047fd1d416d24f1dd6b223289c2411a6d36bbf7c769c40a736"}, {"path": "D:\\civ5-c4i-20261012\\previews\\t129-2-1917x1060.png", "bytes": 137557, "sha256": "7ceb47f635fc77f6f51f9c4d567a53222e3f95dc5dd35d6622b7bfe7a9ff845e"}, {"path": "D:\\civ5-c4i-20261012\\previews\\t129-3-1917x1060.png", "bytes": 137869, "sha256": "9a31551db2057e7eb0b4af18fb08a10c517b41cb6bb64ee176ca1b43d99ce599"}, {"path": "D:\\civ5-c4i-20261012\\previews\\t128-repeat-3-1917x1060.png", "bytes": 108702, "sha256": "7f2cfcb0e53338da73765308c06c12c58725e6589a15864327ba087cdb6468b9"}], "observations": ["World area and minimap texture are empty; no live minimap legend or unit action content is visible.", "TopPanel initial labels overlap and clip at the upper-left; no readable initialized economy/date row. TXT_KEY_IGE_IGE is displayed literally at the top.", "T128 shows END TURN. T129 shows CHOOSE PRODUCTION and notification circles with clipped/vanishing notification text across the three frames.", "DRAWN indicates submission, not readable geometry or completed initialization."], "owner_pixels": "NOT VERIFIED until the Astra M2 reference"}}
Evidence: {"path": "C:\\Dev\\_Personal\\_Mods\\civ5-c4i\\stand\\evidence\\c4i-m2.json", "bytes": 843854, "sha256": "a7b163504a6cbc0b6394e53c22e05ea48498eb34f5c680cd9ac1e8235ded5d7c"}
Recorded UTC: 2026-10-12T03:52:41.413508+00:00

<!-- /C4i report -->

---

# CL7

**STATUS: PARTIAL — ENGINE vocabulary, localization and regression receipts.**
Local branch `codex/CL7`, base `7d4b6024d1c63313ce9e15b36fb12b45d5e69cea`,
12 October 2026. The private x64 bundle is `host/out/cl7`, under
`D:\civ5-cl7-20261012`. The original executable, installed inputs, frozen CL6
bundle and concurrent client worktrees were not changed or opened for execution.

The frozen CL6 ledger is complete: **82/82 PASS**. Its repaired reader requires
both the unique outer summary row and the matching per-case native receipt to
pass with exit zero. Fifty-nine retained results were verified without rerun;
the remaining 23 CL5 scenarios ran sequentially on the frozen CL6 bundle in
4,489 seconds. Fable's three successful CL5 rows had no parent report hash due
to the reader defect; CL7 seals and rechecks their summary/worker hashes and
verifies the available historical binary/save hashes. It does not invent a
missing historical receipt. See [ledger evidence](../stand/evidence/cl6-ledger-completion.json).

CL7 adds 28 `player_v1` command names for native trade routes, great-person
missions, purchases, religion, citizens, capture decisions, city-states and
espionage. Existing `build` handles the five great-person improvements.
Validation and execution use the open DLL's real predicates and net-message
handlers. `civ5core_player_state` exposes owned action state for before/after
checks; `civ5core_localize` exposes the same loaded formatter with typed numeric
and text arguments. All 43 pre-existing core exports remain present.

The final-bundle localization qualification passes **338 real calls**, covering
the 13 number patterns, 53 plural transforms and two gender transforms reached
by the hashed 435-source owner UI audit, both forms of the eight multi-form
database strings, and exact int64 endpoints. Unsupported/dynamic forms remain
named; this is loaded `en_US` coverage, not rendered-HUD or original-client
conformance.

Vocabulary qualification is **38/40 groups PASS**: 30 complete scenarios,
each with legal/refused native actions and exact standalone replay. Forty
refusals also preserve all seven historical gameplay snapshot sections.
Nineteen passing scenarios were retained after a probe-only correction on the
same four binary hashes; the pre-edit five-source archive and both parent/worker
receipts are reverified. The original unsuccessful receipt is preserved.

The remaining limits are explicit:

- **CL7-17:** no separate culture-bomb unit ability is offered; the loaded unit
  database has zero positive culture-bomb radii. Citadel construction passes.
- **CL7-26:** the copied owner game has `NO_CITY_RAZING=1`; native raze refuses.
- **CL7-40:** dynamic localization and other locale/value combinations remain
  unqualified; the 435-source grammar audit is not rendered-UI conformance.
- **CL7-41:** free/faith great-person chooser counters are zero in the measured
  owner state; those separate pending-choice messages are not implemented.
- **CL7-42:** external Steam bullied-gold statistics remain unavailable. Get/Set
  return false, Get does not assign an output, and Set persists nothing. Native
  tribute and matching failure journals pass independently.
- **CL7-43:** with only a refusal, core leaves `commands.jsonl` absent while
  standalone creates an empty file. Gameplay snapshots match; journal presence
  differs. The unreachable-case probes add a real `production_pop` control after
  refusal and retain NOT RUN for the missing action. The comparator is unchanged.
- **CL7-44:** missing private regression inputs caused pre-load harness failures.
  Their original attempts remain FAIL; native cases without a later execution
  remain unqualified/NOT RUN, despite the repaired input preparation.

The final one-slot matrix is **77 PASS / 33 FAIL / 13 NOT RUN of 123**.
Its 82 historical rows have 38 PASS, 33 preparation FAIL and 11 NOT RUN;
the 41 new rows have 39 PASS and the two measured unreachable actions NOT RUN.
All 26 CL5 cases pass, as do the canonical ten-turn/save/reload sequence,
interactive wait/cancel checks, CL2/CL3/CL4, all six CL6 providers, the new
readback guards and localization qualification. Same-bundle CL7 qualification
receipts are retained and reverified. Every unadmitted row is named in
[CL7 evidence](../stand/evidence/cl7-vocabulary.json).

Initial admission reserves an attempt and a possible deadline retry. No real
90000 ms deadline occurred. The separate one-millisecond guard passed and
recorded native free commit and CPU utilization over its stated interval.
Production limits and historical comparisons are unchanged; no process was
killed to enforce the budget.

The first CL4-a attempt failed before native loading because its private
`ui-inventory.json` was missing. The exact frozen copy and twelve referenced
source/copy hashes were verified. CL4-b passed, and a fresh independent CL4-a
repeat passed in 299.5 seconds after the main queue released the native slot.
The original failed attempt and original ledger are preserved, with a separate
corrected ledger; CL4-b was never substituted for the CL4-a repetition.

The initial R12 unit rows also exposed a missing private `r12/inputs` set,
before any core was loaded. Thirty-three failed attempts are retained. Four
byte-identical save/database copies were provisioned and verified. The final
driver now checks CL4 and R12 inputs before scheduling a single native row;
that new preflight passes on the current inputs, but was added after this
queue started and does not retroactively qualify those failed attempts.
`unit-build_villa`, trade counter and trade gold pass after provisioning. The
33 earlier R12 native repetitions are NOT RUN within the remaining budget;
their harness rows remain FAIL, explicitly separated from engine execution.

The inspected Python checks pass **43 tests**. Another **236 named tests** with
cleanup/termination lifecycles are NOT RUN; no unsafe runner was executed.

Resource admission requires 6,144 MiB free commit before each compiler/core/
host load and 8,192 MiB before the 43-civ DLL link, with C: at least 10 GiB and
D: at least 60 GiB free. Private D: usage stays below 60 GiB; waits and exact
binary hashes, including `r1_lua.dll`, are retained in the final evidence.
No VP patch was added. Both default and R12 patch-application checks pass.
Inherited tests that delete directories or terminate processes are NOT RUN.

This is a combined implementation/Ponytail self-review, not an independent
review. Client rendering, dynamic localization, and unavailable pending-choice
domains require separate qualification; accepted tuples alone do not establish
full gameplay compatibility.

---
# C4h

**STATUS: PARTIAL — IMPLEMENTER 14a, `codex/C4h`.** The 125/125 clean-context target is not achieved. All ten native areas were addressed, with separate area commits, before the first fresh M2 generation. The complete 1,458-entry / 63-area C4g manifest remains the registration and diagnosis envelope; missing providers and UNKNOWN domains are explicit failures, never successful empty replacements.

| Measured run | Fixed clean lifecycles / 125 | Fixed contexts attempted | Addins executed / 22 | Addin top-level completed |
|---|---:|---:|---:|---:|
| Unedited main on CL5 | 76 | 124 | 0 | 0 |
| Final T128 | 30 | 124 | 22 | 11 |
| Fresh T128 repeat | 30 | 124 | 22 | 11 |
| T129 resume | 30 | 124 | 22 | 11 |

The historical C4f CL4 ledger and its CL5 remeasurement each report 77/125 attempted-context lifecycles. That denominator includes conditional `CivilopediaScreen/VPUI_common` and omits the unattempted fixed `EspionageOverview/EmptyPopup`. C4h also reports the fixed manifest IDs 0–124, without changing the target. The lower fresh count exposes missing loaded providers previously hidden by cold-menu behavior; it is not a successful HUD regression fix.

Execution: all three final M2 processes loaded and closed the exact CL5 bundle, used its single `r1_lua.dll`, and left the owner save copy unchanged. Framework registration, top-level/include execution, init, native-event callback, update, shutdown and teardown are recorded separately. All 22 addin roots have actual source/hash execution records. Native notifications reach the T129 cache (IDs 321–324), but the failed NotificationPanel has no visible content or executed notification callback. Independent core values are T128 gold 62 (+14), culture 481, faith 725, science 16, year -800; T129 gold 76 (+14), culture 590, faith 741, science 16, year -775. These are not substituted into the broken TopPanel.

Five actual Lua adapters submitted the exact CL5 legal tuples for unit cycling, research, production, notification activation and dismissal on a disposable T129 copy. Policy is NOT RUN: no legal candidate. The interactive continuation required its recorded canonical Library choice on that separate command copy. The static T129 capture uses the synchronous API on the same CL5; its full public observation and legal envelope exactly equal the independently measured interactive mandatory pause. Caller Lua remains unavailable during that pause, so live interactive HUD support is not qualified.

Repeatability: all three P2 frames in each M2 run have SHA-256 `cb46666c89b56c6b93ce8d73b165240a9afb4807a45fe46479ac7a69e31f3b3e`. Every repeated T128 RGBA pair has zero changed pixels, without masking. T129 produces the same visibly incomplete image. Both 1917x1060 previews have SHA-256 `def20cb1763e9eee18b4ed4a60bf396212612c7bb228c8f52af665f0b1bff213`; they were visually inspected and show overlapping/clipped top labels, absent unit/notification content and an empty minimap.

Bounded conformance: the final full runner has **1522 PASS / 5 FAIL / 238 NOT RUN of 1765**, across 65 families (unedited baseline 1113/4/648). Expected values remain in Python. Three inherited C4 failures and two strict float32 UV comparisons remain; no fixture, pin or tolerance was changed. SV preserves **915/22/131 of 1068**. Its read-only state check passes, and all three diagnostic-camera frames have SHA-256 `508d325e41acc0e758b49a76c397950809c40e2f60eb82bae64fe3709f3500b3`. All six successful implementation builds retained M1 **707/707**, self-test PASS and three P2 frames `8f206612…`.

Coverage and remaining limits: PreGame acquisition, client GameEvents hooks, localization/date, native world/minimap/ArtInfo, SaveData, session and other providers remain under the existing 18 CL-C4G-* dependencies. The actual CL5 `Game.GetTurnString()` audit exited 78 at the `number #` transform; captures retain a named error boundary for that exact core/gamecore pair, with no replacement date. Source order still has 24 collisions and 47 missing declared imports. Registered names, stable frames, tuple acceptance and supplied-state vectors do not prove complete native UI behavior. **Owner M2 pixels are NOT VERIFIED until the Astra reference.**

Build: `client.exe` SHA-256 `579c9f606c2a686dacdbbb3f65398830da9ecd883d2aaeac9b7007245b77ca6e`; CL5 core `1d3fc87d…`, gamecore `ef361f12…`, Lua `a97cb9f7…`. All full bundle hashes and the matching import-library hash are retained in evidence and were rechecked against the final bundle. D: usage is 10.974 GiB of the 40 GiB cap. Two SV shader-gate waits of 60 seconds occurred at 5762.5 and 6001.1 MB; compilation waited for admission. Every admitted compiler/linker, runtime shader and core-load gate met the required thresholds; nothing was killed or deleted to free space.

14a COMPLIED: no `host/work/analysis/**`, Firaxis DLL/EXE inspection, original game, x86 engine, Computer Use, `.env`, downloads, protected input changes, host implementation/client-bevy/vp-src edits, push or merge. Local commits only in this worktree; the requested main-worktree `host/work/pipeline/C4h/impl-status.md` is the sole external write. This is a self-review, not independent review.

Full [evidence](../stand/evidence/c4h-m2.json), [named gaps with source locations](../client/spec/c4h-open-questions.md), and ignored [T128](work/astra/20261011-c4h/t128-1917x1060.png) / [T129](work/astra/20261011-c4h/t129-1917x1060.png) previews accompany the requested implementation status.

---

# CL6

**STATUS: PARTIAL — ENGINE HUD providers; 49/82 native regressions PASS, 33 NOT RUN.**
Local branch `codex/CL6`, launch/base `a3e08e7`, 11 October 2026.
The private x64 bundle is `host/out/cl6`, a junction under
`D:\civ5-cl6-20261011`. The concurrent C4h bundle and all other worktrees
were not modified by this task. No original game executable was opened, inspected or run.
This is engine qualification; client HUD rendering and original-client
conformance are NOT RUN.

The [bounded evidence](../stand/evidence/cl6-hud-providers.json) records the
individual provider receipts, exact binary identities, source/copy hashes,
admission samples, local commits and final regression ledger. A diagnostic
readback of an unavailable provider does not qualify that provider as PASS.

| Deliverable | Measured result |
|---|---|
| 1. CL-C4G-LOCALIZATION | `Game.GetTurnString()` and the owner's unchanged TopPanel date block return `800 BC` at T128 and `775 BC` at T129; turn zero returns `4000 BC`. Integer `number #` is ungrouped. The TopPanel block uses a recording control sink, not a rendered HUD. The audit hashes 435 owner sources and names all 97 text-database transform forms, including static key reach, plurality and gender traits. Other unsupported forms remain CL6-01. |
| 2. CL-C4G-PREGAME / CL4-PREGAME | Loaded ICvPreGame1 readback and 46 root Lua methods; all 64 slots, option enumeration, seeds and session/timer reads agree at T128/T129. Human0 has claim2/status3, displayed nickname `Player1` (raw empty), civ14/leader2/team0. Both initial seeds are 386486090. Multiplayer/hotseat/internet are false, timer kind1/length0, optional ICvPreGame2 present with pitboss0. Found zero returns one Lua result; a missing option returns none. Slots -1/64 are refused. This closes the specified loaded-read slice, not the broader menu/setter surface. |
| 3. CL-C4G-UNIT-COMBAT-INFOS / CL-C4G-ART-DATA | All 27 combat classes and localized descriptions preserve actual native provider index/order. Lua and JSON agree. ArtInfo remains unavailable: the five real ArtDefine tables contain 274/406/367/178/667 rows, independently checked against the loaded database. Their SQL rowids are diagnostic provenance, never a substitute for the six native renderer registries or their key/order contract (CL6-02). |
| 4. CL-C4G-MOD-REGISTRY | Exact supplied engine registry order and versions are retained: VP17, InfoAddict22, CommunityPatch151. Nine owner descriptors, 47 entry points in descriptor order and 264 imported-Lua candidate buckets are recorded. The persisted cache has nine enabled mods and zero activated rows. All-nine loaded UI activation order and include winners are unavailable/null (CL6-03), not inferred from descriptor order. |
| 5. CL-C4G-UI-SELECTION remainder | Opt-in city-screen transitions call native blocking/timer APIs, preserve UI identity and deliver ordered refresh/transition requests. Repeated state is idempotent; an explicit copied-session native block refuses without changes. Popup count2 increments the native timer by2 and returns to0. Existing CL4 delayed-death filtering yields nil head/raw Unit1002 and refuses reselection; notification321 emits native removal and refuses repeat; 2,867 dirty callbacks reconstruct the final bits exactly. |
| 6. CL5-01 | Two actual native introductions from previously unmet players1/5 arrive in update1, are copied and answered separately, and complete T128→T129. Answer99 is refused before legal answers. Eight state boundaries and gameplay journals match an actual standalone replay exactly. The queued modal is published after native sequential-player handoff; no Update occurs between its decisions. Other simultaneous state combinations remain CL6-04. |
| 7. Final bundle and handoff | Nine additive exports, private build/probe tooling, README/CONTRACT/HANDOFF and bounded evidence. Final one-slot regressions: CL2/CL3/CL4 PASS; R12 40/47 and CL5 4/30 executed cases PASS, with 33 cases NOT RUN. |

The new ABI consists of `civ5core_lua_install_pregame`, `civ5core_pregame`,
`civ5core_unit_combat_infos`, `civ5core_lua_push_unit_combat_infos`,
`civ5core_art_data`, `civ5core_mod_registry`, `civ5core_lua_install_hud_ui`,
`civ5core_ui_set_city_screen` and `civ5core_hud_ui`.
The [CL6 README](core/README.md#cl6) defines ownership, Lua names and availability;
[CONTRACT](CONTRACT.md#cl6-hud-providers) describes the shared command behavior.
Existing exports and command meanings remain unchanged. New UI behavior is
explicitly installed; do not mix its city/popup transitions with the older
CL4 raw input fields. City/selection/block laboratory mutations affect only
copied sessions and are labelled in the receipts. The game DLL also exports
the probe-only `int Civ5CL6SelectionLab(int blocked)`, guarded by its explicit
environment flag, active human0, T128/T129 and a 0/1 argument.

CL4 already supplies selected identity, delayed-death head filtering, separate
ordered callback queues, notification caching/removal and dirty-bit storage.
CL5 already supplies native notification activation/dismissal commands. CL6
qualifies those existing paths and adds city-screen blocking/transitions and
the popup/timer semaphore adapter. Native registry absence stays distinct from
valid empty/false/zero data. No native art registry, include winner or framework
ready signal is fabricated.

Provider load times are 14.09s (date), 12.04s (PreGame), 11.46s (combat/art),
11.32s (mods), 11.15s (selection) and 10.98s (queued diplomacy). Loaded private
bytes range from 211,394,560 to 214,765,568. Their interactive T128→T129 wall
times are respectively 61.48/49.12/44.35/43.23/44.47/83.90 seconds; wall time
includes returned caller work and is not the native processing deadline.
Each provider commit retains the binary hashes used for that measurement.
The final regression bundle has these SHA-256 identities:

| Binary | SHA-256 |
|---|---|
| civ5host64.exe | `2a8a3038bed29d1cbcd15630be68f2a1a02a7123e10861f3329b53a553c72595` |
| civ5core64.dll | `399c2bb6bdf26107debff9e5003a6b0b567a69de68754d3562685a539684b3c3` |
| CvGameCore_Expansion2.dll | `8879d8937ab33439317ab88de1bec0084356166b3d359b3289fbdf2339832e9b` |
| r1_lua.dll | `a97cb9f7047db619edc27d63360438b8f4dbd44a9930d7c17b3bf3e158ce288b` |

**Final regression ledger: 49 PASS, 0 FAIL, 33 NOT RUN.** Aggregate qualification is incomplete.

| Family | PASS | FAIL | NOT RUN | Qualification |
|---|---:|---:|---:|---|
| CL2 | 1 | 0 | 0 | PASS |
| CL3 | 2 | 0 | 0 | PASS |
| CL4 | 2 | 0 | 0 | PASS |
| R12 | 40 | 0 | 7 | FAIL |
| CL5 | 4 | 0 | 26 | FAIL |

The coordinator requires
`--workers 1`, admits one native task at a time and never terminates a process.
The unchanged 90-second per-turn processing limit remains in force, including
the six-turn `trade-edit-full` case. That case now passes the full T128→T134
core/standalone/reload run in 1857.9 seconds: all 67 boundaries compare exactly,
standalone exits0 in 814.853 seconds, and owner-input hashes remain unchanged.
Canonical CL5 also passes in 1098.8 seconds: engine M3, all ten M4 rounds,
four diplomatic decisions, all 31 standalone state boundaries and exact
same-process reload UI state. Its standalone execution takes 527.049 seconds.
Core-process private bytes at the ten returned M4 boundaries range from
422,477,824 to 501,665,792; this is not a within-turn process peak.
Trade-counter and trade-gold pass in 304.2 and 299.9 seconds. Seven remaining
R12 trade cases and all 26 separate CL5 command cases are NOT RUN: their
admission reserves exceeded the remaining five-hour budget. No native process
was launched for those cases. The four main CL5 runs all pass, including fresh
reload, a measured 95.135-second human pause, and cancellation/reopen.
Missing execution is NOT RUN, not an inherited PASS from the CL5 bundle.

Thirty safe Python checks, two source/contract checks and both x64 C++ registry
parser executables pass. The old registry parser test remains unchanged; the
new test checks ordered versions, UTF-8, valid empty versus unsupplied data and
atomic refusal of malformed replacement. Read-only PE metadata confirms AMD64
PE32+, all 34 inherited named core exports and exactly nine additive exports;
the game DLL preserves all 15 old exports and adds only the guarded probe
export. No DLL is loaded for that inspection. Default and R12 patch-order checks
pass (11/17 and 12/20 source applications). The x86 checks only apply source
patches; no x86 engine executes. No VP patch was added or reordered.
Inherited tests that delete temporary directories or terminate synthetic
processes are NOT RUN; no cleanup-disabling substitute runner was executed.

All compiles and core/host loads use free commit ≥6144 MiB (≥8192 MiB for the
43-civ DLL link), C:≥10 GiB and D:≥60 GiB, with private D: usage <60 GiB.
Build admission uses `--jobs 2`; incremental compiles are sequential. Actual
301 memory and 963 disk samples pass; minimum free commit
is 9148.645 MiB, C: 95.0 GiB and D: 267.6 GiB.
All three game-DLL link samples exceed 8192 MiB. Gate waits: 0.
Final/peak measured private D: usage is 26.753051 GiB (<60 GiB).
Inputs use `CIV5_R1_JOURNAL_SUMMARY=2`, `CIV5_R1_JOURNAL_PERSISTENT=1`,
`CIV5_R7_PERF=0`. Owner sources and copies are hashed before/after: all 480 immutable bundle
files, four owner inputs, seven baseline files and 12 owner-save copies
retain their recorded hashes; the immutable bundle file inventory also matches.

Failed development attempts are retained: a rejected stale response-file link
path, the PreGame optional-interface double release, a descriptor-file attribute
parse correction, an incorrect assumption that selection alone emits a dirty
callback, an extra test DLL reference that failed teardown, and the first
queued-introduction fixture's missed-AI-turn guard. Each has a later measured
correction. Selection-2's PASS-shaped JSON with process exit1 is explicitly
not accepted; selection-3 exits0. No guard or historical test was loosened.
The final bundle stayed fixed during regressions; one later indentation-only
source correction changes no compiled tokens.

Remaining gaps:

* **CL6-01:** only en_US integer/date and existing bounded article/plural forms
  are qualified. Other number patterns, non-article genders, forms beyond1 and
  decimal/int64 transforms remain unsupported; dynamic-key execution is NOT RUN.
* **CL6-02:** native ArtInfo Units/UniqueUnits/UnitMembers/Wonders/Resources/
  Improvements registry order and sparse/dense keys are unavailable in the open
  core. Typed SQL diagnostics do not close this dependency.
* **CL6-03:** the engine has its three save mods, not the loaded nine-mod UI/VFS
  activation registry. Actual UI entry-point order and include winners remain
  unavailable; `VPUI_loader` is absent from the audited imported-Lua candidates.
* **CL6-04:** qualification covers two distinct same-update DEFAULT_ROOT/INTRO
  callbacks only. Other simultaneous states remain unsupported; the shared
  synchronous-callback queue mode is not separately exercised.
* **CL6-05:** owner ICvPreGame2 is present and multiplayer/hotseat/timer-enabled
  modes are absent. Those variants and broader menu/session providers are NOT RUN.

* **CL6-06:** final regression coverage is incomplete: seven R12 trade cases and
  26 CL5 command cases are NOT RUN due to the remaining admission budget.
  The exact names, commands and reasons are in the bounded evidence. No executed
  native regression failed, but R12/CL5 aggregate qualification is FAIL.

# CL5

**STATUS: PARTIAL — ENGINE implementation and bounded interactive qualification.**
Local branch `codex/CL5`, launch/base `f8d29d5d3dbb43daa18f834d4cad036ad518f453`.
Main advanced externally to C4g merge `ce9dc3b` at 11:11:24 UTC; CL5 was not
rebased or merged and its launch contract files remain the qualification inputs.
The qualified bundle is `host/out/cl5-guarded` (private D: junction). This is
open x64 code only. No original game executable was opened, inspected or run.
Client UI, native/Astra visual conformance and unrestricted dialogue coverage
are not established by these engine checks.

The [bounded evidence](../stand/evidence/cl5-interactive-turn.json) records
actual receipts, all command attempts, hashes, refusal invariants and exact
parity proofs. Missing or interrupted qualification is not a PASS.

| Deliverable | Measured result |
|---|---|
| 1. Interactive end turn | PASS for the exercised owner-save dialogues and mandatory choices. A 95.267-second human pause leaves observation and DLL timer unchanged. Invalid answer 99 is refused, then the legal answer resumes the same native stack. Resume without an answer, changed-timeout refusal, pending-save refusal, cancellation and reopen pass. Broader states remain CL5-01. |
| 2. Native command tuples | Additive handlers cover the requested tuples. All 26 legal/refusal groups PASS on the final guarded-core bundle, with actual native effects, refusal invariants and standalone parity. Full wire requests and explicit owner-copy/laboratory scope are recorded individually in the evidence. |
| 3. Reload/UI/timer | Full declared native UI projection and nine semantic state projections plus byte-identical player observation match at H140, both same-process and fresh-process v2 reload. Fresh-process H141 continuation also matches standalone. Timer data is DLL-owned; the owner save disables the timer option. |
| 4. Canonical turn and regressions | Engine M3 prefix reaches H130; M4 completes 10/10 H130→H140 rounds. Four real dialogues occur overall: two during T128 resume and **two during M4**. All 31 command/turn boundaries and 21 UI boundaries match standalone with tolerance 0. CL2, both CL3 and both CL4 integration tasks pass; 46/47 final-core R12 cases pass against byte-identical actual standalone executions. The six-turn `trade-edit-full` remains FAIL at T133->T134 on the unchanged 90-second processing limit. |
| 5. Handoff | ABI/state-machine/readback ownership in [core README](core/README.md#cl5); exact player_v1 tuples in [CONTRACT](CONTRACT.md#cl5-interactive-human-command-boundary); bounded evidence and the CL5 paragraph below HANDOFF's unchanged H1. |

The additive exports are `civ5core_end_turn_interactive`, `civ5core_ui_state`
and `civ5core_turn_timer`. End turn runs on a Windows fiber on the opening OS
thread. Native Update reaches a safe boundary, returns `pending_decision`, and
retains the suspended stack. The caller reads copied speaker/state/text lookup
provenance/legal answers/trade data, submits ordinary player_v1 choices, then
resumes with the original timeout. Time returned to the human is excluded from
the engine deadline and native timer clocks are held. Mandatory human choices
use the same pause/resume route; unit-order blockers remain normal human input.
Close first destroys attached caller Lua and then unwinds the continuation.
The existing scripted callback mode and old command meanings remain available.

The canonical trace activates notification 324, refuses its mandatory dismissal,
selects Rome 1174's `BUILDING_LIBRARY` with `production_push` flags4
(Alt=false, Shift=false, Ctrl=true), then fortifies Warrior1002, Pathfinder1003
and Warrior1758. Request10 is the exact M3 H130 boundary, before request11's
Cumae2655 production choice under M4-P1. The file `H130-ui.json` records the
later request11 state; it must not be substituted for request10's canonical
observation/snapshot. Real speaker/state pairs are 9/12, 16/4, 16/28 and 18/4;
the latter two belong to M4. A real city-event blocker26 at H139 is answered
through `city_event_choice`, including a refused non-owned/nonexistent city.
H140 is saved with its actual remaining state; no H140 gameplay choice is forced.

Standalone replays the identical command/answer trace. Every recorded boundary
compares turn, active player, players, map, synchronized RNG, economy, work,
combat events, city health and player observation. Fourteen canonical gameplay
journals are byte-identical. `calls.jsonl` is diagnostic API-call accounting and
differs between ABI and stdio; `core_requests.jsonl` exists only in-process.
These exclusions are explicit, not journal-tolerance allowances. Producer
identity stays strict: each producer reloads its own v2 checkpoint.

The final R12 proof executes the guarded core for every case and reuses actual
standalone runs only with identical host EXE and all dependency DLL hashes.
Forty-six cases pass after recorded retries; the full trade-edit case does not.
The original reference coordinator exits on its duplicate-output guard when it
reaches the already completed advanced trade-edit task. All 47 actual reference
executions have completed PASS receipts; the refused duplicate is not a run.
Offline proof assembly was rerun after correcting a Path/string reader error;
the original assembly output is retained and no native result was altered.

Final canonical/core+host+same-process-reload time is 1413.373s; standalone replay
is 607.607s. Fresh-process reload/H141 takes 194.011s; the H130 mandatory-pause
checkpoint/save/reload/replay check takes 518.269s. M4 core private bytes
range from 421,371,904 to 507,768,832 at returned boundaries. The machine is
KOLYALISPC, Windows 11 Pro 26200 x64, Ryzen 5 5600X (6 cores / 12 logical),
32 GiB physical RAM. Actual admission samples have minimum free commit
10,885.7MiB and C: free 39.7GiB; mandatory
memory/C: gate waits are zero. All compiles/loads were gated; 43-civ links use
the 8192MiB threshold, other compiles/loads 6144MiB. Full build uses jobs2;
incremental compiles run serially. D: capacity waits are separate and recorded.

The final core link uses build24; the unchanged host uses build21 and the game
DLL uses build20. The final core restores synchronous callback close refusal
after caller Lua has been destroyed; the dedicated real-turn check observes
two refusals and completes T129 after legal answers. Builds22/23 retained stale
linker paths and failed to write the occupied earlier core DLL; that binary
remained unchanged. A subsequent
three-line indentation/trailing-space cleanup in `host.cpp` preserves token
sequence and line count; the exact compiler source and both hashes are retained
in `source-format-only.json` and `compiler-host-21.cpp`. No native logic changed
after final compilation. Final principal SHA-256 values:

| Binary | SHA-256 |
|---|---|
| civ5core64.dll | `1d3fc87d6db3fb8ebf5ff0ba634ee479b3585a377a254cc0903746fa1a5b97a8` |
| civ5host64.exe | `af6494316f0020f0270a01cc82480b3e46c7128efb1d8ebc09d3e1737b4a3326` |
| CvGameCore_Expansion2.dll | `ef361f12884b4310e70119fc029c109d63d0428b10a944f1c270ac69bb973ddf` |
| r1_lua.dll | `a97cb9f7047db619edc27d63360438b8f4dbd44a9930d7c17b3bf3e158ce288b` |

Original and R12 patch-order checks pass (11/17 and 12/20 source checks);
there is no new VP patch. The x86 patch check is source-only, never an engine
execution. All 108 CL3 files match the preserved, accepted R12 integration
byte-for-byte, including its already accepted trade observations. Repeated CL4
runs match 46 snapshot/observation files, four callback streams and seven bridge
readbacks. Historical Python suites finish with 63 host, 113 stand and 5 CL4
checks passing, plus one focused CL5 policy check; 38 skipped checks remain
NOT RUN. The strict applicable-event
capture count is 48, covering the seven added native UI callbacks as well as
the previous 41. Owner-source and copied-input hashes remain unchanged.

**Constraint incident:** an early inherited
`RunnerOnFakeHost.test_timeout_kills_only_its_tree` test terminated its own
synthetic host/child and a synthetic bystander Python process. No engine or
game process was terminated. Initial temporary cleanup also removed empty
test directories; file contents were retained by renaming. This violated the
task's no-kill/no-delete rules. The final retained-files runner disables that
test with an explicit NOT RUN reason and retains directories as well. This is
not presented as full hard-constraint compliance.

D: first exhausted at 10:19:44 UTC, while C: still had 39.7GiB. Failed runs and
partial receipts are retained. Content-preserving NTFS compression recovered
temporary capacity; later compression-mode conversion also consumed capacity,
so neither an external writer nor successful compression of every file is
assumed. Native qualification stopped when writes could no longer succeed.
D: capacity was available again at 11:22:39 UTC; later native attempts use fresh
private directories. Six requested 60-second waits are logged separately from
the larger observed wall-clock gap; memory and C: admission waits are distinct.
An earlier R12 scheduling mistake omitted the private R12 inputs and refused
47 attempts before engine load; copied inputs were then hash-verified before
fresh reruns. Neither preparation failures nor truncated reports count as PASS.

Remaining gaps:

* **CL5-01:** a labelled ancient-Congress laboratory setup emitted two native
  introductions in one Update and hit the existing unsupported exit78.
  Simultaneous dialogue queueing and unimplemented dialogue states remain open.
* **CL5-02:** actual runtime diplomacy lookup keys/typed arguments are captured;
  historical notification provenance is not serialized, and mandatory-message
  provenance is null. No key is reconstructed by guessing text matches.
* **CL5-03:** group/queue input is bounded. Owner LINKED_MOVEMENT=0; the legal
  group case explicitly enables it only in the run's database copy. Arbitrary
  future movement queues, general input modifiers, trade-route establishment,
  free-person/faith choices and border selection are not qualified here.
* **CL5-04:** native H140 state and empty adapter selection reload equally.
  Client camera/selection restoration, focus, panels, popup lifecycle, autosave
  scheduling/retention and actual UI acceptance remain client work.
* **CL5-05:** timer-enabled gameplay and countdown presentation are NOT RUN;
  the measured owner scenario has the DLL timer option disabled.
* **CL5-06:** the final six-turn R12 `trade-edit-full` retry reaches T133 but
  request66 fails on the unchanged 90-second processing deadline during
  T133->T134. All 57 completed boundaries match standalone at tolerance0; this
  is a five-turn prefix, not a full-regression PASS. Earlier T128 deadline
  failures and all fresh-directory retries remain retained. A late long retry
  is NOT RUN when its measured duration exceeds the remaining five-hour budget.
  No earlier core PASS substitutes for final-core execution.

# C7a

**STATUS: DONE for the first ANALYST contract pass under decision14a**, local
branch `codex/C7a`, base `3ec24bcc644c94d83df7c92092d07238511f47c4`.
The implementer C7b receives `client/spec` only. No client or engine
implementation was changed; this is not M4 execution/acceptance.

The [M4 contract](../client/spec/m4-ten-turns-contract.md) binds accepted M3
H130 → H140, deterministic M4-P1 human inputs through original UI/qualified
commands, per-command/per-turn standalone parity, an in-game private v2 save,
same-process and fresh-process reload, and a separately labelled H141
continuation check. The owner-away reference procedure assigns save backups
and restoration to Fable and records the original game's own autosaves.

Inventory: **49** conditional interaction rows, **41 2D-complete / 6
world-dependent / 2 separate 3D-line**. Original speech/buttons/trade tables
and still leader images are 2D; animated leaders are separate. The command
map has **20 mapped / 18 ABI-gap** groups plus7 client providers,4 world
providers and2 3D groups. Eight mapped groups include provisional R12
extensions pinned at `dc2bfbef9f0ec5eb53c65967e44f63c45f5bd9de`.

New contracts: **9 families,64 rules,55 bounded resolved / 9 UNKNOWN,191
vectors**. Resolved evidence:35 CORPUS,10 DATA/project requirements,10 BINARY.
Every resolved group has≥3 vectors; five computational families each have≥10.
All validator suites/self-tests pass; unchanged totals default1332,3d303,
sv1068. These are schema/reference/coverage checks, not runtime vector PASS.
See [validation receipt](../client/spec/c7a-validation.json) and
[ordered handoff](../client/spec/c7b-handoff.md).

Save rule: **all client writes use a recorded private save directory; no
owner Saves/ModdedSaves write without the owner's word**, including quick,
auto, overwrite and deletion. CL3 saves layout2 `.c5rt`; copied original
`.Civ5Save` inputs use CL2's loader. Producer identity remains strict:
DLL and standalone save/reload their own checkpoints. Owner cadence2 and
retention20 are DATA; CL4 already captures native AutoSave requests. The
private round2/4/6/8/10 policy is explicitly separate from unknown original
file-phase/rotation semantics.

Corpus/data preceded bounded headless static analysis: Save/Load/FileTime,
Diplomacy and Timer areas;10 passes,59 completed target records in a private
copied project, MAXMEM3G. Minimum free commit16099.4MiB≥6144; disk samples
40.5/40.5/40.1GiB≥10. Memory/disk waits0; no monitor left running. No game,
host/core or client executed; no downloads, patches, CEG or live-memory reads.
Protected input hashes were checked before copying and again after analysis.

Open: human waiting beyond the current synchronous90s callback bound, safe
pending diplomacy reads, audited missing commands, source/lifecycle and
notification scheduling, complete persistence readback, private save/load
failure UI and Astra/C6 visual conformance. R12's identical T178 timeouts
prove failure repeatability only; T189 continuations remain NOT RUN for full
qualification. Bounded intermediate reload successes are preserved separately.
Details: [unresolved](../client/spec/c7a-unresolved.md),
[provenance](../client/spec/c7a-provenance.md). Local commits only; no push/merge.

---

# C4g

**STATUS: DONE for ANALYST contract deliverables under decision 14a**, local branch `codex/C4g`, launch main `1e40793`. The IMPLEMENTER C4h receives `client/spec` only. This status does not claim HUD implementation or native conformance.

The complete enumerated native UI areas contain **1,458 effective entries in 63 areas**: Control/Context methods, UI and service namespaces, 256 Events objects with operations, globals, returned userdata/iterators and dynamic protocols. ArtInfo and its framework registration signal are included as injected data. The manifest crosses **50,746 calls in 435 source identities**: **23,348 exact native + 10,118 Lua-defined + 5,630 public core/mod-defined = 39,096 resolved**, **3,984 native candidates**, **7,666 UNKNOWN with proposals**. Shadowed/reused instance names remain candidates. All 58 earlier UNKNOWN control spellings and both PARTIAL replay spellings have bounded rule links.

Nine new families supply **144 qualified rules, 11 UNKNOWN rules and 433 vectors**. Default validator **65 families / 1765 vectors**, self-test **65 synthetic sets / 58 rejection cases**, 3D **303** and SV **1068** PASS; these are schema/reference checks, not UI execution. All 82 prior vector files remain unchanged. Manifest/source/rule integrity checks are recorded in [c4g-verification.json](../client/spec/c4g-verification.json).

The [C4h handoff](../client/spec/c4h-handoff.md) covers the addin gate, TopPanel, NotificationPanel, Unit userdata portraits, ToolTips/VPUI, sizing/text/replay, Locale, MiniMap/C6 world conversion, PreGame/session, yields and PlotHelp, followed by every remaining native area. Named CL dependencies cover real core/selection, unit-combat enumeration, slot state, R12 tuples, options, localization/date, database/mod/art data, world, files, application, input, Steam and audio. Target **125/125 full lifecycles and 22/22 actual addin executions** is conditional on those providers/source winners and a fresh generation; **C4f remains the last measurement, 77/125 and 0/22**. A6/Astra remain blocked pending the owner's non-admin Steam restart.

Static analysis used the copied own Ghidra project, MAXMEM=3G and 39 admitted memory/disk gates, **zero waits**. No original executable/engine, client or host was run; no downloads, live memory, CEG, protected-input changes, push or merge. No monitor was started. Private artifacts stay ignored under own analysis; public files contain no native coordinates or decompiled code. The required main-checkout pipeline status is the sole external write. [Provenance](../client/spec/c4g-provenance.md), [remaining clauses](../client/spec/c4g-unresolved.md), [native contract](../client/spec/c4g-contract.md).

# C6f

**STATUS: DONE for bounded IMPLEMENTER deliverables under decision 14a**, local branch `codex/C6f`.
The qualified CL4 bundle is shared by `--m2` and `--sv`; bundle hashes and
the single `r1_lua.dll` are checked, and UI/callback consumers precede load
callback draining. No host implementation was changed.

C6: **937 PASS / 0 FAIL / 131 NOT RUN of 1068**, including **64/64 picking**.
At the declared T129 camera: 73 terrain, 9 feature, 20 relief, 12 resource,
14 river-junction, 76 border, 2 city-base, 6 unit and 168 fog primitives;
85 hidden diagnostic backgrounds are counted separately, restored hidden
terrain = 0. Actual window clicks select Warrior 1002 through CL4, submit
the bounded CL3 move (68,32) → (69,32), and verify its new core position.
HUD interception, window origin/resize, fog/grid knowledge boundaries and
independent three-frame captures are recorded in
[c6f-strategic-layers.json](../stand/evidence/c6f-strategic-layers.json).

M1 remains **707/707**, self-test PASS, P2 `8f206612…`; C4 remains
**181/3/32 of 216**. Native conformance remains **NOT VERIFIED until A6**.
Native label fonts/metrics, unknown unit art/representatives/history,
road/rail meshes and inherited camera/GPU/WorldView gaps are explicitly
stopped in [c6f-open-questions.md](../client/spec/c6f-open-questions.md).
Role boundary complied with: no private analysis, Firaxis binary/shader
inspection, original game, x86, Computer Use, downloads or protected-input
changes; local commits only, no push/merge. Full hashes, gate receipts,
failures and limits are in the evidence and owner-authorized impl-status.

---

# C4f

**STATUS: PARTIAL — third M2 IMPLEMENTER pass under decision 14a.**
The C4e bounded rules are implemented in the UI/framework slice. Capture-clean
in-game contexts improve from **65/125 to 78/125**; full lifecycle accounting
is **77/125** because UnitFlagManager's shutdown reaches the uncontracted
Context-parent ChangeParent route. The owner HUD remains incomplete and all
**22 addins are NOT RUN**: InGame now advances from PointerUp to
`InGame.lua:570`, `Events.ClearHexHighlightStyle`, before its addin loop.

| Check | Result |
|---|---|
| C4 baseline on launch HEAD | 181 PASS / 3 FAIL / 285 NOT RUN of 469, including 253 new C4e cases |
| C4 final | **407 PASS / 3 FAIL / 59 NOT RUN of 469**; C4e adds 226 PASS / 0 FAIL / 27 NOT RUN |
| C6 baseline/final on this branch | **345 PASS / 0 FAIL / 723 NOT RUN of 1,068**; concurrent C6f changes are not imported |
| Final M1 | **707/707**, self-test PASS, three P2 frames `8f206612…` |
| T128/T129 | Three 3834×2120 frames each; independent core values, native notifications and visible-control manifests |
| Owner M2 conformance | **NOT VERIFIED** until independent Astra reference and accepted frame phase |

Exports/current option reads, typed control operations, SQL identifier
resolution, explicit AlphaAnim state/steps and bounded overlay/world providers
advance the original frontier. Ordinary research is mapped to the current
exact CL3 legal command; free/theft/queued tuples remain the named R12 gap.
Mapping and refusals are tested; real research submission is NOT RUN.
`--m2-resume` uses the recorded CL3 T128 remainder choices to capture T129.

Independent core reads return T128/T129 science **16/16**, culture **481/590**
(+12), faith **725/741** (+16), gold **62/76** (+14), happiness **96/96**,
years **−800/−775**. They are audit values, never substituted into TopPanel.
The actual panel still has default labels and stops at `GetTextButton` during
init and `UI.IsPopupUp` during update. NotificationPanel stops at global
`LookUpControl`; T129's native cache contains four real notifications, while
its SlideAnim reset and height-local callback paths remain incomplete.
UnitPanel, MiniMapPanel and CityBannerManager retain qualified-provider gaps.
Own-frame inspection confirms overlapping/clipped text and an empty minimap.

The fresh T128 repeat has the same core state and full context ledger. Its
three frames are identical. In the initial T128 set, frame two differs by
289 pixels in the top-right clock region; all RGBA pixels are retained in the
comparison. T129's three frames are identical. Stability of a partial frame
is not conformance. Ignored 1917×1060 owner previews and original captures:
`host/work/astra/20261011-c4f/`.

All intermediate attempts remain in evidence: one compile typo, an M1
703/707 regression fixed before further core execution, a baseline SV camera
schema failure, and native exit 78 from `Game.GetTurnString` on unsupported
localization transform `number #`. The final audit uses direct core year and
marks date formatting NOT RUN. No original game, x86 engine, Computer Use,
private analysis, Firaxis binary inspection, downloads, protected-input
modification, push or merge. Exact CL4 hashes and one Lua per process were
verified. Gates and any waits are recorded; large runs use private D: paths.

For Fable: **no shared-file edits** to `main.cpp`, `build.py`, `render.h` or
`common.*`; no `sv_*`, host implementation or client-bevy changes. Local commits
are per slice. The required external pipeline status carries the final commit
list, full T128/T129 context/control ledgers and limits.

Receipts: [evidence](../stand/evidence/c4f-m2.json),
[open questions and exact frontiers](../client/spec/c4f-open-questions.md),
[client instructions](../client/README.md). Execution is PARTIAL;
repeatability and coverage are reported separately from NOT VERIFIED pixels.

---

# R12

## Integration with main, 11 October morning

**Integration PASS; overall R12 remains PARTIAL for organic continuation.**
Merged main `62801c0604cdbc2d20d21854203d5f97f9a7e934` locally on `codex/R12`, merge `8c57592`.
A fresh offline 43-civ build compiled all 173 VP translation units with two jobs;
all 224 build operations and two CL4 reference operations have admission receipts.
Minimum admitted free commit: 16624.41 MiB;
43-civ links require 8192 MiB, other compiler/load operations 6144 MiB.
C: stayed above 10 GiB; no memory wait occurred during the successful build.

| Merged bundle qualification | Result |
|---|---|
| Unchanged CL2 caller | 42/42 HUD fields, all eight T128/T139 files byte-identical; retained growth 9,306,112 bytes under the unchanged 16,777,216-byte bound |
| CL3 | T129 and T129→T130, producer save/reload and standalone replay PASS; 10/11 boundary comparisons, tolerance 0 |
| Historical CL3 comparison | 50/52 and 54/56 exact files; only the two pending trade observations contain the accepted R12-1 message and Accept/counteroffer additions; every other field is equal |
| CL4 enabled | Two fresh processes; bridges vs DLL getters and standalone PASS; 46 snapshot/observation files and four callback streams byte-identical |
| R12 | All 34 legal/refusal unit/build pairs and all 12 original trade scenarios plus a short Edit check PASS through CL4-enabled core and ordinary standalone host; all nine R11 offer tuples accepted; producer reloads PASS |
| Hostile warning | Native MEAN_RESPONSE button2 at T133/player14, assistance 0→−225, war 0→0 in both adapters |
| Tests and patch order | host 66 tests (3 skipped), stand 148 (34 skipped), CL4 5 tests; original 17 x64/11 x86 and opt-in R12 20 x64/12 x86 patch application PASS |

The initial merged compile exposed a concrete UI-type const_cast error in the
accepted-deal callback; the fix casts through the owning Engine. Close now releases
both CL3 and CL4 queues before native teardown. Disk-gate receipts are serialized
for parallel compiler threads. CL4 reference builds preserve linker paths across
the private output junction.

The first CL4 replay correctly failed R12's all-journal guard: client-only selection
inputs had no standalone equivalent. The probe now performs those checks in a
separate fresh load, preserves their two callback streams, and reloads the original
input for common gameplay. No journal exclusion or native guard was added.
The failed build, missing-zlib deployment attempts and selection mismatch remain
in the integration evidence. The unchanged verified local zlib was staged without
downloads; original inputs and previous artifacts were preserved.

To fit the launch budget, the two long embassy scenarios ran ahead in fresh processes. The original coordinator later refused their existing output directory before starting a duplicate native process. Its scheduling failure is retained; the resumed coordinator verifies the original successful commands, binary hashes and reports, followed by the full journal audit. All reported native cases have their own completed process receipts.

Merged game DLL SHA256 `00d5df74a1fdadc3e9550eb2ac4e1240ced4a3e7613e4b91b628f28bd0781d45`;
core `32396f4a11b4c57771b9ffec9a8bdf9f162b2b3784eed7fbd3a2d270f015b608`; host `331c17a7e978249573fa46fd2290b0102e6a8f45654949db84dd936d77d515c3`.
[Evidence](../stand/evidence/r12-owner-game.json), key `integration`, contains
per-case reports, exact refusals, timings, hashes and the retained failures.
Raw artifacts and reproducible task receipts are under `host/work/r12/integration/`;
current status is `host/work/pipeline/R12/impl-status.md`.

Organic continuation was not re-qualified by this integration run: its recorded
T178 Congress prerequisites and promotion XP absence remain absence, not coverage.
Full client M3/M4, war-producing MEAN_RESPONSE and original-client conformance
remain outside these probes. The prior R12 limits and evidence below stay in force.

### Earlier R12 qualification

**STATUS: PARTIAL.** The shared x64 player boundary now executes native trade
acceptance/editing/counteroffers, the hostile warning response, the added human
unit commands, first contact, cooperative-war requests and generous gifts.
Original R11 v2 T149/T152 files refuse the existing DB identity guard in both
adapters (R12-01). They were neither altered nor migrated. The continuation
experiment reconstructs original T139 and compares its T152 boundary to R11;
this does not satisfy literal loading of the latest R11 checkpoint.
[Compact evidence and exact refusal reasons](../stand/evidence/r12-owner-game.json).

All nine measured R11 AI-offer tuples were accepted through both adapters,
including open borders, embassy and GPT combinations. Native editing removes
and restores observed items, validates gold/GPT, rejects duplicates and invalid
amounts, and distinguishes an AI refusal from an invalid request. Equalization
produces a native counteroffer that can be accepted. Nothing is inserted into a
deal by inference. The unchanged state 13 button 2 sends MEAN_RESPONSE: at T133,
speaker 14 assistance changes 0 to -225 (native speed scale 150 and cap -225),
without war in this measured sample. A war caused by this particular response
remains NOT RUN; the cooperative-war declaration is a different native event.

34 unit/build scenarios pass legal submission and structured refusal through
host and core at tolerance 0. Fortify, sleep, alert and wake use the unchanged
owner T139 save. Heal, upgrade, multi-plot movement, embark/disembark, founding,
pillage, ranged combat, three city-combat variants and all 19 Rome Worker build
types use explicitly labelled loaded copies. Worker refusals retain the same
BUILD symbol and ask an awake warrior to perform it; native CanBuild refuses.
City attacks also refuse an absent player before querying its team.
The complete per-case commands, native reasons, setup hashes and comparison
records are in the evidence; other civilizations' unique builders/workboats
are not qualified.

Path previews come from native A*, with native turns and plots. A controlled
invisible-unit change alters ordinary native destination permission but leaves
the preview and old adjacent-move legal query identical. An unrevealed-terrain
change is also invisible to the query. The preview only traverses currently
visible plots and ignores invisible stacking units; execution uses ordinary
flags 0 and may refuse or differ. Movement through explored fog or unrevealed
terrain is outside this implementation's coverage (R12-04). A separate hidden
city control reproduced a ZOC leak (remaining moves 60 vs 0); selective native
ZOC excluding invisible plots fixes it (60 in both cases). Final metadata
reports flags 1048834, with execution still flags 0. This laboratory control
sets CORE_DELAYED_VISIBILITY=0 only in its copied database (R12-13).

The explicit native-filtered B1 profile keeps unit order, frontier ranking and
Skip fallback while restricting movement to native legal_commands. Original
geometric B1 stopped at T177 on CargoShip6028 (R12-12); both failures remain. The next full repeats9/10 both time out during native
diplomacy at T178. Their healthy prefix and failure are preserved.
Core-only checkpoint continuations cannot substitute for complete host parity.
Trade-route creation/relocation is outside this command vocabulary.

| Run | Adapter | Whole run | Last turn | Turn samples, excluding load | Mean s/turn | Max s/turn | Max private MiB |
|---|---|---|---:|---:|---:|---:|---:|
| organic-resume-9 | core | FAIL | 178 | 26 | 69.179 | 136.715 | 585.48 |
| organic-resume-9 | host | NOT RUN | 178 | 0 | - | - | - |
| organic-resume-10 | core | FAIL | 178 | 26 | 68.973 | 136.327 | 583.48 |
| organic-resume-10 | host | NOT RUN | 178 | 0 | - | - | - |
| organic-checkpoint-1 | core | NOT RUN | 189 | 23 | 89.137 | 178.619 | 644.92 |
| organic-checkpoint-1 | host | NOT RUN | 189 | 0 | - | - | - |
| organic-checkpoint-2 | core | NOT RUN | 189 | 23 | 88.464 | 177.275 | 645.73 |
| organic-checkpoint-2 | host | NOT RUN | 189 | 0 | - | - | - |
| organic-live-9 | host | PARTIAL prefix | 174 | 22 | 50.560 | 95.726 | 466.61 |
| organic-live-10 | host | PARTIAL prefix | 174 | 22 | 50.823 | 98.488 | 463.46 |

- organic-resume-9 prefix: policy=[143], promotions=[], events=[], congress=[]
- organic-resume-9 extension: policy=[], promotions=[], events=[178], congress=[]
- organic-resume-10 prefix: policy=[143], promotions=[], events=[], congress=[]
- organic-resume-10 extension: policy=[], promotions=[], events=[178], congress=[]
- organic-checkpoint-1 prefix: policy=[], promotions=[], events=[], congress=[]
- organic-checkpoint-1 extension: policy=[], promotions=[], events=[178], congress=[]
- organic-checkpoint-2 prefix: policy=[], promotions=[], events=[], congress=[]
- organic-checkpoint-2 extension: policy=[], promotions=[], events=[178], congress=[]

Complete host/core campaign repeatability: **NOT RUN**. Failed long-run
traces and core-only checkpoint repeats are separate evidence axes. Core-only complete repeat: **NOT RUN**. The requested extension is T152 to
T192 (40 turns). Incomplete runs do not count as completing it. Save identities
and both producer reload comparisons are in the evidence.

r12-regression-resume-8: PASS; unchanged CL2 caller, 42 HUD comparisons, eight T128/T139 snapshot/observation byte comparisons and unchanged 16,777,216-byte retained-growth bound.
One faulty laboratory visibility loop remains reversibly suspended as own
PID15144; no process was killed. It retains commit memory and is NOT RUN.
Do not resume it without addressing the loop.

The pure suite has 91 PASS and 0 SKIP. The fresh full build compiled 173 VP files
with 2 jobs; 223 operations have complete memory receipts and 224 disk receipts.
The malformed earlier receipt is preserved; a lock and a 160-receipt concurrency
test cover threaded append. The long gameplay runs use immutable bundle8. Bundle9 verifies the receipt
fix; bundle10 adds the hidden-city ZOC preview correction; bundle11 corrects its
JSON flags metadata. Final-bundle CL2
and movement/fog checks are listed separately; no full campaign on bundle11
is claimed. Times include observations, audits and concurrent
CPU load. Admission retains 6,144 MB load/compile, 8,192 MB link and 10 GB C: limits.


The C ABI retains every existing function/signature and meaning. Shared legal
queries and submit/end_turn reach the same parser and native execution. The
standalone stdio `legal_commands` query does not consume a sequence number.
Native gameplay/diplomacy/trade/mission journals are compared byte-for-byte;
extra caller query journals (`calls.jsonl`, `core_requests.jsonl`) are excluded
from cross-adapter equality, not silently normalized. Fresh-process
repeatability is reported separately. Save-v2 identity includes the producer
adapter, so core-to-standalone checkpoint interchange still refuses
`host_sha256`; same-producer reloads compare nine PATHS and observation bytes.

R12-02 first contact, R12-03 peace notification placeholders, R12-06 cooperative
war, R12-07 mission completion and R12-09 generous gifts were discovered in real
execution. R12-05 fixes measured close/reopen memory retention without changing
the CL2 bound. R12-08 records deadline failures under concurrent CPU load;
no deadline or historical guard was relaxed. All failed attempts remain on D:.
The three VP changes are separate tracked patches and local PR texts. Baseline
apply order remains 11 x86/17 x64; opt-in R12 adds one peace patch to both and the
preview and ZOC patches only to x64, giving 12/20. Source apply checks pass; the private
build tree matches all 44 patched files after line-ending normalization (five
mixed-newline files are not byte-identical). Native x86 execution is NOT RUN.

Only copied saves/databases were loaded. Large outputs are under the D:
junctions. Disk/commit admission logs, immutable build bundles, input hashes,
recovery audit and retained-failure identities are preserved. No game was
launched; saved evidence and input directories were retained. Installed game,
user saves and clients were not edited. No push or merge was performed.
The full status is `host/work/pipeline/R12/impl-status.md`; disposable run
folders are listed in `host/work/r12/cleanup.json`, with nothing deleted.

# C6e

**STATUS: DONE for requested bounded ANALYST deliverables under decision 14a.**
The C6f IMPLEMENTER receives **client/spec only**. Native conformance is
**NOT VERIFIED**; A6 remains blocked until the owner restarts Steam without
administrator elevation. No game, engine, client, core or native shader ran.

| Scope | Static result | Remaining boundary |
|---|---|---|
| Units | Exact art joins; five backdrops/highlights; supplied stationary slots, tint, stack marker, health | Culture/era/embark selection, full stack/selected/garrison/air priority and event history |
| Cities | Fixed base, supplied-metric native label/hit/health layout, separate EUI banner/capital policy | Native font/switch and hidden city memory |
| Rivers | Edge-to-atlas table, doubled-row anchors, joins/endpoints and X wrapping | Missing player knowledge; actual GPU coverage/filtering |
| Routes | Supplied geometry-list consumption, road/rail/pillage color | Mesh generation, widths, joins and bridges remain UNKNOWN |
| Borders | Six owner bits, strip/corner geometry, major/minor palette | Unknown neighbors; native palette/overlap/raster state |
| Fog | Full unexplored/hidden masks; core remembered owner/improvement/route | No core remembered terrain/feature; native cache/Lua conversion/history UNKNOWN |
| Grid | Terrain inset plus conditional uninset-layer composition | Actual clear destination and sample coverage |
| Picking | Six candidates, float32 strict ties, seam normalization and off-map rejection | Actual input quantization, camera and final input ownership |
| C6f | Ordered handoff with provider/implementation stops | No implementation acceptance claimed by analyst |

**Contracts and checks.** Eight new families contain 29 BINARY, 10 CORPUS,
1 DATA and 9 UNKNOWN rule rows. There are 633 new vectors in 42 groups
(26 computational, 16 provider); old 435 SV vectors remain byte-identical.
SV schema/reference validation passes 18 families / **1,068** vectors,
self-test 34 rejection cases. Default **1,079** and 3d **303** plus their
self-tests remain unchanged. Private analytical checks cover all 128 river
atlas inputs, 64 owner masks, group minima and 1,296 independent ordinary
picking oracle samples; exact two/three-center ties and seams have vectors.
These are analytical/schema checks, not C6f execution or native pixel PASS.

**Evidence and scope.** Corpus/DATA preceded bounded static analysis.
All 300 original/copy source hashes and all 201 strategic DDS identities
matched. Ghidra used only a copied project, 3 GiB heap and two workers;
six export batches and two reference batches completed. Fifteen shader
roles were checked across 45 registered alternatives, using only system
D3DDisassemble. Candidate failures were excluded, not counted as closure.
All ten gates admitted work; minimum free commit 13,237.53 MiB, disk
41.4 GiB, waits zero. No monitor, deletion, killing, download, push or merge.
Only allowed spec additions/appendices and six additive validator lines
changed, plus this requested report, HANDOFF paragraph and pipeline status.
R12 host code, C4d client code, installed data and other worktrees were not
modified; main's explicit pipeline-status exception is the sole write there.

Receipts: [contract](../client/spec/c6e-contract.md),
[C6f handoff](../client/spec/c6f-handoff.md),
[minimal A6 additions](../client/spec/c6e-unresolved.md),
[provenance](../client/spec/c6e-provenance.md),
[source identities](../client/spec/c6e-source-profile.json) and
[vector coverage](../client/spec/c6e-vector-coverage.json).
Local delivery commits: `8cc22f4` contract; `7087bfa` handoff; final
provenance/report commit hash is recorded in the C6e pipeline status.

---

# C4e

**STATUS: DONE for the requested ANALYST contract deliverables under 14a.**
C4f receives `client/spec` only. No game/client/core/host engine was run;
owner HUD implementation and native pixel conformance are **NOT VERIFIED**.

The third M2 contract pass maps all 94 cold and 55 T129 C4d frontier rows.
It adds eight C4 families, 75 rules (9 explicit UNKNOWN rows), 253 vectors,
19 append-only family addenda, source/control/options inventories and an
ordered implementation handoff. Default schema validation is **1332**,
3d **303**, sv **435**, with all self-tests passing and original vector
files preserved. These are schema/reference results, not UI execution.

The addin nil is native MouseEvents.PointerUp=583. Rules cover reached typed
control methods and animation state, 19 current option getters, mod property,
slot claim/cloud/research boundaries, native GameInfo PreReqTech filtering,
the source-absent VPUI_loader context, NotificationPanel's interrupted local
initialization, GetOverlayLegend and GridToWorld's four-result boundary.
Civilopedia chrome IDs, Button:RegisterCallback(nil,fn), and the named event's
Add(nil) are also contracted. No installed Lua or DB schema was patched.

The scan retains all 435 M2 source identities within a 1249-file conservative
envelope: 140 recognized native method spellings / 16,429 callsites, plus
remaining receiver names and outer-envelope occurrences. Concrete import/include
winners, remote-wait state, shared PreGame/R12/C6 integration and accepted
animation/rendering state remain explicit gaps. C4d's 65/125 clean in-game
contexts and 181/3/32 C4 vector result are inherited, not upgraded by contracts.

Static work used 31 symbolic Ghidra areas on copied projects. Twenty-one
headless memory gates admitted MAXMEM=3G; minimum free commit 13961.78125 MiB,
minimum C: free 41.0 GiB, zero waits. No downloads, game launches, installed-file
changes, pushes or merges. A6/Astra remains blocked on the owner's Steam restart.

Deliverables: [contract](../client/spec/c4e-contract.md),
[C4f handoff](../client/spec/c4f-handoff.md),
[unresolved](../client/spec/c4e-unresolved.md),
[provenance](../client/spec/c4e-provenance.md),
[validation](../client/spec/c4e-validation.json).
The requested main pipeline C4e status contains the three local commit IDs.

# C6d

**STATUS: DONE for the requested bounded IMPLEMENTER work under 14a.**
Native conformance is **NOT VERIFIED until A6**. This is the declared test
camera `C6c-declared-C6b-camera-v1`, not a restored native view: pan
(14669,16448), zoom 1, phaseU 0, HD, normal overlay, grid off, physical
3834x2120, RGBA8 UNORM, one sample.

**Execution and coverage.** Real CL3 human-active T129 draws 73 terrain
plots, 9 ordinary features, 20 relief sprites and 12 inherited resource
icons plus the unchanged C4b HUD. Of 144 visible plots, 71 terrain plots
are offscreen and none lacks qualified terrain art. Features: 22 eligible,
13 offscreen; wonder: one qualified Fuji, offscreen; relief: 37 eligible,
17 offscreen. This T129 wonder has no relief; conditional suppression is
covered by vectors. The 2,860 hidden-revealed and 16,584 unexplored plots
stay omitted. Twenty visible river plots have 27 edge facts, but no
qualified edge-to-atlas/anchor/join mapping, so no real river is drawn.

**Implementation.** Same-profile runtime Type/ArtDefineTag joins precede
asset selection. Terrain uses the six-vertex/four-triangle primitive,
global row parity and H-y lattice, continuous map-space UV, opaque sampled
RGB, every selected DDS mip, linear repeat sampling and contracted
blend/depth/raster states. Features/wonders/relief use RGBA quads in the
known CPU subsequence. Grid-on uses the contracted inset; river UV is
computed only for supplied atlas cells. The C6b resource and command
barriers remain intact. CL4 selection/minimap and C4d HUD changes are
separate work.

**Checks.** C6 executes **345 PASS / 0 FAIL / 90 NOT RUN of 435**; all 210
new C6c computational cases run, with expectations only in Python.
Additional tests pass 61 knowledge cases and eight actual hardware-D3D11
readback cases (25 sampled pixels): opaque terrain including transparent
source alpha, both hex caps, grid inset, sprite/additive-alpha blending,
linear repeat, all mip levels, continuous UV and both wrap directions.
Every build keeps M1 **707/707**, self-test PASS and P2 frame `8f206612…`.
Schema/self-tests remain 435/10 SV, 1079/48 default and 303/8 3D; these
schema checks are not renderer or native acceptance.

**Repeatability.** Two fresh processes produce six identical full-size PNGs:
`a11e70f5b8235f3ade46e2d4ea5f03819141dc0c3e3db10c647fe75fe8356dcf`.
Snapshots, observations and legal commands match byte for byte; draw ownership
matches after normalizing private run paths. Each live process has exactly
one Lua module, CL3 `b40e1ed6…`. The final executable is `4539de9a…`.
All 232 memory and 200 disk checks pass without waits; observed minima are
15,060.3 MB free commit and 42.0 GB free on C:. The inherited HUD's contexts,
895 diagnostics and draw-status counts match C6b exactly.

**Receipts and boundaries.** Final/repeat run identities, three frames per
process, stability, layer ownership, shader/build hashes, active Lua-module
enumeration and all gate receipts are in
`stand/evidence/c6d-strategic-terrain.json`. The 1917x1060 owner preview is
ignored at `host/work/astra/20261011-c6d/preview.png`. Public gaps are in
`client/spec/c6d-open-questions.md`. No analyst artifacts, Firaxis binaries
or compiled game shaders were inspected; no original game, x86 engine or
Computer Use was run. No installed inputs, fixtures, pins or other
worktrees were changed except the expressly requested C6d pipeline status.
Code stays in `sv_*`, plus one friend declaration in `render.h`; the C6
runner's suite total is now 435. `m2.cpp`, `lua_host.*`, `main.cpp` and
`build.py` are untouched. Local commits only; no push/merge. Final review
is an IMPLEMENTER/Ponytail self-review, not independent acceptance.

# C6c

**STATUS: DONE for the requested ANALYST deliverables under decision 14a.**
The C6d IMPLEMENTER receives **client/spec only**. The static pass makes
normal terrain drawable at a declared camera on currently visible, qualified
plots. This does not complete the native restored view, complete strategic
map or original-client pixel acceptance: **conformance NOT VERIFIED**.

Worktree/branch: `civ5-c6c` / `codex/C6c`; launch/main HEAD `011b658`.
Start: 2026-10-11 02:51:42 UTC; four-hour ceiling: 06:51:42 UTC. Work completed
within the ceiling; the owner status records the final timestamp and commits.

| Scope | Static result | Remaining UNKNOWN |
|---|---|---|
| Camera at load | CP camera/load/city-exit corpus separated; configured bounds retained; explicit diagnostic camera | Native saved/recentered pan/zoom/phase, input limits and selected entity behavior |
| Coordinate bridge | Exact artwork lattice, hex dimensions, screen transform, X-wrap endpoints and conditional world calibration | Loaded world/cube samples, physical/DPI bridge, native picking and anchors |
| Terrain/layers | Hex topology and map-space UV; grid inset; feature/wonder/relief quads, eligibility; supplied-cell river UV | River/route/border joins, loaded variants, fog history/topology and grid-gap composition |
| Pipeline | Shader inputs/outputs and semantic constants, linear repeat sampler, blend/depth/raster defaults; bounded procedural outputs | Actual bound profile/formats/target, MSAA/resolve, color space and GPU ordering |
| C6b diagnostic camera | C6c-declared-C6b-camera-v1: pan(14669,16448), zoom1, 3834x2120, HD, phase0, normal/grid-off, declared UNORM/one sample | This is not restored P2; hidden terrain facts are not filled from the full world |
| A6 and C6d | Public ordered handoff plus four minimal capture bundles | Execution awaits owner Steam restart without admin and A6's own authorization |

Deliverables: [contract](../client/spec/c6c-contract.md),
[source identities/areas](../client/spec/c6c-source-profile.json),
[C6d handoff](../client/spec/c6d-handoff.md),
[A6 plan](../client/spec/c6c-unresolved.md),
[provenance](../client/spec/c6c-provenance.md).
Added C6-TERRAIN/CAMERA/PIPELINE: 28 rules, 21 bounded resolved and 7 UNKNOWN;
210 analytical vectors in 21 groups of ten. Three existing C6 family documents
received headed appendices; original rules and vectors were preserved.

Validation: SV **435**, default **1079**, 3d **303**, and all three self-tests
PASS for schema/references. A second analytical formula/invariant calculation
PASS for all 210 new cases; it is the same analyst's check, not independent
review. All 63 inherited vector documents (1607 cases) remain unchanged.
No renderer, core, game or native shader was executed; C6d/A6 behavior and
repeatability remain NOT RUN. Schema or analytical PASS is not pixel PASS.

CORPUS/DATA preceded bounded native analysis: 285 copied-input receipts,
all rechecked against originals; 201 package entries rechecked; 14 address-free
native areas; 138 registered strategic DXBC blobs disassembled offline with
the installed system D3DDisassemble only. Three interior Ghidra candidates
were MISSING, not successful analysis; ambiguous argument/cache recovery was
retained as UNKNOWN. The C6a cached DB and C6b CL3 DB remain distinct profiles.
Private game copies, projects, scripts, bytecode and listings remain only in
own ignored `host/work/analysis/ui/C6c-*`. No game assets entered git.

A6 order: (1) BASE first strategic capture, actual bindings/profile and initial
camera/knowledge observations; (2) CAMERA paired grid/world/screen values,
zoom/pan/resize/re-entry/seam sequence; (3) LAYERS cases missing from BASE;
(4) FOG cold-load knowledge and only the necessary authorized history case.
Reuse captures. Missing cases stay NOT RUN; native picking/selection/minimap
and other inherited requests remain separate.

Initial gates: free commit 20174.68 MiB, C: 43.1 GiB. Eight headless admissions:
minimum free commit 19594.96875 MiB, C: 42.9 GiB, `MAXMEM=3G`, two workers.
Memory waits **0**, disk waits **0**. No delete-to-free-space or process kill;
all headless work finished; no monitor started or left running. No download.
Installed game/mod/save, fixtures, pins, reference bundle, vp-src, main and
other worktrees unchanged except the explicit owner-status path; `.env` unread.
No `client/src`, `client/out`, other client/tools or host implementation edits.
Only the allowed validator received five additive lines. HANDOFF's H1 is
unchanged on line 1. Largest new public file is 96910 workspace bytes (<1 MiB).

Local commit 1: `fff7fb0` — contract/rules/provenance identities/vectors.
Local commit 2: `0e35183` — C6d handoff.
Local commit 3: this REPORT, HANDOFF paragraph, unresolved plan and provenance;
its final hash is recorded in
`C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/C6c/impl-status.md`.
No push or merge. Final contract/Ponytail self-review completed; no independent
review claimed. Remaining risk: native target/camera/history/topology can still
change the eventual composited result, even when the declared terrain passes.

---

# C4d

**STATUS: PARTIAL.** The owner HUD is not complete. This IMPLEMENTER pass
consumes the supplied CL4 ABI and C4c rules; it does not infer additional
EXE behavior to bypass the next failures.

| Result | Measured outcome |
|---|---|
| Execution | 65 clean in-game contexts of 125 attempted; 81/109 paired chunks complete; 569/569 selected include chunks complete. Four include lookups still lack qualified winners. All three main panel files complete, but their init callbacks fail. The 22 addins are NOT RUN behind InGame.lua:197. |
| Repeatability | Two fresh M2 processes, identical context ledgers, all six P2 frames byte-identical; eight native snapshot/observation file pairs match. |
| Conformance | **NOT VERIFIED**: independent Astra M2 reference, native ordering, source selection and raster gates remain open. |
| Coverage | C4 **181 PASS / 3 FAIL / 32 NOT RUN of 216**; C6 **135 PASS / 0 FAIL / 90 NOT RUN of 225**; M1 **707/707**, self-test PASS, original P2 hash retained after every successful build. |

The ordered slice commits are listed in [evidence](../stand/evidence/c4d-m2.json):

1. Qualified/copy-hashed CL4 bundle and one Lua per process. Baseline C4
   68/3/13 and C6 135/0/90 were rerun before further implementation.
2. Native Deal/selection, input state, root InitLuaFramework and independent
   callback stream installed before draining load history. Real Unit1002,
   City1174 and Plot(68,32) selection checks restore the unselected state.
   Delayed-death selection is NOT RUN. Minimap metadata stays pending_renderer
   with null texture fields. Actual VPUI_loader requests remain errors.
3. C4-AUTOSIZE/PROVIDERS/SOURCES/WIDGETS/GLYPHS/ENV bounded rules: Grid sizing,
   activated-mod query, XML recovery and independent Lua companions, qualified
   import/Common inputs, style fallback, icon quads, shared MapModData and
   bounded widget state. New C4c families: 113/0/19 of 132. Missing seed ABI,
   native source order and unknown raster/input rules remain explicit.
4. Eager context/lifecycle execution, exact source positions, draw ownership
   and visible control values. At P2, 54 draws succeed and two Meter draws
   fail; the six render diagnostics count those two failures across three frames.
5. Full C4/C6/M1 runners. Actual T129 callbacks exposed a CL4 field-name mismatch;
   it was corrected from the runtime journal and rebuilt/retested. Eight Add
   occurrences for four real notifications are transported to two listeners:
   four initial deliveries fail in panel callbacks, four rebroadcast deliveries
   complete. No natural Remove or delayed-death fixture was exercised.
6. Per-context/frontier evidence, all 256 prior inline occurrence dispositions,
   own previews and this handoff. Of the inline occurrences, 152 map uniquely
   (150 currently hidden); 104 remain ambiguous because the old diagnostic
   lacks a source position. Native pixels are not accepted for any occurrence.

Final executable SHA256:
`f32806de45c2fafc52a835c6ff96b3a4d7524e16d851782107ff899ff4274dee`.
M1 P2 SHA256:
`8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`.
M2 P2 SHA256, all six frames:
`09cb2cdf51ad164dcfef68dffda895efb03b4bdad63b6575f296e5299469fc06`.
Owner 1917x1060 preview SHA256:
`f306ceb8e16a1a711b63571ae724950731be9c578edd0fc0e57a578e0ba0d20f`.
Full/half-size PNGs remain ignored under `host/work/astra/20261011-c4d/`.

`--sv` reaches human-active T129, player/team 0, year -775; the read-only
snapshot check passes. Its resource layer retains 12 drawn / 17 outside the
viewport / 0 refused of 29 eligible visible plots. Three SV frames are stable,
SHA256 `a8a00b4f8b91ff4bc3c3c75802530ad50ec217b39479530cfd86b42e7798576c`.
Only disk-admission calls were added to `sv_session.cpp`; strategic behavior
and the diagnostic camera were retained. This is not terrain/native-map acceptance.

The next frontier is [c4d-open-questions.md](../client/spec/c4d-open-questions.md):
InGame `MouseEvents.PointerUp` at :197; TopPanel init `SetTextureSizeVal` at
:3081; NotificationPanel init `SetColor` at :633 and real NotificationAdded
`BranchResetAnimation` at :651; UnitPanel init `GetOffsetY` at :916.
The 24 different-byte import groups, 47 missing declared paths, Shared mount
eligibility, missing PreGame seed ABI and absent VPUI_loader remain unresolved.
The three original C4 runner failures remain failures; live bridge observations
are separate evidence, not a replacement PASS for those isolated probes.

Own-preview inspection confirms visible border/buttons, overlapping initial
TopPanel text, `UnknownTime`, and the empty map area under the current HUD
ownership filter. TopPanel still contains initial values such as `Science: OFF`
and `000 (+000)`; its real-core update body has not completed. A stable partial
frame is not a completed HUD. This was one combined implementer/Ponytail
self-review, not independent visual or native acceptance.

Memory/disk admissions observed no waits; minimum recorded free commit
7739.25 MB and C: 41.7 GB. Runtime/compiler/shader gate logs are retained.
The shared Python disk log contains one malformed `0}` fragment at line 614
from concurrent appends; it is preserved and disclosed, so shared-log integrity
is PARTIAL. Subsequent appends use a file lock; six concurrent processes wrote
300 complete unique test records. This does not reconstruct lost log content.
Large run directories/previews use private D: junctions; nothing was killed
or deleted. Failed compile/driver/SV attempts are retained and excluded from
successful-run counts.

**14a role boundary complied:** no host/work/analysis, Firaxis executable
inspection, original game, x86, Computer Use, downloads or .env. DATA was read
through own loaders; protected inputs and other worktrees were not modified.
The sole external write is the explicitly requested
`C:\Dev\_Personal\_Mods\civ5\host\work\pipeline\C4d\impl-status.md`.
Local commits on `codex/C4d` only; no push/merge. Evidence is below 1 MiB and
contains hashes/telemetry; no game files or screenshots enter git.

# C4c

**STATUS: DONE for the requested ANALYST deliverables under 14a.** The second
M2 contract pass answers every C4b question with bounded rules or an explicit
UNKNOWN and measurement proposal. **C4d receives client/spec only.** This
does not complete M2 implementation or native acceptance: execution remains
the C4b partial frontier, and conformance is **NOT VERIFIED**.

The contract/vector commit `628b391` survived the C: disk-full interruption
at approximately 01:31 UTC on 11 October. Relaunch at 01:50:38 UTC uses the
new two-hour deadline 03:50:38 UTC. All three uncommitted documents were
reviewed completely, generated JSON parsed, source/private artifact hashes
rechecked, and interruption-window final audits discarded as NOT RUN and
repeated. No truncated file was found. No game, engine, client, capture or
new Ghidra job was run on relaunch.

## Answers at the C4b frontier

| Question | Answer class and bounded result | Remaining dependency or observation |
|---|---|---|
| 1: scratch deal and selection | Resolved EXE wrappers: query current providers, core push/null routes, delayed-death unit filter, no loaded-flag nil shortcut; C4-PROVIDERS-05–07 | CL4-SCRATCH-DEAL / SELECTION own actual object access, push and lifetime. Phase values remain MEASURE-C4C-PHASE. The 67 scratch-deal failures are C4b candidate data. |
| 2: minimap request | Resolved dot/colon call, zero results, cached EXE metadata, no direct core query or texture creation; C4-PROVIDERS-08 | CL4-MINIMAP owns resource production/publication/lifetime; delivery phase, cold cache and pixels remain observed gates. |
| 3: reached providers/auto-size | Resolved GetActivatedMods dense fresh ID/Version rows in registry-query order; sync/map seed reads from current PreGame; Grid DoAutoSize child extents/padding/arity | Concrete registry order and seeds are state inputs. CL4-PREGAME required; GridButton and excluded sizing cases remain UNKNOWN. Exact callsites: VPUI_common.lua:12, DebugMenu.lua:8/9, TaskList.lua:44/50. |
| 4: source/XML | Resolved four declaration-only XML definitions plus independent Lua; conditional Shared Common-index route; import replacement and missing-row skip/continue | All 24 concrete collision winners, 47 evaluated paths and Shared activation/rank remain MEASURE-C4A-SOURCES / MEASURE-C4C-SHARED. Seven paired-Lua failures and 12 XML/source failures retained individually. |
| 5: draws | Resolved missing font-style fallback, dedicated inline-icon path, Meter defaults/half windows/shadow submission order | Meter radial shader/raster and TextButton input-state layers need the exact A6 captures in c4c-unresolved.md. Numeric/schema PASS does not resolve pixels. |
| 6: framework diagnostics | Resolved empty Instance Name, Size="15;1" → (15,15), Size="385" → (385,385), bounded FlipAnim/RadioButton/HideOnMouseOver/ReplayMap operations and inline-icon geometry | Timing, hover/raw input, Replay returns/raster and per-occurrence native layout remain named probes. All 256 inline diagnostics and the original control inputs are retained. |
| MapModData preamble | Resolved shared table/nested identity within one cached GameCore generation, with local global rebinding; C4-ENV | Cross-load resets, FrontEnd and other excluded identities remain MEASURE-C4C-ENV. CL4-LUA-FRAMEWORK must attach InitLuaFramework to the real root; notifications need CL4's actual producers. |

The [contract](../client/spec/c4c-contract.md) maps each answer to exact rules
and source lines. The [frontier inventory](../client/spec/c4c-frontier.json)
contains candidate data, not expected native geometry. No concrete import
winner, loaded object, event schedule or shader was guessed.

## New rules, vectors and evidence

| Family | New rule groups | New vectors |
|---|---:|---:|
| C4-PROVIDERS | 10 | 24 |
| C4-SOURCES | 12 | 32 |
| C4-AUTOSIZE | 4 | 15 |
| C4-GLYPHS | 6 | 15 |
| C4-WIDGETS | 15 | 40 |
| C4-ENV | 4 | 6 |
| Total | 51: 34 BINARY, 5 CORPUS, 2 DATA, 10 UNKNOWN | 132 |

Fourteen existing C2/C4 family files receive append-only **C4c addendum**
sections. All original rules/vectors remain. The validator diff contains
only two additive registry lines; C6a namespaces/files were not touched.
Every provider call group has at least three vectors, each computational
family at least ten. The largest new tracked file is 239,818 bytes.

The corpus-first pass records 101 source identities and 18 rule-producing
static areas: activated mods, PreGame seeds, selection/deal, minimap request,
rootless XML, Instance names, pair recovery, import order, Shared Common
mounting, Grid auto-size, font style, inline glyphs, GameCore environment,
FlipAnim, RadioButton, hover groups, ReplayMap and Meter. Additional bounded
TextButton exploration yields a capture request, not a resolved state rule.
Area identities and SHA256 records are in
[provenance](../client/spec/c4c-provenance.md) and
[source index](../client/spec/c4c-source-index.json).

Private analysis stays in ignored `host/work/analysis/ui/C4c-*`. Ghidra
11.0.3 used MAXMEM=3G and two workers; 21 earlier admitted attempts cover
19 batches. Two script-compilation failures and one failed Radio peer output
are retained separately from successful replacements. All headless logs
finish by 01:06:44 UTC, before the crash; their 21 hashes and all 144 private
output identities were verified on relaunch. No binary addresses, offsets,
disassembly or decompiled code are published in client/spec.

## Validation, recovery and limits

Fresh post-relaunch checks:

- Default validator: **48 families / 1079 vectors PASS**; self-test:
  **48 synthetic sets / 44 rejection cases PASS**.
- Separate 3d validator: **8 families / 303 vectors PASS**; self-test:
  **8 sets / 27 rejection cases PASS**.
- All 947 original default vectors retain their working-tree bytes; all
  50 default/3d vector files match launch Git content after line-ending
  normalization. Seven C4b artifact identities and all 101 source identities
  match; 47 declared paths remain absent.
- Scope, append-only rules, JSON parsing, local Markdown links, clean-room
  text scan, file-size ceiling and `git diff --check` pass. The first recovery
  audit stopped on the known unsuccessful Radio output; the replacement
  audit distinguishes that retained failure from the verified batch-16 output.

These are documentary/schema/identity checks. Runtime execution,
repeatability, native source selection/phase, pixel conformance and complete
in-game coverage are **NOT RUN / NOT VERIFIED by C4c**. Review was analyst
and Ponytail self-review, not independent acceptance. Original C4b outcomes
are unchanged by these documents.

Disk gate: 44.0 GiB free at relaunch, above 10 GiB; zero waits. Earlier
memory gate minimum was 19,826.6328125 MiB against 6,144 MiB, zero waits.
Relaunch starts no process expected above 1 GiB, no large run/evidence
directory and no monitor. No deletion, movement or new junction was needed.
No download, game/engine launch, live-process memory read, EXE patch, CEG work,
save parsing, protected-input edit, push or merge occurred.

## C4d and A6 handoff

[C4d's ordered handoff](../client/spec/c4d-handoff.md) is: qualified source
construction; isolated providers/auto-size; environment plus CL4 bootstrap;
real scratch/selection bridges; minimap/notification producers and lifecycle;
bounded control/font work; a fresh unchanged-corpus frontier; independent
native acceptance. Each step names C4b source lines and CL4 dependencies.
CL4's concurrent delivery was not inspected or certified.

[A6's exact requests](../client/spec/c4c-unresolved.md) identify both original
MPTurnPanel Meter IDs and GoldenAgeString, their source/resource inputs,
native visibility requirements, allowed ordinary input states, GPU draw and
pipeline fields, lossless regions/hashes and explicit NOT RUN cells. A hidden
Meter must not be forced visible or treated as captured. These are requests
for the separately authorized observer, not permission for C4d to inspect
analyst artifacts or execute the original EXE.

Local deliverables are separate commits: contract/vectors `628b391`, ordered
handoff `8b090c6`, then provenance/unresolved/HANDOFF/this REPORT. The final
commit IDs, gate records and per-question limits are in the explicitly
requested owner status `host/work/pipeline/C4c/impl-status.md`.

---

# C6b

**STATUS: PARTIAL.** The resumed C++ client reaches the real CL3 human-active
T129 checkpoint and draws the contracted resource primitives over the inherited
C4b HUD at P2 (3834×2120). This is not a complete strategic map: terrain and
the other active map layers are still missing. Native conformance is
**NOT VERIFIED** without the supplied A6 camera/pipeline/pixel record.
[Evidence](../stand/evidence/c6b-strategic-view.json),
[questions](../client/spec/c6b-open-questions.md),
[reproduction](../client/README.md).

Two fresh loads produce byte-identical active-team plot snapshots, player
observations and legal lists, plus six identical PNGs:
`a73c6fede7615e5f9a7cb2d01c87d636934d01c0c7a31cbbd8d1591c3b876606`.
The camera is explicitly diagnostic; no restored native transform is claimed.
There are 19,588 canonical plots, 3,004 revealed and 144 currently visible.
Of 29 visible resource plots, 12 draw and 17 fall outside the viewport;
resource refusals and unaccounted plots are zero. Terrain, rivers, features,
relief, improvements, city/unit layers, borders/fog/routes, minimap, anchors,
grid/yields/overlays and path layers each have zero draws. HUD remains
24/125 clean contexts, with 35 owned controls DRAWN and three FAILED.

The actual CL3 database has 380 strategic art rows, versus C6a's cached 274.
C6b joins its own frozen DB by Type/ArtDefineTag and validates IDs against
runtime GameInfoTypes. Coffee, amber, jade, olive, lapis, maize and rice use
seven additional, hashed VP DDS candidates through the existing VFS/DDS
loaders. Differing candidate hashes are refused. Zero raw mip count retains
the base level under C1. This qualifies the explicit CL3 DATA input, not a
native source winner; C6a's asset/vector files and expectations are unchanged.

| C6 actual runner | PASS | FAIL | NOT RUN |
|---|---:|---:|---:|
| ART | 53 | 0 | 0 |
| HEX | 24 | 0 | 0 |
| INPUT | 10 | 0 | 19 |
| LAYERS | 24 | 0 | 20 |
| PATH | 0 | 0 | 12 |
| PLOT | 14 | 0 | 28 |
| VIEW | 10 | 0 | 11 |
| Total | 135 | 0 | 90 |

These cases cover 28 of 54 resolved rule groups; the other 26 resolved groups
and all 13 UNKNOWN gates remain separately unqualified. In particular the
raw core-fixture and unchanged Lua-consumer cases are not replaced with a
second game model or echoed expectations. Actual native GeneratePath and
GetActivePath reads were exercised separately on T129, preserving return
arity/node fields and unchanged observation/legal/plot state.

The disposable command pass uses exact live CL3 legal requests and the core's
shared sequence. Warrior1002 moves `(68,32)→(69,32)` with an observed effect;
a stale turn refuses before submit. Non-city melee/ranged implementations
have no naturally present target in this checkpoint, so their effect/refusal
experiments are NOT RUN. The 26 command gaps and four provider requests stay
listed. Authoritative C4 selection, native hover/pick, tooltip/preview routing
and original gesture equivalence remain unimplemented/unverified. Static
captures issue no T129 player command; the two recorded resume diplomacy
choices are Back (player9/state12) and Refuse (player16/state4).

M1 stays **707/707**, self-test PASS and three exact `8f206612…` frames after
each resumed build. C4 stays **68 PASS / 3 FAIL / 13 NOT RUN**: unchanged
init-body, minimap-resource and non-null-selection failures. `--m2` explicitly
uses the CL3 bundle through its unchanged CL2 entry points and keeps the T128
HUD route: three frames still hash to `f4ecd397…`, and the core closes cleanly.
Schema/self-tests pass for 947 default (including the original
791), 303 3D and 225 SV cases; these are not runtime/native passes.

Recovery preserved every old artifact. The one empty C2-GAME result was
regenerated; the interrupted 01:31 run is NOT RUN. Whole-output junctions
were rejected by the existing writable-DB guards, so D: runs use isolated
real working directories and private input copies, with ignored worktree
junctions for access. No DB guard was relaxed. Disk ≥10 GB and free commit
≥6144 MB gates record checks/waits; large own PNG/JSON writes also check C:.
The relaunch records 167 memory checks and zero memory/disk waits; the final
JSON/JSONL audit parsed 2,039 files with no invalid result remaining.
The ignored preview is `host/work/astra/20261011-c6b/index.html`.

For Fable's merge, the shared implementation edits are `client/src/common.cpp`
(large-write gate; links new `sv_gate.cpp`), `lua_host.cpp/.h` (conditional SV
providers/events), `main.cpp` (CLI modes), `m2.cpp` (borrowed session/scene and
checks), `client/build.py`, and `client/tools/c3g_check.py`/`c4b_check.py`
(disk gates and D: receipts). Remaining implementation files are new `sv_*`
files. Documentation edits are this section, `client/README.md`, the paragraph
below HANDOFF's retained H1, and the owned new questions file.

14a complied: no private analyst artifacts, Firaxis binary inspection,
original game, x86 engine, Computer Use, `.env`, downloads, host/core or VP
changes. No fixtures, pins, reference bundle or other worktree changed;
the only main-worktree write is the explicitly requested C6b status. Local
commits on `codex/C6b`, no push/merge.

---

# CL4

**STATUS: DONE for the requested engine deliverables.** Object/callback/framework
bridges, two final CL4 processes, CL2 compatibility and both paired CL3 T129/T130
regressions are **PASS**. No client implementation or original-game acceptance
is claimed. Final deployment:
`host/work/cl4/qualified-bin-4/`; fresh run directories are behind
`host/work/cl4/resume` → `D:\civ5-cl4-resume-20261011`.

CL4 adds opt-in C ABI/Lua routes to the existing in-process core. The original
CL2/CL3 entry points retain their meanings; the original callers, command
parser, legal-command/submit/end-turn implementation and diplomacy/deal-choice
paths are unchanged. [ABI and C4d integration table](core/README.md#cl4).

| Delivery | Measured result and boundary |
|---|---|
| Scratch Deal | `UI.GetScratchDeal()` is the DLL's actual scratch workspace, pushed by `ICvScriptSystemUtility1`. VP itself represents it as a table with lightuserdata and its native `LuaTypes.Deal` metatable; CL4 does not construct a replacement. T128: from/to −1, start/duration/end 0, items 0. This resolves the provider route behind C4b observed frontier 1 / C4-STATE-04, not a rerun of C4b's 67 failed client calls. |
| Selection/input | Native Unit1002 at (68,32), City1174 at (65,33), population 6, and native Plot identity agree with DLL getters and standalone host. Empty selections return one nil. Mode/focus/modifier/popup/city-screen inputs reach the actual core adapter; `CanDoControl` changes with focus. All 543 visible action predicates are exercised with UnitPanel's real argument shape, six offered. Pure selection/input leaves player observation bytes unchanged. |
| Notifications | Native rebroadcast schedules without immediate Adds; native Update broadcasts/expires and refreshes the audit boundary. T128 cache is empty. T129 has four native IDs; three are dismissible, mandatory production ID324 is not. Forge production through `player_v1` removes ID324, leaving three. Native getters, seven copied Lua Added arguments, duplicate-Add replacement and real Remove callback agree. |
| Callback/minimap services | Independent streams contain 40,515 total core events and 6,197 UI/engine callbacks, with ordered matching UI/engine payloads. Measured: 12 native Adds, one Remove and one autosave request. Minimap requests expose 166×118 map cells and `pending_renderer`; texture handle, pixel dimensions and padding are null. No successful texture event is invented. |
| Client-root framework | The DLL's unmodified `InitLuaFramework` registers its listener on the attached root's `Threads`; repeat success preserves identity. The native listener actually requests `VPUI_loader` once. The supplied nine-mod inventory lacks that context; the resolver fails and native VP records `ToolTips.VPUI_loader=false`. Framework registration passes; full VPUI loading remains NOT RUN. |
| Probe | Own Lua state from the bundle's `r1_lua.dll`, actual UI-shaped calls, standalone interface-getter reference and ordinary-host command replay. Twelve ABI refusals, missing-object cases, owner-thread checks, stack preservation, live-Lua close refusal and stale-handle refusal pass. No unsupported entries occur in the final CL4 runs. |

Scratch allocation is retained from publication until core teardown, including
the real trade-screen close. EUI's cached object remains identical. After the
measured T128→T129 close it is empty with from/to 16/0 and native unsigned
start/duration/end values 4294967295; Lua and interface getters agree. Unit,
city and plot objects borrow native storage and must be reacquired after
gameplay mutations. JSON and callback records have copied values; copy borrowed
JSON before the next JSON-returning call. Close caller Lua before the core.
All access stays on the opening OS thread; the two Lua states share one Lua DLL.

## Qualification and preserved failures

The final CL4 processes both pass native getter comparison and five standalone
replay boundaries. Their **44 snapshot/observation files**, both full callback
journals and all selected bridge values match exactly. Loaded state is this
adapter's T128 state; it is not a claim about the original executable's first
frame or automatic selection.

The unchanged CL2 caller passes **42/42 HUD values**, both lifecycle cycles and
the existing memory/handle limits. All **8** ordinary-host initial/final
snapshot/observation files at T128/T139 are byte-identical to the preserved,
hash-verified CL2 baseline. The CL3 T129 caller, its save/reload and standalone
replay pass on both the committed baseline bundle and the final candidate;
**52** snapshot/observation files are byte-identical across those processes.
The additional complete T129→T130 round, save/reload and standalone replay pass
on both bundles, with **56** snapshot/observation files byte-identical. CL3's
native deadline controls were not rerun by CL4; their original evidence and
code remain unchanged.

An earlier resumed candidate failed CL2's unchanged 16 MiB retained-growth
guard: **21.18 MiB** between closed cycles. The final core allocates the second
callback queue only when CL4 is enabled, seeding still-undrained load callbacks
from CL3's existing queue. Old callers do not allocate that queue. The final
measurement is **8.39 MiB**, with closed handles **130→130**, and all assertions
kept. The failure is retained; this two-cycle measurement is not an unlimited
leak-free claim. Already drained CL3 history cannot be reconstructed when CL4
is enabled later, so C4d should install UI before draining load callbacks.

The resume audit parsed 797 old JSON/JSONL files and 2,839,523 complete JSONL
records, and found five empty JSON artifacts from the disk-full period. Old
in-flight work is NOT RUN for qualification. Those files were preserved and
replacement runs used fresh D: directories; no old result was relabelled PASS.
The final run audit parses **863 JSON/JSONL files and 2,376,317 JSONL records**
without errors. During resumed qualification the minimum sampled free commit
is **17,429.6 MiB** and C: free space is **42.8 GiB**; both gates record **zero
waits**. Every 43-civ gamecore link uses the 8192 MiB threshold.
Every uncommitted source was reviewed, and Python syntax/native Lua execution
were checked. The complete offline build compiled all 173 VP translation units
with `--jobs 2`; only the final core translation unit needed rebuilding after
the memory correction. The standalone reference executable was built separately.

Patch order: **17 x64 PASS; 11 x86 source-only PASS**. All 43 patched VP files
match the fresh apply-check tree byte for byte. No VP source or patch changed.
**33 pure tests PASS**. Build, probe, input and binary identities, gate samples
and retained failures are collected in the [CL4 evidence artifact](../stand/evidence/cl4-core-bridges.json). The saved
T128 input remains `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`.

## Remaining owners and merge notes

C4d must install the UI bridges before EUI includes, bootstrap on the root
before creating contexts, schedule native notification Update and drain copied
callbacks. The renderer owns minimap resources and delivery; the client owns
dirty mapping/coalescing, popup conversion/acknowledgement, contexts, animation
and lifecycle scheduling, and visibility filtering of full-world callbacks.
Original event timing and complete unchanged VP/EUI HUD acceptance are
**NOT VERIFIED / NOT RUN**. C4b observed items 3–6 remain outside this engine
delivery. No source/mount, control, font, XML or raster gap was disguised.

R12 dependencies stay explicit: grouping/toggling/cycling, command-implied
selection and HandleAction/mode-target missions; in particular UnitPanel's
`UI.SelectUnit(unit)` decodes omitted clear as false and refuses rather than
silently changing it to true. Notification activation/dismissal must use shared
`player_v1 notification_activate/notification_dismiss` entry points. Synchronous
gameplay listener ownership remains a separate G12 integration question.

Shared edits for Fable: `host.cpp` has the core-only adapter include/member
switch and guarded reference hooks; `civ5core64.cpp` selects the derived engine
and includes the new bridges; `civ5core64.h` only gains the headed CL4 tail block;
`events.h` gains an optional UI mirror; `build_x64.py` gains offline mode, the
8192 MiB gamecore-link gate and host-owned native thunks; `memory_gate.py` gains
an optional minimum and the opt-in C: disk gate. New bridge code is under
`host/core/lua_bridge*`; README additions are in its separate CL4 section.

This is implementer contract/Ponytail self-review, not independent acceptance.
No original game or x86 engine was run, no original executable was opened or
inspected, and no analysis dump was read. No installed game/mod/save, client,
client-bevy, fixture, pin or reference bundle was changed. The pre-relaunch
builder's attempted Lua download failed DNS and downloaded no bytes; resumed
builds use the verified local archive with `--offline`. No process was killed,
no artifact was deleted to make space, and no push or merge was performed.
The requested pipeline status is the sole authorized write outside this
worktree and its D: run junction.

---
# CL3

**STATUS: DONE for the requested engine deliverables.** The resumed build,
T128→T129 probe, complete T129→T130 human round, both save-v2 reloads, standalone
host comparisons, CL2 compatibility and timeout controls all **PASS**.
Full client M3/UI acceptance remains **NOT RUN**. Measured artifacts, hashes,
commands and retained failures are in
[cl3-turn-in-process.json](../stand/evidence/cl3-turn-in-process.json).

The original five CL2 entry points retain their meaning. Six additive functions
provide player observation v2, legal command candidates, shared `player_v1`
submission, bounded turn progress, ordered event draining and save v2. Commands
reuse the host parser, native preflight/effects, journals and observation audit.
Refusals also check unchanged player observation and semantic snapshot fields.
The separate Rust process supervisor and its cross-step guards are not embedded.
[ABI, ownership and event contract](core/README.md).

The owner's copied **Post T128** is already ending its turn; all four human units
have zero moves. The primary probe honestly resumes to T129, explicitly selects
Back for player9's state12 dialog and Refuse for player16's state4 trade offer,
sets Rome1174 to Forge, moves Warrior1002 (68,32)→(69,32), and skips units
1002/1003/1758. Worker1628 keeps its saved road mission. No research choice was
required. A second fresh probe repeats these actions and ends the human round,
returning control at T130. No turn flag or movement budget is rewritten.

Both scripts replay through the ordinary `civ5host64.exe`: **10 and 11 boundary
comparisons PASS**, respectively, with zero tolerance on the existing nine PATHS
and player observations. The 8/9 completed-boundary observation files are
byte-identical; both pending-dialog observations match field for field. Combat,
city-damage and diplomacy journals also match byte for byte. Additional caller
HUD/legal queries change callback/database journals; those are not claimed equal.
There are zero unsupported entries in all 15 completed native load journals.

One intentionally wrong city target, `production 66 33 BUILDING_FORGE` for
Rome1174 at (65,33), returns structured `rejected` with
`production city missing, foreign, or coordinates mismatch`. All seven rejection
guard roots and the player observation remain unchanged. Later legal commands
succeed. Wrong-thread use, nested turns, invalid timeouts, stale handles and
save overwrite also refuse as documented.

| Probe | Engine callbacks | UI callbacks | GameEvents | LuaEvents | Total |
|---|---:|---:|---:|---:|---:|
| T129 checkpoint | 2714 | 3478 | 37662 | 0 | 43854 |
| Completed human round, T130 | 5257 | 7127 | 67184 | 0 | 79568 |

These ordered records cover load, queries and scripted actions through the
pre-save drain. Callbacks and pulls stay on the caller thread. Unknown objects
and nonscalar Lua values are explicitly opaque. A separate eight-dispatch Lua
self-check passes listener return values, Test/Accumulate semantics, nested
ordering, embedded NUL/nil and LuaEvents Add/Remove/Call; its test events are not
counted above. The host does not load the gameplay mod Lua context stack.

Client work remains: dirty-event subscriptions/mapping/coalescing, popup dispatch
and shown/processed notifications, GameplaySetActivePlayer,
SequenceGameInitComplete, load/show/input and animation completion. Some of
these are emitted by open UI Lua itself. Exact original-executable emission and
timing are unknown; it was never opened or inspected. The native stream includes
full-world callbacks, so presentation must honor player visibility. Pull
notifications cannot supply synchronous GameEvents test/accumulator results.

Save v2 at T129 (4158246 bytes) and T130 (4170156 bytes) reloads in a fresh core
and fresh caller Lua state in the same process. Nine PATHS, player observation
bytes and all 21 read HUD values agree. Existing output files are preserved on
refusal. DLL/EXE save identities remain distinct. Full serialized-byte comparison
beyond this declared projection was not performed.

The unchanged CL2 caller passes both T128/T139 lifecycle cycles and **42/42 HUD
values**. All **8** fresh initial/final snapshot and observation files from the
ordinary host are byte-identical to the hash-verified CL2 baseline. Caller closed
handles stay 130→130; retained private growth is 15.796875 MiB against its existing
16 MiB bound. This two-cycle check is not an unlimited leak-free claim.

The 1 ms control returns a structured deadline error after one native frame,
blocks observe/query/submit/save, drains events, closes, and recovers the original
observation in a fresh core. The completion-callback control reaches T129 at
51000 ms, returns from the deliberate wait at about 59075 ms against a 59000 ms
bound, and correctly reports an error plus incomplete progress. The bound is
cooperative; native calls/callbacks cannot be preempted. Validation and snapshot
I/O add to the complete ABI call time (the 1 ms control took 11.626 s including its
audit snapshot). An incomplete generation is never treated as a successful turn.

Primary probe: load 19.544 s, save 33.053 s, reload 25.311 s, complete comparison
run 510.640 s. Full-round probe: load 15.232 s, save 22.159 s, reload 16.472 s,
run 428.625 s. Python probe private memory after initial load is about204.5 MiB;
after actions it is 410.23/428.19 MiB. These include validation data and are
samples, not peaks or isolated DLL allocations. Timings reflect concurrent work.

The resumed five-command incremental build includes the progress-deadline,
locale-independent number and save-trace lifetime fixes; all exit 0. Its source
hashes match the tested bundle. The original full 173-TU build used two jobs;
incremental commands ran sequentially. **29 pure tests PASS**, plus the Lua
self-check. The unchanged patch order passes: 17 x64 and 11 x86 source-only.
No VP patch was added. Resumed admission: 35 recorded checks, 0 waits,
minimum 22163.1875 MB. Across both launches: 427 checks and 95 scheduled 60-second
waits (5700 scheduled seconds; overlapping/interrupted waits are not wall time).
The three reboot-interrupted native steps remain **NOT RUN** in historical
receipts; their fresh replacements pass. Earlier failed probes remain recorded.

Final core SHA256 `f7ef31beb6c2985f1ba4ef0a55d8be93051a4d72948333de4f3f3c3a858d905e`;
host SHA256 `1803782d832eea133a8dbbee71fb5cb9bb04aebfafa71803c319e6b6cd076350`.
All copied inputs and baseline binaries are preserved. No client, installed
file, fixture, pin, reference bundle, protected VP source or other worktree was
edited; the sole external write is the requested owner status. No original-game
or x86-engine run, binary-analysis artifact read, download, kill, push or merge.
Interrupted edits were reviewed and completed. Combined engine/Ponytail
self-review only; full client acceptance, long soaks and exact exe event parity
remain **NOT RUN**.

---

# S1b

**STATUS: DONE for the authorized S1b steps 1–5; codex/S1b.** S1-3D-v1: **303 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, scene semantic audit and implementer artifact review **PASS** for small/heavy at P2 3834×2120 and 1920×1080. M1 **707/707 kept**, self-test PASS, three P2 frames retain `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`. M2 **NOT VERIFIED (absent)**. S1d is excluded: **NO DECISION** on the map stack and no valid frame/startup/memory performance result.

Resumed after the owner pause/reboot on 11 October Moscow time, from `34389f5`. The two unfinished C++ validation edits were reviewed and retained; `account.py` was completed and exercised. Every interrupted native operation counted as NOT RUN and was replaced by fresh execution. The pinned S1a commit remains `c6afea28ee8a86a26c857d3f87449d87f7fbbf91`; launch/main `ce74fdd3809e373035731e5686d719703670c3b2`. All spec/vector files retain their canonical UTF-8/LF hashes; four FPK containers and 48 payloads match, with exactly 23 startup scene payloads.

## Execution and scene evidence

- Checked GR2/GSD container/codec/fixup/descriptor decoding, mesh/binding/skeleton, all 69 IdleA curves: all eight actual-result families repeat identically. The first execution exposed implementation errors in empty GSD string handling, descriptor field names/material paths and hexadecimal terrain CSV masks; fixed without changing expectations. Seven malformed GR2s, three malformed maps and an absent transform are rejected. All 863 bind vertices reconstruct within the supplied tolerance.
- Five real Europe CSV/H inputs generate N=16 terrain; one Warrior/42 trees for small, 50 Warriors/1,368 trees for heavy. Shared static meshes/textures, one draw per instance, no culling or batching: 92/3,018 draws and 76,274/2,502,244 triangles. Six complete BC3 UNORM mip chains, the specified camera, fixed render states and common shader.
- Independent audit checks the raw crop/census, every placement against H heights, texture bindings/states, deterministic pose clocks and exact palette upload bytes. GPU stream-output reads the actual vertex shader for every unit vertex: 863 per small pose and 43,150 for heavy frame 0, matching CPU position/normal calculations. All 50 heavy palettes differ and advance. Small world matrices at frames 0/90/180 match the vector oracles.
- P2 small frames 0/90/180 and heavy frame 0, plus both 1080p workloads, were captured losslessly and inspected as saved artifacts. All eight PNGs repeated byte for byte after final cleanup. The patch is complete with visible relief/forest groups and changing idle pose; no image rescaling/cropping. Visual review is implementer self-review, not independent native/owner acceptance.
- M1 used only `python client/build.py` and the unchanged C2 runner in this worktree. Its first vector attempt stopped on absent retained DB inputs; exact hash-matching historical snapshots were copied read-only from main into our output. Final 707/707 and self-test pass. Screenshot exit 2 retains inherited EULA/hidden-text diagnostics. Normal client sources, shared runner and `client/spec` are unchanged. Owner M1 pixel acceptance stays NOT VERIFIED.

## Accounting

| Added source area | Nonblank lines |
|---|---:|
| Import/container | 641 |
| Mesh/skeleton/animation | 629 |
| Terrain | 764 |
| Material/shader | 146 |
| Renderer/platform | 496 |
| Diagnostics/vector runner/build | 855 |
| Total added | 3,531 |

Compiled read-only C3 common/assets source and headers: **1,282 reused lines, zero modified**; total target own-code footprint **4,813**. Reused offline FPK preflight tooling is listed separately. Generated source zero; generated XML manifest five lines/548 bytes.

Release AMD64 clang-cl/lld-link 19.1.7, VC9 `/MD`, SDK 7.0, `/O2`, jobs=1, no LTO/debug symbols/fast-math option. Runtime D3DCompile uses the Windows compiler DLL. Three empty-output builds: median **27.421 s**, range 26.703–28.342; five no-op: **0.087 s**, 0.084–0.095; five timestamp-only scene.cpp+link: **3.434 s**, 3.090–3.485. Timestamp/content restored. Gate queries are included, compiler/linker time separately retained. These are concurrent-session build observations, including overlap with part of our M1 regression, not a quiet cross-stack comparison. The scene and measured binaries differ only in their PE COFF timestamp; original files were not modified for that check.

EXE **1,306,624 bytes**; own deployable EXE/HLSL/hash-only manifest **1,329,914 bytes**. Two loaded non-OS VC9 CRT DLLs **1,500,952 bytes**; complete installed VC90 assembly **1,748,842 bytes**, giving **3,078,756 bytes** with own artifacts. Complete assembly accounting includes the unused managed CRT and manifest. No installer or redistributable package was created. New external dependencies **zero**; LLVM, SDK, VC9, Python, all linked libraries and observed OS/driver/runtime modules are recorded. Owner assets are excluded from package size. Existing C1 FPK helpers read whole containers, while startup extracts/hashes/decodes only the 23 selected scene payloads; no preconverted cache.

## Boundaries and remaining work

Every compiler/linker, runtime shader compile and scene launch was gated at ≥6,144 MiB free commit. Relaunch: **225 checks, zero waits**, minimum **20,250.75 MiB**; retained prior-launch logs contain **26 wait decisions** (23 S1, 3 normal-client), 60 s requested each, with the final old wait interrupted by pause/reboot. Requested intervals are not asserted to be completed wait duration. No process was killed.

14a complied: no `host/work/analysis/**`, Firaxis EXE/DLL, third-party Granny reader code, game/engine or Computer Use. No downloads, installed-data/mod/save/fixture/pin/reference/VP edits, other worktree edits, push or merge. The owner-requested pipeline status is the only outside-worktree write. Debugging concerned our own executable only.

Eight inherited native UNKNOWN rules remain in [OPEN-QUESTIONS](../client/s1/OPEN-QUESTIONS.md). No new blocking contract discrepancy remains. First-frame instrumentation samples are **NOT VALID — interference**; the hidden acceptance window and serialized GPU query reads are unsuitable for throughput comparison. S1d still needs equivalent presentation, delayed query collection, bounded memory sampling and the quiet paired campaign. No claim about rivers/roads/water/fog/LOD, native terrain/shader math, animation transitions or full-map compatibility.

Sources/reproduction: [README](../client/s1/README.md). Compact hashes/counts/configuration/accounting: [evidence](../stand/evidence/s1b-cpp-scene.json). Full actual/expected results, audits and screenshots stay ignored under `client/s1/out/`. This is combined implementer contract/Ponytail self-review, not an independent review.

---

# C4b

**STATUS: PARTIAL, resumed after the 11 October reboot.** The real x64 CL2
core loads the verified owner save in this client process and attaches to its
Lua root before context environments. The unchanged XML/Lua reaches a first
partial P2 HUD over an empty world. **24/125 in-game contexts complete cleanly**;
ToolTips is one separate clean support context. **C4 68 PASS / 3 FAIL /
13 NOT RUN of 84; M1 707/707 kept**, self-test PASS, original P2 hash kept.
This is implementer execution and self-review under 14a, not M2 acceptance.

## Four independent results

- Execution: PARTIAL. 126 total context attempts including ToolTips,
  29/105 paired chunks and
  192/393 includes complete.
  16/17 invoked callbacks complete;
  a caught failure with side effects is not clean initialization. There are
  2276 client call records, 274 diagnostic-bearing calls
  (including include propagation), and 895 diagnostics.
- Repeatability: two fresh processes on this exact executable have the same
  loaded state, full context ledger and all three frame hashes. Each triplet
  is stable and separated by at least 500 ms. Actual intervals are
  5.233, 5.240 s in the final run.
- Conformance: **NOT VERIFIED**. Independent owner-away Astra M2 reference,
  native T128/T129 phase, emission order, expected regions and translucent
  world/HUD compositing remain absent. No pixel PASS, masking or tolerance change.
- Coverage: nine explicit ID/version pairs, 1,339 frozen source identities,
  24 unresolved different-byte import names and 47 missing declarations.
  The 183-context specification is a conditional envelope, not the runtime
  denominator. Two deferred roots retain companion identities; 22 addin
  entrypoints are NOT RUN after the InGame include failure.

## Slices and actual continuation

| Slice | Implementation, rules and measured limit |
|---|---|
| 1 | C2-LOAD-25 and C4-LOAD: independent XML/Lua lookup; selected BaseGame/Expansion2 PC/Common and GameplaySkin roots; private explicit nine-mod activation, source hashes, alternatives and parent/creation ledger. Enabled is never substituted for Activated. Source winners needing registration order stay unresolved. |
| 2 | Public CL2 open/load/attach/close in the client, one copied CL2 Lua DLL, root attachment before contexts. Windows DLL-search path normalized. Fresh writable core DB/text copies preserve the frozen EXE metadata. Real Game/Map/Players/Teams are retained; DB/GameInfo/GameDefines/UI/Options/Locale/Events stay client-owned. Missing object/callback bridges remain explicit. |
| 3 | Eager resolved XML contexts, hidden children and actual shared VPUI context use the existing framework. ToolTips bootstraps separately; only two explicit DeferLoad roots delay execution. Ordered chunk/registration/error traces retain caught failures. Missing VPUI_loader bootstrap is NOT RUN because the public ABI does not connect InitLuaFramework to the client root. |
| 4 | Bounded C4-LOAD/STATE/MINIMAP providers: private registry queries, no-selection arity, loaded/view/state predicates and numeric unit icon lookup. Real core queries observe T128/player0/map166x118. Unsupported scratch-deal, minimap, non-null selection and newly reached providers throw diagnostics; no blanket nil/zero success. |
| 5 | Own zero-argument SequenceGameInitComplete then LoadScreenClose emissions; queue pump and scheduled update path instrumented. Only TechTree receives the first event and its include fails. No LoadScreenClose listener is delivered. Native notification production/transport, TopPanel/ribbon updates and initial EndTurn dirty handler are NOT RUN. Payload-vector delivery is a labelled post-producer fixture. |
| 6 | Screen-owned HUD render pass at physical 3834x2120, C2 geometry/text/texture/clipping, bounded C4-PROGRESS arithmetic and C4-TEXTBUTTON setup. Three captures, control tree, ownership and per-draw outcomes retained. World/minimap terrain/WorldAnchor pixels excluded by declared ownership; world empty. Progress raster and one missing font style fail explicitly. |
| 7 | Independent Python expectation comparison for all 84 C4 entries; exe receives inputs only. Actual PASS/FAIL/NOT RUN retained separately from unchanged 707 M1 vectors. All complete builds ran full M1/self-test/three-frame checks before core load. |
| 8 | Evidence, source/call/error frontier, repeated-load check, own previews, README/HANDOFF/REPORT and owner status updated. Reviewed interrupted open-questions edit completed with observed questions. Native acceptance remains an analyst/owner-away dependency. |

## Loaded state, events and visible controls

Final core load: 15.870387 s; repeated load: 14.042884 s.
Final private memory before/after load: 21,708,800 /
203,735,040 bytes; working set after load:
213,405,696 bytes. Repeat private after load:
203,718,656 bytes. These are process samples,
not peak memory. Both attach-before-context and close-success are true.
Loaded state is T128, active player 0, map 166x118; no turn/order was issued.
No-selection, application state and absent world view describe this own client,
not proof of the original game's first-frame state.

The native trace records 15 entries and 15 returns across
10 registered bindings. The last is
Game.IsNetworkMultiPlayer from InGame.lua:27. Engine callbacks still use the
core's internal script state, as documented by CL2. The own lifecycle emissions
are candidate sequencing, never a historical T128 replay.

The final manifest has 38 included primitive/caption records:
{'DRAWN': 35, 'FAILED': 3}. DRAWN means its draw branch completed; it is not a
visibility, pixel-coverage or native-conformance claim. The frames show default
and partially initialized XML controls, including overlapping TopPanel text.

- `InGame/WorldView/MPTurnPanel`: `TurnTimeRoot` [DRAWN], `TurnTimeGridFrame` [DRAWN], `TimerCountDown` [DRAWN], `EndTurnTimerButton` [DRAWN], `EndTurnTimeMeter` [FAILED], `EndTurnTimeMeter_TurnEnded` [FAILED], `<unnamed Image>` [DRAWN].
- `InGame/WorldView/MiniMapPanel`: `ImageBottom` [DRAWN], `StrategicViewButton` [DRAWN], `MapOptionsButton` [DRAWN], `MiniMapGrid` [DRAWN], `MiniMapImage` [DRAWN], `<unnamed Box>` [DRAWN].
- `InGame/WorldView/ActionInfoPanel`: `EndTurnButton` [DRAWN], `EndTurnText` [DRAWN], `<unnamed Grid>` [DRAWN].
- `InGame/WorldView/InfoCorner`: `<unnamed Image>` [DRAWN], `PDButton` [DRAWN].
- `InGame/WorldView/DiploCorner`: `CornerAnchor_Espionage` [DRAWN], `<unnamed Box>` [DRAWN], `DiploButton` [DRAWN], `VassalButton` [DRAWN], `LeagueButton` [DRAWN].
- `InGame/TopPanel`: `TopPanelBar` [DRAWN], `SciencePerTurn` [DRAWN], `CultureString` [DRAWN], `FaithString` [DRAWN], `GoldPerTurn` [DRAWN], `HappinessString` [DRAWN], `GoldenAgeString` [FAILED], `UnitSupplyString` [DRAWN], `<unnamed Label>` [DRAWN], `MenuButton` [DRAWN], `CivilopediaButton` [DRAWN], `InternationalTradeRoutes` [DRAWN], `LuxuryResources` [DRAWN], `TourismString` [DRAWN], `InstantYieldsIcon` [DRAWN].

## C4 outcomes and next frontier

| Family | PASS | FAIL | NOT RUN |
|---|---:|---:|---:|
| C4-CORE | 0 | 0 | 6 |
| C4-EVENT | 10 | 1 | 2 |
| C4-LOAD | 7 | 0 | 1 |
| C4-MINIMAP | 3 | 1 | 4 |
| C4-PROGRESS | 23 | 0 | 0 |
| C4-STATE | 15 | 1 | 0 |
| C4-TEXTBUTTON | 10 | 0 | 0 |

The first runtime provider frontier is **UI.GetScratchDeal**, 67 failures,
starting at EUI_core_library.lua:42 in CivilopediaScreen. C4-STATE-04 requires
a real core-pushed Deal; the supplied five-function ABI has no bridge. The
next reached gaps are minimap metadata/resource, DoAutoSize,
Modding.GetActivatedMods and Network.GetSynchRandSeed. XML-only declaration
files, Shared/UI eligibility, different-byte source order, invalid XML
attribute recovery, instance templates and control raster remain contracted
UNKNOWNs. Exact paths and questions are in
[c4b-open-questions](../client/spec/c4b-open-questions.md).

- `C4-CORE.null-city` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-CORE.null-unit` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-CORE.null-plot` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-CORE.null-deal` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-CORE.registered-owners` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-CORE.cl1-not-hud-proof` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-EVENT.init-body-waits` — FAIL: unchanged panel paired chunk failed: {"error":"include execution failed game/Assets/DLC/UI_bc1/Core/EUI_tooltips.lua","stage":"Lua top-level execution"}
- `C4-EVENT.rebroadcast-marks` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-EVENT.consumer-before-request` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-LOAD.hidden-infoaddict` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-MINIMAP.request-return` — FAIL: UNKNOWN minimap resource/metadata provider; no texture handle created
- `C4-MINIMAP.consumer-size` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-MINIMAP.payload-normal` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-MINIMAP.payload-unsigned` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-MINIMAP.payload-padding` — NOT RUN: required core/source/native producer path not yet available to this probe
- `C4-STATE.valid-unit` — FAIL: UNKNOWN CL2 selected-object push bridge (non-null selection)

## Hashes, repeat commands and retained failures

- client_exe: `34045100ca30a8ab465753e367a605b14ed198f2cd8e2360aac017265fd4dc90`
- civ5core64: `476f285caadc6b744e7cc2f7d3c8893d2a463602eb849aea1bf8ca28baef64dd`
- CvGameCore_Expansion2: `9f5c8e294cf8efce85912130b16f5321048ca44caf8ef7cd5446661bee0ec37f`
- r1_lua: `f858aac3217d95aa3fb228059032a5eacea198ae32dbc9e5c5ee8365a073be00`
- r1_lua_import_library: `251b9159cc22a7aa2495fc902da4741a0facb224a34fa1e62cc565cb217838cf`
- save: `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`
- M1_P2: `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`
- M2_P2: `f4ecd397273a86e4e67460bd112505063ff1f66947be954f5e147d9c2598e2c6`

Final run: `client\out\m2-resume11-verified`; repeat: `client\out\m2-resume11-verified-repeat`. Commands and exits
are in their `commands.json`; raw traces, trees and source manifests are
hashed in [evidence](../stand/evidence/c4b-m2.json). Own preview PNGs are under
ignored `host/work/astra/20261011-c4b/`; no game data or images enter git.
The README gives sequential reproduction commands. Runtime exit 2 records
the retained UI diagnostics; C4 exit 1 records the three actual failures.

The interrupted pre-reboot boundary step is **NOT RUN**. Resume started at
`a93f91f`; the original stop commit `430a84c` remains. The resumed uncommitted
questions were inspected before work and completed with actual observations.
Retained failed checkpoints: DLL load error126 (path separators fixed);
successful save load followed by localization hash mismatch (core-writable
copies separated); one build stopped before link because my previous test
process still held Lua DLL (process finished naturally, sequential retry);
one diagnostic-manifest attempt erased draw outcomes (read-only traversal
plus self-test and full regression rerun). None is relabelled PASS.
The DB investigation found 1,222 gameplay and 14 localization application
tables unchanged; only SQLite's sqlite_stat1 table differed. Private frozen
copies were restored from verified read-only inputs and remain unchanged.

Every completed M1 checkpoint below has 707 PASS / 0 FAIL, self-test exit0
and the same three M1 baseline frame hashes. Three private M2 option stores
and the explicit session registry also remain unchanged after both final runs.

| Checkpoint | Commands and actual exits | Executable SHA256 |
|---|---|---|
| m2-resume11-boundary | build:0, m1:0, core:1 | c8e4e2cddb54549064c0f2d42f4152020bbe96c1c928dbaf5df0732511674b36 |
| m2-resume11-final | build:0, m1:0, core:2 | 46d6fb15d636095e10e214efb4eb10d02d74a24c7cdf317c385971ce91eb6e08 |
| m2-resume11-hud | build:0, m1:0, core:2 | b75ed9e3a8ea44b70d0d4eabe8108ff2d99defd200f730562cab4abcc60431a0 |
| m2-resume11-observed | build:1 | NOT RUN: link not reached |
| m2-resume11-path | build:0, m1:0, core:1 | d52c580ff23e11dd9bb55d9348ecd73ff730fa49e3d6db1d259945e8b47f2f96 |
| m2-resume11-repeat | m1:0, core:2 | 46d6fb15d636095e10e214efb4eb10d02d74a24c7cdf317c385971ce91eb6e08 |
| m2-resume11-verified | build:0, m1:0, core:2 | 34045100ca30a8ab465753e367a605b14ed198f2cd8e2360aac017265fd4dc90 |
| m2-resume11-verified-repeat | m1:0, core:2 | 34045100ca30a8ab465753e367a605b14ed198f2cd8e2360aac017265fd4dc90 |

Memory gate this launch: 251 checks,
0 waits, minimum admitted 20830.324 MB,
threshold 6144 MB. Historical log: 344 checks,
40 waits of 60 s, nominal
2400 s. Interrupted waits are not asserted
to have completed. Log SHA256: `fca889e7941fd2eed5adb4d815ef51a72d5a6f92f6476bdc6343175971499450`.
No process was killed. Launch/deadline UTC:
2026-10-10T23:25:16+00:00 / 2026-10-11T04:25:16+00:00.

**14a and hard constraints complied:** no host/work/analysis access, Firaxis
binary inspection, original game, x86 engine, Computer Use, .env, downloads,
protected input edits, fixture/pin/reference changes, host implementation
edits, push or merge. Installed DATA was read through own loaders. Only own
worktree implementation/reports, ignored outputs and the explicitly authorized
main-worktree status path were written. Local commits only on codex/C4b.
Final review is implementer/Ponytail self-review, not independent acceptance.

Skipped/unavailable: native producer/object bridge, remaining source/raster
contracts and owner-away Astra acceptance. Risk: this stable partial HUD is
not a correct or complete playable HUD; blank world is intentional M2 scope.

---

# C5a

**STATUS: PARTIAL — first contract pass delivered; canonical M3 runtime acceptance remains unqualified.** ANALYST under mandate 14a, branch `codex/C5a`, base `ce74fdd3809e373035731e5686d719703670c3b2`. The implementer C5b receives **client/spec only**. No client or core implementation is included.

The [acceptance contract](../client/spec/m3-turn-contract.md) separates loading Post T128 (L128), original-game resume to T129 (R129), and one human turn ending at T130 (H130). The CL0 script selects Rome's Library and fortifies two Warriors and the Pathfinder. Committed CL3 `b798d5e7ddbf5ac3626627cd7296bf846db732ee` provides a separately reported resume/full-turn/standalone result with a different Forge/move/skip script; C5a did not execute it and does not substitute it for this acceptance.

| Deliverable / check | Result and limit |
|---|---|
| [Actions](../client/spec/m3-turn-actions.json) | 109 semantic groups: 88 2D-complete / 21 world-dependent. Conditional offers require the real runtime census. |
| [Command mapping](../client/spec/m3-command-map.json) | 205 entry-point/variant rows: 15 bounded mappings, 176 ABI-gap rows in 12 shared groups, 6 client-provider and 8 map-provider rows. DLL bindings and executable providers remain distinct. |
| New C5 families | COMMAND, INPUT, SELECT, TURN, EVENT, DIRTY, POPUP, NOTIFY; 60 rule groups: 40 CORPUS, 1 DATA, 11 BINARY, 8 UNKNOWN. 52 bounded resolved groups are not whole-family conformance. |
| [Turn flow](../client/spec/m3-turn-event-flow.md) | Native records, named Lua transport shapes, source-order edges, Lua-origin emissions and lifecycle are separated. Producer mapping, native scheduling/coalescing and several lifecycle fields remain Q01–Q12. |
| Vectors | 156 new; default 42 families / 947 schema-reference PASS. 42-set / 40-rejection self-test PASS. Original 791 default vectors unchanged. |
| 3D regression | 8 families / 303 schema-reference PASS; 8-set / 27-rejection self-test PASS; all 303 unchanged. No 3D behavior executed. |
| Original-client static analysis | Eight UI area IDs, eight bounded Ghidra passes, 172 named private outputs. No native addresses/code in the specifications. |
| Memory gate | Eight checks before headless runs, minimum free commit 21,782.34765625 MiB; threshold 6,144 MiB; waits 0; Java heap at most 3G. All headless runs finished; no monitor started or left running. |

The [C5b handoff](../client/spec/c5b-handoff.md) orders work on top of C4b. The canonical dependencies are fortify, inbound core-facing UI selection/focus/mode state, notification activation/dismissal and exact production queue flags. No raw DLL mutation or skip alias qualifies as player_v1 input. Autosave capture, synchronous GameEvents ownership, popup conversion and animation acknowledgements also remain explicit integration/measurement gates. [Questions](../client/spec/c5a-unresolved.md) contain twelve bounded Astra proposals. The strategic-view scope delta is documented separately without deciding the owner's pending map choice.

[Provenance](../client/spec/c5a-provenance.md) and [source identities](../client/spec/c5a-source-identities.json) preserve corpus, binary-area, committed CL3 and protected-save identities. Saves were hash-only inputs; no parse or load. No game, engine, client or launcher launch; no builds, downloads, live-memory reads, installed-file/source/fixture/pin/reference changes, push or merge. Only the permitted vector registry plus requested HANDOFF/REPORT reporting exceptions supplement new specification files. Analysis artifacts stay ignored. The owner's explicitly requested external pipeline status lists local commits and final checks.

Schema-check execution is PASS. Native repeatability, original-client conformance and runtime M3 action/event coverage are NOT RUN by C5a. This is an analyst self-review, not an independent runtime acceptance.

---

# C6a

**STATUS: PARTIAL for native strategic-view compatibility; the first ANALYST
contract pass is delivered.** Decision 14a, branch `codex/C6a`, launch base
`f698c3c972a40a847ce56b9a568712c413920ee6`. C6b receives `client/spec` only.
No original game, engine, launcher, live-memory inspection or RenderDoc was
run. This is the authoritative M3 map line under decision 62; C5a owns the
map-free turn/session and C4b owns its implementation.

Deliverables: [strategic contract/P2 regions](../client/spec/sv-contract.md),
[hashed asset closure](../client/spec/sv-assets.json),
[family index](../client/spec/sv-contract-families.md),
[CL3 command map](../client/spec/sv-command-map.json),
[ordered C6b handoff](../client/spec/c6b-handoff.md),
[open gates and exact A6 frame/draw/state plan](../client/spec/c6a-unresolved.md),
[provenance](../client/spec/c6a-provenance.md).

- Seven new C6 families, 67 rules: 31 CORPUS, 3 DATA, 20 BINARY, 13 UNKNOWN;
  no new CORPUS-public/MEASURED rules. All 54 resolved rules have vectors.
- Strategic suite **225 vectors**, self-test 7 sets/23 rejection cases PASS;
  default **791** and 3D **303** schema/reference vectors pass with their
  self-tests. All 84 existing contract/vector files remain byte-identical.
  [Validation receipt](../client/spec/c6a-vector-validation.json).
- Actual vector behavior, native repeatability and pixel acceptance are
  **NOT RUN**. P2 now declares the whole strategic client composite,
  including map/minimap, anchors/help and translucent HUD, with unchanged
  M1/M2 tolerances and presealed regions. No reference-as-background shortcut.
- DATA: ArtDefine_StrategicView has 274 modded rows, 170 in base core.
  Terrain/Feature/Resource/Improvement/Unit are the five categories; no
  Route/City/Border/Fog rows. Candidate closure is **415 files / 20,016,423
  bytes**, including **337 DDS / 17,513,584 bytes**, 12 containers, 296
  requests, zero missing names; DXT5 328 / DXT1 7 / BGRA8 2. Runtime mount
  winners/residency and generated GPU surfaces remain open.
- Command map: **52 routes**, **3 mapped / 26 command ABI gaps**, 12 local,
  4 unresolved local, 5 core-read and 2 C5-delegated routes; four additional
  engine-provider requests. CL3 commit `b798d5e7ddbf5ac3626627cd7296bf846db732ee`
  is pinned and provisional until merged. No direct mutable-Lua fallback.
- Native static work: **20 published evidence areas**, eight target batches,
  125 visits / 124 unique locations plus project-identity audit. Counts
  include exploratory/documentation helpers, not complete behavior coverage.
  Arithmetic/options/art/partial layer order are bounded; GPU, picking,
  retained fog, stacking and event scheduling remain explicit capture gates.
- Memory: **9 gates, 0 waits**, minimum free commit **21,612.609375 MiB**,
  threshold 6,144 MiB, MAXMEM 3G; no kills/monitor left running. Final
  **302/302** original file identities match, including both saves.
  [Input receipt](../client/spec/c6a-input-verification.json).
- A6 analysis directory was absent at the final static-pass check; zero
  runtime captures used. P0 request is a complete strategic frame/draw packet,
  three P2 PNGs and independent reload; further states cover toggles, fog,
  camera/wrap, overlays, anchors, picking and preview-only modes. Fable backs
  up/restores saves and records the game's own autosaves per A5.

No changes to client/src/out, host implementation, other worktrees' code,
game/mod/save/launcher inputs, fixtures, pins, reference bundles or vp-src;
no `.env` read. Only new spec files, additive validator registry and the
requested HANDOFF/REPORT documentation were changed. Local four-deliverable
commits only; full commit IDs and limits are in the owner-requested
`C:\Dev\_Personal\_Mods\civ5\host\work\pipeline\C6a\impl-status.md`.
No push/merge or download. Combined scope/Ponytail self-review completed;
this is not an independent review or native acceptance.

---

# S1c

**STATUS: DONE for authorized S1c implementation and deterministic accounting.** All 303 actual vectors PASS, zero FAIL/ERROR/SKIP. Scene audit and eight prescribed/diagnostic cells PASS. Final formal EXE repeats 303/303 and an identical heavy P2 PNG from its new directory. P2 small 0/90/180 and heavy 0 were visually inspected. S1d campaign NOT RUN; stack NO DECISION. No native full-map or full M1 acceptance claim.

| Result | Observed evidence |
|---|---|
| Scene | Small/heavy at physical P2 and 1080p; 50 distinct heavy poses and all observed stock skin staging palettes matched CPU; exact Vulkan GPU primitive totals 76,274 / 2,502,244. Strict UNORM pipeline/readback verified. |
| BV1 kept | Source/build.py unchanged; original 189 PASS / 1 known promotion FAIL, 728 loader PASS, 104 DDS PASS / 13 UNSUPPORTED. Same partial provider/menu boundary. |
| Cold / no-op / incremental | 3 / 5 / 5 successful builds, -j 2; medians 1080.719 / 0.941 / 39.278 s. No-op compiles none; increments compile own crate only; scene source timestamp restored. |
| Code | 4,012 new nonblank lines: 3,339 native/shader + 673 Python. Reused unchanged 1,139; whole own footprint 5,151. Materialized generated text 420 bytes / 18 lines, separate. |
| Size / dependencies | EXE 121,854,464 bytes including 54,094,186 embedded COFF symbol/name bytes; external debug files zero. No application DLL; installed Vulkan/NVIDIA runtime separately inventoried. 301 selected Windows packages, 419 locked including own; only PBR/mikktspace added. |
| Gates | 413 resumed checks, zero waits, minimum 18,173.516 MiB. Pre-reboot 19 declared 60-second waits, last completion unverified. |

All smoke/build performance observations are **NOT VALID — interference**. D3D12 small PNG equals Vulkan; D3D12 GPU queries unavailable. First-correct-Present/GPU-fence startup, actual queue depth/present blocking and attributable GPU residency remain for S1d. All eight native UNKNOWNs remain; fully visible fixed camera gives limited culling coverage. Blending/retargeting/LOD are not exercised.

The first third-cold build failed on a full C: drive after 1210.474 s. Its log/result remain; a new empty uncompressed target completed the third successful cold build. Automatic review rejected deletion of obsolete own objects (`blocked by policy`). Separate reversible recovery compressed inactive own Rust archives: all 1,209 hashes unchanged, no deletion, no EXE/DLL or directory-flag changes. Larger machine-wide free-space recovery is not attributed to that operation.

Role 14a COMPLIED: no private analysis, S1b branch/worktree, Firaxis binaries, third-party Granny reader, .env, Civilization/GameCore engine or Computer Use. Only own targets and own child metadata; installed inputs read by own loaders. No fixture/pin/reference/other-worktree edits beyond the exact requested owner status. No push/merge. Combined implementation/Ponytail self-review, not independent acceptance. Per-vector actual hashes, build commands/raw attempts, URLs/checksums, code lists, screenshots/hashes and limits: [README](../client-bevy/S1-README.md), [evidence](../stand/evidence/s1c-bevy-scene.json), [questions](../client-bevy/S1-OPEN-QUESTIONS.md).

# C3g

**STATUS: DONE for the declared-profile provider checkpoint.** **45/45 complete; 707 PASS / 0 FAIL / 0 NOT RUN**, all 707 actual outcomes in 27 families. Owner M1 acceptance, Astra MEASURE-C2E-SOURCES/PIPELINE/BC1 and pixels remain **NOT VERIFIED**. This is implementer execution and self-review under decision 14a, not independent native acceptance.

All 45 top-level chunks complete, all 96/96 includes complete in their paired environments, and all 47/47 invoked callbacks complete across 42 contexts. ToolTips is a separate completed, initialized, diagnostic-free support context with zero callbacks/includes. MainMenu shown and RestoreUI complete using the declared explicit fixture event pump; native frame scheduling is NOT RUN.

Diagnostic-free contexts: **41/45**. The inherited EULA `Locale/XML.String` diagnostic and 12 newly reached `Text.inline_icon_alignment` diagnostics (four per hidden S/M/X map route, MEASURE-C2C-TEXT mixed-font baseline/wrap/truncation) remain explicit. Provider failures: **0**; unresolved includes: **0**. Screenshot exit 2 records those text diagnostics and is not reported as a diagnostic-free run. No draw, clip, caption, style-resolution, geometry, texture-sampling or pixel-expectation code was changed.

## Handoff execution

| Step | Implementation / rules / actual continuation |
|---|---|
| 1 | Preserved declared Expansion2/PC mounts, DB copies and C3c cold profile; fresh unchanged chunks/includes in the original 45-route postorder. Every map route retains all 29 rows. `c3g_check.py` retains each build/vector/self-test/closure/frame checkpoint. |
| 2 | C2-DB-15–17, GAMECORE-exposure-15–16: shared SQLite REAL delivery stays double in Query/GameInfo; no float32 narrowing or decimal rounding. Rome-default-colors and minor-colors-swap PASS; all 12 GAMECORE vectors PASS at unchanged 1e-9 comparator. |
| 3 | OPTIONS-menu-15–20: eager SMTP cache setter stores presence only, returns zero values; getter returns empty/public mask. Setter traces redact arguments; no credential store read, export, log or persistence. Actual unchanged ValidateSmtpPassword and initialized named Label palette application; :1394–1397, all 58 cached getters and :1677–1695 setup complete. No commit/save. |
| 4 | GAME-menu-15–24: own bounded v7/11/12 Civ5Map DATA reader, nine fields, initialized world/speed/era/victory mapping, one nil for unreadable and zero values for Lua. 14 map DATA fixtures and 84 truncation assertions execute. S/M/X :217–395 continuations complete: 29 listed rows each, unchanged Map_Sizes filter excludes six Earth rows before preview, five file previews and 18 Lua zero-result calls each. No listing row was removed by a provider. |
| 5 | MOD-menu-22–29: scalar/batch CanEnableMod computes 0..5 from enabled pairs and read-only relationship DATA; duplicate, version/dependency, blocked and exclusivity precedence. Actual v22 candidate gets status 2 against enabled v25; batch third field ignored. InstalledPanel completes through :910. Missing needed eligibility/cyclic relations remain explicit errors, never invented entitlement. |
| 6 | ENV-19–24: cold GameTypes, GameStateTypes and key aliases; existing parent Context GetID. Both L1/L2 unchanged LoadMenu chunks complete through :729; hidden show handlers return before cloud/current-game/save work. No owner's save files enumerated/read. |
| 7 | Full actual vector accounting recomputes comparisons from results, requires all IDs, rejects stale outputs and hashes current build/profile/frames. Fresh 45-route ledger, include/provider traces, memory log and separate ToolTips record are retained. Final repeat on unchanged executable passes. |
| 8 | Declared-profile checkpoint COMPLETE: 45/45 + 707/707 actual PASS + no hidden unknown provider. Owner native/source/GPU/pixel acceptance remains NOT VERIFIED. |

## Verification and retained failures

| Checkpoint | PASS / FAIL / NOT RUN | Actual result objects / execution errors | Complete | Diagnostic-free | Self-test |
|---|---|---|---|---|---|
| step1 | 648 / 59 / 0 | 653 / 54 | 38/45 | 37/45 | PASS |
| step2 | 653 / 54 / 0 | 654 / 53 | 38/45 | 37/45 | PASS |
| step3 | 658 / 49 / 0 | 658 / 49 | 39/45 | 38/45 | PASS |
| step4 | 682 / 25 / 0 | 682 / 25 | 42/45 | 38/45 | PASS |
| step5audit | 700 / 7 / 0 | 700 / 7 | 43/45 | 39/45 | FAIL (retained) |
| step6 | 707 / 0 / 0 | 707 / 0 | 45/45 | 41/45 | PASS |
| step7 | 707 / 0 / 0 | 707 / 0 | 45/45 | 41/45 | PASS |

Every successful build was followed by all 707 vectors, self-test, context ledger and a P2 triplet. Step 5 initially stopped after its self-test failed because an inherited test injected a ready `can_enable_mod_statuses` value. `step5audit` reran that same binary and retained the failing self-test plus full closure/frame results. Commit 677370c replaces the injected status with an actual missing-dependency input; step 6 and final step 7 self-tests pass. This failure is retained in logs/evidence, not overwritten.

Final tool tests: **49 PASS**. Schema/references: 27 families / 707 vectors PASS; validator self-test: 27 synthetic family sets and 34 rejection cases PASS. Schema validation is separate from the 707 actual behavior outcomes. Final combined implementation/Ponytail review checked connected provider callers, DATA bounds, redaction, unchanged comparator/expected values and rendering scope; it is self-review.

## DATA, artifacts and hashes

- Executable SHA256: `4717dabc696a761b60f0e32e296b1407fa1c91de73ece6169a457132d5edacbc`.
- P2 3834×2120, logical 1917×1060: all three final frames `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`, byte-identical to C3f; every earlier C3g checkpoint also matches. No visible menu-content change and no rendering compensation.
- Declared profile SHA256: `9ae8b1ccb8e6c26987fdf551fe5755e5d842c2a6518afd3bb1affeda75ca6c43`; name `C3c-debug-snapshot-runtime-fixture-v1`; owner parity NOT VERIFIED.
- Frozen vector Debug SHA256: `d8a50c5a386b3c650791d15fb336af2aaa657e704ec8ca3076d54df77dea49bd`; runtime Debug SHA256: `0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c`. Drift is expected and reported; frozen copies/expectations were not edited.
- Retained Mods DB SHA256 `ca97ef5ad26ea3dea40e0b76f5d79e983576bbd2c74c7a5c90f38e9dc0ebb9bb`; recorded live source `2c955b0c34cb65d3fe8c3f16091d935697d4c2df37eec05c6429cb323dd71d44`. Retained profile DATA remains explicit.
- Regenerated `client/out/m1-providers.json`, `m1-missing.json`, `m1-contexts.json`, `m1-tree.json`, Lua/include/effect diagnostics and `client/out/vectors/*.json`. Per-step logs and snapshots: `client/out/c3g/`; binaries, DATA and PNGs stay ignored.
- Bounded committed evidence: [c3g-m1.json](../stand/evidence/c3g-m1.json); all outcome IDs, family counts, source/output hashes, complete route/include ledger, memory log identity and checkpoint histories.

## Memory gates and role boundary

Free-commit threshold 6144 MB was checked before every compiler/linker invocation and before runtime shader compilation: **167 checks, 0 waits**, minimum admitted **6566.171875 MB**, nominal wait time 0 s, processes killed 0. Log SHA256 `df9950a817eadc3cb2f923bc0f6089dab4228843b87f1eb6c134f0cbaf572682`. All compiler/linker checks and shader checks are retained separately in the JSONL log.

**14a COMPLIED.** No `host/work/analysis/**`, Firaxis EXE/DLL inspection, `.env`, game/engine run, Computer Use or download. Game DATA was read through own loaders. Installed game/mods/saves/launcher, fixtures, pins, reference bundle, vp-src, main and other worktrees were not modified. Only explicitly authorized external write: `C:\Dev\_Personal\_Mods\civ5\host\work\pipeline\C3g\impl-status.md`. Work and local commits are on `codex/C3g` from `3e6c423774141578331d4344db15ef2de844a48a`; no push/merge. Only spec write: [c3g-open-questions.md](../client/spec/c3g-open-questions.md).

## Next frontier and limits

No eager provider frontier remains. The next deferred paths are InstalledPanel :454 update/workshop/install callbacks; LoadMenu show :683 cloud, :685 current-game controls and :686 save listing/headers; Options apply/default/audio/language commits and map-selection PreGame mutations. These are **NOT RUN**. Native profile/cache/malformed-input parity and C2e source/GPU/pixel acceptance remain **NOT VERIFIED**. The new hidden text diagnostics are recorded as C3g-01 without guessed rendering behavior.

## Per-route ledger

Includes and callback counts below are completed counts; no failed include or invoked callback remains. Diagnostic labels are preserved in the evidence, not conflated with completion.

| Route | Top-level | Complete | Diagnostic-free | Includes | Callbacks |
|---|---|---|---|---|---|
| `FrontEnd/LegalScreen` | yes | yes | yes | 0 | 0 |
| `FrontEnd/MainMenu/OptionsMenu_FrontEnd` | yes | yes | yes | 0 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/LoadGameScreen` | yes | yes | yes | 8 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/LoadTutorial` | yes | yes | yes | 1 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen/SelectCivilization` | yes | yes | yes | 5 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen/SelectGameSpeed` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen/SelectDifficulty` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen/SelectMapType` | yes | yes | no | 4 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen/SelectMapSize` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen/SetCivNames` | yes | yes | yes | 0 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen` | yes | yes | yes | 5 | 1 |
| `FrontEnd/MainMenu/SinglePlayerScreen/ScenariosScreen` | yes | yes | yes | 1 | 2 |
| `FrontEnd/MainMenu/SinglePlayerScreen` | yes | yes | yes | 0 | 1 |
| `FrontEnd/MainMenu/MultiplayerSelectScreen` | yes | yes | yes | 1 | 2 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/InstalledPanel` | yes | yes | yes | 1 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModdingGameSetupScreen/SelectCivilization` | yes | yes | yes | 5 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModdingGameSetupScreen/SelectGameSpeed` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModdingGameSetupScreen/SelectDifficulty` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModdingGameSetupScreen/SelectMapType` | yes | yes | no | 4 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModdingGameSetupScreen/SelectMapSize` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModdingGameSetupScreen/SetCivNames` | yes | yes | yes | 0 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModdingGameSetupScreen` | yes | yes | yes | 5 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom/ModdingScenarioSetupScreen/SelectCivilization` | yes | yes | yes | 5 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom/ModdingScenarioSetupScreen/SelectGameSpeed` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom/ModdingScenarioSetupScreen/SelectDifficulty` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom/ModdingScenarioSetupScreen/SelectMapType` | yes | yes | no | 4 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom/ModdingScenarioSetupScreen/SelectMapSize` | yes | yes | yes | 3 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom/ModdingScenarioSetupScreen/SetCivNames` | yes | yes | yes | 0 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom/ModdingScenarioSetupScreen` | yes | yes | yes | 5 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom` | yes | yes | yes | 1 | 0 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/LoadGameScreen` | yes | yes | yes | 8 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer` | yes | yes | yes | 1 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingMultiplayer` | yes | yes | yes | 1 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu` | yes | yes | yes | 1 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser` | yes | yes | yes | 1 | 1 |
| `FrontEnd/MainMenu/ModsEULAScreen` | yes | yes | no | 0 | 1 |
| `FrontEnd/MainMenu/Other` | yes | yes | yes | 0 | 1 |
| `FrontEnd/MainMenu/JoinScreen` | yes | yes | yes | 0 | 2 |
| `FrontEnd/MainMenu/PremiumContentScreen` | yes | yes | yes | 1 | 1 |
| `FrontEnd/MainMenu/DedicatedServerScreen` | yes | yes | yes | 0 | 1 |
| `FrontEnd/MainMenu` | yes | yes | yes | 1 | 3 |
| `FrontEnd/FrontEndPopup` | yes | yes | yes | 0 | 0 |
| `FrontEnd/ExitConfirm` | yes | yes | yes | 0 | 1 |
| `FrontEnd/ContentSwitch` | yes | yes | yes | 0 | 1 |
| `FrontEnd` | yes | yes | yes | 0 | 1 |

ToolTips: separate support context, top-level/complete/initialized/diagnostic-free yes; includes 0, callbacks 0; excluded from 45.

## Local implementation commits

- `161cf4d82b2f740df7b39251be06782aa71d62ea` C3g step 1: preserve profile and audit each fresh provider checkpoint
- `d4f7c0a3b116d01e94600ffc06fc6b563a2ea692` C3g step 2: deliver SQLite REAL to Lua without float32 narrowing
- `0186aa719ed5d79d5e74d08137c7ac798bc0b2c8` C3g step 3: complete eager SMTP cache and named label palette providers
- `455b666653ebffcd3764ca1a8302d06e3f602f9f` C3g step 4: decode bounded Civ5Map DATA and compute menu previews
- `f10e2ca5f324d7a33df3b04d7bafb6c38da91080` C3g step 5: compute read-only mod eligibility with status precedence
- `677370cb9bcce75af068b7bd6cf69955283cdb63` C3g step 5: exercise computed dependency status in inherited self-test
- `af4acc329c506e853a1c8db43116b6fc74a97208` C3g step 6: install cold menu enums and execute both hidden LoadMenu routes
- `688e58264cc7f45e0c9e5f6673973f6d66084a2d` C3g step 7: audit fresh behavioral outcomes, closure traces and memory gates
- `8fa799eaab0f425387a4e81cf65a302a3c3c243d` C3g step 7: select the most recent checkpoint regardless of directory name

The final documentation/evidence commit is additionally listed in the owner status after it is created.

# CL2

**STATUS: DONE for the requested CL2 engine deliverables.** Native caller-state
probe and two-cycle lifetime: **PASS**. R11 available-value comparison: **34/34
PASS**; fresh host comparison: **42/42 PASS**. R11 reference coverage is **PARTIAL**
because four requested values per save were not recorded historically. Unchanged
VP/EUI HUD acceptance and M3 through the client are **NOT RUN**. Deep registration
allocation failure remains **FAIL**, exit 78; this is not a fully recoverable engine.

## Library and client contract

`host/core/civ5core64.h` exposes `civ5core_open`, `civ5core_load_save`,
`civ5core_lua_attach`, `civ5core_last_error`, `civ5core_close`. A successful open
returns a nonzero numeric generation; other operations return 1/0. The game
directory is the private x64 DLL bundle. Gameplay/text databases and saves are
copies. One core and one caller Lua state may be live; all use belongs to the
opening OS thread. The caller uses the shared `r1_lua.dll`, attaches to its root
before creating in-game context environments, and closes Lua before the core.
Close refuses a live attached state. Closed handles, including a previous
generation while a replacement core is open, are refused. Repeat attachment to
the same live state is idempotent; an independent second state is refused.

The DLL compiles the existing host adapters and the same VP objects. Native
`RegisterScriptLibraries` produces `Game`, `Players`, `Teams`, `Map`, enums and
other gamecore libraries. Registration replaces caller fixture proxies and
preserves caller `UI`/`Locale`/`Events`. This does not implement the executable UI
framework. Client files were read only. Integration and the M3 boundary are in
[`core/README.md`](core/README.md).

No VP patch was added. All **17 x64 patches pass in their original order**, with
unchanged hashes. The checker also applies 11 x86 source patches, without any
x86 execution. Common host fixes close the zlib module reference, release
validation interface wrappers/locks, reset the persistent journal after all
destructors, and centralize log ownership until after VP detach. The normal EXE
still builds; its whole initial/final snapshot files are **byte-identical** to
the archived pre-library host on both owner saves (four comparisons). Fresh
normal/reference-host snapshots and observations also match byte for byte.

## Owner save values

The probe owns its Lua state, loads only copies under `host/work/cl2/`, and runs
`host/cl2_probe/hud.lua`. A separate reference executable uses the normal host
load path plus read-only Lua readback for fields missing from its usual JSON.
R11 raw snapshot/observation artifacts were followed from the recorded evidence
and hash-verified. No missing reference was filled with an expectation.

| Value | T128 | T139 | Fresh host | R11 |
|---|---|---|---|---|
| `turn` | 128 | 139 | PASS/PASS | PASS/PASS |
| `active_player` | 0 | 0 | PASS/PASS | PASS/PASS |
| `player_name` | Augustus Caesar | Augustus Caesar | PASS/PASS | NOT RECORDED/NOT RECORDED |
| `civilization_short` | Rome | Rome | PASS/PASS | NOT RECORDED/NOT RECORDED |
| `civilization_type` | CIVILIZATION_ROME | CIVILIZATION_ROME | PASS/PASS | PASS/PASS |
| `gold` | 62 | 232 | PASS/PASS | PASS/PASS |
| `gold_times100` | 6290 | 23230 | PASS/PASS | PASS/PASS |
| `num_cities` | 3 | 3 | PASS/PASS | PASS/PASS |
| `science` | 16 | 21 | PASS/PASS | NOT RECORDED/NOT RECORDED |
| `happiness` | 26 | 26 | PASS/PASS | PASS/PASS |
| `excess_happiness` | 96 | 84 | PASS/PASS | PASS/PASS |
| `team` | 0 | 0 | PASS/PASS | PASS/PASS |
| `tech_count` | 13 | 14 | PASS/PASS | PASS/PASS |
| `city_id` | 1174 | 1174 | PASS/PASS | PASS/PASS |
| `city_name` | Rome | Rome | PASS/PASS | NOT RECORDED/NOT RECORDED |
| `city_name_key` | TXT_KEY_CITY_NAME_ROME | TXT_KEY_CITY_NAME_ROME | PASS/PASS | PASS/PASS |
| `city_population` | 6 | 7 | PASS/PASS | PASS/PASS |
| `unit_id` | 1002 | 1002 | PASS/PASS | PASS/PASS |
| `unit_type` | UNIT_WARRIOR | UNIT_WARRIOR | PASS/PASS | PASS/PASS |
| `unit_x` | 68 | 68 | PASS/PASS | PASS/PASS |
| `unit_y` | 32 | 32 | PASS/PASS | PASS/PASS |

T128 copy SHA256: `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`.
T139 copy SHA256: `020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e`.
Both save hashes and both base database hashes match before/after. Gold is
reported both as the HUD integer and treasury hundredths. Team technology count
uses `GetTeamTechs():GetNumTechsKnown()`. City/unit selection is minimum native ID.

## Lifetime and cost

Final `probe-6`, PID 18472, performed **open/load/attach/close twice in one process**
(T128 then T139), with successful close/reopen and zero unsupported calls during
the normal run. Both native loaded-lock-depth samples are zero. The negative
controls cover attach before load, second core/state, wrong-thread close,
initial attachment allocation failure, close while Lua is live, stale generations,
and duplicate close. Caller-proxy replacement and retained UI are also asserted.

| Cycle | Open s | Load s | Close s | Private loaded bytes | Private closed bytes | Closed handles |
|---|---:|---:|---:|---:|---:|---:|
| T128 | 0.02333 | 19.986145 | 0.066242 | 195366912 | 26275840 | 131 |
| T139 | 0.028091 | 16.243553 | 0.080285 | 207290368 | 34213888 | 131 |

The second closed cycle retains **7,938,048 bytes (7.57 MiB)** above the first,
below the **16 MiB bound declared before measurement**. Closed handles remain
**131 → 131**. Initial private bytes were 1,069,056; final private bytes 34,283,520.
Initial handles were 63; final 132 includes the open result JSON. First-cycle
runtime retention is recorded, not claimed to be zero. These are private-commit
samples after attach/close, **not peaks**. Concurrent host validation can affect
timings. This two-cycle result does not prove unlimited leak-free use.

Earlier `probe-3` **FAIL** exposed three leaked FireWorks log handles; fixed and
retested. `probe-5` injected the 50th attachment allocation failure and terminated
with **78**, `FLua::Details::CCallWithErrorHandling.error ["not enough memory"]`.
That inherited deeper refusal remains **FAIL** and is preserved with its source,
binary hash and journal. The first allocation failure returns through `last_error`
in the final probe. Unsupported operations/assertions can still terminate the
client process. No success stub or guessed error result was added.

## Build, admission and evidence

Build used `--jobs 2`, 43 major civs, the full 173-TU private patched VP tree,
then common/core rebuilds reusing those VP objects. All compiler/linker runs and
all core loads used the 6144 MB free-commit gate: **448 real checks, 0 waits,
minimum 10640.890625 MB**. The exact PowerShell query and logs are in the evidence
and README. The unit test simulates a 60-second wait using mocked sleep; it is
excluded from real wait totals. No process was killed. Environment:
`CIV5_R1_JOURNAL_SUMMARY=2 CIV5_R1_JOURNAL_PERSISTENT=1 CIV5_R7_PERF=0`.

| Binary | SHA256 |
|---|---|
| `civ5core64.dll` | `476f285caadc6b744e7cc2f7d3c8893d2a463602eb849aea1bf8ca28baef64dd` |
| `CvGameCore_Expansion2.dll` | `9f5c8e294cf8efce85912130b16f5321048ca44caf8ef7cd5446661bee0ec37f` |
| `r1_lua.dll` | `f858aac3217d95aa3fb228059032a5eacea198ae32dbc9e5c5ee8365a073be00` |
| `r1_sqlite.dll` | `9cc534e18cb3bff76546aa8de370373b4cf5b82d6e188d845c6a4f5101818886` |
| `zlib1.dll` | `cb7ab3788d10940df874acd97b1821bbb5ee4a91f3eec11982bb5bf7a3c96443` |
| `cl2_probe.exe` | `fa980b2fe63ec623268de450515815d68884f4d6a3382e684afe006b5b6758c2` |
| `civ5host64.exe` | `78a32b34ca96447163d3e7cd5e461a32fcf87048f22729a6b5ad3e3b233bdb23` |
| `cl2_reference.exe` | `3d784569281070a5c6eb03867391e7d0f13094d57e16101e02b3822e8b7b2067` |

Machine-readable evidence: [`../stand/evidence/cl2-core-in-process.json`](../stand/evidence/cl2-core-in-process.json)
and [`../stand/evidence/cl2-lifetime.json`](../stand/evidence/cl2-lifetime.json).
The former is 93993 bytes. All private runtime binaries,
inputs, before/after identities, per-value comparisons, source patch order,
raw artifact hashes, timings, memory and failed attempts are recorded. System
DLL/WinSxS binary hashes are outside this bundle inventory. Seven pure tests pass:
`python -m unittest host.test_memory_gate stand.test_cl2_compare`.

Initial compilation attempts found a missing ignored version header, a missing
core link dependency and a VC90 terminate bridge; each was corrected and its
failed log retained. One reference relink failed because our own reference EXE
was still running; it was allowed to exit and the build retried. No downloads.
One scope deviation: the first six pure comparator tests used OS temporary
files; the test now creates them under this worktree and was rerun. No installed
game/mod/save, fixture, pin, reference bundle, `vp-src` or client file was changed.
The original game executable was never opened, inspected, patched or launched.
The only intentional write in the main worktree is the requested CL2 status.

M3 still needs `player_v1` commands, turn advancement, callback/event forwarding
from the internal script state to client contexts, observation/rejection guards,
and client save-v2 integration. Full HUD execution, cross-thread reopening,
core-DLL unload/reload, and long soaks are **NOT RUN**. This is bounded host/core
evidence, not original-client causality or full-game compatibility.

Final Ponytail self-review: the engine adapters are reused rather than forked;
new native logic is exercised by the probe, comparison/gate logic by seven tests.
The independent scoped review identified coroutine error protection and teardown
issues, which were corrected; the remaining FLua failure is explicitly retained.
# C3f

**STATUS: PARTIAL. P2: FAIL.** 648 PASS / 2 FAIL / 0 NOT RUN of 650; max 103, RGB RMSE 3.312341, 261563 pixels >2/255. All seven menu-label diagnostic offsets are zero; VersionNumber remains zero.

Step 1 re-executed all 45 eager routes: **38 complete, 37 diagnostic-free, seven incomplete; 96/96 includes and 40/40 invoked callbacks in 35 contexts**. No previously complete route regressed. Final counts are unchanged. ToolTips is a separate completed support context. Provider code paths and the two GAMECORE float32 color expectations/tolerance are unchanged; their disposition belongs to C2f.

| Handoff step | Contract implementation and limit |
|---|---|
| 1 | C2-LOAD-25–27: filter BaseGame plus one declared set/platform before existing priority/submount/import resolution. Expansion2/PC selects BaseGame MainMenu XML 24182a32…; record new eligible roots and closure separately. Common-art rank remains a declared fixture assumption. |
| 2 | C2-LAYOUT-10–14 and C2-STYLE-12: ordinary traversal has no parent-rectangle child clip; caller-owned NoClip, specialized Stack/ScrollPanel dispatch and scrolling origins; grid, creation-order children, then GridButton caption. Hidden/mouse-over suppression retained. |
| 3 | C2-LAYOUT-15, C2-TEXT-27–29, C2-SCALE-02/10: source-derived Grid/Stack/Exit geometry; GridButton caption uses its measured label and floored TextOffset. Exit remains directly anchored to Grid. Screen transform, anchor rounding and other button behavior retained; no per-label corrections. |
| 4 | C2-STYLE-13 and C2-TEXTURE-09–12: actual selected styles retain distinct 70/80 borders; verify existing omitted/explicit stretch and ignored TextureSize behavior. Texture/index identity and existing supported logical-edge clamp retained; source-absent detail stays absent. |
| 5 | C2-TEXTURE-13/14 and C2-SCALE-07/11–13: isolated BC1 reference decoder, smooth lookup and sample-center arithmetic. Runtime BC1 decode, shader, alpha/gamma/blend/output rounding unchanged. Reference arithmetic is not native GPU output; PIPELINE/BC1 remain open. |
| 6 | Full 650-vector audit, self-test, stable own P2 triplet, unchanged 45 A4c regions, hashes and labelled side-by-side/diff preview. Source/GPU UNKNOWNs and measured residuals prevent PASS. |

## Executed cycles

Every successful build ran all 650 vectors, client self-test and three own P2 frames, then c3d_measure on all 45 fixed A4c regions. Final step 6 repeats checks without rebuilding. All self-tests and triplet stability checks pass. Python tools: 49 tests PASS; contract schema: 650 vectors/27 families PASS; comparator/fixed-region self-tests PASS.

| Cycle | PASS / FAIL / NOT RUN | Full-frame max / RMSE / px>2 | Own frame SHA256 |
|---|---|---|---|
| baseline | 479 / 171 / 0 | 255 / 24.274441 / 577881 | `fda8f35d9b92d8f4da935186539bda9528dd94c2b2f49d5366d6e40b629dc6e7` |
| step1 | 492 / 158 / 0 | 241 / 11.786584 / 287346 | `6e706d261c0a21bf01af34bec04ecae0f3d98e417b1c4b7494085b713f4479bb` |
| step1b | 493 / 157 / 0 | 241 / 11.786584 / 287346 | `6e706d261c0a21bf01af34bec04ecae0f3d98e417b1c4b7494085b713f4479bb` |
| step2 | 560 / 90 / 0 | 103 / 3.312341 / 261563 | `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d` |
| step3 | 594 / 56 / 0 | 103 / 3.312341 / 261563 | `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d` |
| step3b | 594 / 56 / 0 | 103 / 3.312341 / 261563 | `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d` |
| step4 | 610 / 40 / 0 | 103 / 3.312341 / 261563 | `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d` |
| step5 | 648 / 2 / 0 | 103 / 3.312341 / 261563 | `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d` |
| step6 | 648 / 2 / 0 | 103 / 3.312341 / 261563 | `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d` |

## Fixed-region before/after

| Region | Fixed physical rectangle | Before max / RMSE / px>2 | After max / RMSE / px>2 |
|---|---|---|---|
| background | [0, 0, 3834, 2120] | 255 / 24.274441 / 577881 | 103 / 3.312341 / 261563 |
| logo | [2574, 0, 1260, 400] | 103 / 7.495231 / 78863 | 103 / 7.495231 / 78863 |
| frame | [1434, 620, 968, 1008] | 255 / 65.455030 / 439313 | 103 / 7.058521 / 140394 |
| SinglePlayerButton | [1598, 728, 640, 90] | 253 / 78.859715 / 15186 | 76 / 5.475479 / 7010 |
| SinglePlayerButton.label | [1598, 728, 640, 90] | 253 / 78.859715 / 15186 | 76 / 5.475479 / 7010 |
| MultiplayerButton | [1598, 818, 640, 90] | 252 / 65.254510 / 9490 | 85 / 3.366843 / 1230 |
| MultiplayerButton.label | [1598, 818, 640, 90] | 252 / 65.254510 / 9490 | 85 / 3.366843 / 1230 |
| ModsButton | [1598, 908, 640, 90] | 251 / 49.716205 / 6135 | 60 / 2.848900 / 669 |
| ModsButton.label | [1598, 908, 640, 90] | 251 / 49.716205 / 6135 | 60 / 2.848900 / 669 |
| OptionsButton | [1598, 998, 640, 90] | 251 / 55.094607 / 7696 | 60 / 2.773909 / 665 |
| OptionsButton.label | [1598, 998, 640, 90] | 251 / 55.094607 / 7696 | 60 / 2.773909 / 665 |
| OtherButton | [1598, 1088, 640, 90] | 245 / 48.315992 / 6605 | 60 / 2.739030 / 662 |
| OtherButton.label | [1598, 1088, 640, 90] | 245 / 48.315992 / 6605 | 60 / 2.739030 / 662 |
| ExpansionRulesSwitch | [1598, 1178, 640, 90] | 251 / 40.007582 / 4699 | 60 / 2.813848 / 664 |
| ExpansionRulesSwitch.label | [1598, 1178, 640, 90] | 251 / 40.007582 / 4699 | 60 / 2.813848 / 664 |
| ExitButton | [1598, 1418, 640, 90] | 248 / 61.078290 / 11856 | 89 / 5.439660 / 4509 |
| ExitButton.label | [1598, 1418, 640, 90] | 248 / 61.078290 / 11856 | 89 / 5.439660 / 4509 |
| VersionNumber.label | [1854, 2072, 128, 24] | 2 / 0.633621 / 0 | 2 / 0.633621 / 0 |
| topframe.dds | [1406, 422, 1024, 256] | 235 / 68.345082 / 114806 | 101 / 8.043278 / 71674 |
| bottomframe.dds | [1406, 1402, 1024, 256] | 255 / 67.070684 / 139273 | 103 / 9.039337 / 54381 |
| topframe_MainMenu_Detail.dds | [1408, 640, 928, 64] | 235 / 96.264747 / 57136 | 89 / 8.387704 / 17056 |
| WindowTrimLeft.dds | [1470, 710, 164, 792] | 255 / 66.214482 / 99543 | 83 / 9.428105 / 31179 |
| WindowTrimRight.dds | [2204, 710, 164, 792] | 254 / 66.378083 / 97439 | 89 / 9.628570 / 31265 |
| bar300x2.dds | [1618, 816, 600, 2] | 92 / 3.241527 / 8 | 1 / 0.317980 / 0 |
| bar300x2.dds | [1618, 906, 600, 2] | 1 / 0.307318 / 0 | 1 / 0.307318 / 0 |
| bar300x2.dds | [1618, 996, 600, 2] | 1 / 0.250555 / 0 | 1 / 0.250555 / 0 |
| bar300x2.dds | [1618, 1086, 600, 2] | 1 / 0.328295 / 0 | 1 / 0.328295 / 0 |
| bar300x2.dds | [1618, 1176, 600, 2] | 1 / 0.333750 / 0 | 1 / 0.333750 / 0 |
| bar300x2.dds | [1618, 1416, 600, 2] | 195 / 19.004057 / 32 | 1 / 0.322318 / 0 |
| background.left | [0, 0, 1400, 2120] | 3 / 0.610804 / 2 | 3 / 0.610804 / 2 |
| topframe.above_grid | [1406, 422, 1024, 198] | 229 / 53.393587 / 59146 | 87 / 6.884755 / 42062 |
| separator-1.reference-position | [1618, 840, 600, 2] | 240 / 170.862037 / 1100 | 7 / 3.510342 / 488 |
| separator-2.reference-position | [1618, 930, 600, 2] | 239 / 168.788526 / 1100 | 7 / 3.509432 / 489 |
| separator-3.reference-position | [1618, 1020, 600, 2] | 238 / 168.254840 / 1100 | 7 / 3.509748 / 485 |
| separator-4.reference-position | [1618, 1110, 600, 2] | 240 / 164.695691 / 1097 | 7 / 3.505987 / 482 |
| separator-5.reference-position | [1618, 1200, 600, 2] | 241 / 166.289091 / 1100 | 7 / 3.503015 / 484 |
| separator-6.reference-position | [1618, 1424, 600, 2] | 238 / 160.803955 / 1128 | 7 / 3.503015 / 483 |
| SinglePlayerButton.label.ink-union | [1786, 760, 266, 53] | 253 / 124.897929 / 6472 | 1 / 0.307955 / 0 |
| MultiplayerButton.label.ink-union | [1803, 851, 231, 52] | 252 / 126.944789 / 6235 | 1 / 0.319389 / 0 |
| ModsButton.label.ink-union | [1863, 940, 111, 53] | 251 / 126.626717 / 3260 | 1 / 0.321038 / 0 |
| OptionsButton.label.ink-union | [1836, 1030, 164, 53] | 251 / 121.061187 / 4757 | 1 / 0.339414 / 0 |
| OtherButton.label.ink-union | [1860, 1120, 116, 53] | 245 / 121.590320 / 3638 | 1 / 0.340548 / 0 |
| ExpansionRulesSwitch.label.ink-union | [1886, 1210, 64, 53] | 251 / 120.255053 / 1757 | 1 / 0.331461 / 0 |
| ExitButton.label.ink-union | [1887, 1451, 64, 35] | 245 / 123.629716 / 1419 | 1 / 0.437798 / 0 |
| VersionNumber.label.ink-union | [1859, 2074, 121, 22] | 2 / 0.638917 / 0 | 2 / 0.638917 / 0 |

| Label | Before x,y,w,h | After x,y,w,h |
|---|---|---|
| SinglePlayerButton.label | [0, -24, 0, 0] | [0, 0, 0, 0] |
| MultiplayerButton.label | [0, -24, 0, 0] | [0, 0, 0, 0] |
| ModsButton.label | [0, -24, 0, 0] | [0, 0, 0, 0] |
| OptionsButton.label | [0, -24, 0, 0] | [0, 0, 0, 0] |
| OtherButton.label | [0, -24, 0, 0] | [0, 0, 0, 0] |
| ExpansionRulesSwitch.label | [0, -24, 0, 0] | [0, 0, 0, 0] |
| ExitButton.label | [0, -8, 0, 0] | [0, 0, 0, 0] |
| VersionNumber.label | [0, 0, 0, 0] | [0, 0, 0, 0] |

## Nine discrepancy groups

| Discrepancy / region | Fixed physical x,y,w,h | Before max / RMSE / px>2 | After max / RMSE / px>2 |
|---|---|---|---|
| A4c-01 topframe.dds | [1406, 422, 1024, 256] | 235 / 68.345082 / 114806 | 101 / 8.043278 / 71674 |
| A4c-01 topframe.above_grid | [1406, 422, 1024, 198] | 229 / 53.393587 / 59146 | 87 / 6.884755 / 42062 |
| A4c-02 topframe_MainMenu_Detail.dds | [1408, 640, 928, 64] | 235 / 96.264747 / 57136 | 89 / 8.387704 / 17056 |
| A4c-03 bottomframe.dds | [1406, 1402, 1024, 256] | 255 / 67.070684 / 139273 | 103 / 9.039337 / 54381 |
| A4c-04 WindowTrimLeft.dds | [1470, 710, 164, 792] | 255 / 66.214482 / 99543 | 83 / 9.428105 / 31179 |
| A4c-04 WindowTrimRight.dds | [2204, 710, 164, 792] | 254 / 66.378083 / 97439 | 89 / 9.628570 / 31265 |
| A4c-04 frame | [1434, 620, 968, 1008] | 255 / 65.455030 / 439313 | 103 / 7.058521 / 140394 |
| A4c-05 separator-1.reference-position | [1618, 840, 600, 2] | 240 / 170.862037 / 1100 | 7 / 3.510342 / 488 |
| A4c-05 separator-2.reference-position | [1618, 930, 600, 2] | 239 / 168.788526 / 1100 | 7 / 3.509432 / 489 |
| A4c-05 separator-3.reference-position | [1618, 1020, 600, 2] | 238 / 168.254840 / 1100 | 7 / 3.509748 / 485 |
| A4c-05 separator-4.reference-position | [1618, 1110, 600, 2] | 240 / 164.695691 / 1097 | 7 / 3.505987 / 482 |
| A4c-05 separator-5.reference-position | [1618, 1200, 600, 2] | 241 / 166.289091 / 1100 | 7 / 3.503015 / 484 |
| A4c-05 separator-6.reference-position | [1618, 1424, 600, 2] | 238 / 160.803955 / 1128 | 7 / 3.503015 / 483 |
| A4c-06 SinglePlayerButton | [1598, 728, 640, 90] | 253 / 78.859715 / 15186 | 76 / 5.475479 / 7010 |
| A4c-06 MultiplayerButton | [1598, 818, 640, 90] | 252 / 65.254510 / 9490 | 85 / 3.366843 / 1230 |
| A4c-06 ModsButton | [1598, 908, 640, 90] | 251 / 49.716205 / 6135 | 60 / 2.848900 / 669 |
| A4c-06 OptionsButton | [1598, 998, 640, 90] | 251 / 55.094607 / 7696 | 60 / 2.773909 / 665 |
| A4c-06 OtherButton | [1598, 1088, 640, 90] | 245 / 48.315992 / 6605 | 60 / 2.739030 / 662 |
| A4c-06 ExpansionRulesSwitch | [1598, 1178, 640, 90] | 251 / 40.007582 / 4699 | 60 / 2.813848 / 664 |
| A4c-07 ExitButton | [1598, 1418, 640, 90] | 248 / 61.078290 / 11856 | 89 / 5.439660 / 4509 |
| A4c-08 logo | [2574, 0, 1260, 400] | 103 / 7.495231 / 78863 | 103 / 7.495231 / 78863 |
| A4c-09 background.left | [0, 0, 1400, 2120] | 3 / 0.610804 / 2 | 3 / 0.610804 / 2 |

## Vector families

| Family | PASS | FAIL | NOT RUN |
|---|---:|---:|---:|
| C2-AUDIO-menu | 9 | 0 | 0 |
| C2-DB | 16 | 0 | 0 |
| C2-DEFAULTS | 14 | 0 | 0 |
| C2-EDIT | 23 | 0 | 0 |
| C2-ENV | 27 | 0 | 0 |
| C2-EVENT | 14 | 0 | 0 |
| C2-GAME-menu | 8 | 0 | 0 |
| C2-GAMECORE-exposure | 10 | 2 | 0 |
| C2-INPUT | 10 | 0 | 0 |
| C2-INSTANCE | 24 | 0 | 0 |
| C2-LAYOUT | 91 | 0 | 0 |
| C2-LIFETIME | 6 | 0 | 0 |
| C2-LOAD | 44 | 0 | 0 |
| C2-LOCALE | 50 | 0 | 0 |
| C2-MOD-menu | 10 | 0 | 0 |
| C2-NET-menu | 7 | 0 | 0 |
| C2-OPTIONS-menu | 12 | 0 | 0 |
| C2-POPUP | 12 | 0 | 0 |
| C2-PREGAME-menu | 18 | 0 | 0 |
| C2-SCALE | 38 | 0 | 0 |
| C2-SCROLL | 15 | 0 | 0 |
| C2-STACK | 14 | 0 | 0 |
| C2-STYLE | 27 | 0 | 0 |
| C2-TEXT | 84 | 0 | 0 |
| C2-TEXTURE | 43 | 0 | 0 |
| C2-TIME | 6 | 0 | 0 |
| C2-TOOLTIP | 16 | 0 | 0 |

## Source/context and remaining gates

Step 1 re-executed all 45 eager routes: **38 complete, 37 diagnostic-free, seven incomplete; 96/96 includes and 40/40 invoked callbacks in 35 contexts**. No previously complete route regressed. Final counts are unchanged. ToolTips is a separate completed support context. Provider code paths and the two GAMECORE float32 color expectations/tolerance are unchanged; their disposition belongs to C2f.

**Open / NOT VERIFIED:** actual A4b post-activation sources/Common-art rank (MEASURE-C2E-SOURCES), native GPU BC1 precision, shader/sampler/blend/sRGB/output state and exact rounding (MEASURE-C2E-PIPELINE/BC1), native geometry/hit rectangles and AA-rim qualification. Seven incomplete contexts retain the Options SMTP-cache setter, real non-Lua map preview, nonempty CanEnableMod status and GameTypes exposure boundaries in C2f scope. Uninvoked navigation/input callbacks and any game/engine execution are NOT RUN. Zero of the nine discrepancy groups meets the strict plain-pixel limit throughout all its fixed regions; label-bound displacement alone is corrected. See client/spec/c3f-open-questions.md. Combined implementer/Ponytail self-review, not independent acceptance.

Frozen vector Debug DATA `d8a50c5a386b3c650791d15fb336af2aaa657e704ec8ca3076d54df77dea49bd` differs from runtime snapshot `0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c`. Main's hash-named DB copies were copied read-only into own client/out/data; c3c_profile regenerated the own Expansion2 profile. Drift was retained and reported; no snapshots or vectors were edited.

## Reproduction, memory and provenance

Evidence: `stand/evidence/c3f-m1-pixels.json` (hashes/metadata only, <=1 MiB). Progress: `client/out/c3f-progress.md`. Full fixed-region table: `client/out/c3f-final-tables.md`. Labelled preview: `host/work/astra/20261010-c3f/preview.html`; all PNGs remain ignored. The authorized A4b ref-1 is copied into three comparison inputs; this is not a new native stability capture. Comparison uses original physical pixels with no masks, registration or resampling; AA rim is not applied. Diagnostic threshold label bounds do not establish native logical/hit rectangles.

Memory gate: **238 checks, 209 admissions, 29 waits of 60 s** (1740 nominal seconds); minimum admission **6309.949219 MB**, threshold 6144 MB. Gate before every compiler/linker and runtime shader compile; no processes killed. Log SHA256 `12ef3a20e184675cd2ea64217abfa665d586519f7b6ec5e7a3efb0bd0e67712e`. Wait timestamps/free-commit values are preserved in evidence.

| Build cycle | client.exe SHA256 |
|---|---|
| baseline | `7969169a01d6f38843ee543883de504edcef79a697a7397fc51a6aa466cdd585` |
| step1 | `62df750733109b981ad87643b06be5df837eb1310df9325a15b7c152613395c7` |
| step1b | `4b9c75f3896e20a1b668fcdb7ad3481a271ee78cee38c6917770cbbcb2eff434` |
| step2 | `9ec57bc1d56bd15862d7dc200931a82287a9a3f59802e5dc9229903d89f3f1b7` |
| step3 | `2c2615d3d6ea9062b0ec0861ac643ff904470368d60dcfa8caac74137336ee83` |
| step3b | `33f608b59e093f89760451753d815eea18b56971e7b22300fe0ac560c35bd9c7` |
| step4 | `b2222f765bd37f4098dc593dc6452e6bd333b1a62e31744c43b645e87411c19e` |
| step5 | `dd877e9e3c83a2ea59040d707be5b159230f958cace24d928c887c6da9d0da64` |
| step6 | `dd877e9e3c83a2ea59040d707be5b159230f958cace24d928c887c6da9d0da64` |

14a COMPLIED: no analysis artifacts, Firaxis EXE/DLL inspection, .env, game/engine runs, Computer Use, downloads, installed-game/mod/save/launcher changes, fixture/pin/reference/vp-src edits, push or merge. DATA only through own loaders. Only outside-worktree write: authorized C3f impl-status.md.

Execution notes: The first baseline wrapper rejected the expected vector exit 1; checks resumed against the unchanged executable. The first step-1 source-facts adapter missed a directory-qualified detail texture name; basename normalization was corrected without changing the source or expectations. The first selected-source measurement hit obsolete Grid9Detail162 tree discovery before applying fixed regions. The tool now bypasses discovery when fixed definitions are supplied; all 45 rectangles and metric calculations are unchanged. Step 3 was rebuilt as step3b to restrict the contracted TextOffset flooring to GridButton, preserving other button behavior.

Local implementation commits (the final evidence/doc commit follows this list):

```text
07b1bb7cd32d884bc059029a6b863036d9aa8e72 C3f step 1: select BaseGame and one UI set before source ranking (C2-LOAD-25-27)
3e22663dad3a4644b7a3d4991c072d7e959e1dd4 C3f step 1: retain fixed A4c regions across source changes
95e8fa446d0e2c0d876b6d5039730d2dedf75d07 C3f step 2: apply caller-owned clips and GridButton draw order (LAYOUT-10-14, STYLE-12)
14d16212abb0db838e4b5b88f8068b5969116138 C3f step 3: derive menu geometry and GridButton captions from selected source (TEXT-27-29, LAYOUT-15)
48885e263802c2b44a02a8e0d8fcd2fa1c478507 C3f step 4: verify selected style borders and Image extent (STYLE-13, TEXTURE-09-12)
bebb94658dc14a1c947948d394fbe351280c5182 C3f step 5: isolate BC1 and smooth reference arithmetic (TEXTURE-13-14, SCALE-12-13)
```

# C3e

**STATUS: PARTIAL. Declared-profile checkpoint: PARTIAL. Owner M1 acceptance:
NOT VERIFIED.** All **481 vectors have actual outcomes**, with **479 PASS /
2 FAIL** in 27 families. All 91 C2d additions pass. Of 45 eager contexts, all
were re-executed (42 hidden at capture): **38 top-level and overall complete**,
**37 diagnostic-free**, seven incomplete. All **40/40 invoked callbacks** in
35 contexts complete. Uninvoked navigation/input callbacks are NOT RUN.
ToolTips is a separate completed, diagnostic-free support context, not a 46th
eager context. All **96/96 includes** complete in their caller environment;
there are 46 distinct recorded environments including ToolTips.

This is the provider/environment/include/context-closure pass under 14a.
No draw, layout, clipping, sampler, shader, text-placement or expected-pixel
value was changed. The old EULA Unicode diagnostic remains outside this pass.
[Evidence](../stand/evidence/c3e-m1.json) contains the complete per-route ledger,
include paths/hashes/stages, vector outcomes, next frontier and artifact hashes.
[Provider questions](../client/spec/c3e-open-questions.md) are the only spec edit.

## Ordered implementation and execution

| Step | Implementation / rules | Executed result |
|---|---|---|
| 1 | Preserve explicit C3c profile schema, source boundary and hash-identified DATA; no owner profile invention. | Own rebuild/self-test; baseline 387 PASS / 94 FAIL. |
| 2 | Native cold InStrategicView, absent Game/Map/Players/Teams; bounded Path namespace, ENV-11–17. | 408/73; fallback color vector now PASS, Rome/minor return component tables. |
| 3 | Locale-08–18 bounded en_US; language rows from hashed localization; AUDIO-menu read-only model, four persisted gains. | 449/32; Locale 50/50 and audio 9/9 PASS. Options BuildPulldowns returns; UpdateOptionsDisplay reaches the eager cached SMTP setter. |
| 4 | ToolTips active-loader support before type declarations; TOOLTIP-01–10; indexed direct-child instances, INSTANCE-12–16. | 477/4; tooltip 16/16, instance 24/24; 32/45 contexts. All three SelectGameSpeed routes complete (four inserted roots each). |
| 5 | Fresh generations and real nested includes, LOAD-20–24; capture vs invocation; GAME-menu-12 scratch-deal nil. | 479/2; actual outcomes 481/481; includes 96/96, 24 captures, zero gameplay invocations, eight nil scratch-deal results. |
| 6 | Traverse real map/mod/DLC rows and setup/civilization/load construction; retain every next UNKNOWN and Lua callsite. CanEnableMod uses its mod/version pair, ignoring the caller's extra button. | 38/45 complete, 13 diagnostics. Initial callsite self-test failed through pcall's C frame; fixed by finding the nearest Lua frame. Rebuild self-test PASS, vectors 479/2. |
| 7 | Re-execute all 481 vectors and all 45 contexts, count top-level/callback/diagnostic-free separately; keep ToolTips separate. | 479/2 with 481 actuals; native self-test PASS; 47 Python tests PASS; schema 481/27 and 30 rejection cases PASS (schema is not behavior). |
| 8 | Fresh final own P2 capture and checked evidence; evaluate the declared checkpoint honestly. | PARTIAL; seven contexts and two vectors remain unresolved. Native/Astra/pixel gates NOT VERIFIED. |

The Options failure is top-level execution at `OptionsMenu.lua:1394`, reached
through UpdateOptionsDisplay/ValidateSmtpPassword. No slider, language selector,
setter or SaveAudioOptions was invoked to bypass construction. Programmatic
SetValue/SetCheck remain silent; registered input callbacks are not synthetic
initialization events. Audio readiness is an explicitly named own-model fixture,
not a claimed owner device state. Tooltip hover/timing/display remain UNKNOWN;
invalid indexed-instance policy diagnoses instead of clamping.

## Remaining frontier and color failures

| Reached boundary | Routes / actual input | Why it is not replaced with success |
|---|---|---|
| OptionsManager.SetTurnNotifySmtpPassword_Cached | OptionsMenu_FrontEnd, line 1394; equal empty fixture fields | Eager cache-setter behavior is absent from the getter-only contract. C3e-02. |
| UI.GetMapPreview | S/M/X SelectMapType, line 211; 29 supplied map rows each, first unfiltered Americas.Civ5Map | Non-Lua read requires the map/data provider; nil would conflate an unavailable provider with a failed map read. C3e-03. |
| Modding.CanEnableMod | InstalledPanel line 319; 10 installed listings, 28 comparisons; pending mod 36e88483-48fe-4545-b85f-bafc50dde315 version 22 | Nonempty dependency/status decision remains UNKNOWN. No empty-list or status-zero substitute. C3e-04. |
| GameTypes.GAME_SINGLE_PLAYER | L1/L2 LoadMenu.lua line 21, after includes completed | UI global exposure/member values are not contracted; load callbacks beyond this point NOT RUN. C3e-05. |

PremiumContent completes with 23 package-ID entries (including duplicates)
and 106 comparisons. S/M/X SelectGameSpeed, SelectDifficulty, SelectMapSize,
SelectCivilization and setup roots complete. The extra diagnostic is the
pre-existing EULA Unicode issue; it does not make that context top-level fail.
All 13 diagnostics and all seven Lua failures remain in the regenerated outputs.

`C2-GAMECORE-exposure.missing-civilization-color-fallback` now passes.
`rome-default-colors` returns 0.9409999847412109 / 0.7799999713897705 /
0.2750000059604645 versus 0.941 / 0.78 / 0.275; `minor-colors-swap` returns
0.8999999761581421 versus 0.9. C2-DB requires floating-column single-precision
conversion; differences exceed the unchanged 1e-9 comparator. C3e-01 asks the
analyst to reconcile this. No rounding, expected-value edit or tolerance change.

## DATA, frame and validation limits

The explicit profile remains `C3c-cold-menu-profile-1` /
`C3c-debug-snapshot-runtime-fixture-v1`, owner parity NOT VERIFIED.
Frozen vector Debug DATA is
`d8a50c5a386b3c650791d15fb336af2aaa657e704ec8ca3076d54df77dea49bd`;
the regenerated runtime Debug snapshot is
`0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c`.
The live drift was handled with the supplied hash-named immutable copies under
own `client/out/data`, not by repinning a vector or editing a snapshot.
Locale uses Windows ICU 72.1.0.4/en_US; the bounded vectors pass, but complete
native ICU 4.4/owner language-registry parity is NOT VERIFIED. M1 records zero
store writes, backend calls, downloads and resolution changes.

Final own executable SHA256: `50401bff288007a7e553099fefd7ac571eb128a42a64e11e9d1bd162b6262eef`.
Final P2 is 3834x2120, logical 1917x1060, scale 2. Three own PNGs have SHA256
`fda8f35d9b92d8f4da935186539bda9528dd94c2b2f49d5366d6e40b629dc6e7` — **unchanged versus C3d**. This is a hash observation only;
no pixel comparison, visual acceptance or correction is claimed. Screenshots,
DATA and binaries remain ignored; only their identities enter evidence.

Memory gate: **210 checks**, **164 admissions**,
**46 waits of 60 seconds** (2760 nominal wait seconds),
minimum admitted **6284.375 MB**, threshold 6144 MB.
The waits occurred before the step-4 runtime shader compiler. No process was
killed and the gate was not lowered. Gate-log SHA256:
`f1f5d3e03758db4140ce27e531b7ea188f7499474ebec246be043eba620834d6`.
Each of seven native builds was followed by all 481 vectors and native self-test;
the one failed intermediate self-test is retained in evidence, not counted PASS.
The first baseline archive copy used an incorrect summary path after the tests
completed; it was recovered from the intact result archive without changing outcomes.

14a COMPLIED: no `host/work/analysis/**`, Firaxis EXE/DLL inspection, `.env`,
game/engine runs, Computer Use, downloads, installed-game/mod/save/launcher or
protected fixture/pin/reference/VP-source changes. C2e and all other worktrees
remain untouched except the explicitly requested owner C3e status file. DATA
is read through own loaders. Only local `codex/C3e` step commits; no push/merge.
Combined implementer/Ponytail self-review, not independent acceptance.

# C3d

**STATUS: PARTIAL. P2: FAIL. Closed pixel discrepancies: 0/9.** The baseline
and all nine measured steps retain 577881 pixels over 2/255, max 255 and RGB
RMSE 24.274441. Six label offsets remain -24 physical pixels; Exit remains -8.
All ten own triplets are stable and byte-identical to A4c. No pixel correction
is claimed: the supplied geometry/texture rules already produce the observed
own rectangles, while the required replacement clipping/source/raster rules
are either UNKNOWN or contradict the current calculated landmark.

The implementation adds actual draw/layout observations and a fixed-region
comparison entry point. It does not alter placement, clips, source selection,
shader, blending, providers or vector expectations. Nine separate local
discrepancy commits document the concrete questions in
[c3d-open-questions.md](../client/spec/c3d-open-questions.md).

## Execution and conformance

Each discrepancy received an offline gated rebuild, all 390 vectors, three
own P2 frames, A4 comparison and all 45 unchanged A4c region measurements.
Every full run is **387 PASS / 3 FAIL**, exactly matching baseline result/error
rows. The existing failures are the three C2-GAMECORE-exposure color cases;
they remain C2d scope. Own native loader checks: **728 PASS**.
Pixel decoding separately reports **104 PASS / 13 UNSUPPORTED**;
UNSUPPORTED is not PASS. Loader results and targeted check outputs are in the
[evidence](../stand/evidence/c3d-m1-pixels.json). Independent Pillow/NumPy
verification checks all 450 region calculations and ten raw diff images;
this is an arithmetic cross-check, not independent/native acceptance.

Baseline profile generation encountered the known live Debug/Core DATA drift.
The existing loader read immutable hash-identified C3c copies into this
worktree's `client/out/data`. No source copy, fixture, contract or vector was
rewritten. The regenerated C3c runtime profile remains a named fixture;
owner provider/source parity is NOT VERIFIED.

Memory gate: **200 checks, 0 waits**, minimum
admitted free commit **8678.484 MB**; threshold 6144 MB
before every compiler/linker and existing runtime shader compile. No extra
screenshot gate and no process kills. Full gate log hash is in evidence.
An early ignored orchestration script used a relative executable path that
Windows CreateProcess rejected before capture; it was corrected to an
absolute own-client path and resumed after the already successful build and
vectors. No failed capture was treated as a frame or test PASS.

## Contract findings

| Discrepancy | Contract checked | Result / analyst requirement |
|---|---|---|
| A4c-06 | C2-LAYOUT-04/07, STACK-01/04/05, TEXT-01/02 | Calculated P2 stack y=364 and baseline 15 match; reconcile native final geometry/caption anchoring. |
| A4c-07 | C2-LAYOUT-04/07, TEXT-01/02 | Exit y=709 follows bottom offset 60; native caption/rect needed independently. |
| A4c-05 | C2-DEFAULTS-05, LAYOUT-03/04, STYLE-07, SCALE-09 | Six loaded visible 300x1 Images have zero area inside incoming clips. Clip inheritance is unspecified. |
| A4c-01 | C2-LAYOUT-04, STYLE-07, SCALE-08/09, LIFETIME-04 | Parent clip removes 198 physical top rows and 28 columns per side; native outside-child clipping needed. |
| A4c-02 | C2-TEXTURE-02/03/08, LOAD-10/13-15/19 | 464x32 crop of 512x32 is contracted; native source/skin/clip/blend remain unverified. |
| A4c-03 | C2-LAYOUT-04, STYLE-07, TEXTURE-03/08 | Parent clip removes 30 bottom rows and 28 columns per side; other composited differences remain unresolved. |
| A4c-04 | C2-TEXTURE-03/04/05/08 | Actual 80-pixel grid borders match; side Images crop 82x396 from 98x394. Need native source/extent/address policy. |
| A4c-08 | C2-SCALE-07/08, STYLE-09, TEXTURE-02/08 | Logo source/destination are complete and unclipped; final sampler/raster/blend pipeline UNKNOWN. |
| A4c-09 | C2-TEXTURE-03/08, SCALE-08 | P2 crop is 1920x1061.658842, not default 1920x1080. Need DXT1/sampler/output rounding. |

The separator cause is established in our implementation: nonzero visible
Images and loaded pixels reach draw submission, but the incoming button clip
rejects their entire quad. The top and bottom ornaments are similarly
truncated by the grid clip. This establishes our behavior, not which native
clip rule should replace it. Outside anchoring, Hidden and NoClip are distinct
properties. No screenshot-driven override was introduced.

## Before / after per discrepancy and label offsets

| Discrepancy / region | Physical x,y,w,h | Before max / RMSE / px>2 | After max / RMSE / px>2 |
|---|---|---|---|
| A4c-01 topframe.dds | [1406, 422, 1024, 256] | 235 / 68.345082 / 114806 | 235 / 68.345082 / 114806 |
| A4c-01 topframe.above_grid | [1406, 422, 1024, 198] | 229 / 53.393587 / 59146 | 229 / 53.393587 / 59146 |
| A4c-02 topframe_MainMenu_Detail.dds | [1408, 640, 928, 64] | 235 / 96.264747 / 57136 | 235 / 96.264747 / 57136 |
| A4c-03 bottomframe.dds | [1406, 1402, 1024, 256] | 255 / 67.070684 / 139273 | 255 / 67.070684 / 139273 |
| A4c-04 WindowTrimLeft.dds | [1470, 710, 164, 792] | 255 / 66.214482 / 99543 | 255 / 66.214482 / 99543 |
| A4c-04 WindowTrimRight.dds | [2204, 710, 164, 792] | 254 / 66.378083 / 97439 | 254 / 66.378083 / 97439 |
| A4c-04 frame | [1434, 620, 968, 1008] | 255 / 65.455030 / 439313 | 255 / 65.455030 / 439313 |
| A4c-05 separator-1.reference-position | [1618, 840, 600, 2] | 240 / 170.862037 / 1100 | 240 / 170.862037 / 1100 |
| A4c-05 separator-2.reference-position | [1618, 930, 600, 2] | 239 / 168.788526 / 1100 | 239 / 168.788526 / 1100 |
| A4c-05 separator-3.reference-position | [1618, 1020, 600, 2] | 238 / 168.254840 / 1100 | 238 / 168.254840 / 1100 |
| A4c-05 separator-4.reference-position | [1618, 1110, 600, 2] | 240 / 164.695691 / 1097 | 240 / 164.695691 / 1097 |
| A4c-05 separator-5.reference-position | [1618, 1200, 600, 2] | 241 / 166.289091 / 1100 | 241 / 166.289091 / 1100 |
| A4c-05 separator-6.reference-position | [1618, 1424, 600, 2] | 238 / 160.803955 / 1128 | 238 / 160.803955 / 1128 |
| A4c-06 SinglePlayerButton | [1598, 728, 640, 90] | 253 / 78.859715 / 15186 | 253 / 78.859715 / 15186 |
| A4c-06 MultiplayerButton | [1598, 818, 640, 90] | 252 / 65.254510 / 9490 | 252 / 65.254510 / 9490 |
| A4c-06 ModsButton | [1598, 908, 640, 90] | 251 / 49.716205 / 6135 | 251 / 49.716205 / 6135 |
| A4c-06 OptionsButton | [1598, 998, 640, 90] | 251 / 55.094607 / 7696 | 251 / 55.094607 / 7696 |
| A4c-06 OtherButton | [1598, 1088, 640, 90] | 245 / 48.315992 / 6605 | 245 / 48.315992 / 6605 |
| A4c-06 ExpansionRulesSwitch | [1598, 1178, 640, 90] | 251 / 40.007582 / 4699 | 251 / 40.007582 / 4699 |
| A4c-07 ExitButton | [1598, 1418, 640, 90] | 248 / 61.078290 / 11856 | 248 / 61.078290 / 11856 |
| A4c-08 logo | [2574, 0, 1260, 400] | 103 / 7.495231 / 78863 | 103 / 7.495231 / 78863 |
| A4c-09 background.left | [0, 0, 1400, 2120] | 3 / 0.610804 / 2 | 3 / 0.610804 / 2 |

| Label | Own minus reference x,y,w,h |
|---|---|
| SinglePlayerButton.label | [0, -24, 0, 0] |
| MultiplayerButton.label | [0, -24, 0, 0] |
| ModsButton.label | [0, -24, 0, 0] |
| OptionsButton.label | [0, -24, 0, 0] |
| OtherButton.label | [0, -24, 0, 0] |
| ExpansionRulesSwitch.label | [0, -24, 0, 0] |
| ExitButton.label | [0, -8, 0, 0] |
| VersionNumber.label | [0, 0, 0, 0] |

## Full fixed-region table

RGB byte units 0..255, RMSE across three channels. Regions overlap; the whole
background region is the composed viewport. Diagnostic ink unions and label
thresholds are not native logical/hit rectangles or glyph-layer coverage.
Font-AA rim **NOT APPLIED**. No masks, registration shifts, blur or resampling
entered any metric. Version alone has max 2 / zero violations; this does not
establish M1 PASS.

| Region | Physical x,y,w,h | Before max / RMSE / px>2 | Final max / RMSE / px>2 |
|---|---|---|---|
| background | [0, 0, 3834, 2120] | 255 / 24.274441 / 577881 | 255 / 24.274441 / 577881 |
| logo | [2574, 0, 1260, 400] | 103 / 7.495231 / 78863 | 103 / 7.495231 / 78863 |
| frame | [1434, 620, 968, 1008] | 255 / 65.455030 / 439313 | 255 / 65.455030 / 439313 |
| SinglePlayerButton | [1598, 728, 640, 90] | 253 / 78.859715 / 15186 | 253 / 78.859715 / 15186 |
| SinglePlayerButton.label | [1598, 728, 640, 90] | 253 / 78.859715 / 15186 | 253 / 78.859715 / 15186 |
| MultiplayerButton | [1598, 818, 640, 90] | 252 / 65.254510 / 9490 | 252 / 65.254510 / 9490 |
| MultiplayerButton.label | [1598, 818, 640, 90] | 252 / 65.254510 / 9490 | 252 / 65.254510 / 9490 |
| ModsButton | [1598, 908, 640, 90] | 251 / 49.716205 / 6135 | 251 / 49.716205 / 6135 |
| ModsButton.label | [1598, 908, 640, 90] | 251 / 49.716205 / 6135 | 251 / 49.716205 / 6135 |
| OptionsButton | [1598, 998, 640, 90] | 251 / 55.094607 / 7696 | 251 / 55.094607 / 7696 |
| OptionsButton.label | [1598, 998, 640, 90] | 251 / 55.094607 / 7696 | 251 / 55.094607 / 7696 |
| OtherButton | [1598, 1088, 640, 90] | 245 / 48.315992 / 6605 | 245 / 48.315992 / 6605 |
| OtherButton.label | [1598, 1088, 640, 90] | 245 / 48.315992 / 6605 | 245 / 48.315992 / 6605 |
| ExpansionRulesSwitch | [1598, 1178, 640, 90] | 251 / 40.007582 / 4699 | 251 / 40.007582 / 4699 |
| ExpansionRulesSwitch.label | [1598, 1178, 640, 90] | 251 / 40.007582 / 4699 | 251 / 40.007582 / 4699 |
| ExitButton | [1598, 1418, 640, 90] | 248 / 61.078290 / 11856 | 248 / 61.078290 / 11856 |
| ExitButton.label | [1598, 1418, 640, 90] | 248 / 61.078290 / 11856 | 248 / 61.078290 / 11856 |
| VersionNumber.label | [1854, 2072, 128, 24] | 2 / 0.633621 / 0 | 2 / 0.633621 / 0 |
| topframe.dds | [1406, 422, 1024, 256] | 235 / 68.345082 / 114806 | 235 / 68.345082 / 114806 |
| bottomframe.dds | [1406, 1402, 1024, 256] | 255 / 67.070684 / 139273 | 255 / 67.070684 / 139273 |
| topframe_MainMenu_Detail.dds | [1408, 640, 928, 64] | 235 / 96.264747 / 57136 | 235 / 96.264747 / 57136 |
| WindowTrimLeft.dds | [1470, 710, 164, 792] | 255 / 66.214482 / 99543 | 255 / 66.214482 / 99543 |
| WindowTrimRight.dds | [2204, 710, 164, 792] | 254 / 66.378083 / 97439 | 254 / 66.378083 / 97439 |
| bar300x2.dds | [1618, 816, 600, 2] | 92 / 3.241527 / 8 | 92 / 3.241527 / 8 |
| bar300x2.dds | [1618, 906, 600, 2] | 1 / 0.307318 / 0 | 1 / 0.307318 / 0 |
| bar300x2.dds | [1618, 996, 600, 2] | 1 / 0.250555 / 0 | 1 / 0.250555 / 0 |
| bar300x2.dds | [1618, 1086, 600, 2] | 1 / 0.328295 / 0 | 1 / 0.328295 / 0 |
| bar300x2.dds | [1618, 1176, 600, 2] | 1 / 0.333750 / 0 | 1 / 0.333750 / 0 |
| bar300x2.dds | [1618, 1416, 600, 2] | 195 / 19.004057 / 32 | 195 / 19.004057 / 32 |
| background.left | [0, 0, 1400, 2120] | 3 / 0.610804 / 2 | 3 / 0.610804 / 2 |
| topframe.above_grid | [1406, 422, 1024, 198] | 229 / 53.393587 / 59146 | 229 / 53.393587 / 59146 |
| separator-1.reference-position | [1618, 840, 600, 2] | 240 / 170.862037 / 1100 | 240 / 170.862037 / 1100 |
| separator-2.reference-position | [1618, 930, 600, 2] | 239 / 168.788526 / 1100 | 239 / 168.788526 / 1100 |
| separator-3.reference-position | [1618, 1020, 600, 2] | 238 / 168.254840 / 1100 | 238 / 168.254840 / 1100 |
| separator-4.reference-position | [1618, 1110, 600, 2] | 240 / 164.695691 / 1097 | 240 / 164.695691 / 1097 |
| separator-5.reference-position | [1618, 1200, 600, 2] | 241 / 166.289091 / 1100 | 241 / 166.289091 / 1100 |
| separator-6.reference-position | [1618, 1424, 600, 2] | 238 / 160.803955 / 1128 | 238 / 160.803955 / 1128 |
| SinglePlayerButton.label.ink-union | [1786, 760, 266, 53] | 253 / 124.897929 / 6472 | 253 / 124.897929 / 6472 |
| MultiplayerButton.label.ink-union | [1803, 851, 231, 52] | 252 / 126.944789 / 6235 | 252 / 126.944789 / 6235 |
| ModsButton.label.ink-union | [1863, 940, 111, 53] | 251 / 126.626717 / 3260 | 251 / 126.626717 / 3260 |
| OptionsButton.label.ink-union | [1836, 1030, 164, 53] | 251 / 121.061187 / 4757 | 251 / 121.061187 / 4757 |
| OtherButton.label.ink-union | [1860, 1120, 116, 53] | 245 / 121.590320 / 3638 | 245 / 121.590320 / 3638 |
| ExpansionRulesSwitch.label.ink-union | [1886, 1210, 64, 53] | 251 / 120.255053 / 1757 | 251 / 120.255053 / 1757 |
| ExitButton.label.ink-union | [1887, 1451, 64, 35] | 245 / 123.629716 / 1419 | 245 / 123.629716 / 1419 |
| VersionNumber.label.ink-union | [1859, 2074, 121, 22] | 2 / 0.638917 / 0 | 2 / 0.638917 / 0 |

## Builds and artifacts

| Step | Executable SHA256 | Vectors | Own frames |
|---|---|---|---|
| Baseline | `f8c65e4f1cefa6a7d439922f2ccd2efbb2b335547035464814550ca6bccfb9f5` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-06 | `a58eec583b3690d822b1e234159d9a0cd3982feb6526c79f678ed375bd31828a` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-07 | `4c03906d2ad903056409c3101a4bd49d450b02a0323abdf80d493b1b930c0473` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-05 | `862c1b0c467dd9ea9dd1194d95a361d257e2657dd3f50b752fb04be572de4eff` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-01 | `0fc4263bb1d451846925de946eda74d9719f1550b26b9fe897955b7f099b90d9` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-02 | `5b0ab5bb8bbe079c915d20f29e3eb005ecf679fa52cd0f9366c37d44b6a6f8ad` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-03 | `32d41aca7579121b3796c9b10bafe0bad6ade0c1fe1f03292afdcada273f53e6` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-04 | `9b7825ece99f843b9ba3534e53ad6792d13510c78e47093b444f47ece5005fad` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-08 | `2b8155e79120a29145ae74539f1c6c9762610fcafb94a9ee4c6fc42c524a6862` | 387 PASS / 3 FAIL | 3 STABLE |
| A4c-09 | `5828e6993c83a9b893cd0b70264fe1f7a49dfcd0a37adddd2d38d21adc8d4de9` | 387 PASS / 3 FAIL | 3 STABLE |

Full commands, build reports, input/source hashes, vector summaries, QPC
capture times, draw dumps, shader gate readings and PNG hashes are retained
under ignored `host/work/astra/20261010-c3d/`. The per-step report is
`client/out/c3d-progress.md`. The labelled `diff-preview.png` amplifies RGB
difference by four; `menu-preview.png` shows reference/own/diff menu crops.
These resized previews are illustrative, never measurement inputs.

## Boundary and remaining work

**14a COMPLIED.** No host/work/analysis access; no opening, inspection or
disassembly of CivilizationV_DX11.exe or any Firaxis DLL/EXE. No .env,
Computer Use, original game/engine run, download, installation, fixture/pin/
reference-bundle change, vp-src change, main/other-worktree modification,
push or merge. Game DATA was read through our own loaders. C3c frozen DATA
and A4b references were read-only. The sole authorized outside-worktree
write is owner `host/work/pipeline/C3d/impl-status.md`.

P2 is **measured FAIL**, with all nine discrepancies remaining. Native source,
mount/reload/provider parity, logical/hit rectangles, captions, glyph/shadow
coverage, clipping and final sampler/blend/raster conventions remain **NOT
VERIFIED**. Original/native probes and interactive navigation are **NOT RUN**.
Further pixel changes require analyst contract/vector updates or separately
authorized native measurements. No tolerance or expected value was relaxed.

Final combined implementation/Ponytail self-review only, not independent
agent or owner acceptance. No extra rendering feature or guessed correction
was added to force a pass.


# A4c - P2 pixel comparison: measured FAIL

**STATUS: PARTIAL; verdict: FAIL.** The requested P2 comparison is complete: three own frames and all three A4b references are stable at 3834x2120. Full composed viewport: max RGB channel difference **255**, RGB RMSE **24.274441**, **577881 / 8128080 pixels >2/255**. The all-390-PASS requirement remains unmet: launch main and A4c both return **291 PASS / 99 FAIL**, with identical per-vector results/errors; none skipped. C3c work was not read or changed.

## Physical size and verification

`client.exe --physical 3834x2120` sets physical client/backbuffer dimensions, UI screen size and draw/input bounds. Omission preserves 3840x2160; the default PNG is byte-identical to A4b own-1.png. C2-SCALE-02 applies ceil(W/S), ceil(H/S), retaining projection scale S=2; P2 is exactly 1917x1060. Odd-size 3839x2159 -> 1920x1080 is self-checked. Corpus vectors retain their own declared input sizes.

Offline `python client/build.py` completed; client.exe SHA256 `7108b03f8cf7038acb2e2112aae01f9fe9978500d87674bd8366a77f268277cb`. Native self-test and invalid-size CLI checks PASS; runner unit tests 2 PASS; comparison self-test PASS. Independent Pillow verification matches diff.png bytes and all 45 regional metric calculations. Two 1280x720 labelled previews were visually inspected.

Memory gate: **49 checks, minimum 7776.914062 MB free commit; 0 waits**. Every compiler/linker and existing runtime shader-compiler gate met 6144 MB. No separate screenshot gate. An early changed build overlapped our baseline vector run and stopped copying locked r1_lua.dll (WinError 32), before linking; the retained failure record is followed by a successful sequential retry. No process was killed.

## Comparison parameters and regional metrics

Reference ref-1.png versus own-p2-1.png; common rectangle [0,0,3834,2120]. No shift, resampling, blur or mask. Scale 2, smoothing 1, en_US, displayed version 1.0.3.279. Reference Windows DPI144/150% and parked cursor [120,2040] come from A4b; own screenshot mode ignores input and excludes the OS cursor. Exactly six profile output paths were relocated; all four copied stores and donor inputs retain their hashes.

**Font-AA rim NOT APPLIED.** The own tree does not export actual glyph/layer coverage edges. Numbers use unmasked RGB bytes (0..255), RMSE across all three channels. Button labels share their control rectangle because the tree has no separate glyph rectangle; diagnostic ink-union metrics are additionally preserved in evidence. The background tree rectangle is the whole composed viewport, so foreground regions overlap it.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| background | [0, 0, 3834, 2120] | 255 | 24.274441 | 577881 / 8128080 |
| logo | [2574, 0, 1260, 400] | 103 | 7.495231 | 78863 / 504000 |
| frame | [1434, 620, 968, 1008] | 255 | 65.455030 | 439313 / 975744 |
| SinglePlayerButton | [1598, 728, 640, 90] | 253 | 78.859715 | 15186 / 57600 |
| SinglePlayerButton.label | [1598, 728, 640, 90] | 253 | 78.859715 | 15186 / 57600 |
| MultiplayerButton | [1598, 818, 640, 90] | 252 | 65.254510 | 9490 / 57600 |
| MultiplayerButton.label | [1598, 818, 640, 90] | 252 | 65.254510 | 9490 / 57600 |
| ModsButton | [1598, 908, 640, 90] | 251 | 49.716205 | 6135 / 57600 |
| ModsButton.label | [1598, 908, 640, 90] | 251 | 49.716205 | 6135 / 57600 |
| OptionsButton | [1598, 998, 640, 90] | 251 | 55.094607 | 7696 / 57600 |
| OptionsButton.label | [1598, 998, 640, 90] | 251 | 55.094607 | 7696 / 57600 |
| OtherButton | [1598, 1088, 640, 90] | 245 | 48.315992 | 6605 / 57600 |
| OtherButton.label | [1598, 1088, 640, 90] | 245 | 48.315992 | 6605 / 57600 |
| ExpansionRulesSwitch | [1598, 1178, 640, 90] | 251 | 40.007582 | 4699 / 57600 |
| ExpansionRulesSwitch.label | [1598, 1178, 640, 90] | 251 | 40.007582 | 4699 / 57600 |
| ExitButton | [1598, 1418, 640, 90] | 248 | 61.078290 | 11856 / 57600 |
| ExitButton.label | [1598, 1418, 640, 90] | 248 | 61.078290 | 11856 / 57600 |
| VersionNumber.label | [1854, 2072, 128, 24] | 2 | 0.633621 | 0 / 3072 |

There are **516214 pixels >2 outside every text control rectangle**. The measured violations establish FAIL despite other acceptance gates remaining unverified; neither AA allowance nor a global bad-pixel percentage was used.

## Label offsets

Threshold bounds are diagnostic ink boxes, not verified native baselines, shadow layers or hit rectangles. Own minus reference uses physical pixels. The search is the central half of each own button control, full height; version uses its full own rect. Predicate: min(R,G,B)>=145 and channel spread<=80; 8-connected button components of at least 3 pixels, excluding components touching the search edge. Initial full-button searches picked up detached gold trim; this diagnostic refinement changed no regional pixel metric, and the initial report is retained.

| Label | Reference x,y,w,h | Own x,y,w,h | Delta x,y,w,h |
|---|---|---|---|
| SinglePlayerButton.label | [1786, 784, 266, 29] | [1786, 760, 266, 29] | [0, -24, 0, 0] |
| MultiplayerButton.label | [1803, 875, 231, 28] | [1803, 851, 231, 28] | [0, -24, 0, 0] |
| ModsButton.label | [1863, 964, 111, 29] | [1863, 940, 111, 29] | [0, -24, 0, 0] |
| OptionsButton.label | [1836, 1054, 164, 29] | [1836, 1030, 164, 29] | [0, -24, 0, 0] |
| OtherButton.label | [1860, 1144, 116, 29] | [1860, 1120, 116, 29] | [0, -24, 0, 0] |
| ExpansionRulesSwitch.label | [1886, 1234, 64, 29] | [1886, 1210, 64, 29] | [0, -24, 0, 0] |
| ExitButton.label | [1887, 1459, 64, 27] | [1887, 1451, 64, 27] | [0, -8, 0, 0] |
| VersionNumber.label | [1859, 2074, 121, 22] | [1859, 2074, 121, 22] | [0, 0, 0, 0] |

## Discrepancies for C3d

All causes below are hypotheses from client/spec and our own tree/provider/source dumps. Native causality is NOT VERIFIED. Full rectangles, metrics, source identities and rationale are in [the C3d handoff](../client/spec/a4c-c3d-discrepancies.md).

- **A4c-01 Top ornament clipped/absent above grid** (layout offset, missing texture/atlas slice). topframe.dds: max 235, RMSE 68.345082, >2 114806; topframe.above_grid: max 229, RMSE 53.393587, >2 59146. Investigate parent/child clipping and NoClip traversal for the outside-anchored ornament; resource absence alone is not supported by own read log.
- **A4c-02 Flat pale upper detail strip differs from reference green/gold trim** (missing texture/atlas slice, style/color). topframe_MainMenu_Detail.dds: max 235, RMSE 96.264747, >2 57136. Check effective skin/source choice and detail source extent/UV against the contract; native winning sources remain unverified.
- **A4c-03 Bottom trim and lower flourishes differ** (missing texture/atlas slice, nine-slice border). bottomframe.dds: max 255, RMSE 67.070684, >2 139273. Check bottom child clipping and trim/grid composition before changing art or offsets; original sources are unknown.
- **A4c-04 Left and right frame borders/flourishes differ** (nine-slice border, missing texture/atlas slice). WindowTrimLeft.dds: max 255, RMSE 66.214482, >2 99543; WindowTrimRight.dds: max 254, RMSE 66.378083, >2 97439; frame: max 255, RMSE 65.455030, >2 439313. Check independent nine-slice border extents and skin selection; do not infer native geometry or package choice from a whole-frame score.
- **A4c-05 Six thin separators missing from own pixels** (missing control, layout offset). separator-1.reference-position: max 240, RMSE 170.862037, >2 1100; separator-2.reference-position: max 239, RMSE 168.788526, >2 1100; separator-3.reference-position: max 238, RMSE 168.254840, >2 1100; separator-4.reference-position: max 240, RMSE 164.695691, >2 1097; separator-5.reference-position: max 241, RMSE 166.289091, >2 1100; separator-6.reference-position: max 238, RMSE 160.803955, >2 1128. Investigate child clipping outside parent and button/stack anchors; existence and texture read rule out assuming the controls were never constructed.
- **A4c-06 First six labels are 24 physical pixels too high** (layout offset, text metric). SinglePlayerButton: max 253, RMSE 78.859715, >2 15186; MultiplayerButton: max 252, RMSE 65.254510, >2 9490; ModsButton: max 251, RMSE 49.716205, >2 6135; OptionsButton: max 251, RMSE 55.094607, >2 7696; OtherButton: max 245, RMSE 48.315992, >2 6605; ExpansionRulesSwitch: max 251, RMSE 40.007582, >2 4699. Check MainStack/ancestor vertical anchoring and text baseline placement; a common stack offset is a candidate, not a proven renderer defect.
- **A4c-07 Exit label is 8 physical pixels too high** (layout offset, text metric). ExitButton: max 248, RMSE 61.078290, >2 11856. Check Exit bottom anchoring independently of MainStack. Do not apply one global menu translation.
- **A4c-08 Logo pixel mismatch despite same comparison rectangle** (style/color, missing texture/atlas slice). logo: max 103, RMSE 7.495231, >2 78863. Check smoothing, alpha/color and atlas sampling; native texture/source selection remains unverified.
- **A4c-09 Small non-text background error exceeds strict channel tolerance** (style/color). background.left: max 3, RMSE 0.610804, >2 2. Candidate rounding/sampling/color difference; the contract has no small-pixel-count exemption.

Separator detail: reference lines at y=840,930,1020,1110,1200,1424 have two-pixel height; our visible tree controls are at y=816,906,996,1086,1176,1416, exactly two rows above their parent buttons. Their reference mean vertical edge strength is 167.384..179.339 RGB units, versus 0.176..0.314 at the same own-image rows. All six were measured individually; this locates missing rendered lines without shifting either image.

## Stability, artifacts and hashes

Three own frames are byte-identical (and RGB pairwise STABLE); all three references are byte-identical/STABLE. Own tree dumps also match across all three runs. Each own run exits 2 with 202 diagnostics. Captures are separated by more than 500 ms; exact start/end times, commands and runtime probes are in evidence. The raw diff is exact |reference-own|; only the previews are resized. The difference preview amplifies RGB by 4 for display.

| Artifact | SHA256 |
|---|---|
| diff-preview.png | `9e9f724974a3cdfae86cce04dbda1918294a2355d7928bf43e00d5d3735e1bee` |
| diff.png | `a7bffb0ef2ba562b7ce8c43c56a13279bad04aa11ea3151924306b936758fb93` |
| own-default.png | `7f1a77cfc2902902158c85f977d95d7c2a5f28c285fb481071e8f0d04643979d` |
| own-p2-1.png | `fda8f35d9b92d8f4da935186539bda9528dd94c2b2f49d5366d6e40b629dc6e7` |
| own-p2-2.png | `fda8f35d9b92d8f4da935186539bda9528dd94c2b2f49d5366d6e40b629dc6e7` |
| own-p2-3.png | `fda8f35d9b92d8f4da935186539bda9528dd94c2b2f49d5366d6e40b629dc6e7` |
| preview.png | `e3d7836757809a9fc9e918328992a4bf81751fd4d359a1ce6c4cc8c3e8ad1afa` |
| ref-1.png | `a331d009d2b4586247a4aa9f1ed415bd4df64326cbaf5e630e067e86010fdc2a` |
| ref-2.png | `a331d009d2b4586247a4aa9f1ed415bd4df64326cbaf5e630e067e86010fdc2a` |
| ref-3.png | `a331d009d2b4586247a4aa9f1ed415bd4df64326cbaf5e630e067e86010fdc2a` |
| client/out/client.exe | `7108b03f8cf7038acb2e2112aae01f9fe9978500d87674bd8366a77f268277cb` |
| client/out/c3b-profile.json | `f50e84b0fca66bbfe6d7b26174fe9b1cbfc5be8dbced2102a568ce30555027f6` |
| client/out/memory-gates.jsonl | `619e4e3b389bdfb3b76ed34a79c782c1edb3f03169f0328e2a3095fc808c53b7` |
| C3b original profile | `1851782688db3539b047c51c2bf0f6161ec174b71c5b15ef39bec5256aaef0a9` |

All PNGs and raw dumps remain ignored under `host/work/astra/20261010-a4c/`; every PNG hash, complete numeric values and comparison parameters are in [evidence](../stand/evidence/a4c-m1-comparison.json), below 1 MiB. The labelled [side-by-side preview](work/astra/20261010-a4c/preview.png) and [difference preview](work/astra/20261010-a4c/diff-preview.png) are illustrative, not comparison inputs.

## Boundary, commits and limits

COMPLIED: IMPLEMENTER 14a. No host/work/analysis, Firaxis EXE/DLL, .env, game launch, Computer Use or engine. Game DATA consumed through own loaders only. C3c processes/outputs untouched; no protected input changes, downloads, push or merge. Only authorized owner impl-status.md outside this worktree.

Local commits before documentation:

- `3fc0cef5ae015a364ee3bf3737a03417d10b7320` A4c: accept physical client dimensions with unchanged default vectors
- `8cf54ba92d9120b6d582047ce18e7f217aab71cf` A4c: record three stable captures in measured P2 profile
- `c585c3b2c3c59718d4b43fc50292a37bfc91a31e` A4c: measure P2 reference differences and label offsets without alignment
- `e27af3926137c019e9e814f13267de0c61d1e06b` A4c: quantify frame, separator and text discrepancies for C3d

The final documentation/evidence commit ID is recorded in the owner pipeline status after commit, avoiding a self-referential hash.

- All 390 PASS requirement remains unmet: 291 PASS / 99 FAIL, exactly identical result/error rows on launch main and after A4c. All 25 families and all vectors executed; no skip. C3c implementation work is concurrent and was neither read nor changed.
- M1 client still returns PARTIAL exit 2 with 202 diagnostics and unresolved eager contexts. No engine/game/Computer Use run in A4c. Interaction/hover/click behavior NOT RUN.
- P2 viewport/scale match is established. Native source/package/reload and provider state, logical/hit rectangles, baseline/shadow geometry and actual glyph/layer coverage remain NOT VERIFIED; A4b measurement metadata was reused read-only.
- AA rim NOT APPLIED. Plain numbers only; label threshold bounds are diagnostics, not native geometry or glyph identity assertions. Source/root-cause hypotheses are not findings of native causality.
- Background region from tree is the entire composed viewport, overlapping foreground regions. Additional left-background rectangle avoids menu/logo but is a bounded sample, not a masked whole-layer measurement.
- No raster, layout, texture or text mismatch was fixed here. Nine measured discrepancy entries and six individually measured separators are handed to C3d.
- Only local codex/A4c commits, no push/merge. No installed game/mod/save/launcher, fixture, pin, reference bundle, vp-src, main or other worktree changes; sole authorized outside-tree output is owner A4c impl-status.md. No downloads or process kills.
- Self-review plus an independent calculation using Pillow, not an independent human/agent acceptance.

Combined A4c/Ponytail self-review completed; not independent acceptance.

# A4b — stable real-menu reference captured; viewport gate blocks M1 comparison

**STATUS: PARTIAL; verdict: NOT VERIFIED.** Computer Use worked and the authorized game route completed. Three lossless reference frames are identical, but the actual client area is **3834×2120**, not the contract's **3840×2160**. The unchanged C3b profile produced three identical 3840×2160 own-client frames. Per A4 step 5 and the contract, cross-client pixel comparison stops at the viewport gate. No resampling, registration shift, crop, diff.png, regional pixel scores or label offsets are substituted for a valid comparison.

Worktree `C:\Dev\_Personal\_Mods\civ5-a4b`, branch `codex/A4b`; supplied base `ed4c1999c3fb44ee8733116bb9a31ba9943cc419`. Main had advanced to `1d34752c7a825ae8b1f456a4f00d7a9f771a146e` by preflight (decision-40 documentation only); no merge/rebase. Started 2026-10-10 15:34:58 UTC; recorded 2026-10-10T15:57:14.136733+00:00. The owner was away; standing launch/exit authorization used. Tool fix commit `499a5c4b53efe49a016c46bac530c33b4f386b4f`; evidence/report commit is the local commit containing this section, with its final full ID in the owner pipeline status.

## Measured profile and route

Original client rect `[0,0,3834,2120]`, screen origin `[3,37]`, windowed, Windows DPI **144 / 150%**, desktop **3840×2160**. GPU **NVIDIA GeForce RTX 3060 Ti**, driver **32.0.16.1692**. Unchanged launcher scale/smoothing **2/1**; launcher measured logical **1917×1060**. INI still says FullScreen=0, WindowResX=3840, WindowResY=2160. Language **en_US / English**. Real displayed version: **1.0.3.279**. Full native UI.GetVersionInfo return was not instrumented.

Launched `C:\Python313\pythonw.exe civ5_uiscale.pyw` from the game folder at **15:38:03 UTC** (launcher PID 22636, game PID 4036). Ordinary MainMenu → Mods → Next → configuration wait → Mods menu → Back → configuration wait → Mods list → Back → ordinary MainMenu. No promotion, invitation, overlay or blocking agreement at reference capture. No checkbox changed. Enabled as observed: Community Patch v151, Vox Populi v17, EUI compatibility v1, 43 Civs v1, Squads v1, Modpack Maker v1, Gedemon YnAEMP v25, InfoAddict v22, **IGE v39**. YnAEMP v22 disabled. IGE differs from the old A2 observation and was left as found.

Pointer verified at client **(120,2040)** / screen (123,2077), outside controls. Capture omits the cursor, title bar and taskbar. PrintWindow Steam pre-test produced a non-black PNG and was visually checked. Reference capture starts: 2026-10-10T15:49:35.843348+00:00, 2026-10-10T15:49:37.305149+00:00, 2026-10-10T15:49:38.734419+00:00; intervals **1.461801 / 1.429270 s**, after settling. Each actual lossless PNG is 3834×2120. No recapture needed.

## Build, own captures and stability

`python client/build.py` succeeded in **28.672 s**, own client SHA256 `7178b09a0a1fc29e6637c87618da7a0c8592782d266a367868f9c2f94f928f94`. No fallback executable used. C3b donor profile SHA256 `1851782688db3539b047c51c2bf0f6161ec174b71c5b15ef39bec5256aaef0a9`; original copy identical; relocated profile `6f5340c9f7dc02b01b2103cb5f4aeea307d66d00fcfb58e65acb5ad4cd87c782`. Exactly six output-path values changed; four database/store files copied beneath this worktree's client/out and unchanged after execution; donor files unchanged.

Three sequential screenshot-mode runs each exited **2**, retained **202 diagnostics**, and produced the same own PNG `7f1a77cfc2902902158c85f977d95d7c2a5f28c285fb481071e8f0d04643979d`. Own profile: physical 3840×2160, logical 1920×1080, scale 2, hardware D3D11. 32/115 Lua/include attempts complete; 83 fail. No store writes, resolution changes or download starts in own provider effects. This is the C3b implementation, not concurrent C3c output.

For **all three pairwise comparisons within each group**, max channel difference **0**, RGB RMSE **0**, changed pixels **0**, pixels over 2 **0**. Reference: 8,128,080 pixels/frame; own: 8,294,400. Both groups **STABLE**; six files retained. Stability was checked before considering cross-client comparison.

## Per-region comparison

Every numerical cross-client result below is **NOT VERIFIED**, not zero or PASS. The contract's profile gate prohibits comparing these two viewports. The rects come from own-tree.json and do not assert native hit/logical geometry.

| Region | Own physical rect x,y,w,h | Max RGB diff | RGB RMSE | Pixels >2 | Result |
|---|---|---|---|---|---|
| background | 0,0,3840,2160 | N/A | N/A | N/A | viewport gate |
| logo | 2580,0,1260,400 | N/A | N/A | N/A | viewport gate |
| frame | 1436,640,968,1008 | N/A | N/A | N/A | viewport gate |
| SinglePlayerButton | 1600,748,640,90 | N/A | N/A | N/A | viewport gate |
| SinglePlayerButton.label | 1600,748,640,90 | N/A | N/A | N/A | viewport gate |
| MultiplayerButton | 1600,838,640,90 | N/A | N/A | N/A | viewport gate |
| MultiplayerButton.label | 1600,838,640,90 | N/A | N/A | N/A | viewport gate |
| ModsButton | 1600,928,640,90 | N/A | N/A | N/A | viewport gate |
| ModsButton.label | 1600,928,640,90 | N/A | N/A | N/A | viewport gate |
| OptionsButton | 1600,1018,640,90 | N/A | N/A | N/A | viewport gate |
| OptionsButton.label | 1600,1018,640,90 | N/A | N/A | N/A | viewport gate |
| OtherButton | 1600,1108,640,90 | N/A | N/A | N/A | viewport gate |
| OtherButton.label | 1600,1108,640,90 | N/A | N/A | N/A | viewport gate |
| ExpansionRulesSwitch | 1600,1198,640,90 | N/A | N/A | N/A | viewport gate |
| ExpansionRulesSwitch.label | 1600,1198,640,90 | N/A | N/A | N/A | viewport gate |
| ExitButton | 1600,1438,640,90 | N/A | N/A | N/A | viewport gate |
| ExitButton.label | 1600,1438,640,90 | N/A | N/A | N/A | viewport gate |
| VersionNumber.label | 1856,2112,128,24 | N/A | N/A | N/A | viewport gate |

## Label offsets

Offsets were **not measured** across the incompatible profiles. Own threshold boxes below are the existing tool's diagnostics, not glyph coverage or native geometry; bright frame fragments can enter the threshold. In particular the version rect reaches y=2136, beyond the reference height 2120. Font AA rim **NOT APPLIED**. Limits remain 2/255 ordinary RGB; predeclared one-pixel glyph rim 16/255 and RMSE ≤4/255 if derivable. No mask or tolerance change.

| Label | Own threshold bbox x,y,w,h (diagnostic only) | Reference bbox | Own minus reference x,y,w,h |
|---|---|---|---|
| SinglePlayerButton.label | 1624,780,430,50 | NOT MEASURED | NOT MEASURED: viewport gate |
| MultiplayerButton.label | 1805,871,231,28 | NOT MEASURED | NOT MEASURED: viewport gate |
| ModsButton.label | 1865,960,111,29 | NOT MEASURED | NOT MEASURED: viewport gate |
| OptionsButton.label | 1838,1050,164,29 | NOT MEASURED | NOT MEASURED: viewport gate |
| OtherButton.label | 1862,1140,116,29 | NOT MEASURED | NOT MEASURED: viewport gate |
| ExpansionRulesSwitch.label | 1888,1230,64,29 | NOT MEASURED | NOT MEASURED: viewport gate |
| ExitButton.label | 1615,1471,609,45 | NOT MEASURED | NOT MEASURED: viewport gate |
| VersionNumber.label | 1861,2114,121,22 | NOT MEASURED | NOT MEASURED: viewport gate |

## Visual observations

Both images have the industrial background, Brave New World logo, seven English entries and version 1.0.3.279. The own menu lacks the full winged gold top ornament: it is clipped/absent above a flat pale/blue strip. Original has a rounded green/gold header. Bottom trim and side flourishes differ, and the original thin button separators are absent in own output. The different viewport/aspect also changes framing and placement. These are visual observations, not same-profile per-pixel measurements or a replacement acceptance verdict.

The **1280×720 side-by-side preview** is `host/work/astra/20261010-a4b/preview.png`, prominently labelled PREVIEW ONLY / different viewports. Only this preview is downscaled; it is not comparison input.

## Checks, memory and exit

Both existing tools' self-tests PASS. Real A4b input exposed one report defect: label offsets said reference unavailable although captures existed and the viewport gate failed. The two-line status correction plus synthetic regression preserves all numeric tolerances/gates; real rerun remains NOT VERIFIED. `git diff --check` PASS. No renderer/client behavior change. 390 current vectors **NOT RUN** in A4b; old A4 291-vector results are not claimed as fresh results.

Build/compiler/link memory gates passed (minimum **9206.12 MB**); launch **7649.46 MB**; own runs minimum **8850.67 MB**; comparison **9439.96 MB**. An extra screenshot gate was initially applied, causing about nine minutes of waiting at **5314.78–5627.29 MB**. It did **not** pass before reference capture. After inspection of the bounded, sequential single-frame capture code, screenshots were treated as lightweight; no claim is made that every operation ran above 6144 MB. The failed probes are retained in evidence. No process was killed or other session adjusted.

**Ordinary exit: MainMenu Exit → Yes.** Launcher recorded **18:50:05 MSK / 15:50:05 UTC, exit 0x0**. Win32_Process at **15:50:24 UTC** returned **no CivilizationV process and no civ5_uiscale pythonw**; checked again during report preparation. `python stand/playlog.py` ran; raw copies stay ignored under `host/work/playlogs/2026-10-10-183803/`. Its new generated Markdown was moved within this worktree to ignored `host/work/astra/20261010-a4b/playlog.md`; game logs/screenshots are not committed. Existing game logs contain native Lua errors; full copied logs are preserved with hashes, without promoting them to a successful provider/source trace.

All **6/6 selected protected hashes** match preflight: installed DLL `4e861bb0b31298ed325902d7437535fdb715d7e5fda1b2fd5949c5be9dc43d37`, launcher, launcher INI, GraphicsSettingsDX11.ini, config.ini and DX11 exe. All 173 live loose candidate XML/Lua/font files match their specification hashes; this does not establish source winners. No save/load/new game, checkbox edits, manual game/mod/options/launcher edits, x86 stand/host engines, downloads, Steam setting/login/update/agreement action, exe-file patch/CEG handling, kill, push or merge. C3c outputs/processes were not used or modified; donor C3b profile/stores were read-only. No .env/private analysis read.

## Hashes and remaining acceptance limits

| Artifact | SHA256 |
|---|---|
| ref-1.png | `a331d009d2b4586247a4aa9f1ed415bd4df64326cbaf5e630e067e86010fdc2a` |
| ref-2.png | `a331d009d2b4586247a4aa9f1ed415bd4df64326cbaf5e630e067e86010fdc2a` |
| ref-3.png | `a331d009d2b4586247a4aa9f1ed415bd4df64326cbaf5e630e067e86010fdc2a` |
| own-1.png | `7f1a77cfc2902902158c85f977d95d7c2a5f28c285fb481071e8f0d04643979d` |
| own-2.png | `7f1a77cfc2902902158c85f977d95d7c2a5f28c285fb481071e8f0d04643979d` |
| own-3.png | `7f1a77cfc2902902158c85f977d95d7c2a5f28c285fb481071e8f0d04643979d` |
| preview.png | `0ebc53869bb888a46dfcd3440f54b01650bbe737668aea38e9cd79061866fc2d` |

[Evidence](../stand/evidence/a4b-m1-reference.json) contains complete PNG/log artifact SHA256, exact capture metadata, profile relocation, own source identities and numbers. All PNGs stay in this worktree's ignored `host/work/astra/20261010-a4b/`.

Still NOT VERIFIED: same-profile reference comparison, native source/package order and reload/context trace, native provider state, exact logical/hit rectangles, glyph/layer coverage and current vector completion. No broad masks, adjusted tolerance, window resize or INI edit used to conceal these gaps. Final combined A4b/Ponytail self-review; not independent acceptance.
# C3c

**STATUS: PARTIAL, 10 October 2026, `codex/C3c`.** MainMenu shown и RestoreUI завершились. Общая M1-приёмка PARTIAL: 22/45 paired-контекста завершены, 21 без диагностик; 23 paired и 24/96 include не завершились. Векторы 387 PASS / 3 FAIL во всех 25 семействах; прежние 291 PASS сохранены. Loader 728 PASS. Диагностики 202→123. Три стабильных кадра побайтно совпадают с C3b.

Implementer 14a; C++/Win32/D3D11 per decision 37. Base `ed4c1999c3fb44ee8733116bb9a31ba9943cc419`.
Started 14:57:40 UTC; 6-hour limit 20:57:40 UTC; report 2026-10-10T16:20:00.005546+00:00.
Eight ordered implementation/execution commits precede this ninth documentation commit.
[Evidence](../stand/evidence/c3c-m1.json), [README/schema](../client/README.md),
[own frame](../client/out/m1.png); full status in owner `host/work/pipeline/C3c/impl-status.md`.

## Handoff steps

| Step | Status | Result |
|---|---|---|
| 1 | IMPLEMENTED / owner parity NOT VERIFIED | Named cold profile freezes DATA hashes, mounts, language, history/INI, 64-slot initial state, separate committed/cache options, measured desktop and ordered fixture modes with index 2; owner FSResID 146 is provenance only. |
| 2 | IMPLEMENTED in bounded contract | Read-only SQLite, reusable binders and cursor exhaustion/restart, scalar row/metatable behavior, callable GameInfo userdata with shared ID/Type cache, filters and lazy GameDefines; required profile tables/constants validated. DB 16/16 PASS. |
| 3 | IMPLEMENTED in bounded contract | INI then advanced history then current quick/version state before FrontEnd; real Lua reload uses the same adapter, preserves -1, empty overrides, limits and named options; no engine. PreGame 18/18 PASS. |
| 4 | IMPLEMENTED getters/exposure; hidden Options PARTIAL | Game/Map/Players/Teams absent; DB/PreGame available. All 20 EUI cores finish ResetCache, zero Map.GetPlot observations. Options 12/12 PASS; hidden construction stops at uncontracted Locale.GetSupportedLanguages. |
| 5 | IMPLEMENTED bounded text/edit; wider repertoire UNKNOWN | Named-key upper without dummy arg, absent positional form empty plus diagnostic, colors/reset/pop/icons/newline/copyright and actual-font Obscure stars with raw GetText; EULA Unicode remains explicit. |
| 6 | IMPLEMENTED in bounded contract | Synchronous no-replay LuaEvents, no CallImmediate, distinct ordinary system queue records and silent programmatic assignments; no option/store writes. |
| 7 | EXECUTED / PARTIAL | All 390 vectors attempted: 387 PASS, 3 FAIL; all earlier 291 PASS. Loader 728 PASS. All 45 contexts and 96 includes accounted for with source/hash/stage. SetCivNames 3/3 completes; new UNKNOWNs retained. |
| 8 | SHOWN + RESTOREUI COMPLETE / all-hidden PARTIAL | MainMenu show and RestoreUI return normally; 22/45 paired contexts complete, 21 diagnostic-free. 202 to 123 diagnostics. Three stable frames are byte-identical to C3b. Own M1 exit 2; native/reference NOT RUN. |
| 9 | DELIVERED | README schema, HANDOFF paragraph below H1, top C3c REPORT, committed evidence and authorized external pipeline status; documentation is the ninth local commit, full final IDs in pipeline status. |

## Profile, build and safety

`C3c-debug-snapshot-runtime-fixture-v1`, schema `C3c-cold-menu-profile-1`, owner parity **NOT VERIFIED**.
Readonly Debug `d8a50c5a386b3c650791d15fb336af2aaa657e704ec8ca3076d54df77dea49bd`, localization `cda6013aa7f1441870360819a90ae8cf9c2434c4f870fe3d6e447e78b5702b01`,
history `d9391c435f128cd8f8906822ebfa71ae4653614c14cee0e809fd837639c03f8f`. Existing mount trace retained. INI/history inputs and 64 initial slots are declared before bootstrap.
Desktop measured 3840×2160 in system-DPI-aware context; ordered fixture modes 1280×720, 1920×1080, 3840×2160 at 60 Hz, selected index 2.
Owner FSResID 146 is provenance only. Committed/cache options are separate; startup equality, AA/capabilities and absent SMTP credential are named fixture assumptions.
Live database, installed-DLL/profile bounds, native cache, credential presence and owner mode-list parity remain unverified.

Final executable SHA256 `2dd8672411325d7ffdc7a402d045cbdb82b7bbc1646e0c0b8758d3c4d87132ca`; own Lua DLL `7130bf90f4432f391209cb15bcd37c6510c803736f065f1573372c6f88b21444`.
Offline build and 44 Python checks, native self-checks, 390-vector schema plus 29 rejection cases PASS.
Source hashes match the final build. Self-check negative diagnostics are expected controlled rejection cases, separate from M1 diagnostics.
Memory gate: 210 checks, 198 admitted, minimum admitted 8078.1015625 MB; 12×60 s waits (720 s), minimum waiting sample 5287.5078125 MB.
No compiler/linker/shader compiler ran below 6144 MB; no process was killed. Exact waits and all readings are in evidence/status.

Role boundary **COMPLIED**: no analyst artifacts, `.env`, Firaxis DLL/EXE inspection, game or engine run.
Game DATA came through own loaders. No download, protected-input edit, install, push or merge.
Owner My Games was not written; copied mod DB/stores stayed byte-identical; store writes/resolution changes/apply interactions zero.
Concurrent A4b processes/outputs were not touched. Only authorized outside-tree output is the C3c pipeline status.

## Vectors and loader checks

| Family | PASS | FAIL |
|---|---|---|
| C2-DB | 16 | 0 |
| C2-DEFAULTS | 14 | 0 |
| C2-EDIT | 23 | 0 |
| C2-ENV | 7 | 0 |
| C2-EVENT | 14 | 0 |
| C2-GAME-menu | 8 | 0 |
| C2-GAMECORE-exposure | 9 | 3 |
| C2-INPUT | 10 | 0 |
| C2-INSTANCE | 12 | 0 |
| C2-LAYOUT | 18 | 0 |
| C2-LIFETIME | 6 | 0 |
| C2-LOAD | 28 | 0 |
| C2-LOCALE | 18 | 0 |
| C2-MOD-menu | 10 | 0 |
| C2-NET-menu | 7 | 0 |
| C2-OPTIONS-menu | 12 | 0 |
| C2-POPUP | 12 | 0 |
| C2-PREGAME-menu | 18 | 0 |
| C2-SCALE | 16 | 0 |
| C2-SCROLL | 15 | 0 |
| C2-STACK | 14 | 0 |
| C2-STYLE | 17 | 0 |
| C2-TEXT | 66 | 0 |
| C2-TEXTURE | 11 | 0 |
| C2-TIME | 6 | 0 |

- `C2-GAMECORE-exposure.missing-civilization-color-fallback`: actual.slot_0.PrimaryColors_components: expected [1, 1, 1, 1], got None; actual.slot_0.BackgroundColors_components: expected [0, 0, 0, 1], got None
- `C2-GAMECORE-exposure.rome-default-colors`: actual.slot_0.PrimaryColors_components: expected [0.941, 0.78, 0.0, 1.0], got None; actual.slot_0.BackgroundColors_components: expected [0.275, 0.0, 0.463, 1.0], got None
- `C2-GAMECORE-exposure.minor-colors-swap`: actual.slot_0.PrimaryColors_components: expected [0.9, 0.9, 0.9, 1.0], got None; actual.slot_0.BackgroundColors_components: expected [0.0, 0.0, 0.0, 1.0], got None

These three failures expose missing `InStrategicView` availability semantics: unchanged EUI selects packed numeric Color in the absent-global fixture, while vectors expect component tables.
The global read remains UNKNOWN; no callable stub, substituted EUI.Color or expectation change.
All old 291 expectations PASS; new 99 give 96 PASS / 3 FAIL. Loader: 147 packages + 441 entry digests + 117 DDS headers + 12 ggxml + 11 tile pairs = 728 PASS.
Pixel decode separately 104 PASS / 13 UNSUPPORTED.

## MainMenu and remaining frontier

All three SetCivNames resolve slot 0 Rome: Augustus Caesar / Roman Empire / Rome / Roman.
All 20 EUI core includes complete ResetCache with DATA. Map.GetPlot has zero observations because the guarded block is skipped with absent Game/Map.
The EUI lazy GameInfoCache PRAGMA/query/index path is additionally exercised by the GAMECORE vectors.
Shown sequence 37617→37633, own post 37631 `[6,"MainMenu"]`, RestoreUI 37643→37648, both return arity 0.
Settings loads occur before FrontEnd construction and again through Lua LoadPreGameSettings; the provider itself does not post RestoreUI.
Ordinary system queue records remain distinct; early LuaEvents calls are synchronous and never replayed. Native drain-frame timing is NOT RUN.

| C3b label | Before | After |
|---|---|---|
| Control.SetText | 1 | 0 |
| Locale/XML.String | 24 | 1 |
| Lua.callback | 2 | 0 |
| Lua.execute | 83 | 47 |
| include | 57 | 24 |
| EditBox.Obscure | 8 | 0 |
| Locale.Lookup | 1 | 0 |
| LuaEvents.ModBrowserSetDeleteButtonState.__call | 1 | 0 |
| Map.GetPlot | 20 | 0 |
| OptionsManager.GetMaxResolution | 1 | 0 |
| PreGame.GetCivilization | 3 | 0 |
| PreGame.LoadPreGameSettings | 1 | 0 |

Old-label remainder 72 plus 51 newly reached diagnostics = 123. Includes/cascades are counted separately; none are suppressed.

| New diagnostic | Count | Reason |
|---|---|---|
| Control.BuildInstanceForControlAtIndex | 3 | UNKNOWN/unsupported control method BuildInstanceForControlAtIndex |
| Control.SetToolTipString | 6 | UNKNOWN C2-TOOLTIP setter contract; passive string storage alone is not provider completion |
| InStrategicView | 28 | UNKNOWN cold-menu global exposure; absent in declared fixture, EUI selects non-Civ5 Color representation |
| Locale.Compare | 2 | UNKNOWN provider member: contract has no default |
| Locale.GetSupportedLanguages | 1 | UNKNOWN provider member: contract has no default |
| Locale.ToLower | 8 | UNKNOWN provider member: contract has no default |
| Path | 3 | UNKNOWN Path namespace/helper contract; absent in declared fixture |

The tooltip audit deliberately changed the intermediate 28 completed contexts / 111 diagnostics to final 22 / 123:
inherited passive SetToolTipString/SetToolTipType storage is not a contracted C2-TOOLTIP provider. Cold calls now reject it explicitly.
Separately contracted NET-menu LocalizeAndSetToolTip remains available.
Options stops at UI_4K OptionsMenu.lua:78 Locale.GetSupportedLanguages; spoken/current language, volume-knob and percentage calls after that point are **NOT RUN**.
`Path.GetFileName` is a later source expression; the observed failure is absent Path, before calling the function.
Every new provider has a public-contract/UNKNOWN mapping in evidence; all 18,817 exact typed call/callback records are retained in `client/out/m1-providers.json`.
All 45 paired contexts and all 96 includes have source/hash/result/failure-stage records in evidence and `client/out/m1-contexts.json`.

## Pixels and acceptance limits

The PNG shows industrial background, BNW logo, seven English menu labels, ornamental frame and version 1.0.3.279 at 3840×2160 / scale 2.
Three same-process hidden-window D3D11 backbuffer captures, after 600 ms settle, intervals 1378.3706 and 1066.2715 ms: **STABLE**, all RGB pairs have zero changed pixels/max difference/RMSE.
All SHA256 `7f1a77cfc2902902158c85f977d95d7c2a5f28c285fb481071e8f0d04643979d`: byte-identical to C3b. Execution progress did not change the frame.
M1 exit 2 is retained. No original/reference acceptance is inferred from this stability or screenshot.

- Overall M1 and all-hidden-context acceptance remain PARTIAL: 23 paired failures, 24 include failures, 123 diagnostics and 3 vector FAILs.
- InStrategicView cold-menu exposure has no public contract. The fixture keeps it absent and logs UNKNOWN. Unchanged EUI chooses packed numeric Color; three component-table expectations fail. No stub or expectation/tolerance change.
- After the exposure contract is supplied, native float32 row values versus exact decimal color expectations should also be reviewed; no additional native outcome is claimed here.
- Reached Locale.ToLower, Locale.Compare, Locale.GetSupportedLanguages, BuildInstanceForControlAtIndex, SetToolTipString and Path namespace behavior require public contracts. Path.GetFileName is the source reference; its function was not called because Path is absent.
- Options spoken/current language and audio knob APIs after line 78 are NOT RUN; no exception suppression, fabricated knob conversion or language list.
- EULA Unicode wrapping beyond the LegalScreen repertoire, rich-text/Unicode/IME edge cases, mixed-font baseline, exotic SQL/filter/cache behavior and M3 gameplay remain UNKNOWN or NOT RUN as specified.
- Profile is a Debug last-game DATA snapshot plus separately named runtime fixture. Live FrontEnd database/exposure, owner DLL bounds/bootstrap/cache/credentials/capabilities and ordered display-mode parity NOT VERIFIED.
- Original game, engine, native producer/frame scheduling, reference capture/pixel acceptance, interactive navigation and M3 are NOT RUN. This run did not inspect or use concurrent A4b processes/outputs.
- Final review is implementer/Ponytail self-review only; independent analyst/native acceptance is not claimed.

---

# A4 — M1 reference capture blocked before game launch

**STATUS: BLOCKED; verdict: NOT VERIFIED.** Computer Use returned the same native-pipe error on initial list_windows, its retry, and retry after resetting the JS session:
`Computer Use native pipe is unavailable: failed to connect native pipe: Не удается найти указанный файл. (os error 2)`.
No physical Escape was reported. No game or owner launcher was started; no app input was issued.
Retry and JS reset did not restore access; this was a connection error, not a timeout. The screenshot utility is read-only capture, not a replacement input driver.
The [Computer Use SKILL.md](C:/Users/Maks/.codex/plugins/cache/openai-bundled/computer-use/26.1002.52244/skills/computer-use/SKILL.md) says: "Do not spawn `codex-computer-use.exe`, search for the helper executable, or build a custom helper protocol client." No undocumented helper workaround was attempted; the blocker is the unavailable supported connection, not missing launch permission.

Worktree `C:\Dev\_Personal\_Mods\civ5-a4`, branch `codex/A4`, started at main `53f10e484e8537af7588089a4e91b915d24563af`.
A4 started 2026-10-10 14:24:16 UTC; report at 2026-10-10T14:36:32.387405+00:00. Within the 60-minute budget.
Tools commit `170a46f114d07e694ee4dad2f7b55be09cf73d0f`. Evidence/report commit is the commit containing this section; full final IDs are in the owner pipeline status.

## Measured profile and build

- Original game physical client rectangle and displayed version: **NOT MEASURED**. Required 3840×2160 is configuration only, not an observation of that game window.
- Own client: **3840×2160**, logical 1920×1080, scale **2**, hardware D3D11, displayed version **1.0.3.279**, no hover/click stimulus.
- Windows system/main-display DPI **144 / 150%**; desktop **3840×2160**, virtual desktop **[-1920,0,5760,2160]**. Secondary observed window DPI 96.
- OS GPU **NVIDIA GeForce RTX 3060 Ti**, driver **32.0.16.1692**, driver date 2026-09-04, desktop refresh reported 159 Hz. Own probe reports hardware, not an independent adapter-name query.
- Unchanged settings: FullScreen=0, WindowResX=3840, WindowResY=2160; launcher scale=2/smooth=1; Language=en_US, SteamLanguage=english.
- Steam was running (PID 19396); no authentication/update/agreement action was taken.
- `python client/build.py` succeeded offline. SHA256 **`17a79136312b1d2cd98d20eca43c0f8d7f3776bd9c51f0944d3aab0c69b26696`**; fallback executable was not used.
- Build memory gates: **14**, minimum **12972.06 MiB**. Own runs also gated above 6144 MiB; exact samples below. Initial commit free: 13266.01 MiB.

The C3b profile was copied byte-for-byte to `client/out/c3b-profile-original.json`; a used copy changes only six absolute paths under C3b output to A4 output.
The mod database and three named user stores were copied locally and stayed byte-identical to C3b. All three M1 runs report zero store writes and zero create attempts.
The copied profile remains a **declared synthetic provider profile**. Original source winners, package/skin registration order, active mods and reload/provider state are NOT VERIFIED.

| Own run | Start UTC | End UTC | Free commit MiB | Exit |
|---:|---|---|---:|---:|
| 1 | 2026-10-10T14:27:46.9985059Z | 2026-10-10T14:27:50.2874495Z | 13176.68 | 2 |
| 2 | 2026-10-10T14:27:51.2208659Z | 2026-10-10T14:27:54.3615174Z | 12783.27 | 2 |
| 3 | 2026-10-10T14:27:55.2805937Z | 2026-10-10T14:27:58.4415538Z | 12784.09 | 2 |

## Capture and stability

`a4_capture.py` uses ctypes, GetClientRect/ClientToScreen, per-thread physical DPI context, process/handle verification, and lossless zlib PNG.
It never launches or sends input. The pre-game test on Steam measured **3840×2159** client pixels at DPI 144; this is a capture test, **not an M1 reference profile**.
BitBlt returned an all-black image (retained). PrintWindow with PW_CLIENTONLY | PW_RENDERFULLCONTENT returned the Steam client image, inspected visually.
The tool now rejects all-black captures after preserving PNG/metadata. Actual DX11 capture remains untested.

There are **zero reference frames**; no original-menu version, mouse position (120,2040), two-second settle or reference animation region was observed.
Three own snapshots were separate normal screenshot-mode processes, with at least 600 ms after each completion and before the next start.
All three PNGs have SHA256 **`7f1a77cfc2902902158c85f977d95d7c2a5f28c285fb481071e8f0d04643979d`** (8,294,400 RGB pixels each).

| Pair | Max channel diff | RGB RMSE | Pixels >2/255 | Result |
|---|---:|---:|---:|---|
| own-1.png vs own-2.png | 0 | 0 | 0 | STABLE |
| own-1.png vs own-3.png | 0 | 0 | 0 | STABLE |
| own-2.png vs own-3.png | 0 | 0 | 0 | STABLE |
| ref-1/2/3 | — | — | — | NOT VERIFIED: missing |

## Regions: reference versus own

All rectangles come from own-tree physical rects. Regions overlap; button labels use the parent control rectangle because the tree does not expose a separate glyph-coverage rectangle.
**No comparison was performed and no diff.png was fabricated.** Missing measurements are null, never zero.

| Region | Own physical x,y,w,h | Max channel diff | RGB RMSE | Pixels >2/255 | Result |
|---|---|---:|---:|---:|---|
| background | 0, 0, 3840, 2160 | — | — | — | NOT VERIFIED |
| logo | 2580, 0, 1260, 400 | — | — | — | NOT VERIFIED |
| frame | 1436, 640, 968, 1008 | — | — | — | NOT VERIFIED |
| SinglePlayerButton | 1600, 748, 640, 90 | — | — | — | NOT VERIFIED |
| SinglePlayerButton.label | 1600, 748, 640, 90 | — | — | — | NOT VERIFIED |
| MultiplayerButton | 1600, 838, 640, 90 | — | — | — | NOT VERIFIED |
| MultiplayerButton.label | 1600, 838, 640, 90 | — | — | — | NOT VERIFIED |
| ModsButton | 1600, 928, 640, 90 | — | — | — | NOT VERIFIED |
| ModsButton.label | 1600, 928, 640, 90 | — | — | — | NOT VERIFIED |
| OptionsButton | 1600, 1018, 640, 90 | — | — | — | NOT VERIFIED |
| OptionsButton.label | 1600, 1018, 640, 90 | — | — | — | NOT VERIFIED |
| OtherButton | 1600, 1108, 640, 90 | — | — | — | NOT VERIFIED |
| OtherButton.label | 1600, 1108, 640, 90 | — | — | — | NOT VERIFIED |
| ExpansionRulesSwitch | 1600, 1198, 640, 90 | — | — | — | NOT VERIFIED |
| ExpansionRulesSwitch.label | 1600, 1198, 640, 90 | — | — | — | NOT VERIFIED |
| ExitButton | 1600, 1438, 640, 90 | — | — | — | NOT VERIFIED |
| ExitButton.label | 1600, 1438, 640, 90 | — | — | — | NOT VERIFIED |
| VersionNumber.label | 1856, 2112, 128, 24 | — | — | — | NOT VERIFIED |

## Label offsets

Offsets require a reference and are unavailable. Own bounds below are diagnostic threshold candidates (RGB minimum 145, channel spread ≤80; button components touching the rectangle edge rejected).
SinglePlayer and Exit still include decorative pixels; these are **not verified glyph boxes**. They do not establish baselines, shadows, advances or original logical/hit rectangles.

| Label | Own threshold candidate x,y,w,h | Reference bbox | Own-minus-reference offset | Result |
|---|---|---|---|---|
| SinglePlayerButton.label | [1624, 780, 430, 50] | — | — | NOT VERIFIED |
| MultiplayerButton.label | [1805, 871, 231, 28] | — | — | NOT VERIFIED |
| ModsButton.label | [1865, 960, 111, 29] | — | — | NOT VERIFIED |
| OptionsButton.label | [1838, 1050, 164, 29] | — | — | NOT VERIFIED |
| OtherButton.label | [1862, 1140, 116, 29] | — | — | NOT VERIFIED |
| ExpansionRulesSwitch.label | [1888, 1230, 64, 29] | — | — | NOT VERIFIED |
| ExitButton.label | [1615, 1471, 609, 45] | — | — | NOT VERIFIED |
| VersionNumber.label | [1861, 2114, 121, 22] | — | — | NOT VERIFIED |

Font-AA rim: **NOT APPLIED**. Actual glyph/layer coverage was not derived from ggxml/page geometry. No broad masks, alignment shifts, resampling or relaxed tolerance are used in comparisons.
The tool reports plain regional metrics, rejects dimension/stability gates, and never emits M1 PASS. Differences >16 anywhere or >2 outside every text-control rectangle establish FAIL;
other cases retain NOT VERIFIED until AA coverage and semantic/source/provider assertions are supplied. A text-control rectangle is not treated as an allowed AA mask.

## Visual result and checks

The own image shows the industrial background, BNW logo at upper right, ornate central frame, seven labels (SINGLE PLAYER, MULTIPLAYER, MODS, OPTIONS, OTHER, DLC, EXIT), and bottom version 1.0.3.279.
**Visual differences from the real game cannot be described without a reference.** The 1280×720 `preview.png` labels the missing reference on the left and shows the own image downscaled 6× on the right; it is explicitly not comparison input.

Both tools' synthetic self-tests PASS (PNG CRC/filter/RGB, geometry bounds, thresholds and stability); client --self-test PASS.
All **291 contract vectors across 21 families PASS / 0 FAIL** on this new build. These do not replace reference acceptance.
Each M1 run retains **202 diagnostics**, **115 Lua attempts**, **26 failed eager contexts**. MainMenu shown callback still stops at PreGame.LoadPreGameSettings before RestoreUI.
Original version provider result, IsHotLoad, touch, dedicated server, invitation/overlay state, source/include/activation order and original control assertions remain unavailable; no logging instrumentation or game files were changed.

## Preservation, exit and artifacts

The Win32_Process query at 2026-10-10T14:34:37.1945763Z returned no CivilizationV*, civ5host*, civ5-runtime or civ5_uiscale pythonw process.
Game exit code is not applicable: no launcher/game started. `stand/playlog.py` was not run because there was no A4 original-game session; using old logs would misattribute A3 to A4.

Protected input hashes matched before/after:

| Input | SHA256 |
|---|---|
| CvGameCore_Expansion2.dll | `4e861bb0b31298ed325902d7437535fdb715d7e5fda1b2fd5949c5be9dc43d37` |
| civ5_uiscale.pyw | `60103076304bad87de558c9985447b2e0a76786b89eb4d0367b0e659fea019e1` |
| civ5_uiscale.ini | `951dca6e6e797edf4ea6caa306157d0caaf26998311403a5fde6ad00a20f1b51` |
| GraphicsSettingsDX11.ini | `fa4b10732dc318152b15c43f8a47362897d04b22a96147d4cc836c41dd53d7f9` |
| config.ini | `22de2b1e0f3f4693eb68907b2b38dcd3d04ea9db821b5239578eda10a80ecb4d` |
| CivilizationV_DX11.exe | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |

Every generated PNG/log and captured JSON is hashed in `stand/evidence/a4-m1-reference.json`, together with build/profile/store identities, own source/font/asset hashes, UTC times and metrics.
PNG, logs and raw dumps remain under ignored `host/work/astra/20261010-a4/` / `client/out/`. Only the two stdlib tools, evidence JSON, HANDOFF paragraph and REPORT section enter git; each new tracked file is below 1 MiB.
Owner pipeline status is the only authorized write under the otherwise read-only `civ5` tree. No .env/private analyst artifacts, x86 host engines, downloads, exe patches, CEG work, game/mod/option/save changes, process kills, push or merge.

Remaining action: resume in a session with working Computer Use; repeat process/memory/profile gates, run the already authorized launcher route, capture three exact original-client frames, exit normally, then run the comparison.
Combined A4/Ponytail self-review, not independent review. Full M1 acceptance remains blocked.

---

# C3b — first visible unchanged MainMenu frame; M1 PARTIAL (10 October 2026)

The ordered implementer handoff is delivered in C++/Win32/D3D11 on `codex/C3b`.
FrontEnd.lua and MainMenu.lua complete top-level execution. The first saved
3840×2160 / scale-2 frame shows the original industrial background, Brave New
World logo, ornate central frame, seven buttons and version **1.0.3.279**.
There are no render diagnostics. The screenshot has no debug overlay and is
an implementation result with declared synthetic inputs, **not reference acceptance**.

All **291 vectors / 21 families PASS**, no skips or modified expectations;
`C2-TIME.promotions-expired` runs against the unchanged completed MainMenu.
Native loaders: **728 PASS**, independently **104 DDS pixel PASS / 13
UNSUPPORTED**. Python: **38 PASS**. Schema/self-check: 21 families, 291 vectors,
26 rejection cases. The ENV core-provider fixture and activation recording
backend are isolated vector stimuli, never M1 success stubs. Real
InstanceManager pooling and silent programmatic setters are exercised.

Every eager context remains accounted for: **45 attempted, 19 paired chunks
complete / 26 failed**; **70 include attempts, 13 complete / 57 failed**.
Total **115 chunks, 32 complete / 83 failed**. The genuine EUI fallback now
reaches Map.GetPlot in 20 contexts; increased include/Lua cascade counts reflect
that deeper frontier. Diagnostics fall **575→202**, with seven newly exposed
labels. MainMenu's hidden initialization callback succeeds, but its shown
callback stops at PreGame.LoadPreGameSettings before RestoreUI is posted.

## Ordered delivery

1. **IMPLEMENTED / owner activation NOT VERIFIED** — Explicit Assets/base FPK, eligible DLC/UI_4K/UI_bc1/skin mounts, activated imported mods only, reverse traversal/include order. All assumptions and selected source/read hashes in m1-mounts.json. Packed-entry basename integration regression fixed during M1 capture.
2. **IMPLEMENTED / gamecore frontier explicit** — Context environments, shared services, ordinary mutable MapModData with missing UI_bc1=nil. Real EUI fallback executes; M1 reaches Map.GetPlot UNKNOWN. Isolated C2-ENV fixture supplies explicitly named nonempty test core records only for its declared vector.
3. **IMPLEMENTED / dependency and external inputs conditional** — Typed menu providers and early version/invitation exposure; declared profile. Three named user stores plus mod DB copied under client/out. Actual M1 writes/creates=0; local probe returns 10 installed rows and 29 maps. Unknown dependency/preview states diagnose rather than default.
4. **IMPLEMENTED / interactive UNKNOWN retained** — Deferred local instances and instance data, owned table handles, real InstanceManager pooling, checkbox/edit/slider/pulldown/scroll chrome. Silent programmatic setters and EditBox:RegisterCallback(fn) verified. Input/IME/obscure/ScrollAnim pixels remain unmeasured.
5. **PASS** — 291 PASS / 0 FAIL in all 21 families, including unchanged MainMenu promotions-expired. Plain-space wrapping; no skipped failures or changed expected vectors. Unresolved text cases remain explicit.
6. **FIRST VISIBLE FRAME / overall PARTIAL** — Captured 3840x2160 scale-2 frame. 45 eager contexts attempted, 19 paired completions/26 failures; 70 include attempts, 13 complete/57 failed. 115 chunks: 32 completed/83 failed. 202 diagnostics, all retained; 27-label comparison and newly reached frontiers preserved.
7. **DELIVERED** — README, H1-following HANDOFF paragraph, REPORT top C3b section, stand/evidence/c3b-m1.json and authorized external impl-status. This is user deliverable 7; analyst handoff step 7 (Astra reference) is NOT RUN/outside scope.

## Vectors by family

| Family | PASS | FAIL |
|---|---:|---:|
| C2-DEFAULTS | 14 | 0 |
| C2-EDIT | 17 | 0 |
| C2-ENV | 7 | 0 |
| C2-EVENT | 7 | 0 |
| C2-GAME-menu | 8 | 0 |
| C2-INPUT | 10 | 0 |
| C2-INSTANCE | 12 | 0 |
| C2-LAYOUT | 18 | 0 |
| C2-LIFETIME | 6 | 0 |
| C2-LOAD | 28 | 0 |
| C2-LOCALE | 18 | 0 |
| C2-MOD-menu | 10 | 0 |
| C2-NET-menu | 7 | 0 |
| C2-POPUP | 12 | 0 |
| C2-SCALE | 16 | 0 |
| C2-SCROLL | 15 | 0 |
| C2-STACK | 14 | 0 |
| C2-STYLE | 17 | 0 |
| C2-TEXT | 38 | 0 |
| C2-TEXTURE | 11 | 0 |
| C2-TIME | 6 | 0 |

## All 27 original C3 labels

These are diagnostic occurrence counts, not an API-coverage or compatibility score.

| Original C3 label | Before | After |
|---|---:|---:|
| ButtonData | 18 | 0 |
| CheckBox | 56 | 0 |
| ContentManager.GetAllPackageIDs | 1 | 0 |
| Control.RegisterCheckHandler | 1 | 0 |
| Control.SetText | 2 | 1 |
| DownButton | 44 | 0 |
| EditBox | 31 | 0 |
| InstanceData | 18 | 0 |
| Locale/XML.String | 52 | 24 |
| Lua.callback | 6 | 2 |
| Lua.execute | 65 | 83 |
| MapModData.UI_bc1 | 20 | 0 |
| Matchmaking.IsLaunchingGame | 1 | 0 |
| Modding.GetInstalledFiraxisScenarios | 1 | 0 |
| Modding.OpenUserData | 2 | 0 |
| Network.IsConnectedToSteam | 2 | 0 |
| PullDown | 18 | 0 |
| ScrollAnim | 4 | 0 |
| ScrollBar | 48 | 0 |
| ScrollPanelData | 18 | 0 |
| Shuttle | 57 | 0 |
| Slider | 9 | 0 |
| StackData | 18 | 0 |
| UI.CheckForCommandLineInvitation | 1 | 0 |
| UI.GetVersionInfo | 1 | 0 |
| UpButton | 44 | 0 |
| include | 37 | 57 |

## Newly reached errors and next analyst scope

| New diagnostic label | Count |
|---|---:|
| EditBox.Obscure | 8 |
| Locale.Lookup | 1 |
| LuaEvents.ModBrowserSetDeleteButtonState.__call | 1 |
| Map.GetPlot | 20 |
| OptionsManager.GetMaxResolution | 1 |
| PreGame.GetCivilization | 3 |
| PreGame.LoadPreGameSettings | 1 |

- OptionsManager.GetMaxResolution: reached while initializing UI_4K Options; remaining cached options and selected mode indices need contracts.
- PreGame.GetCivilization: reached in all three SetCivNames contexts after the EditBox callback overload succeeds.
- PreGame.LoadPreGameSettings: reached in the shown MainMenu handler; RestoreUI posting/navigation after it is NOT RUN.
- Map.GetPlot: member lookup reached in 20 genuine EUI_core_library attempts. Preserve Game/PreGame tables; specify coherent Game/Map exposure, DB.Query, GameInfo/GameDefines and scratch-deal data next. DB.Query/GameInfo data calls are not yet reached in M1.
- LuaEvents.ModBrowserSetDeleteButtonState producer semantics: reached after check-handler registration. C2-EVENT does not authorize generalizing SystemUpdateUI queue behavior.
- Locale/XML.String: 22 missing arguments, one non-ASCII wrapping case, one inline-markup case remain. ContentSwitch SetText also retains its inline-markup error; eight obscure EditBox glyph cases remain.
- PremiumContent description for VPUI GUID 570F793E-FC33-417F-AE18-7CECCCDD5F85 has no localization row; no invented description.
- Installed listings/maps direct probes return real nonempty data, but those eager M1 callers remain behind earlier LuaEvents/EUI errors. Nonempty CanEnableMod and valid map preview without supplied coherent state remain explicit UNKNOWN.

The current 480 call/lookup/callback records retain arguments and results/arity
or explicit diagnostics. Newly successful paths include the three named user
stores (Scale is number 2; tutorial flags are nil), tutorial version 1, a real
scenario iterator row, package queries, version/invitation, cursor 0→1→0,
overlay-position validation and an ActivateDLC request. Its no-change effect is
justified by the profile's initialized matching DLC registry and empty active
mod imports. No original reload or engine call occurs. The full newly reached
provider list and evidence basis are recorded in JSON; it is not a complete
call-set difference against C3's absent embedded call list.

Direct own-provider probes, separate from blocked eager M1 callers, return
**10 installed listings / 29 maps**. Nonempty dependency and unsupplied map
preview inputs produce explicit UNKNOWN. A malformed disposable store yields
zero results with a SQL diagnostic. M1 writes/creates no user values; all four
original/copied database hashes and 31 original profile DATA hashes rechecked
unchanged. Copies stay beneath `client/out`; owner My Games is never writable.

## Reproduction, hashes and limits

[client README](../client/README.md) gives build/profile/capture/vector commands.
[Machine-readable evidence](../stand/evidence/c3b-m1.json) includes build source
hashes, all family results, the 27-label table, new providers/errors, mount
assumptions and selected source/companion hashes. Ignored `client/out/m1.png`,
`m1-tree.json`, `m1-mounts.json`, `m1-providers.json`, `m1-missing.json` and
`m1-lua.json` retain the actual frame and execution. `m1_report.py` regenerates
the diagnostic comparison from committed C3 evidence and current outputs.

- client.exe SHA256: `48b9d8080830f39d3e74ec2cce943a9e648221176858c7c16597f6e5404bb7ee`.
- our r1_lua.dll SHA256: `7130bf90f4432f391209cb15bcd37c6510c803736f065f1573372c6f88b21444`.
- m1.png SHA256: `7f1a77cfc2902902158c85f977d95d7c2a5f28c285fb481071e8f0d04643979d`.
- PNG signature/chunk CRCs, RGBA8 dimensions and all 2160 scanlines: PASS;
  visual inspection performed on the saved frame.
- Memory gate ≥6144 MB before every compiler/linker and runtime shader compile:
  **180 checks**, minimum **13084.14 MB**, **0 waits / 0 seconds**; no process killed.

Role boundary **COMPLIED**: IMPLEMENTER 14a; no `host/work/analysis/**`, `.env`,
Firaxis EXE/DLL inspection or game/engine launch. No protected install/mod/save,
launcher, fixture, pin, reference, vp-src, Bevy, main or other worktree changes.
Only authorized outside-worktree write is owner C3b impl-status. No downloads,
push or merge. Six ordered implementation commits precede this documentation
commit; exact IDs are in evidence/status. Final combined implementer/Ponytail
self-review is not independent acceptance.

The remaining UNKNOWN measurements and provider contracts are a bounded next
analyst task. No cold activation, positive online session, interactive
hover/click/typing/persistence acceptance or Astra reference comparison was run.
All such work remains **NOT RUN / NOT VERIFIED**. Existing historical reports
below retain their original scope and results.

---

# BV1 — PARTIAL: Bevy comparison delivered; M1 retains C3's provider blockers (10 October 2026)

**Proposal study, not a stack decision. C++/D3D11 remains the working spike.**
Bevy 0.20.0 / Rust 1.99.0 GNU builds with an isolated Cargo home and the bundled
rust-lld; mlua hosts Lua 5.1 through our existing host DLL. Final cold/warm release
builds: **452.956 / 0.781 s**; executable **101,492,224 bytes**, SHA256
`4249e5421cf898c5e46d7a2869a30879a251ac3976d3519bd046c29680efc6fe`.
All 15 build attempts passed the >=8192 MiB free-commit gate without waiting,
with four jobs. Cold sampled compiler/linker PrivateUsage peaked at
3,492,343,808 bytes. Early compile successes with a pre-main GNU-ld crash and
the initial missing-shader capture are retained as diagnostic failures.

The final **3840×2160 / scale-2** screenshot shows the industrial background
and diagnostic band, **no logo/buttons**. The same UI.GetVersionInfo and
UI.CheckForCommandLineInvitation calls block unchanged Lua. All **2,282 tree
nodes** and the source/order/completion trace match C3: 45 eager contexts,
95 Lua chunks, 30 complete / 65 failed, 575 diagnostics / 27 labels.
Vectors: **189 PASS / 1 FAIL**, all 190 attempted; promotions-expired remains
FAIL. Rust C1 loaders: **728 PASS**, with 104 pixel-decode PASS and 13 explicit
UNSUPPORTED DDS samples. Rust rejection/lifecycle checks and 4 + 37 Python
tests pass. PNG structure and saved images were checked.

Windows DXGI ETW re-measured the existing C3 executable read-only. Startup to
first PresentStop / median of 300 intervals / menu PrivateUsage:
**BV1 Vulkan 1.716640 s / 6.249650 ms / 693,553,152 bytes**;
**C3 0.766928 s / 20.943750 ms / 309,121,024 bytes**. C3 includes Sleep(16),
so this is application cadence, not a GPU-throughput ranking. Default BV1
selected RTX 3060 Ti, Vulkan, driver 616.92. Separate D3D12 run:
2.037810 s / 7.895350 ms / 1,066,733,568 bytes; PNG identical to Vulkan.
First present is not full UI readiness; reference acceptance remains NOT RUN.

Cargo.lock pins 416 registry packages; 298 downloaded crate archives total
39,853,664 bytes. Index-cache disk bytes are separately recorded; exact HTTP
metadata/transport bytes are NOT MEASURED. Official Rustfmt component provenance
was recorded before use and checked against the official manifest. Every
archive URL/SHA256, gate check, attempt and final artifact hash is retained.
[Assessment](../client-bevy/ASSESSMENT.md), [commands](../client-bevy/README.md),
[evidence](../stand/evidence/bv1-bevy-spike.json). Raw outputs: `client-bevy/out`.

**14a complied:** no analyst artifacts or Firaxis DLL/EXE were read/inspected;
no game/engine run, protected inputs or other worktrees modified, process killed,
push or merge. C2b was not read/touched. Persistent outside-tree output is the
owner status. Scope deviation: the ETW parser unit test initially created and
removed a synthetic XML fixture in OS Temp; corrected to ignored out and
re-tested. Self-review only. C shim/gamecore integration, map/units/gr2/terrain,
43-civ performance, long stability and original-client pixel acceptance are
NOT RUN; the assessment describes their design/coverage limits.

# C3 — PARTIAL: own x64 client runs; unchanged main-menu startup blocked (10 October 2026)

The client stack is **C++ / Win32 / D3D11 on the existing AMD64 host toolchain**.
Offline compile/link, hardware feature-level 11.0 device, system D3DCompile,
3840×2160 client pixels and scale-2 projection all run successfully. This is our
independent process; no original executable/library or gamecore was loaded.
[Build/run/test instructions](../client/README.md), [decision](../client/DECISION-stack.md),
[full evidence](../stand/evidence/c3-m1-spike.json).

**M1 is not achieved.** `client/out/m1.png` shows the real installed industrial
background and a red diagnostic band drawn with the owner's bitmap pages. It
has **no menu buttons and no Civ5 logo**. MainMenu stays hidden: unchanged
MainMenu.lua fails at `UI.GetVersionInfo`; the FrontEnd shown handler fails at
`UI.CheckForCommandLineInvitation`. The supplied specs do not define these
providers/defaults. They raise errors, rather than fabricate successful values.
The native M1 command exits **2** and preserves the tree, source hashes, Lua/API
trace and missing list. PNG CRC/dimensions/decompression pass; the saved image
was visually inspected. Reference capture/comparison: **NOT RUN** (later Astra).

All **45 eager contexts** are attempted, with **95 paired/include chunks**;
**30 chunks complete**, 65 fail and remain recorded. There are **575 diagnostic
entries / 27 distinct API or control labels**; counts are observations at these
failure frontiers, not a complete dependency inventory. The absent-gamecore
Game/Players/Map tables reject access; none was reached past the earlier
blockers, so M3 call coverage is **NOT RUN**. Missing providers include the EUI
MapModData bridge, Modding/content/Steam services and P1 control behavior. The
requested Instance factory still lacks its C2-INSTANCE ownership/lookup contract.

Behavior vectors: **189 PASS / 1 FAIL**, all 190 attempted. The executable is
passed inputs only, and Python compares retained expectations. Include-order
fixtures execute instrumented chunks in memory through the same Lua include
path; they do not claim successful full game-script startup. The failing
`C2-TIME.promotions-expired` cannot reach the unchanged promotion function after
the provider failure; FAIL is not converted to SKIP/PASS.

| Family | PASS | FAIL |
|---|---:|---:|
| C2-DEFAULTS | 14 | 0 |
| C2-ENV | 4 | 0 |
| C2-EVENT | 7 | 0 |
| C2-INPUT | 10 | 0 |
| C2-LAYOUT | 18 | 0 |
| C2-LIFETIME | 6 | 0 |
| C2-LOAD | 12 | 0 |
| C2-LOCALE | 18 | 0 |
| C2-POPUP | 12 | 0 |
| C2-SCALE | 16 | 0 |
| C2-STACK | 14 | 0 |
| C2-STYLE | 17 | 0 |
| C2-TEXT | 25 | 0 |
| C2-TEXTURE | 11 | 0 |
| C2-TIME | 5 | 1 |

C1 native loader results: **147 FPK package identities, 441 extracted ranges,
117 DDS headers, 12 ggxml metric/style inputs and 11 logical tile digests PASS**
(728 checks). Pixel decoding executes for **104/117 DDS samples**; **13 are
UNSUPPORTED**, with numeric float/FIC or unknown-mask interpretations retained
as limits. The tile hash check uses C1's zero-transparent measurement convention;
actual rendering samples tile zero per C2. No header/digest result is a rendered
pixel-conformance claim. Native synthetic checks PASS; 36 Python tests PASS;
C2 schema/reference validation and its 14 rejection cases PASS separately.

The VFS uses named C2 conditional sources, never C1 rank as native winner proof.
It verifies source hashes, records the include list and refuses unresolved
choices. Native mount order, blend/gamma/layer composition, sampling edges,
full markup/word wrapping, focus and reentrant lifecycle remain measurement
limits. Animation is the brief's static final-state M1 approximation. QPC
seconds drive our updates; original cadence/units are unverified.

Build SHA256: `5d9ac16f88f5db00dc6fd3f8adba09fed49d1ffcc756948907f3c2509433bae7`.
Our-host Lua SHA256: `7130bf90f4432f391209cb15bcd37c6510c803736f065f1573372c6f88b21444`.
Screenshot SHA256: `d354d7855ba81eafaddfd6c873a134c52700f41093374cba071d5224f5065a9b`.
Implementation commit: `b1683a952bfa928b33a27c0bca0b023516955331`; the documentation commit
only adds this report, README, handoff and evidence. Exact inputs/commands/hashes
and all per-vector results are in the evidence JSON; outputs stay ignored.

**14a COMPLIED:** no analyst artifacts, no Firaxis DLL/EXE opening, inspection or
disassembly, no `.env` read, game/engine launch, installed-data modification,
fixture/pin/reference/VP/main/other-worktree change, download, push or merge.
Game data was read only by our loaders; the only outside-worktree write is the
explicitly requested owner C3 status file. Local `codex/C3` commits only.
Ponytail self-review, not independent acceptance. Further M1 execution requires
public provider/Instance/bridge contracts; the question has been sent to the owner.

---
# R11 — owner game runs on x64; qualified paths PASS, overall PARTIAL (2026-10-10)

The owner's copied Europe Giant / Rome / 20-major game now completes deterministic
continuations from T128 and T139 on this branch's fresh **AMD64 / 43-civ / O1**
build. Two fresh processes per input have identical nine PATHS and native journals
at every completed turn. A v2 save at T149 reloads in two fresh processes and agrees
with uninterrupted play at T149–T152. R-CL1-02's saved Worker MOVE_TO is an explicit
legal action; the unchanged rejected-command guard passes its negative controls.
The PID-bearing `protocol.jsonl` transport trace is excluded from byte identity.

Overall **PARTIAL**: alternative trade Accept/counteroffer (R11-04) and hostile
warning response (R11-09) remain unsupported. The measured B1 paths have zero
command refusals and zero unsupported native calls. This is execution and
repeatability of these paths, not original-client conformance or arbitrary human
play completeness. An early inherited own-child termination is retained below.

[Main evidence](../stand/evidence/r11-owner-game.json),
[observed mandatory choices](../stand/evidence/r11-blockers.json),
[every refused/failed native control](../stand/evidence/r11-refusals.json),
[new profile](../stand/scenarios/r11_owner_game.profile.json),
[boundary contract](CONTRACT.md), [human client](../stand/play/README.md).
Raw runs stay under the D: junction; `host/work/r11/cleanup.json` lists disposable
runs, with deletion disabled.

| Requested item | Result and exact scope |
|---|---|
| Load sweep | PASS, 42 files / 41 unique SHA256, all required load stages and clean teardown, no unsupported calls, on both initial and final builds |
| T128 continuation | PASS, two fresh processes, T128→138, 112 commands each, 11 checkpoints × nine PATHS; 13 complete journals and every turn prefix byte-identical |
| T139 continuation | PASS, two fresh processes, T139→152, 29 commands each (first ten turns: 24); 14 checkpoints × nine PATHS; 14 journals and prefixes byte-identical |
| T149 v2 save/reload | PASS, separate ten-turn seed writes T149; two fresh reloads agree with the straight run at T149,150,151,152 and with each other, including reload-pair journals |
| R-CL1-02 | PASS, final six-command native/Rust control reaches T43; skip and premature end_turn remain honest unchanged-state refusals |
| Human decisions | Measured with named gaps. Exact legal options and all native reasons are preserved; unobserved types are NOT REACHED |

The sweep contains pre/post autosaves for even T90…T128, the separate CL0 T128
copy and T139. No odd-turn or T130…T138 copies were supplied. Three copied T0
files are outside the sweep. Every loaded input has 20 living majors and 41
living players in total, with the native 166×118 grid. Per-file bytes, full SHA256,
turn, alive IDs, stages and times are in item1 of the evidence. All 45 source
pipeline copies and private inputs were rehashed unchanged.
Owner T128: `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`,
1,842,543 bytes. Owner T139:
`020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e`, 1,983,032 bytes.
Final load timing: median **20.664s**, range **18.330–25.510s**.
This includes fresh process initialization, load, snapshot and teardown; it is
not an isolated DLL read timer. Inapplicable create/command/turn stages remain
SKIPPED and are not counted as PASS.

Measured seconds per completed turn, summary2 / persistent1 / perf0 / raw interval10:

| T128 destination | Run h | Run i | T139 destination | Run j | Run k |
|---:|---:|---:|---:|---:|---:|
| 129 | 18.136 | 17.540 | 140 | 23.024 | 19.189 |
| 130 | 54.762 | 67.655 | 141 | 8.772 | 8.537 |
| 131 | 102.174 | 125.722 | 142 | 9.869 | 9.262 |
| 132 | 46.091 | 48.734 | 143 | 14.423 | 12.167 |
| 133 | 57.212 | 59.236 | 144 | 32.954 | 28.014 |
| 134 | 65.734 | 70.498 | 145 | 23.333 | 22.133 |
| 135 | 60.613 | 62.864 | 146 | 17.933 | 18.884 |
| 136 | 54.487 | 51.410 | 147 | 13.457 | 15.135 |
| 137 | 64.951 | 59.944 | 148 | 12.880 | 14.563 |
| 138 | 58.658 | 52.851 | 149 | 9.990 | 11.248 |
| — | — | — | 150 | 16.251 | 19.556 |
| — | — | — | 151 | 10.155 | 12.023 |
| — | — | — | 152 | 17.015 | 18.316 |

First-ten means: T128 **58.282 / 61.646s**;
T139 **16.664 / 15.913s**.
These are wall intervals between first audited turn observations: B1 decisions,
native commands, full semantic/fog/guard checks, journal hashing and memory
sampling are included; these shared-desktop wall measurements are not CPU-isolated
benchmarks. At T130 each unit command also serializes raw state because the turn
is divisible by ten; the T130→131 intervals were 102.174 / 125.722s.
The native `turn: ... ms` clock restarts at diplomacy and reports only its tail;
it must not be described as total engine time. No speedup over the CL0 human
session, which includes different decisions and thinking, is claimed.

Idle native host memory from `host/client_memmap.py`, Windows `PrivateUsage`:

| Process | T139 bytes (MiB) | T149 bytes (MiB) |
|---|---:|---:|
| r11-t139-j | 210,182,144 (200.445 MiB) | 433,623,040 (413.535 MiB) |
| r11-t139-k | 210,194,432 (200.457 MiB) | 433,635,328 (413.547 MiB) |
| r11-t149-seed-c | 209,149,952 (199.461 MiB) | 431,132,672 (411.160 MiB) |

This is the footprint CL1 could not measure for the actual owner game: the
headless host including gamecore, Lua, DB and diagnostic allocations. It is not
an isolated gamecore heap or memory predicted removable from the original UI.
The CL1 T42 fallback has ten majors/three city-states and is a different game;
neither it nor these host samples may be subtracted from CL1 client memory.
The retained pre-ownership profile grew **213.873 MiB** on average
between T139 and T149 (two processes); the final profile grows **213.090 MiB**.
Its nine PATHS and gameplay journals also agree with the earlier profile.
`calls.jsonl` changes: wrapper destruction adds ReleaseGameCoreLock, changing
summary grouping/hashes. Separate controls record the exact count delta; the
strict cross-build byte comparison remains FAIL. Same-build repeats remain strict.
R11-11 fixes actual unowned temporary interface wrappers; this
whole-host comparison is not an allocation trace or a complete heap partition.

| Finding | Measured reason and final behavior |
|---|---|
| R-CL1-02, category1 / dependency2 | T42 Worker1541's saved MOVE_TO moved (65,33)/120→(64,33)/60 inside an end_turn then cancelled. `continue_mission` calls its real ResponseAutoMission; end_turn now refuses before updates until that explicit action. No rejection guard relaxation. |
| R11-01, category1 | Golden-age start callback exited78 at T139. Start/end now journal native durations/active bits; both directions executed (ends at130,132,134,134). |
| R11-02, category1 | State12 shared-friendship discussion had no response. Explicit Back0 completes the native request with friendship unchanged. |
| R11-03, category1 | State4 offer required ui.SetScratchDeal. Deep native deal storage preserves exact items; explicit Refuse0 clears them and invokes native DoTradeScreenClosed(true). |
| R11-04, category1, OPEN | Accept and editing/counteroffer remain unimplemented. The original legal alternatives and measured offer tuples are recorded; the displayed dialog states the limit. |
| R11-05, category1 / dependency2 | T146 IsModActivated lacked loader input. CIV5 v8 headers provide the exact three-mod/thirteen-DLC registry; absent Korea GUID correctly returns false. Fresh v2 clients require the matching registry. |
| R11-06, category3 | T149 Great Diplomat text supplies three values to a four-argument string. One VP line supplies the real resting-point delta; Genoa influence115/delta0 formats correctly. Strict localization stays active. |
| R11-07, category1 | Rome loses Great Library to another civilization: production29633→0 and native culture refund97. The guard requires new native before/after proof, exact cap, bank, integer rounding and culture delta. Other resets still refuse. |
| R11-08, category1 | T133 state13 warning (speaker14, Venice) was unsupported. Sorry1 follows native OnBack without a diplomatic event; friendship and recent assistance remain unchanged. All three validators agree. |
| R11-09, category1, OPEN | Original hostile button2 is unsupported; its source calls MEAN_RESPONSE, reduces assistance and may declare war. Native button2 NOT RUN; it is never treated as Back. |
| R11-10, category2 | T136→137 crashed with0xc0000094 in CvReligionAI::ScoreBeliefForPlayer. Loaded WorldInfo retained estimate0; selected Worlds/5 says132. Restore that one nonserialized rule after reading, preserving custom grid/save format/formula. Nine PATHS remain identical before the defect at128…136; both final ten-turn runs pass. |
| R11-11, category1 | GetGame returns a new reference-counted wrapper; chained calls never released it, including frequent callbacks and new trade paths. Existing CvInterfacePtr now releases temporary game/player wrappers in the connected host/load/save paths. Before/after controls measure memory and preserve gameplay journals; added lock releases explicitly change calls.jsonl. No general leak-free claim for unrelated interface types. |

The saved T128 BUILD_ROAD of Worker1628 is also measured: queued/needs_order=false
through T131, then route -1→0, empty mission and needs_order=true at T132. B1
preserves it. Sleeping Warrior1002 at T139 has moves120 but activity2: the old
movement-only heuristic refused; native readiness now keeps its saved sleep.

Mandatory choices observed: production, research, policy and diplomacy states
4/12/13/28; all exact lists and selected commands are in the inventory. The
existing declared `--intro-greeting close` policy closes one state0/INTRO greeting
from player19 at T145 and journals that real acknowledgement. Player-event,
Congress and promotion decisions were NOT REACHED in these windows. They are
not inferred from an empty list or the greeting event journal.

Validation: full173-TU x64 build PASS; unchanged original15 patch prefix plus
two R11 defect patches apply (17 x64 / 11 x86 **source-only**, no x86 execution).
Sparse interval10 versus full interval1 also agrees at three native boundaries
(initial, pending diplomacy, T140), including the exact public observation. This
is a one-turn profile control, not a thirteen-turn full-hash run.
Six historical tiny-map action/pin payloads × three native processes pass and
repeat. Their original binary identity intentionally differs from this new
profile and is recorded, not called a full old-pin PASS. Six Rust unit and100
protocol tests pass. Selected Python checks:75 PASS, one R6 native opt-in NOT RUN,
one unchanged expected R-B4-05 failure (M1 turn44 outside20…40).

Failed experiments remain FAIL in the refusal ledger: the first MOVE_TO guard
mistook private empty `[]` for null; a probe used a nonexistent production getter;
the first state13 probe missed the Python allowlist. EOF is retained as secondary
transport evidence, alongside the actual unsupported callback, guard or crash.
The first MOVE_TO guard failure let inherited containment terminate its own host:
**constraint deviation**, not erased by later PASS. The final owner-game profile
keeps guard failure and closes the pipe, waits for native EOF teardown, never
kills; an actual invalid-unit control verifies this. No foreign/game process killed.

No game or x86 launch, installation, downloads, push/merge, old-pin recapture,
protected fixture/policy/fake-host change, or preserved run/input deletion.
Existing unit suites create/clean their own TemporaryDirectory fixtures, so
zero temporary-file deletion is not claimed. Only this worktree/private VP tree
were edited, plus the explicitly requested final main-tree status file; `.env`
was not read. Analysis used this branch's own DLL/PDB symbolization and native
rule getters, with artifacts under `host/work/analysis/r11`; no closed-client
disassembly/decompilation. Native MOVE_TO exhaustion/cancellation, non-culture
consolation and pre-versioning WorldInfo reads are not qualified.

Two local VP commits: `f9a1bb5456aaea8ef7ac08f6ea35363f1b4928cf` (notification),
`9e8ef4dcc79f7418128e2aec92fe903130a8b095` (world rule). Patches and unsent upstream
drafts are under `host/vp_*` and `mods/upstream/r11-*`. Exact root/VP commit lists,
commands and final status are in the owner-requested
`C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/R11/impl-status.md`.
Combined R11/Ponytail self-review only; no independent acceptance.

# CL1 — PARTIAL: client session measured; x64 continuation blocked (2026-10-10)

CL1 analyzes the completed CL0 Europe Giant / Rome / 20-major session and runs only
copied x64 headless binaries. No game launch, installation, client implementation,
binary analysis, VP/fixture/pin/policy changes, downloads, push or merge.
[Session manifest](../stand/evidence/cl1-client-session.json),
[surface tables and top 50](../stand/evidence/cl1-surface.md),
[memory timeline](../stand/evidence/cl1-memory.md),
[draft mandate §8l](work/pipeline/CL1/plan-8l.md).
The historical CL0 preparation section below describes the pre-session state; CL1
and the updated real-game evidence supersede its `NOT RUN` client placeholders.

## Session and counting boundary

Input: `AutoSave_Post_0128 BC-0800.Civ5Save`, SHA256
`613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`.
Its header is T128; after the automatic remainder of the AI round the client is T129.
Report 1 covers load/resume. Reports 2–11 are the ten manual rounds to T139, and
report 12 is shutdown at T139. The manual window is **895.938 s**, whole DLL session
**1,522.156 s**; the **433.906 s** tail includes T139 UI/idle/save/teardown, not a new turn.
All 12 JSON/text pairs have one build/PID, consecutive markers and monotonic counters.
`unknown_origin_count` is **0**, retained separately from external calls.

The preserved input copy is intact. The finish receipt records a changed original
autosave (consistent with a permitted automatic save, cause not traced), so the old
procedure's source-unchanged condition did not pass. The finish brief superseded the
old save name: `astra-cl0-20261010`, SHA256 `020749c8…`, was saved at T139. Exit was
`0x0`; no new crash. Fable's restoration receipt records V3 `4e861bb0…` restored.
CL1 checks receipts and preserved bytes, not a fresh installation census. The duplicate
launcher start/early-exit lines are retained; PID 3156 plus process creation time and
the shutdown report identify this session, rather than the playlog headline.

| Family | Catalog | Called entries, all origins | Calls, all origins | External entries | External calls |
|---|---:|---:|---:|---:|---:|
| C++ interfaces | 1,104 | 470 | 137,748,662 | 463 | 137,378,416 |
| C++ helpers | 406 | 202 | 270,220,199 | no origin instrumentation | 0 recorded |
| Lua bindings | 3,471 | 626 | 31,228,669 | no origin instrumentation | 0 recorded |
| Export | 1 | 1 | 22,299,983 | 1 | 22,299,983 |

External means return address outside this gamecore, including client support DLLs;
it is the measured exe→DLL approximation, not an exe-only caller-module trace.
The headless sets have 180 C++ entries, 51 Lua bindings and one export. Their actual
intersection with this session is **123 / 35 / 1**: the observed difference is
**340 C++ definitions across 35 classes, 591 Lua bindings, zero new exports**.
Of the additional native definitions, 217 occur during the manual-turn window;
the rest require load or the T139/shutdown tail. Helpers are fully tabulated but
cannot be classified client-only from the headless boundary list.

During the ten rounds, additional C++ entries account for **30,140,824 calls**
(**3,014,082.4/round, 33,641.640/s**); additional Lua bindings account for
**20,751,473 calls** (**2,075,147.3/round, 23,161.729/s**). The entire native boundary,
including shared entries/export, has **99,069,611 calls** in that window.
These are wall-clock rates, including UI dwell time and measurement overhead.
Lua/native counters describe different layers and must not be added as an RPC packet count.

Largest additional class groups by calls include GameContext, Player and PreGame;
by entry count: PreGame 65, GameContext 42, Game 39, Player 24, Unit 23, Plot 20,
City 14. Source headers bind the actual most-derived bases, including ICvUnit2
(extends ICvUnit1), ICvPlot1, ICvCity1, ICvPlayer3 and ICvGameContext3.
All 4,982 entries, including zeros, have session totals and three-counter interval
deltas in four JSON tables under `stand/evidence/cl1-entries-*`; each is below 1 MiB.

The notes cover main menu/Mods/load, map and unit orders, Library/Forge production,
France/Venice/Spain/Carthage diplomacy, Military Strategy discovery and the full tech
tree (Iron Working). IGE was enabled but not opened. At the last memory point an
event choice was pending; the finish operator first observed Save Game already open.
Lua.log records `CITY_EVENT_NOMADS_CHOICE_1`, but the actor/time of that choice was not
observed. Saving and exit menus belong to the shutdown tail. **Counts depend on these
screens, their dwell time and frame rate.** Separate per-screen rates and a UI-only
Lua list are **NOT RUN: the instrumentation has no screen/context identity**.
The 626-name list is observed client-session Lua, including gameplay/map scripts.

## Memory and x64 load result

Sizes below are MiB (2²⁰ bytes). PrivateUsage, committed PRIVATE and IMAGE are separate
accounting views; do not sum them. Each point in the full 83-sample timeline has its
own UTC time, source path and SHA256. Only the five named points have verified turn tags.

| Point | T | PRIVATE committed | PrivateUsage | IMAGE | Largest free | Largest free below 2 GiB |
|---|---:|---:|---:|---:|---:|---:|
| Menu | — | 1,079.484 | 1,225.168 | 440.660 | 2,008.949 | 113.312 |
| Loaded | 129 | 2,411.223 | 2,571.645 | 455.930 | 759.438 | 0.543 |
| Manual round 1 | 130 | 2,406.566 | 2,567.031 | 455.930 | 727.812 | 0.543 |
| Manual round 5 | 134 | 2,451.238 | 2,611.820 | 455.930 | 596.938 | 1.000 |
| Manual round 10 | 139 | 2,459.668 | 2,620.281 | 455.930 | 596.938 | 0.543 |

Loaded IMAGE is **101.098 exe + 20.211 gamecore + 204.137 D3D/driver + 93.762 system
plus 36.723 other MiB**, unresolved IMAGE zero. MAPPED is 84.957 MiB at the named loaded
points. These are mapped module/file extents, not assets/UI/core heap sizes. Unpacked
assets and imported-library allocations may be private. The 20-second series finds
the 596.938 MiB free-block floor already at 23:20:57 UTC; its sampled post-load
PrivateUsage maximum is 2629.867 MiB at 23:30:08 UTC. No exact turn is invented for those samples.

The gamecore allocation counters are unusable for live ownership: global `live_bytes`
is negative in every report (shutdown **−4,282,082,246**). Only consecutive allocated/
requested deltas are used. Across ten manual rounds, global new/delete allocates and
requests **3,473,557,503 bytes**, **331.264 MiB/round / 3.697 MiB/s**; wrapper heap
**209,639,252 bytes**, **19.993 MiB/round / 0.223 MiB/s**; direct malloc **0** in the
window (20,992 bytes at load). This is allocation traffic, **not live gamecore heap**.

The exact copied input was attempted on the retained B4 **43-civ / O1** profile
(executable `5d636887…`, DLL `64094383…`, matching the B4 owner_2 receipts).
It fails before readiness: **exit 78**, `FDataStream::Read.string_length
[5648,1868963955,50291095]`. A descending scan checks all copied pre/post T90–128
inputs and archived T47; the final CL0 T139 and post-session T128 copies also fail.
**43 failed loads** retain their exact reasons. The newest loadable copy in this
bounded corpus is **T42**, SHA256 `1d33803576936e363dc3ea2118cce03c2570bb7ce474ec6806c6306de8ec8ab5`.
Its idle x64 process has **175.086 MiB committed PRIVATE,
177.527 MiB PrivateUsage, 46.031 MiB IMAGE**,
of which gamecore IMAGE is **17.125 MiB**. This is the whole
headless process (core plus adapters/Lua/databases/diagnostics/allocator slack), not
a module-owned heap. The snapshot has **10 live majors, 3 live city-states and
barbarians**, map **166×118**: it differs in population as well as turn from CL0.

**After two turns: NOT RUN.** Two guarded interactive attempts stop at T42 with
`rejection: snapshot changed at players[0].units[3].moves`: Worker 1541 executes a
saved route during a rejected end-turn request, moving (65,33)→(64,33), 120→60 moves.
An explicit Worker skip is also rejected as not applicable. The existing batch
`--turns 2` path likewise fails, exit 2, `the human cannot end the turn: 1 skips,
1000 presses`; teardown passes and the game remains T42. All guards are unchanged.
The prior idle load sample and batch validation sample are retained separately;
neither substitutes for T44. **47 x64 host processes total; no x86 host or game
launch by CL1.** Exact commands, hashes, samples and failure receipts are in
`cl1-memory.json#x64`. The requested same-state memory comparison remains **NOT RUN**.

Additional points: owner V3 at approximately T100 (00:38:25 MSK) has PRIVATE committed
**2525.863**, PrivateUsage **2689.121**, IMAGE **451.531**, largest free **521.0625 MiB**.
A3's 00:10:20 launcher line reports private **2349**, address use **3044/4096** and
largest free **1004 MiB**, truncated by `>>20`; the A3 session ends at T6 but the line
itself has no turn tag. These are different states/processes, not matched controls.

## Client decision table — measurements, not a recommendation

| Measured quantity | Fork A: x86 proxy DLL in original client → x64 server | Fork B: own client, UI framework 1:1 under decision 21 |
|---|---|---|
| **340 additional external C++ entries**, 35 classes; **3.014 million/round, 33.642 thousand/s** in the manual window. Whole observed native surface: 463 C++ entries plus export. | This is additional observed forwarding coverage; shared entries/export still matter. Millions of getter/identity/lifetime calls make an unmeasured one-call/one-RPC assumption unsafe. **NOT RUN:** payloads, batching/caching semantics, throughput/latency, callbacks, reentrancy and pointer/string ownership. | This is the observed native API consumed by the original client in this workload. **NOT RUN:** all-screen/late-game/multiplayer coverage, framework semantics and own-client call pattern. Counts do not price implementation effort. |
| **626 Lua bindings observed; 591 additional**, 20,751,473 additional calls/10 rounds; UI-only attribution unavailable. | Preserving the original Lua/UI still requires correct bindings and object lifetimes across the boundary. **NOT RUN:** context attribution, cross-process userdata/closure/state handling and synchronous/reentrant behavior. | Decision 21 requires existing XML contexts, Lua screens, atlases, fonts and shaders unchanged on a 1:1 UI framework. This list is a workload inventory; **NOT RUN:** UI-framework API/layout/rendering/input/lifecycle parity and unchanged-screen acceptance. |
| DLL→exe **static** current surface: **432 = 110 implemented + 47 policy noops + 275 unsupported**; deprecated UI adds **148**. | A return/callback path is part of the boundary. Static declarations give no callback rate. **NOT RUN:** dynamic use, payloads, order, thread affinity and nested calls. | Current host implementation is a bounded base; noops are not implemented UI behavior. **NOT RUN:** required reverse operations and their original-client semantics. Identity/destructors and imported libraries remain separate CL0 inventory items. |
| Client PrivateUsage **2571.645→2620.281 MiB** at T129→139; gamecore IMAGE **20.211 MiB**. **x64 fallback T42: **177.527 MiB PrivateUsage**; after two turns **NOT RUN**.** | The amount removable from the x86 process is **NOT MEASURABLE from CL0 allocation counters**. Requested T129 x64 comparison is **NOT RUN** after the load refusal; fallback state differs. Original renderer/UI address pressure remains to be measured after an actual offload. | The x64 core process measurement covers only headless runtime. **NOT RUN:** own renderer/UI/assets private bytes, total own-client footprint and same-state decomposition. No subtraction of the fallback from T129 client bytes is valid. |
| Largest free block **759.438→596.938 MiB** after load; below 2 GiB **0.543–1.000 MiB** at named loaded points. | The original x86 address-space/fragmentation limit remains relevant even with an x64 server. **NOT RUN:** whether the removable core volume creates sufficient contiguous space for this renderer/UI. | A 64-bit process removes the original x86 address-range limit, but **NOT RUN:** actual own-client allocation pattern, memory growth and long-game stability. |
| Existing text evidence: `lua51_Win32.dll` file offsets **0x2f05** (7 Oct, official DLL) and **0x2ef7** (10 Oct, V3), classified by the prior reviewer as **luaL_unref**. At 01:41:16: AV read 0x60 during InGame teardown, no gamecore frame in the recorded stack; low-2GiB largest block **1152 KiB**. | The original exe-owned Lua teardown path remains. Moving the core alone does not remove that code path. **NOT RUN:** whether memory relief changes the failure and its actual root cause. Fragmentation is context, not established cause. | The original exe teardown path is absent, but a 1:1 framework must still handle Lua/context lifetime correctly. **NOT RUN:** lifecycle compatibility, regression reproduction and stability. No binary analysis was performed by CL1. |

The text crash log also contains a second 10 Oct occurrence at 02:09:36 at 0x2ef7,
before CL0 PID 3156 began; it is retained separately. Sources are the existing
[owner playlog](../stand/playlogs/2026-10-10-001748.md) and the hashed text-only
`host/work/cl1/client-crashes.log`. CL0 itself exited normally despite very small
low-2GiB blocks, so these measurements do not establish a deterministic crash threshold.

## Reproduction and verification

```powershell
python -m host.cl1_surface --session host/work/cl1/session --interfaces host/work/cl1/interface-classes.json --out stand/evidence
python -m host.cl1_memory --session host/work/cl1/session --x64 host/work/cl1/x64-measurement.json --out stand/evidence
python -m unittest host.test_cl1_surface host.test_cl1_memory host.test_client_memmap host.test_cl0_probe -v
```

Ten pure tests pass, including a tiny synthetic snapshot pair, shutdown separation,
set intersection rather than cardinality subtraction, unknown-origin isolation,
counter/catalog rejection, negative allocation-live drift and memory accounting.
All per-entry initial + ten deltas + shutdown totals reconcile to the raw reports;
session-copy and generated-artifact hashes are retained. New git files are ≤1 MiB.
Raw snapshots, databases, save copies, binaries and x64 journals stay in ignored
`host/work/cl1/`. Exact x64 commands/outcomes are in its receipts.
Combined CL1/Ponytail self-review only; independent review and architecture selection
remain with Fable/the owner. The absence of a measurement is not converted into PASS.
# R10 — five engine changes measured; overall PARTIAL (10 October 2026)

R10 adds supported deterministic runtime-save v2, fixes the three measured VP
defects and the owner turn-47 import, and exposes visible river edges and native
citizen needs. New saves default to v2; matching-profile v1 loads retain v1 on
resave. Both final standard/43 x64 builds pass, including all 173 VP translation
units. All 15 x64 / 9 x86 patches apply in the documented order. Existing fixtures,
pins, policy reasons, fake_host and reference inputs remain unchanged.

| Item | Measured result |
|---|---|
| Reload cause | Category 2: lost `CvBuilderTaskingAI::m_assignedDirectives`. Restored worker assignments complete road plots 8987/1319 before route planning. Clearing only this map recreates 16 differing bytes at turn 101, first 24479951, scores 2171→2161 and 1535→1525. |
| Supported v2 | Final cf9a87b gate: **PASS**, two fresh save100→load105 processes, 12 checkpoints, 108 PATH fragments, all ordinary and expanded v2 writer bytes. Ordinary lengths 100..105: 40464019/40667037/40848693/41029306/41118542/41334178; expanded: 59112267/59341181/59504457/59708092/59805136/60022712. Earlier ordinary-writer gate: **PASS**. Ordinary explicit-v2 triplets: 9 engines PASS; default-v2 triplets: 9 PASS; legacy-v1 retention: 3 PASS; normal Rust new/reload: 2 PASS. |
| Official x86 | Official VP 5.4.6 SHA256 `65b26615d1138ce49d2e1deb79cdceffe67a37e0c70af8f22a3073b137f2570b` reproduces both exact score shifts in two fresh reloads, both exit 0. Category 4 is established for this DLL in the x86 host. Straight run reaches 105 then hits existing R4-07 teardown CRASH; smoke also crashes during teardown. No original-client claim and no x64 residue waiver. |
| Three VP defects | Seven espionage vectors clear before read: x64 and Austria x86 controls PASS (43→86 negative control, fixed43 in all64 players). Trait combat improvement initializes to `NO_IMPROVEMENT`. Team writer is `m_aiIgnoreWarningCount[64..79]`: source reset loops now cover allocated80; poison changes64 bytes before the fix, zero team-block bytes after it. S1/S6/M2 raw regeneration PASS; only R-B4-04 expectedFailure removed. |
| Owner turn47 | Category 2: CvGame name hashes use uint32, including arithmetic and three containers. First great-person hash at5473 is four bytes, not eight; map RNG begins5477. Two repaired loads consume39866910 bytes exactly (CvGame end183942); combined player display/audit also PASS. Original SHA256 `cec9196a706c45a37e419ab25ee714bdf4eb99a0a4672ee2b96777eb23a9ec59` unchanged. |
| Rivers | Add `current.river_edges` E/SE/SW from native plot getters, visible only. Two fresh positive fixture runs agree; owner copy has549 fogged plots with current:null. Both clients audit shape/visibility, view renders edges, new profile preserves old pins. |
| Happiness | Add `details.economy.citizen_needs` and city components from native getters. S6 old7/0/15 versus needs9/29/15; city famine29. Owner47 total5 with component sum8 demonstrates native capping. Existing counters retain their meanings; CONTRACT documents zero-city and ratio semantics. |

A separate check of the complete **extended v2 writer** found 190 cache bytes
changed immediately at turn 100 (59112267 bytes, first14739924), despite the
ordinary-writer equality above. Writer/PDB trace identifies CityStrategyAI yield
modifiers and abundant/deficient yield indices. CvCity::read recalculated them
with PrecalcYieldStats after restoring them. The v2 path now retains those saved
values; ordinary imports keep their existing recalculation. Fresh final gate for
both complete writers and all nine PATHS: **PASS**. The initial expanded
stream FAIL remains in evidence; it is not hidden behind the ordinary writer.

The official turn-101 stream contains unique tuples `(8344,0,2171)` at24479836
and `(1189,0,1535)` at32241783. Both reloads instead contain `(8344,0,2161)`
at24501910 and `(1189,0,1525)` at32282789; opposite scores are absent. Their
stream sizes are40667038/40739167/40739168. All raw and nine-PATH official
straight/reload differences are retained. The causal field is explicitly saved
in v2 even though the official DLL also loses it.

Publication validates the constructed v2 envelope before creating a temporary
file. Native decoder/publication controls pass: v2 31+6; v1 28+6. The R8 diagnostic,
builder loss/poison and trace patches remain research-only. The production patch
order, complete field list and lifecycle are in [save_format.md](save_format.md).
Each VP defect has a separate tracked patch, private VP commit and PR text under
`mods/upstream/`. The private VP base required reconciliation of 21 already-merged
source/header files before the final builds; no other worktree was modified.

Self-review also caught a new host lookup restricted to one DLL basename. One
native renamed-DLL control reproduced the refusal before publication; binding
the v2 export to the actual loaded module fixes it. The alias triplet, basename
v1 triplet and basename B3 v2 load all pass (seven engines after one negative).
Both hosts rebuilt and the34 host tests passed again. Final ordinary identities:
`stand/scenarios/r10_engine_final.profile.json` / `host/out/r10-final-production3`.
After the cache fix, five further engines pass: ordinary default-v2 triplet,
original Austria R6 events/refusals and its frozen v2 B3 load.

Final Python suites: stand134 (34 skips), host34 (3 skips), bench64 (2 skips and
one expected failure), play31 (2 skips), all PASS. The closing run passes all
11 Rust protocol files/96 methods, including four display tests; cargo4 unit
tests also PASS. Final historical `stand.test_real`: **PASS**, 48 engines
with explicit x64 identity with unchanged fixture/pin/assertion inputs.
Its defect/name-hash/river profile is distinct from the later needs/v2 profile;
the latter has final production save/load, B3 and Huge43 byte controls.
The unchanged full/final method was additionally repeated for all six scenarios
on the final production DLL and host: **PASS**, 12 native engines.
The private runner waits without terminating a native process; it changes no
assertion, fixture or pin. The 36-engine batch/Rust method was not repeated on
this last profile. All 38 patched source files match the final apply-check tree.
The final Python self-review also caught v2 details being accepted in observation
v1. A new negative test reproduced it; the one-line version condition restores
the legacy boundary. Stand/bench/play suites pass again and one further native
B3 v2 load/audit passes. The Rust validator already enforced this boundary.
Native B3 v1/v2 and final-production v2 frozen loads PASS. Final B4 uses34 engines:
eight supported recipes repeat in 32 build/load processes, while M1 build/load
again succeeds at turn44 but fails the20..40 design limit. S4 remains approved
SKIP, R-B4-05 remains expectedFailure. Loading turn47 does not restore M1 coverage.

Overall PARTIAL deliberately retains the historical enabled R1 NULL-Text oracle
FAIL (R4's empty-String contract differs), official x86 teardown CRASH, and M1
coverage. No failed result is relabelled PASS. Seven x86 engines were launched
one at a time under the shared mutex and `stand.pipeline.engines_running` gate,
after waiting for game/CL0 blockers. No game launch, installation, download,
deletion, .env read, push or merge. Protected 36 hashes and the original dirty VP
worktree diff/status agree; all new Git files are at most1MiB. Binary analysis:
no disassembly; only source/PDB writer-reader tracing and explicit copied inputs.

**Hard-constraint deviation:** R10 invoked the existing stand runner for an early
full-journal x64 run; its 600-second timeout killed that process. The failed run
`stand/runs/20261009-234133-new-1` is retained. The sibling engine was left alive
after removing its task runner and later exited0, with 646985212 journal bytes.
That later PASS does not erase the violation. No foreign/game process was killed.

Exact hashes, original checkpoint bytes, argv/PIDs, per-experiment counts, failed
attempts and limits: [r10-engine.json](../stand/evidence/r10-engine.json).
Counts overlap for shared owner/river checks; no invented global total is given.
The supplementary watcher has a sampling gap and possible PID reuse. Cleanup
locations are listed in `host/work/r10/cleanup.json`; delete nothing.
Owner status: `C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/R10/impl-status.md`.
Local commits only. Ponytail self-review, not independent acceptance.

# R10 commit 0 — PASS for the required merge controls (2026-10-10)

Both complete 173-TU O1 x64 builds pass from merged `b0c275b`, including explicit
`--major-civs 43`; all nine tracked patches apply. The six historical scenarios pass
both unchanged `stand.test_real` methods on the explicit x64 identity profile: 36
batch/Rust processes plus 12 full/final diagnostics. All 17 perf/big-game/pins checks,
R6 event/refusal/save, exact Sonnet mission and native details controls, R7 journal
and sparse-ten-turn controls pass. Congress and both diplomacy branches also pass. A fresh Huge43 save at 100 loads in two fresh
processes with byte-identical original JSON for all nine PATHS immediately. The
100-turn R9 control has 24 correct and zero truncated target-name Lookups; exact ownership passes.
The immediate native stream remains unequal: 40,464,123 versus 40,541,219 bytes
(+77,096), with differing game/player hashes. This is retained as raw FAIL, not
reload-determinism acceptance or a category-4 classification.

Two path repairs are required by this checkout's D: junctions: use the recorded
linker object/output paths for the isolated R6 probe, and retain the CLI's absolute
worktree host path. Direct R6 checks also set their private run directory as cwd.
Existing tests and engine behavior are unchanged.

Baseline stand/host/bench/play suites and Rust 4+94 pass (opt-in skips remain explicit).
The additionally enabled historical R1 native test FAILS: it still expects exit78
for SQL NULL Text, whereas the R4 contract returns an empty String; its old probe
returns41. Neither that historical test nor the measured R4 behavior was weakened.
The exact R4 empty-NULL oracle and all four subsequent refusal cases pass in a
separate derived control; the original test is unchanged. This known contract
mismatch is not counted as a passing historical host-native suite.

R10 items 1–5 are NOT RUN at this commit. No category-4 reload acceptance, game/x86
engine launch, installed-file change, download, binary analysis, push or merge.
Exact commands, hashes, process counts and raw/immediate distinction:
[R10 evidence](../stand/evidence/r10-engine.json), `host/work/r10/`.

# V3 unit-name lifetime — DONE: verified x86 V1+V2+V3 candidate (2026-10-09)

Candidate: `C:\Dev\_Personal\_Mods\civ5-v3\host\out\v3\CvGameCore_Expansion2.dll` (I386, LLVM19 Release, 43 civs, 16,983,552 bytes).
SHA256: `4e861bb0b31298ed325902d7437535fdb715d7e5fda1b2fd5949c5be9dc43d37`. **Not installed.** Fable performs installation after
acceptance with the game closed, a V2 `.bak` next to the DLL, and `mods/hashes.json` updated.
Keep the existing backups; the new V2 backup can be named `.bak-v2-07c7374c`.

VP branch `codex/V3`, commit `8b854145820fb2317dd708da78350f06d9eb37dd`, starts at `codex/V2`
`fc377593`. The sole tracked source change is `CvUnitClasses.cpp`: return the live
table entry's `c_str()` or NULL. The tracked R9 patch applies unchanged; no new patch
for the same defect. The V1/V2 reference recipe and LLVM19 inputs match; 172 ordinary
VP source units plus the PCH and clang shim were built. The generated version marker
changes to identify the new commit; no gameplay source other than the getter changes.

| Check | Result |
|---|---|
| I386 exact-body ownership control | V2 FAIL as expected; V3 PASS, all four cases |
| Real name Lookup sample | V2: 0/3/0 truncated; V3: 0/0/0; three named merchants and nine name Lookups per process |
| Candidate V2 matrix | 8 scenarios ×3 batch + ×3 Rust = 48 x86 engines; all PASS |
| Full/final diagnostics | 14 more engines, PASS |
| Retained V2 comparison | 85 pairs, 4815 nine-PATH checkpoints equal, 250 journals byte-identical |
| Austria import and team tail | 3 fresh engines; 64 teams each canonical; active flags unchanged |
| Trait cache load | Spain/Rome ×3 save/load pairs = 12 engines, PASS; yield arrays unchanged |
| V1 raw repeatability | map/support/players PASS; no stock-map exception |
| Patch composition | five x86 / nine x64, PASS; x64 apply-check only |
| Pure checks | 17 PASS |
| Protected inputs | 3104 files unchanged |

The name test uses a separate x86 observer host and the unmodified candidate DLL;
it forwards real Lookup calls without repairing their keys. All nine V3 unit names
are valid entries from the pinned 12-name Venetian-merchant table. V2's bounded name
triple retains repeatability **FAIL** (one-byte serialized size difference); V3 is PASS.
The earlier V2 attempt retained two empty-name assertion failures and counts 3/0/3.
These failures are evidence of the defect, not discarded passing runs. Native exact-body
controls establish lifetime ownership independently of heap behavior or instrumentation.

Process accounting: 83 completed acceptance engine processes plus three preliminary
name attempts = 86 x86 hosts, with 24 Rust clients; four library-only ownership runs
(two exploratory, two final) are separate. Before each host/client launch the runner
uses `stand.pipeline.engines_running`, the unchanged V1 guard, the shared x86 mutex,
and a full `CivilizationV*.exe` inventory. It waited for other sessions; no foreign
process was stopped. x64 processes were allowed to continue.

R9's measured AMD64 freed-buffer/NUL/sanitizer cause is historical evidence; V3 adds
I386 ownership and engine verification. No x64 rebuild, game-client launch, installation,
download, provider call, push or merge. Historical stock/plot/P15 suite is NOT RUN in
V3: the candidate matrix uses V2's identical retained host and Rust binaries, with
unchanged expectations. Candidate P15 trace is NOT RUN; Austria required projection PASS.
No new production host behavior, pins, save code, or policy reasons changed.

After installation with the game closed, subsequent gameplay no longer copies this
freed buffer when assigning unique unit names. Save format and loading semantics
are unchanged; existing saved corrupt names are not repaired. Rollback with the game
closed: rename the saved V2 `.bak-v2-07c7374c` back to `CvGameCore_Expansion2.dll`.
V3 created no installed backup and changed no installed file.

[Evidence](../stand/evidence/v3-name-lifetime.json), [build](../stand/evidence/v3-build.json),
[apply checks](../stand/evidence/v3-apply-check.json), input hashes `host/work/v3-inputs.zip` (kept out of git, sha256 a9d2fda509e45d4966391e26e4c7af9fc85854a8f1383e04d5aaa3d2fe6bb3b6),
[upstream PR text](../mods/upstream/unit_name_lifetime.md). Exact commands and local commits:
`C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/V3/impl-status.md`.
Ponytail self-review only; independent acceptance remains with Fable.
# CL0 — headless preparation; original-client session NOT RUN (2026-10-09)

CL0 measures the boundary needed for mandate decision 19. It builds **neither a proxy nor
an own client**. The original game was not started or changed. The instrumented I386 DLL,
headless controls and separate [Fable/Astra procedure](work/pipeline/CL0/game-session.md)
are ready; **the architecture decision remains open until that game session**.
[Combined evidence](../stand/evidence/cl0-client-surface.json) keeps all original-client
fields explicitly `NOT RUN`. [Build receipt](../stand/evidence/cl0-build.json) and
[headless surface](../stand/evidence/cl0-headless-surface.json) retain exact hashes/counts.

| Fork | Measurements it depends on | Values available in CL0 | What the separate game session adds / decision |
|---|---|---|---|
| Original x86 client as renderer, proxy DLL forwarding to x64 core | Client address-space split and largest free block; core allocation volume; forward/reverse calls that cross the process boundary | Tiny headless PrivateUsage: x86 CL0 **198.832 MiB**, x64 R9 **105.660 MiB**. CL0 new/delete peak **77.041 MiB**. Ten turns exercise **180 external C++ entries / 90,395 calls**, **51 Lua bindings / 80,500 calls**, one export. These are baselines, not removable client memory or an IPC budget. | Five real-client memory maps, per-turn allocation/call reports, launcher lines, and the exact observed client-minus-host set. **Undecided**; IPC latency/payloads, callbacks, reentrancy and borrowed-pointer lifetimes still need qualification. |
| Own client | Existing headless boundary coverage; extra UI calls and rendering/asset memory observed in the original client | Current reverse interface declarations: **432 = 110 implemented + 47 policy noops + 275 unsupported**; deprecated UI adds 148. Headless execution exists; renderer and full UI do not. | Measures the extra observed UI/API surface and assets/address space. **Undecided**; call counts cannot estimate the cost or completeness of an own renderer/UI. |
| x64 build of the original client | Original client source and build chain | **Impossible in scope: no original-client source.** | Measurements do not supply source. No exe patch, CEG work, reconstruction or client build attempted. |

## Memory baseline

`client_memmap.py` uses only stdlib/ctypes: `VirtualQueryEx`, mapped filenames, process
identity/architecture and `GetProcessMemoryInfo`. It never reads page contents or writes
to a target. JSON preserves every region and per-module/path groups; a short table is
printed to stderr. x64 Python covers `0x10000..0xffff0000` for x86, and the native full
user range for x64. An incomplete walk is not PASS. The samples below are the same
`tiny_map.lua`, seed 12345, new-game ready point at turn 0, without rendering or UI.
All three sessions subsequently closed normally: exit 0 and `result.status = pass`.

| MiB at sample | x86 V2 control | x86 CL0 r2 | x64 R9-fixed |
|---|---:|---:|---:|
| Committed IMAGE | 49.949 | 49.941 | 45.289 |
| Of IMAGE: gamecore / exe | 19.535 / 0.836 | 20.211 / 0.836 | 17.125 / 0.922 |
| Of IMAGE: system / other | 21.344 / 8.234 | 20.660 / 8.234 | 26.633 / 0.609 |
| Committed MAPPED | 4.496 | 4.496 | 4.172 |
| Committed PRIVATE | 186.590 | 187.773 | 103.477 |
| Reserved address space | 2,110.469 | 2,110.098 | 4,182.203 |
| Free address space | 1,744.371 | 1,743.566 | 134,213,392.734 |
| Largest free block | 1,216.980 | 1,203.188 | 131,669,634.805 |
| PrivateUsage | 197.289 | 198.832 | 105.660 |
| WorkingSet / peak WorkingSet | 205.395 / 205.395 | 206.086 / 206.086 | 108.914 / 114.594 |
| PeakPagefileUsage | 197.949 | 199.574 | 106.207 |

All image module paths resolved; no D3D/driver image or named asset pack was observed in
these headless samples. Unresolved mapped paths account for 3.238 MiB in each x86 sample
and 3.059 MiB in x64; unknown is retained, not labelled as an asset. Unpacked assets can
also be private memory. `PrivateUsage`, committed-region totals and working set are
different accounting views; do not sum them.

**The x86 host is not LARGEADDRESSAWARE:** its 2,048 MiB upper reservation beginning at
`0x7fff0000` is unavailable address range, not client/core allocation. No executable flag
was changed. x64 uses the R9 native replacement dependency profile, whereas x86 uses the
original dependency DLLs. The memory difference is therefore not an isolated architecture
effect, nor a projection for Europe 20-civ. The initial nine PATHS match between x86 CL0
and x64. Raw maps, inputs, protocol and results are in `host/work/cl0/memory-32`,
`memory-32-r2`, `memory-64`; hashes are in the combined evidence. x64 full adapter
journaling is slow and this is not a speed benchmark.

## Patch, build and gameplay control

`vp_callsurface.patch` is **additional measurement-only instrumentation**, outside the
unchanged nine production patches and apply order. The dedicated `civ5-vp-cl0` tree is
V2 `fc377593` plus unchanged `vp_unit_name_lifetime.patch` (`b775e937`) plus instrumentation
(`cef5fa8e`). No x86 port of the lifetime fix was needed. The patch applies cleanly on
the prerequisite tree; the applied tree equals `a4247838f41e7bc807514db8e203227c50161850`.

The catalog contains **1,104 C++ interface definitions, 3,471 Lua binding names, one
export**, plus 406 separately labelled C++ helpers. Lua registrations share one forwarding
macro/template, including nine explicit closures. C++ counts distinguish internal calls
from calls whose return address is outside the gamecore. Wrappers disable inlining/tail
calls to preserve that distinction. A static reverse inventory is the requested fallback;
no counting vtable proxies were added. DatabaseUtility/NetMessageHandler are supplied by
this DLL, not reverse interfaces. This source has no ICvLocalizationUtility vtable.
[Methodology and limitations](cl0_callsurface.md) explain the source audit and allocation
coverage. The sole unmatched `smtpHost` declaration has no implementation or public slot.

Final DLL: `host/out/cl0/CvGameCore_Expansion2.dll`, **17,293,312 bytes**, I386, 43 civs,
LLVM 19.1.7 Release, four build/LTO jobs. SHA256:
`81e258bd9ce510a6910318b2491d92c211cf653cc93bdace71f390bed63e52dc`.
Build ID: `cl0-fc377593-20261009-r2`. The 2,646-file input-hash inventory is
`host/work/cl0/build-inputs.json`, SHA256
`c5020afe194311661808ca8e96adf90102d0c25903639e3374dd655167d1f8e9`.
It is an input superset, not a compiler include trace. The embedded Git marker says
`Release-5.4.6-4-gb775e937 Dirty`; the receipt binds the exact measured tree subsequently
committed as `cef5fa8e`. Bit-for-bit rebuild reproducibility is not claimed.

Two V2 DLL processes (`07c7374c...`) and two final CL0 processes all pass the unchanged
`tiny_map_city_five_turns` scenario. **All nine PATHS at all ten checkpoints agree across
all four; all generated gameplay journal bytes agree.** No pins or guards were changed.
This is the required bounded gameplay proof, not whole-state or original-client equivalence.
The separate ten-turn surface uses the unchanged first 45 actions through `turn_10` of
`tiny_map_policy_completion`: all markers 1–10, absolute turns 1–10, JSON/text pairs and
shutdown report are present. C++ helpers have zero external calls. Counts include startup
and shutdown; Lua includes map generation and gameplay scripts as well as any UI context.

At ten-turn shutdown global new/delete records **325,028 allocations / 305,620 frees**,
117,538,793 allocated bytes, 80,783,705 peak bytes and 5,973,228 live bytes. Wrapper heaps
record 21,219 allocations, 130,164 peak bytes and zero live after their bulk destruction.
Direct malloc/free is instrumented but **NOT EXERCISED** by this fixture. Cross-module
frees, imported-library/aligned allocations and later CRT destruction limit interpretation;
residual live is not a leak finding or total gamecore ownership. Static counters occupy
398,776 bytes; report IO and instrumentation add overhead.

Reports use the existing log manager: the game's `My Games/.../Logs` beside `CustomMods.log`,
and directly in the headless `--out` directory. The filename carries build ID, PID, snapshot
sequence, game turn and reason. Astra must keep all reports and five client memory samples;
Fable installs and restores separately. The exact client-minus-host list is workload-specific.

Retained failures: the initial undeclared new-handler helper compile error was fixed;
r1's tail-call origin and bulk-free accounting errors were corrected and all required runs
repeated on r2. A legacy auto-skip ten-turn attempt stopped at the existing human-turn guard
on turn 8 (exit 2); it remains FAIL. The accepted run uses the existing explicit scenario,
without changing the guard. Five focused Python checks pass. Every x86 launch used the
shared slot plus `stand.pipeline.engines_running`, waiting for V3 when needed, never killing.
No original-exe binary analysis, injection, settings/save/installed-game changes, downloads,
push or merge. CL0/Ponytail self-review is not independent acceptance.

# R9 name-key lifetime — DONE: measured cause, fix and bounded qualification (2026-10-09)

R7-01 originates in VP's `CvUnitEntry::GetUnitNames`, before the Localization adapter.
The expression `m_paszUnitNames ? m_paszUnitNames[i] : NULL` creates a temporary `CvString`
and returns its buffer after destruction. In fresh process 27344 (before-09), hardware
breakpoints measured the intact table buffer `0x1e3a4969600`, temporary buffer `0x1e3abad4de0`,
`RtlFreeHeap` freeing the latter, and the getter returning that same freed address. While
`CvString(const char*)` constructs `CvUnit::initWithNameOffset`'s local `strName` (line 672),
`std::string::_Copy` writes `00` to the reused address. The copied `setName` parameter still
has length 43 but starts with NUL. `Engine::stripSpecialCharacters` removes that NUL, producing
the 42-byte `XT_KEY_...` subsequently received by Lookup. This rejects R7's adapter-side
lifetime hypothesis: the Lookup pointer/length/bytes also remain unchanged by journaling.

The owner's conditional VP-patch exception applies. [vp_unit_name_lifetime.patch](vp_unit_name_lifetime.patch)
changes only this getter to return `m_paszUnitNames[i].c_str()`, keeping the table entry as owner.
Apply this tracked patch to the private VP source before rebuilding; the build does not apply it
automatically. All six caller sites immediately copy the returned bytes. No key repair or save/load
change is involved. The exact getter-body native ownership control with the real `CvString` fails
before and passes after for short/long keys and the absent-table branch. Both full 173-TU 43-civ
`/O1` AMD64 builds use this branch's `host/build_x64.py`; only `CvUnitClasses.cpp` differs among
the 3044 copied VP source files. Existing fixtures, pins and policy reasons are unchanged.

| Qualification | Measured result |
|---|---|
| Before, R7 sparse/summary/persistent profile | 13 fresh 50-turn processes; 3 affected (04, 05, 09), 17 truncated Lookups each, 51 total |
| After, identical profile | 13 fresh 50-turn processes; 0 truncated keys, 17 correct target Lookups in each |
| Every-Lookup diagnostics | 55,767 Lookups per process; all 26 traces agree with actual journal rows before/after journal formatting |
| Full journals, trace disabled | 2 additional fresh 50-turn processes; all 6,558,900,509 bytes compared equal; no `XT_KEY_` Lookup prefix |
| Nine PATHS | All 28 big runs equal at every one of 51 checkpoints (0–50), including the retained clean R7 result |
| Kept serialized size, turns 40 / 50 | All 15 fixed big runs: 32,826,433 / 33,725,329 bytes; affected old runs were one byte smaller at each |
| Six historical x64 pin scenarios | 3 fresh processes each: all 18 PASS, unchanged pins, no skips |

Both full journals have SHA256 `69c3e0dfd4815bb6afbb4e7b0b672feaacf138cd2285a86600522e7e4b4c632a`.
All fixed summary journals have SHA256
`4ed25971b1c61e58746aa2fa2e4a07e074d830ebf8a4da9f15f1b2a9e867d20a`;
the three affected pre-fix journals have
`b01e53e506faaa326c5d5119a3094dbdc6232e03e0b6e58638a40cb4205d80bc`,
matching retained R7's affected profile exactly. Per-process PIDs, commands, input/build/journal
hashes, causal addresses, raw-trace paths and check results are in
[r9-name-key.json](../stand/evidence/r9-name-key.json). Address diagnostics are opt-in and separate
from the deterministic journal; their origin labels distinguish the borrowed DLL input from
adapter-owned local strings. Concrete ownership of the failing name was established by the
hardware trace, not inferred from the pointer label.

Only this locally built DLL/PDB was inspected to place source hardware breakpoints after adapter
entry measurements could not locate the earlier NUL write. Artifacts are retained under
`host/work/analysis/r9`. Engine runs and native control replays are retained on D:, listed in
`host/work/r9/cleanup.json`; nothing was deleted. No download, game/x86 launch, installation,
push or merge. Full call-journal identity and equal kept sizes do not prove equality of all raw
serialized bytes or full engine conformance. Original x86 behavior and save/load qualification
are NOT RUN; R8 owns save/load. This is Ponytail self-review, not independent acceptance.
# B4 iteration 2 — PARTIAL (2026-10-09): ten native single-decision states

Merged HEAD `04fd679` includes R6's duplicate-era fix and R7. The unchanged branch x64 build
compiled all 173 VP TUs (O1 / 43 majors); Rust rebuilt offline. All ten published v1 saves
pass native construction audit, B3 reload audit and the single-decision check. Seven are
byte-identical on a second fresh run. S1/S6/M2 differ in 14/22/17 inflated bytes, respectively,
all in team 3; envelope fields and observations/rendering match. Exact writer and semantic
impact remain unproved; R-B4-04 requests native tracing, not normalization.

Seven designed states are real, including S5 at the approved pop 4. S4 is skipped as authorized.
S1 uses visible coast/hills/resources/terrain; river observation remains R-B4-02. S6 asserts
native citizen-needs unhappiness and has VP happiness ratio 15%, below 50%; the vanilla-style
global counter is zero and is not the citizen-needs measure. Rendering now labels that distinction.
M2 has five research choices at turn 20. The single discovery opening's second settler has
87/116 production at turn 40 and is built by a frozen continuation at turn 44. That native
candidate passes isolation but fails the required 20–40 range, and is not published.

All four owner copies were loaded or exactly refused. 0030/0042 pass load/audit/isolation
and byte repeat. 0047 refuses `FDataStream::Read.short_read [39866909,4,1]`, exit 78 before
observation; no original-save corruption claim. Astra passes load/audit at turn 2 but has
zero pending decisions. Originals/copies remain hash-equal. No loaded save required an event
choice; event-26 handling is NOT EXERCISED by B4 despite merged R6 support.

41 focused tests PASS. The complete library suite FAILS with four records: missing in-range
M1 and three repeat subtests. This is measured partial coverage, not full state equivalence.
All state files are at most 711487 bytes. [State table and exact hashes](../stand/bench/states/README.md),
[machine-readable evidence](../stand/evidence/b4-states.json), and pipeline B4 `impl-status.md`
retain native pairs, source/binary identities, build preparation failures and next requests.
No host/build/runtime/B1/guard/pin edits, original-fixture changes, models, game/x86 runs,
downloads, `.env` reads, push or merge. Local self-review only.
# B5 — DONE (2026-10-09, codex/B5 from main 964e0c6)

The owner-approved mandatory-promotion rule (mandate §8f) closes R6's turn-14
B1 stop. Both requested loaded-input pairs now pass; these are real fresh x64
processes driven by the existing player-observation-only B1 runner.

| Input | Turn range per process | Commands per process | Replicas |
|---|---|---:|---:|
| Austria corpus copy, SHA256 `664f4120…` | 0 → 30 | 176 | 2/2 PASS |
| `play.py` v1 at turn 5, SHA256 `4ab8bcdb…` | 5 → 35 (30 additional) | 180 | 2/2 PASS |

All four runs: complete byte-identical `steps.jsonl` within each pair, fog audit
PASS for players 0/1, zero refusals (empty reason lists), native/Rust clean exits,
and explicit `turn_limit` while the player remains alive. Journal SHA256:

- Original input: `bfe96674b56e1f37fd028bd08b2e9688f659b349ccd7ee827d7da900934aeac4`.
- v1 continuation: `f70dfbbff3d6de55dacb14bccb559a48c82c4b7d7a132eb2167d1019cbf3b5c1`.

`play.py` loaded the original copy, executed 26 commands through turn 5 and wrote
a checked v1 save; its journal is the exact B1 prefix and its fog audit passes.
Each B1 process chooses the first legal mandatory promotion on turn 14 for
Pathfinder 1003 at (34,10), damage 97; the next observation owns Survivalism I.
The old/new agent comparison at all 712 recorded observations finds 708 unchanged
decisions and only the four authorized promotion choices. Nonmandatory readiness,
empty legal lists and missing readiness are covered by the focused pure test.

Validation: 25 pure bench/event tests PASS; the corrected main native B3 test
(`96d50e7`, combat/combat occupancy) PASS, one method / four x64 episodes. Its fake
run reaches 3 turns with 2 invalid responses and 1 intentional refusal:
`move destination not applicable: cannot end movement on target`. Exact replay,
zero budget with zero dispatched commands, and all-file canary scan PASS.
The HTTP server is local and fake; real model calls are NOT RUN.

Profile: copied read-only from `C:/Dev/_Personal/_Mods/civ5-r6/host/out/x64`,
not rebuilt. All 102 tracked host/runtime/toolchain files match after CRLF
normalization; binaries match the final R6 evidence and all six executable/DLL
PE headers are AMD64. Host `d9ef171d…`, gameplay DLL `06457548…`, Rust `079d35e2…`.
B3's local `host/out/x64-final-trace` alias contains the same binaries.

Retained limits/attempts: the initial 600-second CLI runs reached 21/19 turns
and failed the session deadline; neither is counted as an acceptance pass.
Successful pairs declare 1800 seconds through the existing runner override,
N=30/K=12 unchanged; no host, build-script, guard or refusal-policy changes.
The private save-prefix checker first normalized CRLF incorrectly; corrected
raw-byte comparison passes, with the successful native client/save unchanged.
No new R-B5 request within turns 0–35. R8 large-game uninterrupted/reloaded
state equivalence, x86, original-game play and live models are NOT RUN.

Full sources, command ledger, input provenance, results, refusal reasons and
reproduction helpers: [b5-loaded-b1.json](../stand/evidence/b5-loaded-b1.json).
This is a scoped implementation/self-review, not independent acceptance.
# R8 - PARTIAL: measured reload losses; native history qualified (2026-10-09)

Commit0 passes both merged x64 builds and the required R6/R7 checks. Native v1 now
carries validated exact combat/city-damage history, or explicitly declares it absent.
Two fresh Huge43 loads and two combat-fixture loads match all nine PATHS byte-for-byte
immediately; three R2 triplets and 30 decoder/four publication controls also pass.

Retained R4 production artifacts and a new R7-sparse105 producer reproduce the first
GAMEPLAY split at101: player8 unit x=117 versus118. The gold8/7 case is the turn105
 timing-only danger control. First RAW byte:5712, CvGame::m_listReplayMessages
(769 ->770); sessions change1 ->2. Seven espionage vectors append43 entries onto43
initialized entries in all64 players: exactly77056 of the77096 extra bytes. Three RNG
objects and832 treasury-field occurrences are initially equal.

Measured category2 dependencies and controlled results:
- Full real danger cache/dirty/build-turn preservation removes movement divergence
  through104 in both reloads; gold105 still differs.
- Longest potential trade-route map: insert retains historical values. Player10,
  city3945, DOMAIN2: distance1426/1476 -> yield268/260 hundredths at101 -> gold808/776
  hundredths at105. Preserve it: both fresh reloads match all nine PATHS at100..105.
- 129 exploration maps contain equal entries in different iteration order;140 worked
  vectors contain equal sets in different order. Original VC90 bucket counts plus
  reverse insertion restore serialization order. Worked-order-only does not fix gold.
- Load lifecycle changes serialized military statistics and unit cycle. Native-only
  preservation restores EVERY raw component and complete DLL bytes immediately100.
- Wonder AI latest flavor values differ in63 players; preserving the real field removes
  WonderProductionAI and CitySpecializationAI serialized differences at101.
- Host selection is player0/unit4721 before save, absent after reload; at101 the unit
  cycle starts4721 versus2804. Restoring the actual selection removes that cycle difference.
- Culture boredom value/turn is omitted: player0 has5/99, explicit loss control has0/0.
  Real-field preservation removes all four-player influence differences at101; the same-profile
  loss control restores them. Both culture reloads still pass all nine PATHS100..105.

The espionage append reader is category3. R8 also measures leading-NUL/truncated
name bytes; R9 independently proved a dangling temporary in GetUnitNames. Its exact
tracked lifetime patch is a research dependency, not a merge or an R8 binary-analysis claim.
Another category3 defect is measured at player31 Traits byte594: `m_eCombatBonusImprovement`
is0 versus16903516. Its entry constructor omits initialization; a NULL DB field leaves it
unwritten and `InitPlayerTraits` copies it. A one-line `NO_IMPROVEMENT` constructor candidate
is retained separately. The source and both fresh reloads contain-1 at the measured field,
with all other44223 bytes of the uniquely matched Traits record equal. Both reloads still
have the same turn101 builder difference; the trait fix does not explain that divergence.

No DLL cache candidate is promoted. Nine-PATH continuation passes in isolated trade,
lifecycle and flavor profiles, but raw game/player continuation still fails. Remaining
builder divergence is measured, not accepted: at101 the first remaining byte24479951 is
`CvBuilderTaskingAI::m_bestRouteTypeAndValue` for player22; player38 also differs, with worker
`m_eHomelandMove`0/10 in both players. Full raw bytes at100 are equal. Preserving the actual
Homeland `m_bNeedsUpdate` flag does not remove these differences. Exact route-map entries
and the next measurement are in `host/work/r8/builder-field-proof.json`; category5 remains.
Official x86 save/load is NOT RUN; no category4 acceptance. R4 map water-refresh behavior
is preserved. Full DLL serialization is byte-covered; AStar secondary partial-move nodes
and scratch are outside the cache probe. Nested ranges and repeated global-cache rows
are not distinct fields. Projection/save writing have zero measured side effects across
6497909 tagged entries at the baseline100 boundary.

Evidence/current gates: [r8-reload.json](../stand/evidence/r8-reload.json).
Reproduction, candidate order and retained failed controls: [R8 tools](r8/README.md).
Only validated diagnostic-history persistence is production code at this point.
Both probe-free reloads match all nine PATHS100..105. Complete DLL bytes match at100 and
102..105; only turn101 player bytes differ, while raw game/team hashes match throughout.
The diagnostic Homeland profile has the same checkpoint pattern. This narrows the failure
but does not pass the mandatory all-checkpoint gate or prove an official-client transient.
Probe-free rollup and trait-control outcomes are recorded separately in the evidence. Their
private selection format is rejected by the normal decoder. Native DLL integration and full
raw continuation qualification are unfinished; the four-hour task status remains PARTIAL.

# R8 commit 0 — PASS (2026-10-09); reload investigation pending

Rebuilt the merged R6+R7 host and all 173 VP translation units for both O1 x64 and
explicit `--major-civs 43`. Two encoding-only copyright hunks in `vp_x64.patch`
failed on the pinned source archive; removing only those hunks restores the eight-patch
application order. The merged `GameplayEraChanged` compiles without another repair.

All 17 perf/big-game/pins checks are covered, including the separately enabled native
journal test. Both unchanged `stand.test_real` test methods pass on an explicit x64
qualification profile: six historical fixtures, batch and Rust sessions, three each,
plus full/final diagnostic pairs. Historical inputs and pins remain unchanged; the
actual x64 identity is recorded separately. R6 native event choice/refusals/audit/save
pass. R7 sparse 10-turn smoke passes and matches all nine PATHS at 11 checkpoints
against preserved R7 O1. Native R7 journal controls also pass.

Reload determinism and extended save representation are **NOT RUN** at this commit.
Evidence: [r8-reload.json](../stand/evidence/r8-reload.json). Run/build artifacts remain
under private D: junctions; `host/work/r8/cleanup.json` lists disposable directories.

# R7 speed — PARTIAL: measurements complete, integration blocked, raw-state finding unresolved (2026-10-09)

Fresh 50-turn Huge / 43-civ processes, fixed fixture/seed, window 41–50. Thirteen performance
processes and teardown PASS. Every run matches baseline and preserved R4 at all 51 nine-PATH
checkpoints. Historical pins pass for six scenarios, three fresh processes each, on both O2 and
the rejected cache candidate (36 AMD64 fixture processes, zero skips). No pins were changed. Full-state repeatability is not established: R7-01 below occurs in the
original O1 baseline and one cache trial despite equal nine-PATH projections.

Recommended O1 profile throughput without detailed per-call timers: 10.208 → 2.611 s/turn (3.91x observed).
Runs are sequential but external load differs; the table and evidence retain the measured load.

| Variant | Engine | Boundary | Total s/turn | Machine CPU |
|---|---:|---:|---:|---:|
| O1, every turn, original I/O | 5.329 | 4.879 | 10.208 | 39.4–59.8% |
| O1, R7 profile | 1.936 | 0.675 | 2.611 | 24.3–37.9% |
| O2, R7 profile | 1.850 | 0.640 | 2.490 | 23.1–42.1% |
| O2 + cache, trial A | 2.008 | 0.597 | 2.605 | 41.2–46.2% |
| O2 + cache, trial B | 1.914 | 0.586 | 2.501 | 27.7–42.3% |
| O2, R7 profile, repeat | 2.008 | 0.706 | 2.714 | 37.4–48.6% |

Instrumented split (per-call QPC adds overhead; do not use these as uninstrumented throughput):

| Variant | Engine | Serialization | Projection | Python hash | Total s/turn | Machine CPU |
|---|---:|---:|---:|---:|---:|---:|
| O1, every turn, original I/O | 5.948 | 6.013 | 0.334 | 0.003 | 12.352 | 41.9–60.3% |
| O1, every 10, process A | 5.029 | 0.490 | 0.258 | 0.002 | 5.838 | 23.9–36.5% |
| O1, every 10, process B | 4.948 | 0.502 | 0.263 | 0.002 | 5.764 | 33.0–47.2% |
| O1, summary + persistent | 1.866 | 0.474 | 0.243 | 0.002 | 2.628 | 13.9–33.7% |
| O1, full + persistent | 2.863 | 5.041 | 0.279 | 0.002 | 8.229 | 24.2–39.0% |
| O2, summary + persistent | 1.725 | 0.421 | 0.232 | 0.002 | 2.420 | 14.3–22.1% |
| O2 + counter cache (rejected) | 1.743 | 0.362 | 0.229 | 0.002 | 2.375 | 14.1–25.3% |

Adapter journal seconds per turn below overlap the engine, serialization and projection above.
They must not be added again. A summary flush is charged to its triggering caller group.
FLua=0 means that adapter was unused in this window; host Lua script/args callbacks still occur in Other. Python JSON loading and stand I/O are in the boundary.

| Variant | FireWorks | Database | FLua | Localization | Other |
|---|---:|---:|---:|---:|---:|
| O1, every turn, original I/O | 5.427 | 0.024 | 0.000 | 3.231 | 0.110 |
| O1, every 10, process B | 0.451 | 0.020 | 0.000 | 2.799 | 0.088 |
| O1, summary + persistent | 0.424 | 0.012 | 0.000 | 0.073 | 0.077 |
| O1, full + persistent | 4.975 | 0.075 | 0.000 | 0.044 | 0.829 |
| O2, summary + persistent | 0.376 | 0.012 | 0.000 | 0.069 | 0.073 |
| O2 + counter cache (rejected) | 0.314 | 0.011 | 0.000 | 0.070 | 0.066 |

Default state-hash interval remains 1. The explicit R7 profile uses every 10 plus initial/final;
projection and nine PATHS still run every turn, omitted hashes are null. Two fresh sparse processes
match at all checkpoints; kept raw map/support/bytes also match baseline at 0/10/20/30/40/50.
Fixed experiments, sessions and player observations refuse sparse hashing. Final-at-turn-1 control PASS.

Summary mode 2 was already R4's default; the R7 profile additionally keeps the append handle.
Full versus summary under the same persistent I/O costs 8.229 versus 2.628 s/turn instrumented and writes 6,558,900,509 versus
73,389,666 bytes. Original full/open-close engine timing is NOT RUN. Summary loses the reconstructable
per-call order of argumentless calls (counts plus ordered FNV remain); argument/refusal records remain.
Normal refusal flushes its pending summary. Crash and cross-thread pending-tail limits are unchanged.
Native journal bytes, refusal exit 78, invalid-open exit 74, arguments and rollover checks PASS.

Opt-in `--opt O2` compiled all 173 VP units with exact recipes recorded; default flags stay O1.
All 51 nine-PATH checkpoints equal O1: no O1/O2 difference in that projection.
The separate category-5 raw-state finding R7-01 is described below. The isolated source lacked
its generated version header; the failed first build is retained. A tracked header preserves the
identifier verified in the R4 DLL; the retry completed. Actual source hashes are recorded separately.

The additional experiment caches the last summary symbol counter (REJECTED; patch retained separately). FireWorks journal time falls
0.376 → 0.314 s/turn and serialization 0.421 → 0.362. All 51 checkpoints and the entire 73,389,666-byte
journal are identical in the first instrumented cache comparison; later raw repeatability FAILS (R7-01). Fourteen native journal controls, including 65536-call rollover, are byte-equal.
The native cache probe initially lacked the host's VC90 abort shim; its explicit failed link and corrected
retry are retained. No success stub was introduced.

Uninstrumented repeats reverse the cache comparison: ordinary O2 2.490 / 2.714 s/turn;
cache 2.605 / 2.501. The serialization gain is visible but a stable whole-turn benefit is unconfirmed.
The cache is removed from production code; its [exact patch](r7_journal_counter_candidate.patch) and both timing outcomes remain.
The saved zero-context experiment patch requires `git apply --unidiff-zero`; it is not applied by default.

Recommend the explicit R7 profile with the existing O1 default: 2.611 s/turn in its plain run.
O2 is semantically qualified and stays opt-in; promote it only after a less noisy paired speed check.
Its initial 2.490 result beats O1, but the repeated 2.714 result shows the practical uncertainty.
Next candidates are internal VP CPU attribution and diagnostic projection (0.232 s/turn on O2 without cache). DB journal
cost is only 0.012 s/turn and query execution is not isolated; Lua round-trip cost is not isolated either.
Do not infer a further optimization from those incomplete attributions.

R7-01, category 5, UNRESOLVED (not accepted divergence): `plain-baseline` and `plain-cache-b`
pass all nine PATHS but each makes 17 lookups for `XT_KEY_MERCHANT_OF_VENICE_GIOVANNI_BALZONI`
instead of `TXT_KEY_...`; localization displays the key fallback instead of Giovanni Balzoni.
The latter journal differs in 85 rows; kept serialized size is one byte smaller at turns 40 and 50
in both affected runs. Map/support remain equal. This also occurs without the cache or O2, so
causation is unknown. One hypothesis is a lifetime/heap-sensitive name input before Lookup;
tracing owned key bytes/lifetime is the next bounded check, NOT RUN. No normalization or pin change.
The finding limits full-state qualification and is another reason to stop the cache candidate.
Raw differences and run/binary identities are preserved in the evidence; speed figures remain
observed measurements of the stated nine-PATH slice, not proof of complete state equivalence.

Integration blocker: inherited main contains two `Engine::GameplayEraChanged` definitions outside
R7's allowed timing/policy edit scope. Builds explicitly use `4ce224a`'s R4 host with only R7 hunks,
via `--host-source`. Approval for a narrow merge repair remains unanswered. R6 observation/action
integration is NOT RUN. The 3043 copied VP files and 24 protected files are unchanged; only the
tracked compatibility version header was added to the isolated tree.

Evidence: [r7-perf.json](../stand/evidence/r7-perf.json), including each turn, inventories, CPU,
source/build recipes, binary hashes and failed setup attempts. AMD Ryzen 5 5600X, 6 cores/12 threads,
Windows 11 Pro 10.0.26200. R4's historical quiet x64 8.496 and x86 1.836 s/turn are context only.
No game/x86 launch, downloads, deletion, push or merge. Long-game save/reload determinism, disk-full/
flush fault injection and full engine-state conformance are NOT RUN / NOT ESTABLISHED.
Artifacts remain under D: via the junction; `host/work/r7/cleanup.json` lists disposable paths for owner review.
# R6 — PARTIAL (2026-10-09, codex/R6 from 8e45df3)

The requested >=30-turn B1 acceptance is not met: two identical fresh-process
journals stop at mandatory promotion on turn 14. Only the authorized event rule was
added. All six historical scenarios pass in the final run (46 gated x86 processes;
2 test methods, no skips). Full stand discovery: 90 PASS / 34 gated skips in that
invocation; the required native paths are exercised separately. All 31 play tests,
Rust 4 unit + 94 protocol tests, big-game/pins 12, and native B3 frozen-state 7 pass.
The standard and explicit 43-civ profiles were fully rebuilt (173 TUs each), followed
by final host/header rebuilds after the Congress option-list correction.

The unchanged `stand.bench.test_llm_native` fault test is FAIL: it assumes a settler
moving onto a warrior must refuse. Native civilian/combat stacking is legal on this
merged profile, including the frozen Commit-0 control. The successful move changes
the state expected by its later canned commands. No historical assertion, fixture,
pin or native stacking behavior was changed to make that test green. The separate
B3 frozen-state test passes and makes no game commands or real provider calls.
A private diagnostic moves the fault injection after the first ordinary B1 move,
using two adjacent combat units. It preserves all the historical assertions and
passes 3 turns, 2 invalid replies, 1 native refusal, byte-equal replay, zero commands
at budget 0 and the canary scan. This is supplementary evidence; it does not replace
the unchanged historical FAIL. The reviewable diagnostic diff is retained under
`host/work/r6/b3-proposed-fault2.diff`.

Diplomacy state 28: PASS for both real friendship answers. At R5 tiny-map turn 52
the human is already inactive; the new pending sub-dialog preserves the enclosing
`end_turn` and Rust's original pre-turn state. All previous completion guards run
after the answer. Native `IsDoF` values are 0/0→1/1 for accept, 0/0→0/0 for decline.
Both complete turn 53, refuse premature close without changing either observation,
then accept skip and save with host exit 0 and full fog audit PASS. This is a DiploUI
state, not blocking type 28, and this reproduced R5 state is not the Austria load.
Both answers also pass after loading a turn-49 v1 checkpoint; both resulting
friendship saves have been loaded in fresh processes. Budget exhaustion while a
dialog is pending remains a bounded-bench limitation; it is not a clean-save path.

Congress type 20: PASS for the requested decision boundary. The reproduced R5
Industrial-start state at turn 253 offers real legal proposals, including resolutions
whose native proposer decision is `NONE` (`CHOICE_NONE=-1`). Enact resolution 5,
choice -1 consumes one proposal and clears the blocker through the native net handler.
The earlier sanction-only observation omitted those choices; its execution check
passed but it was not a complete option-list qualification. The corrected native run
includes them and passes. A separate controlled native scenario enacts Global Peace
Accords through `Game.DoEnactResolution`, then exposes its real legal repeal option.
`league_repeal 1`, subsequent skip, save, fog audit and clean exit pass. This tests the
repeal boundary, not an organically completed Congress voting cycle.
The next skip, v1 save, both-viewer fog audit and host exit 0 pass. The exploratory
next turn separately exposed diplomacy state 12; it remains unsupported. This R5
Congress state belongs to a new Industrial scenario, not the loaded Austria copy.

R5 turn-41 article transform: requalified against the original x86 localization
library and the rebuilt x64 library (11/11 exact text and byte-length matches).
R4 already contains the needed uppercase article grammar. TXT_KEY metadata chooses
`An Austrian`, `The Alhambra`, and unprefixed `Palace of Westminster`; literal
`Austrian` remains `A Austrian`, matching x86. The actual Worker/Askia capture string
is `A Worker was captured by Askia!`. No new formatter special-case was necessary.

R-H1-02 previously-zero display coverage: PASS in a controlled native scenario.
A founded city grows to population 40, receives native war-weariness input, and has
each yield source changed through `ChangeBaseYieldRateFromMisc`. Native unhappiness
is 13; all 17 yield rates are nonzero. The existing independent getter probe matches
430 values and both-viewer fog audit passes. This covers projection, not a claim that
all JFD yields occur naturally under the ordinary B1 policy. No display cache is assigned.

R-H1-06 event boundary: native PASS, 30-turn B1 acceptance still PARTIAL. The loaded
SHA664f4120 input reaches Comet event 0 at turn 5, offering choices 1 and 2 with
native text and scaled help. Illegal choice 3, inactive and repeated choices refuse;
next command, v1 save, both-viewer fog audit and exit 0 pass. Two fresh B1 processes
produce identical journals (3a3f03f9...) through 14 turns / 77 commands, then stop on
mandatory promotion type 9. Only the authorized event rule was added. The outer save
header says Rome/Augustus; "Austria" remains the inherited task/input label.
The actual terminal client also loads a v1 checkpoint at the mandatory event,
renders the legal options, accepts `event_choice 0 1`, saves and exits cleanly.
Its loaded friendship path similarly renders the pending dialog, accepts the real
answer, completes 52→53, accepts a subsequent skip and saves, with fog audit PASS.

Casimir import: **category 2 / unsupported older save layout**. CP 112 / VP 16 in
its header versus CP 151 / VP 17 in the B1 input. Source-instrumented x64 identifies
a four-byte shift before the pregame art-style vector; byte 64 is its element count,
misread as `s_autorun`. A diagnostic extra-word read completes pregame, then the game
block refuses at `[188,255]`; the x86 control throws during load. No guard or reader
change was promoted. Exact old-field identity and the rest of that format remain unknown.

R-H1-07 exact copied Sonnet step-80 reproduction and regression: PASS on rebuilt x64.
`VerifyCachedPath=1`, `UnitAttackWithMove=-5` (NO_TARGET), `UnitPathTo=-2` (CANCEL),
after movement to (10,4). Read-only native first-path-plot preflight rejects that detour
before mutation; the unchanged-state guard passes, next skip and save succeed, exit 0.
Mission effect failures now return a host refusal. Unexplained partial mutations still
fail the unchanged-state Rust guard; universal failure recovery is not established.

Commit 0 repairs an actual R4/R5 merge compilation error: duplicate `GameplayEraChanged`
overrides. One native era readback now retains both `era_changed.jsonl` (R4) and
`era_art.jsonl` plus its call counter (R5). No gameplay state is assigned.
Both full 173-TU x64 builds (`x64` and explicit `--major-civs 43`) use a clean VP
snapshot plus all eight tracked patches in their original apply order. The shared dirty
VP tree is preserved. The private archive needed its generated `commit_id.inc` restored.

Historical six-scenario checks retain all pins and assertions, with a fresh process gate
before each x86 launch. The first Austria attempt lacked its copied input and was refused
before engine startup; the separate repeat uses verified SHA256 `664f4120…67020d`.
Measured commands, hashes, results and remaining work: [R6 evidence](../stand/evidence/r6-loaded-play.json)
and owner's `host/work/pipeline/R6/impl-status.md`. No binary analysis or provider calls.
An early read-only history query on the reference partial clone attempted an implicit
Git promisor fetch; DNS failed and nothing downloaded. Subsequent history reads use
`GIT_NO_LAZY_FETCH=1`. Protected source/fixture/pin/policy files remain unchanged.
# R4 iteration 2 — PARTIAL (2026-10-09): Huge / 43 AI majors

Two fresh x64 processes reached 100/105 turns; official x86 reached 105. Nine-PATH fresh-process comparison: PASS at 101 checkpoints (0–100). x64 B/x86: PASS at 106 checkpoints (0–105).
The x86 process crashed in teardown with **0xc0000374** after its complete turn-105 checkpoint; it is not a process PASS.
Turn 105 was the selected test endpoint, not a measured engine turn ceiling. The pre-repair x64 controls also crash during teardown;
the repaired x64 process verdicts and the separately preserved legacy comparisons are explicit in the evidence.
Huge 128×80, 43 AI majors, 20 city-states and barbarians; seed 430020.
Long-game save: execution **PASS**, restored nine-PATH comparison **FAIL**;
continuation reaches turn 105. Host diagnostic histories are absent immediately after load;
actual player/map state also diverges from uninterrupted play at turn 101. Water-only restoration fixes the initial
map cache but does not fix that AI divergence. Two independent reloads match all nine paths at 100–105:
**PASS**, a repeatable result that still differs from uninterrupted play.
The x86 ceiling-removal claim remains **NOT ESTABLISHED**: x86 did not exhaust its address space.

Additional load controls and hardware traces are in [r4-reload-lifecycle.json](../stand/evidence/r4-reload-lifecycle.json)
and [r4-reload-danger.json](../stand/evidence/r4-reload-danger.json). They use separate experimental builds and new saves;
the final three runs and profiles below retain the accepted repaired build. Full nine-PATH comparisons remain explicit.
`LaterInit` alone does not fix the turn-101 divergence. Preserving the actual danger-cache build turn and dirty flag
removes player/map differences through 104, but at 105 player 10 has 8 gold uninterrupted versus 7 after reload.
That diagnostic format remains unpromoted; the remaining gold difference and lost host histories keep save/reload unqualified.

Evidence: [r4-big-game.json](../stand/evidence/r4-big-game.json),
[repaired profile](../stand/scenarios/r4_big_43_ai_treasury.profile.json),
[legacy profile, existing pins preserved](../stand/scenarios/r4_big_43_ai.profile.json),
[registry derivation](../stand/evidence/r4-mod-registry.json),
[R4-09 controls](../stand/evidence/r4-tiny-regression.json).
Branch `codex/R4`, iteration-1 HEAD `8bed480`; implementation commits `e71d6bf`, `cfe8c42`, `1b70e92`, `aedc063`, `593998e`, `a305821`, `361a7ab`.
Final evidence commit is recorded in the owner's `host/work/pipeline/R4/impl-status.md`.

| Run | Turns | Sampled peak working set, MiB | Peak private, MiB | OS commit peak, MiB |
|---|---:|---:|---:|---:|
| x64 A | 100 | 447.58 | 445.30 | 445.30 |
| x64 B | 105 | 370.70 | 366.43 | 392.69 |
| x86 official 43 | 105 | 332.21 | 322.78 | 349.36 |

x64 A's peak includes creating the native save after turn 100; x64 B does not write a save.

Seconds per turn: **total / engine round / boundary**. Boundary includes snapshots, semantic hashing and sampling;
engine round includes host callbacks and x64 adapter journaling. Startup is separate. OS working-set peaks are also in JSON.
The two final x64 processes ran concurrently; these three long-run tables are not the isolated speed experiment below.

| Run | Turn 1 | Turn 50 | Turn 100 |
|---|---:|---:|---:|
| x64 A | 17.363 / 9.953 / 7.410 | 16.970 / 8.500 / 8.470 | 24.463 / 17.235 / 7.228 |
| x64 B | 17.232 / 9.860 / 7.372 | 16.281 / 8.750 / 7.531 | 24.391 / 16.938 / 7.453 |
| x86 official 43 | 3.621 / 3.156 / 0.465 | 1.947 / 1.453 / 0.494 | 3.686 / 3.109 / 0.577 |

x86 last measured largest free region: 1050.75 MiB;
last free address bytes: 1601.71 MiB.
This is the non-LAA headless host, excluding the original game's 3D/UI allocation load.

## Speed and build identity

Separate sequential ten-turn windows (41-50) from fresh 50-turn processes, with no other R4 build/test/engine process running: **PASS**.
Other tasks were allowed; inventories, per-turn machine CPU and process CPU are retained in evidence.
The measured window covers turns 41–50. Process inventories span the entire fresh 50-turn process;
the CPU percentages in the table cover only the selected ten turns.

| Architecture | Mean engine-round seconds | Mean boundary seconds | Mean total seconds | Machine CPU range | Process exit |
|---|---:|---:|---:|---:|---:|
| x86 | 1.352 | 0.484 | 1.836 | 14.1–16.9% | 0xc0000374 |
| x64 | 4.461 | 4.035 | 8.496 | 15.2–20.9% | 0x0 |

No optimization or linker flags changed. x64 uses `/O1 /Ob2 /MD /Zi`, `NDEBUG`, no `/RTC`,
`_SECURE_SCL=0` and `_HAS_ITERATOR_DEBUGGING=0`; link `/DEBUG /OPT:REF /OPT:ICF /INCREMENTAL:NO`.
x86 host uses `/Od /Oy- /MD /Zi`, `NDEBUG`, no `/RTC`; the shared PCH disables both iterator checks.
Its link uses `/DEBUG /FORCE:MULTIPLE`, with no explicit REF/ICF switch. The shipped official x86 DLL has no exact
build manifest; its source Release recipe says `/Ox /Ob2 /MD /GS /Zi` plus REF/ICF. This is recipe evidence only.
Each checkpoint also performs full DLL serialization for `state_hash`, then the diagnostic projection and Python hashing.
The x64 FireWorks/DB/Lua adapters journal calls; the original x86 closed libraries do not have equivalent instrumentation.
The measured boundary split includes this overhead, but does not isolate each adapter individually.
The x64 total is 4.63 times the x86 total; boundary work accounts for about 53% of the measured gap.
The measured difference cannot be attributed to pointer width alone.

## Inputs, source and saves

The explicit `--mods` input lists eight activated mods and 13 DLC IDs. It is copied and hashed in each run and bound
to v1 save identity. Missing input preserves the refusal; membership is never guessed. Activation-cache rows match
installed `.modinfo` GUID/version pairs and repository inventory. All 1,222 gameplay table schemas and row sets match
the owner cache and pinned DB, despite different physical file hashes. Full derivation and hashes are linked above.

The 43-civ variant uses the isolated `host/work/r4/vp43` source copy at base `91fe5e6` plus tracked patches.
It does not incorporate R5 changes from the shared tree. The pre-repair controls retain all 173 iteration-1 VP objects.
The confirmed treasury underflow fix recompiles only `CvTreasury.cpp`; the other 172 objects are unchanged.
Its compilation uses the same optimization/CRT/debug/iterator flags and the isolated headers, without the old shared-tree PCH.
The exact command and patch reconstruction check are recorded in the treasury evidence.
The 43-major define changes serialized arrays (category 2); no 22/43 save compatibility is claimed.
The fixture remains 55,416 bytes and unchanged. It uses standard VP DB rules but no gameplay mod Lua,
rivers, natural wonders or original random-map generator.

## Reached unsupported paths and root causes

- **R4-01**, `engine.GameplayUnitEmbark`, category 2, **IMPLEMENTED**: Headless event records the already-applied DLL state; ICvUnit1::IsEmbarked must equal the callback. No unit state is assigned.
- **R4-02**, `R4 AI IsTurnActive polling guard`, category 1, **FIXED**: An AI may begin/end inside one Update. Replaced polling with real TURN_END callbacks for all still-alive participants; no guard disabled.
- **R4-03**, `engine.sendMinorPledgeProtection`, category 2, **IMPLEMENTED**: Dispatches the real DLL network handler, checks actual before/after IsProtectedByMajor, records a durable event.
- **R4-04**, `engine.GameplayEraChanged`, category 2, **IMPLEMENTED_MEASURED**: Validates ICvPlayer1::GetCurrentEra and journals the transition; no era assignment.
- **R4-05**, `Localization::Lookup.null_text`, category 2, **IMPLEMENTED_MEASURED**: SQL NULL Text becomes an empty String, matching the real x86 library; missing key still returns the key.
- **R4-06**, `engine.IsModActivated`, category 2, **IMPLEMENTED_INPUT**: Explicit --mods registry from copied activation cache + installed manifests + exact logical DB match; no-option refusal retained; file hash bound to run and save identities.
- **R4-07**, `official x86 teardown heap corruption`, category 5, **UNRESOLVED_X86_INSTRUCTION**: Keep official x86 unmodified and report its full process result as CRASH. x64 is fixed under R4-20; no teardown bypass or success conversion.
- **R4-08**, `MOD_GLOBAL_MAX_MAJOR_CIVS=43`, category 2, **DECLARED_VARIANT**: Changes serialized layout; separate build/profile; no cross-22/43 save compatibility promised.
- **R4-09**, `x86 legacy tiny-map blocking_type`, category 1, **FIXED_MEASURED**: Pre-01ae171 reproduces -1 vs 3; missing x86 UpdateTestEndTurn refresh, unrelated to R4 AI TURN_END. Both official and exact historical pinned DLL controls pass unchanged after fix.
- **R4-10**, `ui.selectUnit`, category 2, **IMPLEMENTED_MEASURED_THROUGH_105**: Bounded replacement selection owner/ID state with DLL readback and durable journal; other modes refuse. Three selection records agree between final x64 and official x86; no original-client UI equivalence claim.
- **R4-11**, `ui.SetSelectedUnitRevealingNewPlots / IsSelectedUnitRevealingNewPlots`, category 2, **IMPLEMENTED_MEASURED_THROUGH_105**: Store and return the real supplied visibility flag; no substituted false.
- **R4-12**, `engine.GameplayMinimapUnitSelect`, category 2, **IMPLEMENTED_MEASURED_THROUGH_105**: Validate the selected DLL unit and exact x/y, then append minimap_selection.jsonl; no unit state assignment. Original minimap rendering remains outside headless scope.
- **R4-13**, `engine.sendMinorBullyGold`, category 2, **IMPLEMENTED_MEASURED_THROUGH_105**: Dispatch actual DLL response with original arguments; query eligibility and validate resulting treasury increase for eligible requests; persist before/after event. No gold or diplomacy state assigned by host.
- **R4-14**, `engine.GameplayWallCreated`, category 2, **IMPLEMENTED_MEASURED_THROUGH_105**: Record actual plot city and GetBuildingDefense after the DLL changes a wall or requests graphics setup. This event can also mean wall removal; no false guarantee of a positive wall count. No building state assigned.
- **R4-15**, `ui.AddUnitMessage`, category 2, **IMPLEMENTED_MEASURED_THROUGH_105**: Persist original unit/player/text and display metadata as a headless notification with a monotonically assigned durable message ID. Parent event 0 only; unsupported arguments still refuse. No unit or economic state assigned.
- **R4-16**, `engine.GameplayCityCaptured`, category 2, **IMPLEMENTED_MEASURED_THROUGH_105**: Record the actual old city owner/ID/coordinates and requested new owner as a pre-deletion presentation event. Do not assign owner or claim replacement already occurred. Later nine-PATH checkpoints verify actual resulting cities.
- **R4-17**, `Localization::String::toUTF8.plural is/are`, category 2, **IMPLEMENTED_MEASURED**: Bounded exact plural 1?is; 2?are; form; verify ten argument controls plus actual Venice/Brussels notification against original x86 localization library. Other unmeasured transforms still refuse.
- **R4-18**, `Localization::String::toUTF8 uppercase article`, category 2, **IMPLEMENTED_MEASURED**: Support the exact measured uppercase gender/article grammar using real argument metadata. Eleven original x86 localization and x64 controls match, including Worker captured by Askia. Other transforms still refuse.
- **R4-19**, `v1 save completed all-AI boundary`, category 1, **SAVE_LOAD_EXECUTION_PASS_DETERMINISM_FAIL**: Accept only the caller-certified completed TURN_END round with exactly one alive AI turn-active and no alive humans. Native serialization retains actual active AI player; no state assigned. Human checkpoint guard unchanged. Save100 and both load-to105 processes exit 0; a continued turn105 save has the source save hash as parent. Wrong or omitted registry is rejected. Immediate host histories and later actual gameplay differences remain under R4-21/R4-23.
- **R4-20**, `CvTreasury turn-zero empty history back()`, category 3, **FIXED_NATIVE_100_105_REGRESSION_PASS**: Both positive-income and negative-upkeep writers initialize an empty history before back(). Native hardware breakpoint proves turn 0 / empty range / write at begin-4. Fixed short control and final 100/105 processes exit 0. All nine paths match between fresh processes and official x86 through 100; the original 58-checkpoint prefix is unchanged. One VP source recompiled with unchanged optimization flags; repaired rules/profile declared separately.
- **R4-21**, `v1 long-game deterministic continuation`, category 5, **UNRESOLVED_CONTINUATION_DIFFERENCE**: Report successful load/advance separately from raw nine-PATH differences. Preserve all comparison paths and legacy pins; do not assign reference state or repin. Further cache/lifecycle investigation remains open.
- **R4-22**, `R4 native v1 map cache restoration`, category 2, **MEASURED_WATER_ONLY_RESTORE**: The R4 runner explicitly selects existing --post-load water for native saves. It restores all water flags and exact serialized map hash at turn 100; default landmass rebuild changes 208 plot observations. Original Civ5Save defaults remain unchanged. It does not fix R4-21.
- **R4-23**, `host combat/city-damage diagnostic history after load`, category 2, **NOT_SERIALIZED_IN_V1**: These vectors are process-local callback history in the host and are absent from native DLL save serialization. Immediate raw nine-PATH comparison reports their missing old events, separately from actual state and later AI divergence. No paths are excluded or normalized in the required comparisons.
- **R4-24**, `ICvPlayer::LaterInit / ui.IsLoadedGame`, category 2, **DIAGNOSTIC_ONLY_DOES_NOT_FIX_CONTINUATION**: A separate host derives IsLoadedGame from actual load mode and calls every real player LaterInit after water restoration. Fresh 0..100 matches the final baseline, and load reaches 105, but the same first archer divergence remains at 101. No production host change was promoted.
- **R4-25**, `serialized danger-cache build turn and dirty state`, category 2, **DIAGNOSTIC_ONLY_CONTINUATION_STILL_DIFFERS**: A separate native-format variant serializes the actual cache build turn and dirty flag, then restores those saved values after rebuilding cache contents. No reference state is assigned. It uses its own fresh save with exact identity checks. Fresh comparison: PASS; reload execution: PASS; full nine-PATH continuation: FAIL. Players/map match through 104, and map through 105; at 105 player 10 gold is 8 versus 7. The variant is not promoted and is incompatible with the original native payload layout.

R4-09 was isolated before accepting the long-game results: pristine pre-R4 `01ae171` reproduces the legacy x86
`blocking_type=-1` versus historical pin 3. The action path already refreshed `UpdateTestEndTurn`; the legacy
post-turn refresh was x64-only. Applying that existing DLL refresh to x86 fixes the unchanged pins.
Both official and exact historical pinned DLL controls pass. R4-02 AI `TURN_END` handling was not involved.

## Validation and remaining limits

Native registry parser checks and focused runner/provenance/fixture tests pass; the opt-in native journal test
was not rerun in iteration 2. Tiny-map controls compare unchanged historical pins; no pin was re-pinned.
The focused Python result is six PASS and one SKIP, with native registry tests reported separately.
Long runs retain every checkpoint and callback journal, including refusals from earlier attempts.
Save execution, immediate restore equality and comparison with uninterrupted continuation are separate results.
No original-client UI/rendering equivalence or full unobserved engine-state equality is claimed.
The final x86 process completed 105 rounds and a final snapshot, then failed in teardown with 0xc0000374 despite no unsupported calls. The official x86 corrupting instruction remains untraced. On x64, a hardware breakpoint proved a turn-zero
city-founding instant yield wrote before an empty treasury-history vector. The category-3 guard initializes
that history; both fresh repaired runs pass full teardown. Existing pins are preserved in the legacy profile,
and the repaired rules have their own profile. No optimization flags changed.

No game was launched; x86 used the named mutex and forbidden-process checks. No engine was killed and no run/build artifacts were deleted.
`host/work/r4/cleanup.json` retains exactly the two final x64 names and final x86 name, with nested reload controls;
all other R4 run names are candidates for owner cleanup. No downloads, push, merge or reference `.env` access.
Combined source/contract/Ponytail self-review completed; this is not independent acceptance.

# H1 — PARTIAL (2026-10-09)
# B3 harness — DONE, fake-server qualification (2026-10-09, codex/B3 from 6f9afa4)

All seven approved harness items are implemented in separate local commits: static system-block
caching with input billing shares; read-only frozen probes; bounded optional plans; explicit refusal
classification; offline loop metrics; recorded operating points with `--mixed`; one-decision preflight.
B1 decisions/allowlist, engine/VP code, guards, fixtures and pins are unchanged. No dependencies added.

**62 pure/fake tests PASS** (46.572 s), plus **one real x64 v1 load/close test PASS** (38.275 s).
The R5 profile, databases, runtime and save were copied into this checkout without changing their
sources. Save SHA256 `af654af64983e399b872c65e52cb34d344c20e97a68a02794ed951b912289785`;
zero game commands, unchanged initial/final observation, independent audit PASS, host exit 0.
Final public probe CLI reused that frozen observation with three model IDs × three canned replies:
18 loopback requests, identical observation/system bytes, full structured-output token count,
one deliberately illegal reply counted, canary scan PASS. No additional engine load was needed.

Real models, real cache savings, native preflight and full B2 native episode regressions: **NOT RUN**.
Actual provider spend $0; no `.env` read, game/x86 launch, download, push or merge. Unknown refusal
prefixes remain unclassified, and probe legality means local validation, not engine acceptance.
Old round-1/2 replay is intentionally incompatible with config v2. Current-version fake replay passes.
Commands, metric definitions and limits: `stand/bench/README.md` B3; recorded hashes and tests:
`stand/evidence/b3-harness.json`. Detailed owner status:
`C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/B3/impl-status.md`.
# V2: x86 V1 + R2 state-fix candidate — DONE (2026-10-09)

The install candidate is built and verified; nothing was installed or launched in the original game.
Path: `C:/Dev/_Personal/_Mods/civ5-v2/host/out/v2/CvGameCore_Expansion2.dll`.
I386, 16,983,552 bytes; SHA256 `07c7374c43cc7d81d8651190901b290d730f87f54671c577c5173424e29a7fde`.

| Check | Result |
|---|---|
| V1 LLVM19 Release/43-civ build, four compile/LTO jobs | PASS |
| Four shared patches against clean VP 5.4.6; source equality including new headers | PASS |
| Eight-patch x64 composition | PASS apply-check; x64 rebuild NOT RUN |
| Unchanged historical `stand.test_real` | PASS, 2 methods, no skips, 62 processes |
| V2 candidate: eight scenarios × three batch + three Rust | PASS, 48 processes |
| V2 candidate: full versus final-only diagnostics | PASS, 14 processes |
| V1 raw repeatability | PASS map/support/players in every candidate triple; no stock exception |
| Austria on V2, both transports | PASS, 6 processes; nine PATHS, journals, required original projection |
| Austria tail probe | PASS, 3 additional fresh x86 processes, all 64 teams; team 0 active bytes preserved, bytes 64..79 zero |
| Spain positive trait / Rome noncanonical negative control | PASS, 3 save/load pairs each, 12 fresh x86 processes |
| Pure audit / pin / trace regressions | PASS, 16 tests |
| Protected files and engine input hashes | PASS, 3090 protected files |

The original `stand.test_real` chooses DLLs by immutable scenario SHA and requires P15 instrumentation
for Austria. It remains unchanged and runs its historical profiles. `host/check_v2_state.py suite`
qualifies the same complete batch/Rust/full-final matrix with copied candidate provenance and identical
checkpoint/journal expectations. It additionally requires raw-player repeatability and disables no
candidate map checks. Candidate P15 trace is **NOT RUN**; it is not present in an install DLL.
Historical P15 trace checks pass. All nine semantic paths come from `stand/pins.py`.

The four shared patches are disjoint: plot-init owns one V1 assignment; state-init owns six;
trait-yield owns the remaining three resets plus its R2 load repair; team-flags owns R2 padding.
The duplicated plot hunk is removed from `vp_x64.patch`. Both compositions apply with ordinary
`git apply`, without x64 context assumptions or zero-context patches. Private VP commits on
`codex/V2`: `804274a68e51a33949c45c0dc98637f5b9c18ac6` and `fc377593db65e1ca8a12a0d5ca1202a706cd762b`, on V1 `8bf6999f`.
The DLL marker is `Release-5.4.6-3-gfc377593 Clean`. This metadata and existing volatile game/team
bytes mean this is not a whole-save byte-equality claim.

Trait selection uses the pinned database: Spain / Isabella / `TRAIT_SEVEN_CITIES`, with gold 10 and
faith 4 in culture-bomb terrain yields and general tile earn/purchase arrays. The isolated test host
uses the matching VP source layouts to alter exactly three serialized cache bytes; actual candidate
DLL Read/Write calls restore them. Yield-array byte hashes stay unchanged. Rome tests false caches
from `[116,255,2]`. The helper is not linked into the candidate. Its scope is per-player serialization
inside fresh games; the complete Austria import is checked separately.

For an already running game, nothing changes: the candidate is not installed and DLLs already loaded
stay loaded. When the owner later installs it with the game closed, new/reset objects receive the ten
V1 initial values. Existing saves retain their gameplay values; the two R2 corrections canonicalize
unused team tails and rebuild the three cached trait bytes from saved arrays. No balance or AI changes,
and no repair of other old persisted V1 garbage is promised. Rollback: with the game closed, restore
the previous DLL by renaming its `.bak` to `CvGameCore_Expansion2.dll` (no backup was created here).

The first candidate attempt stopped when tasklist exceeded its 15-second timeout. The guard
refused the next launch; that failed inventory attempt and its completed runs are retained.
The final full attempt used the identical DLL, with no pin or guard changes.

Every x86 launch passed the shared mutex and a fresh process inventory. Other engine/runtime activity (R4/R5 and B3)
was waited out; no other process was killed. Recorded wall times include slot waits and are not
performance measurements. Original saves were copied and hashed; installed libraries were read only.
Existing fixtures, pins, reference bundle, policy reasons, fake_host, vp-src and tracked main content were not changed.
The requested `host/work/pipeline/V2/impl-status.md` is the only write in the reference civ5 tree.
No downloads, original-game launch, x64 rebuild, push or merge. Whole-state game/teams determinism,
multiplayer and installed-client behavior remain NOT RUN / not established as applicable.

Reproduce the DLL recipe: `python host/vp_state_build.py --source ../civ5-vp-v1 --toolchain ../civ5/toolchain --out host/work/v2`.
The actual bounded recipe and every recorded build-input hash are archived. Build the diagnostic host
with `CIV5_VP_SRC=../civ5-vp-v1`, `CIV5_TOOLCHAIN=../civ5/toolchain`, `python host/build_v2_probe.py`;
run `python -m host.check_v2_state probe --dll host/out/v2/CvGameCore_Expansion2.dll` from a fresh checkout/artifact tree.
The probe deliberately refuses existing `host/work/v2/spain-*` and `rome-*` directories.
All results, PIDs, paths, source/input hashes and limits: [V2 evidence](../stand/evidence/v2-state-fixes.json),
[input archive](../host/work/v2-inputs.zip (ignored, sha256 f8bf4583a02c5b5f…)). Four upstream texts in `mods/upstream/`; no PR submitted.
Combined code/Ponytail self-review completed; this is not independent acceptance.

---

# R5 iteration 2 — PARTIAL (2026-10-09, codex/R5 from 2571892)

The branch-built x64 host and Rust runtime execute loaded play, real queue replacement,
individual policies, projects/processes, engine-listed promotions and ranged unit combat.
R-H1-03/04/05 passed native checks. Overall acceptance remains **PARTIAL**: unchanged B1 stops
at Austria's mandatory event choice after five turns, and R-H1-02 lacks a nonzero unhappiness
sample (several yield entries also remained zero). Owner acceptance is NOT_ASSESSED.

| Request | Result | Actual evidence |
|---|---|---|
| R-H1-01 | PARTIAL | Original Austria SHA `664f4120…67020d`, v2/shared audit PASS; play save → reload → 3 turns → save PASS. Two fresh B1 processes: 5 turns/26 commands each, identical journals, audit PASS, clean close; blocker 26 prevents 30 turns. |
| R-H1-02 | PARTIAL | 6,979 independent native getter comparisons PASS (6,515 worker + 464 Austria); actual city/gold changes, automation and queued mission flags 16777472. Nonzero unhappiness NOT EXERCISED. |
| R-H1-03 | PASS | Real replacement preserves Pottery 1268/Mining 634 and Monument 800/Warrior 400 hundredths. Real delayed unit decay: 400 through inactive clock 10, 300 at clock 11. Play/guard/audit/save PASS. |
| R-H1-04 | PASS in tested scope | Aristocracy, Food process, Public Works, Survivalism I beyond Shock/Drill, ranged unit attacks and native refusals. Project 1075 → process → project 1075. Wounded attacker keeps damage 53; target receives 37 damage. Client Survivalism I: 6 turns/28 commands, audit/save PASS. |
| R-H1-05 | PASS | Exact 1003 → (3,3), then 1002 → (3,3): `ok`, structured `rejected`, following `skip` `ok`; unchanged refusal observation, live host, clean exit, verified v1 checksum/decompression and save. |

Final H1 scripted comparison on `host/out/x64`: **10 turns, 63 commands, byte-equal journals**,
SHA256 `72a6f197d286ce2f6e475c7fb486ca743b77f9c969d662d040c14fa2f0baf703`, audit/save PASS.
Final loaded B1 pair: SHA256 `bd7470f34907f07732c61e0dc919d3f913666291b83487d0ca289afaf87b00bc`.
B1's `decide` AST is unchanged from `2571892`; no event was automatically chosen or option disabled.

The exact loaded play command actually executed in this worktree was:

```powershell
Get-Content host/work/r5/austria-play-stdin.txt | python stand/play/play.py --host host/out/x64/civ5host64.exe --load "host/work/r5/AutoSave_Initial_0000 BC-4000.Civ5Save" --out host/work/r5/austria-play-qualified --timeout 3600
```

That stdin performs `reload`, three turns of explicit skips/end-turn, then `save`. For another run,
choose a fresh output directory; omit the pipe for interactive play. Save v1 requires its exact
binary/DB/text profile. Earlier qualifying profiles remain under ignored `host/out/` and are identified
by hash in [r5-loaded-play.json](../stand/evidence/r5-loaded-play.json), alongside commands, journals,
refusals, save hashes, native measurements, audit results and failed attempts.

Full x64 builds through `host/build_x64.py` PASS. The final 173-TU compilation was relinked after
existing users of the old DLL closed (`--reuse-vp`, host/common sources rebuilt).
Final host SHA256 `389180803150b34f3e9743fa9d643c972e4eb479cdcde6d28c470c2e1bafc456`;
DLL `dd07394e66832561e5a60258dba7c9d11214ee31e9761c3a296c301d4f40af6b`.
Rust: **4 Cargo unit tests and 86 executable protocol/fault tests PASS**. Python discovery:
**85 passed, 32 skipped**; targeted client/choice/bench tests: **46 PASS**; opt-in real H1 move:
**1 PASS**. `stand.test_real`: both test methods passed all six selected scenarios with original pins
and three DLLs, under the serial x86 process gate. That historical x86 profile precedes final additive
v2 decay/era/ranged changes; their native qualification uses the final x64 profile.

Public Works success/retention uses an explicit native Industrial new-game start; it does not claim
natural advancement of the ancient fixture. Building decay after 50 inactive turns is source-backed
and unit-tested, not natively exercised. Percentage HP promotion modifiers, city-target ranged combat
and broader diplomacy/events remain outside tested scope. Native Congress/diplomacy/localization/import
blockers are recorded, not turned into PASS.

**Process constraint incident:** at 10:52:28–10:53:16 UTC, unittest discovery auto-enabled legacy x86
tests without the process gate while foreign runtimes existed; `test_inject_hang` also killed its own
x86 host. That run is excluded from compliant acceptance. The discoverable x86 executable was moved
into ignored storage; the required real suite was then rerun with the gate. No foreign process was
stopped. Two later x64 full-call-trace bench starts exceeded the existing 600-second runtime deadline
and were terminated by that runtime; they are failed attempts, separate from the successful pair.

Game client never launched; no downloads, push or merge. Historical fixtures/tests, pins,
`fake_host.py`, `engine_policy.txt`, installed game/saves and reference bundles are unchanged.
Own VP changes are local commits plus `host/vp_x64.patch`; apply/readback matches actual R5 sources.
The 1 MiB limit applies only to git additions; private build/run artifacts intentionally exceed it.
Implementation commits: `5921eb7`, `886f910`, `cc9308d`, `6005b44`, `70f9708`, `7d824b4`.
Ponytail/source-boundary self-review is not independent review or owner acceptance.

---

# B2, раунд 1 живых моделей (9 октября, промпт v1) — Fable

Три реальных эпизода через `stand/bench/run_episode.py --agent llm` на x64-профиле worktree `civ5-b2` (хост `07d87023…`,
DLL `a135caf6…`), `tiny_map.lua`, игрок 0, K=4 шага истории, потолки $1/$3/$5. Ключ — `.env` корня репо, в evidence не попадает.
Evidence: `stand/evidence/b2-live-round1.json`; полные каталоги эпизодов — `host/work/b2-round1/` (ignored).

| Эпизод | Модель | Effort | Ходов | Шагов | invalid | Отказов | Конец | USD | Город/нас./техн./юнитов |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| b2-haiku-3 | Haiku 5.5 | medium | 10 | 51 | 3 | 8 | 3 отказа подряд | 0.05 | 1/2/2/3 |
| b2-sonnet-2 | Sonnet 5.5 | medium | 9 | 58 | 7 | 9 | 3 отказа подряд | 1.02 | 1/2/1/2 |
| b2-opus-2 | Opus 5.5 | low | 25 | 129 | 3 | 13 | 3 отказа подряд | 4.53 | 1/3/3/1 |
| B1 (детерминированный) | — | — | 10 | 63 | 0 | 0 | лимит ходов | — | — |

Все три закончились тремя отказами хоста подряд, ни один — по бюджету или лимиту ходов. Общий тупик Sonnet и Opus: Pathfinder
получил уровень, `blocking_type=9` (повышение) блокирует end_turn, а поддержанные повышения Shock I / Drill I разведчику
не подходят — это R-H1-04 (реальный список повышений), закрывается в R5. Тупик Haiku: повторная команда юниту после `skip`,
в наблюдении ходы ещё показаны, состояние приказов отсутствует — R-H1-02; промпт v2 (`8077719`) объясняет `skip`. Модели
тянутся к многоклеточным ходам и строковым id — allowlist отклонил локально, скрытое состояние до моделей не доходило,
fog-аудит PASS. Стоимость за ход: Haiku ≈ $0.005, Sonnet ≈ $0.11, Opus low ≈ $0.18; 7–10 с на шаг (два HTTP-вызова).
Прерванные попытки (`b2-haiku`, `b2-sonnet`, `b2-haiku-2`, `b2-opus`): сетевой обрыв без повтора (исправлено `65065be`) и
строгий JSON-парсер (исправлено `5f07776`); суммарно ≈ $1. Раунд 2 на промпте v2 — после слияния R5.


# B2 iteration 2 — DONE, fake-server qualification (2026-10-09)

The branch-built x64 host and unchanged Rust boundary now pass the real B2 qualification. Real
Haiku/Sonnet/Opus remain **NOT RUN**; the owner runs Haiku medium, Sonnet medium and Opus low. Fable
is excluded from the owner's round. No game, x86 engine or real API was started; spend is $0.

| Check | Result |
|---|---|
| Full branch build, cached Lua, existing read-only toolchain | PASS, 173 VP translation units, all six patch reverse-checks |
| Native unittest | PASS: 3-turn B1 baseline, 24 fake responses, 2 invalid, 1 actual host refusal, one HTTP 429 |
| Native replay / zero budget | PASS: exact step bytes; budget before generation, zero dispatched actions |
| CLI fake episode / offline replay | PASS: 10 turns, 63 decisions, zero invalid/refusals, byte-identical journals |
| Actual observation audit / clean host exit | PASS in all seven fresh qualification processes |
| Canary-key scan | PASS: every file in all seven episode directories |
| Pure Python regressions | 49 PASS, no skipped tests |

Native refusal is `move destination not applicable`, returned by the real host. Native fake/replay
journal SHA256 is `c129698712d809c5714ec18fabb98f3978bdeafbd747c854c0fbae66738965a2`; ten-turn fake/replay SHA256 is
`aaef5e786a86af86ed07d908bcf3b0b789a11a58382f273392b2f40d096f10e7`. Two earlier helper-attempt processes are retained separately: a ten-turn
B1 PASS and a fake stopped at step 1 by a helper assertion (api_error, clean host exit). Total starts:
nine x64, zero x86. The correction only changes the helper's comparison of canonical B1 input and
nullable reason; no production adapter/renderer/guard change. Qualification commands:

```powershell
$env:CIV5_TOOLCHAIN='C:\Dev\_Personal\_Mods\civ5\toolchain'
$env:CIV5_VP_SRC='C:\Dev\_Personal\_Mods\civ5\vp-src'
python host/build_x64.py --vp host/work/b2/vp --jobs 2
$env:CIV5_B2_NATIVE_TESTS='1'
python -m unittest stand.bench.test_llm_native -v
Remove-Item Env:CIV5_B2_NATIVE_TESTS
python stand/bench/check_llm_native.py --name b2-native-10-final
```

`host/out/x64-final-trace/` contains this build's profile. Host SHA256:
`07d870232a89cbc8f646d8229c8cb930a474f69eedb9796e82766f7c1ad9e12f`; VP DLL:
`a135caf6b5211657fc58f61906041d4e9cd12725336246ea516deadfa5143851`.
They differ from `r2-x64-play.json`'s older final-trace candidate: current branch includes `e66cf00`
save-v1 and save-count fixes. The build records new PE timestamps, CodeView identities/PDB paths and
VP `__TIME__` strings. Host sources and 476 VP source files exactly match H1. Host/Lua/SQLite `.text`
matches H1; every differing VP `.text` byte is in 189 RIP-relative string addresses: 187 identical
strings and two build-time strings. Zlib is byte-identical to R2. No R2 binary equivalence is claimed.
All existing final-trace patches, including save-counts and plot-init, are reverse-checked; no new
patch, guard, pin, fixture, B1 decision or allowlist change was made.

| Model | Owner effort | USD / 30 turns, short B1 replies | USD / 30 turns, 2048 output/step | Real run |
|---|---|---:|---:|---|
| claude-haiku-5-5 | medium | $0.067603 | $0.258616 | NOT RUN |
| claude-sonnet-5-5 | medium | $1.352062 | $5.172322 | NOT RUN |
| claude-opus-5-5 | low | $2.704125 | $10.344645 | NOT RUN |

Measured ten-turn trajectory: 63 decisions; 30-turn proxy totals are
520,641 input tokens charged at cache-write rate and
5,046 output tokens. Each row in evidence retains real renderer,
full K=4 prompt and scripted reply UTF-8 sizes plus `ceil(bytes/4)` estimates. No cache hits are assumed.
Actual Claude tokenization, protocol framing, thinking, output length, cache use and model decision count
remain unmeasured. The 2048-output scenario is a sensitivity calculation, not a hard cost ceiling.

The 1 MiB rule applies only to files added to git. The required ignored binaries, PCH, private DBs and
episodes are retained. `host/work/b2-native-tests.json`, `host/work/b2/b2-native-10-final.json` and build
logs contain complete results; [b2-live.json](../stand/evidence/b2-live.json) embeds hashes and per-step
measurements. [Owner commands and limits](../stand/bench/README.md#b2-live-model).
Full unrelated R2 regression and real-model acceptance remain NOT RUN. H1/R3 limitations still apply.
No `.env` was read, dependencies/downloads added, game/save installation touched, or push/merge done.

# H1 — PARTIAL (2026-10-09, historical qualification; superseded by R5)

The owner can start a tiny_map game in the Python terminal client, select/move/skip units, found a
city, choose idle research/production and policy branches, end turns, and save v1 on clean x64 close.
Rendering uses only guarded `player_v1` v2 plus the session's read-only en_US localization copy.
The implementation shares B1's Rust transport, action serialization and journal; it introduces no
host/VP/Rust guard change, private-state UI fallback, graphics, DSL or second engine runner.

From `C:/Dev/_Personal/_Mods/civ5-h1`:

```powershell
python stand/play/play.py --host host/out/x64-final-trace/civ5host64.exe --fixture tiny_map.lua --player 0
```

| Check | Result |
|---|---|
| B1 reference -> scripted client, same fresh x64 profile | **PASS**, 10 turns, 63 commands, no refusals |
| Exact `steps.jsonl` byte comparison | **PASS**, SHA256 `a6eab066f59800541914cedd9a878d2156f96117875618e43504ffdd789ac048` |
| Recorded actions | 1 found, 1 research, 1 production, 50 moves, 10 end turns |
| Save v1 from final client | **PASS** publication, checksum, complete zlib, turn 10/player 0, binary/journal identities; reload not claimed |
| Real inapplicable water move | **PASS** reason shown, identical retry not sent, skip accepted, clean close/save |
| Python renderer/parser/client and existing bench/choice tests | **36 PASS**, recorded observation fixtures in `stand/evidence/h1-observations.json` |
| Existing Rust interactive fake suite | **9 PASS**; Rust source unchanged |
| Owner playtest / five subjective answers | **NOT ASSESSED**; owner plays himself |
| Austria/v1 player-observation load and continuation | **BLOCKED**, R-H1-01 |

The final client artifacts are `host/work/h1/scripted-accepted/`; reference is
`stand/bench/h1-reference-final/`. `latency.jsonl` retains measured time separately from reproducible
step bytes; raw terminal input/local refusals are in `input.jsonl`. The shared command schema now
also describes attack/promote; B1's deterministic decision rules are unchanged. Live attack/promotion
and the x86 fallback were not qualified in H1. Full `stand.test_real` was not rerun: host behavior,
Rust guards and pins were not changed; the x64 rebuild and affected interactive path were tested.

**Required R boundary work (no guard loosening):** R-H1-01 allows audited `player_v1 v2` after load;
R-H1-02 adds own orders/growth/treasury/yields and safe plot-name metadata; R-H1-03 verifies replacement
of unfinished research/production; R-H1-04 adds actions for listed individual policies/projects/processes.
Existing slots allow idle/after-completion selections, not replacement of active selections. Missing
values are shown as unavailable, never filled from diagnostics. `--load` refuses before starting an engine.

**R-H1-05, preserved real failure:** a friendly occupied-tile move passed host `CanMoveInto` preflight
then failed `move did not reach requested plot and spend moves`; session ended with no save. Evidence:
`host/work/h1/refusal/`. The client now refuses observed occupied unit/foreign-city destinations before
dispatch, including some otherwise legal stacking; the regression and final ten-turn run pass. R must
make this a nonfatal legality rejection before dispatch while retaining its movement-effect guard.
Other unsupported actions can still terminate a session. Save writes only on clean close; keep the whole
session folder and matching binaries/DBs. Save/reload acceptance is incomplete until R-H1-01 is qualified.

`host/build_x64.py --vp host/work/h1/vp --jobs 2` rebuilt the isolated profile from this branch, over
VP `dcb33a6` with the existing x64/save-count/P15/localization/team/trait patches. No new VP patch was
added. The output profile is named `x64-final-trace` and includes the branch's later R2 save fixes.
The Rust executable is a private reference copy with identical source files, not a claimed rebuild.
Build/input/source hashes, download URL+SHA256, save identity and preserved attempts are in
[h1-play.json](../stand/evidence/h1-play.json). Lua 5.1.5 was downloaded with its pinned SHA256; zlib
was copied from installed Git. Main is read-only except the explicitly requested H1 status file.
No original game or x86 engine was launched; installed game, saves, fixtures, pins, reference bundle,
VP reference and Rust guards were not changed. Local commits only, no push/merge.

[Controls and limits](../stand/play/README.md); [owner questions](../stand/play/PLAYTEST.md).
Ponytail/source/boundary self-review completed; this is not independent or owner acceptance.

---

# R2 iteration 3 — DONE (2026-10-09)

**Austria is repeatable on AMD64 in batch and Rust sessions; runtime save v1 restores and continues a real game.**
Verified start: clean `codex/R2`, HEAD = main = `8737a6033e257a609835fd26db836f94e461b0a0`.
Implementation commit `e66cf00`; local only. Started 06:13:37 UTC; qualification complete 06:54:36 UTC,
well within the 09:13:37 UTC deadline. No remaining blocker in the requested iteration.
Previous iterations' six new-game scenario triples remain historical qualification on their recorded
binary profiles; they are not relabelled as fresh runs of the new save build.

| Austria transport | Fresh final-build processes | Execution / nine-path pins | Snapshot / callback repeatability | Required original projection | P15 conformance / trace repeatability |
|---|---:|---|---|---|---|
| Batch | 3/3 | PASS / PASS | PASS / PASS | PASS | PASS / PASS |
| Rust session | 3/3 | PASS / PASS | PASS / PASS | PASS | PASS / PASS |

The unchanged stand `run_once`, `pins.check`, `compare_snapshots`, `compare_combat_journals` and
`assess` perform the checks. `--reference-dir` resolves to
`C:/Dev/_Personal/_Mods/civ5/stand/runs/p15-reference-bundle`, provenance
`independent-original-client`; the reference is read-only. `CIV5_P15_TRACE=1` enables the existing
`host/vp_trace.patch` path in the AMD64 DLL. Each of the six processes has the same complete ordered
P15 decision and matches the reference; no x86 execution was needed. The source Austria fixture
was copied read-only and verified as `664f41202db575b76d6e03fc523b5a574f394858f1a1ae267fa259d97b67020d`.

| Original-client block | Direct byte comparisons: 3 batch processes × 3 checkpoints | Classification / limit |
|---|---:|---|
| Map | **9/9 identical** | PASS; 1,572,756 bytes at initial/after_human, 1,573,016 at final |
| Supporting class data | **9/9 identical** | PASS; 5,316 bytes at every checkpoint |
| Game | 0/9 identical; **PARTIAL** | §3 category 4: raw layout/volatile bytes are outside the semantic gate |
| Teams | 0/9 identical; **PARTIAL** | Required team getters match; complete raw bytes do not |
| Players | 0/9 identical; **PARTIAL** | Pinned players and required AI getters match; complete raw bytes do not |

The byte checks compare actual AMD64 state dumps with inflated original-client saves, using the
preserved decoder logs for block boundaries. Rust also matches the unchanged map/support hashes
at all nine checkpoints. Reference snapshots share the existing save decoder; direct P15 decisions
are independent. Hidden AI caches, other RNG streams and Lua hooks remain unobserved. Therefore
**whole-state original-client conformance remains PARTIAL**, not a full-state PASS or an original
`.Civ5Save` byte-round-trip promise. Exact raw hashes, byte lengths and coverage gaps are retained.

| Runtime save v1 check | Final result |
|---|---|
| Fresh save-at-turn-1 → load-to-turn-2 → uninterrupted-to-turn-2 triplets | **3/3 PASS; 9 fresh AMD64 processes** |
| Immediately restored checkpoint, all nine semantic PATHS | 3/3 equal to the saved checkpoint |
| Continued checkpoint, all nine semantic PATHS | 3/3 equal to uninterrupted play; repeated results identical |
| Producer legacy CLI pins / callback journals | 3/3 PASS; pins unchanged |
| Continued save identity / parent-save SHA256 / original fixture identity | 3/3 PASS |
| Native envelope decoder / publication checks | 24 / 4 PASS; no VP loaded |
| Existing stream/import checks, including new count regressions | 20 PASS; no VP loaded |
| Well-formed checksummed save with wrong turn metadata | Real engine read rejects it at load, exit 2; PASS |
| Pure pin / P15 trace tests | 9 PASS |

`--save-out <new-file>` writes the final active-player checkpoint; `--mode load --save <file>`
detects the new `C5RTSAVE` envelope or the unchanged legacy import. Header: format/runtime version,
runtime/host/DLL/DB/text/fixture SHA256, rules and assembled-mod identity, turn/player, command-journal
reference and hash, parent-save hash. Payload: the DLL's pregame and complete existing FDataStream
serialization, compressed with finished zlib; envelope SHA256 covers header and payload. The host
checks identities before deserializing state, preserves bounds and strict boolean reads, validates
stream consumption and turn/player, and flushes/publishes without overwriting saves or temporary files.
Runtime hashing uses the actual loaded DLL path and CRT modules. Use fresh matching input DB copies;
the engine writes computed data to each run's private copies.

Two genuine writer/read mismatches were exposed by the new round trip and fixed in
`host/vp_x64_save_counts.patch` (§3 category 2): `WriteTypeArray` and its two pregame callers wrote
native 64-bit lengths against 32-bit readers; fourteen hand-written espionage count writes did the
same. Counts now have checked 32-bit wire widths. The before-fix native pregame regression fails
with exit 32; the later player failure was traced field-by-field to espionage before fixing it.
Both refusals and the diagnostic attempts remain in evidence. No validation was disabled.

Qualified final profile: `host/out/x64-save-final/`:
- `civ5host64.exe`: `9ca05e1b6f11d8636c44fcc670fd20056997542da93f8e799a4545dc9f6d919d`
- `CvGameCore_Expansion2.dll`: `33fc89b018d7777e239cba63857856fdcb53c36325d99f6503218a0f66fd16c7`

The DLL contains the prior final P15/plot/team/trait/localization fixes plus these count corrections.
Builds used one compiler job at a time (limit four), with no downloads. The host/VP require
`MSVCR90.dll` and `MSVCP90.dll` from the installed **VC90 x64 CRT**, WinSxS version 9.0.30729.9635;
the manifest requests 9.0.21022.8 and Windows policy redirects it. These libraries are not bundled.
Live module paths and SHA256 are in evidence. zlib remains the local Git 1.3.1 copy, SHA256
`cb7ab3788d10940df874acd97b1821bbb5ee4a91f3eec11982bb5bf7a3c96443`.

Save qualification is the named turn-1/turn-2 fixture. Cross-build/architecture migrations are
unsupported; host-only combat/city-damage observation history stays in process journals, and the
qualified fixture has empty prior histories. Retain journals and parent saves for replay. Details:
[wire format](save_format.md), [contract](CONTRACT.md), [iteration evidence](../stand/evidence/r2-save-v1.json).

3,090 protected files, initial binary profiles and `main` are unchanged. No game, x86 engine, Cargo,
push or merge was run. Only the requested pipeline `R2/impl-status.md` is written outside this worktree.
Ponytail/source/consumer self-review completed; this is not independent acceptance.

---

# R2 — PARTIAL; iteration 2 DONE (2026-10-09)

Iteration 2 scope: **DONE**. Full R2 remains **PARTIAL** until its own save format v1 is implemented and qualified.

Started from verified HEAD = main = `c02216fec9ec159f4acfc601d244a49721e71d7d` on `codex/R2`.
Started 03:21:03 UTC; hard deadline 06:21:03 UTC; stopped 2026-10-09T06:09:38.095054+00:00.
Implementation commits: `d7ea9df`, `c8dcf44`, `b3a8501`, `e24a1ce`, `fd2728e`, `0a34c20`, `4aa90a4`, `ed67377`. Local only; no push/merge.

| Scenario | Transport | Complete passing processes | Semantic / callback repeatability | Binary profile |
|---|---|---:|---|---|
| `tiny_map_move_turn` | batch | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_move_turn` | Rust session | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_city_five_turns` | batch | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_city_five_turns` | Rust session | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_policy_completion_plot_init` | batch | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_policy_completion_plot_init` | Rust session | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_worker_farm` | batch | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_worker_farm` | Rust session | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_combat_promotion` | batch | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_map_combat_promotion` | Rust session | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_hill_two_city_fifty_turns` | batch | 3/3 | PASS / PASS | `x64-final-trace` |
| `tiny_hill_two_city_fifty_turns` | Rust session | 3/3 | PASS / PASS | `x64-final-trace` |
| `austria_skip_turn` | batch | 1/1 | NOT_ESTABLISHED / NOT_ESTABLISHED | `x64-final-trace` |

Completed processes require execution PASS and unchanged `stand/pins.py` across all nine PATHS and pinned callback journals.
Every reported triple consists of three fresh host processes with identical host/DLL/Rust hashes. Policy was repeated afresh in this iteration.
Failed attempts, missing checkpoints and exact journal prefixes remain in evidence and never count toward a triple.
Extra Rust step snapshots have within-transport repeatability checks; they have no cross-architecture pins.
Rows retain the actual binary profile. `x64-final-trace` contains all final fixes; earlier profiles and all attempts remain individually identified in evidence.
Qualified final binaries are `host/out/x64-final-trace/civ5host64.exe` (SHA256 `4232337544c128ce81f312299394227ab18d10666367a1456610e8a44e770fc4`) and `CvGameCore_Expansion2.dll` (SHA256 `156de4c18acd2538c931af692015079d85be72c8d428b83b36f8b19a146b0002`). The canonical `host/out/x64` binaries remain the iteration 1 profile.
Only the completed repetitions for the named profile are qualified. Move/city/policy-batch have additional carry-forward checks after the shared cache changes; iteration 1 is retained as historical evidence.
The stock and plot-init policy pin sets are identical for the prescribed actions. `i2-policy-stock-pins.json` records the same six final-candidate processes against both sets; it does not claim additional runs or an unfixed stock-DLL qualification.

| Difference / boundary | §3 category | Evidence / disposition |
|---|---:|---|
| Original 45-minute policy/combat timeouts and any deadline-truncated repetitions | 1 | Missing checkpoints and journal suffixes remain failed/unqualified; every available checkpoint is checked with unchanged pins.py |
| Nested combat notification article grammar | 2 | d7ea9df: 10 paired x86/native cases and all 58 earlier cases byte-identical; native copy/assignment and refusal checks pass |
| Closed FMemoryStream / legacy reader | 2 | Bounded borrowed buffer, literal byte checks, malformed-input refusals; no success stub |
| Native size_t container counts versus legacy uint32 wire counts | 2 | Isolated VP patch; native before failure and after round-trip checks; true 64-bit RNG state retained |
| Custom CvPathNodeArray count during unit save import | 2 | 4aa90a4: fixed uint32 wire count outside the STL helpers, overflow rejection; native test executes the actual four serializer functions against literal bytes |
| GameTypes read/write width | 1 | Original x86 object uses signed char; all other 80 enum pairs inspected use their recorded scalar calls; corrected pregame parse ends exactly at byte 12484 |
| Embedded save database | 2 | Real bounded Create/Write/Close in the private run cache; wrong path/mode/closed file refuse |
| Per-record physical disk flush | 1 | Synchronous WriteFile/Close retained; normal/refusal/forced-kill bytes match; I/O errors remain exit 74; native 1000-call probe 33-34s to 0.7-0.9s |
| Uninitialized inactive team flags in the save | 3 | Fixture offset 1605208 is m_abHasMet[64]; consume unused byte tail and clear it, preserve strict active flags; native regression and local upstream proposal |
| Uninitialized derived tile-yield trait flags | 3 | Reset now clears three caches; Read reconstructs them from saved yields while preserving wire bytes; native literal and array tests pass |
| plural 1?has; 2?have; notification | 2 | Ten paired x86/native library cases agree byte for byte; exact reached transform added |
| P15 patch silently skipped by git apply from a nested directory | 1 | Old run failed trace conformance; explicit repository-root --directory application, seven real reverse checks, rebuilt trace code and final Austria trace PASS |
| Raw serialized lengths/noisy game-team-player hashes and uncovered whole-state fields | 4 | Preserved as evidence; no full-state equivalence claim; unchanged semantic pins, required original projection, map/support and direct trace pass |
| Remaining execution/conformance boundary | See per-run classification | No remaining blocker within iteration 2. Full R2 remains PARTIAL: own save format v1 is not implemented or qualified; Austria whole-state conformance remains PARTIAL beyond the required projection. |

Austria: copied fixture SHA256 `664f41202db575b76d6e03fc523b5a574f394858f1a1ae267fa259d97b67020d`,
`--mode load --post-load landmasses`, fixed `austria_skip_turn` batch actions. The copied reference is
`stand/runs/p15-reference-bundle`, provenance `independent-original-client`; originals are unchanged.
The final run passes execution, all x86 pins, the unchanged stand required projection and the independent ordered P15 decision trace.
`state_hash.map` and `state_hash.support` match at initial, after_human and final (3/3 checkpoints); support is `8b6119e524f05151`, maps are `a57a040aa2861e7a`, `a57a040aa2861e7a`, `9167842727ada85c`.
Whole-state conformance remains **PARTIAL**: decoded reference saves share the existing save parser, and other RNG streams, hidden AI state, Lua/hooks and complete game/team/player serialization remain outside observed coverage.
Raw serialized lengths/hashes are reported with category 4 limits, not accepted as whole-state equality. Earlier missing snapshots and the omitted-trace attempt remain FAIL.

The x64 host and VP DLL now require the **VC90 x64 CRT through /MD**: `MSVCR90.dll` and `MSVCP90.dll`.
PE imports and live loaded-module records agree. On this machine both come from the installed Windows SxS assembly
`C:\WINDOWS\WinSxS\amd64_microsoft.vc90.crt_1fc8b3b9a1e18e3b_9.0.30729.9635_none_08e2c157a83ed5da\`
(file version 9.00.30729.9635). The AMD64 manifest requests Microsoft.VC90.CRT 9.0.21022.8;
SxS policy selects the installed version. They are not bundled by this build.
Import additionally uses native zlib 1.3.1 copied from `C:\Program Files\Git\mingw64\bin\zlib1.dll`,
SHA256 `cb7ab3788d10940df874acd97b1821bbb5ee4a91f3eec11982bb5bf7a3c96443`; no download or installed-game mutation.

No game or x86 engine was launched. x86 use was limited to isolated localization library probes that reject a loaded VP DLL;
serialization widths were inspected statically. Maximum four compiler jobs; no downloads, re-pinning or success stubs.
Protected file hashes and main HEAD are verified in evidence. The iteration 1 Cargo-cache violation remains recorded as history;
this iteration executes the existing Rust binary without Cargo. Save format v1 remains separate, unqualified work.
The normal journal retains synchronous process-crash visibility; only refusals force a physical disk flush. Per-record power-loss durability is not claimed.
These are self-checks, not independent acceptance.

[Evidence](../stand/evidence/r2-x64-play.json). Remaining blocker: No remaining blocker within iteration 2. Full R2 remains PARTIAL: own save format v1 is not implemented or qualified; Austria whole-state conformance remains PARTIAL beyond the required projection.

# R2 iteration 1 — PARTIAL (2026-10-09)

**AMD64 plays real movement, city development and the 29-turn policy scenario.**
Stopped at the reserved manual execution deadline (03:15:32 UTC), within the three-hour limit. No additional scenario was launched. Rust policy has one complete PASS and one explicitly timed-out, unqualified repeat.
Branch `codex/R2`; code commits `7617cb8`, `b6ed37d`, `06f6738`, `5754697`.
The requested fast-forward reached `3c4919b` (mandate documentation only beyond `04894f3`).

| Scenario | Transport | Completed processes | Pinned checkpoints per process | Semantic / callback-byte repeatability |
|---|---|---|---:|---|
| `tiny_map_move_turn` | batch | 3/3; PASS | 4 | PASS / PASS |
| `tiny_map_city_five_turns` | batch | 3/3; PASS | 9 | PASS / PASS |
| `tiny_map_policy_completion_plot_init` | batch | 3/3; PASS | 38 | PASS / PASS |
| `tiny_map_move_turn` | Rust session | 3/3; PASS | 4 | PASS / PASS |
| `tiny_map_city_five_turns` | Rust session | 3/3; PASS | 9 | PASS / PASS |
| `tiny_map_policy_completion_plot_init` | Rust session | 1/3; PARTIAL | 38 | NOT_ESTABLISHED / NOT_ESTABLISHED |
| `tiny_map_move_turn`, legacy flags | `--command move --turns 1` | 3/3 PASS | 3 mapped | PASS / PASS |

Named checkpoints use unchanged `stand/pins.py`: all nine PATHS and callback JOURNALS are checked.
Legacy `after_command` maps to the action scenario's `after_move`, verified by `host/check_r2_cli.py`;
the four-checkpoint action scenario is checked separately by pins.py. Extra Rust `step_*` snapshots
are checked for semantic repeatability; no x86 pins exist for those intermediate snapshots, so no
cross-architecture equality is claimed for them. Rust records the actual child host PID and exit code.
The policy batch also passes the identical `tiny_map_policy_completion` semantic pins; no additional
processes or separate x64 rules profile are claimed. Per-run manifests preserve actual binary hashes.
The canonical `civ5host64.exe` is byte-identical to the three-process qualified readiness-fix binary.

Remaining first blocker / boundary: Qualification/time boundary, not an unresolved code symbol: finish three fresh Rust policy processes, then worker_farm, combat_promotion and tiny_hill_two_city_fifty_turns. Austria import and save format v1 remain deferred.

| Semantic path | Mandate classification | Evidence |
|---|---|---|
| `turn` | equal; no deviation | Every checkpoint in each completed passing triple |
| `active_player` | equal; no deviation | Every checkpoint in each completed passing triple |
| `players` | equal; no deviation | Every checkpoint in each completed passing triple |
| `map` | equal; no deviation | Every checkpoint in each completed passing triple |
| `diagnostics.rng.sync` | equal; no deviation | Every checkpoint in each completed passing triple |
| `diagnostics.economy` | equal; no deviation | Every checkpoint in each completed passing triple |
| `diagnostics.work` | equal; no deviation | Every checkpoint in each completed passing triple |
| `diagnostics.combat.events` | equal; no deviation | Every checkpoint in each completed passing triple |
| `diagnostics.city_health` | equal; no deviation | Every checkpoint in each completed passing triple |

| Difference / contract | Mandate category | Resolution / check |
|---|---|---|
| Legacy CLI final `diagnostics.economy.players[0].blocking_type`: -1 vs 3 | 1 | Actions refresh readiness after end_turn; legacy --turns did not. AMD64-only refresh in 5754697; actual before regression fails, all three fixed processes pass |
| R1 batch rejection and exit at DoGameStarted | 1 | Shared actions, snapshots, turns and teardown; baseline three refusals retained |
| FDataStream snapshot serialization | 2 | Real scalar/string/enum writes; literal bytes/RNG, short-write and endian regression |
| Localization arguments, plurality, first form, textkey | 2 | 58 byte-identical paired x86/x64 library-only cases; native checks; unknown syntax still refuses |
| Integer turn debug rendering | 2 | Signed decimal implementation; INT_MIN/INT_MAX checks; no accepted semantic deviation |
| Localization dictionary teardown | 2 | Owning DLL clears borrowed binding before host closes database; double shutdown/lookup-after-shutdown checked |
| Policy turn-7 onward snapshots and combat journal suffix absent after refusal | 2 | Earlier snapshots and combat prefix match; incomplete execution is retained as failed, not accepted |
| `CvPlot::m_iFreeMoveAcross` | 3 | Accepted `vp_plot_init.patch` zero initialization included; all three 29-turn regressions pass |

`host/vp_x64.patch` contains eight reasoned hunks; reverse application passes against isolated VP
`91fe5e6` plus the CvPlot working diff. One VP translation unit was rebuilt for plot-init; later host
adapter builds reused it. At most four compilation jobs. Per-run manifests retain actual binary hashes;
the original x86 scenario DLL hashes remain reference identities. Raw serialized hashes are outside
the cross-architecture semantic gate, and no original-client conformance or save-format readiness is claimed.

11 native/pins tests passed with no skips; the added textkey regression also passed. The x86 host path
matches 1,490,790 preprocessor tokens from the starting revision. No game or x86 engine was launched;
x86 was used only for standalone library probes that reject a loaded VP DLL. No downloads or repinning.

**Scope deviation:** the offline Rust build reused the sibling `civ5-p2-rust` CARGO_HOME and updated
its ignored `.global-cache` at 03:28:10 +03:00. This violates the no-write-other-worktree constraint.
The sibling tracked tree remained clean; no blind restoration was attempted. No further shared-cache
Cargo runs are used. This deviation remains explicitly recorded for owner review.

[Evidence](../stand/evidence/r2-x64-play.json), [paired text corpus](../stand/evidence/r2-localization-arguments.json).
These are self-checks, not independent acceptance. Austria import, remaining scenarios and the new save
format are not qualified by this result. The manual run ends no later than 03:19:32 UTC.

R2 patch inventory (isolated unmodified Git base `170fdbe6`, R1 HEAD `91fe5e6`, CvPlot working diff):

| VP file | Hunks | Reason |
|---|---:|---|
| `CvEspionageClasses.cpp` | 1 | R1: size_t-compatible vector bound |
| `CvTacticalAI.cpp` | 1 | R1: equal-width size_t max operands |
| `CvWorldBuilderMapLoader.cpp` | 4 | R1: exclude WorldBuilder operations/eager objects; retain script-map terrain/coast validation |
| `CvGameCoreDLL.cpp` | 1 | R1: omit optional closed PDB preloading, without simulation read-back |
| `CvPlot.cpp` | 1 | R2: accepted m_iFreeMoveAcross zero initialization |

---

# R1 iteration 4 — DONE through DoGameStarted, 2026-10-09

Current code `b7e08f1` on `codex/R1`, isolated VP `91fe5e6`.
**The AMD64 host and VP completed `DoGameStarted` on the unchanged `tiny_map.lua`, exit 0.**
No unsupported call remains on this R1 path. This qualifies initialization, not R2 turns or saved-game import.
The first successful attempt was `iteration4-15`; two additional fresh final processes confirm the result.

| Final current-build check | Result |
|---|---|
| Fresh final processes | 2, sequential x64, both exit 0 with `host.DoGameStarted.completed` |
| Summary journals | Byte-identical; 65,720 records representing 3,625,768 recorded events |
| Journal SHA256 | `f11c34a7891cc996563857a05bf29235cc9ee689df69a721f05594699b55909a` |
| Library entries / ICv callbacks / host markers | 3,620,423 / 2,011 / 8 |
| Missing-column read markers | 15,603, every name retained individually |
| Native checks / final --db-read | 6 passed / two equal passes, closed and exclusively reopened, private input unchanged |
| Remaining abort-only symbols | 223 unique; no success stubs; none reached on this R1 path |
| Protected inputs | 3,063 reference VP files and fixtures/pins/engine_policy unchanged |

**Measured missing-column contract (mandate §3 category 2).** The original x86 Firaxis Database DLL was
called through fixed `--db-bind named_columns` sequences on private copies of the real Policies rows.
For `RouteBuilderCostMod`, lowercase `routebuildercostmod`, and the case-mismatched `id`:
GetInt=0, GetBool=false, GetFloat=+0.0, GetText=NULL, GetValue(name,int&) writes 0. These getters set
error **25 / `bind or column index out of range`**. HasColumn=false and ColumnPosition=-1 preserve
the preceding error. Existing `ID` returns row value 1 and preserves error 100 from Step.
Names are case-sensitive. The current row stays ID=1; Step reaches ID=2 and DONE. Immediate Reset
succeeds, clears the error to 0 and restarts at ID=1. All **56 cases / 566 steps** match x86/x64 after
excluding only module path and pointer width. The shared adapter preserves this contract and keeps
`Database::Results::ColumnPosition.missing` for every missing read. The old ASCII folding was removed.
[Measured trace and provenance](../stand/evidence/r1-db-named-columns.json).

Further measured refusals: named Localization references (8 identical x86/x64 cases, including nested,
repeated and missing references); Count/ClearCountCache (35 steps); integer SelectAt/default-ID overloads
(8 cases, 50 steps). Numeric SelectAt retains its filter after Reset, so it uses a numeric SQL literal.
Analyze executes real ANALYZE, verified by sqlite_stat1. CalculateMemoryStats reports actual SQLite
allocator/cache/statement bytes; legacy diagnostic wording is a documented category-4 difference.
FLua protected calls and owning Value/Table references follow public headers and have native checks;
unmeasured error handlers, numeric Localization arguments and alternate forms still refuse.

Three real AMD64 failures were reproduced and fixed: separate embedded Lua runtimes shared a lua_State
with runtime-specific table sentinels; separate /MT CRT heaps corrupted cross-module STL ownership;
redirectImport truncated function pointers to DWORD. Host/VP now share `r1_lua.dll` and the installed
VC90 /MD CRT; the x64 IAT stores ULONG_PTR. EXE/DLL and exact-import reproducers fail before and pass after.
All 173 VP translation units were rebuilt /MD with at most four jobs. Final host/adapters/Lua/SQLite
were rebuilt with those VP objects. CvAStar's real 64-byte-aligned allocations use paired
`_aligned_malloc/_aligned_free`, tested for alignment, usable storage and release.

The shared consumer's existing **672,137 x86 tokens** and host's **1,489,075 x86 tokens** are identical
to iteration baseline `6dc5815` (only the three added probe paths are excluded from the consumer comparison).
No x86 VP engine, game or Rust session was launched. x86 executions were library-only Database probes
and a separate Database/Localization probe that rejects a loaded VP DLL. No installed game, save,
fixture, pin, Austria reference, engine_policy or reference VP changes; no downloads, push or merge.
Only the explicitly requested ignored impl-status.md was written in the main checkout.

**VP patch:** seven hunks with one-line reasons; the obsolete TradeRouteInvulnerable guard was removed
because the measured shared missing-column contract handles it. Reverse application against isolated VP
passed. No gameplay patch was added. [Patch](vp_x64.patch).
Two mixed-EOL working files were normalized to CRLF for the check; their committed contents are unchanged.
Both final localization copies differ from the protected source only at SQLite header bytes 27 and 95;
all other bytes match, and the two private copies are identical.

Summary mode now also includes argumentless FLua calls. Every argument-bearing call, missing column,
Localization key/result, ICv/host marker and refusal stays explicit. Full mode is still the default.
`iteration4-11` was deliberately stopped to change journal mode coverage, not counted as a success.
The initial 63,102 records and first changed 65,536-call batch counts match the preceding trace; its
merged ordered hash was not reconstructed. Native full/summary checks verify order and counts.
Final repeatability means byte identity of summary journals; FNV fingerprints are diagnostic, not a
cryptographic claim about an unmaterialized full trace. All crashes and interrupted attempts are retained.

Local commits:

```
4e1e913 R1: measure named-column contract and advance database initialization
4d23e52 R1: share Lua runtime across host and VP state boundary
8a87cbc R1: share the AMD64 CRT across container ownership boundaries
8a4d3c1 R1: implement Lua protected calls and owned table references
929d2b9 R1: preserve measured integer SelectAt reset semantics
b7e08f1 R1: preserve AMD64 import addresses and aligned allocation
```

[Canonical R1 evidence](../stand/evidence/r1-x64-init.json),
[final pair](../stand/evidence/r1-x64-final-check.json),
[all iteration-4 attempts](../stand/evidence/r1-x64-iteration4-runs.json).
Combined Ponytail scope/refusal/complexity self-review only; no independent review.
R2 turns, save import, original-client conformance and pointer-width warnings outside the observed R1 path remain unqualified.

---

Historical reports below describe earlier iterations. Iteration 3's artifacts can be read at `6dc5815`;
the canonical R1 artifact paths now describe iteration 4.

# R1 iteration 3 — BLOCKED at an unspecified numeric-column read, 2026-10-09

Local code `aeab181` on `codex/R1` (from `cf8dc82`), isolated VP `69d6eb9`.
Localization now resolves the actual en_US keys into real, owning `Localization::String` objects.
Initialization passed the previous Lookup refusal and reached **CvPolicyEntry::CacheResults**.
It stops with exit 78 at **Database::Results::ColumnPosition.missing [RouteBuilderCostMod]**.
**DoGameStarted has not been reached.** This is an evidence-boundary stop, not a success stub or a timeout.

`Policies` has 296 columns but no `RouteBuilderCostMod`. The field is consumed by policy application,
route builder-cost calculation and player serialization; the public Database header does not define
what GetInt(name) returns for an absent column. Its constructor's zero is not a contract for the later
unconditional read. No zero fallback, database change or gameplay patch was introduced.
See [the blocker and source locations](../stand/evidence/r1-x64-blocker.json).

| Final current-build check | Result |
|---|---|
| Fresh processes | 2, sequential x64; both exit 78 at the same boundary |
| Journal identity | Byte-identical summary: 8,391 records representing 1,018,826 events |
| Journal SHA256 | `259a485905489ff0e8e3ec368a7854129f0470212016d5d0ed460e17c8490377` |
| Library method entries / ICv callbacks / host markers | 1,018,076 / 4 / 7 |
| Localization resolution markers / refusals | 738 / 1 |
| Localization requests / unique keys / missing-key fallbacks | 738 / 510 / 61 |
| Observed argument placeholder forms | None; composition and PushArgument remain explicit refusals |
| Native tests / final --db-read | 4 passed / passed, two equal reads and closed connection |
| Abort-only assembly symbols | 239 unique (host 22, VP 218); no success stubs |

The private localization schema maps `Languages.en_US` to the `Language_en_US` view over `LocalizedText`.
Tag values use measured SQLite BINARY comparison. Every requested key and its resolution is journaled.
Known text is copied with real shared ownership; a stored empty text is logged distinctly from SQL NULL.
Unknown keys return the visible input key with `missing_key_fallback`, justified by the open
`CvGameCoreUtils.h::GetLocalizedText` fallback; this is our adapter contract, not claimed Firaxis Lookup
conformance. SQL NULL and unmeasured formatting still refuse. All requested keys/texts and schema evidence:
[localization evidence](../stand/evidence/r1-x64-localization.json).

Further refusals resolved: GetBool(name) delegates to the existing typed getter; SubType/Subtype uses a
shared ASCII-insensitive column-name cache (tag values remain case-sensitive); SingleResult honors its
public SingleQuery flag and steps selection results after binding (the real handicap count caller reads
without Step). Missing numeric-column gates remain active.

**VP patch:** the previous seven hunks remain; one new x64-only hunk in `CvBuildingClasses.cpp` checks for
TradeRouteInvulnerable before reading it. That column is absent from the pinned Buildings table, its
constructor explicitly sets false, and its getter has no callers anywhere in this VP tree. The guard
retains that default and reads real data if present. This is why it does not justify defaulting the live
RouteBuilderCostMod policy field. All eight one-line reasons are in `host/vp_x64.patch`; reverse application
was checked against the current isolated tree. The x86 source path retains the original read.

**Large journals:** set `CIV5_R1_JOURNAL_SUMMARY=1` to summarize argumentless Database/FCRC calls into exact
per-symbol counts plus an ordered FNV-1a64 fingerprint. Host and VP share the host's exported journal
writer, so pending calls flush before every other event/refusal. Keys, resolutions, arguments and ICv/host
events remain individual records. Full journaling remains the default when the variable is unset.
The growing full run was intentionally stopped at 348,951 entries to use this mode; it is retained as a
non-success attempt. The next run measured 1,000,889 events. The summary matches 347,341 full-prefix entries;
the final partial batch of 1,610 entries was not compared. Native full/summary equivalence also passed.
FNV is diagnostic, not a cryptographic proof of an unmaterialized full trace. Final summary runs took
13.785 and 13.204 seconds. [Prefix check](../stand/evidence/r1-x64-summary-check.json),
[all attempts](../stand/evidence/r1-x64-localization-runs.json).

Final host/adapters/SQLite/Lua were rebuilt; the changed VP translation unit was rebuilt separately,
with the other VP objects/PCH reused from the verified build. All outputs are AMD64 and import only the
previous Windows/own-SQLite dependencies. The recorded toolchain hashes, all 102 Lua source files,
3,063 reference VP files, protected inputs and both private localization copies were checked.
No downloads, game/x86 engine/Rust session, installed-file/save/fixture/pin/engine_policy changes, push or
merge. Only the requested ignored impl-status.md was written in the main checkout. Owner game PID 34140
was present at the read-only tasklist check; x86 validation was not attempted. Summary and adapter checks
are a combined Ponytail self-review, not an independent review or gameplay/original-client conformance.

Local implementation commits: `3958ed0`, `f13e1de`, `baaad9e`, `aeab181`; VP: `69d6eb9`.
Canonical [R1 evidence](../stand/evidence/r1-x64-init.json) and
[final pair](../stand/evidence/r1-x64-final-check.json) describe the final binaries and current blocker.

---

Historical reports below refer to their then-current evidence. For the pre-iteration-3 artifacts, use commit `cf8dc82`; the shared R1 evidence paths now describe iteration 3.

# R3 interactive observation/action boundary — PARTIAL: gameplay/pins PASS, stock raw-map regression FAIL (2026-10-09)

Owner-approved manual R3 in `civ5-r3`, branch `codex/R3`, base `6857374`. Implementation:
`1682c76` interactive Rust transport; `074e7c8` engine-backed v2 choices/mandatory;
`809dc27` explicit terminal state/reason; `de5b664` B1 loop and bounded stdout;
`d7c49b4` audit of never-alive observer slots. No push or merge.

`session --interactive` runs the same state/effect guards as fixed `--actions`. Every ready/step/
close returns only the selected player's complete observation plus a structured step record.
A host refusal must preserve all private semantic roots, phase and every requested player view;
only then can the caller continue. Close still requires host EOF, exit zero and confirmed teardown.
Client input/output and host I/O share the deadline and Windows Job containment.

Opt-in `--observation-version 2` adds legal research, per-own-city building/unit/project/process,
and policy branch/policy lists using actual VP legality getters over the engine type registry.
Mandatory choices use own engine readiness/queue state. Terminal reporting includes the engine's
alive/observer/game-state/winner/victory facts. Observer/nonliving map/contact/foreign projections
are empty. Existing v1 output remains byte-identical; version negotiation rejects missing fields
and silent upgrades/downgrades. No existing state/combat/progress predicate was loosened.

| Acceptance | Observed result |
|---|---|
| `stand/bench/r3-1`, `r3-2` | Each 30 turns, 187 agent commands, N=30/K=12, player 0, observed players 0,1 |
| Episode end | `turn_limit`, engine terminal `alive`; Rust and host exit 0, full fog audit PASS |
| Repeatability | Exact step journal bytes identical, SHA256 `367d574f8b92c7bd57ecc43417b95220793fefc05ced74b45395b3633b3c999f` |
| Refusals in episodes | 0 each, empty reason counts; never inferred from missing responses |
| Separate real refusal | Future research refused with `research/production/policy branch command not applicable`; unchanged observation, then found and close succeeded in the same session |
| v1 byte control | 12 observation files identical to the previous main-checkout x86 host, including initial, found/checkpoint, after-command and final, players 0,1 |
| Terminal observer | Real closed slot 2/team 42 reports observer and no foreign/map data; runtime PASS; stand initially rejected absent IsEverAlive history, then source-backed re-audit PASS after `d7c49b4` |
| Rust fake suites | Original 49 session + 7 state guard + 10 observation PASS; 9 interactive + 5 v2 tests PASS |
| Python boundary/agent/stand | 40 tests PASS |
| Existing runner/pins/diagnostics | 35 tests PASS |
| Final `stand.test_real` | FAIL: 1 passed, 1 failed, no skips, one serial invocation; all 48 fixed-action execution/pins PASS and 14 full/final diagnostics controls PASS; all 62 x86 spawns tasklist-gated |

The existing stock DLL raw-map repeatability defect appeared in 6 run verdicts.
The final unittest also failed at `stand/test_real.py:76`: the first batch/session runs of
`tiny_map_city_five_turns` differ only in `state_hash.map` across 9 snapshots. Its existing allowance
for this stock defect covers within-mode repeats, but the cross-path assertion is unconditional.
All semantic pins and the other 7 cross-path scenarios agree. Exact paths/differences remain in
evidence. No test, guard, DLL pin or fixture was changed to turn this result green; the required
single regression invocation was not repeated. This unresolved test result keeps R3 PARTIAL.

Evidence: [`stand/evidence/r3-interactive.json`](../stand/evidence/r3-interactive.json).
Episode artifacts retain exact agent input bytes, observation files/hashes, actions, replies,
separate latency measurements, provenance and tasklist gates. Only the complete validated player
observation plus fixed command schemas reaches the agent (all 374 persisted payloads
were compared with the complete source observation and their journal hashes); the section 8 clarification allows
met/visible foreign identities. Shared stand preparation supplies private DB/map copies.
The game was never launched or changed. No installed data, saves, host fixtures, scenario pins,
Austria reference, engine_policy.txt or main code was modified. The only requested main write is
`host/work/pipeline/R3/impl-status.md`. No downloads or provider calls.

Limits: real victory/player elimination not exercised (fake cases cover all four terminal states);
existing productive-turn, damage/combat and city-capture restrictions remain. Individual policy,
project and process choices are exposed, but their actions were not added. No original-client
conformance is claimed for agent play. Combined R3/Ponytail self-review only, not independent review.
# V1: serialized-state initialization audit, 2026-10-09 — DONE

Ten missing initializations are fixed in an isolated x86 VP 5.4.6 DLL. All eight scenarios
passed in three fresh processes each with unchanged semantic pins and raw-map repeatability.
The required historical `python -m unittest stand.test_real -v` also passed: two methods,
no skips, 48 batch/Rust runs plus 14 full/final diagnostic runs. Exact commands, environment,
individual verdicts and hashes are in [V1 evidence](../stand/evidence/v1-state-init.json).
The historical stock city batch needed its existing raw-map exception; the fixed DLL did not.

- Branch `codex/V1`, base `a851c767`; private VP tree `C:/Dev/_Personal/_Mods/civ5-vp-v1`,
  source base `dcb33a654cd9e8efb038a0733b4025e19cbcd8ba` (Release-5.4.6), source commit
  `8bf6999f52a4db344a80ec024a78ab077e3e3d50`. Implementation commit `4e4341f`.
- [vp_state_audit.py](vp_state_audit.py): 3,065 serialized-member references in 141 classes.
  The requested classes have 80/389/369/669/92/106/19/27 references
  (Plot/Unit/City/Player/Team/Game/Map/Area). Reviewed 149 candidates: 115 missing lexical
  initializers, 18 partially initialized array tails and 16 nonserialized compiler findings.
  Ten category-3 fixes, 135 category-4 exclusions with reasons, four category-5 open findings.
- [vp_state_init.patch](vp_state_init.patch): ten insertion-only hunks in five files, one
  reason per member. Includes `vp_plot_init.patch`; apply with `git apply --unidiff-zero`.
  Fixes `CvPlot::m_iFreeMoveAcross`, `CvPlayer::m_iTotalArtsyAid`, three tile-yield trait
  flags, three initial public-opinion fields, and two cleared notification-slot fields.
  No field layout, serializer order, balance formula or AI algorithm was changed.
- LLVM19 `clang-tidy` `cppcoreguidelines-pro-type-member-init`: 172/172 TUs completed;
  109 unique constructor diagnostic locations retained. The first `CvGame` invocation
  needed the private tree's generated `commit_id.inc`; its retry passed. The checker does
  not follow reset/init helpers, and the lexical inventory is not whole-program dataflow
  proof. Seven pure audit/build/process-gate tests passed.
- **Before:** one stock series, three affected scenarios × three fresh processes:
  execution/pins/raw-map repeatability PASS. The historical intermittent map failure was
  **NOT_REPRODUCED**, without retries. Raw players hashes did differ in all three triples.
- **After:** all eight scenarios × three fresh processes: execution/pins/raw-map
  repeatability PASS. All three stock scenarios passed without `STOCK_MAP_DEFECT` handling;
  that unchanged exclusion is unnecessary for this fixed DLL. Raw players hashes also
  agree at every checkpoint of all eight triples. This proves the combined patch over
  this corpus; individual fields were not isolated with poisoned-memory DLL variants.
- Build: unchanged reference LLVM19 clang-cl Release x86/43-civ flags and defines;
  compilation and LTO capped at four jobs. [vp_state_build.py](vp_state_build.py) recreates
  the bounded recipe. DLL: `host/out/v1/CvGameCore_Expansion2.dll`, I386, SHA256
  `08310d6397e54d9ecc6fa26866cdd55a0a3b29213abea5c8dd8bc1253ccf4014`.
  Build marker is `Release-5.4.6-0-gdcb33a65 Dirty`, generated before the local source commit.

The historical suite used stock/plot-init/P15 hashes from the original experiments;
`CIV5_DLLS` also contained V1 and `CIV5_SESSION_DLL` pointed to V1, but `test_real` selects
the historical DLL by scenario SHA. Fixed-DLL qualification is therefore the separate
24-run series from [vp_state_regression.py](vp_state_regression.py), using copied experiment
and pin metadata with candidate DLL provenance and identical checkpoint/journal expectations.
Austria's fixed-DLL snapshots matched the original reference; P15 batch/Rust also retained
trace conformance. Original scenarios, pins, `test_real.py` and the Austria reference are unchanged.
The historical suite reproduced the stock defect in `tiny_map_city_five_turns` batch:
all three records report repeatability FAIL solely at `state_hash.map`, while execution
and pins PASS. Initial map hashes included `b009cac8f4ed92ba` versus `34bf842abf0c323a`;
the unchanged `STOCK_MAP_DEFECT` accepted this one triple. The other 45 records passed
repeatability. All seven full/final pairs also had equal raw maps before any exclusion.

Four category-5 fields remain unchanged: `CvDllNetInitInfo::{m_bStatReporting,m_iNumVictories,
m_iPitbossTurnTime}` and `CvReplayInfo::m_eGameType`. Missing constructor writes are visible,
but correct network/replay producer values need the separate consumer probes listed in the
evidence; they are not ACCEPTED_DIVERGENCE. Eighteen `CvTeam` arrays serialize physical capacity
80 after initializing 64 legal IDs; unused indices 64..79 are category 4, unchanged. Raw teams
remain volatile; raw game also retains the known nested-vector/pointer serialization issue.
V1 does not promise whole-game byte determinism or repair garbage already stored in old saves.

[Audit archive](../stand/evidence/v1-state-audit.zip) preserves before/after cross-references,
all candidate decisions, compiler logs, build recipe, process gates and validation logs.
[Upstream PR text](../mods/upstream/vp_state_init.md) is drafted; no PR was opened.
Combined code/Ponytail self-review completed; this is not an independent review.

No game was launched. Every x86 launch used the machine-wide slot and a fresh tasklist gate,
waiting for game/other x86 processes; x64 hosts were allowed. No installed data, original saves,
fixtures, pins, policy, reference VP/x64 tree was changed. No downloads/push/merge; local commits
only. The sole authorized main write is `host/work/pipeline/V1/impl-status.md`.

---

# B1 deterministic bench — PARTIAL, 2026-10-09

Implementation `1848955` on `codex/B1` adds `stand/bench/agent.py`, a strict input guard and
`run_episode.py` boundary qualification using the existing stand/Rust session. **The 30-turn
observe → agent → act acceptance is not achieved.** Rust requires a complete `--actions` file
before spawning its host and exposes no external incremental action input. Research/production
candidate lists and an explicit defeat reason are also absent from `player_v1`. Requests
R-B1-01/02/03 are recorded in [bench notes](../stand/bench/README.md) and
[evidence](../stand/evidence/b1-bench.json); no host/VP/Rust guard was modified or bypassed.

The literal B1 prohibition on foreign IDs conflicts with the valid initial observation's barbarian
contact (player/team 63). Pending owner clarification, the guard stops **before agent spawn**;
no filtering or hidden-data fallback occurs. This is not an observed leak of hidden entities.

| Final episodes `stand/bench/b1-1`, `b1-2` | Result |
|---|---|
| Configured limits / observers | N=30, K=12; player 0, observe 0,1 |
| End reason / completed turns | Both `stuck`, turn 0; episode exit 2 |
| Real agent decisions / dispatched commands / host refusals | 0 / 0 / 0 in each episode |
| Bootstrap | 3 fresh checkpoint-only Rust sessions per episode, all host/client exits 0 and stand PASS |
| Observation and bootstrap repeatability | Both viewers and debug snapshots agree within each triple |
| Final step journals / result files | Byte-identical across the pair; journal SHA256 `e83ef2f2c2d901cbabe9f31aab75ca2d96522109a9e584000b7727703f8bfcf8` |
| Automated checks | 17 B1 + 13 existing session/observation tests PASS; no engine in unit tests |

The matching journal proves reproducible blockage only. Real latency stays in a separate per-step
file. The earlier `b1-a` attempt is retained: bootstrap passed, but its initial logger classified
the same input-contract stop as an error. No live refusal/defeat or research/production selection
has been demonstrated. Refusal policy is fail-stop; K/N and mandatory choices have pure tests.

x86 host built with `python host/build.py` and the requested read-only toolchain/VP overrides:
SHA256 `0826da1c5f97fd68cba873d5d52ebf0175832937f0287d47105622ee4525804f`.
Copied Rust executable SHA256 `67046efcfa317f214487ba22d12930da9281c8b8239d37094a2c6d93de55da70`;
private plot-init DLL `eb49c2087c25118f929254d418cca371bc30969c1c6a041e0cd10e3a9c0a11c8`.
Full DB/localization/fixture/source hashes, process IDs and checks are in the evidence and episode
manifests. Each of the nine total x86 bootstrap runs had a fresh tasklist check with no game or
other x86 session; the separate `civ5host64.exe` was permitted by the owner's 9 October decision.
No downloads, game launch, installed-file edits, scenario-pin changes, push or merge.
Combined scope/Ponytail self-review only; independent review remains pending.

---

# R1 final check by Fable, 2026-10-09 (reviewer run, before merge)

With the owner's game closed, the final `codex/R1` binaries (after the `Bind(int,int)` implementation) ran twice on
`tiny_map.lua`: both exit 78, journals byte-identical (103,947 records, SHA256 `29d90d00…`, versus 99,375 in
continuation-27), so `Bind(int,int)` is passed and the next first unsupported symbol is
`Localization::Lookup(const char*)` (`?Lookup@Localization@@YA?AVString@1@PEBD@Z`) — the CacheResults path now needs real
text lookups. Wall time 4–6 min per run (journal of 100k library calls). Record: `stand/evidence/r1-x64-final-check.json`.
This closes the NOT_RUN item of the R1 status; it is not an independent code review. Merged into `main` on the owner's
decision («сольём после 2 итерации»). Next R1 iteration starts at `Localization::Lookup` (mandate §4: adapter for the keys
the core actually requests, logged).

---

# R1 AMD64 initialization — PARTIAL, continuation 2026-10-08

Owner-approved manual continuation on `codex/R1`: code `60d3dd4`, isolated VP tree `c4be938`.
WorldBuilder no longer blocks DLL loading. The last observed run completed DLL load, game context,
both private database opens, the narrow Localization dictionary bootstrap and **CvGlobals::Init**.
It entered CacheGameDatabaseData/CacheResults and stopped at **Database::Results::Bind(int,int)**,
symbol ?Bind@Results@Database@@QEAA_NHH@Z, exit 78. That operation is now implemented with
sqlite3_bind_int and passes the native check. **The next unsupported symbol has not been observed
on the current build; DoGameStarted and final two-process repeatability remain unverified.**

Execution is paused at mandate §0.3 ("реальные прогоны VP — по одному, и не во время игры владельца").
The pre-existing CivilizationV_DX11 PID 27276, started 18:33:47 UTC, was discovered only at about
20:32–20:34 UTC, after continuation runs had already overlapped it. This is a recorded process-gate
violation, not a clean compliance claim. The agent did not launch, stop or modify that process.
No further VP runs followed discovery. An owner reply permitting simultaneous isolated x64 runs,
or closure of the game, is needed before continuing the current binaries and comparing two fresh runs.

| Last observed prefix (continuation-27, PID 25716) | Result |
|---|---|
| DLL load / DllGetGameContext / both database opens | Completed |
| Localization bootstrap / CvGlobals::Init | Completed |
| CacheGameDatabaseData / map generation / DoGameStarted | Not completed / not reached / not reached |
| Library call entries / ICv callback entries / host markers | 99,363 / 4 / 7 |
| Unsupported events / exit | 1 / 78 |
| Canonical journal | 99,375 records; SHA256 7df908c58c07df61a7db2a0a3aa522eda4f5723f985286087525479747d0d002 |
| Final-build repeatability | NOT_RUN; historical WorldBuilder pair is not reused |

Counts are method entries, not successful completions. The four ICv callbacks are QueryInterface,
InitGlobals, GetCacheFolderPath and ShouldValidateGameDatabase. The canonical journal belongs to
the explicitly hashed continuation-27 binaries, before Bind(int) was implemented; current output
hashes are separately recorded in [evidence](../stand/evidence/r1-x64-init.json).

All 173 VP translation units rebuilt with at most four jobs. Host, VP DLL and the own r1_sqlite.dll
are AMD64, importing only Windows system libraries and that source-built SQLite library. Sharing
one pinned SQLite 3.7.17 runtime fixes a real cross-module connection crash caused by two static
SQLite instances. Lua 5.1.5 uses the previously verified source; no new downloads occurred.

Resolved refusals, in order: eager WorldBuilder constructor; empty Localization String lifetime;
optional FDebugHelper PDB preload; real file logging; database read/write open; narrow dictionary
bootstrap; non-row Execute; UTF-8 conversion; cache database creation flags; query Execute;
FAutoArchive reset/clearDelta; transactions; SelectAll; named text/int getters; Results projection;
SelectAt; HasColumn; float getters; SelectWhere; optional missing text; integer Bind. Exact symbols,
per-attempt binaries and reasons are in [the continuation ledger](../stand/evidence/r1-x64-continuation-runs.json).
Attempts 6/7 crashed on the old duplicated SQLite runtime (attempt 7 accidentally reran old binaries
after a failed link); attempt 22 timed out while progressing. These attempts are retained as failures.

[VP patch](vp_x64.patch) contains seven hunks, each with a reason: two size_t compile fixes; four
WorldBuilder exclusion boundaries retaining the script-map terrain/coast validators; one guard
omitting optional closed PDB preloading in x64 DllMain. No simulation rule was changed. Actual
ICvGameContext1::GetWorldBuilderMapLoader()->Preload(L"unsupported.civ5map", false) reached the
logged ?Preload@CvWorldBuilderMapLoader@@SA_NPEB_W_N@Z refusal, exit 78, with no WorldBuilder
constructor. [WorldBuilder proof](../stand/evidence/r1-x64-worldbuilder.json) is from the prior DLL
with the same WorldBuilder source; the final DLL was not rerun after the activity gate was detected.

Validation: four native tests PASS after the full rebuild; final host --db-read PASS with two equal
passes and unchanged input. Checks cover real transactions/projections/binds/named getters, Unicode
conversion including embedded NUL, real log output, empty String/archive lifetime, CRC, locking,
timer, Lua and abort argument capture. Current x86 host preprocessing matches a91c6ac; no x86
executable was built or run. All 3,063 reference VP files and private input hashes are unchanged.
Ponytail self-review completed; no independent review is claimed.

[Abort inventory](../stand/evidence/r1-x64-abort-stubs.json): 224 VP / 22 host generated abort thunks,
245 unique symbols, plus listed manual guards. No successful closed-function stubs. Dictionary
lookup/composition/ICU and archive registration/serialization still refuse; the dictionary bootstrap
only validates and retains the selected real database. Gameplay and nonempty archive behavior are
not qualified. Existing engine_policy.txt is unchanged.

Artifacts: [initialization evidence](../stand/evidence/r1-x64-init.json),
[observed journal](../stand/evidence/r1-x64-calls.jsonl),
[raw ABI arguments](../stand/evidence/r1-x64-raw-arguments.json).
Only local commits on codex/R1; no pipeline, Rust session, stand.test_real, push, merge, installed-game,
save, fixture, pin or reference changes. Main remains unchanged except the explicitly requested
ignored host/work/pipeline/R1/impl-status.md.

---

# Independent review of codex/p33-bind-reset, 2026-10-08

Reproduced at `8ec9742`: 282 processes, all eight gates PASS, first diff null; `host.test_db_probe` 19/19 OK.
Reviewer probe: the `cached` bind sequence on a mutated private copy of modded.db (TECH_POTTERY prerequisites
replaced by TECH_SAILING and TECH_MINING) returns `[5, 4]` on both the Firaxis x86 DLL and the x64 slice, so the
bound rows come from the database, not from fixed values. Codex's `stand.test_real` run (753 s, 2/2 OK,
`host/work/p33/real.log`) was checked, not rerun: the host change is the one-line `--db-bind` dispatch plus the
`_SECURE_SCL=0`/`_HAS_ITERATOR_DEBUGGING=0` layout alignment in `db_read.cpp`, which only affects that translation
unit. Note for the record: in P3.1/P3.2 the consumer's `Results` object was larger than the DLL's 64-byte layout;
benign (over-allocation), now aligned. Merged fast-forward into `main`. From here on the batch pipeline
(`stand/pipeline.py`) runs P3.4–P3.6 with independent Codex reviews; Fable reviews per batch.

---

# P3.3 UTF-8 Bind and Reset, 2026-10-08

Started from clean `main@07937f4` on local `codex/p33-bind-reset`. Production `49f1079`,
corpus/tests `0fcc2a4`. No push/merge. Evidence: [p33-database.json](../stand/evidence/p33-database.json).
The x64 slice now executes the actual CvTechClasses prerequisite-cache pattern: heap Results,
one prepare, Reset/Bind/Step for successive technologies, Release/delete and Close. Both string
Bind overloads and Reset/TryReset call pinned SQLite 3.7.17; other overloads remain absent.
The shared consumer has 17 fixed native sequences, not a script parser.

Measured x86 first, then implemented x64. All three repetitions per architecture agree, including
operation order, arguments, return values, errors, statement counts and typed rows. Eight literal
controls independently compare the bound x86 rows with the original `--db-read` route. The formal
single-command run is PASS: **282 processes**, 222 exit0 and 60 expected exit2; all eight gates PASS,
first diff null. Individual negative Bind/Reset calls are successful *experiments*, not successful
database operations. All 276 existing private database files stayed byte-identical, six deliberately
missing paths stayed absent, every process was reaped. The 156 P3.2 cases remain in the corpus.

| Probe | Measured original x86; matched by x64 |
|---|---|
| Agriculture / Pottery / Future prerequisites | `[]` / `[0]` / `[78,76,77,75]`; separate ordered Future `[75,76,77,78]` |
| Missing type / empty string / explicit length4 (`TECH`) | Empty rows; length=-1 Pottery recovers `[0]` |
| Reset after EOF | true/code0, one statement remains; Step without rebind gives false/code101 and no rows |
| Read-only UPDATE then Reset / TryReset | Reset false/code8; TryReset true/code8; subsequent Reset true still has code8 |
| Bind indices0 and2 | false/code25; valid index1 afterward returns its real rows |
| Bind/Reset/TryReset on unprepared or released Results | false; connection ErrorCode remains0; no statement and no crash |
| Borrowed Agriculture→Pottery versus copied | Both empty: shortening retains the original byte length in the borrowed value; this pair alone cannot prove copying |
| Equal-length Pottery→Sailing, borrowed versus copied | `[1]` versus `[0]`; the short overload's buffer ownership is observable |
| Close with an outstanding statement | Finalizes it, closes DB, ErrorCode=-1/ErrorMessage=null, exclusive file reopen succeeds |

Close behavior required replacing the old x64 outstanding-statement exception with actual Firaxis
finalization. Results becomes invalid after that Close: the isolated `close_pending` case deliberately
leaves its heap object untouched until process exit. Other cases test exported new/Release/delete.
StatementCount after Close is unsafe in the original DLL and recorded as unavailable (`null`), not0.
The persisted JSON prefix identifies the next call even if a DLL crashes; no measured case crashed.

The new const-map use also exposed inconsistent STL settings between db_read.cpp and the VP PCH.
Both native DB translation units now use `_SECURE_SCL=0` and `_HAS_ITERATOR_DEBUGGING=0`; independent
disassembly/CodeView checks confirm x86 Results size64 and member offsets match the Firaxis DLL.
No public header, amalgamation, installed DLL or engine rule was changed.

Before implementation, the same aligned consumer fails x64 linking on exactly the four new methods.
Objects, source copies, input hashes and linker output are preserved in `host/work/p33/before-bind-aligned/`.
After: `host/work/p33/final-native/`, x86 SHA256 `6e9a570c3914327ca9b4d68af4a0778472453c88177a60aae21728a6456e1aae`,
x64 `a6cc6de14fb4b931a14afc4aed6c4bfac53be1c509d5ecc2e33f38e216c6fe2e`.
The x86 binary is also preserved beside the x64 binary. Backend identity remains mandatory;
only module/pointer_bits are excluded. All eight public headers and pinned SQLite bytes are unchanged.

Lead reran `python -m unittest host.test_db_probe -v`: **19 PASS**. Independent helper A owns the
Python corpus/tests; helper B reviewed DLL semantics, layout, traces, validator and final artifacts.
Review found three shared-consumer omissions that could previously pass (missing Execute, buffer
overwrite or empty Step); fixed sequences now reject them. ID/op/returned/diagnostic/exit mutations
fail at exact paths, and a shared wrong ID fails the independent literal sentinel. No remaining
review blocker. Lead owns C++, integration and all native/game runs; no parallel VP processes.

Lead reran `python -m unittest stand.test_real -v` on the rebuilt x86 host: **2/2 PASS in 753s,
no SKIP/BLOCKED**, 62 sequential host processes (24 batch, 24 Rust, 14 full/final diagnostics).
Execution, pins and repeatability PASS; Austria 3 batch +3 Rust matches the preserved original-client
reference. Other scenarios have no independent original-client conformance claim. Stock raw-map
FAIL did not surface this time; the historical `m_iFreeMoveAcross` defect remains open, and the
existing narrow full/final stock-map exclusion is unchanged. Rust SHA256 is still
`6fbe0902fb082988b4b5d8407cee5d7df23f49eb153603f1d452f31538cf05ef`; its fake suites were not rerun
(Rust was untouched). Logs and all 62 run directories: `host/work/p33/real.log`, `real-summary.json`.

Boundary: fixed public-method DB behavior, not full ABI or an x64 game engine. Rust, state guards,
game fixtures, pins and original reference are unchanged. P3.4 and Vox Deorum were not started.

---

# Independent review of codex/p32-sqlite-parity, 2026-10-08

Reproduced at `051dd2a`: `python host/x64_probe.py --read-db host/work/modded.db --out host/work/p32-review-fable`
→ PASS, 156 processes (96 exit 0, 60 exit 2), all six gates PASS, first diff null; both backends report 3.7.17 /
`2013-05-20 00:56:22 118a3b35…` and the seven options; the x64 executable imports KERNEL32 only; manifest source
hashes equal the committed files. `host.test_db_probe` 16/16 OK. The pinned archive (`022ef41b…`) unpacks to the
pinned `sqlite3.c`/`sqlite3.h`, and the check-in `118a3b35…` on sqlite.org is tagged `version-3.7.17`, the same id
the Firaxis DLL reports. Evidence artifact hashes match the local before/after runs; the "before" control fails
on `$.error_message` as recorded. The 20 reviewer probes from the P3.1 review (overflow, printf, empty SQL, bool
text variants, declarations, BLOB, multi-statement, write attempts, conversions) now give diff null on all cases.
`stand.test_real` with the rebuilt host: 2/2 OK in 729 s; `tiny_map_move_turn` and `tiny_map_policy_completion`
(stock DLL) failed repeatability on `state_hash.map` only, the known `m_iFreeMoveAcross` defect, pins PASS.
Merged fast-forward into `main`. Next task proposed: P3.3 (Bind/Reset on the real prerequisite query), plan section.

---

# P3.2 pinned SQLite backend, 2026-10-08

Started from clean `main@f6483c8` on local `codex/p32-sqlite-parity`; corpus/tests `673424e`,
production `f4a7180`. No push/merge. [p32-database.json](../stand/evidence/p32-database.json)
records exact source/binary/input hashes, paired results and artifacts.

P3.1 used system SQLite 3.51.1 against Firaxis SQLite 3.7.17. The version difference changed
numeric overflow, accepted SQL and error wording. The x64 executable now statically links the
unmodified official 3.7.17 amalgamation, built with clang-cl AMD64, `/Od /fp:precise` and the seven
options measured on the real x86 DLL. OMIT_AUTOINIT is preserved: Connection checks explicit
sqlite3_initialize before Open. Dynamic system-backend loading was removed. Empty/comment-only
SQL now matches the wrapper's actual Execute=false/code0 behavior, closes and returns query exit2;
it is not silently promoted to successful EOF. No public Firaxis header or amalgamation was patched.

The single authorized archive download is kept outside git in `toolchain/sqlite-3071700/`.
The archive, sqlite3.c and sqlite3.h hashes are pinned in `x64_probe.py`; missing/mutated input
refuses compilation. A physical private-copy mutation of sqlite3.c was refused before any object
was produced. Source ID is `2013-05-20 00:56:22 118a3b35693b134d56ebd780123b7fd6f1497668`;
ordered compile options exactly match OMIT_AUTHORIZATION, OMIT_AUTOINIT, OMIT_DEPRECATED,
OMIT_PROGRESS_CALLBACK, OMIT_TCL_VARIABLE, TEMP_STORE=2, THREADSAFE=1. Only KERNEL32 is statically
imported. This is native AMD64 execution, with the executable itself recorded as the backend module.

Formal before/after used identical SQL and private source bytes: 26 cases × 3 fresh processes ×
2 architectures in each run. Before uses the P3.1 wrapper/backend with only the shared consumer's
zero-length-file rejection removed, so empty SQL reaches both real implementations. Its separate
build manifest records those input hashes; `f4a7180` identifies the new comparison harness, not the
old native binary. Preserved system-backend run: overall/database_conformance/backend_identity
FAIL and comparison exit1; the first diff is `$.error_message` on units (old wording vs new).
Static run: all six gates PASS in 156 processes, first diff null; 96 successful queries and 60
expected refusals. All 300 private database files remained unchanged, the 12 intentionally missing
database paths stayed absent, and all 312 processes were reaped.

| Probe | Real x86 | Before: system SQLite | After: static 3.7.17 |
|---|---|---|---|
| Positive REAL/add/sum/text overflow, including exactly +2^63 | INT64_MIN | INT64_MAX | INT64_MIN |
| Negative overflow (control) | INT64_MIN | INT64_MIN | INT64_MIN |
| printf() | prepare error1 | accepted | prepare error1 |
| Empty/comment-only SQL | false/code0/closed | exception/code-1/not closed | false/code0/closed |
| EOF ErrorMessage | unknown error | no more rows available | unknown error |

All 39 x86 outputs for the original 13 cases equal the preserved P3.1 raw JSON. Their query
definitions and fixture constructor are unchanged. Empty SQL is a zero-byte file, not an inserted
semicolon. Identity is an independent mandatory gate across all repetitions; a shared unknown
source ID does not count as parity. Only pointer_bits/module remain excluded from equality;
sqlite_version and error_message are now compared exactly. No value correction/normalization added.

Agent A (`p32_tests`, separate worktree) supplied independent corpus/mutation tests. Lead repeated
16/16 PASS: mutated option/source ID, absent/shared-unknown identity, system backend, damaged/missing
archive/c/h, error wording and unexpectedly accepted printf all fail with the appropriate gate/path.
Agent B (`p32_review`) reviewed source and recorded x86/static results read-only, including the
compiler-sensitive +2^63 conversion; no blockers. Lead owns implementation and every native/game run.
The reviewer then independently revalidated all 156 final raw records, both run manifests/output
hashes and the 39 legacy x86 records; the only report correction was distinguishing missing paths
from existing database copies.

Final serial game regression with the rebuilt x86 host: `stand.test_real` 2/2 methods PASS,
713 seconds, no SKIP/BLOCKED. Its 24 batch + 24 Rust sessions across eight scenarios pass execution,
pins and repeatability; 14 further full/final diagnostics runs also pass the existing comparison.
Austria passes the preserved original-client reference in 3 batch + 3 Rust sessions; other scenarios'
original conformance stays NOT_CHECKED. No new original-client runs or reverse-control runs here.
The historical stock m_iFreeMoveAcross FAIL did not recur in this series and remains open.
Rust/source fixtures/pins/reference are unchanged; as specified for P3.2, the Rust fake 49+7+10
suites were not rerun. The same verified P3.1 Rust binary was used for the real sessions.
All game processes finished; log/index are `host/work/p32/real.log` and `real-summary.json`.

```powershell
python host/x64_probe.py --read-db host/work/modded.db --out host/work/p32-new
python -m unittest host.test_db_probe -v
```

Build commands and input hashes: `host/work/p32/final-native/db-build.json`; before/after outputs:
`host/work/p32/{before,final-native}/db-read/`; compact paired checks: `host/work/p32/paired-summary.json`.
One-time archive setup is documented in CONTRACT; builds never download implicitly.
No Bind/Reset, named getters, UTF-16/BLOB, writes, engine integration or installed-file changes.
Matching this corpus/source identity does not prove the whole SQLite/Firaxis ABI or a working x64
game. P3.3 remains the proposed UTF-8 Bind/Reset slice, not work started here.

---

# Independent review of codex/p31-database-slice, 2026-10-08

Reproduced at `d537816`: `python host/x64_probe.py --read-db host/work/modded.db --out host/work/p31-review-fable`
→ PASS, 78 processes (36 exit 0, 42 exit 2), first diff null, same backend hashes/versions as the evidence
(Firaxis DLL `f9563739…` SQLite 3.7.17 / `winsqlite3.dll` `35693293…` 3.51.1); the manifest's `db_read.cpp`,
`db_x64.cpp`, `build.py` hashes equal the committed files (the two Python files differ only by the later CLI
commits, as stated). `host.test_db_probe` 13/13 OK. The AMD64 executable imports KERNEL32 only. The x86 host's
hash differs from the evidence only by its PE link timestamp.

Reviewer probes outside the fixed corpus (20 queries, both binaries, private copies; outputs in the ignored
`host/work/p31-review-probes*/`). Matched x86 byte for byte: GetBool on TEXT `true`/`TRUE`/`tru` → true and
`yes`/`1`/` true`/`0` → false; declared `Boolean`, `bool`, `BOOLEAN NOT NULL` and `CAST(.. AS boolean)` stay
INTEGER; declared lowercase `boolean` holding TEXT/REAL keeps the runtime type; BLOB gives type 4 with a NULL type
name on both (the corpus validator rejects it instead of accepting it silently); expression columns; `SELECT a;
SELECT b` silently runs only the first statement on both; `PRAGMA user_version=5`, `CREATE TABLE`, `ATTACH` fail at
step with 8/8/14 on both and leave the copies unchanged.

Divergences, all from the backend version, not from the wrapper:

1. Positive double→int64 overflow: `GetInt64` on REAL ≥ 2^63 (`1e21`, `1e300`, `sum()` of large REAL,
   `9223372036854775807 + 1`) and on TEXT `'9223372036854775808'` returns INT64_MIN (int32 0) in SQLite 3.7.17
   but INT64_MAX (int32 −1) in 3.51.1. Negative overflow agrees (INT64_MIN).
2. 3.51.1 prepares SQL that 3.7.17 rejects: `printf()` → x86 prepare error 1, x64 PASS. The candidate is more
   permissive than the oracle; in a mod-compatibility setting that direction is invisible to the x64 side.
3. Empty or comment-only SQL: Firaxis `Execute` returns false with `ErrorCode()==0` ("not an error") and `Close`
   proceeds; the x64 slice throws "empty SQL is outside P3.1 query contract", so the probe output has
   `closed=false`. An explicit refusal, not a stub; `return false` on a NULL statement would match Firaxis.

Conclusion: the slice is accepted for its stated scope (fixed corpus, conformance to the real x86 DLL, no stubs,
sources unchanged, exits and gates fail closed). Using the system `winsqlite3.dll` inherits every SQLite version
difference, so before any engine integration (P3.2 and later) the backend should be the public-domain SQLite
3.7.17 amalgamation compiled for AMD64 (the version Firaxis ships), or each divergence above becomes a corpus case
with an explicit expected-difference record. Regression with the host rebuilt from this branch:
`stand.test_real` 2/2 methods OK in 727 s, all 16 `run.main` groups execution/pins/repeatability PASS (Austria
trace_repeatability/conformance PASS, the others NOT_CHECKED as before); the stock raw-map defect did not surface
in this run.

---

# P3.1 native database read slice, 2026-10-08

Baseline `main@f58f3a1bcb2e92edda830ff0b148958dac5c0321`; local branch `codex/p31-database-slice`.
Tests `a24981c`, native implementation `e93437d`, CLI failure handling/test `46cb5c3`/`e391abc`.
No merge/push. Exact input/binary hashes and compact results: [p31-database.json](../stand/evidence/p31-database.json).

An actual AMD64 process now reads private database copies through a selected implementation of
the unchanged Database::Connection/Results declarations. It uses system winsqlite3 (SQLite 3.51.1),
while the original x86 host calls the installed Firaxis DLL (SQLite 3.7.17). Python SQLite constructs
only the synthetic fixture. The candidate's only static DLL import is KERNEL32; it loads native
system SQLite directly. It does not proxy queries through x86. All eight public headers match
the P3.0 hashes. The x86 diagnostic dispatch precedes game/session initialization.

Lead's one-command run at `e93437d`: 13 cases × 3 fresh processes × 2 architectures = 78.
Execution, repeatability, database conformance, negative controls and bounded coverage PASS;
first diff is null. All source/private database hashes are unchanged; each query releases its
statement, successful queries repeat on the same Results, Close permits an exclusive file reopen,
and all owned processes are reaped. There are 36 successful-query processes and 42 expected-error
processes: missing DB (open/14), corrupt DB (prepare/26), bad SQL/table/column (prepare/1), forbidden
write (step/8), integer overflow during stepping (step/1). Empty results instead end with DONE/101.
Error stage/code are read before Release; a false Step never alone means success.

Actual Firaxis behavior matters: INTEGER becomes COLTYPE_BOOL only for declared lowercase
`boolean`, while `BOOLEAN` remains INTEGER. ColumnTypeName gives runtime names. GetBool uses
32-bit integer != 0, leading t/T for text, and false for FLOAT/NULL. GetColumns defaults to `*`.
The corpus preserves int64 extremes and values above 2^53, IEEE double bits, UTF-8 and NULL versus
empty text. Independent input sentinels guard against common serializer mistakes. Only four
diagnostic fields are excluded from cross-backend equality: pointer_bits, module, sqlite_version
and version-dependent error_message wording. Raw values remain recorded and validated; numeric
error code, stage, cell types and values remain compared. Gameplay normalization/pins are untouched.

Agent A (`p31_db_tests`, separate worktree) supplied fixed-corpus and mutation tests; the lead
repeated all 13 tests. Cell/type/missing-row mutations produce exact first paths; missing fields,
false EOF, retained statements, changed DB copies and shared wrong sentinel values fail. A final
CLI test caught missing status raising KeyError; it now returns explicit failure (1), with the
result retained. Agent B (`p31_db_review`) reviewed source and original-DLL disassembly read-only.
Its GetColumns finding was fixed before the formal native run; final review had no blockers.

Regression on the fresh Rust executable (`6fbe0902fb082988b4b5d8407cee5d7df23f49eb153603f1d452f31538cf05ef`):
49 session + 7 state-guard + 10 observation tests PASS. `stand.test_real` passed 2/2 methods without
SKIP: 24 batch + 24 Rust sessions across eight scenarios, plus 14 full/final diagnostics processes.
All scenario execution and pins PASS. The stock city batch group reproduces the known raw-map
repeatability FAIL, already at snap_initial (run 1 `b009cac8f4ed92ba`, run 3 `c2bdf5f49baaa65a`).
The existing narrow test expectation accepts this known defect; the stand still records FAIL.
All other groups' repeatability PASS; no new exclusion, pin change or VP fix was introduced.
The seven new-game scenarios retain player_v1 and the loaded Austria fixture retains debug_control.
Austria's existing original reference passes in 3 batch + 3 Rust sessions. A further 3 Rust runs with
`--post-load baseline` execute successfully but fail pins/conformance and return stand exit 1, as
required. No new original-client runs: other scenarios' original conformance remains NOT_CHECKED.
No required P3.1 check was skipped/blocked. Logs and a compact per-run index are in `host/work/p31/`.

Reproduce with the existing local toolchain/inputs from HANDOFF:

```powershell
python host/x64_probe.py --read-db host/work/modded.db --out host/work/p31-new
python -m unittest host.test_db_probe -v
```

`host/work/p31/final-native/` holds build commands/header/compiler/CRT hashes, native manifests,
raw typed rows/errors and first-diff.json. The default P3.0 compile/link control also still passes:
x86 link PASS, supplied x86 import library's x64 link BLOCKED (the expected old boundary).
Native production code was not changed after this run; the subsequent Python CLI fix is separately
covered by the pass/fail/missing-status test.

This is database conformance for a fixed method/query corpus, not full C++ ABI compatibility or
x64 simulation. Bind/Reset, named getters, UTF-16, BLOB/embedded-NUL text, writes and game initialization
are outside the slice; unsupported methods are not replaced by success stubs. No gameplay rules,
Rust guard, installed files, fixtures/pins/reference, dependencies or neighboring project changed.
The next proposed slice is UTF-8 Bind + Reset/rebind for the actual technology-prerequisite query
in CvTechEntry::CacheResults, measured against x86 first; no game-backend integration yet.

---

# Rust state validation, 2026-10-08 (previous run)

Baseline: clean `main@0ea0b35a75e252e4f3604d03ca6305a3e5df7b13`. Local commits: `b4fcb68`
(independent fake-host tests), `5124606` (production guards). No push or merge. Exact source/binary
hashes, paired inputs and outcomes: [runtime-state-validation.json](../stand/evidence/runtime-state-validation.json).

The old runtime accepted all three review probes without player observations: an untouched unit
moving on checkpoint, +40 own-unit damage on end_turn without an event, and +50 bystander damage
during an otherwise valid melee attack. The same inputs now fail at the offending acknowledgment,
exit 2, retain `session_result.status=fail`, send no next action and leave no owned host alive.
Checkpoint/close share a recursive comparison of all required semantic roots, including coverage
and sync RNG. Raw state hashes, volatile data and transport metadata remain outside this check;
stand comparisons/pins are unchanged. Every live response requires combat and city-health data;
empty journals remain valid. End-turn HP/death checks run even with an empty new event suffix;
attack HP exemptions apply only to its two proven participants. Existing event-chain, turn/phase,
healing, promotion, death and Settler-consumption checks remain in force.

Agent A (`state_guard_tests`, separate worktree) independently reproduced before/after: 116 paired
executions with identical fixture/action hashes; 60 old false PASS now refused, 40 existing refusals
retained, 16 legal controls pass both. Agent B (`state_guard_review`, read-only) found an overly broad
initial economy-coverage guard: a declared project/process production gap must remain legal for a
movement-only session. That was corrected and given paired positive/action-negative controls before
the final binary. Final review found no blockers; it was a source/test review, not an engine run.
The lead independently repeated all fake suites: session 49/49, observation 10/10, state guard 7/7
methods covering 116 processes. Cleanup/deadline/EOF tests remain present and passing.

Real runs were strictly serial on private data copies. `stand.test_real`: 2/2 methods, no skips,
24 batch + 24 Rust processes across all eight scenarios; execution, pins and repeatability PASS.
The seven new-game scenarios use player_v1; Austria remains debug_control. Full/final-only diagnostics
match in 14 further host processes. Separately, city/combat/fifty-turn scenarios each passed three
fresh Rust debug_control runs through `stand.run.main` without observers: execution/pins/repeatability
PASS. Austria's existing original-client reference passes in 3 batch + 3 Rust runs; reverse
`--post-load baseline` in 3 Rust runs gives execution PASS but pins/conformance FAIL and exit 1,
as required. The negative-control test itself passes. No new original-client runs were performed.

No required check was SKIP/BLOCKED. This run's stock repetitions agree, but the preserved stock
`m_iFreeMoveAcross` FAIL remains open; no new exception or repinning was introduced. Original
conformance is bounded by the existing Austria projection/trace and shared save decoder, not full
engine equivalence; the seven other scenarios have original conformance NOT_CHECKED.

Reproduction (use the existing toolchain from HANDOFF/runtime README):

```powershell
$exe = 'C:/Dev/_Personal/_Mods/civ5/host/work/runtime-state-validation/candidate-r2/debug/civ5-runtime.exe'
python runtime/tests/test_session.py $exe
python runtime/tests/test_observation.py $exe
python runtime/tests/test_state_guard.py $exe
```

Real suite used the separate `host/work/runtime-state-validation/real-checkout` at `5124606`,
with the exact pinned historical map and save copied into its fixture locations. The canonical
hill map's checkout line endings differ from the pinned historical artifact (one CRLF, otherwise LF);
neither that canonical file nor its pin was rewritten. Both inputs were hash-checked before dispatch.
Run from that private checkout with these existing absolute local inputs:

```powershell
$env:CIV5_REAL = '1'
$env:CIV5_SESSION_CLIENT = $exe
$env:CIV5_SESSION_HOST = 'C:/Dev/_Personal/_Mods/civ5/host/out/civ5host.exe'
$env:CIV5_SESSION_DB_SOURCE = 'C:/Dev/_Personal/_Mods/civ5/host/work/modded.db'
$env:CIV5_SESSION_TEXT_SOURCE = 'C:/Dev/_Personal/_Mods/civ5/host/work/localization.db'
$env:CIV5_DLLS = 'C:/Dev/_Personal/_Mods/civ5/toolchain/out/CvGameCore_Expansion2.dll;C:/Dev/_Personal/_Mods/civ5-vp-runtime/clang-output/Release/CvGameCore_Expansion2.dll;C:/Dev/_Personal/_Mods/civ5-vp-p15/clang-output/Release/CvGameCore_Expansion2.dll'
$env:CIV5_AUSTRIA_REFERENCE_DIR = 'C:/Dev/_Personal/_Mods/civ5/stand/runs/p15-reference-bundle'
python -m unittest stand.test_real -v
```

The fresh tested executable SHA256 is `c2c938ea9d7f59b6353ea0b7aed48971d8945096b631c701ed3fa967741d6d88`;
the preserved baseline executable is `893b65f7555c3748b7ae4ed3e4e446ccb9d18a4be696e54a2a59df99fe25d268`.
The limit is verification of supported observed transitions, not proof of the full engine, all
information-flow properties or security against an arbitrarily dishonest host. No host/VP/protocol,
installed game, fixture commands, pins, reference or dependency changes; no Vox Deorum work.

---

# Independent review of codex/p30-boundary (5708ba4), 2026-10-08, by the lead

Reproduced on a fresh build of HEAD, engines run strictly one at a time: 160 stand tests (30 real-engine
classes skipped by their opt-in flags) and 49+10 Rust fake-host tests OK; Austria 3 batch + 3 Rust sessions
conformance PASS with the 3 `--post-load baseline` controls FAIL (exit 1); stock DLL session/city 10 OK;
stock policy reproduces the map-hash repeatability FAIL (session run 3 differs from run 1 already at
`snap_initial`, a different garbage value than Codex's run, consistent with uninitialised `m_iFreeMoveAcross`);
private plot-init DLL: policy+Worker 6, combat 4, fifty-turn development + observation 6, all OK.
Installed DLL (`23fb48dd…`, mtime 2026-10-07 13:24), `config.ini` and the ten saves in `ModdedSaves\single` match
the backup manifest. Nothing was pushed or merged.

Findings, most important first:

1. **Post-load mechanism (fixed in `review/post-load-landmasses@ebe4c2c`).** Codex's own `stand/runs/p15-landmasses/`
   runs (`ICvMap1::RecalculateLandmasses` after load) have `state_hash.map` equal to the original client's
   turn-0 and turn-1 saves (`a57a040aa2861e7a`, `9167842727ada85c`), while the shipped water-only restore keeps the
   raw loaded map (`e0b644f6508e62a9` at turn 0, `bba7fd397a3d11ef` at turn 1) with the documented 4-byte
   `CvLandmass::m_cContinentType` residual. The rebuild zeroes exactly that field; the client's post-load save has it
   zeroed, so the "changes IDs/yields" objection describes what the original does. Re-verified on HEAD: map and
   supporting-data blocks equal to the reference at initial/after_human/final in 3 batch + 3 Rust processes.
   The default is now `landmasses`; `water` stays as the narrower control, `baseline` as the negative one.
2. **Rust client (debug_control mode, the stand default).** `main.rs:1207/1320` compare player observations that
   are empty without `--observe-players`, so checkpoint/close never prove the world unchanged beyond tracked items;
   `main.rs:758` skips the unit-damage check for every unit on `attack`/`end_turn` and `turn_combat_effect` only
   checks units named in a combat event, so unexplained unit damage passes (probes against a mutated fake host:
   moved unit on checkpoint, 40 damage at end_turn, 50 damage to a bystander, all `pass`; the same in player_v1 mode
   fails). `main.rs:1092` disables all combat/death checks when `diagnostics.combat`/`city_health` are absent (the
   real host never omits them). The stand's cross-run comparison, not the client, is what catches such changes.
3. **Stand.** `--reference-dir` is copied without any provenance/hash check (`run.py:1705-1712`), so a previous host
   run passes as an "original" reference by convention only. `decision_trace.py:40-43` silently drops `P15 rng`
   lines between decisions, contrary to README.md:105 (no effect on the current logs). Legacy `--scenario load|new`
   can report repeatability PASS with zero snapshots compared (`run.py:1823/1940`; overall still fails).
   Gameplay effect checks and milestone turns are keyed on `exp['name']` (`run.py:1463-1471`), so a renamed fixture
   loses them; failed effect checks are labelled `INCONSISTENT`, which README defines as a host bug. Manifest
   `argv` is `sys.argv`, not the `run.main` arguments. `p15-reference-diag3/observation.json` was templated from
   diag2 by `decode_reference.py:3`; the three client sessions, logs and saves are nevertheless real and distinct.
4. **Scope.** `stand/run.py` grew into a scenario language (12 action types with parameter schemas, `[id=N]`
   selectors) plus ~1,300 lines re-implementing VP rules (economy, policy, farm progress, combat, healing, fog) and
   every `Real*` test class drives the host through its own harness instead of `run.main`; this is the "second
   runner / scenario language" the brief excluded. P3.0 is honest but tautological: an I386 import library cannot
   satisfy an AMD64 link, which was known before the probe.
5. Leftovers: `ICv*` wrappers obtained in `checkAction` error paths are not released; `host/REPORT.md` at f8847e4 was
   UTF-16 (fixed by Codex's rewrite).

Follow-up on 4 (same branch): the rules oracle is replaced by data. `stand/pins.py` pins, for every named checkpoint
of a scenario, the semantic paths `turn, active_player, players, map, diagnostics.rng.sync/economy/work/combat.events/
city_health` plus the `events/combat/city_damage.jsonl` journals of one reviewed run into
`stand/scenarios/<name>.pins.json` with provenance (git head, host/DLL/DB/fixture hashes, run dir, reviewer). `run.py`
reports a separate `pins` status (PASS/FAIL/NOT_CHECKED; FAIL fails the overall exit) next to execution/repeatability/
conformance; `--reference-dir` now requires `provenance.json` with kind `independent-original-client`, so a host run
cannot pose as an original. All eight scenarios were pinned from fresh batch runs on this host (run 1) and re-checked
against runs 2 and 3; raw block hashes are never pinned. `run.py` 2050 -> ~1320 lines; the per-scenario effect
validators, their fake-evidence tests and the six copies of "3 batch + 3 Rust match" are gone (`stand/test_real.py`
runs every scenario with `CIV5_REAL=1 CIV5_DLLS=<a>;<b>`). The observation-vs-audit verifier stays: it checks the
host's fog projection against the host's own audit, not game rules.

---

# P3.0 database ABI probe, 2026-10-08 (current run)

The approved reserve is now executable: `python host/x64_probe.py --out host/work/p30-local-check`.
Choose a new output directory each time. The probe compiles one function against the actual
`CvGameDatabase.h` in both architectures, then links only the supplied database import library.
It does not load the resulting DLL, open a database or run the engine. Reproduction, header/library
hashes and actual binary inventory: [p30-x64.json](../stand/evidence/p30-x64.json).

The x86 positive control links and imports `Database::Connection::Execute(Results&,const char*,int)`
from the game's database DLL. The identical source compiles to AMD64, but x64 linking fails on
`__imp_?Execute@Connection@Database@@QEBA_NAEAVResults@2@PEBDH@Z`. The supplied x86 import is
`__imp_?Execute@Connection@Database@@QBE_NAAVResults@2@PBDH@Z`; its runtime DLL is also I386.
No replacement declaration, stub or forced unresolved link hides this boundary. Probe execution
PASS means the expected boundary was reproduced; x64 linking remains BLOCKED, not a working port.

Actual host/VP linkage and PE imports give this bounded graph (VP source `dcb33a6`, LLVM19.1.7):

| Consumer | Supplied boundary |
|---|---|
| Host and VP | Utility, FireWorks and FLua static inputs; database, localization and Lua DLL imports |
| VP additionally | WorldBuilder archive |
| Localization DLL | Database DLL |
| Database DLL | Lua DLL |
| Save loader | Game's zlib DLL, loaded on demand |

All seven supplied archive/import-library inputs and inspected runtime binaries are I386; the
seven inputs are identical in the stock-source and private plot-init source trees. Lua is open
source; this finding concerns its supplied build. FireWorks and WorldBuilder `.obj` files are
archives, not single objects. The graph is not a full port dependency closure.

Independent review checked the real header, exact imports/undefined symbol and absence of an x64
output. The lead repeated the probe after promoting it to its final path. Existing output is
refused without overwrite; a missing compiler records execution FAIL rather than the expected
link boundary. The gameplay binaries/dependencies and installed files were untouched.

Next proposed work is one native x64 database slice: read-only open, Execute/Step, typed row reads
and close, compared with the existing x86 library on identical private DB copies. No SQL semantics,
database replacement or x64 simulation is proven by P3.0, and that follow-up has not started.

---

# P2.6 player observation and final regressions, 2026-10-08 (same package)

The same279-command,50-turn world now runs with separate version1 observations for players0/1.
Rust resolves actors, targets and city selectors from that player's DTO. Full debug state remains
a private identity/effect verifier, including pre-dispatch checks; it cannot supply missing observed objects.
Requested missing or malformed observations fail before dispatch. The old explicit `debug_control`
mode remains for save/Austria regression; it is not described as fog-safe player input.
Pins and compact proof: [p26-observation.json](../stand/evidence/p26-observation.json).

Three fresh batch and three Rust processes agree at every common checkpoint. Each batch emits92
world checkpoints and184 player observations; each Rust session emits371 and742 respectively.
The same living foreign units enter and leave visibility:4 identities for viewer0 and11 for viewer1.
Reversing viewer order0,1 ->1,0 preserves the world/RNG, both callback journals and each player's view.
A final-only debug control also agrees. No active-player switch is used to read a different view.

Three fresh resource probes use a separate pinned map: visible Iron(4,3) is hidden until the required
technology, Wheat(4,4) is visible with known Agriculture, and unexplored Iron(14,7) is omitted.
The view uses team-revealed caches under fog and additionally checks invisibility/cargo for foreign
units. Audit files independently assemble getter evidence but share underlying VP getters: they are
verification artifacts, not an independent engine or player context. Live cargo/invisible-unit
fixtures remain NOT_OBSERVED. AI-own economy has strict scope/identity/research checks, not a second
independent full economy projection. Debug/observer teams, hidden-nationality metadata and arbitrary
save loading are explicitly unsupported in observation mode; there is no broad fallback.

Lead checks:117 pure tests plus the new Path-metadata regression,49 legacy Rust fake and10 observation
fake tests PASS. Three real observation methods PASS (the resource method reran after a JSON-evidence
serialization repair). Final regressions:23 stock P0/P1/session/city,13 private-DLL P0/P1,6 policy/Worker,
4 combat and1 two-city rejection method PASS, zero SKIP. Fault-injection tests correctly expect
engine failure/crash/timeout; they are not successful gameplay. Austria again passes3 batch +3 Rust
required projections/traces, while all3 reverse controls fail conformance as expected. No new original
client process ran in this package; those references are the existing independent P1.5 captures.

Two failures discovered during verification remain preserved. The first resource probe passed its
game assertions but failed writing a Path into JSON; `file_info` now serializes filesystem paths and
has a focused existing/missing-file check. Older combat scenarios with no city damage lacked a journal;
the host now creates an explicit empty journal before DLL initialization. Missing files still fail
the assessor; all4 real combat methods passed after repair. The first audit also exposed Lua's integer
fourth argument for `IsInvisible`; the final audit passes1, matching the native default cargo check.

Both isolated agents reviewed the integrated observation contracts, getters, runtime and stand;
their earlier identity/observer-team findings are fixed. `snapdiff.py` is unchanged since P2.1,
with no added volatile exclusions. Engine37 implemented/29 no-op/189 unsupported; UI32/18/98, script11.
Narrow animation/message no-ops added during the package have source-specific justifications.
Dependencies remain unchanged. No installed game/configuration writes, Vox integration, LLM/API,
push or merge. Execution/repeatability PASS for the private-DLL scenarios; new original-client
conformance NOT_CHECKED, full Austria conformance still PARTIAL. The longer stock policy control
reproduces a map-byte repeatability failure already at the initial snapshot: all6 engine executions
PASS, batch repeatability FAIL;2 of3 test methods PASS and1 FAIL. The same private-DLL policy scenario
passes above. The shorter stock regression passing does not close this defect.

```powershell
$env:CIV5_SESSION_DLL='C:/Dev/_Personal/_Mods/civ5-vp-runtime/clang-output/Release/CvGameCore_Expansion2.dll'
$env:CIV5_OBSERVATION_REAL='1'
python -m unittest stand.test_observation.RealObservation -v
```

---

# P2.5 fifty-turn development, 2026-10-08 (previous run)

The fixed279-command scenario now develops two cities through50 turns in both batch and Rust.
Monument completes13, Worker1020 is born29, Farm completes36, Settler1030 is born43 and founds
Antium1032 at(7,3) on45. Tradition26 and Authority41 (`POLICY_HONOR`) are explicit choices.
Warrior1002 kills a barbarian45, performs a defensive75-damage hit47 (not a kill), and earns
Shock I48. Antium production grows125/250/375/500/625 on46..50. Pins, process identities,
commands and compact proof: [p25-development.json](../stand/evidence/p25-development.json).

This uses a separate map with both original starting plots made hills. Flat-map probes with the
chosen production sequence exceeded the50-turn boundary; their outputs remain preserved. The two
terrain differences and map hash are explicit. No game speed, seed or rules were adjusted, and
the original tiny_map scenarios remain unchanged.

Real city combat required `GameplayCityCombat` and `GameplayCitySetDamage` observations. The
latter is called before the damage field is written, so the trace records old/new arguments and
the actual getter; the next snapshot must prove application. Antium takes38 damage on46, then
heals through29/20/11/2. Complete callback chains distinguish damage from healing between snapshots.
The runtime also recognizes science after a verified kill with the Authority opener already owned:
observed research increases300. It does not allow arbitrary same-turn progress or regressions.

The previous continuation (`test-session-hill-development-extended.4`) remains an acceptance FAIL:
Antium production500->125 on50. Barbarian theft is a source-supported candidate, but its exact
call was not observed. The final script explicitly orders the defensive hit; it does not weaken
production checks. Adding the city-damage trace alone preserved the earlier commands and retained
projection across362 snapshots. The final full/final-only control also matches state/RNG and both
callback journals.

Lead verification: **3 real development methods PASS**, covering3 batch +3 Rust processes,
continued rejected commands and observer control; **71 pure and49 Rust fake checks PASS**, no
skips in these targeted runs. The earlier broad pure invocation separately skipped3 opt-in real
methods, subsequently run above. Independent review found that same-turn intermediate city damage
could be changed and restored without the stand noticing. The final assessor rejects that, damaged
new cities, and unexplained same-turn maximum-HP changes. All6 recorded runs pass the corrected
assessor. Host and runtime were independently reviewed by the two isolated agents.

Execution/repeatability PASS; original-client conformance NOT_CHECKED. City capture and commanded
city attacks remain outside this bounded proof. P2.4's previous P0/P1 checks and Austria's existing
partial proof remain historical; the full regression pass is scheduled at the P2.6 boundary.
Stock P2.2 map FAIL remains recorded. No broad exclusions, installed changes or Vox dependency.
Local commits only. Continuing approved P2.6 player observation.

```powershell
$env:CIV5_DEVELOPMENT_REAL='1'
$env:CIV5_SESSION_DLL='C:/Dev/_Personal/_Mods/civ5-vp-runtime/clang-output/Release/CvGameCore_Expansion2.dll'
python -m unittest stand.test_multi_city.RealDevelopment -v
```

---

# P2.4 combat/promotion, 2026-10-08 (previous run)

The fixed 150-action experiment now performs a real melee attack at27, follows the target,
survives multiple AI attacks, and earns Shock I at30. Warrior1002 deals41 damage and receives18
in the first attack. At30 it has1900 experience100 and89 damage; the normal promotion handler
adds Shock I, advances level1->2 and heals10 damage. No combat values or experience are assigned
by the host. Pins, run/process identities and compact evidence: [p24-combat.json](../stand/evidence/p24-combat.json).

`diagnostics.combat` and `combat.jsonl` contain ordered callbacks, actual pre-hit damage and
computed results. Extra observations do not call combat/applicability functions. A last-event-only
validator failed on real multiple-hit deaths; the final implementation verifies the complete event
suffix. A skip before the AI phase really heals33->23 before the first hit; direct pre-hit getters
distinguish this from inferred arithmetic. A non-retaliated ranged attack's attacker-final slot is
zero even for a damaged attacker, so it is not mistaken for healing.

Continuation exposed an old host error: a moved warrior killed by ranged fire at30 was required
to restore movement at31. The host now accepts absence only with a matching lethal combat participant
observed during that same turn; live units still must restore movement. The first attempted check
via destruction-display callback failed: ordinary ranged defender death does not call that callback.
Both failed probes are retained locally. No generalized missing-unit or volatile exception was added.

Lead verification: **4 real combat tests PASS**, including3 batch +3 Rust fresh processes, exact
journals/state/RNG, continued negative commands, full/final-only observation, melee death30 and
moved/ranged death31 with rejected commands to the deceased. **51 pure checks,42 Rust fake checks,
and13 real P0/P1 checks PASS, no skips**. Injected faults in P0/P1 remain expected failures, not gameplay
successes. Independent host review found target invisibility missing from preflight; it was fixed,
and callback/getter/death handling was reviewed again. Engine35 implemented/29 no-op/191 unsupported;
UI32/18/98, script11. No new original-client run: conformance NOT_CHECKED for this new scenario;
Austria's earlier partial boundary and P2.2's stock map defect remain unchanged.

```powershell
$env:CIV5_COMBAT_REAL='1'
$env:CIV5_SESSION_DLL='C:/Dev/_Personal/_Mods/civ5-vp-runtime/clang-output/Release/CvGameCore_Expansion2.dll'
python -m unittest stand.test_combat.RealCombat -v
```

Lead owns host/integration and all engine runs; isolated Rust and stand agents own their validators.
Local commits only. Continuing approved P2.5: a fixed50-turn world with two cities.

---

# P2.3 Worker/Farm, 2026-10-08 (previous run)

From P2.2 `fc33309`, branch `codex/p23-worker` now executes the fixed 126-action Worker experiment
through turn27. Production through `ORDER_TRAIN` creates Worker1018 at turn20; it moves (3,3)->(4,3),
then `MISSION_BUILD` starts Farm work. The real unpillaged improvement appears at27, resetting work
progress and increasing food2->3. Code, binaries, fixture pins and process evidence:
[p23-worker.json](../stand/evidence/p23-worker.json). The private plot-init DLL is explicit; no installed
DLL, mod, database or game configuration was changed.

One additional callback was reached: `GameplayUnitWork`. All five VP callers use this void callback
for the worker animation; mission/progress processing proceeds in VP. Its narrowly documented no-op
allows movement and work to complete. Work diagnostics use const/cached getters, not build or AI queries.

The first post-build transition restores movement0->120 with progress still90; later transitions add90
until completion. Source confirms queued missions run in the end-turn auto-move phase. Validators permit
only that first restoration with the same observed pending mission; later stalls/regressions fail.
They retain the actual produced ID and completed improvement through close. Independent review caught
and fixed missing coverage/ancestor checks, a wrong-improvement first-ack false PASS and non-Worker
acceptance. Missing fields, idle queue without a new unit, disappearing IDs, false completion and later
stalled work are rejected. No normalization hides those differences.

Verification: 3 batch + 3 Rust processes PASS with equal full observed state, RNG, journals and map hashes;
continued negative session and full/final-only observer control PASS. Refusals cover foreign/missing units,
wrong phase/turn/coordinates, unavailable Tank, occupied queue, no movement and already completed Farm;
all preserve the previous snapshot and accept later valid commands. Lead repeated 12 pure Worker checks
and all31 runtime fake tests successfully. Policy regression: another3+3 PASS. Austria: another3+3 PASS
against unchanged required original projection/trace, with3 reverse controls correctly failing conformance.

Execution/repeatability PASS; new original-client conformance NOT_CHECKED. Austria remains PARTIAL overall.
The P2.2 stock map-hash defect is still recorded as FAIL; no broad exclusions were added. Engine coverage:
34 implemented /29 no-op /192 unsupported; UI32/18/98; script11. Work snapshots remain debug data.
Lead handled host/integration/serial engine runs; isolated Rust/stand agents cross-reviewed implementations.
Local commits only. Next approved slice: P2.4 actual combat and its observed consequences.

```powershell
$dll = 'C:/Dev/_Personal/_Mods/civ5-vp-runtime/clang-output/Release/CvGameCore_Expansion2.dll'
python stand/run.py --experiment stand/scenarios/tiny_map_worker_farm.json --dll $dll --session-client runtime/target/debug/civ5-runtime.exe
$env:CIV5_WORK_REAL='1'; $env:CIV5_SESSION_DLL=$dll
python -m unittest stand.test_work.RealWork -v
```

---

# P2.2 policy/completion and plot initialization, 2026-10-08 (previous run)

Baseline `6da82bc` was pushed to `origin/codex/p21-city`. The P2.2 implementation is on
`codex/p22-policy`; hashes, exact code/dirty provenance and local artifacts are in
[p22-policy.json](../stand/evidence/p22-policy.json). Nothing from P2.2 was pushed or installed.

The fixed 29-turn experiment now completes Pottery (10), Monument (17), Mining (20) and Animal
Husbandry (29), and explicitly opens Tradition at mandatory turn 28. The real VP handler deducts
culture 5200 -> 0, adds its opener, and clears the policy blocker. Granary remains in progress;
the final research blocker is the declared stopping boundary. Every follow-up is checked, with
completed identities retained through close. Refused requests leave the observed state unchanged.

Five additional callbacks are source-verified presentation only (combat animation/damage display
and messages); UI combat focus retains its actual state. Simulation damage is resolved synchronously
by VP. No AI, policy requirement, RNG call or new hash field is bypassed. Preflight policy applicability
can invoke a GameEvent, but this host has no mod Lua listeners; this is not a universal hook contract.

## New stock-DLL defect and isolated fix

| Hypothesis -> single change | Observation and limit |
|---|---|
| Occasional map mismatch might be harmless serialization noise | Source shows `CvPlot::reset` leaves `char m_iFreeMoveAcross` uninitialized. `CvUnitMovement.cpp:35` uses a positive value to make an owned destination cost zero movement. It is semantic; map hash remains compared. |
| One bad map byte | Inverting the map FNV64 under the single-byte assumption gives unique candidate absolute byte 63456, 0 -> 16. The write trace maps it to `CvPlot.cpp:13744`, that field. The bad raw byte was not captured: this localization is an inference, not direct raw proof. |
| Initialize that counter in the normal new-map reset | [vp_plot_init.patch](vp_plot_init.patch) adds one zero assignment. Separate build `eb49c208...` passes 3 batch + 3 Rust processes, all 29 turns and map hashes. No evidence of complete determinism for every world is implied. |

The original stock reviewed suite remains **FAIL: 87 tests, 2 failures, zero skips** (city observer
and policy repeatability map hashes). Earlier stock passes and later matching retries do not erase
these failures. Both stock and patched fixtures remain runnable with different explicit DLL pins.
The new patch changes neither field layout nor its serializer and does not repair garbage already
stored in a save. The builder also changes the serialized build-version string from Clean to Dirty;
the new DLL is therefore not silently substituted into old original-client conformance.

Private build: VP `dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`, only the tracked patch applied in
`../civ5-vp-runtime`, existing `toolchain/build_vp_clang_local.py --config release`, LLVM 19,
x86/43-civ defines, SDK 7.0/VC9 and the existing compatibility shim. Source/patch/builder/DLL/PDB
hashes are recorded. Independent review found source differs by exactly that initializer and linker
arguments agree after path normalization. Installed DLL/configuration, root `vp-src` and input DBs
are unchanged.

## Current verification

- Preserved P2.1 baseline: 71 tests PASS, zero skips; current Rust fake suite: 20 PASS.
- Patched DLL: 3 real policy checks PASS, zero skips (six fresh transports, unchanged-state negative
  session and full/final-only observer control); 13 P0/P1 real tests PASS, zero skips, including
  expected assert/crash/timeout failures, truncated fixture and tiny-map movement/full turn.
- Unchanged P1.5 diagnostic DLL: Austria 3 batch + 3 Rust runs PASS against required original
  projection/direct trace; 3 reverse controls correctly FAIL conformance with exit 1. Old original
  references are reused; no new GUI runs. Stock explicit tiny-map fixture also passed three processes.
- Independent review fixed accepted-command journal numbering and a false PASS that previously
  ignored later technology/building choices; 24 pure rereview checks passed. Symbols over 96 bytes
  are rejected consistently. Semantic/RNG mutations and missing required observations still fail.

Execution/repeatability on the patched policy fixture: PASS. Independent policy conformance:
NOT_CHECKED. Stock policy repeatability: FAIL. Austria remains PARTIAL overall despite its required
projection PASS; the shared save decoder, other RNG streams, mod Lua/hooks and unobserved AI still
limit coverage. No new volatile exclusions or dependency on Vox Deorum were introduced.

Lead owns host/integration/all engine runs; p22_rust and p22_stand implemented isolated runtime/stand
pieces and cross-reviewed them. The approved continuation is P2.3 worker/farm, then P2.4–P2.6;
commands for the explicit patched policy variant are in stand/README.md.

---

# P2.1 city sessions, 2026-10-08 (previous run)

P2.1 extends the existing host/stand/Rust path from `3b2c511cd0d7464251f1c2a35566f72aaab9a447`.
Implementation: `40993878fcda2ddb9b0a144ed452a75a8e2af941` on `codex/p21-city`; final `6da82bc` pushed in P2.2.
Compact hashes, process IDs and preserved artifacts: [p21-city.json](../stand/evidence/p21-city.json).

The pinned tiny map now founds Rome at (3,3), selects Pottery and Monument, and completes five turns
in one live Rust-controlled VP process. Research grows 0 -> 3170 hundredths (cost 63); production
0 -> 2000 (cost 65). The selected technology/building is not yet complete. Three batch and three
session processes agree, including current sync RNG, economy, checkpoints and command/event order.
This is an x64 controller of the existing x86 engine, not a rewrite or a restorable world snapshot.

## Causes and small fixes

| Evidence / hypothesis | Single change and observed result |
|---|---|
| Found reaches camera, animation and city-message callbacks | Three source-verified visual no-ops; founding consumes settler and creates owned city. No game-rule changes. |
| Research applicability getter errors | Lua CanResearch uses luaL_optint: pass numeric 0, not boolean false. Real ResponseResearch selects Pottery. |
| Rejected End Turn changed cached blocking -1 -> 2 | Refresh UpdateTestEndTurn at startup/accepted action boundaries; rejected preflight only reads it. Full snapshot unchanged on negative tests. |
| Second-turn policy notification getter unsupported | Preserve actual Is/SetPolicyNotificationSeen state, initially false; do not dismiss policy requirements. |
| Third turn asserts in GetDiploResponse SQL | Gameplay DB lacks Language_en_US. Attach the private localization copy to gameplay connection; the real join works with unchanged input rows. |
| First greeting then requires UI | Default rejects at turn 2. Explicit intro_greeting=close permits only DEFAULT_ROOT + INTRO + data -1, logs the event and completes its active request after the frame returns. Five turns then pass; other dialogs still fail. |
| Review: a moved, consumed settler remained in movement tracking | Clear that ID after successful founding; move -> found -> one full turn passes. |

Dispatch is through VP mission/research/production handlers on the simulation thread. No state writes,
seed selection, AI disabling, assert suppression or new broad volatile exclusions were introduced.
The localization hash and explicit greeting policy are part of the new experiment. The original tiny
and Austria action sequences, fixture hashes and references remain unchanged.

## Verification and limits

- Baseline preserved: EXE/PDB and 57 passing tests (zero SKIP) in `host/work/p21-baseline/`.
- Full P0/P1/P1.5/P2/P2.1 suite: 71 tests PASS, zero SKIP. Rust fake suite: 13 groups PASS.
- After independent review: 14 city tests PASS again, including 3 batch + 3 Rust sessions.
- Full/final-only observation produces the same final projection. Extra session acknowledgments also
  agree with batch checkpoints. Default greeting rejection and moved-settler control pass.
- Negative tests reject wrong phase/turn/unit/player, foreign city, unavailable/unknown/duplicate choices
  and repeated founding without changing the snapshot; valid requests still work afterwards.
- RNG members, progress, identity, absent/malformed completion state, command order, ambiguous/truncated
  event logs and mismatched localization hashes are detected. Existing noise boundaries remain intact.
- Austria: three batch + three Rust runs match the existing P1.5 required projection and direct original
  trace; three reverse-control sessions execute/repeat but correctly fail conformance (exit 1).

New city execution/repeatability: PASS. Independent city conformance: NOT_CHECKED; no new original-client
run was made. The inferred greeting Back bridge has source and headless evidence, not original EXE proof.
Austria conformance stays PARTIAL overall: prior three original-client runs are reused; decoded reference
saves share host/save.cpp, while the original decision trace is independent. Other RNG streams, hidden
AI, mod Lua/hooks, full city yields/queues and raw original map-hash differences remain outside proof.
Economy v1 is additive to snapshot v2; absent observation is never substituted with zero or success.

Independent review crossed ownership: p21_rust reviewed/fixed stand proof checks; p21_stand reviewed/fixed
Rust completion handling and reviewed host semantics. The lead owned host, integration and every real
engine run. Review findings were fixed and critical tests repeated. No agents ran VP concurrently; no
installed files/config, Vox Deorum source/dependencies, external LLM or remote branches were changed.
Engine coverage now: engine 34 implemented / 26 no-op / 195 unsupported; UI 30 / 15 / 103;
script 11 implemented. GameplayDiplomacyAILeaderMessage remains conditional and fail-closed.

Reproduce the city experiment:

```powershell
runtime/target/debug/civ5-runtime.exe run --stand stand/run.py -- --experiment stand/scenarios/tiny_map_city_five_turns.json
$env:CIV5_SESSION_REAL = '1'
$env:CIV5_CITY_REAL = '1'
$env:CIV5_FIXTURE_SAVE = 'C:/Dev/_Personal/_Mods/civ5/stand/runs/20261007-162151-load-1/AutoSave_Initial_0000 BC-4000.Civ5Save'
python -m unittest stand.test_stand stand.test_diagnostics stand.test_decision_trace stand.test_session stand.test_city -v
python runtime/tests/test_session.py runtime/target/debug/civ5-runtime.exe
```

The existing Austria commands below still reproduce positive and reverse controls. Build commands and
local inputs remain in runtime/README.md and CONTRACT.md. Next runtime slice: one explicitly handled
mandatory policy choice, followed by observed research/production completion; do not start it implicitly.

---

# P2 live sessions, 2026-10-08 (previous run)

P1.5 `92f118f56293f6d5d1453a26888fcd6b76d6f6a5` was fast-forwarded and pushed to `main`
at the owner's request. P2 continues locally on `codex/p2-session`. Tested implementation:
`44da6132cffd7921f7cbae3f87682a1c31a96acf`; the evidence/documentation commit follows it.
Compact checked evidence, hashes, run paths and process IDs: [p2-session.json](../stand/evidence/p2-session.json).

## What changed and what it proves

Previously the host consumed an entire action file before returning control. It now also supports
`--session stdio`: one versioned request, acknowledgment and written diagnostic state at a time,
in the same live process/world. The simulation thread blocks for input without advancing VP.
Shared action parsing/preflight/dispatch preserves the batch handlers. Rejected commands do not
dispatch missions or advance the compared state; valid commands can follow a rejection. Movement
in a session is deliberately one adjacent legal plot; long routes are rejected before dispatch.

`runtime/` is one Rust crate. It reads/validates each v2 snapshot before sending the next command,
checks movement, turn transition and restored moves, then requires closed + EOF + successful
host exit/result/teardown. The existing stand still prepares private inputs, records hashes and
assesses repetitions/conformance. This is an x64 controller of the existing **x86 engine**, not
a port of game rules. No Vox Deorum code, installation, dependencies or integration was touched.

Windows kill-on-close Job containment precedes spawning; only the stdout reader is threaded.
Bounded writes, deadlines, Ctrl+Break and forced parent termination were tested. Protocol errors,
including a broken output pipe while sending the final closed response, leave a failed command
stage and cannot leave a passing result. Logs stay on stderr; stdout contains protocol JSON only.

## Verification on final code

| Check | Result |
|---|---|
| Before P2 | 45 existing tests OK, zero SKIP; original host EXE/PDB preserved in `host/work/p2-baseline/` |
| P0/P1/P1.5 + session suite | **57 tests OK, zero SKIP**, including real engine, unchanged RNG/noise tests and seven real session tests |
| Rust fake-host suite | **7 groups OK**, including 31 malformed response/state cases, ordering, blocked writes, timeout, cancellation and descendant cleanup |
| Tiny map | 3 fresh batch + 3 fresh sessions; five common snapshots and command journals equal; all 12 session snapshots repeat |
| Austria | 3 fresh batch + 3 fresh sessions; seven common snapshots and journals equal; all 13 session snapshots and ordered decision traces repeat |
| Austria original reference | Required v2 fields + independent original decision trace PASS; settler `(25,13)`, no Austrian city, `owned=28` |
| Austria reverse control | 3 sessions, execution/repeatability PASS, conformance **FAIL**, CLI exit 1; city `(26,14)`, `owned=35`, old scores return |

The original reference is the existing three P1.5 client runs, **not new GUI runs in P2**.
Its saves still share `host/save.cpp` as decoder; the direct original AI trace is independent.
Full engine conformance remains **PARTIAL**: raw original map-hash difference, other RNG streams,
hidden AI and mod Lua/hooks have not gained coverage. Diagnostic snapshots are not save/restore.
`snapdiff`, diagnostic schema, VP instrumentation and engine no-op policy are unchanged; no new
noise exclusion or game-rule modification was introduced.

Independent read-only review found missing failed-stage attribution on transport errors, a
legacy error-message mismatch, and PASS left after a failed final response. All were fixed;
the lead rebuilt and reran the complete suite, including the new broken-output test. One earlier
56-test run failed the message assertion; a subsequent premature run against the old locked binary
was stopped and excluded. Both logs remain in `host/work/p2-baseline/`; only `tests-verified.log`
is final evidence. Build warning about unavailable proprietary library PDBs remains unchanged.

Roles: lead owned host/protocol, integration and all real engine runs; `p2_rust` owned `runtime/`;
`p2_stand` owned runner/tests; `review_p15` independently reviewed without engine runs. Separate
worktrees/outputs, no concurrent real simulations, no changes to installed DLL/config/saves.

Reproduce (local private inputs and portable Rust build setup: `runtime/README.md`):

```powershell
runtime/target/debug/civ5-runtime.exe run --stand stand/run.py -- --experiment stand/scenarios/tiny_map_move_turn.json
$env:CIV5_P15_TRACE = '1'
runtime/target/debug/civ5-runtime.exe run --stand stand/run.py -- --experiment stand/scenarios/austria_skip_turn.json --dll ../civ5-vp-p15/clang-output/Release/CvGameCore_Expansion2.dll --reference-dir stand/runs/p15-reference-bundle --reference-trace stand/runs/p15-reference-bundle/decision.log
```

Add `--post-load baseline` to the second command for the failing reverse control. Final suite:
`CIV5_SESSION_REAL=1`, `CIV5_FIXTURE_SAVE=<pinned fixture>`;
`python -m unittest stand.test_stand stand.test_diagnostics stand.test_decision_trace stand.test_session -v`.
Rust checks: `python runtime/tests/test_session.py runtime/target/debug/civ5-runtime.exe`.

# P1.5 investigation, 2026-10-07 (historical run)

Continued `work/p0p1@f8847e4c45e8faa8737f5af3f1190fd2d5a3971b` in `codex/p15-austria`.
`work/save-loader` and `work/stand` were already ancestors; no reset, remerge, push or PR.
The old report below is historical. Current cause/fix: `b2270e1`; strict trace runner: `17d9650`.

## Cause and controlled experiments

**Missing post-load water caches caused the Austrian settler divergence.** `CvPlot::reset` sets
four derived water flags false; `CvPlot.h:977-980` excludes them from serialization. `CvMap::Read`
restores adjacency, not these flags. `DoGameStarted -> Refresh(false)` invalidates found values but
does not restore water flags. The first settler evaluates sites before the next global
`CvGame::doUpdateCacheOnTurn`. Thus the first causal difference precedes its decision.

The fix uses `Plot:IsFreshWater(false) -> CvPlot::updateWaterFlags` after load/start, water plots
before land (land reads cached neighbouring lake flags). It restores only four derived booleans,
not IDs, yields, rules or RNG. This fixture changes from 0 freshwater/0 coastal plots to 49/109
(143 distinct plots). Sync RNG stays state `23745766`, calls 0, resets 1. The EXE's exact cache-refresh
caller was **not observed**; the restored inputs and downstream decision are established instead.

Real ordered candidates from `ExecuteFirstTurnSettlerMoves`, before movement/founding:

| Plot | Baseline host | Original = repaired host |
|---|---:|---:|
| 26,13 | 71786 | 102201 |
| 26,14 | 91092 | 78932 |
| 27,12 | 65306 | 93153 |
| 27,13 | 0 | 0 |
| 27,14 | 51782 | 42463 |
| 25,13 | 99473 | 131215 |
| 25,14 | 96033 | 83483 |
| 25,15 | 74827 | 64984 |
| 26,15 | 67154 | 68685 |

The actual branch requires `value > incumbent * 1.1f`. Baseline accepts (26,14), then rejects (25,13).
Original/repaired accept (25,13). At turn 1 they have no Austrian city and `map.owned=28`.
Disabling only this fix restores founding at (26,14), `map.owned=35`. The first alphabetical
final-snapshot diff is an AI strategy; that consequence is not the first causal difference.

| Hypothesis -> sole change | Observation -> conclusion |
|---|---|
| Command order -> explicit skips 1001,1002,1003, End Turn | Divergence persists; GUI order and handlers verified |
| Score cache -> `InitScoreCalculation` | Same baseline choice; rejected |
| Layout -> `UpdateLayout(false)` | Same baseline choice; rejected; `InitTacticalAnalysisMap` is empty |
| Derived map state -> `RecalculateLandmasses` | All nine scores match, but also changes IDs/yields; narrowed, not shipped |
| Water caches -> only water-then-land `updateWaterFlags` | All nine scores and selected branch match in three fresh processes |
| Observer effects -> final-only snapshots / trace off / uninstrumented DLL | Same final projection including retained map/support hashes |
| Reversal -> only `--post-load baseline` | Old city and owned count return; conformance fails as required |

## Reference and environment

Fixture full SHA256 **`664f41202db575b76d6e03fc523b5a574f394858f1a1ae267fa259d97b67020d`**,
found by the old manifest in `stand/runs/20261007-162151-load-1/`, not a rotating filename.
It is a 40x24 saved game, distinct from `tiny_map.lua` (16x10). Turn 0/player 0 commands:
`MISSION_SKIP` on Settler 1001, Warrior 1002, Pathfinder 1003, each `(-1,-1,flags=0,append=false)`,
then `CONTROL_ENDTURN` when allowed. GUI Space / next-unit / Next Turn were observed in three
fresh client processes. Reference 2 saved before commands; reference 3 saved after commands.
Their extra saves did not change the observed decision or final projection relative to reference 1.

Both sides used diagnostic DLL SHA256
`05e6743aff0095e499f60f8c879d1d95b5d099eea49b52da6804245977300df2`, PDB
`4aae2829a64784cceead19df70c1b4b85060fa82a11be0c787c26c4cc4b01a39`, VP source
`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba` plus only `host/vp_trace.patch` in a separate clone.
The patch logs computed values and actual RNG draws; no extra draws, rules or serialization changes.
Build: existing `toolchain/build_vp_clang_local.py --config release`, LLVM19, 43-civ defines.
Original DLL full hash and data hashes are in the historical input table and candidate manifests.
Original PDB: `fa2fac1c36beb299080055503837b658a4de282e33cd959a503abafc19677e21`.
Final host: `270ca57a1a086eb04ea633f440213ebbf09de1b0262eaa92b546c3b37b9e28fe`, PDB
`9f730ff9ff0d0a26f6e2dd1ed6328316eae1fb3703df9d71489306c1d341be3d`.
The client cache DB differs as a file, but canonical comparison of every table/row with the host DB
found no differences (`host/work/p15-baseline/reference-original/db-diff.json`).

Client mods: CP151, VP17, EUI1, 43civs1, Squads1, ModpackMaker1, YnAEMP25, InfoAddict22. Lua logs
observe VP_LUAAPI, GlobalCityBombardRange, GlobalArchaeologistDigSites, Squads, YnAEMP, InfoAddict,
EUI; not a complete listener inventory. Host mod Lua/listeners remain absent. Effective game/player
options are compared in v2; original listener identities, map/async/generic/Lua RNG, full tactical/flavor
state and original live water flags remain NOT OBSERVED. They were potential factors, not presumed causes.

`stand/runs/p15-reference-diag{1,2,3}/`: independent client saves, direct decision logs and observation
journals. Final save hashes respectively:
`05ac54949badf779dfb105b864d0294e501098a10b609a5db33c2d460a57e103`,
`c83b3035873a6363b4efd19f5da93ada51277af7f22add80ca2bf8cc5b96b63f`,
`acf43dbf9e2bd81d3dc3c3efb2407c38de2bd377dd796485e2b4e046ff2dfdcd`.
All 11 direct records agree across three references and three repaired hosts. Required semantic fields
agree across all references, also with the uninstrumented client (`p15-reference-original1/`).

`p15-final-reference-decode/` uses the **same `host/save.cpp` decoder as the candidate**, limiting
independence. `p15-reference-bundle/` records initial/after_human/final provenance; its nonsaved water
cache fields are explicitly unavailable, not copied from candidate or treated as original false values.
Direct original decision logs provide independent evidence. Saves/assets/DLLs/PDBs remain local only.

## Validation and exact coverage boundary

`python -m unittest stand.test_stand stand.test_diagnostics stand.test_decision_trace` with the exact
`CIV5_FIXTURE_SAVE`: **42 OK, zero SKIP**, including real P0/P1, truncated saves, assert/crash/timeout,
and pure negative RNG/state/order/coverage checks (`host/work/p15-baseline/tests-final.log`). Later runner
additions were then verified with **45 OK, zero SKIP, 90.328 s** (`tests-integrated.log`), including four
real invalid-action cases (turn, unit, destination, premature End Turn). Fixed tiny-map: three processes/private copies, all five snapshots
agree (`stand/runs/p15-final-tiny/`); no independent tiny reference, conformance NOT_CHECKED.
Austria water: three processes/all seven snapshots agree (`p15-water/`); all 10 required fields agree
at initial/after_human/final. `p15-final-controls/` holds reversal and observation controls.
Integrated `p15-final-conformance/20261007-205410-austria_skip_turn-{1,2,3}`: execution,
snapshot/trace repeatability and required projection conformance all PASS, exit 0, first_diff=null.
`p15-final-reversal/20261007-205424-austria_skip_turn-{1,2,3}`: execution/repeatability PASS,
conformance FAIL, exit 1, first structured diff preserved. Trace first difference is the start score
71786 versus 102201. No scores/candidate order/RNG values are normalized to make this pass.

**Whole-state conformance remains PARTIAL:** raw `state_hash.map` differs between client and host
(final reference `9167842727ada85c`, candidate `bba7fd397a3d11ef`). It is not in this scenario's required
semantic projection and is not ignored by snapdiff. Byte dumps localized **all four differing bytes**
within the 1,573,016-byte map block: relative offsets 1572564/1572618/1572660/1572686, candidate
3/4/4/4 versus reference 0/0/0/0. PDB-symbolized write trace identifies exactly
`CvLandmass::Serialize -> m_cContinentType` (`CvMap.cpp:269`), landmasses 1–4. This is the landmass
art-style field used by `DefaultContinentStamper` (`CvMap.cpp:2435-2530`); serialized plot art fields
and every other map byte in this pair agree. The original caller resetting it was not observed; no
state mutation or new normalizer exclusion was added. Evidence: `p15-map-dump-reference/`,
`p15-map-dump-candidate/`, `p15-map-trace/` and `map-byte-diff.json` under the baseline work directory.
Prechange tiny-map also
had one unexplained third-run raw map difference (`p15-baseline/20261007-193914-new-*`), preserved;
subsequent triples, including state dumps, agree. No new broad volatile/no-op exclusions were added.
The three legacy noisy aggregate hashes are retained only as a limitation; v2 separately compares
exposed game/player/team/RNG semantics. Missing required fields fail, never imply equality.

Approved temporary DLL/config changes were restored byte-for-byte and hashes verified; all ten
original saves were verified/restored after client autosave rotation. Backups/restoration hashes:
`host/work/p15-baseline/approved-diagnostic-backup/`, `saves-original/`, `saves-after-experiment/`.
Installed mods, Steam options and upstream checkouts were not edited. Real runs were sequential.
Lead: original runs, lifecycle/cause/fix/integration/engine tests. A: semantic/RNG reads and normalization
tests. B: scenarios/runner and read-only Vox research. Independent review checked source and real
traces; earlier substantial findings were fixed. Final runner/journal review: no actionable findings,
32 pure/fake tests OK, no engine run by reviewer. No new overhaul dependency on Vox Deorum.
Five gaps and one next no-LLM smoke: `stand/vox-boundary.md`. Targeted Austria cause/fix is established;
complete Civ V/VP conformance, mod loading and arbitrary-world snapshot/restore are not.

---

# Historical P0 / P1 report, 2026-10-07 (before P1.5)

Branch `work/p0p1` (from `main` 4c3957e). Nothing pushed. Statuses below are from runs on this machine; every run
directory named here is under `stand/runs/` (git-ignored) and holds `manifest.json`, `host.log`, `result.json`,
`verdict.json`, `snap_*.json`, the database copies and the DLL's logs.

## Inputs (sha256)

| input | value |
|---|---|
| DLL `MODS\(1) Community Patch\CvGameCore_Expansion2.dll` (our 5.4.6 build, 43 civs, 2026-10-07 13:24) | `23fb48dd8054bfb7107fa3163c86124f9a315f907f6b56c3e25c63cea791b4c7`, 16,982,016 bytes |
| gameplay DB `host/work/modded.db` (= game `cache\Civ5DebugDatabase.db` after Mods -> Next) | `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4` |
| localization `host/work/localization.db` (= `cache\Localization-Merged.db`) | `38fcd7bbb2d78e9e031ef3e1458a283eca5a6d116c01ebe4b4b6ab3a0d0e466b` |
| map script `host/fixtures/tiny_map.lua` | in git |
| turn-0 autosave `ModdedSaves\single\auto\AutoSave_Initial_0000 BC-4000.Civ5Save` (written by the game, 2026-10-07 15:23) | `664f4120…67020d`, 214,960 bytes (personal save, not in git) |
| QuickSave (turn 135, 2026-10-06) | `cc75a803…f937c`, 1,813,118 bytes |
| build | clang-cl LLVM 19 + Windows SDK 7.0 / VC9 headers, defines in `host/build.py` (`MOD_GLOBAL_MAX_MAJOR_CIVS=43`) |

Mods in the saves' headers: (1) Community Patch, (2) Vox Populi, InfoAddict (read by `host/save.cpp`).

## Commands and statuses

| what | command | status |
|---|---|---|
| build | `python host/build.py` | ok, ~20 s |
| init only | `python stand/run.py --scenario init` | PASS |
| P1 scenario | `python stand/run.py --scenario new --map host/fixtures/tiny_map.lua --turns 1 --repeat 3` | 3/3 PASS, snapshots agree (`20261007-161411-new-1..3`) |
| load turn-0 autosave + 1 turn | `python stand/run.py --scenario load --save <autosave> --turns 1 --command none --repeat 3` | 3/3 PASS, snapshots agree |
| load QuickSave (turn 135) | `python stand/run.py --scenario load --save <QuickSave>` | PASS (`20261007-162155-load-1`) |
| negative + self-tests | `python -m unittest stand.test_stand` (with `CIV5_FIXTURE_SAVE` = the autosave) | 22/22 OK (10 runner-only on the fake host, 12 on the real engine) |

P1 stages verified in the `new` run: init -> create (ICvPreGame1 + Init/Init2/DoGameStarted, map script) ->
validate -> command (warrior 1002 (3,4)->(4,4) via `ResponsePushMission`, moves 120 -> 60) -> turn (3 units
skipped, End Turn via `Game.DoControl(CONTROL_ENDTURN)`, 7 frames, turn 0 -> 1, human active again, warrior moves
120; the AI founded Athens at (12,6), 7 plots owned) -> snapshot -> teardown, exit 0.

| status | result |
|---|---|
| P1 execution | PASS (new game); PASS also for the game-written turn-0 autosave loaded and played one turn |
| repeatability | PASS: 3 fresh processes, fresh input copies, identical `snap_initial/after_command/final.json` (fields + the DLL-serialized map and supporting-data blocks; the game/teams/players blocks are excluded because VP writes uninitialised/pointer bytes into them, see CONTRACT.md) |
| conformance with the original client | PARTIAL (run once, see below): same autosave, same human actions (skip all units, End Turn) in the game (Astra, task 9) and in the host; at turn 1 the human's units, all four city-states (cities and three warriors each) and Austria's warrior and pathfinder are identical plot for plot; the one difference is Austria's settler: the host founded the city at (26,14), the game moved it to (25,13) without founding (owned plots 35 vs 28). `DoGameStarted` after load (what the exe does) did not change it. Not explained yet |

## Negative cases (all FAIL/USAGE/CRASH/TIMEOUT as required, never PASS)

missing save -> USAGE (exit 3, no stage); empty save, 1 KB random, autosave cut to 50 % / minus 1000 bytes / 20
bytes -> stage load `fail`, exit 2, no assert; `--inject assert|unsupported` -> stage init `fail`, exit 2;
`--inject dllassert` (a real ASSERT inside the DLL) -> recorded `assert: Could not find resource hash ...`, the DLL
traps, exit 0xC000001D, verdict CRASH; `--inject crash` -> CRASH; `--inject hang` -> TIMEOUT, process tree killed;
`--inject stuckturn` -> stage turn `fail` ("turn did not complete") at the frame bound, exit 2. The injections test
the runner and the host's stage logic; only `dllassert` goes through the engine's own code.

## Engine coverage (`python host/gen_stubs.py --report`)

engine 255 methods: 33 implemented, 25 noop, 197 unsupported; ui 148: 28 implemented, 13 noop, 107 unsupported;
script 11: 11 implemented. Reaching an unsupported method fails the run. No-ops and their reasons:
`host/engine_policy.txt`. Not driven at all: diplomacy screens, popups and notifications (recorded, never
answered), autosave, mod Lua (GameEvents without listeners), trade/visual layers.

## Conformance run (task 9)

Game: load `AutoSave_Initial_0000 BC-4000` (the 15:23 file, sha256 `664f4120…`; the game rotated it to
`auto\prev0ldAutoSave_Initial_0000 BC-4000.Civ5Save` when it loaded it), skip the three units, End Turn, save as
`host_conformance_turn1.Civ5Save` (234,693 bytes, sha256 `58129727b6e9…`). Host: `python stand/run.py --scenario
load --save <prev autosave> --turns 1 --command none` (2 agreeing runs) and `--scenario load --save
host_conformance_turn1.Civ5Save`; `python stand/snapdiff.py <host turn-1 snap_final> <loaded save snap_final>` ->
first difference `map.owned: 35 != 28`. The game's `net_message_debug.log` and the host's `net:` lines show the same
turn sequence (human, Austria, five city-states, barbarians, "Game Turn 1"); the only divergent line is Austria's
warrior getting AI_HOMEMOVE in the host (a city to garrison) vs NO_MISSIONAI in the game. Next step for this: AI
logging on both sides (`AILogging = 1` in the game's config.ini needs the user's ok) and the exe's other post-load
calls (`InitScoreCalculation`, `InitTacticalAnalysisMap`, `UpdateLayout`).

## Independent review (read-only, after integration)

14 findings; fixed in 2b802dc: Lua errors were swallowed (now any Lua error fails the stage), the turn stage did not
check that the AI played (now every living AI must have been turn-active), `validate` accepted a duel with one
major, the `rng.jon` field was meaningless (replaced by per-block hashes of the DLL's own serialization), the
activation loop ran outside any stage, fault injection never exercised the real dialog redirect (`dllassert`
added, and init fails if no import slot was patched), `--command move --turns 0` was silently ignored, a failed
player-option hash lookup was silent, the stand accepted any snapshot name, the host's turn bound exceeded the
runner's timeout, contract drift (`--db/--text` required, snapshot names, mods list). Left as known: `ICv*` wrapper
objects are never released (bounded per run); the DLL opens a named mutex "TurnByTurn" every frame.

## VP serialization findings (to report upstream)

Found while hashing the serialized state across processes: `CvGameTrade::Serialize` writes `m_routesPerPlayer`
(`vector<vector<int>>`) through the raw-bytes path, so heap pointers land in every save; `CvNotifications::
Notification::Clear` never sets `m_iExtraGameData` and `m_ePlayerID`, which are serialized; two bytes in `CvTeam`'s
`m_abForcePeace`/`m_abWonLatestWar` region differ between identical runs. These observations invalidate aggregate byte-level
comparison; they do not prove every excluded field harmless. See the current v2 coverage above.

## Save loading (Agent A)

Root cause of the earlier "bitfield size mismatch": the game data is a zlib stream cut into `[u32 len][<=65536
bytes]` chunks after a `u32 2`; the old probe inflated the chunk lengths as data. Layout and checks:
`host/save_format.md`. All four saves load with every block ending exactly where the next begins.
