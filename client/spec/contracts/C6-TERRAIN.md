# C6-TERRAIN — C6c addendum, computational family

ANALYST under decision 14a. These are observable geometry and sampling rules,
not native implementation code. `C` is C6-HEX-02's artwork center; `P` is
artwork pan; `V` is the renderer viewport; `z>0`. Canonical plots satisfy
`0<=x<W, 0<=y<H`. A repeated X image has integer copy number `k` and
translation `D=(k*222*W,0)`; it retains the canonical plot identity.

Sources: [C6c contract](../c6c-contract.md), [identities](../c6c-source-profile.json),
[provenance](../c6c-provenance.md). BINARY rules are bounded to the pinned
DX11 executable and normal strategic overlay. Vector values are analytical
expectations, not native captures. Native picking is a separate UNKNOWN.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-TERRAIN-01 | BINARY | UI-C6C-MESH; UI-C6C-MAPSHADER | Normal terrain is six vertices and four triangles. In normalized bounding-box coordinates, ordered vertices are (1,.75),(0,.75),(1,.25),(0,.25),(.5,1),(.5,0); ordered triangle indices are (2,1,0),(3,1,2),(0,1,4),(2,3,5). This is a point-up/down hex, not a textured square. The vertex shader derives these coordinates from the shared primitive; no elevation enters this pass. |
| C6-TERRAIN-02 | BINARY | UI-C6C-TERRAIN-PLACEMENT | With grid off, size S=(222,256), origin O=C-(111,128), and artwork vertex A=O+D+Q*S for normalized vertex Q from rule 01. Screen vertex is V/2+z*(A-P). Vertical row step remains 192 and odd global rows shift 111 right. Use H, not H-1, in C. Terrain bounds and ordinary icon bounds have different X origins. |
| C6-TERRAIN-03 | BINARY | UI-C6C-TERRAIN-PLACEMENT | Grid-on normal terrain keeps the same center and lattice, but uses the stored float32 size (213.1199951171875,245.75999450683594) and adds inset (4.44000244140625,5.120002746582031) to the grid-off origin. These are approximately 96% dimensions, not a new neighbor spacing or evidence for an independent grid-line texture. Exact gap composition remains A6-C6C-LAYERS. |
| C6-TERRAIN-04 | BINARY | UI-C6C-TERRAIN-PLACEMENT; UI-C6C-MAPSHADER; UI-C6C-WRAP | Terrain UV is (A.x/256+phaseU,A.y/256), using the actual grid-off/on artwork vertex, including copy translation. Equivalently, UV scale=S/256 and UV origin=(O+D)/256+(phaseU,0). It is continuous map-space tiling, not UV 0..1 reset on each hex. Normal terrain has no per-plot rotation/random variant selector in this branch. phaseU is explicit state; its restored value is not established. |
| C6-TERRAIN-05 | BINARY | UI-C6C-TERRAIN-LOADER; UI-C6C-TERRAIN-PLACEMENT; UI-C6-ART-TABLE | Given an already qualified native terrain cache index, emit a tile only when index < min(loadedTerrainTextureCount,32); sentinel 255 and out-of-range indices emit none. The Terrain loader requests the four-triangle primitive. Asset selection remains the same-profile Terrain ArtDefineTag to ArtDefine_StrategicView join in C6-ART-02; runtime IDs cannot index a different DB profile. This rule does not authorize constructing a cache entry from hidden raw facts. |
| C6-TERRAIN-06 | BINARY | UI-C6C-SPRITES; UI-C6C-MESH; UI-C6C-MAPSHADER | Ordinary feature, natural-wonder and relief draws use a 256x256 quad with artwork origin C-(128,128)+D. Ordered normalized vertices are (1,1),(0,1),(1,0),(0,0), with triangles (2,1,0),(3,1,2); UV equals the normalized vertex. Their normal branch has no per-draw rotation or terrain UV repetition. Eligibility and the chosen feature/wonder texture are separate inputs. |
| C6-TERRAIN-07 | BINARY | UI-C6C-SPRITES; UI-C6-RELIEF | Enabled relief draws only for nonzero relief and when there is no valid natural-wonder cache index in the enabled wonder layer. An ordinary feature alone does not suppress relief. The validity limit comes from the selected wonder list, or the ordinary feature list when the native compatibility flag selects that list. Once eligible, hills use snow/tundra/default textures and mountains snow/default as C6-ART-04. This conditional rule does not infer which compatibility/list state was restored at P2. |
| C6-TERRAIN-08 | BINARY | UI-C6C-RIVER; UI-C6C-MAPSHADER; DATA sv-assets.json SV_Rivers.dds | A river draw with a supplied atlas cell (column 0..3,row 0..4) uses a 111x192 quad, ordinary two-triangle indices and SV_Rivers.dds (512x1024 in the pinned package). UV is ((u+column)*.25*.8671875,(v+row)*float32(.2)*.9375); conceptually a 111x192 subrectangle. The atlas occupies four columns and five rows, not a full uniformly divided 4x8 image. This establishes UV for a supplied cell, not the core-edge-to-cell/anchor mapping. |
| C6-TERRAIN-09 | UNKNOWN | A6-C6C-LAYERS, river cases | Resolve the river junction/endpoint/seam atlas selection and doubled-row anchor mapping from core edge facts. The inspected nonwrap/wrap helpers inspect multiple neighbors and boundary conditions; incomplete decompiler argument recovery is not a rule. Capture isolated edges, a bend, junction and map seam with plot IDs and post-VS vertices/UV. |
| C6-TERRAIN-10 | UNKNOWN | A6-C6C-LAYERS, route cases | Route dispatch consumes cached per-plot geometry and a color-only shader, not an ArtDefine route DDS. Road/rail connections, pillage/damage branches, widths, joins and bridges remain unresolved. Capture adjacent connected/disconnected roads and a rail segment, including their vertex/index buffers and branch state. |
| C6-TERRAIN-11 | UNKNOWN | A6-C6C-LAYERS, border cases | Border-related stages use six edge strips and supplementary corner pieces; a team-color branch samples generated team colors, while another uses a constant palette. Exact core ownership-to-edge masks, inner/outer side, joins, and overlap with fog are unresolved. Capture an isolated owned hex and a concave/convex border with owner/team identities and all relevant draws. |
| C6-TERRAIN-12 | UNKNOWN | A6-C6C-FOG | Native plot-cache state controls whether terrain/features exist and which occlusion branch is drawn. Static consumers do not establish cold-load remembered terrain/feature history, HexFOW conversion or complete fog-edge geometry. Capture visible, revealed-hidden and never-revealed neighboring plots before toggles; never fill missing player knowledge from full-world state. |

