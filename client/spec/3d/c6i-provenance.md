# C6i — evidence, provenance and validation

**ANALYST under 14a; implementers receive `client/spec` only.** Work began on `codex/C6i` from launch main HEAD `08b6075aaad74f6065c97fa8cd9e49edb8ac1031`. This is a renderer-agnostic contract for the original Civ5 appearance, not an S1d stack choice or an enhanced-graphics implementation. CL10 host implementation was left untouched.

The result is **PARTIAL: 0 of 6 areas fully settled; 47 rules, 185 vectors**. There are 35 established bounded rules and 12 UNKNOWN groups. The classes are 5 CORPUS, 4 CORPUS-public, 19 DATA, 7 BINARY and 12 UNKNOWN. “Settled area” requires its complete requested native behavior; catalog coverage or one numeric subrule is insufficient.

## Source identity and order

Corpus and DATA were inspected before renderer analysis. Required C6h world/height/camera material, S1 scene and measurement contracts, C6 strategic-view terrain/rivers/fog contracts, C4j VFS winners, the C6h/S1b/S1c report sections and the plan/brief restrictions supplied the starting boundaries. Public VP source and the actual host observation declarations were read for core semantics, not changed or executed.

| Source | Identity / scope |
|---|---|
| DX11 executable | SHA-256 `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`; static copied input only |
| Owner T128 save copy | SHA-256 `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`; read-only identity, inherited C6h census/anchors |
| EuroGiant map | SHA-256 `cef5c38ba72832794fc33b38c45a10e9d6cedbd336e81066f49eb0a0f5c6a033`; map name does not select art continent |
| Current effective Civ5DebugDatabase | SHA-256 `0e65f626fa4d588c9c10ba6c7ff503b2247c84007846a29b5f8bd10002ac27f7`; opened read-only and identity rechecked |
| C6h historical effective DB | SHA-256 `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`; deliberately not conflated with the current cache |
| Installed mods | All nine descriptor identities match the inherited C4j inventory; descriptor presence does not activate a mod or override C4t's IGE exclusion |
| Public core | CvPlot, CvDllPlot, CvInfos, CvWorldBuilderMapLoader and CvEnums source identities are in the asset-identity catalogs |
| Observation projection | Hashed `observation.h` and `observation_details.h`; actual version-2 river keys verified as east/southeast/southwest presence only |

Source aliases are `game/`, `mods/`, `owner/`, `save/`, `vp-src/` and `corpus/`. A packed member uses `container::member`. They identify provenance and are not platform-specific loader paths. Every asset identity records its raw source byte count and SHA-256. Repository catalog digests use UTF-8 with CRLF normalized to LF, so Git line-ending conversion does not invalidate them. That normalization never changes the meaning of an original asset hash.

## DATA coverage

The read-only inventory indexed **147 FPK containers and 30,557 entries**. This is an inventory denominator, not a claim that every installed entry was semantically decoded. Published closure contains **4,121 file identities and 2,273 logical asset requests**, including the trigger correction and eighteen-model supplement below. No original game asset bytes are included in the commits.

