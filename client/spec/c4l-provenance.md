# C4l provenance and validation

**ANALYST under 14a, branch `codex/C4l`. Implementers receive `client/spec` only.**
The launch base is `48ce06e329118a81682417c6c0c8a62407f0095b`.
The authoritative population is C4i's final fixed 125-context ledger, of
which 32 contexts were incomplete. Its exact selected rows and ledger hash
are in [c4l-context-outcomes.json](c4l-context-outcomes.json). C4l has not
executed those contexts or replaced that historical ledger.

## Inputs and evidence classes

| Input | Identity and use |
|---|---|
| Installed DX11 executable / isolated analysis copy | SHA256 `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`, 16,982,584 bytes; static UI/session/VFS areas only |
| Installed Lua DLL / isolated analysis copy | SHA256 `f58ceffeb317e42b7691d823b0db4da63da0b988d2b381ccec9c3c18a58c0e35`, 151,040 bytes; integer conversion branch, not DLL execution |
| Gameplay-loaded `modded.db` | SHA256 `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`, 7,582,720 bytes; read-only font/color, unit-art and landmark DATA |
| Owner ModsDB | SHA256 `2c955b0c34cb65d3fe8c3f16091d935697d4c2df37eec05c6429cb323dd71d44`; original Activated=0; nine flags enabled only in the analysis reader's in-memory backup |
| C4j `vfs-winners.json` | Authority for live source selection, owner-nine-active activation/mount/query profile and existing ordinary include prefix; no available-file-only fallback |
| Installed game and nine mods | 457 direct source identities in [c4l-sources.json](c4l-sources.json), including the 435 inherited corpus sources and additional source/metric/public-core evidence. The include reproduction separately rechecks 1,820 existing import rows and 48 missing declarations. Overlapping checks are not unique-file counts. |
| Public VP/core interfaces and implementation | Hashed `ICvDLLScriptSystem.h`, `CvLuaSupport.cpp`, `CvDllInterfaces.h`, `CvPreGame.cpp` and related recorded source identities; CORPUS-public for the synchronous core bridge and victory-vector lookup |
| C6 families | C6-CAMERA/PICK/HEX/INPUT/UNITS/CITIES plus C6c/C6e provenance. Supplied diagnostic camera and world calibration remain labelled inputs. No native saved-camera observation was added. |

CORPUS means a selected script/XML consumer or descriptor. CORPUS-public
means the identified public core source. DATA means a repeatable read-only
join, query, byte literal or arithmetic derivation. BINARY is restricted to
the named static areas below. UNKNOWN always links to a proposal and has no
passing vector. A schema PASS or a DATA match is not native execution.

## Static areas

The private analysis index retains source artifact identities and tool
receipts. Only behavioral rules, short mathematical formulas and DATA are
published; there are no addresses, disassembly or copied executable-derived
code in the spec. Inherited function labels were treated as hints: the early
include-initializer candidate was unrelated, and the cache-clear routine was
not used as proof of GameEvents context exposure. Final rules use the traced
producer/consumer paths and checked branches.

