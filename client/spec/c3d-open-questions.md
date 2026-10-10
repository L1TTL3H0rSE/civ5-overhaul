# C3d: rendering questions for the analyst

IMPLEMENTER 14a, 10 October 2026. These are questions, not amended contracts
or replacement vector expectations. No analyst artifacts or Firaxis binaries
were read. A4b screenshots are read-only measurement inputs. P2 is 3834x2120,
scale 2, logical 1917x1060. A4c rectangles and tolerances are unchanged.

The launch baseline reproduces A4c byte for byte: own PNG SHA256
`fda8f35d9b92d8f4da935186539bda9528dd94c2b2f49d5366d6e40b629dc6e7`;
577881 pixels over 2, RGB RMSE 24.27444132191567. Baseline vectors are
387 PASS / 3 unchanged C2-GAMECORE-exposure FAIL. The current owner DATA
snapshot drifted; the vector loader uses local copies of the original
hash-identified C3c DATA snapshots, without editing vectors or source inputs.

The own draw dump now records incoming/child clips, actual image/nine-slice
source and destination rectangles, reconstructed texture extents, and text
origin/size/baseline. These describe our renderer, not the native renderer.
Raw dumps/PNGs stay ignored under `host/work/astra/20261010-c3d/`.

## A4c-06: six labels, -24 physical pixels

**Disposition: OPEN; no geometry correction justified by the current rules.**

C2-LAYOUT-04/07 and C2-STACK-01/04/05 calculate grid
`[717,310,484,504]` and MainStack `[799,364,320,270]` at P2. At the default
1920x1080 logical viewport, the published stack is `[800,374,320,270]`;
the P2 screen change explains -1 x / -10 y logical units, exactly as our tree
reports. Six 320x45 buttons advance 45 with zero padding. C2-TEXT-01/02
gives TwCenMT22 baseline/height 15, from ascent 19 minus ascadj 4.
The own renderer centers this 15-high text within each 45-high button.

The reference ink boxes are nevertheless 24 physical pixels lower for all
six labels. Their x, width and height match. Changing the stack offset by
12 logical units would contradict the published landmark instead of
implementing its rule. Changing font baseline alone also cannot explain
Exit's different -8 displacement with the same font.

**Analyst request:** reconcile the calculated landmark with the actual
post-activation MainMenu source and final control rectangles. Specify the
GridButton caption parent/anchor/vertical-centering rule, its initialization
and size replacement, and any relevant padding or setter. Supply independent
geometry vectors for both the six-button stack and Exit at P2 and the default
viewport. If the existing landmark/vector is wrong, revise it in the analyst
track; this implementer has not changed any expected value.

Validation: the A4c-06 rebuild, all 390 vectors, three stable frames and fixed
45-region comparison are retained in `a4c-06/`; numeric before/after results
are published in the C3d evidence and progress report. This is an investigation
commit, not a closed pixel discrepancy.

## A4c-07: Exit label, -8 physical pixels

**Disposition: OPEN; bottom anchoring matches the supplied rule.**

Exit is a direct grid child, outside MainStack. Its anchor is `C,B`, inside,
offset `(0,60)`, size 320x45. C2-LAYOUT-04 gives
`y = 310 + 504 - 45 - 60 = 709`; the default-profile landmark is 719.
The draw observation has text origin `(942,724)`, size 35x15, baseline 15,
TextOffset `(0,0)` and the same TwCenMT22 Shadow as the six stack labels.
The measured ink bbox is `[1887,1451,64,27]`, versus reference
`[1887,1459,64,27]`. A separate +4 logical adjustment would be pixel tuning.

**Analyst request:** provide Exit's native final parent/rect and caption
anchor/metrics alongside A4c-06. Is a final source/layout difference affecting
the whole button, its caption, or its ancestor? Its separator is also eight
physical pixels high relative to the reference, so a text-only baseline
change is not established. Keep the independent bottom-anchor case in the
revised geometry vectors. No global menu translation or per-control offset
was introduced. Rebuild, 390 vectors and three-frame comparison: `a4c-07/`.

## A4c-05: six missing separators

**Disposition: OPEN; the own-renderer cause is established, the replacement rule is not.**

All six Images are visible, initialized, size 300x1, source crop `[0,0,300,1]`, with the real Expansion2 `bar300x2.dds` (logical 512x2, SHA256 `5b5ab8588153d0c6bfbac31025dcad5a58cbf5a32559c434e2e0f4c60741bd07`). C2-DEFAULTS-05 says TextureSize is ignored on this Image path; C2-TEXTURE-03 makes its omitted-stretch source crop equal to control size. They are not zero-size grids, missing resources, or hidden controls.

