# Bound retained PLAY histories between user actions

Status: `done`. The qualified client completed the observed T128–T130 game and fresh 3D reload within the process cap.

## Goal and scope

Diagnose and fix the observed T129 in-game allocation failure without changing gameplay, original Lua, diagnostics, process limits or native inputs. Work only in this isolated successor of c3a7b24758f0e06db7db2fecc55d23b8d1745cee. Frozen combined17 and all accepted reload/qualification evidence remain unchanged. Root owns the separate M provider fix. Reserved memory files: client/src/m4_input.cpp and client/src/c5w_memory.cpp/.h; report shared dependencies before edits.

## Initial evidence

Fresh original-menu C5z evidence: E:/civ5-overnight-20261120/final17-live-prep/c5z-full-01. Runtime: candidate17 game-20261122-223352/client/out. Right-click1002 and F Fortify, plus1758 Fortify, received accepted native replies on T129. The next ready-unit refresh failed with settle_error `bad allocation`, clientexit1, no normal exit/manual save. WindowsJob reported no stop, all owned children gone, peak process exactly8GiB and at least19.5GB system commit headroom. Startup compaction lowered private memory4167 to1615MiB; turn1282459MiB and turn1294289MiB precede later growth to the cap. This does not invalidate the separately accepted freshT130 reload.

PLAY deliberately disables startCoreTrace. After this crash, m2-calls.json is an earlier startup capture, not a final live tail; no m2-execution.jsonl exists. Preserve that evidence gap. CIV5_PLAY_STATE=1 adds polling reads; normal play also pumps callbacks and world updates. Distinguish both paths before assigning cause.

## Steps

1. Bind resource samples, memory marks, retained native/event journals and exact source; identify retained growth and hot producers without another native run.
2. Remove the measured observation amplification: cache one exact legal envelope for the current observation state and share it with both observers. Preserve all real inputs, fresh dispatch predicates and diagnostics. Do not change event drains, compaction or logging cadence.
3. Run focused meaningful checks for the changed lifetime/archival behavior, inspect connected readers and obtain independent code review. No game retry before a fresh candidate is selected by root.

## Completion and next step

The specific amplified caller is playState, gated by CIV5_PLAY_STATE: it enumerates civ5core_legal_commands twice per0.5s, directly and through c5zWorldSeen. The enumeration scans research/policy/city production/training and unit mission predicates, which execute and retain real GameEvents.TestAll records. The retained139.6MB event spill contains732691rows including714020GameEvents; native calls.jsonl independently counts3204039script.CallTestAll calls. The last event spill precedes approximately10minutes of further observation. A final allocation stack and full live call tail were not retained, so this does not account for every byte or prove a separate ordinary-play leak.

Implemented: one observation-only envelope per M4Input/core handle; version includes current turn/player/head position/mode, input/settle generation, window phase, private generation, pending kind, reply and command/choice/continuation counters, modifiers and focus. Every settle and failed refresh invalidates it. Coordinates and visible units are recomputed; dispatch retains actual fresh predicates. The no-CIV5_PLAY_STATE path creates no observation reads. No drain/log/compaction changes.

Independent static review passes with no findings, bound to all five changed code files: E:/civ5-overnight-20261120/play-memory-checkpoint-nov22/independent-static-review.json, SHA4da81c4877f948d2e1d9f2a61914ac43ba92e6b25e3e38e5505166a251f35287. git diff --check passes. The focused10000-poll/cache-invalidation/failure test is integrated into existing m4SelfTest; compilation and execution await root's next combined candidate because pathpreview owns the heavy slot. No compiler/native/game process was launched by this fix owner.

The combined candidate `bd59c26` passed the full selftest with this cache. Both original-menu 3D processes in `successor-live/canonical19-02` exited normally. Peak process commit was 7,425,974,272 bytes. The interactive run in `successor-live/human-t128-19-01` also passed T129 and saved on T130. These runs establish that the observed player route fits the 8 GiB limit. They do not measure a speedup for ordinary play. See the [playthrough and evidence](2026-11-17-overnight-playable-x64.md).
