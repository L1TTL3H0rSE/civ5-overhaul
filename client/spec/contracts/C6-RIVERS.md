# C6-RIVERS — C6e computational and provider rules

ANALYST under 14a. Applies to the pinned DX11 normal strategic river stage.
Sources and bounded areas: [C6e provenance](../c6e-provenance.md).
Vectors are analytical expectations, not native observations. `C`, `P`, `V`,
`z` and X-copy translation `D` retain C6-TERRAIN meanings. Floats allow
0.00001 artwork/screen units and 0.000001 UV; integer choices are exact.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-RIVERS-01 | BINARY | UI-C6E-RIVER-NEIGHBORS; UI-C6E-RIVER-CACHE; CORPUS ICvPlot1 river getters | A junction is `(x,j)`, with `r=floor(j/2)`. For even j its source plots A,B,C are `(x-(r&1),r)`, `(x-1,r-1)`, `(x,r-1)`; for odd j they are `(x-((r-1)&1),r-1)`, `(x-1,r)`, `(x,r)`. W, NW and NE below mean the core's IsWOfRiver, IsNWOfRiver and IsNEOfRiver booleans, not flow directions. Water means plot type OCEAN, not terrain-name matching. |
| C6-RIVERS-02 | BINARY | UI-C6E-RIVER-MASK; UI-C6E-RIVER-WRAP | Choose the atlas cell from the table below. An out-of-map source has no edge and is not water. At an X seam the immediate missing column -1 resolves to W-1, and W to 0 when WrapX is enabled; Y never wraps in these helpers. The helper also treats a source outside its supplied cache rectangle as absent. Preserve that rectangle as an input; do not silently substitute unknown player knowledge with absent edges. |
| C6-RIVERS-03 | BINARY | UI-C6E-RIVER-DRAW; UI-C6C-RIVER; UI-C6C-MAPSHADER | For a selected cell, the quad's artwork origin is `(222*x+73.5-111*t,192*(H-r)+126)+D`, where t=1 for j modulo 4 in {1,2}, otherwise 0. Size is (111,192). Screen positions are V/2+z*(artwork-P). Use the C6-TERRAIN-08 atlas UV, ordinary quad indices, RGBA sample and C6-PIPELINE state. The +1 X and -2 Y adjustments are included above. Grid does not inset river geometry. |
| C6-RIVERS-04 | BINARY | UI-C6E-RIVER-DRAW | For a nonempty cache rectangle [xmin,xmax) by [ymin,ymax), visit j=2*ymin through 2*ymax+1 in ascending order. Normally x=xmin..xmax inclusive; the first junction row omits xmax and the final (odd) row omits xmin. Only a nonempty selected cell emits a primitive. This enumerates junction sprites, not one sprite for each core edge. |
| C6-RIVERS-05 | CORPUS | C6-TERRAIN knowledge boundary; CvDllPlot.cpp river getters; CvPlot.h remembered fields | An edge booleans/water/cache-availability bundle must be qualified before these rules run. Visible qualified data is usable. Remembered owner/improvement/route do not supply remembered river or water state. An unavailable dependency is UNKNOWN, not false; omit that junction and count it separately. Rendering the 27 observed C6d edges therefore does not promise 27 sprites or qualify all neighboring inputs. |
| C6-RIVERS-06 | UNKNOWN | A6-C6E-GEOMETRY | Native GPU confirmation remains required for viewport cropping, boundary/corner coverage, atlas filtering and final composition. Capture a straight edge, bend, three-way junction, water endpoint and an X seam with source plot IDs, edge booleans, post-VS position/UV and draw order. No new fixture is required. |

The table is the complete interior selection function. For even j set
`a=A.NE,b=A.NW,c=B.W`; for odd j set `a=B.W,b=B.NW,c=C.NE`.
The word "water" tests the named plot only; unavailable out-of-map plots
are false. Omitted/unknown knowledge is governed by rule 05 before this table.

| abc | Even j cell (column,row) | Odd j cell (column,row) |
|---|---|---|
| 000 | none | none |
| 001 | A water ? (3,1) : (0,2) | B water ? (1,2) : (2,3) |
| 010 | B water ? (2,4) : (0,4) | C water ? (1,4) : (3,4) |
| 011 | (0,0) | (1,0) |
| 100 | C water ? (3,3) : (2,2) | A water ? (0,3) : (3,2) |
| 101 | (2,0) | (0,1) |
| 110 | (1,1) | (2,1) |
| 111 | (1,3) | (3,0) |

Computational groups: `neighbors`, `atlas`, `placement`, `enumeration`.
Provider group: `knowledge`. See [coverage](../c6e-vector-coverage.json).
Boundary vectors include missing A/B/C, both row parities, both X seams and
the actual supplied rectangle. Do not deduplicate by wrapped source plot:
distinct visible copies retain distinct geometry while sharing plot identity.
