# A4c measurements for C3d

**Verdict: FAIL.** Same P2 client rectangle 3834x2120, scale 2; no registration, resampling or masks. RGB values below are byte units (0..255). Causes are hypotheses from published client contracts and our own dumps, not native binary analysis.

The 99 C2c vector failures already exist on launch main (291 PASS / 99 FAIL) and remain unchanged. Do not treat this pass as completion of C3c.

## Measured discrepancies

### A4c-01 - Top ornament clipped/absent above grid

Classes: layout offset, missing texture/atlas slice.

Top image tree rect [1406,422,1024,256] extends 198 physical rows above parent grid y=620. Its resource and index were read from Expansion2UITextures.fpk.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| topframe.dds | [1406, 422, 1024, 256] | 235 | 68.345082 | 114806 / 262144 |
| topframe.above_grid | [1406, 422, 1024, 198] | 229 | 53.393587 | 59146 / 202752 |

Hypothesis: Investigate parent/child clipping and NoClip traversal for the outside-anchored ornament; resource absence alone is not supported by own read log.

Basis: C2-STYLE-07; C2-SCALE-09; C2-LAYOUT-03/04; own tree and m1-assets.json. Causality NOT VERIFIED.

### A4c-02 - Flat pale upper detail strip differs from reference green/gold trim

Classes: missing texture/atlas slice, style/color.

Own tree uses detail rect [1408,640,928,64]; own source dump selects its Expansion1 texture/index while top/bottom frame textures come from Expansion2.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| topframe_MainMenu_Detail.dds | [1408, 640, 928, 64] | 235 | 96.264747 | 57136 / 59392 |

Hypothesis: Check effective skin/source choice and detail source extent/UV against the contract; native winning sources remain unverified.

Basis: C2-LOAD; C2-TEXTURE-02/08; C2-STYLE-04/05; m1 asset set. Causality NOT VERIFIED.

### A4c-03 - Bottom trim and lower flourishes differ

Classes: missing texture/atlas slice, nine-slice border.

Bottom image [1406,1402,1024,256] extends 30 rows below parent grid bottom=1628; own source dump reads Expansion2 bottomframe and index.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| bottomframe.dds | [1406, 1402, 1024, 256] | 255 | 67.070684 | 139273 / 262144 |

Hypothesis: Check bottom child clipping and trim/grid composition before changing art or offsets; original sources are unknown.

Basis: C2-STYLE-07; C2-TEXTURE-04/05/08; own tree. Causality NOT VERIFIED.

### A4c-04 - Left and right frame borders/flourishes differ

Classes: nine-slice border, missing texture/atlas slice.

Own side rectangles are [1470,710,164,792] and [2204,710,164,792], inside grid [1434,620,968,1008]. Own sources read Expansion1 Grid9Detail162 but Expansion2 side trims.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| WindowTrimLeft.dds | [1470, 710, 164, 792] | 255 | 66.214482 | 99543 / 129888 |
| WindowTrimRight.dds | [2204, 710, 164, 792] | 254 | 66.378083 | 97439 / 129888 |
| frame | [1434, 620, 968, 1008] | 255 | 65.455030 | 439313 / 975744 |

Hypothesis: Check independent nine-slice border extents and skin selection; do not infer native geometry or package choice from a whole-frame score.

Basis: C2-TEXTURE-04/05; C2-STYLE-05; own tree and source dump. Causality NOT VERIFIED.

### A4c-05 - Six thin separators missing from own pixels

Classes: missing control, layout offset.

All six bar300x2 controls exist and are marked visible. Each [600,2] rect lies exactly two pixels above its parent button top. Reference lines occur 24 px below own tree positions for the first five, 8 px for Exit.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| separator-1.reference-position | [1618, 840, 600, 2] | 240 | 170.862037 | 1100 / 1200 |
| separator-2.reference-position | [1618, 930, 600, 2] | 239 | 168.788526 | 1100 / 1200 |
| separator-3.reference-position | [1618, 1020, 600, 2] | 238 | 168.254840 | 1100 / 1200 |
| separator-4.reference-position | [1618, 1110, 600, 2] | 240 | 164.695691 | 1097 / 1200 |
| separator-5.reference-position | [1618, 1200, 600, 2] | 241 | 166.289091 | 1100 / 1200 |
| separator-6.reference-position | [1618, 1424, 600, 2] | 238 | 160.803955 | 1128 / 1200 |

Hypothesis: Investigate child clipping outside parent and button/stack anchors; existence and texture read rule out assuming the controls were never constructed.

Basis: C2-LAYOUT-03/04/06; C2-STYLE-07; C2-SCALE-09; own tree parent-child relationships. Causality NOT VERIFIED.

### A4c-06 - First six labels are 24 physical pixels too high

Classes: layout offset, text metric.

