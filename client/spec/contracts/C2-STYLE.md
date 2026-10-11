# C2-STYLE — colors, styles and branch opacity

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-STYLE-01 | DATA | `game-ui:ColorAtlas.xml:3-17,24-25` | Named colors include Beige=(255,255,200,255), Black=(0,0,0,255), White=(255,255,255,255), Gray=(164,164,164,255), Dark_Gray=(70,70,70,255), Green=(0,200,0,255). Beige_Black_Alpha selects Beige for Color0 and Black with alpha 200 for Color1. |
| C2-STYLE-02 | BINARY | UI-STYLE-COLOR | XML colors are byte channels, clamped individually to 0…255 and divided by 255. Missing numeric RGB channels are zero; missing alpha is 255. The separators are space, dot, comma, lowercase x, star and pipe. Decimal dots separate components here: this is not a normalized floating-point RGBA grammar. |
| C2-STYLE-03 | BINARY | UI-STYLE-COLOR | Resolve a named first token with exact byte case. An additional token overrides its alpha using byte units and clamping. Thus `Black.200` and `Black,200` have identical meaning. Unknown names fall through numeric parsing; do not apply CSS color-name semantics. Invalid-name recovery beyond this fallthrough is not a required M1 behavior. |
| C2-STYLE-04 | BINARY | UI-STYLE-INHERITANCE | Apply a resolved Style before the control's own attribute processing. Lookup tries context-local styles before global UI styles. Explicit numeric/color attributes subsequently replace their corresponding fields. Positive boolean flags are accumulated, so `Hidden="0"` does not clear Hidden set by a style; a later API SetHide(false) can clear it. Do not assume all XML properties obey one generic cascade. |
| C2-STYLE-05 | CORPUS | `game-ui:Styles.xml:19-21,180-190`; `game-dlc:Expansion/UI/Styles_Expansion1.xml:80-89` | ZoomButton contains GridData using Grid9FrameTurnsButton, whose StateOffsetIncrement is (0,27). The menu grid uses Grid9Detail162 from Expansion1; its absence in C1's M1 list is a closure gap. Load this stylesheet/texture as candidates in addition to Expansion2 styles; do not substitute another nine-slice. |
| C2-STYLE-06 | BINARY | UI-STYLE-ALPHA | BranchAlpha defaults to 1. SetAlpha sets the same branch opacity used during child traversal; it does not replace the RGB channels or XML color alpha. Traversal multiplies inherited branch opacity by the receiver's BranchAlpha. With all values in 0…1, a drawable's effective alpha is its own color/texture alpha times that product. Values beyond that interval reach later rendering stages; saturation there is unresolved. |
| C2-STYLE-07 | BINARY | UI-STYLE-DRAW | Ordinary children are drawn in creation order, skipping hidden and mouse-over-suppressed branches; later siblings can cover earlier ones. Popup contexts additionally use the popup pass. NoClip is not a visibility flag. The exact clipping/blending pipeline is not proved by logical draw order. |
| C2-STYLE-08 | BINARY | UI-STYLE-PALETTE | Context ColorSet is selected first, then explicit Color0…Color3 override individual entries. Label palettes inherit the context unless explicitly overridden. Context palette entries default to white; font style layers select the relevant entries. Use the actual ggxml Shadow layer specification rather than inventing a drop-shadow offset. |
| C2-STYLE-09 | UNKNOWN | MEASURE-STYLE | Style-to-style aliases/cycles, all state precedence combinations, selected/disabled/hover color interaction, premultiplied versus straight-alpha blend and gamma behavior remain unresolved. Later render overlapping half-alpha boxes, a Shadow label and ZoomButton in normal/hover/pressed/disabled states; log state, palette and alpha; capture the same client pixels with smooth=1. No-AA geometry must be separated from font-edge differences. |
| C2-STYLE-10 | BINARY | UI-INPUT-CONSTANTS | ButtonStates exports eNormal=0, eMouseOver=1, eMouseDown=2 and eDisabled=3. These are state indices, distinct from Mouse callback slots. Their values alone do not define simultaneous hover/disabled/selected precedence. |
| C2-STYLE-11 | BINARY | UI-STYLE-REGISTRY | While populating one color/palette registry, the first definition of a given exact Name is retained; later Color or ColorSet definitions with that same name are skipped. This rule is within one registry. It does not choose between different active skin registries or establish their registration order. |

Normalized expected colors in vectors use values such as 200/255, never an
assumed eight-bit framebuffer result. Logical alpha multiplication is not a
license to choose arbitrary GPU blending or color-space behavior.

## C2e addendum — primitive order and stylesheet qualification

Rule 13 supersedes rule 05's unconditional **menu style choice**, while its
ZoomButton facts remain valid. The earlier Expansion1 style and its vectors
remain valid for an explicitly selected Expansion1 fixture.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-STYLE-12 | BINARY | UI-C2E-DRAW-ORDER | Grid and Image submit their own drawable content before ordinary children. GridButton submits its embedded grid first, its ordinary children in creation order second, and its built-in caption last. Hidden/mouse-over suppression remains rule 07. Clip dispatch follows C2-LAYOUT-10–14 at submission; it does not reorder surviving children or place all outside children in a later overlay pass. Stack's child order is its flow/declaration traversal, including outside children. |
| C2-STYLE-13 | DATA | `game-ui:FrontEnd/MainMenu.xml`, Grid Style=Grid9Detail140; `game-ui:Styles.xml:798-808`, Grid9Detail140; `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml`, Grid Style=Grid9Detail162 | The BaseGame menu selected under C2-LOAD-26 requests Grid9Detail140 from base Styles.xml, with 70×70 corners and center source (70,70,1,1). It does not request Grid9Detail162. Keep source selection and style lookup connected; loading a candidate Expansion1 stylesheet is not evidence that its grid style is used by the displayed menu. |
| C2-STYLE-14 | UNKNOWN | MEASURE-C2E-PIPELINE | Smooth lookup returns unpremultiplied RGB after its alpha-weighted sum, but this alone does not prove the bound blend state. Static renderer state registries contain several blend/sampler alternatives; the complete menu draw-to-state binding and final render-target/presentation chain were not established here. A later GPU capture must record the logo/background draw's blend factors/operations/write mask, samplers, shader hashes, viewport/scissor, SRV/RTV formats, swapchain format and any final conversion pass. Distinguish RGB blending, destination alpha and sRGB conversion. Do not choose straight/premultiplied alpha or gamma by lowest PNG error. |


## C4c addendum

C4-GLYPHS-01 resolves a loaded nonempty font style table missing an exact requested name: select index zero. Inline icons use the dedicated glyph path in C4-GLYPHS-02, not a lookup of the surrounding named style in FontIcons. State precedence and GPU compositing are not resolved by this fallback.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4e addendum

C4-CONTROL-07/08/13 provide typed API color setters rather than XML byte-color parsing. C4-CONTROL-17 reads the receiver BranchAlpha without multiplying ancestors or drawable alpha. C4-ANIMATION specifies when AlphaAnim updates that value; blending/gamma remain unmeasured.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
