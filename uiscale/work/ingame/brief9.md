# Task 9: one turn from the turn-0 autosave, then ONE manual save (computer use in Civilization V)

Same rules as `brief.md` and `brief4.md` (only Steam and Civilization V; no purchases, no multiplayer; start only
through Steam; never overwrite or delete a save; nobody answers questions). This task is the one exception to
"never save manually": exactly one new save with the name given below. Report `report9.md`, screenshots `9_*`,
in `C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\`. Time limit 25 minutes. Close the game at the end.

Purpose: the same turn is played by our headless program; your save lets us compare the two results. So the
actions must be exactly these and nothing else: no unit moves, no city founding, no diplomacy choices, no
options changes. If a popup or diplomacy screen appears, close it with its own close/OK button without choosing
anything that changes the game (if a choice is unavoidable, say in the report exactly what you chose).

## Steps

1. Start the game. Mods (do not change the ticks) -> Next -> Single Player -> Load Game -> choose
   **AutoSave_Initial_0000 BC-4000** (turn 0, Augustus Caesar / Rome, a Duel-size map; the file is
   `ModdedSaves\single\auto\AutoSave_Initial_0000 BC-4000.Civ5Save`, written today 15:23; NOT the one in `prev`).
   When the map is up: screenshot `9_00_turn0.jpg`. Write down in the report: the turn number in the top bar,
   which unit is selected, and the positions of Rome's three units if the UI shows coordinates (hover shows the
   tile; if not, skip this).
2. Do NOT move any unit. For each unit that asks for orders, give it **Skip Turn** (the "Do nothing / Skip
   Turn" button in the unit panel, hotkey Space). Rome has three units: Settler, Warrior, Pathfinder. Skip all
   three, in whatever order the game selects them; write the order down. Screenshot `9_01_skipped.jpg` when the
   End Turn button no longer says a unit needs orders.
3. Press **End Turn** (the button, or Enter). Wait until the turn counter shows the next turn and Rome's units are
   ready again. Dismiss any popups/notifications as described above. Screenshot `9_02_turn1.jpg`.
4. Esc -> **Save Game**. Name the save exactly `host_conformance_turn1` and confirm. Screenshot `9_03_saved.jpg`.
   Do not save a second time.
5. Esc -> Exit to Main Menu -> Exit to Windows. Make sure the game is closed.

Report: the five observations above (turn numbers, skip order, any popup and what you pressed), the list of
screenshots, and whether anything deviated from the steps.