| Catalog | Established content | Limit |
|---|---|---|
| [Manifest](c6i-map-render.json) | All 9 terrain, 25 feature and 57 resource rows, owner profile, parameters, rules and catalog inventory | Current effective DB is not proof of the loaded T128 graphics cache |
| `c6i-terrain-pieces-*.json` | 300 descriptors; 189 version 3 and 111 version 4; 149 at 4×4 and 151 at 10×10; 1,200 H/T1/H_BLEND/T_BLEND dependencies | Descriptor dimensions are not tessellation counts; no original masks are copied |
| [Compiled piece catalog](c6i-piece-library.json) | 299 names matched to source descriptors, category names and art slots | Loose missing_hex.csv is not in the compiled list; selection/layout stays unresolved |
| [Materials](c6i-materials.json) | Two independently identified 41-row TerrainDef tables and their authored columns | A candidate/eligible table is not an observed graphics-package winner |
| [Settings](c6i-settings.json) | Thirteen coast styles, nine character files, forest settings, eighteen fluid-fog settings, two ice profiles, ten decal parent groups, distance-fog RGB | Raw units are retained where world/time interpretation is unknown |
| [Landmarks](c6i-landmarks-01.json) | 631 scoped candidate rows from 667 effective ArtDefine_Landmarks rows | Exact-tag joins retain predicates; ART_DEF_RESOURCE_ALL does not draw all generic improvements |
| `c6i-dependencies-*.json` | 533 FXSXML declarations and their referenced files | Sixteen unresolved asset requests remain explicit; authoring references need not be runtime requirements |
| [Model metadata](c6i-models.json) | Ten model graphs: eight forest/jungle `_2` variants, roads/railroads and bridges; names, mesh counts and material references | No vertices, animation curves or original mesh data are distributed; bounds do not establish world widths |
| [Resource icons](c6i-resource-icons.json) | Twenty-four relevant atlas rows and texture identities | UI atlases are separate from 3D models and icon-toggle state |
| [Table source candidates](c6i-table-sources.json) | 101 hashed XML/SQL candidates plus the actual effective DB identity | SQL was not replayed; candidate files do not prove effective execution order |
| [Shader identities](c6i-shader-identities.json) | 187 registered map-related shader identities/profiles and family labels | No shader bytecode/assembly is published; registration is not an observed active draw |

The request catalogs preserve C4j-qualified mod/loose candidates and packed ambiguities. An identical hash across containers establishes payload identity, not the selected physical container. Unbound guessed filenames were excluded from the published request closure. No guessed asset fills the resource tag that has no exact landmark match.

### 20 October: S2b loose-trigger correction

S2b Q4 exposed three existing requests whose exact files were omitted by the original loose-game extension filter:
`FX_Triggers_Bison_PL.ftsxml`, `FX_Triggers_PL_IND_Stone_Quarry.ftsxml` and
`FX_Triggers_Plantation_MID_Cocoa_PIL.ftsxml`. Their raw byte identities under `game/Assets/DLC/Shared/Buildings/`
are now cataloged. The request set and existing FXSXML declarations are unchanged. Loose mod triggers were
already cataloged through mod imports; this was not an absence of every loose `.ftsxml`.

The fresh installed-name inventory, including FPK tables and mods, gives one exact candidate for each of these
three keys. Shared's package descriptor and the existing C4j profile qualify the loose winner; graphics-loader
admission remains conditional. The fourth unresolved trigger request, `FX_Triggers_Resource_Whale_Breach.ftsxml`,
has no exact installed candidate and remains unresolved. No alias, native loading result or effect playback is inferred.

The same extension filter also omitted the loose `FX_Triggers_PL_MED_Trading_Post.ftsxml` candidate from an
already-resolved request. Its packed candidate is retained, and their bytes are identical. The request now
records both physical candidates and the C4j-qualified loose winner with the same conditional loader admission.
Equal payloads do not prove which physical file the original opened. Other installed trigger keys without an
existing catalog request are outside this correction.

The unchanged S2b run now resolves five references in the requesting declarations used by its T128 G03 set:
**20 unresolved requests instead of 23**. A separate catalog-reader check covers all six declaring files, including
Kuna outside that run's G03 set, for the three newly resolved keys; Trading Post is also outside that G03 set.
The 18 top-level model gaps remain. Knowledge, DB rows, improvement/route
candidates, generation/wrap and G02 negative cases are unchanged; S2a's asset result is semantically unchanged.
Both existing S2 test suites pass with the real staged client DB, including A07. This is catalog-to-consumer
verification; native and visual acceptance remain NOT RUN. No DB profile, captured height or selection rule changed.

### 20 October: the eighteen model closures requested by S2b

