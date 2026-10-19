# CL19

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 19 October 2026, branch codex/CL19 from 5effd97.** The final bundle is
`E:\civ5-cl19-20261019\host-out\cl19`: civ5core64 `802c7421`. civ5host64 `aad40cd3`, CvGameCore_Expansion2 `5acc5e02`,
r1_lua `6811db72`, r1_sqlite and zlib1 are CL18's, by hash. No VP patch, no gamecore relink, host.cpp unchanged.

- **One resume table** (host/CONTRACT.md top), CL18's interim rows re-stated against C5p (exe not opened here):
  32 rows **BINARY 14 / CORRECTED 12 / INTERIM 6**; the 37-bit dirty table 28 BINARY / 9 CORRECTED. Corrected: the
  flush order 31,18,21,22,19,8,11,13,24,32,33,34,35,36 (not first-set order); ScoreDirty inside setDirty for true and
  false; CityInfo immediate, suppressing CityScreen; turn-change drop; InterfaceModeChanged only on a change (second
  queue); UI.SelectUnit posts no UnitSelectionChanged and forwards to CvGame::selectUnit; updateCityScreen → bit 21
  at the next flush; makeInterfaceDirty's 16 bits; setCanEndTurn → EndTurnDirty; bits 22/24/32 have events
  (InfoPane, CityHexHighlight, EventPoliciesDirty); popup type 16 Data4 = iFlags, Data5 = 0, Priority 10000.
  INTERIM: drain point, cross-queue order, non-UI-thread setDirty, TURN_STEP name, SpecificCityInfoDirty field 3,
  Choice1..3, IsProcessingMessages, the Q7 staging.
- **Stream fixes (7, opt-in `civ5core_ui_enable_c5p_stream`)**: the adapter publishes makeInterfaceDirty's bits,
  setInterfaceMode's change event and dirties, ClearSelectionList's UnitSelectionCleared/dirties/counter, the selectUnit
  forwarding records, updateCityScreen's bits; new `civ5core_ui_flush_dirty` (the exe flush on the live set);
  `civ5core_ui_cycle_frame` gains the C5P-SELECT-02 gates and UpdateTestEndTurn. Without the opt-in, CL18's stream.
- **T129 path: 0 refusals** (CL18: 1). Admitted in the returned choice: `Player.GetUnitByID`, `UI.GetSelectedUnitID`,
  the ribbon's 14 Unit and 3 Plot getters (UnitPanel.lua:415-487) and `Player.IsObserver` (TopPanel's
  AIProcessingStartedForPlayer listener). UnitFlagManager/CityBannerManager are not loaded by the probe: NOT RUN.
- **Probe `state19-06`** (final core) and **repeat `state19-07`** (packaged bundle): **equal**. Library, the CityView close
  (`civ5core_ui_set_city_screen(0)`), resume, **fortify 3/3** (End Turn → 1002, CycleLeft → 1758, → 1003), **End
  Turn → T130 YES**, TopPanel `Turn: 129` YES; every raw pair 0 bytes; one command per action.
- **Unchanged client** `cl19-m3-01` (exe `a038157a`): 2/2 answers, the notification, the Library, T129 idle, then
  BLOCKED at UnitPanel CycleLeft, as CL18 (it does not enable the stream or deliver rows). Client work for C5n/C5o.
- **Regressions:** **49 PASS / 0 FAIL / 111 NOT RUN** on the final bundle (one native slot; batches cl19-batch-1 02:33–04:21 and cl19-batch-2 04:21–05:03 local, each within 110 minutes; queue started 2 h 49 min before the deadline). CL18's 110 unrun rows first: 49 PASS, 0 FAIL, 61 NOT RUN (budget; cl2 missing inputs); CL18's 50 PASS rows: 50 NOT RUN (budget).
- **Gates.** Memory: 1388 gate records, 21 waits (20 cl3-open-core, 1 cl3-load-caller-dlls during regressions, each retried after 60 s), minimum free commit 1198 MB (in-process gate, minimum 1024). Disk: 2509 records, 0 waits, minimum E 382.4 GB, C 109.1 GB. E: use 30 GB (intermediate probe snapshots hashed and deleted). Nothing was killed by me (the harness stopped the first probe, state19-01, at its 10-minute background limit); Docker untouched; nothing written to C: (besides the worktree) or D:.

