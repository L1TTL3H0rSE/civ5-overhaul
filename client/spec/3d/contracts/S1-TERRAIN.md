# S1-TERRAIN — selected piece assets and common relief

The installed TerrainModels package is not a ready-to-render ground mesh.
Its nine GR2 entries are forest/jungle models. Ground inputs are terrain-piece
CSV/DDS files, material tables and a packed terrain cache. Distinguish their
measured contents from the deliberately specified ground construction below.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| S1-TERRAIN-01 | DATA | TerrainModels.fpk directory; five selected CSV files | Use the five explicitly named Europe pieces below. Each CSV names H, T1, H_BLEND and T_BLEND DDS inputs, then a 4×4 mask matrix and a two-integer trailer. The grass-hill descriptor is version 4; the other four are version 3. |
| S1-TERRAIN-02 | DATA | Selected piece DDS headers and level-zero measurements | H maps are 128×128, numeric FourCC 36, four unsigned 16-bit components per texel. T1/H_BLEND/T_BLEND maps are BGRA8. Preserve metadata and mip counts. The red-channel extrema and samples are in vectors. |
| S1-TERRAIN-03 | DATA | Explicit Shared TerrainDef.csv, Europe rows | Europe table continent is 4: grass material ID 2, plains ID 27, mountain top ID 8 and mountain base ID 10 reference the four manifested diffuse textures. These are explicit rows, not inferred global package winners. |
| S1-TERRAIN-04 | DATA | forests.xml and forest_europe.gr2 | Forest configuration references continent-specific tree models; selected GR2 material names BaseSampler and forest_europe.dds. Native distribution/scaling is not inferred from this. The spike selects Object11 and three deterministic instances per forest plot. |
| S1-TERRAIN-05 | CORPUS | S1-CONVENTION, piece selection | Elevation 2 selects mountain regardless of grass/plains. Otherwise select grass or plains, with the hill variant for elevation 1. Europe art is an explicit scene choice; do not derive it from continent byte 2. |
| S1-TERRAIN-06 | CORPUS | S1-CONVENTION, relief equation below | Generate relief from the selected H map's red channel by the exact normalized, edge-faded rule below. This is a spike convention, not native height units, native piece positioning or native seam blending. |
| S1-TERRAIN-07 | CORPUS | S1-CONVENTION, normal/UV calculation below | Use bilinear level-zero height sampling with clamped endpoints, fixed finite differences for normals and the common hex subdivision. Both implementations must produce the supplied height/normal vectors. |
| S1-TERRAIN-08 | CORPUS | S1-CONVENTION, material blend below | Use the specified two-layer color blend from relief. T1 and native blend maps are measured/audited but do not select layers in the baseline. No backend-specific terrain material, noise or automatic tessellation may replace this rule. |
| S1-TERRAIN-09 | UNKNOWN | MEASURE-TERRAIN-COMPOSE | Native mask matching, piece anchoring/orientation, H units, T1 palette lookup, H_BLEND/T_BLEND semantics and TerrainPiecesLibrary.fxsb decoding remain unresolved. Inventory matching neighborhoods and decode that cache by area before claiming native composition. The identical relief convention closes this dependency for the spike only. |
| S1-TERRAIN-10 | UNKNOWN | MEASURE-TERRAIN-FULL | Rivers, roads, fog, coasts/water, LOD and native forest distribution need the later experiments below. None are silently simulated by a backend's default effect. |

## Inputs selected by name

Paths below are relative to `game/Assets/terrain/pieces/` and are fully hashed
in the manifest. Case and spaces are meaningful for the identity record.

| Kind | CSV | Center mask | H red min/max | Relief amplitude |
|---|---|---:|---|---:|
| grass | Grass/Europe/Grass 01.csv | 1 | 15300 / 15300 | 0.025 |
| grass_hill | Grass Hill/Europe/Grass_Hill_01.csv | 32 | 15163 / 32639 | 0.35 |
| plains | Plains/Europe/Plains 01.csv | 2 | 15300 / 15300 | 0.025 |
| plains_hill | Plains Hill/Europe/Plains Hill 01.csv | 64 | 15163 / 32639 | 0.35 |
| mountain | Mountain/Europe/Euro_Moun_1_1.csv | 1024 | 15163 / 62965 | 0.95 |

