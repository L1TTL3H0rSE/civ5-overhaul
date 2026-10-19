# C6h — unresolved owner measurements

**PARTIAL; ANALYST 14a.** Two of five areas are settled within the stated static
domain. Five UNKNOWN rules remain. These are proposals, not authorization to run
the game, engine, A6 or Astra in this task. The brief reports A6/Astra blocked while
Steam runs elevated. Resume measurements only under a separately authorized,
usable owner session; retain the T128 save identity and one consistent frame.

## Current continuation: C6k, C6m and C6n

The earlier capture proposals and A6 run report below are historical boundaries.
C6k subsequently extracted measured raw16/XYZ at all 19,588 plot centres from
the two preserved T129-idle dumps; C6l rechecked the full table. The seven values
are no longer null in that qualified snapshot. [c6k-height-handoff.md](c6k-height-handoff.md)
defines its use without claiming generic generation or independent reload.
C6m recovers supplied-input H6 placement and its padded grid, with generation
still 0/7. C6n adds the idle camera matrices/viewport and analytical projections;
paired native pixels and the other load/re-entry phases remain unmeasured.

## MEASURE-C6H-HEIGHT — C6-WORLD-09, areas 2 and 5

**C6j static continuation (see [c6j-height.md](c6j-height.md)).** Now settled: the seed
(the T128 save's mapRandomSeed 386486090, passed to the terrain thread's CRT `srand`), the
library winner (compiled `TerrainPiecesLibrary.fxsb`, version 20), its run-length decode
(heights equal the vertically flipped loose `_H.dds` for 283/299 pieces; 16 wonder pieces
differ and the compiled values govern), per-texel accumulation, normalization/store
(`trunc((S/W + c)·65535)`; an uncovered sample stores 15423) and the 16×16-block raster read
(C6-WORLDZ-01…08, 15). Still missing: **which pieces are placed where, with which rotation and
in which order** — the first stage of the height-blend dispatcher is entered through a protected
stub and was not followed (C6-WORLDZ-09) — plus the loaded water parameter and its consumer
(C6-WORLDZ-11). Coast polyline generation and tile class masks are located, not reproduced.

Measurement (MEASURE-C6J-HEIGHT): with T128 loaded and no input, record `GridToWorld` for all
19,588 plots and `HexToWorld` for the seven named plots (Rome (65,33), east (66,33), northeast
forest (66,34), northwest hill (65,34), west (64,33), southwest coast (65,32), southeast coast
(66,32)) with full binary32 x/y/z/w, map mode, save/exe/library hashes and frame identity;
repeat after a second load and compare hashes. Each z identifies its stored raw16 exactly
(C6-WORLDZ-15), which closes C6-WORLD-09 at plot centres. Off-centre samples, terrain picking
and the rendered water surface need the full raster or a renderer capture and stay open.
Distinguish seabed/terrain Z (the raster), visual water surface and the Z=12 hover plane.
All seven `loaded_height` values remain null. Do not clear context 7 by supplying flat 12,
15423, zero, a hill constant, a decoded piece value or the benchmark terrain approximation.

## MEASURE-C6H-BASIS — C6-WORLD-10, areas 1 and 5 precision limits

**C6j static continuation.** Now settled from the exe: mode = IsWrapX ? 1 : 0 (owner: 0),
the no-wrap translation (−1,−2,3) with cube origin GridToHex(−2,−2), the X-wrap translation
(0.5,−2,1.5), and the exe-native tail after the matrix transform (binary32 scale/origin
subtraction, truncating index recovery, w = 1.0) — C6-WORLDZ-12/13. Boundary: every matrix
operation (scaling, Z rotation, multiply, inverse, vector transform) is an import from
d3dx9_42.dll, so the native last bits are not fixed by the game image (C6-WORLDZ-14). The
0.003 analytical tolerance stays; it is not a measured DLL tolerance.

Capture (0,0), (1,0), (0,1) in the same loaded owner frame (the full GridToWorld sweep above
contains them); then negative-row and boundary cases through the permitted API surface. Check
GridToWorld versus HexToWorld and grid/hex round trips. Retain four separate versus table
return shapes. Pair native strategic calibration samples with artwork coordinates and camera
phase; do not infer a universal exact 222/64 scalar from nominal spacing. The installed map,
the serialized T128 record and the exe's own mode selection all give no wrap for this owner.
Seam tests require a separately identified wrapping map/profile.

