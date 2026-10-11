# C4c — provenance and verification

**ANALYST under mandate 14a. C4d receives client/spec only.** Worktree
`C:/Dev/_Personal/_Mods/civ5-c4c`, branch `codex/C4c`, launch/main HEAD
`3a458cb1b87d6702f0371c048ef868283adf56a0`. C4b and C5a were present at launch.
This pass adds observable contracts and isolated input/expected vectors, not
client or core implementation. CL4's concurrent bridge delivery was not
inspected or certified.

## Evidence order and retained identities

The pass first read all C4b questions, its evidence and REPORT frontier,
the M2/C4a contract and unresolved questions, family conventions, the relevant
C2/C4 families, and the mandate/brief rules. It then inspected the installed
Lua/XML, package/mod descriptors, font metrics and public VP interface/source
files. Static analysis addressed semantics those inputs could not establish.
Questions requiring native state, scheduling, source selection or GPU pixels
became named measurement proposals. No static rule is called a native run.

[c4c-source-index.json](c4c-source-index.json) contains **101** original-byte
SHA256/size records and the actual root aliases. This includes all 24 duplicate
groups' candidates, the missing paths' descriptors, 25 reached-source identities,
the EXE, fonts, Shared companions and public core interface/support sources.
All recorded files were hashed again during verification. No save was opened,
hashed, copied, parsed or loaded in this pass. Save/turn information is
attributed to the pre-existing C4b evidence only.

Source lines count CRLF as one newline, using text-file universal newline
reading. Hashes always cover the original bytes. The relevant aliases are:

| Alias/shorthand | Physical source |
|---|---|
| game | Installed game root in c4c-source-index.json |
| mods | Owner's installed MODS root in that index |
| CP / CP Overrides | `mods/(1) Community Patch/Core Files/Overrides/` |
| VPUI_common.lua | `mods/(1) Community Patch/Core Files/VPUI/VPUI_common.lua` |
| EUI UnitPanel, NotificationPanel, CityView, SocialPolicyPopup, EUI_core_library | `mods/(3a) VP - EUI Compatibility Files/LUA/` |
| TopPanel.xml | `mods/(3a) VP - EUI Compatibility Files/ImprovedTopPanel/TopPanel.xml` |
| LeagueProjectPopup.xml | `game/Assets/DLC/Expansion2/UI/InGame/Popups/LeagueProjectPopup.xml` |
| vp-src | Read-only public VP tree, path in the index; DLL sources under CvGameCoreDLL_Expansion2, interfaces under CvGameCoreDLLUtil/include |

The following **C4b candidate artifacts** were rehashed and matched the entries
in `stand/evidence/c4b-m2.json`. They were read from C4b's retained
`client/out/m2-resume11-verified` directory, never modified or regenerated.

| Artifact | SHA256 |
|---|---|
| m2-missing.json | 1eff4fa125d1aaacc2901406c14db96ee2d48652f1282fdb760afa0866dad438 |
| m2-source-freeze.json | 106644cfcadfef00a8574f22d2605808f9bb6a075f3be068f8443e7c9717e715 |
| m2-mounts.json | 9a4268fa6ccb91145256394af7bdcb0a1699e889dcb44b6aa66bfdecc27e197d |
| m2-profile.json | a01ff9cc6ea26f15b55c4eb182821fc376dd62f457a1a47282f90b93382e6d95 |
| m2-tree.json | f107fb463e92939e2b5d49a66105e9ffeb59161cf9a6b2cc74ae01122fb04937 |
| m2-context-loads.json | 180fb80ad137e836b127aa21c6d6e66fe6e754693df9056ba7cdb0153475acd8 |
| m2-render.json | b7513078710527b7ae00b38dabd611b3d2ebb65a8e0f2316d96a0f8345785499 |

[c4c-frontier.json](c4c-frontier.json) retains the 24 collision groups with
all candidates/hashes and per-group UNKNOWN, all 47 missing declarations with
fresh absence checks and conditional native handling, all seven paired-Lua
failures, all 12 XML/source failures, and the diagnostic-control records.
Its 80 uncommented matching declarations include templates that may not be
instantiated. Its 184 candidate tree records are **not native geometry**.
The 256 inline diagnostics reduce to 85 context/ID keys; anonymous IDs need
source-position matching. These denominators do not imply native coverage.

## Bounded static areas

Target: installed `CivilizationV_DX11.exe`, **16,982,584 bytes**, SHA256
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
Used installed Ghidra **11.0.3 PUBLIC**, JDK **17.0.19.10**, Python PE reading
and the existing LLVM19 objdump tool. No download occurred. A copy of the
prior C4a UI project and selected earlier UI notes was used inside C4c's
ignored analysis area; earlier source worktrees/tools remained read-only.
The target file was inspected as data, never loaded as executable code.

