# C6e provenance — third bounded static strategic-view pass

**Role: ANALYST under decision 14a. C6f is the IMPLEMENTER and receives
`client/spec` only.** Worktree `civ5-c6e`, branch `codex/C6e`, launch/main
base `87acdb1992a490690f94dc0b052b7acbb9b204a4`. Started 2026-10-11
04:46:55 UTC with a four-hour ceiling of 08:46:55 UTC. This pass performs
static analysis and analytical verification, not client/game/core execution.

Read-first authority/evidence: mandate decisions 21, 22/14a, 27, 62, 67,
69; §8ao–§8au and the full §9a/§9b brief rules; sv-contract, C6a and C6c
contracts/unresolved/provenance, C6d handoff, C6b/C6d questions, every
existing C6 family/vector document, C6d strategic-terrain evidence and
REPORT's C6d section. R12 host work and C4d HUD implementation remain
separate. Their concurrent results were not modified or certified.

## Evidence order and preservation

1. **CORPUS / DATA first.** Copied selected VP plot/unit/city/player and
   interface sources, the owner's Lua/XML/settings and both DB profiles
   into this worktree's ignored analysis area before interpreting them.
   C6a/C6c artifacts were starting points; originals and copied inputs were
   independently rehashed. All **300 source/copy pairs matched**. Source
   names and hashes qualify the inspected corpus, not the live VFS winner.
2. **Asset/data closure.** Reused the inherited asset manifest and copied
   the base StrategicViewTextures FPK before parsing it. All **201 DDS
   payload hashes and headers** matched the inherited identities. DB
   queries used copied immutable/read-only databases. Tables inspected:
   ArtDefine_StrategicView, Units, ArtDefine_UnitInfos,
   ArtDefine_UnitInfoMemberInfos, ArtDefine_UnitMemberInfos, Civilizations,
   Eras, PlayerColors, Colors, Routes and Improvements. Their selected
   numeric/string facts and counts are in c6e-data-observations.json;
   no database or texture bytes are distributed.
3. **BINARY by area.** Copied the earlier Ghidra project and executable;
   Ghidra 11.0.3 headless operated only on that own project with
   `-noanalysis`, two workers and `MAXMEM=3G` / Java `-Xmx3G`. Six bounded
   decompilation batches and two reference-query batches completed.
   There were 53 completed export events and one missing candidate;
   completion is a tool result, not proof of 53 correct functions.
   Critical register/stack arguments, branch conditions, constants and
   interface slots were checked against offline disassembly of the copy.
4. **Shader data, then proposals.** Disassembled 138 bounded registered
   embedded DXBC blobs using only the installed system
   `d3dcompiler_47.dll` and its D3DDisassemble entry point. No game module or
   shader was executed or compiled for a client. Compared 15 relevant
   roles across 45 registered SM4.0/4.1/5.0 alternatives: 39 normalized
   bodies matched; six SM4.0 sampling-channel differences were inspected
   and preserve the stated formulas. Final GPU binding, sample coverage
   and target behavior remain A6. Remaining facts became exact proposals
   in c6e-unresolved.md, never guessed constants or native PASS.

[c6e-source-profile.json](c6e-source-profile.json) contains 28 selected
source identities, 39 address-free area IDs with associated rules, analysis
tool hashes, 45 shader identities and asset/input recheck metadata.
[c6e-data-observations.json](c6e-data-observations.json) contains selected
same-profile joins and the 201 DDS identities/headers. Metadata and hashes
are public; copied inputs, shader bytes/listings, scripts, native addresses,
decompilations, disassembly and project databases remain ignored private
analysis artifacts. Numeric geometry and short formulas are observable
contracts, not copied code or shaders.

| Input | SHA256 / qualification |
|---|---|
| DX11 executable | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| StrategicViewTextures FPK | `5b46a9239553187d68e3909774eed838d5ce80cd21ad1925e489b3866d74047d` |
| Cached DB | `0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c`; 274 strategic rows / 164 Unit rows |
| CL3 DB | `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`; 380 strategic rows / 232 Unit rows; copied from C6d's isolated final run |
| System shader disassembler | `2e3526354dbcd9cf013f7b741c549df2170fe6af607628442216a21e7d584883`; D3DDisassemble only |

The CL3 profile's logical source alias `repository/host/fixtures/modded.db`
does not mean a fixture was created, edited or used as a new pin. Its
source was the already existing C6d final-run database, copied read-only
into this task's ignored area. Cached and CL3 DB identities remain distinct.

## Area-to-rule ledger

Each scope below has an explicit consumer/provider boundary. Inherited
UI-C6/UI-C6C areas keep their earlier definitions; a new label does not
claim a fresh live observation. Hash-qualified inherited exports were
re-read alongside the new headless exports and offline instruction checks.

