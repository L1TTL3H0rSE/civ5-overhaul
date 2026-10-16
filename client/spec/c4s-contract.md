# C4s — TextureBar and remaining progress defaults

ANALYST under decision 22 / 14a. Implementers receive **client/spec only**.
Scope: decisions 21, 22, 27, 83, 99; M2 stage 3; C4q/C4r renderer follow-on.
This is a static control/submission contract, not an original-client frame or
permission to remove a remaining GPU diagnostic. No game or engine was run.

TextureBar construction, both percent setters, source windows, draw order,
color inputs, size/position mutation, native shader/sampling and normal screen
UI blend equation are **FOUND**.
The ten TopPanel Bars use a different native class. Meter defaults are checked
again; its complete radial raster remains open. The conditional clip/smooth
path is identified; the actual owner-frame dispatch/resource pair and GPU
precision still need the named observation below. These limitations prevent
claiming exact final pixels or a new M2 PASS.

## Evidence and scope

Read corpus/data first, then the copied executable by UI area. Executable
SHA256: `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
[Data](c4s-data.json) contains source identities, selected-context declarations,
the 18 screen-HUD declarations and measured texture/index candidates. Counts
are declarations, including hidden controls and templates, not live objects:

| Scope | Bar | TextureBar | Meter | Total |
|---|---:|---:|---:|---:|
| Existing M2 screen-HUD inventory | 10 | 5 | 3 | 18 |
| Selected XML in the M2 context manifest | 37 | 29 | 8 | 74 |

The three BuildMeter runtime instances in C4r come from one template declaration.
All three progress classes named in C4-PROGRESS-10/11 are covered for defaults;
only Bar and TextureBar now have bounded rectangular submission contracts.
This is not an assertion that all declarations are visible in the owner save.
Progress-looking Images, Boxes, Sliders and ScrollPanels keep their own C2 rules.

## TextureBar construction and initialization

**BINARY UI-C4S-TEXTUREBAR / UI-C4S-IMAGE / UI-C4S-RENDER.** A new TextureBar
has p=q=0, Direction=Right, TextureOffset=(0,0), both piece placements=(0,0),
white opaque primary, stored white shadow with alpha 0.5, and shadow disabled.
Common Size/Offset start at zero and BranchAlpha at one. Both embedded images
receive the same successfully loaded Texture resource; there is no separate
ShadowTexture reader. Texture lookup records the full logical source extent
(TW,TH) in each piece. Initialization sets destination extent to control (W,H)
and source origin to TextureOffset=(TX,TY), leaving that source extent intact.
It copies ShadowColor to the second piece and **does not apply p or q**.
Consequently initialized p=0 is not an empty primary image. These statements
assume a valid loaded texture and completed ordinary initialization.

**BINARY UI-C4S-TEXTUREBAR / UI-C4S-RENDER.** ShadowColor parses a color and
enables the second piece even without HasShadow. HasShadow beginning with
case-insensitive `t` or literal `1` enables it; false/zero does not clear an
already enabled style/ShadowColor state. Direction only recognizes initial
U/D/L, case-insensitively; other initials preserve the prior direction. Thus
explicit Right does not undo an Up style. Ordinary Color dispatches to a no-op
for this class and does not tint the primary. ShadowAlpha, ShadowTexture,
StretchMode and Sampler are not read by this class's XML/base path. Do not
borrow Meter or Image attribute semantics. Named-color parsing remains C2/C4o.

## Percent geometry

**BINARY UI-C4S-TEXTUREBAR.** For finite supplied p and finite nonnegative
resolved axis extent A, narrow p to binary32 and clamp to [0,1]. Form the
binary32 product p*A; let k be its nearest integer, ties away from zero.
For the nonnegative domain this is floor(product+0.5), with the addition
performed at the wider rounding step, not a second binary32 rounding.
The setter stores p and changes only the primary piece's active axis:

| Direction | Axis | Destination placement on axis | Destination extent | Source origin on axis | Source extent |
|---|---|---|---|---|---|
| Right | x | unchanged (initially 0) | k | unchanged (initially TX) | k |
| Down | y | unchanged (initially 0) | k | unchanged (initially TY) | k |
| Left | x | W-k | k | TX-k | k |
| Up | y | H-k | k | TY-k | k |

The nonactive destination extent remains its initialized value; the nonactive
source extent remains the full logical texture extent. This is not the ordinary
Image default crop and is not a full-texture stretch into a shortened quad.
Up/Left source intervals **end** at TextureOffset, and can be negative. Do not
replace them with `TextureOffset + remainingExtent`. Recompute normalized UV
origin and extent by dividing each source component by (TW,TH), storing
binary32 results. This normalization has no half-texel addition or UV clamp.
The rule describes submitted UVs, not a final shader's address policy.

**BINARY UI-C4S-TEXTUREBAR.** SetPercent changes only p and primary geometry.
SetPercents first applies p, then applies q independently. The second setter
clamps/stores q; q<=0 disables the shadow and leaves its old geometry intact.
q>0 enables it, irrespective of initial HasShadow, and applies the table to
the second piece. q is an absolute value, never p+q or max(p,q).

**BINARY UI-C4S-TEXTUREBAR.** After SetPercent(0), the primary's active extent
is zero; its submission is still requested, followed by normal children.
After SetPercent(1), its active source/destination length is W or H, not TW
or TH. Initialization without a setter and SetPercent(1) can therefore differ.
SetPercents(0,positive) can draw only the second piece with nonzero area;
SetPercents(0,0) disables it too. None of these statements hides the control.

## Draw, alpha and mutation

**BINARY UI-C4S-TEXTUREBAR / UI-C4S-IMAGE.** Add parent origin, anchored
control origin and per-piece placement. Request the enabled second piece
first, primary second, then normal children. Each piece carries its own RGBA
and the binary32 product of inherited opacity and control BranchAlpha through
the ordinary image path. Shadow is the same resource with its own tint/crop,
not a blurred or displaced copy. Do not pre-bake opacity into the DDS or draw
shadow over foreground. The shader/blend rules below complete the arithmetic;
target conversion and exact edge coverage remain separate limitations.

**BINARY UI-C4S-MUTATION / UI-C4S-STATE.** The direct SetSize path updates
control extent, anchoring and bounds but does not rebuild either embedded
image or replay its percent. A later percent setter uses the new active-axis
control extent, while the other embedded extent stays as initialized. Direct
SetOffset floors its components and reanchors; it does not change source UVs.
ReprocessAnchoring does not replay crop state. This covers the inspected
ordinary initialized control path, not reconstruction, reparsing, animation
or an unexamined texture-resource replacement API.

**BINARY UI-C4S-PIPELINE / UI-C4S-RENDER.** TextureBar's native image sampler
request maps to MIN_MAG_MIP_POINT and WRAP U/V/W; the image material carries
that request for both packed texture and index resources. The enum meanings
were cross-checked with the installed Microsoft SDK declarations. Sampler
selection and the launcher's shader-group numbering are different namespaces;
the program mapping was established separately as follows.

## C4s addendum — shader, sampling and screen-pass blend

**BINARY UI-C4S-PIPELINE.** Following the two image dispatch paths through
batch registration, program selection and the embedded DX11 shaders identifies
MenuShader's basic textured program for ordinary TextureBar drawing and its
clipped textured program for clip dispatch. Queued/direct submission forms
preserve this choice. Shader identities are in [data](c4s-data.json), without
binary locations. The ordinary unit quad has white opaque vertex colors.

For valid tile-indexed resources, the native programs use mip-zero point
lookup. They select an index cell from floor(UV*indexExtent), retain the
fractional position inside that cell, sample its center with WRAP, decode the
tile number, and sample the corresponding atlas texel center. Tile zero is
not an automatic transparent result. On aligned valid tile grids and exactly
represented interior coordinates this selects
`floor(UV*logicalExtent) modulo logicalExtent` on each axis. Thus negative
Up/Left coordinates wrap in this native path. Regular unindexed resources
use the bound point/wrap hardware sample with implicit LOD. GPU interpolation
at boundaries, BC decoding precision and output quantization are not certified
by these mathematical interior examples.

**CORPUS repo/uiscale/civ5_uiscale.pyw:173-215,523-549;
repo/uiscale/civ5_uismooth.py:86-150; BINARY UI-C4S-PIPELINE.** The clipped
program corresponds to this launcher's smooth group4. When that replacement
is applied, C2-SCALE-07/09/11 supplies clamped logical four-tap alpha-weighted
lookup and scaled clip testing. Hardware WRAP does not affect those explicit
loads. The helper does not select the ordinary unclipped program; with smooth
off the native lookup remains. Do not infer dispatch from smooth=1 alone.

**BINARY UI-C4S-PIPELINE.** Let T be the selected sample, C the piece tint,
and a the submitted inherited/control branch opacity. The vertex/pixel stages
produce RGB=T.rgb*C.rgb and alpha=T.a*(C.a*a). RGB is not premultiplied here.
The two inspected normal screen-UI pass arrangements bind RGB ADD with
SRC_ALPHA/INV_SRC_ALPHA, and alpha ADD with ONE/ONE, all RGBA writes enabled,
alpha-to-coverage off and independent blending off. Before target conversion,
with shader output S and prior destination D:

`result.rgb = S.rgb*S.a + D.rgb*(1-S.a)`

`result.a = S.a + D.a`

The alpha channel therefore does not use the usual source-over alpha formula.
Values above one in the vectors are pre-conversion results, not assertions
about a particular target's clamp. This qualifies the ordinary screen pass;
offscreen/custom passes and final color-space/output conversion remain outside
the claim. Bar's embedded Boxes use the same shader family with a color-only
pixel program: RGB=C.rgb, alpha=C.a*a, followed by this screen-pass blend.

## Owner inputs and expected row 19 behavior

**CORPUS UnitPanel.xml:143; UnitPanel.lua:335-364.** BuildMeter is 64x64,
Direction=Down, Texture=64x64FrameButtons.dds, HasShadow=1,
ShadowColor=White,99. Its enclosing button supplies the -7 horizontal offset.
When an item is resolved, UpdateCity calls SetPercents(0,q); for positive
productionNeeded, q=1-max(0,productionStored/productionNeeded), otherwise q=0.
The setter performs its own clamp. If no item resolves, that source branch
does not call SetPercents; retained initialization/state matters. Gameplay
inputs remain supplied by source/core, not invented by the renderer.

**DATA c4s-data.json.** Both measured packed 64x64FrameButtons candidate pairs
have logical extent 64x256, despite the name and 64x64 control. Their bytes
differ, and packed-container precedence is not newly qualified. For a valid
selected pair and q=0.5, the second piece is a 64x32 top crop, UV origin (0,0),
UV extent (1,0.125), tint alpha 99/255; primary has height zero. q=1 gives
64x64 and UV extent (1,0.25). Before a setter, both pieces instead use full
64x256 source extent stretched into 64x64 destinations. These are conditional
expectations, not a claim that either q occurred in C4r's three recorded frames.

## Bar and Meter

**BINARY UI-C4S-STATE; CORPUS TopPanel.xml; C4-QBAR-01/02.** Bar contains two
colored Boxes, not TextureBar images. Constructor Direction=Right; foreground
green opaque; background black opaque but disabled. Initialization makes both
pieces full Size; it does not apply a percent. FGColor changes foreground;
BGColor both changes and enables background. Direction has the same U/D/L
reader as above. Up/Left round the *unfilled* portion; Down/Right round the
filled portion. Keep the C4q foreground and optional background rectangles,
background-before-foreground order and branch alpha. The ten TopPanel pieces
all explicitly select Up and FGColor; their five Shadow names are ordinary
earlier siblings with alpha 128, not TextureBar's second piece. C4r's final
receipt already closes row 103's ten Bar submissions; it is not a new C4s gain.

**BINARY UI-C4S-METER; C4-WIDGETS-12/13/14.** Fresh static checks confirm
Meter p=q=0, white primary, ShadowAlpha=0.5 and shadow initially off. Its XML
reads Color and scalar ShadowAlpha, not ShadowColor. With shadow enabled,
shadow RGB copies primary RGB; its alpha is the independent ShadowAlpha.
Half extents use round(W/2), but the right shadow source origin uses exact
W/2 while the right primary source origin uses the rounded half. Preserve
the existing right-shadow, optional left-shadow, right-primary, optional
left-primary order and radial-state rules. The three screen-HUD Meters are
ResearchMeter and two EndTurnTimeMeter variants. Their authored ShadowColor
does not override the constructor ShadowAlpha.

## Remaining boundary

**UNKNOWN MEASURE-C4S-PIPELINE.** Capture the actual selected base/index
resources, actual shader/override dispatch, sampler, blend, scissor and output format
for the original unchanged BuildMeter at 0, half and 1 plus the owner frame.
Record both percentages and whether setters ran. This separates control
state, source identity and the applicable qualified sampling path without selecting a candidate
by minimum image error. This task did not perform or authorize that run.

**UNKNOWN MEASURE-C4S-METER.** Preserve C4-WIDGETS-15's radial raster gate.
**UNKNOWN MEASURE-C4S-MUTATION.** Non-finite values, negative extents,
unrepresentable huge inputs, resource failure/replacement and reconstruction
after initialization are outside this bounded contract; propose explicit
original-control state/command observations before extending it.

Rule-indexed families and vectors are listed in [the family index](c4s-families.json);
the [handoff](c4s-handoff.md), [unresolved ledger](c4s-unresolved.md) and
[provenance](c4s-provenance.md) distinguish implementable state from pixel gates.
