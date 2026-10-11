# C6-BORDERS — C6e computational and provider rules

ANALYST under 14a. Normal ownership borders; the constant-palette overlay
border is a different stage. Sources: [provenance](../c6e-provenance.md).
`C`, `D`, `P`, `V`, `z` follow C6-TERRAIN. All data below is a numeric
geometry contract derived from the bounded consumer, not a copied mesh asset.
Vectors allow 0.00001 position and 0.000001 color error; masks are exact.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-BORDERS-01 | BINARY | UI-C6E-HEX-NEIGHBORS; UI-C6E-OWNER-MASK | Let e=1 for even y, else 0, and o=1-e. Bits 1,2,4,8,16,32 compare current owner with neighbors `(x+o,y-1)`, `(x+1,y)`, `(x+o,y+1)`, `(x-e,y+1)`, `(x-1,y)`, `(x-e,y-1)` respectively. Set a bit when owners differ or the neighbor is outside the supplied cache rectangle. With WrapX, immediate -1/W neighbors use the opposite map column cache; Y is bounded. Compare player owners, not teams. An unowned current plot emits no owner-border draw. |
| C6-BORDERS-02 | BINARY | UI-C6E-BORDER-DRAW; UI-C6E-BORDER-MESH | Emit one two-triangle strip for each set bit, ascending bit order. Emit corner pieces K0..K5 with predicates `!b1&&b32`, `!b1&&b2`, `!b2&&b1`, `!b2&&b4`, `!b32&&b16`, `!b32&&b1`. For an unexplored cached plot at x=W-1 suppress K0..K3; at x=0 suppress K4..K5. These are consumer predicates, not permission to reveal hidden ownership. See the numeric geometry table. |
| C6-BORDERS-03 | BINARY | UI-C6E-BORDER-MESH; UI-C6E-BORDER-SHADER | Each normalized vertex Q is placed at `C-(111,128)+D+Q*(222,256)`, then transformed to screen. Grid does not shrink the border. Outer strip vertices carry edgeCoordinate=0, inner vertices and supplemental corner vertices carry 1. Across each triangle interpolate that scalar; <=.3 uses color A with alpha 1, otherwise color B with alpha `1.42-1.4*edgeCoordinate`. Use the generated owner palette and C6-PIPELINE blend/state. |
| C6-BORDERS-04 | BINARY | UI-C6E-PLAYER-COLORS; UI-C6E-PALETTE; CORPUS ICvPlayer1/ICvPlayerColorInfo1/ICvColorInfo1 | Resolve the player's current PlayerColor choice, then PlayerColors.PrimaryColor and SecondaryColor into Colors in that same DB. Major players use A=Primary,B=Secondary; minor players swap A/B. Civilization.DefaultPlayerColor alone is not the runtime choice. The palette has 256 RGBA8 entries: player p in [0,127] at p and p+128; RGB bytes truncate float32(component*255), alpha=255. Supported components are finite [0,1]. No modulo owner aliasing. Missing provider/color rows are unavailable, not another civilization's color. |
| C6-BORDERS-05 | CORPUS | CvPlot.cpp getRevealedOwner/setRevealed; CvPlot.h | Hidden owner comparison may use active-team remembered owners when every required owner is available under the same knowledge policy. Do not compare against raw current neighbor owners. Out-of-map, known unowned, and unavailable are distinct states; only the first two can be supplied as absent/unowned to rule 01. Missing neighbor knowledge prevents that mask from being qualified. |
| C6-BORDERS-06 | UNKNOWN | A6-C6E-GEOMETRY; A6-C6E-BASE | Actual GPU strip overlap/order, coverage at three owners and a fog frontier, selected palette SRV/sampler format and target color space require capture. The arithmetic rules do not certify pixel equality or hidden-owner cache restoration. |

For each strip n=0..5, outer and inner normalized vertices are the following
pairs. Its indices are `(2n,2n+1,2m),(2m+1,2m,2n+1)`, m=(n+1) mod 6.
Strip n corresponds to bit 2^n. These are already transformed from the native
primitive's vertical parameter; do not apply a second Y normalization.

| n | Outer Q | Inner Q |
|---|---|---|
| 0 | (.5,1) | (.5,.9) |
| 1 | (1,.75) | (.9,.7) |
| 2 | (1,.25) | (.9,.3) |
| 3 | (.5,0) | (.5,.1) |
| 4 | (0,.25) | (.1,.3) |
| 5 | (0,.75) | (.1,.7) |

Each Kn adds two vertices U,V and triangles `(U,O,I),(O,U,V)` where O,I
are the named ring pair. These corners can extend beyond the ordinary hex.

| Piece | U | V | Ring pair |
|---|---|---|---|
| K0 | (.6,.95) | (.6,1.05) | 0 |
| K1 | (.9,.8) | (1,.85) | 1 |
| K2 | (1,.65) | (1.1,.7) | 1 |
| K3 | (1,.35) | (1.1,.3) | 2 |
| K4 | (.1,.8) | (0,.85) | 5 |
| K5 | (.4,.95) | (.4,1.05) | 0 |

Computational groups: `mask`, `pieces`, `geometry`, `palette`, `shade`.
Provider group: `knowledge`. Exhaustive masks are analytical coverage, not
64 observed native cases. Final rasterization remains A6.
