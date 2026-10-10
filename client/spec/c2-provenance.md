# C2 provenance and analysis boundary

ANALYST under mandate 14a; owner decision “Выбираю свой клиент”, 10 October
2026. Worktree `civ5-c2`, branch `codex/C2`, starting commit
`8761592ca79e94644a275b456cadfc816f92e41f`. C3 receives `client/spec` only.

The contracts state observable rules in words and tables. **No analysis
artifact is referenced from the contracts or vectors:** no private project,
dump, decompilation, disassembly, native address, binary field layout or
address-bearing note. Area IDs below are descriptive provenance labels, not
links into an analysis project. Original source/data citations and the
committed pre-C2 localization evidence report are provenance; the required
inputs/outputs are restated in the vectors and do not require opening any
private trace. No decompiled code was copied into the deliverables.

## Evidence order and reused open material

The mandate, HANDOFF, C0 P0 table, API/XML/lifecycle catalogs and per-entry
evidence, C1 container/font/closure documents and README-C1 were read first.
Corpus/data questions were resolved before targeted native analysis of the
remaining UI areas. The C0 raw call-site archive was read only after checking
its SHA256 against README-C0-raw:
`12a9f40717cb8e670cd8a5091ed5dc9ff7f3209fef576e204f3ee84a9cb5d148`.
Neither the archive nor its extracted raw call sites are C3 dependencies.

| Open source/data checked | What it resolved before binary inference | What it cannot prove |
|---|---|---|
| FrontEnd/MainMenu and eager child XML/Lua; EUI/VPUI variants; C0 call sites | Declared child order, include calls, hidden/deferred declarations, Lua actions, dated promotions, real attribute spellings; EUI_context's inactive InGame-only branch | Native callback timing, file winner or execution of a branch |
| Civ5Pkg declarations and base/Expansion1/Expansion2 styles/colors | Declared skin paths/priorities; nine-slice source coordinates; missing Expansion1 Grid9Detail162 candidate; byte color/palette values | Actual mounted order or override semantics |
| C1 FPK/DDS inventory and original files | Named backing candidates and hashes; compression, tile/index pairs, stored and logical dimensions; corrected static closure | Runtime residency, winner, texture sampling or rendered pixels |
| Original ggxml plus UI_4K/Fonts versus x2 hashes | Glyph a/b/c, ink bounds, ascent/descent/ascadj, texture coordinate basis, layers and active enlarged pages | Native measurement/wrap rules or font-AA equivalence |
| Read-only cached Localization-Merged.db and existing configuration | English key text, configured viewport/scale/language, snapshot identity | Active runtime database or current client window dimensions |
| `uiscale/civ5_uiscale.pyw` and `uiscale/civ5_uismooth.py`, read-only | Logical screen, projection, reciprocal mouse conversion, clip predicate, font tier and tile-aware smoothing | Actual raster sample centers, independent scissor or final pixel agreement |
| `stand/evidence/r2-localization-arguments.json`, committed before C2 | Preserved original-library first-form substitution results, including repeated/reordered/empty arguments, number grouping and bounded plural cases | Full localization grammar, active owner DB, or a new C2 runtime result |
| Existing owner system/XML/Lua/modding logs, read-only | Prior UI_4K options initialization and later mod activation | A complete source-selection/hash trace or an M1 screenshot |

Additional source identities:

| Source | SHA256 |
|---|---|
| civ5_uiscale.pyw | `7cfd5b27b6cb5799ffdc8733ae4baf5c40dc883c1cd75e9736442fbdab9e258a` |
| civ5_uismooth.py | `c4e3ebe582f79ac5885900cf604e0c19a9af06333f853e5546a2b66f098c3e76` |
| r2-localization-arguments.json | `e563a3ab32c71352240cf03196f231f5a04785019fd1cb01e4ce8c1362009862` |
| user cache/Localization-Merged.db | `cda6013aa7f1441870360819a90ae8cf9c2434c4f870fe3d6e447e78b5702b01` |
| Earlier user Logs/Lua.log inspected in C2 | `a7fe03b15c0a38b9a4a81477249275f5c92e29031c5892a511cc76cb3d4c8446` |

Asset/source candidate hashes are in `m1-main-menu-assets.json`; C0's wider
source inventory remains in `corpus-manifest.json`. The localization DB was
opened immutable/read-only; no database or sidecar was created or updated.

## Static tools and download record

- Python **3.13.2**, standard library; existing **pefile 2024.8.26** for PE file
  metadata and file-backed byte inspection. A PE image mapped into a Python
  byte array is disk data, not a live-process memory read or executable load.
- Existing LLVM **19.1.7** `llvm-objdump`, `llvm-readobj`, `llvm-strings` from
  the read-only toolchain. No game build or target binary was executed.
