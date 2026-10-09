# Draft PR: initialize and rebuild serialized tile-yield trait caches

Target: Community-Patch-DLL Release-5.4.6 (`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`).
Patch: `host/vp_trait_yield_flags.patch`. Local draft; no upstream PR submitted.

Reset leaves the culture-bomb, earned-tile and purchased-tile yield flags unwritten;
trait aggregation only assigns true when a positive yield exists. The legacy Austria
fixture contains a noncanonical byte 116 for its first cached flag. Initialize all three
flags to false, retain their one-byte wire positions, and read them through unsigned-byte
conversion. After Read, derive them from the saved terrain yield arrays and the general
earn/purchase arrays, using the same positive-yield condition as normal aggregation.

The source yields, layout and serializer order are unchanged. Saved stale cache values
are intentionally replaced with values derived from their saved inputs. The three getters
have no gameplay callers in this tag; no balance formula or AI algorithm changes.
V2 consolidates the three V1 reset assignments here, so they are not duplicated in
`vp_state_init.patch`. Apply each patch once with ordinary `git apply`.

Historical verification: R2 AMD64 native regression covers noncanonical bytes, exact
consumption, empty/zero/negative/positive arrays and a positive last cell. AMD64 engine
import/gameplay and unchanged semantic pins are recorded in `stand/evidence/r2-x64-play.json`.

V2 real-engine verification selects Spain from
the pinned database: `LEADER_ISABELLA` has `TRAIT_SEVEN_CITIES`, which grants gold 10 and
faith 4 for culture-bomb terrain entries and the general earned/purchased-tile arrays.
The probe saves actual player state with contradictory cache bytes and reloads it through
the candidate DLL in a fresh matching game. Rome supplies the zero-yield reverse control.
The source-layout test host is separate from the install candidate; it adds no DLL hooks.
Shared-patch x86/x64 apply-checks pass; there is no new V2 x64 engine run.

V2 x86: three independent Spain save/load pairs and three Rome pairs (12 fresh processes)
pass. Spain's three serialized flags are forced to zero and restored to `[1,1,1]` on Read.
Rome's bytes are forced to `[116,255,2]` and restored to `[0,0,0]`. In each case only the
three cache bytes are poisoned; the saved yield arrays survive byte-for-byte and resaved
flags are canonical. These are actual DLL player Read/Write calls in fresh matching games,
not a standalone reimplementation of the repair or a new whole-game save-format claim.

V2 verified profile (2026-10-09): I386/x86, LLVM19 Release, 43 civilizations.
Candidate SHA256 `07c7374c43cc7d81d8651190901b290d730f87f54671c577c5173424e29a7fde`. All eight scenarios passed three batch and three Rust
processes each (48), plus 14 full/final diagnostic processes. All nine unchanged semantic
PATHS and pinned journals pass; map/support/player raw hashes repeat across each triple,
without the stock-map exception. The unchanged historical `stand.test_real` also passes
on its original SHA-pinned stock/plot-init/P15 profiles (62 processes).
The candidate has no P15 instrumentation; its Austria required projection passes separately.
Evidence: `stand/evidence/v2-state-fixes.json`; exact input hashes: `stand/evidence/v2-inputs.zip`.
No V2 x64 rebuild or original game-client run; shared x64 patch composition apply-check PASS.