| BINARY area ID | Examined boundary | Bounded published result |
|---|---|---|
| UI-C4C-ACTIVATED-MODS | Lua registration/query/row construction | Activated-only SQL, dense fresh tables, row sequence, preparation-failure arity |
| UI-C4C-PREGAME-SEEDS | Sync/map query wrappers and public PreGame interface correspondence | Current PreGame source, integer result, temporary-interface release; no random draw |
| UI-C4C-SELECTION | Scratch/selected-city/selected-unit wrappers, public push utility | Current interfaces, null/delayed-death rules, one result; no load-flag nil shortcut |
| UI-C4C-MINIMAP-REQUEST | Request adapter and metadata dispatch construction | Dot/colon acceptance, zero results, cached payload; no direct core query/new texture |
| UI-C4C-ROOTLESS | XML buffer parser, root selection, definition construction and companion load | Exact declaration-only success and independent Lua step |
| UI-C4C-INSTANCE | Instance attribute lookup/template registration | Present empty Name accepted; first child remains template |
| UI-C4C-PAIR-RECOVERY | Pair tokenizer, substring recovery and integer-prefix conversion | No-delimiter numeric tokens repeat; reached (15,15)/(385,385) |
| UI-C4C-IMPORT-ORDER | Activation query, file existence and mount insertion/replacement | Sequential import rows, later existing basename replacement, missing-row skip/continue |
| UI-C4C-SHARED-MOUNT | Asset/package setup, Common-mode recursive indexing and exclusion/file flags | Shared/UI construction route independent of UISkin; actual activation/rank still measured |
| UI-C4C-GRID-AUTOSIZE | Grid Lua adapter, size/extent fields, anchoring refresh | Direct inside-child maxima including offsets/hidden children, padding, zero-result shape |
| UI-C4C-FONT-STYLE | Named style selection | First exact match, else style zero in a nonempty font |
| UI-C4C-INLINE-GLYPHS | Glyph-metric loading plus separate icon draw branch and main line metrics | Both baseline contributions, padded quad/UV and advance; supplied-line layout only |
| UI-C4C-GAMECORE-ENV | Lazy cached environment, MapModData creation, shallow exposure to contexts | Shared table/nested identity in one generation, local global rebinding |
| UI-C4C-FLIP | Constructor, XML/init, explicit frame setter and draw/phase paths | Bounded rate and frame source window; phase/timing remains UNKNOWN |
| UI-C4C-RADIO | Constructor, XML, registration, setters, peer delivery and checkbox base | Context-scoped group, initialization, programmatic peer uncheck/callback; raw/reentrant input excluded |
| UI-C4C-HOVER-GROUPS | Base XML group recognition and child attachment | No wrapper control; initial suppression distinction; input transitions excluded |
| UI-C4C-REPLAY | Resource initialization, Lua setters, dirty update and draw boundary | Required/optional argument positions, separate replay state; return/pixel meaning excluded |
| UI-C4C-METER | Constructor/XML, half-image initialization, percent and draw submission | ShadowAlpha path, half windows, odd-width source distinction, submission order; shader/raster excluded |

These are **18 rule-producing areas**, not 18 complete framework components.
Additional bounded TextButton constructor/XML/draw exploration did not settle
input-state layer precedence or the GPU pipeline; its result is the A6 request,
not another resolved rule. Common indexing's XML/Lua flags, Flip phase rounding,
Replay returned stack values and mixed-token line layout likewise remain
explicit limits rather than inferred defaults.

All private artifacts are under this worktree's ignored
`host/work/analysis/ui/C4c-*` directories. The target lists, scripts, logs,
read-only instruction views and evidence manifest remain private to the
analyst. They are not an implementer input, and no binary code, addresses,
offsets or disassembly are reproduced in the contracts/vectors. Published
formulas describe observables; no decompiled routine was copied into code.

## Execution audit and retained unsuccessful attempts

There were **21 admitted Ghidra headless attempts** for 19 target batches.
Two attempts failed to load/compile the analysis script and produced no
requested outputs; Ghidra still reported a project save, so process exit/save
alone was not accepted as success. The script's function-removal API use was
corrected, after which that batch completed. One later individual Radio peer
decompilation failed and was re-run successfully at its verified boundary.

Candidate targets that entered an instruction/function interior, inherited an
incorrect tail boundary or represented an unrelated helper were rejected.
For example, an apparent package-enable helper actually disabled package
state; it was not used to assert session eligibility. A completed decompiler
output is not itself evidence of a correct interpretation. Callers, native
registration, data fields and public interfaces were cross-checked for the
published boundaries. Private logs retain both failed and replacement attempts.

Every headless attempt checked free system commit before launch using the
required CIM expression and was limited to **MAXMEM=3G** / two worker CPUs.
Minimum admitted free commit was **19826.6328125 MiB** against 6144 MiB.
**Memory waits: 0.** No process was killed. No periodic monitor was started
or left running. The memory ledger and private evidence manifest retain every
admission, including the two unsuccessful script attempts.

## Contract and vector verification

