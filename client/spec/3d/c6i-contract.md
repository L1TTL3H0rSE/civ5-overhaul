# C6i — normal 3D map rendering contract

**PARTIAL · ANALYST under 14a · renderer-agnostic. Implementers receive `client/spec` only.** This contract serves the stack selected by S1d; it does not select C++/D3D11 or Bevy. The target is the original Civ5 appearance, 1:1. Decision 93's enhanced graphics remain deferred.

All six requested areas have useful established subsets, but **0 of 6 are fully settled** under the strict definition “complete native behavior needed for that area.” In particular, the loaded terrain composition and the owner's non-bicubic mesh remain UNKNOWN. S2 can start the world/data/asset/visibility boundary immediately after S1d; a 1:1 terrain or image PASS must wait for those gates. Do not quietly replace them with the S1 synthetic relief.

The machine-readable entry is [c6i-map-render.json](c6i-map-render.json). It lists the family rules, provenance, per-terrain/feature/resource tables, parameters, catalog shards and their hashes. The consumer does not need analysis artifacts, an installed disassembler, or a renderer-specific package. Game asset bytes are not distributed here.

## Profile and evidence boundary

The audited DX11 executable hashes to `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`. The read-only owner T128 save hashes to `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`. C6h establishes 166×118, no X/Y wrap, native Z-up XY and seven Rome-area anchors. Their loaded ground Z remains null.

The current effective database hashes to `0e65f626fa4d588c9c10ba6c7ff503b2247c84007846a29b5f8bd10002ac27f7`; C6h used a different historical database. All nine C4j mod descriptors still match. These facts qualify the inventory, not a claim that the current cache or every package was used by the original T128 renderer.

`DATA` means an installed-file/database fact. `CORPUS` means an inherited contract or checked host projection; `CORPUS-public` identifies public VP core semantics. `BINARY` names a bounded renderer area and gives two independent derivations in the JSON rule. Re-exporting one function or reading its decompilation and assembly twice is not counted as independence. A parameter lacking that support stays `UNKNOWN` with a proposal. Candidate asset lists are not draw lists.

The captured owner INI requests `TerrainUseAdvancedGPU=0`, `BicubicTerrainTessellation=1`, terrain detail 3, tessellation 2 and water quality 2. The qualified native branches prevent bicubic terrain when advanced GPU is disabled. The INI's live admission and subsequent quality adjustments were not observed.

## Consumer data flow

Use qualified player knowledge → symbolic plot facts → C6h coordinates → qualified art-continent/material/piece candidates → loaded composition/mesh provider → draw layers. Preserve each stage's UNKNOWNs. A complete successful unrestricted observation can classify revelation; it cannot synthesize remembered terrain or the missing art continent. Asset lookup returns candidates plus a qualification, not an invented winner.

`c6i-assets-*.json` contains relative source aliases, names, sizes and SHA-256. `c6i-asset-requests-*.json` relates logical basenames to qualified mod/loose/packed candidates. `c6i-table-sources.json` lists hashed XML/SQL candidates and the actual effective DB identity; SQL was not replayed. The C4j import winner takes precedence where qualified, while ambiguous packed quality variants remain explicit. No files from the installed game need to enter git.

## Rule families

### C6-TERRAIN3D — Terrain surface and piece library