The next supplement follows the eighteen top-level requests left by the actual G03 consumer: six farm models,
six generic hill-mine models and six sugar-plantation models. Each exact FXSXML is present in
`game/Resource/Common/ImprovementModels.fpk`. Their 247 authored file declarations reference 106 distinct keys;
81 were already cataloged. The eighteen models and 25 new dependency keys add 43 requests and hashed identities.
The three new shards contain metadata only; existing shards and request results are unchanged.

The pinned client DB (`91a08161…`) and the preserved export of C6i's historical DB (`0e65f626…`) have identical
multisets of all nine S2 landmark fields: 667 rows, including duplicate counts, with no float32 normalization
needed. Reapplying C6i's original ResourceType filter reproduces its 631 published rows and row IDs. Thus these
gaps came from the catalog's scoped seed set. This is equality of that table projection, not interchangeability
of the whole databases; today's cache is not substituted for the historical source. No DB profile, landmark
row, row ID or effective selection rule is changed by the supplement.

All 43 new keys have one exact installed packed candidate and no loose or imported alternative. Live package
admission remains unmeasured. Existing multiple-package requests retain their ambiguity: the two identical-payload
environment textures and the differing-payload irradiance texture keep `winner: null`. No alias is introduced.

The full unchanged S2b command reproduces the independently reviewed G03/A07 result: all eighteen top-level gaps
close, G03's unresolved count falls from 20 to 2, and A07 has 23 closed rows out of the same 36 excluded rows.
The thirteen remaining rows are unchanged. G03 still lacks the whale breach trigger and pillaged olive texture;
the Gibraltar heightmap and Uluru PSD negative cases also remain unchanged. Knowledge, S2a asset semantics,
generation/wrap, installed names, improvement/route joins and unchosen-row annotations are preserved.

**Offline integration accepted, 21 October:** the implementation owner applied the bounded Farm1/A07
expectation update in `client/s2/test_s2b.py`. Combined main `791f2fd880f434e546c4afdad9e2fb0e36ae0b93`
passed all 20 S2 consumer tests without skips against staged DB SHA-256
`91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`, plus all 67 required integration commands.
The wider checks retain their existing skips and one expected failure; the receipt records these separately.
Evidence: `E:\civ5-catalog-20261020\model-final-20261021-130520\acceptance.json`, SHA-256
`e11e27aa0a8b23e9a58cc8417678fa85205cae31798e6ac1037de91e13a08d4e`.
The previous full S2b CLI result was not rerun in this round; its applicability was checked against unchanged
source/catalog/DB pins, apart from the exact owner-applied test expectation update. Source review, standalone
validation and actual offline consumer acceptance are complete. Native row selection, art binding, effect
playback and visual acceptance remain open.

## Static analysis by area

Only static renderer/data areas were examined. Branches, call cleanup and shader bindings were checked against instruction-level evidence in private storage. No addresses, binary layout offsets, disassembly or decompiled code enter `client/spec`. Public algorithms are bounded independent descriptions and analytical examples.

