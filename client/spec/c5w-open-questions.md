# C5w — open questions (client memory)

Implementer 14a (Claude Code, Opus 5.5), branch codex/C5w, 20 October 2026. Measurements: the client's own journal
`client/out/c5w-memory.jsonl` (src/c5w_memory.cpp), kept per run under E:\civ5-c5w-20261020\kept\<run>; compact evidence in
stand/evidence/c5w-memory.json.

## Q1 — what grew (answered by measurement)

Per-article numbers are in stand/evidence/c5w-memory.json (`marks`, `alloc_by_module_mb`). In short:

- The engine is not the leak. With per-module allocation attribution (CIV5_C5W_ALLOC_ATTRIBUTION=1, run b05/b06) the
  shared MSVCR90 heap's live bytes after the T128 load are client.exe 1577 MB, r1_lua 202 MB, CvGameCore 187 MB,
  MSVCP90 27 MB, r1_sqlite 9 MB, civ5core64 ≈ 0; from T128 to T130 CvGameCore grows by 69 MB, client.exe by ~1.8 GB.
- Client articles that grew without bound: the engine drain streams kept in `effects` (civ5core_drain_events: +386 MB
  in the single T130 AI turn), the call ledger `LuaHost::calls` (609 MB / 179 472 records after the load, every provider
  call and callback with typed arguments), the CL4 callback rows; the report's R129/H130 full snapshots (124 MB each, kept
  for the c5g gate compare).
- Static but large: whole FPK files read into memory (9 files, 472 MB), each UI node's deep copy of its XML subtree
  (~300 MB), decoded textures (207 MB), Lua heap (~200–340 MB, collected normally).
- Heap high-water: the MSVCR90 heap kept 1.2–2.9 GB committed but free (LFH blocks of the per-frame report/tree
  serializations); HeapCompact does not return them.

## Q2 — the M2 load ledger (no request; decision for the lead)

The M2 gate evidence (m2-calls.json, the init boundary's callback counts) needs the full call ledger of the load, so the
ledger is compacted only from the first M3 decision on. The load therefore still peaks with ~609 MB of call records.
Compacting during the load would change m2-calls.json (gate evidence). Lead decision whether the M2 gate may read the
on-disk journal (m2-execution.jsonl) instead.

## Q3 — dry-run copies of `c5n_resume_rows` in the report (open)

Each idle dry run copies the whole `c5n_resume_rows` history into the report (12 MB per copy at T129, growing per
turn). Left as is (report content); a bounded copy (rows since the previous dry run) would change the report schema.

## CL requests

None: the engine's own allocations stay flat between turns (CvGameCore +69 MB from T128 to T130, civ5core64 ≈ 0).
