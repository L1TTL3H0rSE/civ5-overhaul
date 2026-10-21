# C5w — open questions (client memory)

Implementer 14a (Claude Code, Opus 5.5), branch codex/C5w, 20–21 October 2026. Measurements: the client's own journal
`client/out/c5w-memory.jsonl` (src/c5w_memory.cpp), kept per run under E:\civ5-c5w-20261020\kept\<run>; compact evidence in
stand/evidence/c5w-memory.json (runs b02 = before, b04/b05 = intermediate, b07 = after).

## Q1 — what grew (answered by measurement)

- **The engine is not the leak.** Per-module allocation attribution (CIV5_C5W_ALLOC_ATTRIBUTION=1, run b05) splits the
  shared MSVCR90 heap: after the T128 load client.exe 1577 MB, r1_lua 202, CvGameCore 187, MSVCP90 27, r1_sqlite 9,
  civ5core64 ≈ 0; by T130 client.exe 3351 MB, CvGameCore 256 MB (+69), civ5core64 ≈ 0.
- **Growing client articles (before):** the engine drain streams copied into `effects` (civ5core_drain_events +386 MB in
  the single T130 AI turn, run b04), the call ledger `LuaHost::calls` (609 MB / 179 472 records after the load; every
  provider call and callback with typed arguments; +117 MB per AI turn), the CL4 callback rows (+41 MB per AI turn).
- **Static but large (before):** 9 FPK files read whole into memory (472 MB), each UI node's deep copy of its XML subtree
  (tree 488 MB, of it XML 318 MB), decoded textures 207 MB, Lua 150–340 MB (collected normally).
- **Heap high-water (before):** the MSVCR90 NT/LFH heap kept 1.2–2.9 GB committed but free (per-frame report/tree
  serializations); HeapCompact did not return it. With the Segment Heap the gap is 0.2–0.5 GB.

## Q2 — the M2 load ledger (decision for the lead)

The M2 gate evidence (m2-calls.json, the init boundary's callback counts) reads the full call ledger of the load, so the
ledger is compacted only from the first M3 decision on; the load still holds ~609 MB of call records until then. The full
records are also on disk (m2-execution.jsonl). Lead decision: may the M2 gate read the disk journal instead?

## Q3 — histories still in memory (open, C5x)

After the fixes the turn boundary still grows by ~168 MB allocated per turn (b07, T130→T137): `effects` +46 MB/turn
(cl4_inputs, c5n_resume_rows, cl5_commands, c5j_choice_responses — cl5_commands' size is the strategic world's snapshot key,
c5n_resume_rows is copied into each idle dry run of the report), the compacted call ledger +22 (residual records and the
whole failed/open ones), the report +17 (per-step checkpoints), retired UI nodes +8, decoded textures +6, the rest ~69
(not attributed in b07; CvGameCore grew 69 MB over T128→T130 in b05). Each needs a reader audit before spilling.

## Q4 — in-turn peaks (open, C5x)

The drain streams are spilled at driver boundaries (turn start, between M3 decisions); one AI turn adds ~460 MB before
the next boundary, so the samples peak at 7.32 GB inside T133/T134 (b07) although the turn marks stay at 4.4–6.1 GB. The
end-of-run diagnostics dump (m2-effects.json, m2-calls.json as single strings) peaks at 7.59 GB. Spilling at every frame
and streaming the dumps would cut both.

## Q5 — report snapshots (open)

R129/H130 embed the full world snapshot (124 MB each as J) because c5g_compare reads `checkpoints[*].snapshot`; moving
them to disk needs the compare tool to read `snapshot_path`.

## CL requests

None (0): the engine's own allocations stay flat between turns (civ5core64 ≈ 0; CvGameCore +69 MB over T128→T130).