| Area ID | Evidence inspected | Result and remaining boundary |
|---|---|---|
| C6I-TERRAIN-LIB | Descriptor loader, compiled-library reader/writer, category tables and source descriptors | Catalog identity and namespaces established; piece selection remains UNKNOWN |
| C6I-TERRAIN-COMPOSE | Plot/mask preparation, piece accumulation, raster storage and compressed input decoders | Pipeline located; rotation, random state, priority, source interpretation and full composition not independently qualified |
| C6I-TERRAIN-TESS | Settings normalization and independent cell draw/submission paths | Advanced-GPU/bicubic gate established; actual admitted owner mesh/LOD remains UNKNOWN |
| C6I-TERRAIN-CUBIC | CPU constant producer, registered domain stage and two hull-stage variants | Exact bounded coefficient basis and sixteen-point quad patch properties established |
| C6I-TERRAIN-CPUGRID | Fallback allocation and separate scheduled vertex worker | Grid dimensions and clamped axis samples established for supplied extent and step |
| C6I-TERRAIN-INDICES | Fallback inline emitter and independent shared grid-index generator | Column parity, triangle order, clipped corners and six-column traversal established for supplied grid/step |
| C6I-COAST | Coast DATA, character dependencies, mask generation and coast consumers | Authored values established; native interpolation and world conversion UNKNOWN |
| C6I-MATERIAL-SHADERS | TerrainDef reader, material registration, constant producer and shader families | Authored maps/scale/projection established; full native blend/UV/normal/specular path UNKNOWN |
| C6I-MATERIAL-LIGHT / C6I-DISTANCE-FOG | World-light constants, terrain light textures and distance-fog consumer | Sources identified; default map sun/ambient and distance equation UNKNOWN |
| C6I-WATER | Water/river resource initialization, water and wave shader constructors | Texture identities and families identified; plane, opacity, animation and foam rules UNKNOWN |
| C6I-RIVERROAD | River shader family, route model loader, model graphs and decal hierarchy | Models/materials/parts and core logical topology established; world curves/joins/widths UNKNOWN |
| C6I-FOW | Fluid/distance-fog areas, cloud assets and core fog method | Core knowledge states and DATA established; normal-view renderer/cache transitions UNKNOWN |
| C6I-FOREST-ART | Specialized arrays, independent loading loops and actual `_2` model graphs | Five art-slot mappings and candidate assets established; loaded art-continent provider and placement UNKNOWN |
| C6I-FOREST-BATCH | XML count reader, separate placement builder and forest shader capacity | Bounded nearest-90 count arithmetic established; per-plot density UNKNOWN |
| C6I-SHADER-REGISTRY | Class registrations, separate table consumer and DXBC profile validation | Address-free shader identities published; no general shading equation inferred from a name |

## Independent derivations for the seven BINARY rules

| Rule | First derivation | Independent derivation |
|---|---|---|
| C6-TERRAIN3D-05 | Settings normalization clears bicubic when advanced GPU is disabled | Cell draw selects the corresponding non-bicubic buffer/path |
| C6-TERRAIN3D-06 | CPU terrain constant producer supplies four coefficient vectors | Registered domain shader consumes those vectors over sixteen control points |
| C6-TERRAIN3D-07 | Two registered hull variants agree on domain, control points and six supplied factors | Independent patch preparation and domain-stage inputs agree on the sixteen-point patch |
| C6-TERRAIN3D-11 | CPU allocator computes vertex-grid capacity from supplied extent and step | Scheduled worker independently recomputes dimensions and clamps each final axis sample |
| C6-TERRAIN3D-12 | CPU fallback contains its own inline quad/triangle emitter | Separate shared grid-index generator uses the same corner, parity and block rules |
| C6-FEATURE3D-04 | Forest/jungle arrays initialize model/texture/overlay names by art slot | Independent loading loops consume all five slots; installed model graphs verify the payload names |
| C6-FEATURE3D-05 | XML count processing uses the stored float32 reciprocal and nearest-90 rounding | Separate placement builder and shader array independently use ninety-instance batches |

For the bicubic basis, a midpoint recomputation confirmed `[.015625,.484375,.484375,.015625]`; no negative Catmull-Rom lobe was assumed. Both CPU and shader evidence were checked before publishing the coefficients. For the CPU grid, analytical vertices/indices use supplied inputs and cannot identify the loaded owner's cell partition or active steps.

## Exclusions and tool limits

Ghidra **11.0.3** was used with Java 17, `MAXMEM=3G`, on a copied inherited project. The copied executable identity was checked by the export script. **29 headless batches** were recorded, including exploratory/no-result batches and a local project-only analysis fixup. The count is tool usage, not a completeness score. There are 115 private assembly exports, including excluded candidates; only the bounded facts above are promoted.

The first scan argument attempt, empty scans/xrefs and missing function candidates were not treated as evidence. Several nearest-padding function guesses were unrelated helpers or settings routines, so their provisional labels were rejected. A shader-table starting assumption was corrected and the final registry was revalidated against the consumer and DXBC profiles; the earlier output is not public evidence. One decompilation timed out while its static assembly remained available. Incorrect recovered call/stack information and a logarithm decompilation were not accepted as numeric rules. Re-exporting the same function did not count as a second derivation.

