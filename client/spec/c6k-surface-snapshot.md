# C6k composed surface: bounded historical input

The full composed raster from the two accepted A6-r5c T129 idle dumps is now
available as a separate, address-free data input. This closes the missing
payload dependency for a bounded surface consumer. It does not implement a
renderer or reproduce universal H6 generation.

Use [the manifest](c6k-surface-snapshot.json), the existing C6k height transform
and [the camera fixture](c6n-camera.json). The manifest binds the exact save,
phase, two source identities, transform bits and canonical payload hash.
`surface-u16le.bin` is 169,902,080 bytes: 10880 columns by 7808 rows of
little-endian uint16, byte offset `2 * (y * 10880 + x)`. No header or row padding.
Reject missing manifests, wrong size/hash and out-of-range coordinates before
using samples. A payload left by an interrupted export is not qualified alone.

The payload stays outside Git at
`E:/civ5-surface-snapshot-20261101/surface-u16le.bin`; its SHA256 is
`a43f1f6e086b98a438cbf097c1e5e985fc281dfbbfa32323ec589146879c8709`.
Only this derived data and public specifications may go to implementers;
private dumps, readers and analysis remain separate.

Both source dumps were freshly hashed. Their block-entry/table digests and
transform bits match the accepted C6k inputs. Every decoded sample was checked
against an alternative block-layout assembly; both dense rasters match.
Independent review hashed the payload, checked 15 boundary/seam/named sentinels
and reindexed all 19,588 centres from the published X/Y arrays without using
the exporter's coordinate helper. Centre checks retain the historical table's
provenance; they are not a new original-client experiment.

## First consumer and limits

On 1 November, the isolated `client/s2/preview/` consumer (`10799bc`) produced
one hardware D3D11 offscreen frame on the remote executor. The declared patch
uses raster x=4063..4575, y=1984..2496, sample step 8, adjacent vertex-grid index
step 1: 4,225 vertices and 8,192 triangles. Runtime heights are 0..42.6392174,
without exaggeration. Diagnostic grayscale follows interpolated world Z; it
does not represent native material or lighting. The measured camera is unchanged.

Root inspected the 1914x1051 image: mountain silhouettes and height variation
are visible. The PNG decodes byte-for-byte to the captured GPU RGBA, SHA256
`e12453aaee4bfe30836c94737f253425b9c3e9871a0702df527db133d01da666`.
The process exited 0 with observed peak private memory 237 MiB; no gamecore was
observed. Evidence is in `E:/civ5-remote-transfer-20261101/frame-10799bc/`.
Independent code review and separately reconstructed CPU vertex/index hashes
passed; these hashes are not GPU buffer readback. This accepts the diagnostic
chain through a rendered frame, not integration into the interactive client.

A separately labeled engineering surface preview can consume these measured
samples and the same-snapshot camera without waiting for G0/H6. Its grid
sampling and triangulation must be declared explicitly. C6i rules 11/12 cover
bounded grid/index arithmetic, but the owner's active partition, sample step,
separate index step, LOD/stitch and draw admission remain unmeasured. Do not call
chosen preview geometry the original mesh, or claim material/water/FOW/pixel
equivalence. S1d's renderer selection remains a separate project gate.

The raster is not data for another save, turn or changed terrain. A real-client
consumer must also qualify viewer visibility for this T129 generation; the
existing S2 T128 knowledge file cannot be relabeled or combined as if it matched.
The original centre-only C6y provider and its off-centre refusals stay unchanged.

For client integration, the existing static `--m2 --m2-resume` path already
constructs the needed active-team visibility: `SvSession::refresh()` reads all
19,588 plots, and `c6MeasuredBinding()` retains the mask in
`providerState["c6k_height"]["visible"]`. The report removes only its copied
mask. No new engine export or relabeled S2 fixture is required. Reuse that full
qualification (source save, recorded answers, T129/player0/team0, sequence4,
human-active phase and production blocker2), then recheck current legal state
and absence of queued/inflight commands after callbacks and before drawing.

The opt-in diagnostic surface must draw before the normal-mode HUD, using the
same measured camera and viewport. Visibility must apply to surface fragments,
including boundaries: an approved triangle centroid or three visible vertices
alone does not establish that its entire area is visible. Unknown, hidden and
out-of-map areas must be excluded. This is a declared diagnostic visibility
policy, not native FOW. Restore the HUD's GPU state after the world draw and keep
the existing final `verifyReadOnly()` check. Acceptance requires one actual
frame containing the qualified terrain and its real UI consumers, plus refusals
for stale phase/viewer/queued input and coverage of visibility boundaries.

For this bounded diagnostic integration, clip the accepted triangles on CPU
against visible cube-cell domains. Obtain a continuous double affine cube map
from the existing C6 forward matrix, origin and scales. For cell cube C, use
the six half-planes `abs((q-Cq)-(r-Cr)) <= 1-e`, and the corresponding r-s and
s-q pairs, with fixed `e=1/512`. Interpolate Z on the original triangle plane;
do not resample heights at intersections. The inset is a declared narrow
diagnostic boundary gap, not native fog geometry. Establish a conservative
component-error bound below `e/16` for this patch, including the existing C6
float rounding and output vertex conversion; otherwise refuse. Never enlarge
the inset automatically to make a failing case pass. Check the cell-domain
construction against the existing C6 classifier, including negative cubes,
all six sides, half ties and triple junctions. Check zero geometry for an empty
mask, visible interiors for an all-visible mask, area/plane preservation and
no hidden-cell coverage for mixed masks. Strategic art hexes are not this basis.

For current label acceptance, C5s already supplies the qualified normal-view
camera and historically drew Rome's banner. A fresh consumer check should use
the measured 1914x1051 viewport at scale 1 and the recorded resume choices;
it is separate from surface rendering and from an original matched-frame comparison.