| Area IDs | Bounded static observation | Rules / remaining boundary |
|---|---|---|
| UI-C6E-RIVER-NEIGHBORS | Doubled-row junction to three source coordinates; parity | RIVERS-01 |
| UI-C6E-RIVER-CACHE | Plot river-interface slots and water bit into the strategic cache | RIVERS-01; knowledge remains separate |
| UI-C6E-RIVER-MASK, UI-C6E-RIVER-WRAP | Interior truth table, water endpoints, cache bounds and immediate seam neighbors | RIVERS-02 |
| UI-C6E-RIVER-DRAW | Junction traversal, selected-cell quad, origin corrections and repeated images | RIVERS-03/04; GPU coverage GEOMETRY |
| UI-C6E-HEX-NEIGHBORS, UI-C6E-OWNER-MASK | Six neighbor coordinates and owner-difference bits | BORDERS-01 |
| UI-C6E-BORDER-DRAW | Owner-strip/corner predicates, order and seam suppression | BORDERS-02 |
| UI-C6E-BORDER-MESH, UI-C6E-BORDER-SHADER | Ring/corner coefficients, vertical normalization and interpolated color switch | BORDERS-02/03; raster overlap GEOMETRY |
| UI-C6E-PLAYER-COLORS, UI-C6E-PALETTE | Runtime PlayerColor interface chain, major/minor swap, palette byte conversion | BORDERS-04; live resource/sampler BASE |
| UI-C6E-ROUTE-CACHE | Current route/pillage interface facts into cache flags/key | ROUTES-01/02; hidden fact availability CORPUS |
| UI-C6E-ROUTE-CONSUMER, UI-C6E-ROUTE-SHADER | Geometry-list lookup, all-entry submission and supplied-color precedence | ROUTES-01/02; mesh generation ROUTES |
| UI-C6E-FOG-CACHE | Source cache states to removed/retained draw fields and occlusion flags | FOG-04; core/Lua/cold-load conversion FOG |
| UI-C6E-FOG-DRAW, UI-C6E-FOG-MESH, UI-C6E-FOG-SHADER | Both full-hex branches and their transforms, black/alpha output | FOG-04..06; frontier raster BASE/GEOMETRY |
| UI-C6E-GRID-DISPATCH | Layer call sites retain independent geometry around the terrain inset | GRID-01 |
| UI-C6E-GRID-ENTRY | Clear-labelled packet precedes Strategic View packet | GRID-02; actual clear operation/destination BASE |
| UI-C6E-UNIT-ART | Unit strategic-table loader, bounded texture lookup and five backdrop/highlight bindings | UNITS-02/03; mount/art winner UNITS |
| UI-C6E-UNIT-INIT | Creation consumer's supplied art lookup and base-unit-art fallback path | UNITS-02; exact trigger/upstream culture/era identity UNITS |
| UI-C6E-UNIT-DESCRIPTOR, UI-C6E-UNIT-ANIMATION | Supplied descriptor category conversion and FORTIFY/embark precedence | UNITS-03; full representative/history UNITS |
| UI-C6E-UNIT-PLACEMENT | ALL split and units-only stationary slots, valid-index and empty/single/two-slot branches | UNITS-04 |
| UI-C6E-UNIT-DRAW | Backdrop/icon/extra-stack/highlight/health composition and dim suppression | UNITS-05/06; supplied state only |
| UI-C6E-UNIT-SHADER, UI-C6E-UNIT-HEALTH | Palette channels, opacity factors, health thresholds and vertical bar | UNITS-06/07; actual animation factors UNITS |
| UI-C6E-CITY-ART, UI-C6E-CITY-BASE | Fixed strategic city texture and 256-square base consumer | CITIES-01 |
| UI-C6E-CITY-LABEL-DRAW, UI-C6E-CITY-LABEL-SHADER | Supplied-metric screen rectangle/text origin, palette backdrop and hit box | CITIES-02; metrics/switch CITIES |
| UI-C6E-CITY-POLICY, UI-C6E-CITY-TEXT-PROVIDER | Localized name/population formatting; switch consumes more than zoom alone | CITIES-03; restored policy CITIES |
| UI-C6E-CITY-HEALTH-SHADER | Horizontal city bar and threshold/color formula | CITIES-04 |
| UI-C6E-PICK, UI-C6E-PICK-CALLER | Renderer-local screen conversion, float32 six-candidate nearest center and strict tie | PICK-01/02/04; input delivery PICK |
| UI-C6E-PICK-WRAP | Closed pan normalization, canonical plot wrapping and final bounds | PICK-01/03 |

