# C4-AUTOSIZE — C4c Grid.DoAutoSize

Computational family; units are logical UI units. The reached receiver is
TaskListGrid, a Grid. This does not assign Grid behavior to every control.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-AUTOSIZE-01 | BINARY | UI-C4C-GRID-AUTOSIZE | On a valid Grid, `grid:DoAutoSize()` takes self only and returns zero Lua results. A wrong stack count diagnoses and returns zero results without resizing. A valid explicit call recomputes size immediately even if XML AutoSize was not set; it refreshes anchoring and grid drawable geometry. |
| C4-AUTOSIZE-02 | BINARY | UI-C4C-GRID-AUTOSIZE | Start both size components at zero. For each direct child anchored inside on both axes, take the independent maxima of its current width+abs(offsetX) and height+abs(offsetY). Ignore a child outside on either axis for both maxima. Add twice Grid Padding on each axis. Hidden children still participate. Use current computed child size, not the descendant union, glyph ink bounds, sum of siblings or only visible children. |
| C4-AUTOSIZE-03 | CORPUS | game/Assets/UI/InGame/TaskList.lua:44,50; TaskList.xml:11-16; arithmetic under C4-AUTOSIZE-02 | Lua calls TaskStack:CalculateSize before TaskListGrid:DoAutoSize. The grid has Padding=(20,26), a GoalLabel offset (0,54), a 300x1 separator offset (0,74), and TaskStack offset (50,80). Given their current sizes G=(gw,gh) and S=(sw,sh), the grid becomes `(max(gw,300,sw+50)+40, max(gh+54,75,sh+80)+52)`. The grid's own offset (0,-9) affects its parent-facing extent/anchoring, not this returned content size. |
| C4-AUTOSIZE-04 | UNKNOWN | MEASURE-C4C-AUTOSIZE; C2-TEXT-09 | GridButton has a different adapter/caption sizing path. Other control kinds, self-relative Full dimensions, cycles, invalid receivers and recursive auto-size feedback are not covered by the Grid rule. If C4d reaches one, retain the type and exact call rather than applying this formula. |

The vectors supply already measured direct children and inside/outside
anchor sides. They do not fabricate TaskList's current localized goal or
the live tutorial task list. The TaskList formula remains valid when its
stack changes, with those measurements supplied by the existing Stack/Text
contracts. Zero results and a single nil result are different observations.