## MEASURE-C6H-CAMERA — C6-CAMERA3D-08, areas 3 and 5

Known: constructor defaults, 45-degree startup pitch/yaw zero, startup view and
near 50, zoom formula/limits and focus-based pan bounds. C6n now resolves the
startup getter inputs 60/4000 and supplies a linked T129-idle camera snapshot,
view/projection matrices and actual 1914x1051 viewport; see [c6n-camera.md](c6n-camera.md).
The earlier getter boundary is closed. Initial focus after load callbacks,
selection identity and the separate load/re-entry phases below remain missing.

Observe three phases separately: load completion before user input; first human
active frame; first strategic toggle and return to 3D. Record selected entity,
focus/eye, pitch/yaw, zoom, near/far/FOV, view/projection, viewport and timestamps.
Compare with one wheel step each way and limits. Record whether a selected unit,
capital or saved focus causes a later recenter. A supplied constructor matrix and
the configured 3840×2160 window are insufficient. Do not relabel C6's diagnostic
camera or S1's fixed scene camera as native.

## MEASURE-C6H-PROJECTION — C6-CAMERA3D-09, area 3

Known: perspective/identity-world/viewport-depth mathematics, inclusive extent
cull and ordinary UI rounding; render-in-world storage is a separate branch.
C6n measures renderer/UI viewport and matrices in one T129-idle load, with
analytical projected points. It does not measure corresponding native controls.
Missing: actual physical-window/DPI/renderer conversion, camera-image generation
at a wrap seam and behavior of clipping/occlusion beyond the anchor caller.

Use an ordinary city banner, unit flag and yield anchor with known source Z
adjustments. Record world point, matrices, projected floating point, integer UI
position and control extents in the same frame. Include viewport-edge, near-plane
and behind-camera cases; for a qualified wrapping profile, capture overlapping
camera images and visit order. Record terrain occlusion separately from source
SetHide and viewport cull. The caller's missing depth test is not proof that every
later draw survives GPU clipping.

## MEASURE-C6H-PICK — C6-PICK3D-06, area 4 boundaries

Known: normal hover unprojects a line, intersects Z=12, transforms to cube,
repairs cube rounding and stores signed16 grid before event delivery. It does not
raycast terrain or perform core command acceptance.

At minimum record a cube tie, outside-Y point and a wrapping seam on a qualified
wrapping profile; also record a steep hill/forest/coast cursor to discriminate the
fixed hover plane from terrain collision. Pair window cursor, normalized cursor,
unprojected endpoints, plane hit, cube/grid, UI.GetMouseOverHex and event ordering.
Keep the owner's no-wrap right boundary as a separate case. A parallel line or
singular matrix needs an observed invalid-path disposition; the finite contract
does not prescribe a fallback. Do not change the existing strategic six-candidate
picker or C5's downstream legality checks.

## Acceptance limits

Schema validation, analytical repeatability, original-client conformance and
context coverage must be reported separately. C6h adds no runtime context
completion and no native pixel PASS. C4l's recorded rows 2/6 retain their earlier
dispositions; their downstream world calls and row 7 remain dependent on the
qualified loaded provider. All original vector bodies and historical outcomes
remain intact.

## A6 r5 measurement addendum

19 October 2026, **run 5c PARTIAL**, ANALYST 14a: [report](r5-a6-world-measurements.md),
[C5o / C6k handoff](r5-a6-handoff.md). Both approved RenderDoc routes crashed
with ref-all OFF; their dialogs were closed through OK and exit codes recorded.
The intervening unhooked load completed Back/REFUSE, two D1 dumps, one idle PNG,
the strategic-view round trip and normal exit without saving. Its idle state
was T129 / 775 BC, not T128. Dumps remain private and unanalysed beyond module
listing. No GPU captures, raster, seven-plot Z (0/7), loaded basis, camera,
projection or repeatability measurement resulted. All preceding rules and
classifications stay unchanged; decision 130 / UNRESOLVED-Z remains in force.
Neither 12, 15423 nor a decoded piece value substitutes for a named plot.
EnableTuner=0 and INIs are unchanged. This replaces only the prior run-5 addendum.
