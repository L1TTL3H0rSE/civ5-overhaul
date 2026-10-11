# C4e — provenance and scope receipt

**ANALYST under 14a.** Worktree `C:\Dev\_Personal\_Mods\civ5-c4e`,
branch `codex/C4e`, launch/main HEAD
`61ed4d010b535798432af032199eaeed9388b8dc`. Start: 11 October 2026,
05:12:48 UTC. The final pipeline status records completion time and the
three local commit IDs. C4f receives `client/spec` only.

## Evidence order and source identities

Read C4d's main-checkout pipeline status (both frontier lists), C4d evidence,
report/open questions, C4c contract/C4d handoff, related C2/C4 families,
m2-hud-contract and the requested mandate/brief sections first. Inspected
installed Lua/XML/modinfo and read-only data before using static analysis
for remaining executable behavior. No original executable or DLL was loaded
as executable code; no game, own client, host or other engine was launched.

[c4e-source-index.json](c4e-source-index.json) contains **1269 path/size/SHA256
identities**, including the **1249-file corpus** and supporting binaries,
public VP source, launch repository evidence and read-only database inputs.
Its aliases explicitly distinguish installed game, owner mods, user cache,
public VP source, own launch checkout and read-only main evidence. Integer
source IDs in inventory callsites resolve through that file. A source
identity is not a selected winner or proof that a line executed.

| Input | Bytes | SHA256 |
|---|---:|---|
| CivilizationV_DX11.exe | 16982584 | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| CvGameDatabaseWin32Final Release.dll | 579584 | `f95637398ce10012c785b0dc952686db82613f702a8511bbc7ac822896949563` |
| Civ5DebugDatabase.db | 8223744 | `0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c` |
| Civ5CoreDatabase.db | 2304000 | `df9bfb353796c678e6287eb0858420732cebec1f9a991900f2cc9426a31fd01e` |
| Civ5ModsDatabase.db | 1286144 | `2c955b0c34cb65d3fe8c3f16091d935697d4c2df37eec05c6429cb323dd71d44` |
| Retained CL0 Lua.log | 54316 | `a7fe03b15c0a38b9a4a81477249275f5c92e29031c5892a511cc76cb3d4c8446` |
| Main C4d impl-status.md | 248818 | `21002e37d6a235a612e2508257237632c2ef19baf3fb660c27ee21d0302e0279` |
| Launch stand/evidence/c4d-m2.json | 603390 | `710d8669d5b7ff0681c1557eb568721eea76f51d0c6b3bbb6fc866549503abfa` |

Cache databases were copied into the ignored own analysis area after hash
checks and opened through SQLite read-only URIs. Source databases were not
opened for writes, rebuilt, activated or repaired. The installed schemas
and case-variant queries corroborate the static GameInfo filter contract;
Python SQLite is not execution of the original GameInfo DLL wrapper.
Current Enabled/Activated flags remain current-snapshot facts, separate
from the historical owner's nine-mod profile.

Public VP evidence includes CvLuaSupport's framework initialization,
CvDllPreGame, the full inherited CvDllInterfaces declarations, CvEnums and
ICvDLLUtility. The inherited base methods were counted when identifying
UnitCombatClass provider calls; a nearby terrain-info method was not used
as a substitute. The launch host command definitions establish only that
launch ABI, not the unmerged concurrent R12 branch.

## Static areas and analysis qualification

Used installed **Ghidra 11.0.3 PUBLIC**, Java 17 and installed LLVM static
PE inspection. The existing C4c/C2c projects were copied into the own
ignored `host/work/analysis/ui/C4e-native` area. The tool installation and
other worktrees were read-only. All raw outputs, disassembly, target lists,
decompilation, scripts, copied databases/projects and local working notes
remain under own `host/work/analysis/ui/C4e-*`. None is a client input.
No downloads were made.

[c4e-analysis-receipts.json](c4e-analysis-receipts.json) records **31 symbolic
accepted areas**, each with its binary identity, bounded conclusion,
artifact count and private evidence-set fingerprint. No native locations,
layouts, code or decompiler output are published. English rules describe
observable behavior independently; no implementation was copied from
decompilation and no rule contains a pseudocode block.

