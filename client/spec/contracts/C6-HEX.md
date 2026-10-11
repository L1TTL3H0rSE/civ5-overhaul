# C6-HEX — computational family

ANALYST C6a. Intrinsic strategic artwork coordinates and renderer screen coordinates. Valid canonical grid inputs have 0<=x<W, 0<=y<H. Invalid coordinate handling is only claimed for the named core API; do not extend unsigned native arithmetic to negative plots.

Sources and area identities: `../c6a-provenance.md`, `../sv-source-profile.json`.
UNKNOWN proposals: `../c6a-unresolved.md`. Vectors are explicit stimuli and
expected bounded observations, not recorded native outcomes. File hashes in
vector expectations are DATA identities even when a neighboring rule is BINARY.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-HEX-01 | CORPUS | CvGameCoreUtils.h:90-99 | Core grid to axial is q=x-floor(y/2), r=y, with inverse x=q+floor(r/2), y=r; cube s=-q-r. Floor applies for negative rows too. This is the core basis, not the full native Lua ToHexFromGrid view transform. |
| C6-HEX-02 | BINARY | UI-C6-HEX-CENTER | Intrinsic plot center is (128+222*x+111*(y mod 2), 128+192*(H-y)). H is native map height, not H-1. Keep global row parity and the statically recovered constants; do not recenter a crop or substitute the S1 sqrt(3) geometry. |
| C6-HEX-03 | BINARY | UI-C6-PROJECTION | The strategic render entry constructs a right-handed off-center orthographic matrix with left=0, right=viewportWidth, top=0, bottom=viewportHeight, near=0, far=10. Screen +Y points down. This path has no perspective divide by terrain height and no S1 tilt camera. |
| C6-HEX-04 | BINARY | UI-C6-SCREEN-MAP | For positive zoom z and supplied renderer viewport V, screen-to-art is pan+(screen-V/2)/z. The inverse is V/2+z*(art-pan). Pan is in intrinsic artwork units. This does not resolve physical/client/logical viewport conversion; scale is not an extra factor in this formula. |
| C6-HEX-05 | BINARY | UI-C6-VIEWPORT | On renderer resize, pan changes by (newViewport-oldViewport)/(2*z), then the stored viewport changes. Positive z is a precondition. The top-left art coordinate is preserved by this bounded helper; later camera recentering callbacks are not covered. |
| C6-HEX-06 | BINARY | UI-C6-WRAP | With native X-wrap enabled the render entry repeats strips translated by plus/minus 222*mapWidth until their cull intersection is empty. Repeated images retain the same canonical plot identity. This establishes period and repeat direction, not seam picking, exact culling, Y wrap or native maximum pan. |
| C6-HEX-07 | BINARY | UI-C6-ZOOM-SETUP | The startup stores upper=min(viewportWidth*k/4, HD?1:0.75) and lower=min(upper,max(0.125,viewportWidth*k/32)), where k is float32(1/222). Operations are float32. These are configured bounds; actual wheel/keyboard clamping, acceleration, default/restored zoom and anchor-under-cursor behavior require measurement. |
| C6-HEX-08 | UNKNOWN | MEASURE-C6-COORDINATES | Native Lua ToHexFromGrid/ToGridFromHex additionally apply a view-dependent cube basis (origin, rotation/reflection) and inverse. Capture the loaded basis, GridToWorld/HexToWorld and WorldAnchor bridge. Core axial values alone do not prove native event coordinate values. |
| C6-HEX-09 | UNKNOWN | MEASURE-C6-PICK; MEASURE-C6-CAMERA | Resolve exact screen-to-hex polygon, corner/edge ties, off-map and wrapped hits, viewport/DPI/UI-scale bridge, min/max interactive zoom, camera pan/recenter/clamp and default position. Never use rectangle hit tests as a substitute for hex picking. |
| C6-HEX-10 | UNKNOWN | MEASURE-C6-GEOMETRY | Resolve per-layer vertex/index/UV topology and grid/overlay changes, raster coverage and half-pixel conventions in A6. A texture being 256 square does not establish a 256-square hit region or a six-corner mesh matching S1. |


## C6c addendum — declared terrain camera and partial UNKNOWN closure

The original rows and vectors above remain unchanged. C6-HEX-10's normal
terrain topology is now bounded by C6-TERRAIN-01..04 and C6-PIPELINE-01..06
(BINARY areas UI-C6C-MESH, TERRAIN-PLACEMENT, MAPSHADER and pipeline-state
areas in c6c-source-profile.json). The terrain vertex stage uses its own
viewport/zoom constants; the orthographic matrix observed in rule 03 is
not an extra matrix to apply to this stage. No duplicate projection is needed.

C6-CAMERA-01..04/08 specify a declared camera, invertible screen/artwork
conversion, exact X-wrap endpoint behavior and conditional world/UI
calibration. They refine C6-HEX-08/09 without resolving native P2 world
samples, restored camera, physical/DPI bridge, interactive zoom or picking.
The tested profile is explicitly diagnostic. A6-C6C-BASE/CAMERA requests
the missing values; A6-C6C-LAYERS requests remaining topology and pixel
coverage. See ../c6c-unresolved.md. S1 geometry is not substituted.