| Family | Rule groups (BINARY / CORPUS / DATA / UNKNOWN) | New vectors |
|---|---|---:|
| C4-PROVIDERS | 8 / 1 / 0 / 1 | 24 |
| C4-SOURCES | 9 / 0 / 1 / 2 | 32 |
| C4-AUTOSIZE | 2 / 1 / 0 / 1 | 15 |
| C4-GLYPHS | 4 / 0 / 1 / 1 | 15 |
| C4-WIDGETS | 9 / 2 / 0 / 4 | 40 |
| C4-ENV | 2 / 1 / 0 / 1 | 6 |
| Total | **34 / 5 / 2 / 10 = 51** | **132** |

Public VP source support is identified as CORPUS-public inside the relevant
evidence cells; the totals count each rule's primary class once. Computational
families have at least ten vectors. Each provider call group has at least
three: activated mods 5, sync seed 3, map seed 3, scratch deal 3, selected unit
4, selected city 3, minimap request 3. The shared identity family has six.
Inputs use supplied synthetic provider/geometry state unless labeled corpus.
They do not assert cold/loaded native values, concrete import winners or pixels.

Validation commands are the existing `client/tools/contract_vectors.py`,
with default, `--self-test`, `--suite 3d`, and `--suite 3d --self-test`.
Default schema/reference validation: **48 families / 1079 vectors PASS**;
self-test: **48 families / 44 rejection checks PASS**. Separate 3d:
**8 families / 303 vectors PASS**, self-test **8 / 27 rejection checks PASS**.
The original 42 default vector files remain byte-identical to the initial
working-tree hashes (947 vectors); all 50 original default/3d vector files
also match launch Git content after Git's line-ending normalization.
Existing rule files are append-only C4c addenda; the validator change is two
additive registry lines. C6a's files and families were not touched.

These checks validate schema, assets, rule references, minimum counts and
rejection behavior. They **do not execute** the new contracts in a client or
in the native game. Contract derivation was self-reviewed, not independently
reviewed. Runtime execution, repeatability, native source selection, first-frame
phase, region geometry, pixel conformance and full in-game context coverage
remain NOT RUN/NOT VERIFIED in C4c, with explicit proposals.

## Recovery after the disk-full interruption

The interruption at approximately **2026-10-11 01:31 UTC** did not complete
delivery. Relaunch began at **01:50:38 UTC**, with the new two-hour deadline
**03:50:38 UTC**. Commit `628b391` was intact. The three uncommitted documents
(this file, c4c-unresolved.md and c4d-handoff.md) were read in full before
committing. No truncated document or JSON was found.

All final audits from the interruption window were treated as **NOT RUN**
and repeated after relaunch. The fresh audit parses the new contract JSON
and private generated JSON, verifies all 101 source identities and seven
C4b inputs, rechecks the 47 absent paths, compares both failed-context lists
directly with C4b's ledger, and verifies all 50 original vector files against
the launch commit. All 42 original default vector files also retain their
original working-tree byte hashes. Both suites and both self-tests passed
again with the counts above.

All 21 retained Ghidra logs end by **01:06:44 UTC**, before the interruption,
and their hashes and all 144 retained private outputs match the pre-crash
manifest. The one failed Radio peer output remains explicitly unsuccessful;
its separately named verified replacement completed in batch 16. The two
failed script compilations remain failures too. No Ghidra job, build, engine
run or capture was admitted on relaunch; no interrupted native run is being
credited. The first recovery-audit attempt stopped because it required every
retained output to be a success. Its corrected check explicitly preserves
the known Radio failure and requires the successful replacement.

The new disk gate measured **44.0 GiB** free on C: at entry and **45.2 GiB**
before the fresh audit, above 10 GiB. **Disk waits: 0; relaunch memory waits:
0.** No process expected to exceed 1 GiB was started, no large run directory
was created, and no D: junction was needed by this relaunch. Nothing was
deleted or moved, and no monitor was started. Fresh gate/audit records stay
under this worktree's ignored `host/work/analysis/ui/C4c-corpus/`. Small final
documentation/commit writes were checked against the disk gate as well.

## Scope and delivery

Three local deliverable commits cover (1) contract/new families, inventories,
vectors and additive registry/addenda, (2) c4d-handoff.md, and (3) this provenance,
c4c-unresolved.md and the explicitly requested HANDOFF/REPORT updates. The
owner-requested status is the sole write to the main worktree:
`host/work/pipeline/C4c/impl-status.md`. No push or merge was performed.

No client/src, client/out, core/host implementation, other client tools, game,
mods, launcher, saves, fixtures, pins, reference bundle, vp-src, .env or another
worktree's tracked content was changed. No game, engine or client was run;
no live-process memory read, EXE patch or CEG work occurred. New tracked files
are at most 1 MiB. The full answer classes, captures/dependencies, local commit
IDs and limits are in the final status and c4d-handoff.md. The documentary
pass is complete; overall M2 qualification remains PARTIAL.