All six threshold bboxes have own-reference [0,-24,0,0]. Their measured x/width/height agree; native baseline and hit boxes are unverified.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| SinglePlayerButton | [1598, 728, 640, 90] | 253 | 78.859715 | 15186 / 57600 |
| MultiplayerButton | [1598, 818, 640, 90] | 252 | 65.254510 | 9490 / 57600 |
| ModsButton | [1598, 908, 640, 90] | 251 | 49.716205 | 6135 / 57600 |
| OptionsButton | [1598, 998, 640, 90] | 251 | 55.094607 | 7696 / 57600 |
| OtherButton | [1598, 1088, 640, 90] | 245 | 48.315992 | 6605 / 57600 |
| ExpansionRulesSwitch | [1598, 1178, 640, 90] | 251 | 40.007582 | 4699 / 57600 |

Hypothesis: Check MainStack/ancestor vertical anchoring and text baseline placement; a common stack offset is a candidate, not a proven renderer defect.

Basis: C2-LAYOUT-04/07; C2-STACK; C2-TEXT; own tree and label offsets. Causality NOT VERIFIED.

### A4c-07 - Exit label is 8 physical pixels too high

Classes: layout offset, text metric.

Exit threshold bbox has own-reference [0,-8,0,0], unlike the six-button stack.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| ExitButton | [1598, 1418, 640, 90] | 248 | 61.078290 | 11856 / 57600 |

Hypothesis: Check Exit bottom anchoring independently of MainStack. Do not apply one global menu translation.

Basis: C2-LAYOUT-04/07; own Exit rect and label offsets. Causality NOT VERIFIED.

### A4c-08 - Logo pixel mismatch despite same comparison rectangle

Classes: style/color, missing texture/atlas slice.

Logo rect is [2574,0,1260,400]; own dump reads Expansion2 logo and index. Placement equality is not independently established by rect equality.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| logo | [2574, 0, 1260, 400] | 103 | 7.495231 | 78863 / 504000 |

Hypothesis: Check smoothing, alpha/color and atlas sampling; native texture/source selection remains unverified.

Basis: C2-SCALE-07/08; C2-TEXTURE-02/08; C2-STYLE-09; own source dump. Causality NOT VERIFIED.

### A4c-09 - Small non-text background error exceeds strict channel tolerance

Classes: style/color.

Left background rectangle avoids all menu/logo controls: 2 of 2968000 pixels exceed 2; maximum=3. Full background tree rect also includes overlaid UI and is not an isolated background layer.

| Region | Physical x,y,w,h | Max channel | RGB RMSE | Pixels >2 / total |
|---|---|---:|---:|---:|
| background.left | [0, 0, 1400, 2120] | 3 | 0.610804 | 2 / 2968000 |

Hypothesis: Candidate rounding/sampling/color difference; the contract has no small-pixel-count exemption.

Basis: C2-SCALE-07/08; C2-STYLE-09; own background tree rect. Causality NOT VERIFIED.

## Label threshold offsets

Own minus reference, physical pixels; these are ink bounds, not verified baselines/hit rectangles. Button search uses the central half of the own control; threshold min(R,G,B)>=145, channel spread<=80, interior 8-connected components of at least 3 pixels. Version uses its full label rect. This diagnostic search never changes pixel metrics or masks comparison regions.

| Label | Reference x,y,w,h | Own x,y,w,h | Delta x,y,w,h |
|---|---|---|---|
| SinglePlayerButton.label | [1786, 784, 266, 29] | [1786, 760, 266, 29] | [0, -24, 0, 0] |
| MultiplayerButton.label | [1803, 875, 231, 28] | [1803, 851, 231, 28] | [0, -24, 0, 0] |
| ModsButton.label | [1863, 964, 111, 29] | [1863, 940, 111, 29] | [0, -24, 0, 0] |
| OptionsButton.label | [1836, 1054, 164, 29] | [1836, 1030, 164, 29] | [0, -24, 0, 0] |
| OtherButton.label | [1860, 1144, 116, 29] | [1860, 1120, 116, 29] | [0, -24, 0, 0] |
| ExpansionRulesSwitch.label | [1886, 1234, 64, 29] | [1886, 1210, 64, 29] | [0, -24, 0, 0] |
| ExitButton.label | [1887, 1459, 64, 27] | [1887, 1451, 64, 27] | [0, -8, 0, 0] |
| VersionNumber.label | [1859, 2074, 121, 22] | [1859, 2074, 121, 22] | [0, 0, 0, 0] |

## Limits

Displayed 1.0.3.279; threshold bbox [1859,2074,121,22] in both; plain control metrics max=2, RMSE=0.6336210969060645, pixels>2=0. This regional result does not establish M1 PASS.

Font-AA rim NOT APPLIED: tree has no glyph/layer coverage. Shadow and baseline equality, original source/provider/reload state and logical/hit rectangles remain NOT VERIFIED. No tolerance was relaxed. Full metrics, exact commands, hashes and diagnostic separator edge measurements are in [A4c evidence](../../stand/evidence/a4c-m1-comparison.json). Pixel artifacts remain ignored under `host/work/astra/20261010-a4c/`.