| Rule | Class | Evidence / proposal | Required behavior |
|---|---|---|---|
| C6-TERRAIN3D-01 | CORPUS | C6h native world contract; C6h owner map profile | Consume C6h Z-up world, global odd-row parity and padded height-raster basis. Owner T128 is 166 by 118 with neither axis wrapping. S1 radius-one Y-up coordinates are a separate preview convention. |
| C6-TERRAIN3D-02 | DATA | 300 installed piece CSVs and 1200 referenced DDS identities | A piece descriptor declares H, T1, H_BLEND and T_BLEND dependencies. Preserve descriptor version and dimensions: this inventory includes 4 by 4 and 10 by 10 descriptors. Descriptor dimensions are not mesh subdivisions. |
| C6-TERRAIN3D-03 | DATA | c6i-piece-library.json; C6I-TERRAIN-LIB | The installed compiled catalog contains 299 named entries, all matched to source descriptors. The extra loose missing_hex.csv is not in that catalog. Category, database terrain ID, material ID and art-continent ID are separate namespaces. |
| C6-TERRAIN3D-04 | CORPUS | C6h C6-WORLD-05 and numeric profile | For qualified C6h raw height samples, use unsigned low16 red times the inherited binary32 reciprocal of 255 times world Z scale. Raw source pieces do not establish the composed loaded sample, and the hover plane Z=12 does not establish ground height. |
| C6-TERRAIN3D-05 | BINARY | C6I-TERRAIN-TESS | The bicubic draw path requires both the effective advanced-GPU flag and bicubic flag. Disabling advanced GPU clears bicubic during settings normalization and selects another terrain draw path. The captured owner INI requests advanced GPU=0 and bicubic=1; its live reopening is unobserved. |
| C6-TERRAIN3D-06 | BINARY | C6I-TERRAIN-CUBIC | The bounded bicubic path evaluates a tensor product over sixteen source heights, using the four coefficient vectors in parameters.bicubic. This is a rectangular patch, not a fixed triangle fan per hex. Do not substitute a generic Catmull-Rom or S1 interpolation kernel. |
| C6-TERRAIN3D-07 | BINARY | C6I-TERRAIN-CUBIC | The qualified terrain hull stage uses sixteen input/output control points, a quad domain, integer partitioning, and counterclockwise triangle output. All four edge factors and both inside factors use one supplied factor. World-cell partition, supplied factor policy and fallback triangle mesh remain unresolved. |
| C6-TERRAIN3D-08 | UNKNOWN | C6I-TERRAIN-COMPOSE; A6-C6I-SURFACE | Piece choice, six-way neighborhood mask interpretation, random selection/seed, rotations, H/T1/H_BLEND/T_BLEND composition, feature/hill/wonder priority and loaded raster seams are not settled. No universal terrain/hill/mountain height or linear neighbor mix is authorized. |
| C6-TERRAIN3D-09 | UNKNOWN | C6I-TERRAIN-TESS; A6-C6I-MESH | The active owner cell partition, admitted sample/index steps, cell LOD, stitch strips and terrain detail mapping are not settled. Rules 11/12 establish bounded CPU grid arithmetic and connectivity, not the loaded owner mesh. A bicubic formula alone does not reproduce the owner profile with advanced GPU disabled. |
| C6-TERRAIN3D-10 | UNKNOWN | C6I-COAST; A6-C6I-COAST | Coast spline application to the composed landscape, beach masks, character interpolation and the relation of authored coast levels to world Z remain unsettled. |
| C6-TERRAIN3D-11 | BINARY | C6I-TERRAIN-CPUGRID | For a supplied rectangular raster extent W,H and positive integer sample step s, the CPU fallback allocates and fills Nx=floor((W+s-2)/s)+1 by Ny=floor((H+s-2)/s)+1 vertices. Axis samples are min(i*s,extent-1). This is a raster grid, not a fixed vertex count per hex; loaded extent, admission and seams remain gated. |
| C6-TERRAIN3D-12 | BINARY | C6I-TERRAIN-INDICES | For supplied vertex-grid dimensions and positive index step, use the alternating-column quad diagonals and six-column-block traversal specified in parameters.grid_indices. The CPU fallback worker and the separate shared grid-index generator agree. Index step and raster sampling step are distinct inputs at the consumer boundary; neither is inferred from a hex descriptor size. |

### C6-MATERIAL3D — Materials, light and atmosphere

