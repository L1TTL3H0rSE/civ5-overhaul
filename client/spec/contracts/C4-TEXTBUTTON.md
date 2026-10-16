# C4-TEXTBUTTON — HUD text-button XML state setup

ANALYST C4a; computational control-setup family. Geometry, text layout, color-set
parsing and input dispatch reuse C2. These rules resolve only the additional
XML state initialization, not a replacement button/text engine.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-TEXTBUTTON-01 | CORPUS | EUI TopPanel.xml; EUI UnitPanel.xml:27; IGE_Window.xml:123-124 | TextButton is used for HUD labels/buttons, including IGE's MainButton outside the hidden editor Container. It cannot be dropped merely because the selected-unit panel is hidden. |
| C4-TEXTBUTTON-02 | BINARY | UI-C4A-TEXTBUTTON-XML | NormalState specifies the normal color-set state. When it is absent, the native TextButton XML path copies the inherited context color set into its normal state. Reuse the existing color-set parser for a present value. |
| C4-TEXTBUTTON-03 | BINARY | UI-C4A-TEXTBUTTON-XML | MouseOver, ButtonDown and Disabled color-set attributes are independent. Each missing attribute copies the resolved normal state, not another transient state. Supplying MouseOver alone does not change the fallback for ButtonDown or Disabled. |
| C4-TEXTBUTTON-04 | BINARY | UI-C4A-TEXTBUTTON-XML | Font is resolved explicitly when supplied and otherwise inherited. If the resulting font is unresolved, this examined path requests TwCenMT14. It then uses the existing native text-attribute/localized String setup. This is a specific control fallback, not permission for arbitrary font substitution during acceptance. |
| C4-TEXTBUTTON-05 | UNKNOWN | MEASURE-C4A-CONTROLS | Capture constructor/current-state selection, hover/pressed/disabled transitions, hit testing and the FontStyle/MouseOverStyle/ButtonDownStyle/DisabledStyle draw results. XML color-set setup alone does not resolve every state rendering rule. |
| C4-TEXTBUTTON-06 | UNKNOWN | MEASURE-C4A-REGIONS; MEASURE-C4A-CONTROLS | Confirm static TextButton glyph support, inherited scaling and exact bounds in P2 before accepting its pixels. Reuse the existing glyph-edge tolerance; do not mask the IGE button or clickable top-panel text. |


## C4c addendum

C4-GLYPHS-01–05 closes the GoldenAgeString missing-Base diagnostic and common icon geometry. TwCenMT16/Base is the surrounding text style; the icon path does not require Base in FontIcons. Existing state-layer/color rules stay intact. MEASURE-C4C-TEXTBUTTON still requires native state and GPU observations; the font correction is not state/pixel acceptance.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4q addendum

[C4q text](c4q-text.md) rechecks the initialized TextButton extent assignment and separates glyph sampling padding from advance. [C4q Stack](c4q-stack.md) supplies the remaining parent layout rules; ordinary Button sizes are not TextButton auto-size.