Own draw order submits each Image after its button. Their physical y positions are 816,906,996,1086,1176,1416; their incoming clips begin at 818,908,998,1088,1178,1418. Each 2-pixel-high quad is wholly above its incoming clip: the shader predicate rejects every sample. The diagnostic intersection assertions retain area zero for all six. Thus drawing under the button and zero nine-slice interiors are not the own cause.

C2-LAYOUT-03/04 defines outside anchoring, C2-STYLE-07 defines creation order and explicitly leaves the clipping pipeline unproved, and C2-SCALE-09 defines the predicate given a clip. None defines how ordinary Grid/GridButton/Stack parents produce that clip, or whether outside anchoring changes it. NoClip defaults to false here.

**Analyst request:** specify clip inheritance for an outside-anchored Image under GridButton, for its ancestor Stack, and the receiver-versus-descendant meaning of NoClip. Supply pixel/clip vectors for inside/outside children with all relevant flag combinations. Separately reconcile the reference y values 840,930,1020,1110,1200,1424 with A4c-06/07; disabling our clip would not resolve those position differences. The M1 landmark table also describes the XML separator as 300x2, whereas the actual selected control and A4c measurement are 300x1 logical (600x2 physical); please reconcile that data statement without changing the measured region. No clip was guessed or disabled. Repeat evidence: `a4c-05/`.

## A4c-01: top ornament outside the grid

**Disposition: OPEN; own parent clipping is proven, native policy remains unspecified.**

The outside-top Image has offset `(0,-29)`, size 512x128, rect `[703,211,512,128]`. C2-LAYOUT-04 yields `310 - (-29) - 128 = 211`. It uses a complete `[0,0,512,128]` source from the 512x128 reconstructed Expansion2 texture and its matching index. Its incoming clip is the parent grid `[717,310,484,504]`. Our draw therefore loses 198 physical rows above y=620 and 28 physical columns on each side; only a 484x29 logical intersection remains. The resource is present and the draw is submitted.

**Analyst request:** resolve the same clip-inheritance boundary as A4c-05 for an outside-top child of Grid. Does AnchorSide outside bypass a parent's bounds, does the parent clip only its own primitive, or is another clip owner involved? Define NoClip on both parent and child; neither has it set in our source-selected tree. C2-LIFETIME-04 concerns visibility, not geometric clipping; C2-STYLE-07 and C2-SCALE-08 retain this UNKNOWN. Removing the intersection solely because it improves the screenshot is not a contract implementation. Repeat regions `topframe.dds` and `topframe.above_grid`: `a4c-01/`.

## A4c-02: pale upper detail strip

**Disposition: OPEN; actual UV construction matches the resolved crop rule.**

The selected texture is Expansion1 `topframe_mainmenu_detail.dds`, SHA256 `6f43f9139cb1ba2c5b8460a2ffd900724e4396efe2b3a57ebd04bf3fb0258f72`, with its same-source index (`6d44ea7aead2cd7eb0455a5b00f880de93eeaf6174b838ff2cdb2fce652cc881`). The reconstructed extent is 512x32. The actual Image source is `[0,0,464,32]`, destination `[704,320,464,32]`, omitted StretchMode and zero TextureOffset. C2-TEXTURE-02/03 requires UV extent `(464/512,1)`, not stretching all 512 source pixels into 464. The parent clip also removes the leftmost 26 physical destination columns.

The mount trace chooses Expansion1 for this basename under the declared six-mount profile, while top/bottom frames come from Expansion2. C2-LOAD-10/13-15 defines lookup given eligible mounts; the actual reference-session winner/order/override flags remain C2-LOAD-19. A higher package priority or a green-looking asset is not evidence of the native winner.

**Analyst request:** identify the reference's post-activation texture/index and stylesheet winners by hash, including loose/packed override flags and active skin. If the source identity matches, specify any Image extent replacement, sampler/blend behavior and clipping that make this crop differ. Do not replace the explicit omitted-stretch rule with Fill without a revised contract/vector. Repeat region `topframe_MainMenu_Detail.dds`: `a4c-02/`.

## A4c-03: bottom trim

**Disposition: OPEN; outside-bottom geometry is consistent with the supplied anchor rule.**

The outside-bottom Image has offset `(0,-113)`, size 512x128. C2-LAYOUT-04 gives `310 + 504 - 113 = 701`, so its rect is `[703,701,512,128]`. It samples all of the reconstructed 512x128 Expansion2 bottomframe with its matching index. The incoming grid clip ends at logical y=814; the child ends at 829. Our shader therefore clips 30 physical rows below the grid and 28 physical columns on each side. The remaining 484x113 logical intersection is drawn before subsequent detail/side/button siblings.

