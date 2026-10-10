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
