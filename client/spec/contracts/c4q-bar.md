# C4-QBAR — TopPanel Bar pieces

ANALYST 14a. Finite percentages, nonnegative logical extents, Up direction for the owner fixture. Draw-command geometry before final GPU sampling.

See [C4q contract](../c4q-contract.md) and [data](../c4q-data.json).
Every numerical result is a contract expectation, not an original-client run.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-QBAR-01 | BINARY | UI-C4Q-BAR-PIECES; UI-C4Q-BAR-DRAW; UI-C4Q-BOX-DRAW | Bar contains two ordinary colored Box pieces. Draw background first only if BGColor enabled it, foreground next, then normal child traversal. Use source FG/BG colors and inherited/Bar branch alpha. No texture asset or special shadow object is implied by the control name. |
| C4-QBAR-02 | BINARY | UI-BAR-PERCENT; UI-C4Q-BAR-PIECES | Clamp finite percent to [0,1] in binary32. For Up, let U=roundAwayFromZero(binary32((1-percent)*H)); background rectangle is (0,0,W,U), foreground (0,U,W,H-U). The percent, subtraction and product are binary32 before quantization. Foreground rectangle uses unfilled-height rounding, not independently rounded filled height. |
| C4-QBAR-03 | CORPUS | TopPanel.xml:43-47,55-59,67-71,88-92,145-149 | Each of the five progress groups has a black 6x30 Box, a 4x30 Up BarShadow at center/bottom with FG alpha 128, then a 4x30 Up Bar with FG alpha 255, then two decorative Boxes. No BGColor is supplied. Shadow is ordinary earlier sibling geometry, not GPU blur. |
| C4-QBAR-04 | DATA | c4q-data.json bars; C4p retained control receipt; UI-BAR-PERCENT | The ten supplied binary32 percentages produce the listed foreground rectangles, including Science shadow (0,18,4,12), Science (0,21,4,9), Culture pair (0,14,4,16), Faith shadow (0,11,4,19)/front (0,12,4,18), Happy pair (0,27,4,3), GP pair (0,25,4,5). |
| C4-QBAR-05 | UNKNOWN | MEASURE-C4Q-BAR | Later compare native/client draw-command order, colors, branch alpha, scissor and pixels at 0, half, 1 and the ten supplied values. GPU edge coverage, blend rounding and out-of-domain values are not established by static geometry. |