**Analyst request:** supply the outside-bottom clipping rule together with A4c-01/05, and confirm the reference's bottomframe/index source and final geometry. Clipping explains the own truncation but does not prove the cause of every differing pixel inside the large comparison rectangle, which also contains later overlapping controls. C2-TEXTURE-04/05 is not permission to modify this Image as if it were a nine-slice Grid. C2-STYLE-07 fixes ordinary sibling order; native source/blend gates are still open. Repeat `bottomframe.dds`: `a4c-03/`.

## A4c-04: side trims and frame

**Disposition: OPEN; the observed Grid9Detail162 regions agree with C2-TEXTURE-04/05.**

The main grid keeps 80x80 corners. Its center source is `[80,80,1,1]`; the absolute center destination is `[797,390,324,344]`, or local `[80,80,324,344]` in the 484x504 grid. Horizontal edge source strips are 1x80 and vertical strips 80x1. Button grids separately retain 4-pixel borders and center `[4,4,312,37]`. The draw dump records all nine independent source/destination regions. No zero interior or shared-border-size substitution occurs.

The side flourishes themselves are Images, not Grid regions: destinations `[735,355,82,396]` and `[1102,355,82,396]`, reconstructed Expansion2 extents 98x394, and source crops `[0,0,82,396]`. Under C2-TEXTURE-03 their omitted StretchMode does not imply Fill or None. The crop omits 16 rightmost logical source columns and reaches two units beyond the texture bottom; the current shader clamps. Both destination rectangles lie within the grid clip.

**Analyst request:** confirm native side texture/index and Grid9Detail162 stylesheet/source identities, final Image size/crop, and the sampler address/edge policy for the over-height crop. Reconcile the declared 82x396 controls with 98x394 resources without editing XML or borrowing nine-slice semantics. Any proposed different grid border sizes must revise the explicit 80-pixel contract and vectors first. Repeat both WindowTrim regions plus frame: `a4c-04/`.

## A4c-08: logo

**Disposition: OPEN; no replacement sampler/blend convention is established.**

The own logo uses Expansion2 `civilzationv_logo.dds`, SHA256 `a38558797abfef41d2ec5f5ee2eed9a1adb7020cbb51be81a2ddf3d2addfa2ae`, with its same-source tiled index. Its logical texture extent is 630x200, source `[0,0,630,200]`, destination `[1287,0,630,200]`, full-screen incoming clip and branch opacity 1. The image is not clipped by another control.

Our loader reconstructs every tile including tile zero; C2-SCALE-07 is not implemented as unconditional transparency for tile zero. The shader forms `UV*extent-0.5`, clamps, fetches four neighbors, sums alpha-weighted RGB and alpha with the 1e-9 term, then divides RGB by alpha. The blend state is explicitly the inherited straight-alpha candidate (SRC_ALPHA / INV_SRC_ALPHA); the output is R8G8B8A8_UNORM. No extra image UV half-texel offset was inserted.

**Analyst request:** establish native source/index identity, applicable smooth shader path, default sampler, raster center/precision and straight-versus-premultiplied/gamma/output behavior. C2-TEXTURE-02/08, C2-STYLE-09 and C2-SCALE-08 deliberately do not select those final conventions. The smoothing formula alone does not establish the entire pipeline. Point/linear, alpha, gamma or half-texel candidates must not be selected merely by lowest reference error. Repeat `logo`: `a4c-08/`.

## A4c-09: two background pixels over tolerance

**Disposition: OPEN; P2 crop is correct under the contract, precise rounding is unresolved.**

The actual background is Expansion2 `civilzationvatlas.dds`, DXT1, 1920x1200, SHA256 `fb139d18f02169b40ac5b3270f703aec62e076da6cd51b22f444f71b09991dd7`. At P2, C2-TEXTURE-03 gives scale `1917/1920` and source `[0,0,1920,1060*1920/1917]`, height 1061.658841940532, destination `[0,0,1917,1060]`. The draw observation matches. The landmark's 1920x1080 source crop belongs to the default 1920x1080 logical viewport and must not be hardcoded into P2.

Independent RGB decoding locates the two failing background-left pixels: `(1338,1470)` reference `[110,91,63]`, own `[110,88,62]`; `(1339,1470)` reference `[133,111,76]`, own `[133,108,75]`. Both have green-channel error 3, red 0, blue 1. The strict 2/255 threshold still fails; there is no small-count exemption.

**Analyst request:** specify DXT1 endpoint/channel expansion and interpolation rounding, the explicit Linear path for a regular non-tiled texture, UV interpolation/sample precision, and final output rounding. C1 records conventional DXT storage, not exact GPU pixel equivalence; C2-TEXTURE-08/C2-SCALE-08 retain final rounding as UNKNOWN. Our CPU DXT decode uses integer channel/interpolation arithmetic before upload, another bounded candidate to resolve rather than adjust against two pixels. Keep independent boundary-color vectors. Repeat `background.left`: `a4c-09/`.
