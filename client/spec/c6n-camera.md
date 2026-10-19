# C6n — measured main camera and projection viewport

**PARTIAL, ANALYST 14a.** This narrows C6-CAMERA3D-08/09 for the A6 r5c
T129 idle state. It does not resolve every phase or projection qualification in
[C6h's measurement ledger](c6h-unresolved.md).

## Confirmed path

The game global leads to its main-view object, which embeds the camera
controller and base camera. The same camera is used by main-view startup and
the main matrix update. The base camera's virtual matrix method in both dumps
is the statically inspected method: it inverts the camera pose into the working
view matrix and calls the imported right-handed perspective function with the
camera's FOV, aspect, near and far fields. The instruction sequence was checked
against the original executable and the prepared research input; the live
method agrees after normalizing documented image relocations.

The world-anchor caller reads the main-view mode, the same working view and
projection matrices, the UI viewport structure and renderer width/height.
The viewport initializer copies those renderer dimensions into the projection
viewport, with origin (0,0) and depth [0,1]. Both copies agree in both dumps.
This establishes an object-to-consumer chain; a matrix-shaped memory scan is
not the evidence for camera identity.

## Rules

| Rule | Class | Required behavior or bounded observation |
|---|---|---|
| C6N-CAMERA-01 | BINARY | In the supplied prepared research executable, the two startup getters return the floating-point values 60 and 4000. The original wrappers reinterpret the returned word as a float. These are respectively the input to the startup FOV formula and the far plane. No runtime execution of the prepared input is claimed. |
| C6N-CAMERA-02 | BINARY + MEASURED | Startup obtains aspect from renderer width divided by height, computes `max(26.5, sqrt(60*60/(1+aspect*aspect)))`, then stores FOV and aspect as binary32. The division and FOV expression occur before the store to binary32; do not substitute the already-rounded aspect into a requirement for exact last bits. The camera matrix method converts stored FOV degrees to binary32 radians before the imported perspective call. |
| C6N-CAMERA-03 | MEASURED | The actual idle projection viewport is 1914×1051, origin (0,0), min/max depth 0/1. Stored aspect is 1.8211227655410767, FOVy is 28.879255294799805 degrees, near is 50 and far is 4000. The configured 3840×2160 extent is not this viewport. |
| C6N-CAMERA-04 | MEASURED | Eye is (-1120.07080078125, -1853.233642578125, 424.2640686035156). The stored pose, working view, working inverse-view and working projection are provided separately in `c6n-camera.json`; their binary32 values must not be replaced with idealized matrices. In particular, applying a second inverse does not reproduce the stored pose bit for bit. |
| C6N-CAMERA-05 | MEASURED | Controller zoom state is step 2, base height 50, minimum 11, maximum 20.5 and current parameter 14.255553245544434. Main-view mode is 3D, map wrapping is disabled, and the working camera-image count is one with translation (0,0,0). This is one observed nonwrapping state, not a wrap-seam contract. |
| C6N-CAMERA-06 | MEASURED | The selected semantic fields and matrices are bit-identical in the two dumps taken 80 seconds apart from one load. The two files are not independent loads. Their filenames mention T128, but their observed state is turn 129, 775 BC. |
| C6N-CAMERA-07 | ANALYTICAL | The pose's axes describe a 45-degree pitch and zero yaw. Its central ray intersects the measured Rome terrain height within 0.0001 world units of the measured Rome centre. This establishes geometric alignment only; it does not identify a selected entity or prove which load callback recentered the camera. |

Numeric snapshot: [c6n-camera.json](c6n-camera.json). All matrices use row-major
storage and row-vector multiplication. Camera forward is negative Z, and
projected depth uses [0,1]. Finite analytical comparisons retain C6h's 0.00001
normalized and 0.003 world/screen tolerances. Exact snapshot comparisons use
the published values and hashes, not those analytical tolerances.

The snapshot semantic hash is SHA256 of little-endian fields in this order:
FOV/aspect (2 floats), pose (16 floats), near/far (2 floats), zoom
step/base/min/max/u (5 floats), projection/view/inverse-view (16 floats each),
viewport (4 unsigned integers then 2 floats), image count/wrap (2 unsigned
integers), and image translation (3 floats). All floats are binary32 and all
integers are 32-bit. Eye duplicates the pose translation and is checked
separately. Both snapshots have semantic hash
`f6fed3ad519cafde3d4c2a92b173393c50d5b1d5eaee6693e2838e39b8c723dd`.

The camera also contains older frustum-like numbers corresponding to another
aspect. They are not consumed by the inspected working projection method and
must not override the current FOV/aspect fields or working projection matrix.

## Numerical verification and implementation inputs

[c6n-camera-vectors.json](c6n-camera-vectors.json) contains seven measured
plot-centre world inputs with analytical projection expectations and seven
camera-space sentinels: near/far centre, four viewport edges and a point behind
the camera. None is labelled a measured anchor position. Null expected depth
imposes no depth equality; the behind-camera case prescribes arithmetic only.

The vector file's `source_snapshot_sha256` and `height_table_sha256` cover UTF-8
file bytes after replacing CRLF with LF, as its `text_hash_format` states.
This makes the text provenance pins stable across Git's newline conversion;
it does not change the binary32 semantic hash or the original binary/dump hashes.

The seven world expectations use 70-digit decimal evaluation of the measured
working matrices, cross-checked independently against pose axes and scalar
perspective mathematics. Maximum screen/depth-coordinate discrepancy between
these paths is 0.000254, inside the existing 0.003 screen tolerance. Pose times
working view differs from identity by at most 0.000067. The measured projection
coefficients agree with the scalar perspective formula within 0.00001.
The near/far and edge sentinels have closed-form expected coordinates.

Private verification passes the two snapshot digests, 14 analytical vectors,
seven independent pose checks and four intentional corruption rejections
(matrix, viewport, duplicate dump identity and eye). The private extractor
rehashes both complete dumps and both executable inputs and checks the live
camera chain. These are extraction/numerical checks, not native pixel conformance.

The public command `python -B client/tools/contract_vectors.py --suite c6n --self-test`
checks the linked text hashes, pinned camera semantics, 14 analytical vectors and
15 corruptions. Seven sentinel identities are fixed before evaluating their
coordinates. Independent review rejected seven further coherent/null corruptions
and verified both LF and CRLF fixtures. This suite needs only public spec inputs.

An implementer may use the measured snapshot as an explicitly named A6-r5c
T129-idle fixture. General load behavior still requires a camera provider and
the unresolved observations below. Keep the fixture out of generic defaults.

## Remaining qualifications

**C6-CAMERA3D-08 remains PARTIAL.** The startup getter boundary and one loaded
idle camera snapshot are closed. Load-complete-before-input, first human active
frame, strategic entry/return, selection identity, recenter cause and wheel-step
behavior in an observed owner session remain UNKNOWN. Constructor, startup,
loaded idle and re-entry phases must remain separate.

**C6-CAMERA3D-09 remains PARTIAL.** The renderer/UI projection viewport and its
matrix inputs are measured. Physical desktop/window/DPI conversion, paired
live anchor controls, clipping and occlusion after the anchor caller, and a
qualified wrapping profile remain UNKNOWN. Analytical projection of a known
world point is not an observed native pixel or an observed banner position.

No game, engine, client, prepared executable or NoCEG tool was run. No original
inputs were changed. Private addresses, instructions, dumps, scripts and Ghidra
projects remain on E:; implementers receive only this contract, numeric snapshot
and vector file. This delivery supplies no client implementation.
