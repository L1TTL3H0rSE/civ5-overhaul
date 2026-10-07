Task 9 completed: turn 0 → turn 1 without unit moves; exactly one new manual save, `host_conformance_turn1`; Civilization V closed.

Date: 7 October 2026. All times below are Moscow time (UTC+3).

1. **Load and initial state.** Launched through Steam at 19:27:23. Followed Mods → Next → Single Player → Load Game without changing mod ticks. Loaded `AutoSave_Initial_0000 BC-4000` at 19:30:30 from the current autosave list, not `prev`. The UI identified Augustus Caesar / Roman Empire, Duel, 0 turns, and timestamp 07.10.2026 15:23. At 19:31:41 the map showed Turn 0, 4000 BC, with Settler selected (2/2 movement). Numeric tile coordinates were not shown. Visually, Pathfinder was left of Settler and Warrior was right of Settler.

2. **Skip order.** Pressed Space once for each unit in the game's selection order: Settler at 19:32:22 → Warrior at 19:32:52 → Pathfinder at 19:33:40. Used the unit-needs-orders button between units. All three stayed on their tiles; the button then read NEXT TURN.

3. **One turn.** Clicked NEXT TURN once at 19:33:58. At 19:34:57 the top bar showed Turn 1, 3975 BC. Pathfinder was selected with 3/3 movement and the button again requested unit orders. Unit positions were unchanged. No gameplay or diplomacy popup required a choice during this transition.

4. **One save.** Clicked Save exactly once at 19:54:22 with the exact name `host_conformance_turn1`. Verified it in the Load Game list at 19:55:00: Roman Empire / Augustus Caesar, 1 Turn, Ancient Era, timestamp 07.10.2026 19:54. Did not load it again. No existing save was overwritten or deleted; no second manual save or quicksave was made.

5. **Exit.** Selected Exit to Main Menu at 19:55:11 and confirmed Yes. Selected the main-menu Exit at 19:56:21 and confirmed Yes at 19:56:33. A subsequent window inventory confirmed that the Civilization V window had disappeared.

**Deviations and limits.** The 25-minute limit was exceeded: Steam launch to exit confirmation took 29 minutes 10 seconds, with preparation adding further time. Bulk text entry and select-all did not work in the save-name field. I switched keyboard input to Latin and replaced the default name character by character; the delay occurred while the game remained on turn 1. I also opened Load Game solely to verify the new save. No unit movement, city founding, diplomacy choice, or game-options change was performed. Only Steam and Civilization V were controlled.

Screenshots:

- [9_00_selection.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/9_00_selection.jpg) — autosave identity before loading.
- [9_00_turn0.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/9_00_turn0.jpg) — initial map.
- [9_01_skipped.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/9_01_skipped.jpg) — all three units skipped.
- [9_02_turn1.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/9_02_turn1.jpg) — next turn reached.
- [9_03_saved.jpg](C:/Dev/_Personal/_Mods/civ5/uiscale/work/ingame/9_03_saved.jpg) — exact save name and turn verified.