| Rule | Class | Evidence / proposal | Required behavior |
|---|---|---|---|
| C6-MATERIAL3D-01 | DATA | two installed TerrainDef.csv tables | Look up material data by table identity, art continent and material ID. The eight columns preserve diffuse, heightmap, specmap, base dominance, texture scale and projection. NULL is absent, not a filename. Both 41-row tables are retained because their rows differ. |
| C6-MATERIAL3D-02 | DATA | TerrainDef.csv header and row values | Preserve authored texture_scale and projection values without substituting S1 tiling or PBR parameters. The header labels projection 0 horizontal and 1 vertical. A heightmap column is not proof of a tangent-space normal map. |
| C6-MATERIAL3D-03 | CORPUS | C4j VFS rules and fresh mod descriptor identities | Resolve an art request through the qualified C4j mod-import and eligible loose-mount rules. Record differing packed candidates as UNKNOWN when graphics package admission is unmeasured. An identical payload across packages settles bytes, not the physical winner. |
| C6-MATERIAL3D-04 | DATA | lighting and screen-map texture identities | Preserve Sunlight_*_Terrain, ShadowLight_*_Terrain and SpecScreenMap candidates with hashes and quality variants. These authored textures do not by themselves specify a sun direction, ambient intensity or color-space equation. |
| C6-MATERIAL3D-05 | UNKNOWN | C6I-MATERIAL-SHADERS; A6-C6I-MATERIAL | Native normal derivation, material weight normalization/dominance, scale-to-world UV transform, specular exponent/response, shadow filtering, light LUT coordinates, color correction and final blend space are unsettled. |
| C6-MATERIAL3D-06 | UNKNOWN | C6I-MATERIAL-LIGHT; A6-C6I-LIGHT | Default loaded sun direction/color, ambient contribution and their quality-dependent updates lack two independent qualified derivations. No map-lighting XML with these defaults was established; leader-light files are not substitutes. |
| C6-MATERIAL3D-07 | UNKNOWN | C6I-DISTANCE-FOG; A6-C6I-ATMOSPHERE | DistanceFog consumes FogColor/FogRamp candidates, but near/far distances, density units, height term and final blend equation are not established. Camera far clip is not an atmosphere distance. |

### C6-WATER3D — Coast, ocean and lake water

| Rule | Class | Evidence / proposal | Required behavior |
|---|---|---|---|
| C6-WATER3D-01 | DATA | CoastStyles.xml | Preserve each of the thirteen named coast styles and its separate HighBeach, LowBeach, Waterline and smoothing fields. Preserve 65535 sentinels as authored. A HighBeach value is not the water plane. |
| C6-WATER3D-02 | DATA | CoastStyles.xml character list; nine CoastCharacterSpline text assets | Character references address the declared ordered water/surf/beach list. The nine files are distinct dependencies; do not substitute a generic shore curve or convert the values to world units without the unresolved coast transform. |
| C6-WATER3D-03 | DATA | water, river and shoreline asset identities | The installed candidates include waterbumps16.lean, waterdepthcolor_new.dds, river_diffuse_new.dds, river_alpha_new.dds, riversmooth16.lean, riverrough_new16.lean and Wave_Coastline_ALL.dds. The binary water/shore areas locate consumers, but this asset list does not settle sampling or animation parameters. |
| C6-WATER3D-04 | CORPUS-public | CvPlot::isLake/updateWaterFlags; CvPlot::isWater | Water terrain classification and lake membership are different core facts. Lake is a cached landmass-derived property, not simply TERRAIN_COAST or a fake feature row. An unavailable lake provider remains unknown. |
| C6-WATER3D-05 | UNKNOWN | C6I-WATER; A6-C6I-WATER | Ocean/coast/lake surface elevation, depth-to-color/opacity, normal and reflection blend, animation periods/directions and quality selection are not fully derived. Do not treat an authored coast Waterline number as world water Z. |
| C6-WATER3D-06 | UNKNOWN | C6I-COAST; C6I-WATER; A6-C6I-FOAM | Foam strip placement, amplitude, phase, width, coast/lake suppression and river-mouth joins are unsettled even though a coastline wave texture and wave shader family exist. |

### C6-RIVERROAD3D — River edges, routes and bridges

