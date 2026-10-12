# C6h — native world basis, terrain, camera and 3D hover

**PARTIAL — ANALYST under mandate 14a; implementers receive `client/spec` only.**
Two of five areas have bounded static contracts: native XY geometry and normal-view
hover picking. Terrain sampling and camera mathematics are established, but the
loaded terrain raster, final camera parameters and owner frame are not available.
No game, engine, client or native executable was run. The numerical results below
are analytical computations, not an original-client capture or a context PASS.

The owner evidence contradicts the brief's X-wrap description. Installed
**EuroGiant is 166 × 118, flags 6, X wrap false**. The T128 save's map record
independently contains **wrap X false and wrap Y false**. Its 12,032 land plots and
1,021 owned plots match the preserved C4i snapshot. Use the no-wrap branch for this
owner profile. Keep the separately specified X-wrap branch for maps that request it.

## Evidence and numerical qualification

[c6h-world-basis.json](c6h-world-basis.json) contains input hashes, all nine mod
identities, formulas' constants and provenance, numerical matrices, owner results,
source-piece samples and canonical-JSON result hashes. Evidence was read in order:
selected Lua/public core interfaces; installed XML/CSV/DDS/config and preserved
save/observations; bounded static areas in the hash-verified executable. Ghidra
11.0.3 and REA supplied separate static readbacks; important branches were checked
as instructions. No decompiled source is an implementation deliverable.

The executable SHA-256 is
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
The read-only T128 save SHA-256 is
`613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`.
The installed EuroGiant SHA-256 is
`cef5c38ba72832794fc33b38c45a10e9d6cedbd336e81066f49eb0a0f5c6a033`.
The save inspection reproduces chunk framing and one unique map record using the
public serializer; it is **not a full save decoder**. C4i observations establish
gameplay plots and cities, not native terrain heights or camera state.

The `C6h-static-f32-model-1` calculations retain native binary32 constants and
matrix storage. An independent scalar solution across all 19,588 owner plots
differs by less than 0.001 world unit; comparison tolerance is 0.003. D3DX inverse,
trigonometric and x87 evaluation last bits were not executed or measured. A model
raster index near an integer boundary must not be advertised as a captured native
sample index. Exact integer conversions, return shapes and finite branch decisions
have separate vectors. UNKNOWN values remain JSON `null`, never zero fallbacks.

## Grid, oriented hex and world basis

**BINARY UI-C6H-ADAPTER / UI-C6H-BASIS / UI-C6H-TERRAIN-SCALE.** Grid coordinates
are integer x east and y north. Canonical cube coordinates are
`q = x - floor(y/2), r = y, s = -q-r`; inverse grid is
`x = q + floor(r/2), y = r`. This gives an odd-row shift toward positive world X.
The audited normal loaded orientation is identity: zero rotation, no reflection,
zero cube origin. The orientation object is zero-initialized in the image and
its audited users copy/read it; this is a bounded static finding, not a live-state
measurement. Keep the orientation operation in the API contract.

| API | Input | Return |
|---|---|---|
| GridToWorld | two integer-converted grid numbers | four separate numbers x, y, z, w |
| ToHexFromGrid | one table with integer-converted x/y | one integer table with x/y only |
| ToGridFromHex | two integer-converted hex numbers q/r | two grid numbers x/y |
| HexToWorld | one table with x/y/z cube components | one numeric table with x/y/z/w |
| SetHexPosition | grid x/y despite its name | uses the same grid-to-world provider |

Loaded world results have w=1. The native no-map GridToWorld result is four zeros;
HexToWorld's no-map result is one table of four zero fields. A missing bridge in a
loaded client is neither state. Install globals before Lua captures their locals.

For normal no-wrap mode, padded dimensions are `(W+4,H+4)` and padded cube origin
is GridToHex(-2,-2). For X-wrap mode they are `(W,H+4)` with origin GridToHex(0,-2).
Raster dimensions are 64 times the padded dimensions. Terrain scales are
`(sx,sy,sz) = (1, f32(.866), f32(.2))`, and raster origins are
`ox = rasterWidth/2`, `oy = f32(rasterHeight/2 * sy)`.
World Z is up. These are renderer world units; no metres-per-unit claim is made.

