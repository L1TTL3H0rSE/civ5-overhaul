# C6-PIPELINE — C6c addendum, computational family

ANALYST under decision 14a. Normal strategic terrain, ordinary sprites and
bounded procedural shader observations. These semantic slots describe the
observed inputs, not an ABI or a requirement to reproduce native packing.
Identities and area bounds: [source profile](../c6c-source-profile.json) and
[provenance](../c6c-provenance.md). No bytecode or shader listing is supplied.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-PIPELINE-01 | BINARY | UI-C6C-MAPSHADER; UI-C6C-TERRAIN-PLACEMENT; UI-C6C-DRAW-ENTRY | Normal terrain consumes position XY; stored vertex UV, Z/height, normal and color do not affect this branch. Per-draw constant row 0 is size XY and origin-minus-copy-pan XY; row 1 is UV scale XY and UV origin XY. Global row 0 XY is viewport/zoom. Output clip XY=(2*relativeX/(Vw/z),-2*relativeY/(Vh/z)), Z=0,W=1. UV is interpolated linearly. The terrain shader does not consume the separate font/UI orthographic matrix. |
| C6-PIPELINE-02 | BINARY | UI-C6C-MAPSHADER | The normal terrain pixel stage samples texture slot 0 with sampler 0, copies sampled RGB and outputs alpha 1. It has no alpha discard, palette multiplication, relief lighting or second texture sample. Terrain DDS alpha does not cut the hex silhouette; the four triangles do. Semantics agree in the registered shader-model 4.0, 4.1 and 5.0 alternatives; the actual P2 alternative remains a capture fact. |
| C6-PIPELINE-03 | BINARY | UI-C6C-MAPSHADER; UI-C6C-SPRITES | Ordinary feature/wonder/relief and supplied-cell river pixel stages copy sampled RGBA from texture 0/sampler 0. The ordinary quad vertex stage carries UV through and applies size/relative origin then the same viewport/zoom conversion. Its forwarded constant color is not read by this pixel stage; do not multiply these sprites by an invented tint. |
| C6-PIPELINE-04 | BINARY | UI-C6C-SAMPLER; UI-C6C-TERRAIN-LOADER | Texture slot 0 selects the native sampler descriptor with linear minification, magnification and mip interpolation; U/V/W address modes repeat; mip bias 0, minimum LOD 0 and maximum LOD float32 maximum. It is a non-comparison, non-anisotropic sample. Sampler lookup selects the ordinary texture view, not the alternate view selected by other descriptors. DDS HD mip selection remains C6-ART-07. Final render-target color space and native selected view format still require A6-C6C-BASE. |
| C6-PIPELINE-05 | BINARY | UI-C6C-BLEND; UI-C6C-DRAW-ENTRY | The strategic draw group selects blending enabled: RGB = sourceRGB*sourceAlpha + destinationRGB*(1-sourceAlpha), ADD; alpha = sourceAlpha+destinationAlpha, ADD, both alpha factors ONE. RGBA writes enabled, independent blending and alpha-to-coverage disabled, sample mask all bits set. Clamping/quantization belongs to the target format. Vectors explicitly use a UNORM target and clamp alpha to [0,1]; do not infer that target from those vectors. Terrain alpha 1 consequently replaces RGB. |
| C6-PIPELINE-06 | BINARY | UI-C6C-RASTER; UI-C6C-DRAW-ENTRY | The strategic group selects depth testing off, depth writes off, stencil off, solid fill, no face culling, depth clipping on, zero depth/slope bias and scissor off. The renderer can select a multisample raster variant according to the target; this does not fix the actual sample count, resolve or HUD clipping. No native half-pixel correction is present in the inspected terrain vertex transform; precise coverage remains capture-only. |
| C6-PIPELINE-07 | UNKNOWN | A6-C6C-BASE | Resolve actual P2 viewport and scissor at draw, selected shader hashes, input/index bindings, render targets/SRV formats and color space, samples/resolve/postprocessing, and final GPU ordering. Static group defaults and CPU enqueue subsequence do not prove no later override or complete composited-pixel equality. |
| C6-PIPELINE-08 | BINARY | UI-C6C-PROCEDURAL | Three bounded color-only branches sample no DDS: one occlusion branch outputs black with alpha float32(.6); a supplied-color branch copies RGBA; a soft edge branch outputs white with alpha=(1-edgeCoordinate)*opacity. The ownership-border branch samples two generated team-color entries at (selector/256,0) and (selector/256+.5,0). It uses the first RGB with alpha 1 for edgeCoordinate<=.3, otherwise the second RGB with alpha 1.42-1.4*edgeCoordinate. This is shader behavior for supplied inputs, not a resolved fog/owner cache producer or border topology. |

Computational groups: `constants` (01), `terrain-color` (02),
`sprite-color` (03), `repeat-filter` (04), `blend` (05),
`procedural-darken`, `procedural-color`, `procedural-edge` and
`procedural-border` (08), ten vectors each. `repeat-filter` uses an explicit
synthetic 2x2 single-mip texture to check repeat and bilinear sampling;
it makes no native texel claim. Rule 06 has state expectations attached to
the blend cases. No native shader is executed by these vectors.
Floating expectations allow 0.00001 for screen/artwork/constant coordinates
and 0.000001 for normalized coordinates and colors; integer/state fields
are exact. This does not prescribe floating instruction order or raster coverage.

## C6e addendum

[C6-UNITS](C6-UNITS.md), [C6-CITIES](C6-CITIES.md),
[C6-BORDERS](C6-BORDERS.md), [C6-ROUTES](C6-ROUTES.md) and
[C6-FOG](C6-FOG.md) specify additional supplied-input shader formulas.
They retain this family's blend, sampling and actual-target boundaries.
[C6-GRID](C6-GRID.md) qualifies only the clear-labelled stage and conditional
gap composition, not a measured black native clear. Fifteen relevant shader
roles were compared across their registered 4.0/4.1/5.0 alternatives;
identities and limits are in C6e provenance.
