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

