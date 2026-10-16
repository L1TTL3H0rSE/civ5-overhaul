# C4s — provenance and execution limits

ANALYST under 14a; implementers receive client/spec only. Start branch
`codex/C4s`, clean at main HEAD
`c709e5d02c5d37d6c786fe12ce70f730a5092c9b`. All commits are local to that
branch. Required HANDOFF/REPORT summaries and the requested pipeline status
are documentation exceptions to the spec-only delivery. No implementation
or concurrent CL9 engine/host work was changed.

## Evidence classes

CORPUS means the installed owner's selected XML/Lua declarations/calls.
DATA means freshly measured identities, DDS/index header facts or explicitly
identified retained receipts. BINARY means a named bounded UI area of the
copied executable, checked against instructions/control flow. UNKNOWN means
the specific later observation in [the ledger](c4s-unresolved.md); it has no
passing vector. SDK enum names support interpretation of the sampler-state
fields; they do not prove effective GPU state by themselves.

Every rule in [the family index](c4s-families.json) retains its evidence class
and area/source reference. The executable is 16,982,584 bytes, SHA256
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
The complete source/file and texture-payload identities used by the public
contract are in [c4s-data.json](c4s-data.json). Four linked shader blob identities
and the read-only launcher/SDK identities
are recorded there as well. No executable/decompiled code,
instruction listing, executable address or binary structure layout is delivered.

## Corpus and data before static analysis

Read C4r open questions, C4q contract/handoff, C4p open questions, C4o
contract/handoff/unresolved, C7c contract/tail, C2 scroll/text/texture/raster
rules, C4j VFS rules/winners, retained C4p M2 evidence and REPORT C4p/C5d.
The mandate decisions and full brief boundaries supplied by the user were
applied. C4r's final result, not its earlier baseline table, governs row103.

Selected XML candidates follow the existing C4j mount/import order and M2
context manifest. Commented declarations are excluded from the 74-control
inventory. Source line numbers normalize CRCRLF/CRLF/CR to LF, preserving
the preexisting source-reference convention. The screen-HUD subset is the
existing M2 control inventory: 18 declarations, including templates/hidden
controls. This is not a native creation/visibility trace.

Read 147 installed/mod FPK tables, yielding 18 matching packed payloads
(nine base/index candidate pairs), zero loose matches for these requested
names and zero scan errors. Only headers/hashes/dimensions are published.
Logical tiled dimensions follow the already documented tile-edge/index
format; packed atlas dimensions are not control dimensions. Cross-container
selection and independent companion lookup remain explicit limitations.

The CL6 read-only input copies were hashed: modded.db 7,582,720 bytes,
`91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`;
localization.db 53,306,368 bytes,
`38fcd7bbb2d78e9e031ef3e1458a283eca5a6d116c01ebe4b4b6ab3a0d0e466b`.
The Colors read used SQLite read-only/immutable URI mode. No DB or save was
modified and no core/game was loaded to obtain progress values.

## Static areas

| Area | Qualified observations | Deliberate boundary |
|---|---|---|
| UI-C4S-TEXTUREBAR | Constructor, XML readers, initialization, both percent branches and four draw variants; default Right, crop origin/extent, independent second-piece state | Finite ordinary initialized controls; no target execution |
| UI-C4S-IMAGE | Embedded image defaults, source normalization and image submission values | No claim that RGBA/UV constants alone establish final shader/blend behavior |
| UI-C4S-MUTATION | Direct common Size/Offset, reanchor/bounds dispatch and TextureBar inheritance | No percent replay found on this path; no generalized reconstruction/animation claim |
| UI-C4S-STATE | Bar constructor/XML/initialization/percent, TextureBar/Bar no-op Color dispatch | Native classes remain distinct; Bar constructor checked from complete instructions when project export could not resolve its function |
| UI-C4S-RENDER | Base XML color dispatch and image material sampler/resource request | Truncated or misleading decompiler output was checked against complete instruction branches |
| UI-C4S-PIPELINE | Native sampler registry/request mapping, MenuShader selection, tile-indexed point/wrap lookup, clipped smooth mapping, shader tint/opacity, Box color output and normal screen-pass blend | Actual owner resources/dispatch and GPU output precision remain open |
| UI-C4S-METER | Fresh constructor, XML, initialization and draw-order checks | Reconfirms C4c defaults/half geometry; complete radial shader and resize remain open |