At the terrain selection's opaque indirect boundary, analysis stopped; no CEG/protection exploration, patching or execution followed. No full mesh algorithm, lighting model or density rule was inferred from a plausible function name.

**REA native queries: 0.** The registered wrapper pointed to a different Ghidra version/heap setting and scratch storage outside this task's permitted analysis junction. The exposed open operation did not offer a per-session scratch/heap override. The wrapper, registration and environment were left unchanged. Ghidra 11 on the permitted junction supplied the static work instead. `get_evidence_bundle` returned an empty complete bundle, which was saved before `close_binary`; close returned no active target. These two lifecycle calls provide no native-analysis evidence.

The private evidence inventory at this stage contains 360 hashed records and has SHA-256 `484cb537ccf98352239af7a0b092b25077b51bffb07e60ed3edcbf0b2c664892`. It is retained with ignored analyst artifacts, not required by implementers. Later verification/status files are outside that particular snapshot's hash scope.

## Resource gates and isolation

All copied projects, samples, logs, extracted shader/model analysis and large artifacts were placed on the verified E: analysis junction. The Ghidra installation and earlier worktrees were read-only. **36 resource-gate records, zero failed gates, zero waits.** At the recorded checks the minimum free commit was **19,803.703125 MiB**, C: free **113.629684 GiB**, E: free **441.198803 GiB**. These exceed the required 8,192 MiB commit, 30 GiB C: and 100 GiB E: thresholds. No 60-second wait was necessary.

No monitor process was started. No process was killed. No new D: content, downloads, npm/npx, game/engine launches, live-memory reads, dynamic REA calls, installed-game/mod/save/DB edits, fixture/pin/reference updates, push or merge occurred. The only intended write in the read-only main worktree is the explicitly requested C6i pipeline status file. All implementation changes are confined to the additive contract-vector tool; host engine code is unchanged.

## Validation and interpretation

| Suite | Families | Vectors | Self-test |
|---|---:|---:|---|
| c2 | 67 | 1840 | PASS |
| 3d | 8 | 303 | PASS |
| sv | 18 | 1068 | PASS |
| m4 | 9 | 191 | PASS |
| c5c | 7 | 200 | PASS |
| c4l | 8 | 222 | PASS |
| c6h | 3 | 141 | PASS |
| c5e | 5 | 112 | PASS |
| c4o | 7 | 347 | PASS |
| c7c | 8 | 277 | PASS |
| c4q | 7 | 152 | PASS |
| c4s | 3 | 141 | PASS |
| c6i | 6 | 185 | PASS |

All **150 inherited vector files, 4,994 vectors**, remain byte-identical to the pre-work baseline. C6i family counts are terrain 62, materials 15, water 17, rivers/routes 25, FOW 16 and features/resources 50. Every established group has at least three vectors; every family has at least ten. UNKNOWNs are not converted into passing behavior vectors; [the ledger](c6i-unresolved.md) gives at least three proposed cases per unresolved group.

The C6i validator checks schema, rule/provenance agreement, catalog inventory and canonical digests, asset references, coverage counts, required independent derivations and UNKNOWN proposals. It recomputes **58 bounded arithmetic cases**: CPU grid, index connectivity, bicubic weights/patches, forest batch counts, core fog and atlas cells. Its self-test covers six synthetic family sets, 49 schema rejection cases, seven arithmetic examples and seven incorrect-result rejections. The remaining DATA examples are declarations/reference checks, not a rendering simulation.

All new files are below 1 MiB; the largest catalog is 647,241 bytes. Whitespace and public-content scans passed. Ponytail self-review kept the validator isolated and additive, without refactoring inherited suites. This is self-review, not independent visual acceptance. No renderer/native pixel comparison was run, so 1:1 rendering remains NOT RUN and the unresolved areas remain PARTIAL.