| Area identifiers | Bounded evidence |
|---|---|
| UI-C4L-TEXT-PARSE; UI-C4L-COLOR-LOOKUP | Case-sensitive token scanner, escaped bracket, skipped unknown/missing icon, color push/pop versus ENDCOLOR palette reset; raw token/color literals also read as DATA |
| UI-C4L-TEXT-LAYOUT; UI-C4L-TEXT-WRAP; UI-C4L-TEXT-TRUNCATE; UI-C4L-TEXT-BREAK-DATA; UI-C4L-TEXT-SET | Bitmap glyph/run construction, immediate and word overflow branches, integer pen updates, atomic truncation, default break-character initialization and literal SetText storage |
| UI-C4L-YIELD-DELIVERY | Request argument positions, signed coordinate payload and native-to-Lua delivery; selected CP listener independently establishes which modes ignore radius |
| UI-C4L-MOUSE-PRODUCER; UI-C4L-MOUSE-STORE; UI-C4L-MOUSE-SV | Service construction, strategic cursor conversion, picker return consumption and store-before-post ordering, including ignored acceptance result |
| UI-C4L-WORLD-GRID; UI-C4L-WORLD-HEX; UI-C4L-WORLD-BASIS; UI-C4L-WORLD-HEIGHT | Grid/cube/inverse orientation, shared world/terrain provider, loaded/no-map branches and binary32 low-word height arithmetic. Loaded numerical matrix/height state is not inferred from constructor candidates. |
| UI-C4L-WORLD-ANCHOR; UI-C4L-STRATEGIC-PREDICATE; UI-C4L-WATER | C6 versus D3DX anchor branches, wrap visits/cull/rounding, renderer-mode predicate, water parameter storage before no-resource early return |
| UI-C4L-GAMEEVENT-FACTORY; UI-C4L-GAMEEVENT-CONTEXT; UI-C4L-GAMEEVENT-METHODS | Lazy namespace index, per-context wrapper/local array, shared weak-value bus, context environment installation and nine registered methods |
| UI-C4L-GAMEEVENT-LIST; UI-C4L-GAMEEVENT-REMOVE | Add/Count and dense-array Remove/RemoveAll; adjacent-duplicate skip is retained explicitly |
| UI-C4L-GAMEEVENT-DISPATCH; UI-C4L-PROTECTED-CALLBACK; UI-C4L-GAMEEVENT-TESTS; UI-C4L-GAMEEVENT-CALL | Thread/environment setup, protected errors, no short-circuit, no-handler nil and per-wrapper Call accumulator reset |
| UI-C4L-GAMEEVENT-ACCUMULATE; UI-C4L-GAMEEVENT-ACCUMULATEINT; UI-C4L-LUA-INTEGER; UI-C4L-GAMEEVENT-ENGINE-BRIDGE | Numeric conversion, float32 stores, installed Lua x87 integer conversion and native handled/output/seed bridge. Fractional rounding and native cross-wrapper order remain UNKNOWN. |
| UI-C4L-REMOTE-WAIT; UI-C4L-SESSION-RESET; UI-C4L-KICKED; UI-C4L-PREGAME | Session wait setter, eligible-member predicate, reset/kicked bounds, inherited PreGame wrapper cross-check against the public shared-vector method |
| UI-C4L-BOXBUTTON-FACTORY; UI-C4L-BOXBUTTON-TYPE; UI-C4L-CONTROL-METATABLE | XML factory/constructor/type link, ButtonControlBase inheritance and inspectable CTypeName; independently matched to MPList and CPK consumers |
| UI-C4L-UNIT-OWNER-ART; UI-C4L-UNIT-ART-DEFAULTS; UI-C4L-UNIT-ART-ROW; UI-C4L-UNIT-PORTRAIT; UI-C4L-UNIT-FLAG | No-era owner branch, constructor defaults, SQL NULL checks and independent portrait/flag override predicates; loaded unit/art rows reproduced as DATA |
| UI-C4L-INCLUDE-REFRESH; UI-C4L-INCLUDE-ENUM; UI-C4L-INCLUDE-IDENTITY; UI-C4L-INCLUDE-INSERT | Two-pass refresh, application member traced to the same newly registered Modding index, exact active-import query, unlink/reappend replacement and ascending bucket/forward-chain enumeration. Application initialization was followed only to establish this UI/VFS member identity. |
| UI-C4L-ART-STATE-INPUT; UI-C4L-ART-LABEL | Separate input-state parser and Lua registry exporter; raw literals, branch checks and independent 141-field DATA correction |

## DATA reproduction

[c4l-data-reproduction.json](c4l-data-reproduction.json) records the final
direct-source check, all **224** icon/font joins with zero missing glyphs,
**244** colors, unit types **0/83**, and the exact **141** corrected StateName
values across **56** Improvements entries. Five other art-registry hashes
remain unchanged. All 36 historical C4-ARTREG vector bodies were compared to
the launch commit; only two changelog supersessions were appended.

[c4l-include-index.json](c4l-include-index.json) records the independently
repeated **SQLite 3.7.17** query and plan, all **1,868** query positions and
existing/missing file checks. The source database is opened read-only and
closed before querying an in-memory backup. The retained analysis-only
reader source was inspected; no game, host, original Lua DLL or engine is
loaded by it. Its reader/source identities are in the artifact. Surviving
query positions settle the two Modding bucket ties; this is separate DATA
reproduction, not a decompiler-only ordering claim.

