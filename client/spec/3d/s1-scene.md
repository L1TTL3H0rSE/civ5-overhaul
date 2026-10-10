# S1-3D-v1 — the identical scene

This document is the normative scene configuration. Every choice labelled
S1-CONVENTION in the contracts refers here or to that contract's equations.
An implementation cannot replace a choice with its engine's default and still
enter the measured comparison. Format/input fidelity is tested independently
of the deliberately simplified terrain and lighting.

## Real inputs

Use [assets.json](assets.json), including exact FPK container/member identities
and SHA-256. The small scene is a 7×7 crop of the installed
`Assets/Maps/Mediterranean.Civ5Map`, global origin (44,55), local rows/columns
0…6. Use the decoded terrain, elevation and forest presence. It includes flat
land, hills, mountains and forests, without water or river presence bits.
Continent art is explicitly Europe. Do not load mods, saves, GameCore, the
launcher, an original game process or a native Granny library.

Generate terrain with [S1-PLOT](contracts/S1-PLOT.md),
[S1-HEX](contracts/S1-HEX.md) and [S1-TERRAIN](contracts/S1-TERRAIN.md).
Instantiate one Warrior at local plot (3,3) and play IdleA continuously with
[S1-GRANNY](contracts/S1-GRANNY.md), [S1-MESH](contracts/S1-MESH.md),
[S1-SKELETON](contracts/S1-SKELETON.md) and [S1-ANIMATION](contracts/S1-ANIMATION.md).
Apply only [S1-MATERIAL](contracts/S1-MATERIAL.md)'s common shader.

## Placements

Source GR2 art axes are X right, Z up, negative Y back. Convert a source point
(x,y,z) to world orientation `(x,z,−y)`. This preserves handedness. Translate
and uniformly scale after pose skinning, rather than changing the skeleton's
bind values.

For the Warrior subtract source anchor `(0,0,−0.037816017866134644)`, and scale
by `1.6/(117.9019546508789−(−0.037816017866134644))`. These are the source mesh's
bind Z extrema; do not renormalize the animated bounds each frame. Yaw is zero.
Place its origin at the selected plot center and the terrain height at that
center. The source model's InitialPlacement and animation group's placement
are identity. Do not add an unexplained exporter-unit conversion on top of
this explicit scale.

On every forest plot, instantiate **three copies of Object11 only** from
`forest_europe.gr2`. For that mesh calculate raw position min/max. Subtract
the anchor `(midpointX,midpointY,minZ)`, convert axes, and uniformly scale to
height 0.85 using `0.85/(maxZ−minZ)`. This is a static mesh: do not animate or
multiply it by the one-bone authoring transform. Relative local XZ placements
and yaw about +Y are:

| Instance within plot | Local XZ | Yaw degrees |
|---|---|---:|
| 0 | (−0.28,−0.15) | 0 |
| 1 | (0.25,−0.12) | 120 |
| 2 | (0,0.27) | 240 |

Yaw maps `(x,z)` to `(cos(a)*x+sin(a)*z,−sin(a)*x+cos(a)*z)`. Each instance's
base Y is the terrain height at its local placement. The same placements apply
on hills/mountains. Do not add random jitter, billboard-to-camera rotation,
wind, shadows or backend-specific foliage behavior.

## Workloads and rendering

| Workload | Plots | Warriors | Forests | Camera eye |
|---|---:|---:|---|---|
| small | 7×7 real crop | 1 at (3,3), phase 0 | 3 per forest plot, 42 total | (9,12,14) |
| heavy | 40×40 synthetic repetition | 50 distinct animated instances | Same crop-content repetition and three-tree rule | (52,70,82) |

Heavy local plot (x,y) takes content from crop local (x mod 7,y mod 7), and
geometry from virtual global (44+x,55+y). Enumerate eligible heavy plots in row
order (x fastest), where eligible means flat and without a feature. With E
eligible plots, unit j uses eligible-list index floor(j*E/50), j=0…49, spreading
the units across the patch. Their phases are j*duration/50. Do not repeat one
shared pose buffer for all units. Static mesh/texture sharing and backend
instancing are allowed; all 50 bone palettes must be evaluated/uploaded each
frame. The heavy workload is a stress test, not a claim about a native map.

Both workloads use radius 1, subdivision 16, the same height/color recipes,
camera FOV/near/far/target, and real asset streams. No quality settings change
between them. The minimum terrain triangle counts are 75264 and 2457600,
before adding the unit and forest meshes. Heavy has 456 forest plots / 1368
tree instances and 416 eligible unit plots. Total logical triangle counts are
76274 small and 2502244 heavy. Log logical and actually submitted
vertices/triangles/draws so batching or culling is visible in the result.

Primary physical viewport is **P2, 3834×2120 pixels**, client area. Vector
metadata carries UI scale 2 only for compatibility with the existing schema;
it does not multiply 3D positions, the camera or render-target size. Also run
both workloads at 1920×1080 as a diagnostic to distinguish CPU and fill costs.
No dynamic resolution, supersampling, cropping or screenshot rescaling.

Clear color is linear/UNORM `(0.08,0.10,0.14,1)`. The entire background is that
color; there is no skybox, UI, FPS overlay, labels or ground plane outside the
patch. The camera is fixed, perspective and fully 3D, with no strategic-view
switch. Native 3D pixel identity is not an acceptance criterion under §8n.

Use the same single directional light and simple shader on both stacks.
Upload the six manifested color textures in BC3 UNORM and five height maps
to CPU decoding; the height maps do not need GPU resources. All color mip
chains are uploaded, although baseline sampling fixes LOD zero. SREF,
environment, native blend maps and terrain cache are audit inputs only.

## Scene acceptance before timing

Both implementers export a scene audit with input hashes; crop digest/census;
terrain kind counts; model, bone, vertex and index counts; all placements;
camera values; material bindings; uploaded texture formats/mip counts; and
active render states. Sort semantic instances by plot row/column then instance
kind/ordinal for comparison. Comparison concerns values and declared tolerances,
not memory addresses or engine entity IDs.

Capture lossless images at simulation frames 0, 90 and 180 of the small scene
at P2, and frame 0 of the heavy scene. Verify visible complete patch, relief,
42 small-scene forest instances and the Warrior's changing idle pose. Compare
CPU pose/placement audit values first; an attractive screenshot cannot excuse
failed vectors. The analyst did not launch or visually accept either renderer.

## Frozen omissions

Rivers, roads, water, fog, native terrain seam composition, native shader math,
LOD, animation crossfades, effects, sound and gameplay are not part of this
baseline. Their UNKNOWNs and proposed measurements are explicit in the format
contracts. Report them as untested in the stack assessment. A pass determines
how well each stack implements **this** scene; a full-map commitment must also
consider those recorded gaps. Changes to any common convention require a new
profile revision and remeasurement of both stacks.
