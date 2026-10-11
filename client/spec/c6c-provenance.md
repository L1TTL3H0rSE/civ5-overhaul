# C6c provenance — bounded static terrain pass

**Role: ANALYST under decision 14a. The C6d IMPLEMENTER receives
`client/spec` only.** Branch `codex/C6c`; launch/main base
`011b65875980cbafbfd724888a7bab72fb05ff87`. Work began 2026-10-11
02:51:42 UTC with a four-hour ceiling, 06:51:42 UTC. This pass supplies
terrain contracts and capture requests; it does not execute the client,
game, core, native shaders or a GPU capture.

Authority and read-first material: mandate decisions 21, 22/14a, 27, 62,
63, 66, the C6c launch decision 67, C6a §8ao, C6b §8ar and §9a/§9b;
sv-contract, C6a unresolved/provenance and all C6 rule/vector families;
C6b questions/handoff, strategic-view evidence and its REPORT section.
The C6b resource-only result and its diagnostic camera were treated as
implementation evidence, not proof of the restored native view.

## Evidence order and identities

1. **CORPUS and DATA first.** Installed Lua/XML/settings/DB were copied and
   hashed before parsing. Search covered strategic-view/camera/LookAt/zoom/
   coordinate hooks, including the owner's Community Patch CameraView,
   InGame and candidate load screens. There were 272 keyword-bearing corpus
   files and 285 selected input receipts including settings, DB, source and
   executable. All 285 copied/original hash pairs matched on final audit.
   Candidate paths do not prove the live VFS winner. A callback with no
   LookAt is not evidence that the native loader never recenters.
2. **Assets and effects.** The inherited index contains 147 FPK containers
   and 30,557 entries. No effect entries were found there, nor a standalone
   strategic fx/fxo/cso/hlsl in the inspected installed file corpus. A
   separate terrain-library effect candidate did not establish the
   strategic pass. The copied StrategicViewTextures package has 201 entries;
   container identity and all 201 payload hashes match `sv-assets.json`.
   Terrain/feature DDS dimensions alone were never used to infer topology.
3. **BINARY, by area.** Copied C6a project/artifacts were search starting
   points. Own Ghidra 11.0.3 headless passes used the copied project and
   `-noanalysis`, two workers and a 3 GiB Java heap. Critical calling
   conventions, descriptor arguments and constants were cross-checked with
   offline disassembly of the copied PE. Strategic material registration
   led to 138 bounded embedded DXBC disassemblies using the installed system
   `d3dcompiler_47.dll`'s D3DDisassemble function. That function decoded
   bytecode; no native shader was run or compiled into a client asset.
4. **A6 proposals last.** Remaining values/topology/history are explicitly
   UNKNOWN with the four ordered requests in `c6c-unresolved.md`. No missing
   capture is replaced by an invented constant, a guessed native camera or
   a full-world hidden-state snapshot.

The executable SHA256 is
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
The StrategicViewTextures container SHA256 is
`5b46a9239553187d68e3909774eed838d5ce80cd21ad1925e489b3866d74047d`.
The cached C6a DB remains
`0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c`
(274 art rows), distinct from C6b's reported CL3 DB
`91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`
(380 rows). No profile equivalence is inferred.

[c6c-source-profile.json](c6c-source-profile.json) has 17 selected public
source identities, 14 address-free area bounds, analysis-tool hashes,
21 shader identities grouped by semantic role and a package-recheck receipt
digest. Shader identities are hashes/profile metadata only. The terrain,
ordinary and river vertex/pixel semantics were checked across their
registered shader-model 4.0, 4.1 and 5.0 alternatives. Procedural examples
are bounded to the identified alternatives; the actual P2 binding is UNKNOWN.
All shader bytes/listings, decompiled code, native addresses, scripts,
copied game files and project databases remain private ignored artifacts.

## Area-to-rule ledger

| BINARY area | Bounded observation | Public rule / remaining request |
|---|---|---|
| UI-C6C-MESH | Shared six-vertex primitive, four terrain triangles; quad subset | TERRAIN-01/06; native edge coverage BASE |
| UI-C6C-TERRAIN-PLACEMENT | Normal terrain size/origin, grid inset, map-space UV | TERRAIN-02..05; PIPELINE-01 |
| UI-C6C-TERRAIN-LOADER | Terrain count/primitive and normal material path | TERRAIN-05; PIPELINE-04; live profile BASE |
| UI-C6C-MAPSHADER | Registered terrain/ordinary/river shader semantics | TERRAIN-01/04/06/08; PIPELINE-01..03; CAMERA-02 |
| UI-C6C-SPRITES | Feature/wonder/relief placement and conditional suppression | TERRAIN-06/07; PIPELINE-03; variants LAYERS |
| UI-C6C-RIVER | Atlas constants and supplied-cell quad; neighbor helpers incomplete | TERRAIN-08/09; LAYERS |
| UI-C6C-WRAP | Camera normalization, repeated strips and phase callback | TERRAIN-04; CAMERA-03; native phase CAMERA |
| UI-C6C-DRAW-ENTRY | Group state selection, constant upload and draw submission | PIPELINE-01/05/06; actual GPU state/order BASE |
| UI-C6C-SAMPLER | Normal sampler descriptor and ordinary view selection | PIPELINE-04; native view format BASE |
| UI-C6C-BLEND | Selected blend descriptor and alpha equation | PIPELINE-05; actual target BASE |
| UI-C6C-RASTER | Depth/stencil/raster defaults and multisample selection | PIPELINE-06; actual samples/resolve BASE |
| UI-C6C-PROCEDURAL | Border/route/occlusion consumers and supplied-input pixel outputs | PIPELINE-08; TERRAIN-10..12; LAYERS/FOG |
| UI-C6C-WORLD-CALIBRATION | Paired artwork/world affine coefficient calculation | CAMERA-04; loaded samples CAMERA |
| UI-C6C-CAMERA-LOAD | LookAt/CenterCamera wrappers and startup/transition candidates | CAMERA-06/07 UNKNOWN; BASE/CAMERA |