Arithmetic examples check callback duplicate removal and float accumulation,
two-pass concatenation, declared C6 center/projection, and terrain height
conversion. Vector inputs are explicit synthetic state or hashed owner DATA.
They are expectations for a later behavioral adapter, not captured results.
Canonical JSON hashes use UTF-8, sorted object keys, compact separators,
unescaped Unicode, array order preserved and no trailing newline. Raw file
hashes can change with checkout newline conversion; source binary/DATA hashes
and parsed-payload digests are distinct.

## Tools, gates and validation

**15 Ghidra 11.0.3 headless runs** used an isolated copied project and
`MAXMEM=3G` (`-Xmx3G`), including a separate import of the hash-checked Lua DLL.
Run logs were inspected beyond exit codes: three early candidate exports
were missing (BoxButton constructor and two metatable candidates), and the
unit-row loader's Ghidra11 decompilation failed. REA supplied the constructor
and loader views; actual type/metatable registration paths and assembly
checks replaced the unrelated candidates. These probe failures are retained,
not counted as passed exports. Summed process time was about **141.1 s**,
excluding REA and analyst review. Copied prior UI notes were read only.

**One REA session**, static tools only, used the same EXE hash. Its provider
reported Ghidra **12.1.4**, separate from the required Ghidra11 tool. First
query auto-analysis took roughly four minutes. Important parse/wrap, event,
session, mouse, owner-art, include insertion and label branches were checked
in assembly rather than trusting corrupted/missing decompiler arguments.
The complete evidence bundle was saved and parsed **before close_binary**:
**145 records**, **2,177,967 bytes**, SHA256
`394152abac103f4e0390995abd40de63c997ed379020f5dd3cd2f3a67348390b`.
`close_binary` succeeded. The bundle is analyst-only; its record count does
not count rules or imply complete binary coverage.

There were **21 gate samples**, **zero below-threshold waits**. Minimum
sampled free commit was **10,932.02 MiB**; C: free **90.48 GiB**, D: free
**189.11 GiB**. Every analyzer start met the 8,192 MiB gate; large writes met
the C:/D: 10/60 GiB gate. No files/processes were deleted or killed to pass a
gate. No monitor was started or left running.

| Suite | Families / vectors | Self-test rejection cases | Result |
|---|---:|---:|---|
| default | 67 / 1840 | 68 | PASS schema/references |
| 3d | 8 / 303 | 27 | PASS schema/references |
| sv | 18 / 1068 | 34 | PASS schema/references |
| m4 | 9 / 191 | 28 | PASS schema/references |
| c5c | 7 / 200 | 30 | PASS schema/references |
| c4l | 8 / 222 | 59 | PASS schema/references |

Every resolved new group has at least three vectors and every new
computational family at least ten. All **3,602 inherited vector bodies in
109 documents** are unchanged. The C4l suite is additive and isolated; the
default suite still contains the old, explicitly superseded art expectations.
Private-reference/new-file-size/scope scans and `git diff --check` pass.
Review is an analyst self-review including Ponytail scope/complexity cleanup,
not an independent review. No C5b or CL7 code was changed or accepted here.

## Limits and delivery

Local commits: `65189f8` (contract and initial DATA), `6b8e93c` (families,
222 vectors, validator and explicit addenda), followed by the handoff/report
commit whose final ID is recorded in the external pipeline status.
Work began **12 October 2026, 03:57:17 UTC** and stayed within the five-hour
ceiling. Only the requested final status is written outside this worktree.

No game/client/engine launch, original DLL execution, CEG work, live-process
memory, dynamic REA, download, npm/npx, REA registration, installed game/mod/
save/launcher modification, fixture/pin/reference/vp-src/main mutation,
`.env` read, push or merge. Static working artifacts remain isolated in the
ignored analysis tree. Native resource selection, loaded world basis,
outstanding CL providers, actual graphics mode and owner pixels retain the
[unresolved proposals](c4l-unresolved.md).