| Rule | Class | Evidence / proposal | Required behavior |
|---|---|---|---|
| C6-RIVERROAD3D-01 | CORPUS-public | CvWorldBuilderMapLoader river conversion; CvPlot river setters and getters | Preserve IsWOfRiver, IsNWOfRiver and IsNEOfRiver presence separately from flow. In a map base record, masks 1/2/4 are presence, 8/16/32 select the opposite flow. A flow bit without presence creates no river. These property names do not directly name a west/northwest/northeast drawing edge. |
| C6-RIVERROAD3D-02 | DATA | RoadsandRails_new.gr2 model graph | The source route asset has eighteen named road/rail parts: regular, PL1..3, HB1..4 and Trade for each. Source model names and material dependencies are catalog facts; their raw bounds are not map widths. |
| C6-RIVERROAD3D-03 | DATA | Bridges.gr2 model graph | The bridge asset has six named Ancient/Industrial End1/Mid/End2 parts. Preserve its BuildingShader material declarations and texture dependencies. Placement, era choice and deck height remain unresolved. |
| C6-RIVERROAD3D-04 | DATA | decal_filenames.xml | Keep all ten parent decal groups and their entries. Main_Road priority=.7, Detail_Road=.6, Crops=.5, floodplain/riverbank=.4. Riverbank heightmaps name grey.dds. Child labels repeat across different parents; do not flatten them into a unique child-name map. These values do not prove painter order. |
| C6-RIVERROAD3D-05 | CORPUS | CL4/CL5 observation projection and observation_details.h; C6-FOG knowledge boundary | Version-2 current.river_edges exposes east=IsWOfRiver, southeast=IsNWOfRiver and southwest=IsNEOfRiver presence only, not flow; require successful coverage and boolean values. Hidden current is null. Remembered route is separate from current pillage and river topology. Unknown neighboring dependencies are not absent edges. The strategic-view atlas is not 3D geometry. |
| C6-RIVERROAD3D-06 | UNKNOWN | C6I-RIVERROAD; A6-C6I-RIVERROAD | Native edge-to-spline layout, river widths/depth/flow UVs, confluences, route center curves/widths, road/rail joining, terrain draping, pillage appearance and bridge crossings remain unsettled. |

### C6-FOG3D — Visibility and normal-view fog

| Rule | Class | Evidence / proposal | Required behavior |
|---|---|---|---|
| C6-FOG3D-01 | CORPUS-public | CvPlot::GetActiveFogOfWarMode; CvEnums.h FogOfWarModeTypes | For the active team with debug=false, unrevealed selects core UNEXPLORED=1; revealed and invisible selects NOVIS=2; revealed and visible selects OFF=0. Core, Lua-event and renderer-cache integers are separate domains. |
| C6-FOG3D-02 | CORPUS | CL4/CL5 player observation; C6-FOG-01/02/07 | Only a complete successful unrestricted viewer observation with map dimensions supports treating an omitted plot as unrevealed. A present hidden plot has current=null, retaining qualified remembered owner/improvement/route only. Version/coverage errors or restricted observer/terminal projections do not establish unexplored terrain. |
| C6-FOG3D-03 | DATA | FluidFOWSettings.xml | Keep all eighteen authored fog-particle parameters, including raw f-suffixed values. FogHeight=11, HeightVariation=50f and SpawnFrequency=22 do not establish world units or a frame/second conversion. Do not replace this cloud configuration with strategic-view alpha .6. |
| C6-FOG3D-04 | DATA | FogColor.csv; FogRamp and cloud texture identities | Distance fog RGB bytes are [146,182,243]. Cloud texture candidates and distance-fog ramp are different assets. RGB/255 is only normalized byte arithmetic here; color space and the rendered 3D fog blend remain unknown. |
| C6-FOG3D-05 | UNKNOWN | C6I-FOW; A6-C6I-FOW | Normal-view cloud mask construction, revealed-hidden darkening, soft frontier width, particle motion, quality branches, cache population and core-to-renderer state transitions are not fully qualified. |

### C6-FEATURE3D — Features, resources and per-plot asset candidates