Inherited area IDs retain their definitions in `c6a-provenance.md`.
Each new rule row names its class and evidence; each vector names its rules,
evidence and immutable asset/source identity. New resolved rule totals are
18 BINARY, 2 CORPUS and 1 DATA. Seven new rows are UNKNOWN and are never
referenced by passing vectors.

Ghidra search labels were provisional. A candidate named for wonder loading
was actually a resource-list consumer; it was not used to prove a wonder
loader. A candidate startup label did not prove world-basis initialization.
The MapEditor UI/RiverWidget branch is not treated as fog. Stack/register
recovery in several decompilations was incomplete. Three requested interior
candidates were reported MISSING (material bind, packet creation and a depth
candidate); they are not counted as successful analysis. The state rules
come from the qualified surrounding initialization/consumer chain and
disassembly, not those missing candidates. Unresolved river/cache argument
recovery remains an explicit limit.

## Validation and claim boundaries

| Check | Result | What it establishes |
|---|---|---|
| `contract_vectors.py --suite sv` | PASS: 10 families, 435 vectors | Schema, rule references and candidate identities |
| `--suite sv --self-test` | PASS: 10 synthetic family sets, 26 rejections | Validator acceptance/rejection behavior |
| Default suite | PASS: 48 families, 1079 vectors | Existing schema/reference result unchanged |
| Default `--self-test` | PASS: 48 sets, 44 rejections | Existing validator behavior |
| `--suite 3d` | PASS: 8 families, 303 vectors | Existing 3d schema/reference result unchanged |
| `--suite 3d --self-test` | PASS: 8 sets, 27 rejections | Existing 3d validator behavior |
| Analytical vector check | PASS: 210 cases, 21 groups, ten each | Second formula calculation, geometry, sampling and roundtrip invariants |
| Original vector preservation | PASS: all 63 documents / 1607 vectors | 1079 default + 303 3d + 225 SV unchanged |
| Existing C6 documents | PASS: three headed appendices, original bytes retained | No prior rule/vector rewritten or deleted |
| Input preservation | PASS: 285 copied/original input hash pairs; 201 FPK entries | Selected inputs unchanged and asset identities matched |
| Source/size audit and `git diff --check` | PASS; largest new file 96,910 bytes in workspace | Authorized paths, no addresses/listings/assets; files below 1 MiB |
| C6d renderer execution | NOT RUN | No implementation PASS asserted |
| Native A6 execution, repeatability and pixels | NOT RUN / NOT VERIFIED | Capture blocked; no original-client conformance asserted |

Analytical checks were performed by the same analyst, not an independent
reviewer. They use a separately written calculation over the saved cases:
corner geometry from half/quarter extents, triangle areas and winding,
camera inverse/calibration roundtrips, wrap endpoints, atlas bounds,
bilinear repeat filtering, source-over RGB and additive alpha. The mixed
cap winding is retained under no-cull. Floating tolerances are explicit;
synthetic samples/targets do not imply native raster or color conversion.

The 435-vector set is 225 inherited plus 210 new. There are 95 C6 rule rows:
75 bounded resolved and 20 UNKNOWN, including the 28 new rows (21 resolved,
7 UNKNOWN). Old UNKNOWN rows stay intact where a new family resolves only
part of their request. `c6c-vector-coverage.json` records the computational
groups; the public validator change is five additive lines selecting the
three families and their source candidates. No client/host implementation,
asset loader or renderer changed.

## Gates, local delivery and limits

Initial free commit was 20,174.68 MiB and C: free was 43.1 GiB. Eight Ghidra
headless admissions were checked before launch; their minimum free commit
was 19,594.96875 MiB and minimum C: free was 42.9 GiB, above the required
6,144 MiB / 10 GiB thresholds. Every headless process used `MAXMEM=3G`.
The copied-project/package writes were admitted after disk checks. Memory
waits: **0**. Disk waits: **0**. No process was killed and no files were
deleted to make space. All headless processes completed; no monitor was
started or left running.

Local commit 1, `fff7fb0`, contains the contract, three families, source
profile, 210 vectors, coverage map, three addenda and additive validator
change. Local commit 2, `0e35183`, contains `c6d-handoff.md`. This provenance,
the minimal A6 plan and the own HANDOFF/REPORT updates form commit 3; its
final hash is recorded in the owner status. No push or merge was performed.

The worktree scope was `civ5-c6c`; the original `civ5` worktree remained
read-only except the specifically requested C6c pipeline status. Its `.env`
was never read. Installed game/mod/save files, fixtures, pins, reference
bundle and vp-src were not modified. Analysis tools were already installed;
no download occurred. The only host tracked edit is the explicitly requested
C6c REPORT section. HANDOFF's H1 remains line 1 unchanged. The final combined
contract/Ponytail self-review checked scope, provenance, missing-case claims
and the five-line validator change; it is not independent review.

**Terrain is drawable at a declared camera for qualified visible facts.
Native restored view, complete hidden terrain/history, route/river/border/
fog topology and pixel conformance remain bounded UNKNOWNs.**
