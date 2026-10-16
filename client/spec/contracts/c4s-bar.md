# C4-SBAR — Bar defaults and TopPanel continuity

ANALYST 14a. Computational family. Finite values and nonnegative extents.
This extends [C4q Bar](c4q-bar.md) without changing its historical vectors.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-SBAR-01 | BINARY | UI-C4S-STATE | Bar constructor selects Right, opaque green foreground and opaque black background with background disabled. Initialization sets both Box extents to Size and copies their colors; it does not apply a percentage. FGColor replaces foreground; BGColor replaces background and enables it. No implicit TextureBar shadow exists. |
| C4-SBAR-02 | BINARY | UI-C4S-STATE; UI-C4A-PROGRESS-XML | Direction's first U/D/L is case-insensitive; other initials preserve the prior direction. Absent direction defaults to Right. Ordinary Color does not replace FGColor through this class's no-op color dispatch. |
| C4-SBAR-03 | BINARY | UI-C4S-STATE; UI-C4Q-BAR-PIECES; UI-C4Q-BAR-DRAW | Up: U=roundAway(binary32(binary32(1-p)*H)), background=(0,0,W,U), foreground=(0,U,W,H-U). Down uses filled roundAway(binary32(p*H)); Left uses the analogous unfilled width, Right uses filled width. Draw enabled background, foreground, then children, with RGBA and inherited/control branch opacity. Bar Up on odd extents can differ from TextureBar Up. |
| C4-SBAR-04 | CORPUS | TopPanel.xml:43-47,55-59,67-71,88-92,145-149 | Five groups contain a black 6x30 Box, an earlier 4x30 Up BarShadow with FG alpha128, a 4x30 Up Bar with FG alpha255, and decoration. No BGColor is supplied. These ten Bars do not share TextureBar's native class or UV/shadow behavior. |
| C4-SBAR-05 | DATA | c4s-data.json inherited_top_panel; c4q-data.json bars | Retain all ten C4q supplied binary32 values and expected foreground rectangles: Science heights12/9, Culture16/16, Faith19/18, Happy3/3, GP5/5. This is inherited evidence, not a new runtime receipt. C4r final row103 already passes these Bar submissions. |
| C4-SBAR-06 | UNKNOWN | MEASURE-C4Q-BAR; MEASURE-C4S-PIPELINE | Retain the pixel gate for native/client clipping, blend/output rounding and fractional edge coverage. Later observe 0, half and 1 plus the ten owner values with draw-state identity. No shader, blur or texture should be added merely because a Bar ID ends in Shadow. |
| C4-SBAR-07 | BINARY | UI-C4S-PIPELINE; UI-C4S-STATE | Bar's embedded Boxes submit the color-only MenuShader program. For an emitted ordinary Box, shader output is its RGB and alpha*submitted branch opacity, without texture sampling. The normal screen-UI pass uses C4-STEXTUREBAR-21's RGB source-alpha blend and additive alpha channel. This does not close rule06's clipping/output-precision gate. |