| Rule | Class | Evidence / proposal | Required behavior |
|---|---|---|---|
| C6-FEATURE3D-01 | DATA | hashed effective Terrains/Features/Resources tables | Resolve IDs through this database snapshot and preserve symbolic type names. Feature/resource absence is separate from an art-tag lookup. Enumerate all primary/alt/heavy tags as candidates; database metadata does not select the native active variant. |
| C6-FEATURE3D-02 | DATA | ArtDefine_Landmarks effective rows | A catalog candidate join matches the requested ResourceType art tag exactly and preserves Era, State, Scale, ImprovementType, LayoutHandler, TerrainContour and Tech. It is not the native placement algorithm. ART_DEF_RESOURCE_ALL must not cause every joined generic improvement to be drawn on a plot. |
| C6-FEATURE3D-03 | DATA | declared FXSXML references and hashed candidate closure | For every candidate FXSXML preserve declared Mesh/Animation/Texture and other file references, then qualified VFS candidates and hashes. Missing authoring TGA/PSD/FTSXML references are unresolved declarations, not proof that runtime rendering fails. No unlisted filename is fabricated. |
| C6-FEATURE3D-04 | BINARY | C6I-FOREST-ART | The inspected forest/jungle arrays map art slots 0 and 4 to Europe, 1 America, 2 Asia, 3 Africa, using _2.gr2, _2.dds and overlay_*_2.dds names. Do not reuse the S1 old forest_europe.gr2 asset or assume the map name chooses art slot 4. |
| C6-FEATURE3D-05 | BINARY | C6I-FOREST-BATCH | The bounded nonnegative count input is rounded to a multiple of 90: float32 division by 90 via the stored reciprocal, then floor(value+.5), times 90. Forest placement and shader instance capacity independently use batches of 90. This is not ninety or 360 trees per plot. |
| C6-FEATURE3D-06 | DATA | forests.xml; eight forest/jungle _2 model graphs | Authored forest settings are random=360, gridded=0, num_tiles=4, overlay_alpha=.60, space_between=1.33. Each inspected forest _2 file has twelve meshes; each jungle _2 file has seventeen. Counts and authoring names do not establish per-plot density or camera-facing behavior. |
| C6-FEATURE3D-07 | DATA | IceSettings.xml and IceSettings_Low.xml | Preserve both ice configuration profiles. High/low FarSamples are 48/16, NearSamples 16/8 and LatticeVertsPerHex 12/8; other declared numeric fields remain in c6i-settings. These are ice-generation settings, not terrain tessellation defaults. |
| C6-FEATURE3D-08 | DATA | Resources and IconTextureAtlases | A resource UI icon candidate is determined by IconAtlas, PortraitIndex and a requested atlas IconSize. Index quotient/remainder gives the atlas row/column; do not use a UI icon as proof of the 3D resource model or enable icons contrary to user settings. |
| C6-FEATURE3D-09 | CORPUS-public | CvPlot::getResourceType(team); CL4/CL5 observer exclusion | Consume a team-qualified resource value. Core reveal rules include team/plot force-reveal and debug/observer paths, and barbarian-camp suppression; checking TechReveal alone is insufficient. Rendering must not call unrestricted getResourceType() to fill hidden or unavailable observations. |
| C6-FEATURE3D-10 | UNKNOWN | C6I-FOREST-ART; C6I-RIVERROAD; A6-C6I-FEATURES | Native forest/jungle random seed, placement/density/culling, marsh and floodplain path choice, oasis/wonder placement, resource alt/heavy selection, landmark snapshot layout and terrain contour application remain unsettled. |
| C6-FEATURE3D-11 | UNKNOWN | CvPlot::GetContinentType; CL4/CL5 observation fields; A6-C6I-ARTCONTINENT | The loaded owner per-plot art-continent provider is not present in the audited observation projection. Geographic continent, map filename and S1 explicit Europe selection do not supply it; the public core can change art continent for farm appearance. |

## Surface reconstruction boundary

The piece catalog covers all 300 loose descriptors and their 1200 H/T1/H_BLEND/T_BLEND DDS dependencies. The compiled library has 299 matching named records. Neither inventory establishes how a particular loaded plot chooses or rotates a piece. The masks and mesh/texture bytes remain in the installed assets; no original mask matrices, model vertices or shader bytecode are copied into this contract.

The bicubic basis is deliberately specified independently of any graphics API. With the four vectors in `parameters.bicubic`, compute `w(t)=A*t³+B*t²+C*t+D`, then the tensor product over the sixteen supplied heights. At t=0, weights are [0.125,0.75,0.125,0]; at t=0.5 they are [0.015625,0.484375,0.484375,0.015625]; at t=1 they are [0,0.125,0.75,0.125]. The basis preserves a constant height and has nonnegative weights on this domain. This does not supply the loaded samples or authorize changing the owner to the bicubic path.

Source H is an unsigned 16-bit channel in an authored four-channel DDS. C6h's raw-red arithmetic divides by 255 and applies the native scale; it is not UNORM16 division by 65535. The GPU terrain sample path uses a composed texture channel. Do not equate that channel with a source H channel without the missing composition contract. Hill and mountain shape comes from authored pieces and composition; there is no established per-terrain constant height table.

The CPU fallback has a separately qualified rectangular-grid slice. For extent W,H and sample step s, use the dimensions and clamped axis samples in `parameters.cpu_grid`; vertices are indexed with X fastest. Its allocator and scheduled worker independently establish that arithmetic. A separate shared index generator and the fallback worker establish `parameters.grid_indices`: traverse X in blocks of six index steps, Y within each block, then X within the block. Each quad uses one of two diagonals according to its positive starting column parity, retaining the stated triangle order. Sampling step and index step must remain explicit: this does not prove an owner mesh, a universal triangles-per-hex count, a seam policy, or the final world positions. The twenty synthetic grid vectors exercise rectangles, clipped last samples, odd/even columns, multiple blocks and sparse index steps without copying any asset mesh.

