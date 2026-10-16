# C4-PROGRESS — bounded in-game progress control arithmetic

ANALYST C4a; computational family. Reuse C2 geometry, color parsing, clipping,
texture sampling and scale contracts. This family adds Bar/TextureBar/Meter
state arithmetic. It does not declare their complete GPU pipeline verified.

All following numerical rules use finite inputs and nonnegative resolved
control extents. `p` is the supplied number narrowed by the native binding to
float32 and clamped to [0,1]. The vectors choose exactly representable binary
fractions so neither Lua's double nor the existing 1e-9 comparator is changed.
Native non-finite behavior and float rounding near a boundary are not
generalized beyond the inspected path.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-PROGRESS-01 | CORPUS | EUI TopPanel.xml:44-45,56-57,68-69,89-90,146-147; UnitPanel.xml:56,143-197; CP TechPanel.xml:38 | TopPanel uses upward Bar pairs with extent 4x30. UnitPanel uses TextureBar, including Up and Down; TechPanel uses Meter. These are distinct native control types, not renamed generic Images. |
| C4-PROGRESS-02 | BINARY | UI-C4A-PROGRESS-BINDINGS | Bar, TextureBar and Meter SetPercent require self plus one numeric-convertible value; the examined adapters enforce two stack arguments, convert with the native Lua number conversion and narrow to float32 before calling the control. They return zero Lua results. Wrong arity diagnoses and returns zero without the setter call. |
| C4-PROGRESS-03 | BINARY | UI-C4A-PROGRESS-BAR; UI-C4A-PROGRESS-TEXTUREBAR; UI-C4A-PROGRESS-METER | For finite input, each examined percent setter clamps below zero to zero and above one to one. This is renderer/control state conversion; it does not authorize narrowing DB/GameInfo REAL values or core calculations. |
| C4-PROGRESS-04 | BINARY | UI-C4A-PROGRESS-XML | Bar and TextureBar Direction recognize the first character case-insensitively: U selects Up, D selects Down, L selects Left. An unrecognized value leaves the prior direction unchanged on this parse path. Absent-direction constructor state is not inferred from that fact. |
| C4-PROGRESS-05 | BINARY | UI-C4A-PROGRESS-BAR | Up splits height using an unfilled extent round((1-p)*H); filled extent is H minus that rounded value. Down splits using filled extent round(p*H). Left analogously uses unfilled extent round((1-p)*W), then W minus it. The examined rounding is nearest with a half away from zero. Thus Up/Left must not be rewritten as round(p*extent) on odd extents. |
| C4-PROGRESS-06 | BINARY | UI-C4A-PROGRESS-TEXTUREBAR | TextureBar Up/Down use rounded p*H, and Left uses rounded p*W, for the filled extent; remaining extent is the full extent minus that value. Up/Left also adjust the texture window and placement. Do not stretch a full texture into the reduced extent as an assumed substitute for the native crop. Complete sampling/compositing is rule 11. |
| C4-PROGRESS-07 | BINARY | UI-C4A-PROGRESS-METER | Meter.SetPercents takes self and two numeric-convertible values, narrows each and clamps each independently to [0,1]. The second value is a separate absolute percent; it is not added to the first and is not forced to be at least the first. It returns zero Lua results. |
| C4-PROGRESS-08 | BINARY | UI-C4A-PROGRESS-METER; UI-C4A-PROGRESS-TEXTUREBAR | Meter.SetPercent changes its first percent and recomputes its geometry without overwriting the stored second percent. TextureBar.SetPercents calls its first-percent and second-percent setters in that order. Both values are control state, not gameplay progress owned by the client. |
| C4-PROGRESS-09 | CORPUS | CP TechPanel.lua research-meter update; EUI TopPanel.lua UpdateTopPanelNow | TechPanel passes current research and research plus this turn as two already computed fractions; no-current-tech passes (1,0). Run the source/core calculation rather than deriving gameplay values inside Meter. EUI's bars similarly receive values from Lua/core. |
| C4-PROGRESS-10 | UNKNOWN | MEASURE-C4A-PROGRESS | Capture constructor defaults, SetSize/reanchor-after-percent behavior, non-finite/borderline float inputs and default/unrecognized Direction on real controls before generalizing beyond these bounded setter rules. |
| C4-PROGRESS-11 | UNKNOWN | MEASURE-C4A-PROGRESS; MEASURE-C4A-COMPOSITE | Full Bar/TextureBar draw colors, crop/UV details, shadows and Meter radial shader/raster behavior require the remaining static area or authorized native rendering measurement. Numeric state vectors do not establish pixel conformance. |
| C4-PROGRESS-12 | UNKNOWN | MEASURE-C4A-CONTROLS | Remaining TextButton states beyond C4-TEXTBUTTON, RadioButton, FlipAnim/SlideAnim and hidden-screen Line/ReplayMap behaviors not covered by C2 require named-control measurements or a further static-area contract. Recognizing the XML tag is insufficient. |


## C4c addendum

C4-WIDGETS-12–14 narrows rule 11 with Meter defaults, ShadowAlpha (not ShadowColor), half-window geometry, odd-width shadow source offset and submission order. C4-WIDGETS-15 retains the radial shader/raster gate. Other reached FlipAnim, RadioButton, HideOnMouseOver and ReplayMap slices are separately bounded in C4-WIDGETS; none implies complete control or pixel coverage.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4q addendum

[C4q Bar](c4q-bar.md) narrows rule 11 for the ten ordinary TopPanel Bar siblings: colored Box pieces, optional BGColor, Up foreground geometry and source draw order. GPU blending/coverage, TextureBar cropping and Meter shaders are not newly qualified. The original vectors remain unchanged.

## C4s addendum

[TextureBar](c4s-texturebar.md) narrows rules 10/11 with constructor/XML
defaults, independent primary/second crop state, all four directions, UV
normalization, shadow enable/order/color, direct Size/Offset mutation and the
native sampler request. Initialized p=0 is not a SetPercent(0) draw; Up/Left
source intervals end at TextureOffset. [Bar](c4s-bar.md) qualifies its distinct
defaults and preserves C4q; [progress](c4s-progress.md) rechecks Meter defaults
and half geometry. C4s also links the native shader and conditional clipped
smooth lookup and qualifies the ordinary screen-UI blend equation. Actual
owner resource/dispatch, GPU output precision, invalid inputs and
Meter radial pixels retain named UNKNOWN proposals. Existing rules/vectors
remain historical evidence; the [C4s contract](../c4s-contract.md) states the
bounded replacement for each previously open control-state question.