Inherited UI-C4A/UI-C4C/UI-C4Q facts are cited through their existing public
rules. Fresh Ghidra checks use the same executable digest; this does not turn
prior runtime/visual gaps into successful observations.

## Tools and gates

**Ghidra 11.0.3: 21 completed headless invocations, MAXMEM=3G.** A copied
existing project was used with no automatic reanalysis. There were 78
successful per-function export records, seven unresolved export requests, one
decompilation timeout, and three bounded inspection batches. Counts describe
tool work, not independently proven behaviors. LLVM 19.1.7 instruction
readback checked branch coverage and constructor tails where function metadata
or decompilation was incomplete. Prior project names/signatures and candidate
labels were treated as hints, never sufficient evidence on their own. Eight
embedded shader containers were disassembled statically with the installed
Microsoft D3DDisassemble function; no shader was executed. Four identities
support the public TextureBar/Bar rules. Candidate radial variants did not
qualify the complete Meter transform/coverage path. The ordinary screen UI
pass and its split arrangement were traced through pass descriptors to the
blend-state registry and API binding, not inferred from API defaults.

**REA: zero opened targets and zero native-analysis queries.** A read-only
session-status query found REA 6.4.0 with Ghidra12.1.4 and a wrapper using a
4G heap and a temporary directory on C: outside the task analysis junction.
The provider was therefore not started for analysis. No registration or
wrapper setting was changed. get_evidence_bundle returned zero records and
was saved before close_binary returned successfully. No dynamic REA tool
was used. REA is not counted as independent confirmation of Ghidra11 results.

The task analysis directory was verified as a junction to the owner's E:
analysis location. Project copy, logs, scripts and raw evidence stayed there.
E: free >=100 GiB and C: free >=30 GiB were checked before the project copy
and each headless batch. Free commit used the required Win32 memory-counter
formula before each Ghidra batch and the contemplated REA open (which was
not performed). Across 23 recorded gates, minima were **20,924.59 MiB free
commit, 113.14 GiB C: free and 482.13 GiB E: free**. **Gate waits: 0; elapsed
gate-wait time: 0 seconds.** No below-threshold gate occurred, so no 60-second
wait was needed. No monitor process was started or left running.

No downloads/npm, game/engine execution, CEG work, binary patching, target
memory reads, installed asset/mod/save/launcher mutations, fixture/pin/reference
changes, pushes or merges. The other civ5 checkout was read-only apart from
the specifically requested pipeline status; its .env was not read.

## Verification and limits

New suite: **3 computational families, 34 rules, 30 resolved rule groups,
4 UNKNOWN groups, 141 vectors**. Each resolved rule has >=3 vectors; each
family has >=10. All 12 vector suites and all 12 self-tests passed. Validator
tests include missing group coverage, mismatched provenance, private analysis
references, non-finite values and malformed inputs; they validate documents,
not UI execution. All **147 old vector files / 4,853 vectors** remain
byte-identical to the launch snapshot.

Additional self-review checked 17 hand-calculated boundary expectations,
all 74 recorded source lines and exact BuildMeter XML spelling, plus new-file
size/address scans and git whitespace checks. The spelling check caught and
corrected two draft transcription errors (DDS suffix and color delimiter).
The final combined Ponytail/scope review kept the validator change additive
and isolated to c4s; no renderer or unnecessary abstraction was introduced.
This is self-review, not an independent agent/native review.

The deliverable is **PARTIAL for exact raster acceptance**: TextureBar is
FOUND at control/submission and bounded shader/blend level; two of three
progress classes have bounded rectangular submission contracts, all three
have reviewed defaults, and no
new exact-pixel certification is claimed. M2 remains the retained C4r
116/125 receipt. See [handoff](c4s-handoff.md) for each affected row.
