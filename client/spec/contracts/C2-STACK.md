# C2-STACK — menu flow layout

The menu uses one unwrapped downward stack with zero child offsets. Resolved
generalizations below concern that same simple flow; they do not define CSS.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-STACK-01 | CORPUS | `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:24-112` | MainStack contains, in document order, SinglePlayerButton, MultiplayerButton, ModsButton, OptionsButton, OtherButton, ExpansionRulesSwitch. Each is 320×45, growth Bottom and Padding 0. ExitButton is outside this stack. Result: 320×270, successive y offsets 0,45,90,135,180,225. |
| C2-STACK-02 | BINARY | UI-STACK-ATTRIBUTES | Default growth is Bottom, WrapGrowth Left, Padding 0, WrapPadding 0, WrapWidth 0. Growth's first character, case-insensitively, maps B/D to Bottom, T/U to Top, L to Left and R to Right. `Padding` is the spacing along growth; `WrapPadding` is cross-axis spacing. It is not Grid's two-component padding. |
| C2-STACK-03 | BINARY | UI-STACK-MEASURE | In the ordinary unwrapped flow, hidden children, children with either size component zero, and children anchored outside are excluded from the flow's measured size and cursor advancement. Preserve their declared existence and visibility flag; exclusion does not destroy them. |
| C2-STACK-04 | BINARY | UI-STACK-MEASURE | For visible inside children with zero offsets, Bottom lays out in child order at cumulative prior heights plus spacing; Right uses widths. Content extent along growth is sum of extents plus `(n−1)×Padding`, with no trailing spacing. Cross extent is the maximum child extent. No participating children gives zero size. |
| C2-STACK-05 | BINARY | UI-STACK-MEASURE | `CalculateSize` derives the stack's content size even if Size was explicitly supplied. `ReprocessAnchoring` then applies the stack's own anchor to that size and anchors its descendants. A parent width change must not become extra flow padding. |
| C2-STACK-06 | BINARY | UI-STACK-MEASURE | For zero padding and zero offsets, Top and Left keep child order but place the first child at the far end of the content rectangle: each next child extends toward decreasing y or x. They do not reverse the child list. |
| C2-STACK-07 | UNKNOWN | MEASURE-STACK | Nonzero child offsets, nonzero padding with Top/Left, wrapping boundaries, SortChildren comparator ties, Reverse and ChangeParent timing remain unresolved outside the menu's simple stack. Later log order, offsets and measured size before/after each operation on three different-sized buttons, including a hidden child, with padding 0/3 and wrap width 99/100/101; screenshot each result. |

The native flow routines were read; none of these results was obtained from
running the game. Alternating row styles and instance pooling are not needed
by the static main menu and are not silently included in the resolved surface.


## C4e addendum

C4-CONTROL-05 closes Stack:SetWrapWidth for bounded nonnegative widths as storage without immediate CalculateSize/reanchor. C4-CONTROL-01/02 close ordinary ChangeParent tree order, including same-parent append. Other wrapping/comparator and cross-context cases retain their explicit UNKNOWN limits.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.


## C4q addendum

[C4q Stack](c4q-stack.md) qualifies the unwrapped Left/Top padding and signed-offset subset of rule 07, plus attachment-axis normalization, control-size union and flow origin. Use the explicit domain and vectors; wrapping, post-attachment anchor changes and whole-HUD pixels remain open. Historical rules/vectors are unchanged.