- Ghidra **11.0.3 PUBLIC**, headless, targeted UI functions only. Import used
  no whole-program automatic analysis and imported no dependency DLLs.
  Targeted disassembly/decompilation and direct instruction checks were used
  together; uncertain decompiler types were not promoted into a rule.
- Existing Microsoft OpenJDK **17.0.19+10 LTS** at
  `C:/Program Files/Microsoft/jdk-17.0.19.10-hotspot`. No prerequisite download.

The **only C2 download** was the official Ghidra release archive:

- Release: [Ghidra 11.0.3](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_11.0.3_build).
- Exact archive URL: <https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_11.0.3_build/ghidra_11.0.3_PUBLIC_20240410.zip>.
- Length: **412,949,687 bytes**.
- Published and locally measured SHA256:
  `2462a2d0ab11e30f9e907cd3b4aa6b48dd2642f325617e3d922c28e752be6761`.
- URL and the locally measured matching hash were written to the requested
  pipeline C2 status **before extraction**. Installation is confined to the
  ignored C2 worktree's `host/work/analysis/tools/ghidra_11.0.3_PUBLIC`.

All projects, dumps, targeted decompilation, scripts and private notes stayed
in the ignored per-family analysis workspace. This document records only the
names/purposes of binary areas, tool versions and input identities.

## Binary identities

All inputs are from the owner's unchanged install. DLL rows record static
metadata/import/export inspection, not DLL execution or full DLL decompilation.
The UI behavior areas below were read in CivilizationV_DX11.exe; the localization
bridge was matched to the library imports and existing open reference results.

| File | Bytes | SHA256 |
|---|---:|---|
| CivilizationV_DX11.exe | 16,982,584 | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| CvLocalizationWin32Final Release.dll | 822,784 | `9b783bc3828f3e56b9a117cd59fb4e8957b485da24569deb01a988db4c50eac4` |
| lua51_Win32.dll | 151,040 | `f58ceffeb317e42b7691d823b0db4da63da0b988d2b381ccec9c3c18a58c0e35` |
| CvGameDatabaseWin32Final Release.dll | 579,584 | `f95637398ce10012c785b0dc952686db82613f702a8511bbc7ac822896949563` |

## Binary areas analysed

| Family | Area IDs | Purpose |
|---|---|---|
| LOAD | UI-LOAD-CONTEXT, UI-LOAD-INCLUDE, UI-LOAD-LOOKUP, UI-LOAD-NEWCONTEXT | Companion resolution, construction/initialization order, Lua include matching/reexecution, named-control lookup and synchronous dynamic context creation |
| LOAD | UI-LOAD-VFS, UI-LOAD-VFS-NAME, UI-LOAD-PACKAGES | Mounted-file lookup order/name normalization; package metadata and UI-skin/file declarations. Actual active registration sequence remains bounded by MEASURE-LOAD. |
| ENV | UI-ENV-CREATION, UI-ENV-CONTROLS, UI-ENV-LIBRARIES, UI-ENV-LIFETIME | Lua thread/environment creation, Controls ownership, library proxies/exports and retained references |
| LIFETIME | UI-LIFETIME-INIT, UI-LIFETIME-SHOWHIDE, UI-LIFETIME-VISIBILITY, UI-LIFETIME-CLEANUP | Hidden/deferred initialization, callback arguments/order, traversal suppression and normal cleanup |
| LAYOUT | UI-LAYOUT-PAIR, UI-LAYOUT-ANCHOR, UI-LAYOUT-SETTERS, UI-LAYOUT-INVALIDATION | Pair/numeric parsing, anchor arithmetic and rounding, API setters and descendant recalculation |
| DEFAULTS | UI-DEFAULTS-COMMON, UI-DEFAULTS-TYPES, UI-DEFAULTS-PARSER, UI-DEFAULTS-MOUSEOVER, UI-DEFAULTS-XML-DUPLICATES | Constructors/attribute processing, type defaults, boolean flags, structural hover children, duplicate-attribute preservation and first-match selection |
| STACK | UI-STACK-ATTRIBUTES, UI-STACK-MEASURE | Growth/padding defaults, participating children, size feedback and ordinary flow positions |
| TEXT | UI-TEXT-METRICS, UI-TEXT-GLYPH, UI-TEXT-LABEL, UI-TEXT-INHERITANCE | ggxml consumer, advances/baseline/line step, padded glyph geometry, assigned text and context inheritance |
| TEXT | UI-TEXT-WRAP, UI-TEXT-TRUNCATE, UI-TEXT-MARKUP | Wrapping decision, ordinary truncation measurement, explicit newline/escape parsing and the unresolved mixed-markup boundary |
| LOCALE | UI-LOCALE-LABEL, UI-LOCALE-CALLS | Label localization bridge, ConvertTextKey/Lookup typed arguments and UTF-8 output, HasTextKey return type |
| STYLE | UI-STYLE-COLOR, UI-STYLE-INHERITANCE, UI-STYLE-PALETTE, UI-STYLE-REGISTRY, UI-STYLE-ALPHA, UI-STYLE-DRAW | Color grammar, style/context lookup, palette application, first-name registration, branch opacity and ordinary child draw order |
| TEXTURE | UI-TEXTURE-IMAGE, UI-TEXTURE-STRETCH, UI-TEXTURE-NINESLICE | Source UV/destination geometry, image modes and grid regions/state displacement |
| SCALE | No new binary-derived rule | Owner launcher source/data already establish the logical transform, supported clip predicate, font tier and smoothing. Final pixels remain a measurement. |
| INPUT | UI-INPUT-CONSTANTS, UI-INPUT-ROUTE, UI-INPUT-HANDLERS, UI-INPUT-HIT, UI-INPUT-BUTTON | Constants, child traversal/consumption, handler replacement/payload, integer hit bounds and ordinary button arming/release |
| POPUP | UI-POPUP-PRIORITIES, UI-POPUP-QUEUE, UI-POPUP-DUPLICATE, UI-POPUP-DEQUEUE | Menu priority values, insertion/ties, visibility transitions, duplicate requests and removal |
| EVENT | UI-EVENT-SYSTEM-CALL, UI-EVENT-SUBSCRIPTIONS, UI-EVENT-CONSTANTS | Queued versus immediate SystemUpdateUI, within-context callback lists and system-update payload constants |
| TIME | UI-TIME-REGISTRATION, UI-TIME-TRAVERSAL | Update callback registration/replacement/removal, delta forwarding and hidden child traversal |

