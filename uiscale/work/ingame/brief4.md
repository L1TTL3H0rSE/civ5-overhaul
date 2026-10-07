# Task 4: the saved game through the Mods menu, a few turns, and the tooltip bug (computer use in Civilization V)

Same rules as `brief.md` (only Steam and Civilization V; no purchases, no multiplayer; start only through Steam;
never save manually, never overwrite or delete a save; nobody answers questions). Report `report4.md`,
screenshots `4_*`, in `C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\`. Time limit 50 minutes.

In task 2 the QuickSave crashed when loaded from the main menu's Single Player -> Load Game. The owner always
goes through the **Mods** menu, so this time use his way:

## Steps

1. Start the game (UI size 2). Main menu -> **Mods**. If a warning about mods appears, accept it (it only warns
   that mods disable achievements). The mods list opens with some mods already ticked: do NOT change any ticks.
   Screenshot `4_00_mods.jpg` (so we see which mods are ticked). Press **Next**. Wait for the mods to load (may
   take a minute) until a menu with Single Player appears.
2. Single Player -> Load Game -> the newest save ("QuickSave", Augustus Caesar, 135 turns). Load it. Wait for
   the map. Screenshot `4_01_loaded.jpg`. If the game crashes again: screenshot the crash dialog
   (`4_01_crash.jpg`), note the time, start the game again and go straight to step 6.
3. Open the city screen of any city (click a city banner). Hover for two seconds over a building in the
   production list; the tooltip should show its name and effects. Screenshot `4_02_tooltip.jpg`, quote the
   first line. Close the city screen.
4. Press End Turn 3 times; for any choice the game demands pick the first option; close leader dialogues with
   the button that ends them. Screenshot `4_03_turns.jpg`. Report the turn number before and after.
5. Esc -> Exit to Main Menu (NOT to Windows). Then Single Player -> Load Game -> the same QuickSave again.
   When the map is up, open a city and hover over a building: `4_04_reload_tooltip.jpg`. Report whether the
   tooltip is proper or broken (broken = " will be built in 99+ Turns ... Progress: 1/2,147,483,647" or empty).
6. Esc -> Exit to Main Menu. Single Player -> Set Up Game: standard map "Continents", size "Duel", defaults
   otherwise; Start Game; found the first city; open the city screen, hover over a building:
   `4_05_newgame_tooltip.jpg`. Proper or broken?
7. Exit to Windows. Make sure the game is closed.

## Report

`report4.md` and the same text as the final message: every step, PASS / FAIL / NOT DONE, what was seen,
exact quotes of tooltips and error dialogues, then the problems, most serious first.
