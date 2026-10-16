# C2-TEXTURE — UI texture consumption

Container decoding and DDS/font data facts remain in C1's
`fpk-container.md` and `texture-and-font-formats.md`. This contract describes
the visible menu's consumption of those named assets.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TEXTURE-01 | CORPUS | `game-ui:FrontEnd/FrontEnd.xml:5`; `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:4,17-22,29-35` | Preserve the exact requested names, including the original spelling `CivilzationVAtlas.dds`, the menu logo/frames and button/separator textures. Asset identifiers are not asset bytes. Resolve them through the qualified candidate set in the M1 manifest, subject to the LOAD selection gate. |
| C2-TEXTURE-02 | BINARY | UI-TEXTURE-IMAGE | TextureOffset is a source origin in logical texture pixels. UV origin is TextureOffset divided by the texture's logical dimensions; UV extent is source extent divided by those dimensions. Do not reinterpret offsets as normalized UVs or multiply them by launcher scale. No additional half-texel adjustment was found in this image UV construction; final raster convention remains UNKNOWN. |
| C2-TEXTURE-03 | BINARY | UI-TEXTURE-STRETCH | Omitted StretchMode uses a source crop equal to control size and a destination equal to control size. Explicit None limits both source and destination per axis to min(control extent, texture extent). Fill uses the full texture and full control. Uniform uses the full texture and scales uniformly by the smaller control/texture ratio. UniformToFill fills the control and crops source extent according to the larger ratio, retaining TextureOffset as the crop origin. |
| C2-TEXTURE-04 | BINARY | UI-TEXTURE-NINESLICE | Grid's nine regions have independent source Size/TexStart. With zero HKerning/VKerning, retain corner extents, stretch edge centers between the adjacent corners, and stretch the center to the remaining rectangle. StateOffsetIncrement shifts source origins by the state index; it does not enlarge destination borders. Undersized/negative center extents remain outside the resolved menu case. |
| C2-TEXTURE-05 | DATA | `game-dlc:Expansion/UI/Styles_Expansion1.xml:80-89`, Grid9Detail162; `game-ui:Styles.xml:180-190`, Grid9FrameTurnsButton | Grid9Detail162 has 80×80 corners, 1×80 horizontal-edge source strips, 80×1 vertical-edge strips and a 1×1 center; center TexStart=(80,80). At 484×504 its center destination is `[80,80,324,344]`. Grid9FrameTurnsButton has 4-pixel corners and a 19×19 source center starting (4,4); at 320×45 its center is `[4,4,312,37]`. Preserve even overlapping source border coordinates exactly as declared. |
| C2-TEXTURE-06 | CORPUS | `repo:uiscale/civ5_uismooth.py:1-17,86-135`; `game-ui:FrontEnd/FrontEnd.xml:5` | AtlasLogo explicitly requests Linear and UniformToFill. Smooth=1 uses the launcher's tile-aware sampling for its supported UI shader paths, described completely for the lookup in C2-SCALE-07. A tiled DDS requires its matching index DDS; a regular DDS does not acquire an index merely because another asset has one. |
| C2-TEXTURE-07 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:21,38`; `game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:18,23` | Show/hide handlers request SetTexture and UnloadTexture on the existing controls. Preserve their geometry and control identity across those requests; resource lifetime/caching must not require reconstructing the Lua control tree. |
| C2-TEXTURE-08 | UNKNOWN | MEASURE-TEXTURE | Exact package-versus-loose-versus-skin precedence, missing-resource fallback pixels, default sampler filter, final UV/pixel-center rounding, atlas edge bleed, blend convention and undersized nine-slice behavior require later observation. Log the resolved backing path/hash and logical texture extent for every visible menu texture; capture a cropped atlas, an enlarged grid and transparent edges at scale 2/smooth=1, then compare nearest/linear candidates against the same reference. |

Rule 05's destination sizes are calculations from data plus rule 04, not
captured dimensions. Neither C1's package catalog nor a higher declared package
priority proves the winner of a texture-name collision. In particular,
Grid9Detail162's Expansion1 source must not be lost by considering only
Expansion2's stylesheet declarations.

## C2e addendum — crop, source-qualified extent and BC1 reference decoding

Rules 01–08 are retained. Rule 09 confirms rule 03; rule 11 corrects the
M1 table's separator **control** size. Rule 12 supersedes rule 05 only as
the default menu-style assumption. Rule 15 replaces rule 08's suggestion
to select a sampler candidate by reference-image comparison: observations
must identify the state, never select it by minimum image error.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TEXTURE-09 | BINARY | UI-C2E-IMAGE-EXTENT | Omitted StretchMode does not replace an Image's declared size by its texture extent, and does not clamp an over-height source rectangle. Source extent and destination extent both remain the control size. TextureOffset changes only source origin. Explicit None performs the per-axis minimum already specified by rule 03. TextureSize is not consumed by this Image parser (DEFAULTS-05); neither its presence nor a filename ending in x2 changes these rules. |
| C2-TEXTURE-10 | CORPUS | `repo:uiscale/civ5_uismooth.py:86-135`; C2-SCALE-07 | In a supported smooth lookup, clamp texel coordinates to the texture's first/last texel centers before computing taps. An over-height crop repeats the last row's value beyond the bottom; it does not shrink the quad, wrap to the top or use a border-color policy. This applies to the reconstructed logical texture before per-tap tile lookup, not the packed atlas rectangle. It does not establish the address policy of an unsupported/native sampling path. |
| C2-TEXTURE-11 | DATA | `game-ui:FrontEnd/MainMenu.xml`, separator and WindowTrim Image Size fields; `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml`, detail/WindowTrim/separator Size and TextureSize; FPK texture/index extents | The six ordinary visible separators are 300×1 controls; `bar300x2.dds` has logical extent 512×2. At scale 2 their quads are 600×2 physical pixels. Expansion1's detail is a 464×32 crop of a 512×32 resource; its sides are 82×396 crops of 98×394 resources. BaseGame MainMenu has no detail Image and uses 98×394 side controls, so the two-extra-row crop is absent there. All remain Images, not nine-slices. |
| C2-TEXTURE-12 | DATA | `game-ui:Styles.xml:798-808`, Grid9Detail140; `game-ui:FrontEnd/MainMenu.xml`, Grid Size=480.480 | For the BaseGame menu, Grid9Detail140's 70-unit borders leave a local center destination `[70,70,340,340]` at 480×480, with center source `[70,70,1,1]`. Expansion1's Grid9Detail162 retains its distinct 80-unit borders and rule-05 vector. Do not change one style's border values to impersonate the other source. |
| C2-TEXTURE-13 | CORPUS-public | [Microsoft D3D11.3 Functional Specification](https://microsoft.github.io/DirectX-Specs/d3d/archive/D3D11_3_FunctionalSpec.htm), §19.5.1–3 and §19.5.6 BC1 | BC1 decompresses before filtering. Compare unsigned RGB565 endpoints. Reference UNORM8 promotion uses MSB replication: 5-bit `(v<<3)+(v>>2)`, 6-bit `(v<<2)+(v>>4)`. For endpoint0>endpoint1, palette entries 2/3 use weights (2,1)/3 and (1,2)/3; otherwise entry 2 averages endpoints and entry 3 is transparent black. Other entries are opaque. Reference integer divisions truncate. Hardware may promote precision or round divisions within §19.5.2's error bound; reference 0 and 1 are exact. Reference-decoder vectors are not exact owner-GPU predictions. |
| C2-TEXTURE-14 | CORPUS-public | [Microsoft, Block Compression](https://learn.microsoft.com/en-us/windows/win32/direct3d10/d3d10-graphics-programming-guide-resources-block-compression), BC1; [Microsoft, Opaque and 1-Bit Alpha Textures](https://learn.microsoft.com/en-us/windows/win32/direct3d9/opaque-and-1-bit-alpha-textures), DXT1 block layout | A BC1 block covers 4×4 texels in eight bytes: two little-endian 16-bit RGB565 endpoints followed by sixteen 2-bit selectors, least-significant selector first in row order. Equality takes the three-color/transparent branch. The vectors expose endpoints, selectors and a named reference palette before any sampling, blending or framebuffer conversion. |
| C2-TEXTURE-15 | UNKNOWN | MEASURE-C2E-BC1; MEASURE-C2E-PIPELINE | Exact original-GPU BC1 interpolation/precision and output rounding cannot be inferred from the executable's compressed payload or two PNG pixels. Later capture the background resource/view format and sampler, and test the supplied BC1 blocks on the reference GPU/driver with point reads into a float target before repeating linear filtering and final output. Record whether native compressed upload or a CPU-expanded texture is used. Separately capture the logo's shader/sampler/blend/output states. Do not promote the reference decoder, an API default state, or the lowest-error candidate to the native rule. |


## C4e addendum

C4-CONTROL-10/11 separate source-window extent, explicit NormalizeTexture, and destination size; TopPanel.lua:3081-3082 uses that order. C4-CONTROL-12 specifies SetTextureAndResize success/failure while preserving source origin. Resource selection and sampler/pixel acceptance are unchanged.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.


## C4q addendum

[C4q texture](c4q-texture.md) qualifies the BC missing-companion path beyond rule 06: independent VFS lookup for the companion, accepted base DDS fallback, retained marker and unpaired logical base size. It does not make same-source indices mandatory in the original loader or authorize manufacturing one. Base-failure pixels and GPU conformance remain open.

## C4s addendum

[TextureBar](c4s-texturebar.md) owns its embedded source extents and percent
updates; ordinary Image StretchMode defaults must not be applied to it.
Normalization still divides by logical texture dimensions. C4s identifies
its native point/wrap lookup, conditional clipped smooth lookup, shader tint
and ordinary screen-UI blend. Actual owner resource/dispatch and GPU output
precision remain separately unqualified. This is not a
global resolution of C2-TEXTURE-08/15 or a change to C2-SCALE-07/11.