| New symbolic area(s) | What was followed |
|---|---|
| UI-C4E-CONSTANTS | Complete environment enum registration, exact spellings and numeric values |
| UI-C4E-REPARENT | Checked argument, ordinary detach, virtual target attach, stored order/context |
| UI-C4E-PULLDOWN; UI-C4E-OFFSET | Existing embedded grid handle and logical offset number |
| UI-C4E-WRAP-STACK; UI-C4E-WRAP-TEXT | Distinct Stack and text adapters/storage/rebuild |
| UI-C4E-COLOR; UI-C4E-COLOR-TEXT; UI-C4E-COLOR-BOX | Receiver dispatch, vector/scalar decoding and typed color state |
| UI-C4E-IMAGE-UV; UI-C4E-IMAGE-RESIZE | Source crop, normalization and resource-dependent resize paths |
| UI-C4E-SCROLL-IDS; UI-C4E-BUTTON-CALLBACK | Declared chrome export and explicit nil slot conversion |
| UI-C4E-ALPHA-READ | Base/Anim/AlphaAnim getter chain and applied BranchAlpha |
| UI-C4E-ANIM-CALLBACK; UI-C4E-BRANCH-RESET; UI-C4E-ANIM-STATE; UI-C4E-ANIM-STEP | Retained Lua reference, eligible traversal, explicit state, actual virtual step and Alpha callback arguments |
| UI-C4E-OPTIONS | Nineteen separate current getter bodies and their Lua result types |
| UI-C4E-MOD-PROPERTY; UI-C4E-CLOUD-LIMIT | Registry SQL lookup/result count and constant cloud limit |
| UI-C4E-REMOTE-WAIT; UI-C4E-SLOT-CLAIM; UI-C4E-PLAYER-LIST; UI-C4E-MOUSE-HEX | Session predicate delegation, public PreGame reads/name fallback and stored coordinate pair |
| UI-C4E-RESEARCH | Four-field outgoing call and public core command boundary |
| UI-C4E-GAMEINFO-FILTER | Original database DLL table-filter SQL construction, binding and prepare |
| UI-C4E-VPUI-CONTEXT | Native context construction/environment/paired-load/attach path |
| UI-C4E-OVERLAY-LEGEND; UI-C4E-GRID-WORLD | Mode-driven rows/colors/core-info source and four-number coordinate wrapper |
| UI-C4E-EVENT-ADD | Named GameplaySetActivePlayer factory/method table, Add and Count |

Referenced existing UI-C4C-IMPORT-ORDER and C2/C4 areas retain their earlier
provenance. Reuse is identified explicitly; their evidence is not represented
as a new C4e runtime observation. Static helper labels are analyst labels,
not exported API names, inferred native types or proof of semantics.

Rejected attempts are retained separately. The first six provider targets
were registration-relative strings rather than callable code and produced
`completed=false`; those results support no rule. Actual callable targets
were then resolved and decompiled successfully. A first database-project
invocation used a nonmatching program name and failed to load; the corrected
exact installed DLL identity succeeded. A candidate labelled AnimationTick
proved to be anchoring logic and was excluded; the actual Anim virtual step
was followed instead. Exit code alone was never treated as semantic success.

## Gates and permitted writes

Before headless work, the memory gate used
`Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory` and
`(CommitLimit-CommittedBytes)/1MB`, threshold **6144 MiB**. Headless Java
used **MAXMEM=3G** (`-Xmx3G`) and two worker/compiler threads. Before large
copies/writes and headless work the disk gate used `Get-PSDrive C`, threshold
**10 GiB**. Structured receipts show **21 admitted headless invocations**,
22 total receipts, minimum recorded free commit **13961.78125 MiB** and
minimum C: free **41.0 GiB**. **Zero gate waits** were required. No monitor
process was started and no process was killed or file deleted to pass a gate.

Tracked changes are new C4e/C4f specification files, eight new C4 families
and vector documents, **19 append-only headed C4e family addenda**, two
additive family-set registrations in `client/tools/contract_vectors.py`,
and the explicitly requested own HANDOFF paragraph / REPORT top section.
The H1 on HANDOFF line 1 is preserved. No C6 family/c6e/c6f file was changed.
The sole requested main-checkout write is the final
`host/work/pipeline/C4e/impl-status.md`; main `.env` was not read.

## Validation and limits

[c4e-validation.json](c4e-validation.json) records actual validator and
self-test results for default/3d/sv, source/hash checks, original-vector
preservation, frontier/rule linkage, additive-file boundaries and size
limits. Baselines are default **1079**, 3d **303**, sv **435**; new default is
**1332** across 56 families. C4e adds **75 rules, including 9 UNKNOWN rows,
and 253 vectors**. All new git files are at most 1 MiB.

No client build, UI Lua execution, core/host test, save load, command send,
pixel capture or native runtime observation occurred. Source scans establish
presence/candidates; static paths establish bounded algorithms; vectors
establish specified examples and schema/reference consistency. They do not
establish an original-client accepted frame, a complete active profile,
full ABI compatibility or owner HUD pixel conformance. Those gates remain
in [c4e-unresolved](c4e-unresolved.md) and m2-hud-contract.