Parse CSV with comma separators and trim whitespace/empty trailing fields.
The first nonempty row is version, the next four contain dependency names,
the next dimensions, then four mask rows, then the trailer. Do not treat masks
as world positions. Other mask bits and the native trailer meaning stay opaque.

Numeric DDS FourCC 36 is the existing C1 A16B16G16R16 storage case. Read each
little-endian R,G,B,A word in that order. For this convention only R is sampled;
do not reinterpret it as binary16. This storage/normalization choice does not
establish the game's eventual height scale. T1 and blend-map bytes are not
shader executable code. The selected terrain has no FXSXML that supplies a
ground shader: the forest's material is embedded in GR2; ground references
come from CSV/table/cache data.

## Common height and normal equation

For local hex position (x,z), let
`rho=max(2*abs(x)/sqrt(3), abs(z+x/sqrt(3)), abs(z−x/sqrt(3)))`.
For rho≥1, height is zero. Otherwise map to
`u=x/sqrt(3)+0.5, v=z/2+0.5`, clamp each to [0,1], and bilinearly sample the
128×128 red integers at `(127*u,127*v)`. This is endpoint interpolation,
not a GPU sampler's half-texel convention. Let r be that value and lo/hi the
level-zero extrema. Set hnorm=0 when hi=lo; otherwise hnorm=(r−lo)/(hi−lo).
Height is `amplitude*hnorm*(1−rho^4)`.

With epsilon=1/1024 world unit, compute centered derivatives of that same
height function in x and z. Normal is normalize(−dh/dx,1,−dh/dz). The extension
outside the hex remains zero for those samples. This deliberately keeps
boundary positions coincident, while its normals can have visible seams.
Do not smooth those seams in only one implementation.

The shader receives interpolated relief `h/amplitude` and UV from the vertices.
Smoothstep(a,b,v) means q=clamp((v−a)/(b−a),0,1), then q²*(3−2q).

| Kind | Primary color texture | Secondary color texture | Secondary weight |
|---|---|---|---|
| grass / plains | matching grass / plains diffuse | same texture | 0 |
| grass_hill / plains_hill | matching grass / plains diffuse | mountain base diffuse | 0.35*smoothstep(0.2,0.8,relief) |
| mountain | mountain base diffuse | mountain top diffuse | smoothstep(0.35,0.8,relief) |

Both color layers use local UV multiplied by two, repeat addressing, bilinear
filtering and explicit mip level zero. Blend the sampled normalized RGB values
before common lighting. All texture names resolve to the manifest's exact
DX9/TerrainTextures.fpk entries; the folder name does not prescribe D3D9.

## Later full-map measurements

| Unresolved area | Required next inputs/experiment | Held identical in S1 |
|---|---|---|
| Native terrain assembly | Correlate CSV masks, cache records and 3×3/4×4 plot neighborhoods; static constructor/consumer areas, then authorized resource/geometry capture | Prescribed per-plot height geometry and fixed Europe materials |
| Rivers | Plot presence/flow flags, river LEAN assets, junction/coast samples; capture generated strip geometry, UVs and material state | No river geometry; chosen crop has no river bits |
| Roads/rail/improvements | Route/improvement tables, junction mesh choices and overlay depth/material observations | None instantiated; decode of base plots alone does not provide routes |
| Fog/reveal | Known/revealed/visible boundaries and transition samples; capture mask dimensions, update cost, blend and occlusion policy | Fully visible, no fog resource or postprocess |
| Water/coasts | Coast style/spline XML, water/river/ice LEAN textures, depth/reflection and shoreline samples | Land-only crop, no water plane or engine water default |
| LOD/culling | Fixed camera path and resource/triangle/draw traces at distance thresholds; include vegetation and animated bounds | Fixed N=16, no distance LOD; off-frustum culling policy is reported separately |
| Forest distribution | Seed/plot-to-tree placement, variant choice, scale, billboard and alpha state from real captures | Three Object11 instances at specified positions/yaws |

These are measurement proposals, not instructions for S1a to launch the game.
Full-map readiness must retain these UNKNOWNs after a successful stack spike.