## Material and coast tables

The two 41-row TerrainDef tables disagree in meaningful places. For example, Europe's mountain-base scale/projection is .15/horizontal in the eligible Shared loose table, versus .1/vertical in the packed base table; marsh scale is .013 versus .007. Europe grass/plains/desert use .014, shallow sea .004. These are authored scale numbers, not yet a proved world-to-UV equation. Preserve optional specmap absence; `_H` is a height input, not an established normal texture.

CoastStyles keeps thirteen styles and nine ordered character files. Ordinary Grass uses HighBeach .2044, LowBeach .19226, Waterline .19836; Default differs at HighBeach .2244. Mountain uses .24/.18/.19; DefaultShallows .11/.09/.1. These values cannot yet be converted into loaded world elevations. Water uses separate surface, depth/color, normal, river and coastline-wave assets; a terrain coast material is not the whole water surface.

`c6i-settings.json` also preserves the forest, ice, fog and ten decal parent groups. The final Riverbank_EndCap2 child happens to be named Floodplains_01 in DATA; retain its parent group and actual riverbank textures. Do not repair authoring labels or infer priority as final draw order.

## Per-plot asset enumeration

1. Resolve observed terrain/feature/resource symbols against the qualified DB identity. Keep missing/current-null knowledge separate from “none.” Obtain art continent from a qualified provider; it is currently a gate.
2. Use the piece and material catalogs as candidate sets. The chosen piece, transformation, masks and composed raster remain explicit unresolved outputs until A6-C6I-SURFACE is satisfied.
3. Forest/jungle have a native specialized path with `_2` models, textures and overlays. Ice has procedural configuration. Marsh/floodplain FXSXML declarations and decal paths are both cataloged; their exact native path choice remains open. Oasis and wonders have exact-tag landmark candidates where the DB provides them.
4. For resource/landmark candidates preserve all primary/alt/heavy tags and row predicates. Select no heavy/alt variant merely from quantity or terrain name. Close each candidate FXSXML's declared references through the qualified asset-request map.
5. Route/bridge model parts and resource UI atlases remain distinct layers. Known raw mesh counts, authored scale and atlas indices do not settle world density, width, placement or the user's icon toggle.

The JSON tables cover every DB row in scope, including virtual resources with ART_DEF_RESOURCE_ALL and a resource tag with no matching landmark rows. A zero exact-tag join is recorded, not filled by a guessed model. Generic improvement rows are retained as candidates so the consumer can inspect their predicates; their presence never means all should be drawn.

## Visibility and S1/SV reuse

CL4/CL5's version-2 current projection supplies terrain, feature, team-qualified resource and river presence for visible plots. `current.river_edges` keys are `east`, `southeast`, `southwest`, wrapping IsWOfRiver, IsNWOfRiver, IsNEOfRiver respectively; flow is not exposed. Each getter must have successful coverage, not a null/absent value. Hidden plots retain only qualified remembered owner/improvement/route; current data is null. Omitted plots imply unrevealed only for a complete unrestricted successful projection. Completeness/unrestricted qualification in vectors is consumer context, not invented fields in the host JSON. Cold-load hidden terrain/feature history and art continent are not available from that interface. A full-world audit/save census is identity evidence, not a display authorization.

Reuse S1's bounded DDS/GR2/FPK reading contracts, map-table name resolution, explicit absent/error states and asset ownership discipline. Reuse C6h's world basis and projection contract. Reuse the SV's qualified logical state and core-edge identities. S1's radius-one Y-up scene, fixed subdivisions, synthetic heights, constant lighting and old forest sample do not define native terrain. SV's 222×192 geometry, river atlas, black unexplored mask and .6 darkening do not define normal 3D drawing.

The [handoff](c6i-handoff.md), [unresolved ledger](c6i-unresolved.md) and [provenance](c6i-provenance.md) provide build order and owner-assisted A6/RenderDoc proposals. No such measurement was run here. Steam remains elevated; the analyst neither launches it nor launches the game/engine.