Use row-vector matrices. Let S be diagonal scale, Rz the standard positive
row-vector Z rotation, K identity except `K[0][1] = -.5`, and T translation.
The raster-to-cube affine matrix before enforcing the cube constraint is
`M = S(1,sy,1) Rz(f32(pi/6)) S(f32(1/(64*.866)),1/64,1) K T`.
Translation is `(-1,-2,3)` for no wrap, `(.5,-2,1.5)` for X wrap.
Its inverse B is then multiplied by `diag(1,1,0,1)`. The forward hover matrix
instead enforces the final third component as minus the first two.
The JSON supplies both matrices, removing any matrix-layout ambiguity.

For `(q,r,s,1) B = t`, world XY is
`(f32(f32(t.x*sx)-ox), f32(f32(t.y*sy)-oy))`.
Nominal centre spacing is 64 horizontally and approximately 55.424 vertically;
retain the actual matrix, including the small skew caused by `.866` and the
rounded rotation. An exact regular hex of an invented radius changes this basis.

The native horizontal camera/wrap extent is `64*paddedWidth-1`; its vertical
extent is `f32((64*paddedHeight-1)*sy)`, both centred on zero. In X-wrap mode the
height raster wraps with stride `64*W`, whereas camera image spacing uses
`64*W-1`. These are distinct native operations. Y does not wrap in this provider.

## Terrain and water

**BINARY UI-C6H-HEIGHT, DATA named DDS/CSV and coast XML.** Recover raster indices
by truncating `(origin + worldXY)/scale` with the binary32 stages in C4-WORLDHUD-11.
For terrain mode 1 only, X uses the signed remainder of
`(100*wrapStride + ix)/wrapStride`. Out-of-raster indices return Z=0.
For an in-range raw sample, the height is
`f32(f32(unsignedLow16(sample) * f32(1/255)) * sz)`.
There is no terrain-type, forest, hill, mountain or water branch in this reader.
The source sample must come from the real composed terrain raster.

Installed 128 × 128 height-piece DDS data contains unsigned 16-bit channels.
Grass 01 and Plains 01 have constant red 15300, which gives approximately 12
under the height arithmetic. Grass_Hill_01 varies from 15163 to 32639; the selected
mountain piece varies from 15163 to 62965. Coast 21 contains 9766, approximately
7.659608 under that arithmetic. These are source-piece calculations, **not**
Rome's centre heights. Piece selection, placement, rotation and blending are
still required. A forest's mesh height is not the ground-anchor height.

Packed `coaststyles.xml` independently supplies normalized shoreline-shaping
levels: ordinary styles' Waterline 0.19836, Mountain 0.1900, DefaultShallows 0.1.
Do not treat them as plot Z or a demonstrated rendered water surface. The native
initialization passes a water parameter through `waterParameter * sz * 255`, but
the effective loaded parameter and water-surface binding remain unresolved.
The game's terrain table has no graphical centre-height column; gameplay sight
heights and water flags do not replace the composed raster.

C4l water-flow arithmetic is concrete with integer inputs: (30,20,3) stores
`(f32(30*f32(.01)), f32(20*f32(.01)), 3)`. Those are shader-flow controls, not
world-height constants. Absent water resources retain C4l's explicit valid-state
branch; unknown resources must not be treated as absent.

## Camera, projection and picking

**BINARY UI-C6H-CAMERA-INIT / ZOOM / BOUNDS / PROJECT.** The base camera constructor
uses vertical FOV 45 degrees, aspect f32(4/3), near 1, far 10000 and identity pose.
Those constructor values are not the completed load camera. Main-view startup
resets pose, applies pitch f32(pi/4) with yaw zero, moves 600 along the backward
camera axis, and sets near 50. The resulting initial eye is approximately
`(0,-424.264,424.264)`, looking toward world origin. Its view matrix is in the JSON.
Startup then derives FOV from an application getter and aspect, clamps its result
to at least 26.5 degrees, and obtains far distance through another getter.
Those two getter paths reach protected stubs: analysis stopped at that boundary.
Final FOV/far, later owner focus and the complete T128 matrix remain UNKNOWN.

