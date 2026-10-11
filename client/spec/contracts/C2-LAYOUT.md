# C2-LAYOUT — logical geometry

Scope: the menu's Context, Grid, Image, Box, Label, GridButton and Stack.
Text and stacks replace their own measured size as described in their contracts.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LAYOUT-01 | CORPUS | `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:6,9,17,18,24` | Accept the owner's punctuation unchanged: `Offset="0.32"` represents `(0,32)` and `Size="360.394"` represents `(360,394)`. These are two-component attributes, not decimal scalars. |
| C2-LAYOUT-02 | BINARY | UI-LAYOUT-PAIR | Pair token separators are space, dot, comma, lowercase `x`, `*`, and `\|`. Numeric tokens are read in base ten. A component beginning with `F` or `f` uses the corresponding logical **screen** dimension; `Full` in a nested control is not its parent's extent. Full size components are marked for screen-size refresh. |
| C2-LAYOUT-03 | BINARY | UI-LAYOUT-ANCHOR | Horizontal anchors use L/C/R; vertical anchors T/C/B. Comparison of the first character is case-insensitive. Missing/unrecognized horizontal and vertical selectors choose L and T. `AnchorSide` selects outside on O/o, inside otherwise, independently on each axis. |
| C2-LAYOUT-04 | BINARY | UI-LAYOUT-ANCHOR | For parent width P, control width W and offset O: left-inside x=O; left-outside x=−O−W; right-inside x=P−W−O; right-outside x=P+O; center x=round((P−W)/2)+O. Apply the same rule vertically with top/bottom. Center ignores inside/outside. Round ties away from zero. These are offsets relative to the parent's origin; absolute position adds ancestor origins. Without a parent, use the offset. |
| C2-LAYOUT-05 | BINARY | UI-LAYOUT-SETTERS | `SetOffsetVal`/the two-component offset setter floor each supplied value, including negatives, and reprocess anchoring synchronously. Size setters retain floating-point sizes and reprocess synchronously; do not impose a universal integer-size conversion. XML parsing and API offset setters are separate conversion paths. |
| C2-LAYOUT-06 | BINARY | UI-LAYOUT-INVALIDATION | `ReprocessAnchoring` recomputes the receiver, updates its bounds, then traverses descendants in child order. `GetSize*` reports control size, not the union of descendants. The ordinary parent reference is its size; a ScrollPanel uses its visible interior for its child anchors (incidental P1 finding). |
| C2-LAYOUT-07 | DATA | `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml`, Grid Size/Offset, Civ5Logo Size/Anchor, MainStack Offset, ExitButton Anchor/Offset | At logical 1920×1080 the specified grid is `[718,320,484,504]`, Civ5Logo `[1290,0,630,200]`, MainStack `[800,374,320,270]`, ExitButton `[800,719,320,45]`, after the six-button stack is measured. These are calculated landmarks using rules 01–06 and C2-STACK, not screenshot measurements. |
| C2-LAYOUT-08 | UNKNOWN | MEASURE-LAYOUT | Missing/malformed pair recovery, negative-size rendering, minimum/maximum constraints, nonzero Grid padding and type-specific size replacement outside the stated cases are not established. Later display nested 101×81 and 200×100 parents with omitted components, negative sizes, odd centered sizes and fractional API offsets at scales 1, 1.25, 2; log GetSize/GetOffset and screenshot their borders. |
| C2-LAYOUT-09 | BINARY | UI-LAYOUT-PAIR | For complete two-component Size/Offset strings, a decimal numeric prefix is consumed until a non-digit; there is no percentage multiplication in this parser. Thus `50%,25%` parses as (50,25), independently of parent size. `Auto,Auto` parses as (0,0), before any type-specific measurement. A dot is a component separator: `20.5,10.25` parses as (20,5), with remaining components unused. Signed integer components retain their signs at this parsing stage. Do not implement CSS percentage/auto rules for these inputs. |

Grid padding is not a CSS margin and is not implicitly added to every child's
anchor basis. M1's relevant Grid padding is explicitly zero. Nonzero padding
effects on all control types are part of MEASURE-LAYOUT; use C2-STACK for its
different, scalar flow padding. Physical clipping and raster pixel centers
belong to C2-SCALE, not to this logical arithmetic.

## C2e addendum — clip ownership and source-qualified landmarks

