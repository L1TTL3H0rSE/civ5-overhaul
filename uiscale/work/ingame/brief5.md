# Task 5: the same saved game with a rebuilt game library (computer use in Civilization V)

Same rules as `brief.md` and `brief4.md` (only Steam and Civilization V; no purchases, no multiplayer; start only
through Steam; never save manually, never overwrite or delete a save; nobody answers questions). Report
`report5.md`, screenshots `5_*`, in `C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\`. Time limit 50 minutes.

The game's rules library (the mod's DLL) has been replaced by a rebuilt one. Everything in this task goes
through the **Mods** menu, like the owner plays. Task 4 showed that loading from the plain Single Player menu
crashes, so after every "Exit to Main Menu" go through Mods -> Next again before loading or starting anything.

## Steps

1. Start the game. Main menu -> Mods (do not change the ticks) -> Next -> wait for Single Player.
2. Single Player -> Load Game -> QuickSave (Augustus Caesar, 135 turns). Wait for the map. Screenshot
   `5_01_loaded.jpg`. If the game crashes: screenshot the dialog `5_01_crash.jpg`, note the time, and after
   restarting the game try once more through Mods; if it crashes again, go to step 6.
3. Open Rome, hover over Forge (or another building) for two seconds: `5_02_tooltip.jpg`, quote the first
   lines. Close the city screen.
4. End Turn 3 times, as in task 4 (first options, Refuse trades, close dialogues). Screenshot `5_03_turns.jpg`,
   report the turn numbers.
5. Esc -> Exit to Main Menu. Then **Mods -> Next**, Single Player -> Load Game -> the same QuickSave. When the
   map is up, open Rome and hover over a building: `5_04_reload_tooltip.jpg`. Proper or broken?
6. Esc -> Exit to Main Menu. **Mods -> Next**, Single Player -> Set Up Game: Continents, Duel, defaults
   otherwise; Start Game; found the first city; open it, hover over a building: `5_05_newgame_tooltip.jpg`.
   Proper or broken? Also note what the top panel shows (turn number, Policies, Happiness).
7. Exit to Windows. Make sure the game is closed.

## Report

`report5.md` and the same text as the final message: every step, PASS / FAIL / NOT DONE, what was seen, exact
quotes of tooltips and error dialogues, then the problems, most serious first.