## Integrated diagnostic acceptance, 1 November

Implementation `031155e` (merge `398514a`) passed a full client build and cold
self-test on the remote executor. One ordinary M2 resume with the explicit
`--c6-surface-snapshot <payload-dir>` option produced three actual GPU frames.
The CL30-R1 core qualified the pinned save and recorded answers as T129,
human-active/player0/team0/sequence4, production blocker2, with144 visible plots.
The patch intersects52 visible cells; its8867 clipped triangles exactly match
an independent half-plane-intersection calculation. Every draw passed live
phase/queue/viewer checks and GPU-state restoration readback. The final read-only
check and core close passed. Root inspected frame3: terrain, the real HUD and
Rome's banner are visible together, including the declared narrow boundary gaps.
Four measured CityBanner tuples match the public centre table; Rome(65,33),
using its source Z+35 anchor, projects to(957,435.03959), matching the actual tree.

Evidence: `E:/civ5-remote-transfer-20261101/terrain-m2-evidence-031155e/`;
frame3 PNG SHA256 `80ddc4dcafbb36ac02ebf323fe1471b59cf0b23411e72d9f6c43bae548b70696`.
Independent input/consumer checks: `E:/civ5-terrain-ui-20261101/acceptance/`.
The run exited2 with separate UI/resource/addin failures; this accepts the
bounded terrain/HUD integration, not the entire UI. Peak private memory was
3.75GiB and minimum system commit headroom33.22GiB. Installed game and source
save were unchanged. Raw camera/manifest inputs come from the pinned payload;
checkout newline conversion must not replace their declared byte identities.
Universal H6, interactive terrain, native mesh/material/FOW and original-frame
equivalence remain outside this acceptance.

## Same-world focus transition

The next bounded extension may move the ordinary camera through the qualified
mode-zero `UI.LookAt(plot)` path in [camera-focus.md](camera-focus.md). This is
a new presentation of the same admitted world snapshot, not a height source
for another save, turn, visibility generation or gameplay state. Keep every
existing payload, map, viewer, legal-state, command and height-admission check.
The fixed clipped mesh and visibility mask do not expand with the camera.

Initialize from the exact C6n idle pose and its qualified controller/retained
bounds inputs. Keep that immutable provenance separate from current derived
pose/V/P and their generation; the fixture semantic hash does not attest moved
matrices. A real admitted request must cause the transition. Listener attachment
does not set force, replay V or recreate an unobserved load focus.

For this extension, the earlier same-camera requirement means one current
ordinary camera shared by the surface GPU constants, existing WorldAnchors,
native CameraViewChanged and bounds publication. Updating only the HUD provider
or only the GPU is insufficient. Reproject already-created anchors with their
unchanged world positions/Z offsets and established rounding/culling rules.
Replace only the frozen-current-matrix restriction needed for this transition;
preserve viewport, geometry, data binding and GPU-state restoration checks.

Acceptance requires actual UI request delivery, qualified target/clock inputs,
motion eligibility, shared current matrices, real CameraView timer and downstream
viewport callbacks, plus an unchanged interval and a rendered before/after check.
Record unresolved sparse-set serialization explicitly; `{}` is not an empty-set
oracle. Retain the real core's read-only/close checks and attribute any additional
GameplayFX or callback effects. This does not accept native first-load ordering,
arbitrary pan/zoom, other focus modes, a native motion trace or original pixels.

## Expanded same-state coverage (accepted 2026-11-01)

The accepted focus can leave the first rectangle. The same full raster and
qualified T129 visibility mask already cover all 144 currently visible cells,
including Antium (65,40). For the next bounded integration, expand the single
static rectangle to raster x=1599..4775, y=1040..2928 inclusive: 398 by 237
vertices and 187,384 source triangles. Keep sample step 8, x=7 mod 8/y=0 mod 8,
the existing diagonal, height arithmetic and clipping. These bounds round the
visible inset domains outward on the existing lattice; they are not a full
extra sample-pitch margin. Do not replace the visibility mask with viewport
membership or extend it to hidden cells. The centre-only height API is unchanged.

Absolute XY limits 3842/2482 enclose the rectangle and yield a conservative
component-error bound 0.000040482791461071, below the unchanged (1/512)/16
budget. Preserve the emitted-vertex classifier, convex certificate, fixed inset
and one-million-output-vertex cap. Build once; camera motion only updates the
existing shared matrices. Record the declared rectangle and exact emitted
float32 XYZ triangle bytes for independent coverage/plane checks, then check
the real Antium transition and frames. All 144 visible inset domains must be
covered, with hidden/out-of-map geometry excluded and the old overlapping
source lattice/index/height overlap unchanged. Old emitted clipped bytes were
not retained, so their bitwise identity is not claimed.

Source 73f4a3b passed the remote build/cold/regression and actual UI-focus M2.
An independent cell-first half-plane checker accepts all 144 visible inset
domains, 28,224 output triangles and 84,672 vertices within the stated binary32
envelope. The recorded bytes are the CPU CreateBuffer upload, not GPU vertex
readback. Camera constants have separate GPU readback acceptance. Root viewed
before/during/settled frames: Antium now has terrain beneath and around it;
anchors, original Lua viewport/yield consumers and unchanged legal/read-only
state pass independently. Existing four chunk/87 callback failures are unchanged.
The 15-step diagnostic focus takes 173.49 seconds; timing is not an interactive
performance acceptance. See stand/evidence/c6-surface-coverage-20261101.json.
This remains one qualified T129 state, grayscale diagnostic terrain and the
admitted focus transition, not native materials/FOW or other-world coverage.