Rules 01–09 remain historical statements. Rule 15 supersedes rule 07 **as
the default M1 source assumption**, not as arithmetic for its explicit
Expansion1 XML. Rectangles below are logical `[x,y,width,height]`; an absent
incoming clip means ordinary drawing, still bounded by the physical viewport.
These rules describe clip dispatch and visible geometric support, not final
alpha coverage or an undocumented integer scissor conversion.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LAYOUT-10 | BINARY | UI-C2E-CLIP-ORDINARY | Container/base-control traversal, Grid, GridButton, Image and Stack do not establish a child clip from their own rectangle. Ordinary drawing submits their drawable content and descendants without such an intersection. In clipped drawing, Grid/Image and GridButton's grid/caption receive the incoming clip; their ordinary child traversal forwards that same clip. AnchorSide outside changes position under rule 04; it neither creates a clip nor generally bypasses an existing one. Thus an outside ornament or separator under an ordinary menu parent remains drawable outside that parent's bounds. |
| C2-LAYOUT-11 | BINARY | UI-C2E-CLIP-NOCLIP | In the generic parent's clipped child traversal, a child with NoClip=false is submitted through its clipped path with the unchanged incoming rectangle, subject to the existing aggregate-bounds rejection. A child with NoClip=true is submitted through its ordinary path, removing that inherited clip for the receiver and its ordinary descendants. This is a dispatch decision on the child, not a global instruction to suppress every later descendant clip. A ScrollPanel reached this way can still establish its own child clip. NoClip on a receiver is effective when its caller performs this dispatch; the receiver's own clipped primitive routine does not independently clear it. |
| C2-LAYOUT-12 | BINARY | UI-C2E-CLIP-STACK | Stack creates no clip. In its clipped path it forwards the incoming clip to each visible child, including outside-anchored children; the outside case skips the stack's ordinary bounds rejection, not the shader clip. This specialized direct-child traversal does not test that child's NoClip. A nested ordinary container can subsequently honor NoClip on its own children through rule 11. In the ordinary stack path, inside and outside children are drawn ordinarily. |
| C2-LAYOUT-13 | BINARY | UI-C2E-CLIP-SCROLL | ScrollPanel in the ordinary path clips inside-anchored children. FullClip uses the panel rectangle; otherwise Vertical uses the panel's y interval and the full logical screen x interval, while horizontal uses its x interval and full logical screen y interval. Inside children use the scrolling origin. A child outside on either axis is drawn ordinarily at the unscrolled origin, bypassing this panel's local clip. This specialized dispatch does not test direct-child NoClip. |
| C2-LAYOUT-14 | BINARY | UI-C2E-CLIP-SCROLL | For a ScrollPanel already receiving a clip, FullClip intersects both panel axes with the incoming rectangle. A vertical panel intersects only y and resets x to the full logical screen interval; horizontal intersects only x and resets y to the full logical screen interval. Consequently this is not an unconditional two-axis intersection. An outside child instead receives the original incoming clip and unscrolled origin. Nested panels can replace the unconstrained axis in this way. |
| C2-LAYOUT-15 | DATA | `game-ui:FrontEnd/MainMenu.xml:6,20,22,35,50,64,79,93,110,178-179`, Size/Anchor/Offset; C2-LOAD-25–26; rules 04 and C2-STACK-01/04/05 | For the BaseGame MainMenu selected under C2-LOAD-26, P2 gives Grid `[719,322,480,480]`, MainStack `[799,376,320,270]`, Exit `[799,713,320,45]`; default gives Grid `[720,332,480,480]`, MainStack `[800,386,320,270]`, Exit `[800,723,320,45]`. Six stack children remain 320×45 with zero padding. The source change explains the stack's different displacement from Exit without changing center/bottom anchors, font metrics or launcher scale. These are conditional calculations, not native rectangle measurements. |
| C2-LAYOUT-16 | UNKNOWN | MEASURE-C2E-CLIP | Controls outside the traced ordinary/Stack/ScrollPanel paths, degenerate/negative clips and exact raster/scissor edges are not generalized here. Later Astra should exercise inside/outside children, NoClip on receiver/grandchild, and nested vertical/horizontal/FullClip panels; record supplied clips, visible samples and draw order. Include a child crossing a panel boundary and an ordinary parent's boundary independently. |


## C4c addendum

C4-SOURCES-07 specifies parsed Size=(15,15) for UnitPanel Size="15;1" and (385,385) for LeagueProjectPopup Size="385". These are native numeric-token recovery results, not final label rectangles. C4-AUTOSIZE supplies the reached Grid direct-child extent operation; it does not redefine general anchoring, clipping or GridButton sizing.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).