For the supplied aspect a and supplied positive diagonal-angle parameter d, the
inspected startup expression is `max(26.5, sqrt(d*d/(1+a*a)))`. This is the native
angle approximation; do not replace it with an exact tangent diagonal-FOV formula.
The configured 3840 × 2160 window is DATA, not a measured renderer viewport.
The earlier SV 3834 × 2120 diagnostic viewport remains an explicitly declared test.

Zoom parameter changes by `2*delta` and clamps to 11…20.5 under owner config.
Target height is `50 * 2.7182817459106445 ** (u * f32(.15))`.
The reset parameter 7 precedes camera placement; it is not a loaded zoom level.
Cursor zoom and StraightZoom choose different movement rays, with bounded-motion
fallback; neither changes the height formula. Pan tests the camera's ground-focus
Y using backward-axis components, then configured bounds; X-wrap maps canonicalize
X, but the owner map does not. Native edge-pan bounds are in the JSON.

The view matrix is inverse(camera-to-world); projection is right-handed perspective,
with NDC depth 0…1 and forward camera direction negative Z. WorldAnchor uses identity
world matrix and viewport `(0,0,width,height,0,1)`. For clip vector
`c=(world,1)*V*P`, divide xyz by c.w and map screen XY to
`((1+ndc.x)*width/2,(1-ndc.y)*height/2)`. Ordinary anchors round halves away from zero
and test their supplied extents against the viewport inclusively. The caller has
no explicit depth or terrain-occlusion rejection; this does not establish all GPU
clipping behavior. Source-owned Z offsets matter in 3D, unlike C6 strategic XY.

**BINARY UI-C6H-PICK-PLANE / ROUND / STORE.** Normal 3D hover unprojects normalized
cursor at depth 0 and 1 through the supplied matrices and intersects the line with
the **flat world-Z=12 plane**. Camera drag independently uses that plane. The
inspected hover path is not a terrain raycast. Convert intersection XY back to the
raster basis, apply the forward cube matrix, round cube components and repair their
sum, then inverse-orient and convert to grid. Cube residual ties prefer q, then r,
then s. Store signed16 grid coordinates before SerialEventMouseOverHex; unchanged
hexes emit no new event, and disabled updates retain the old pair.

This producer does not canonicalize X or reject outside Y before delivery. Core
Map.GetPlot and command legality are separate consumers. C6's strategic picker
retains its six-candidate artwork-distance algorithm and tie rule. Parallel rays,
singular matrices and actual window-to-normalized-cursor conversion require the
measurement proposals; no invented invalid-ray fallback is contracted.

## Computed owner results and remaining work

The three non-collinear samples are Grid (0,0), (1,0), (0,1), with world XY
approximately (-5312.001465,-3270.011963), (-5248.002930,-3270.011230), and
(-5280.001465,-3214.586426). All have w=1; their loaded Z remains UNKNOWN.
Rome (65,33) is approximately (-1120.070801,-1440.926392). The JSON includes Rome,
its six neighbours, gameplay terrain/feature observations, computed raster indices,
constructor camera matrix, startup view matrix, and hashes of every result group.
It explicitly records `null` for all seven loaded heights and the complete owner
view/projection matrix. A conditional constructor matrix must not masquerade as
the requested default loaded camera matrix.

The new families and measurement ledger refine C4l's WORLD-BASIS/WORLD-3D gaps.
They do not change existing C6/S1 vectors, clear CityBannerManager's runtime failure,
certify later UnitFlag/YieldIcon calls, or authorize A6 while Steam is elevated.
Fresh owner-frame measurements must pair the seven ground samples with actual
camera matrices, viewport, cursor and anchor positions. Implementation and native
pixel acceptance remain separate work.