## Corpus facts and rejected inferences

CvPlot's fields, serialization, setRevealed and remembered getters jointly
establish per-team owner/improvement/route memory and the absence of such
terrain/feature memory in the inspected source. CvDllPlot's raw getters
do not add a visibility filter. Core fog enums and EUI's HexFOW callback
have distinct domains. The EUI CityBannerManager/UnitFlagManager sources
establish their own WorldAnchor visibility and capital markers; they do
not establish native unit priority or native city-label metrics.

Provisional Ghidra names were not evidence. Candidates initially labelled
as fog/grid included highlight/other-layer consumers; a city-label update
candidate was a unit animation handler; a banner-policy candidate was a
copy helper. Unit-tag/art candidates did not resolve culture selection.
One event-dispatch target was missing. A route-provider interior candidate
did not yield a qualified function and was discarded. Correct surrounding
consumers or separate instruction checks support the published rules;
these candidates do not count as successful provider closure.

The unit representative lists depend on ordering and state history. A
current unordered snapshot is insufficient to reproduce them. The route
consumer receives geometry created elsewhere; its color-only output is
not a topology algorithm. The clear-labelled packet's name is insufficient
to prove a GPU clear value. These boundaries remain UNKNOWN with concrete
A6 requests. No SKIP, candidate export, DATA row or inherited screenshot
was promoted to a native behavior PASS.

## Verification and limits

| Check | Result | Meaning |
|---|---|---|
| SV schema/references | PASS: 18 families, 1,068 vectors | 435 old + 633 new; no UNKNOWN passing references |
| SV self-test | PASS: 18 synthetic sets, 34 rejections | Validator behavior, not renderer formulas |
| Default / self-test | PASS: 48 families, 1,079 vectors; 44 rejections | Existing result unchanged |
| 3d / self-test | PASS: 8 families, 303 vectors; 27 rejections | Existing result unchanged |
| Analytical coverage | PASS: 42 group minima; 128 atlas inputs; 64 owner masks; 1,296 independent ordinary-pick oracle cases | Arithmetic consistency; additional tie/seam/outside vectors are explicit |
| Original vector preservation | PASS: 66 documents / 1,817 vectors byte-for-byte | Default + 3d + original SV unchanged |
| Existing rule preservation | PASS: six C6 family addenda; original prefix retained | No old rule or vector rewritten/deleted |
| Scope/size audit | PASS against 998 launch-tracked files; new files below 1 MiB; largest new file 151,980 bytes in the workspace | Only allowed spec additions, appendices, additive validator and explicitly requested status/report exceptions |
| Input/data preservation | PASS: 300 original/copy hash pairs and 201 FPK payload identities | Qualified inspected source identity, not live mount selection |
| `git diff --check` | PASS | Whitespace check |
| C6f renderer/core execution | NOT RUN | C6f owns implementation execution and repeatability |
| A6 native execution/pixels | NOT RUN / NOT VERIFIED | Steam elevation blocker remains; no native conformance claimed |

New rules total **29 BINARY + 10 CORPUS + 1 DATA resolved, 9 UNKNOWN**.
The 633 vectors occupy 26 computational groups (at least ten each) and
16 provider groups (at least three each). Every resolved new rule is
referenced. Formula construction/check scripts remain private; implementers
receive the rule text, expected outputs, identities and coverage ledger.
Only six additive lines changed the public validator, registering families
and source identities. No runtime implementation, fixture or pin changed.

All ten recorded gate observations admitted the operation. Eight headless
invocations each had a fresh free-commit/disk check; project-copy and FPK-copy
writes had their own checks. Lowest recorded free commit was **13,237.53 MiB**
against 6,144; lowest C: free was **41.4 GiB** against 10. **Waits: 0**.
No deletion, process killing or monitor was used. The Ghidra project, temp,
home/cache and analysis outputs stayed in this worktree's ignored analysis
area. Ghidra's installation and the other analyst worktrees were read-only.

No game, engine, installed module, CEG path, live-process memory, save,
launcher, fixture, pin, reference bundle, vp-src or other implementation
worktree was modified. No download, push or merge occurred. The sole write
in the otherwise read-only main worktree is the explicitly requested
`host/work/pipeline/C6e/impl-status.md`; its `.env` was not read.

Local delivery order: `8cc22f4` contracts/addenda/vectors/validator;
`7087bfa` C6f handoff; the third commit contains this provenance, unresolved
plan, HANDOFF paragraph and REPORT section. Its resulting hash and final
finish time are recorded in the pipeline status after commit. HANDOFF's
original H1 remains on line 1, with the C6e paragraph immediately below it.
