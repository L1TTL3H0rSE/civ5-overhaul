# Draft PR: canonicalize unused serialized team flags

Target: Community-Patch-DLL Release-5.4.6 (`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`).
Patch: `host/vp_team_flags.patch`. Local draft; no upstream PR submitted.

CvTeam owns 80-entry Firaxis bool arrays, but reset initializes only the 64 supported
team/player IDs. The legacy visitor writes all 80 bytes. The preserved Austria fixture
contains byte 55 at inflated offset 1605208, `m_abHasMet[64]`; this is unused capacity.

Preserve the 80-byte wire width at all 13 serialization sites for 11 flag arrays. Active
entries 0..63 keep the existing boolean serialization. Consume unused entries as bytes
on load and clear them; emit zero on save without reading uninitialized bool objects.
No active diplomacy, balance or AI rule changes. Apply once with ordinary `git apply`.

Historical verification: R2 AMD64 engine import/gameplay and unchanged x86 semantic pins
passed (`stand/evidence/r2-x64-play.json`). Native AMD64 `host/check_r2_import.py` also
checks active indices 0/63, all 16 noncanonical padding bytes, exact consumption, canonical
output and the AMD64 reader's rejection of a noncanonical active flag. The patch preserves
the existing x86 reader behavior for active bools; it does not add an x86 validation rule.

V2 additionally verifies three fresh x86 Austria loads through the real candidate DLL.
At every load, reserialization of all 64 teams yields canonical `m_abHasMet[64..79]`.
Team 0's active 64 bytes equal the original fixture; its original nonzero 16-byte tail
becomes zero. The probe locates the member from matching VP source layouts and actual
Write calls, with no hard-coded process-memory offsets. Execution, nine semantic PATHS,
raw-map repeatability and required original-client projection pass for all three runs.

V2 verified profile (2026-10-09): I386/x86, LLVM19 Release, 43 civilizations.
Candidate SHA256 `07c7374c43cc7d81d8651190901b290d730f87f54671c577c5173424e29a7fde`. All eight scenarios passed three batch and three Rust
processes each (48), plus 14 full/final diagnostic processes. All nine unchanged semantic
PATHS and pinned journals pass; map/support/player raw hashes repeat across each triple,
without the stock-map exception. The unchanged historical `stand.test_real` also passes
on its original SHA-pinned stock/plot-init/P15 profiles (62 processes).
The candidate has no P15 instrumentation; its Austria required projection passes separately.
Evidence: `stand/evidence/v2-state-fixes.json`; exact input hashes: `stand/evidence/v2-inputs.zip`.
No V2 x64 rebuild or original game-client run; shared x64 patch composition apply-check PASS.