[Evidence](../stand/evidence/cl19-resume-stream.json) · [contract](CONTRACT.md) · [README](core/README.md#cl19)

# C5p

**DONE (analyst; 6 rows UNKNOWN with static boundaries) — ANALYST 14a (Claude Code, Opus 5.5), client track, area
turn/event flow, 18 October 2026.** No code in client/src or host/**; contracts, vectors and handoff only.

- **Source.** CivilizationV_DX11.exe sha256 `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`
  (read-only). Ghidra 11.0.3 headless: the earlier C6h project was copied into
  `E:/civ5-c5p-20261018/analysis/c5p` and fully auto-analysed there (317 s, -Xmx3G, -max-cpu 2); 13 script batches
  afterwards (string/pointer/type scans, callers, decompilation). Every JVM start passed a memory/disk gate
  (free commit ≥ 6144 MB, free physical ≥ 7200 MB, C: ≥ 30 GB, E: ≥ 100 GB; 1 start refused and retried). No
  downloads. Game not launched, nothing patched, no CEG/DRM path followed (0 protected stubs hit). E: use 236 MB.
- **Method.** Lua event name strings → the event-type registrar (type id → name) → the shared queued-event template
  (same size/type as each Lua Call route) → native post sites → the exe's UI vtable (ICvDLLUserInterface.h order
  minus QueryInterface/Destroy; ICvUserInterface2 adapter with AddPopup overload at 150 and
  PublishRemotePlayerTurnStart at 151) and the ICvEngineUtility vtable (slots 158, 205) → control flow in words.
- **Established (BINARY 26).** Turn start/end/remote and PlayerTurnStatus producers; EndTurnBlockingChanged(prev,new)
  without dedupe; UpdateEndTurn = PublishEndTurnDirty → SerialEventEndTurnDirty; complete 37-bit dirty table with
  flush order, coalescing, cancel, Score-in-setDirty, synchronous CityInfo that suppresses CityScreen, turn-change
  drop; auto unit cycle (gates, counter, CvGame::UpdateSelectionList/UpdateTestEndTurn); selectUnit forwarding;
  VisuallyDeselectUnit/ClearSelectionList/setInterfaceMode/UnitShouldDimFlag events; load
  GameplaySetActivePlayer(active,−1) before SetupGraphical (CL16 interim confirmed); PublishActivePlayer(new,old);
  updateCityScreen = dirty bits only (CL17 timing corrected); popup tables for both AddPopup overloads
  (Data4 = iFlags, Data5 = 0, Priority = 10000; CL17 corrected); RemoveNotification (C5m Q6 confirmed); FIFO queue.
- **UNKNOWN (6).** Queue drain point and cross-queue order; non-UI-thread setDirty merge; load order against
  SequenceGameInitComplete/LoadScreenClose (virtual dispatch); TURN_STEP name; SpecificCityInfoDirty field 3;
  popup Choice1..3 content.
- **Deliverables.** `client/spec/c5p-event-producers.md/.json` (31 KB / 44 KB), `c5p-open-questions.md`,
  C5-DIRTY-05/06, C5-SELECT-07/08, m3 Q05/Q06/Q08 closure, m2 GameplaySetActivePlayer row,
  `contract_vectors.py --suite c5p` (32 rows, 32 vectors; self-test rejects 5 corrupted documents). All 13 existing
  suites still PASS unchanged (c2 1840, 3d 303, sv 1068, m4 191, c5c 200, c4l 222, c6h 141, c5e 112, c4o 347,
  c7c 277, c4q 152, c4s 141, c6i 185 vectors) and the c2 self-test passes.
- **Clean-room.** Git files carry behaviour, vtable slot indices and event type ids only; no exe addresses,
  decompiled code or game files (the suite rejects address-like strings).

---

# C6j

**PARTIAL — ANALYST 14a (Claude Code, Opus 5.5), 18 October 2026. Static analysis only; the game, engine,
client and Astra were not run.** Exe 5676bbd7…, T128 save 613bc25e…, compiled library 86faac1e…. Private
Ghidra 11.0.3 project, decompiles and logs stay under host/work/analysis (E:\civ5-c6j-20261018); C6h's
REA decompiles and C6i's Ghidra exports (same exe hash) were reused there as notes.

- **Height (C6-WORLD-09): stages settled 6/11; plots with a derived Z 0/7.** Settled: seed (save offset 8387,
  mapRandomSeed 386486090 → terrain-thread `srand`, via GameContext slot 7 → PreGame slot 70), library winner
  (compiled fxsb v20), run-length decode (283/299 height channels equal the flipped loose DDS; 16 wonder pieces
  differ), SSE accumulation, x87 truncating store (uncovered sample 15423) and 16×16-block raster read.
  **Boundary:** the height-blend dispatcher's first stage — piece choice, placement, rotation, order — is a
  protected stub; analysis stopped there. Plot classes, coast polylines and tile masks are located only. Water:
  the stored formula `f32(f32(P·sz)·255)` is settled; P and its consumer are not.
- **Basis (C6-WORLD-10): rows settled 2/6.** Mode = IsWrapX ? 1 : 0 (owner 0; translation −1,−2,3 confirmed from
  the exe) and the exe-native XY/index tail. Matrix bits come from d3dx9_42.dll imports (external boundary);
  (0,0)/(1,0)/(0,1), edge cases and strategic calibration stay UNKNOWN.
- **Camera:** unchanged (C6h's protected getters).
- **Deliverables:** client/spec/c6j-height.md/.json, contract-vectors/c6j-worldz.json, suite `c6j`
  (49 vectors, 15 rules; all 14 suites PASS), C6-WORLD-09/10 rows and c6h-unresolved.md updated in place,
  c6h-world-basis.json `c6j_continuation`, c6j-open-questions.md (Q1–Q8).
- **To close Z:** one owner-present `GridToWorld` sweep over all 19,588 plots, repeated after a second load;
  z → raw16 is exact (C6-WORLDZ-15).

---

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