Area analysis is not a claim that all questions in the area were resolved.
In particular, no gamecore, DRM/CEG, graphics-driver or whole-engine reverse
engineering was undertaken. Game-facing services remain provider boundaries.

## Coverage and validation

Counts are **numbered rule groups**, not API-entry counts. A group can contain
several related assertions and bounded cases. Each family has one consolidated
UNKNOWN group, expanded in `c2-unresolved.md`; this does not mean it has only
one open question.

| Family | CORPUS | DATA | BINARY | UNKNOWN | Vectors |
|---|---:|---:|---:|---:|---:|
| C2-LOAD | 3 | 1 | 6 | 1 | 12 |
| C2-ENV | 1 | 0 | 4 | 1 | 4 |
| C2-LIFETIME | 1 | 0 | 5 | 1 | 6 |
| C2-LAYOUT | 1 | 1 | 6 | 1 | 18 |
| C2-DEFAULTS | 1 | 0 | 6 | 1 | 14 |
| C2-STACK | 1 | 0 | 5 | 1 | 14 |
| C2-TEXT | 0 | 2 | 8 | 1 | 25 |
| C2-LOCALE | 2 | 2 | 2 | 1 | 18 |
| C2-STYLE | 1 | 1 | 8 | 1 | 17 |
| C2-TEXTURE | 3 | 1 | 3 | 1 | 11 |
| C2-SCALE | 6 | 2 | 0 | 1 | 16 |
| C2-INPUT | 1 | 0 | 5 | 1 | 10 |
| C2-POPUP | 1 | 0 | 5 | 1 | 12 |
| C2-EVENT | 1 | 0 | 4 | 1 | 7 |
| C2-TIME | 3 | 0 | 2 | 1 | 6 |
| Total | 26 | 10 | 69 | 15 | 190 |

All six computation families have at least ten vectors; every ordering family
has at least three. Each BINARY vector declares confidence. Inputs/expected
results are authored observable examples, not captured execution results.
Real asset references name M1 candidates without embedding bytes.

The optional stdlib `client/tools/contract_vectors.py` checks JSON shape,
family counts, IDs, rule/asset references, confidence and finite numeric values.
Its in-memory synthetic suite includes valid sets for all fifteen families and
fourteen rejection cases. It deliberately does not use a strict XML parser: the
native dialect accepts duplicate attributes. It does not emulate the UI or
turn a schema PASS into behavior/pixel PASS.

Two independent regenerations of the corrected asset manifest were byte
identical, SHA256 `d8bb207edc04cb85fcbaeb4a1666f7f36bf053b741b9877b0ccaa506792b8669`.
This establishes repeatability of the static candidate inventory, not a
runtime minimum or source-selection proof. The delivery audit checked all
36 new files against the 1 MiB limit, all 57 contract area IDs against the
area list, and the existence/range of 39 corpus source citations. M1's
reference comparison is **NOT RUN / NOT VERIFIED**.
No game, engine, original DLL, launcher, shader or fixture was executed. No
installed file, mod, save, launcher, pin, reference bundle, vp-src, main or other
worktree was modified. The only authorized outside-worktree write is the
requested C2 pipeline status. Commits are local on codex/C2; no push or merge.