Computational groups: `mesh` (01/02), `grid` (03), `uv` (04),
`eligibility` (05), `sprite` (06), `relief` (07), `river-uv` (08), ten
vectors each. Formula vectors use double arithmetic with a 0.00001 artwork
unit / 0.000001 normalized-UV tolerance unless an exact integer is specified.
They do not claim float-instruction, texel-raster or pixel equivalence.
The supplied index order has mixed winding at one cap; C6-PIPELINE-06's
no-cull state retains all four triangles. Do not drop a cap by imposing
back-face culling while preserving these indices.

## C6e addendum

The earlier rules and vectors above remain historical, unchanged.
[C6-RIVERS](C6-RIVERS.md) resolves TERRAIN-09's edge/junction/atlas/anchor
computation; native GPU confirmation and missing knowledge remain explicit.
[C6-BORDERS](C6-BORDERS.md) resolves TERRAIN-11's owner masks, strips,
corners and owner colors. [C6-FOG](C6-FOG.md) resolves the bounded full-hex
occlusion and establishes the source-backed cold-load memory limit of
TERRAIN-12. [C6-ROUTES](C6-ROUTES.md) only narrows TERRAIN-10: colors and
the supplied-geometry consumer are resolved, mesh generation remains UNKNOWN.
[C6-GRID](C6-GRID.md) separates gap composition from the remaining clear/
coverage measurement. No old UNKNOWN is a new passing vector.
