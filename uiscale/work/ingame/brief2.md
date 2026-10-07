# Task 2: a saved game, a few turns, and a known bug (computer use in Sid Meier's Civilization V)

Same rules as in `brief.md` (only Steam and Civilization V; no purchases, no multiplayer, no other programs;
start the game only through Steam; nobody will answer questions). Differences from the first task: this time you
DO load a saved game and start a new one, and you play a few turns. Never save manually, never overwrite or delete
a save (the game's own autosaves are fine). Time limit 50 minutes. Screenshots and the report go to
`C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\` as before; name the report `report2.md` and the screenshots `2_*.jpg`.

## Why

- The launcher under test runs next to the game; the game has a copy protection that quits the game with an
  error if it dislikes what the launcher does. The long path "load a save, play turns" has never been tried with
  the launcher. We want to know whether the game survives it.
- A bug of the mod Vox Populi: after a game has been unloaded, in the next game of the same process the
  descriptions of buildings and units in the city screen are sometimes broken. A broken description looks like
  " will be built in 99+ Turns ... Progress: 1/2,147,483,647" or an empty tooltip, instead of a proper text with
  the name and the effects. We want to know which action triggers it.

## Steps

1. Start the game through Steam (the UI size should be 2 again). Main menu -> Single Player -> Load Game.
   Load the newest save ("QuickSave" or the newest AutoSave, whichever the list shows first). Wait for the map.
   Screenshot `2_01_loaded.jpg`.
2. Open the city screen of any city (click a city banner on the map, or the city list). In the production list
   on the right, hover over a building or a unit for two seconds: a tooltip with a description should appear.
   Screenshot `2_02_tooltip.jpg`. Report whether the tooltip has a proper description (quote the first line).
   Close the city screen (Esc or the back arrow).
3. Press End Turn (the big button bottom right) 3 times. If the game asks for a choice (research, production,
   policy, a popup with buttons), pick the first option and continue. If a dialogue with another leader opens,
   close it with the button that ends the conversation. After the 3 turns: screenshot `2_03_turns.jpg`.
   Report the turn number shown at the top right before and after.
4. Main menu (Esc -> the menu) -> "Exit to Main Menu" (NOT to Windows). Wait for the main menu.
5. Load the same save again (Single Player -> Load Game). When the map is up, open a city screen and hover over
   a building as in step 2. Screenshot `2_04_reload_tooltip.jpg`. Report: proper description or broken?
6. Exit to Main Menu again. Single Player -> Set Up Game (or "Play Now" / "Quick Start" if present): start a NEW
   game with the defaults, the smallest map size you can pick, any civilization; confirm through the setup and
   wait for the map. If the setup is through "Mods" instead, take whatever leads to a new game fastest.
   When the first city is founded (press the settler's "Found City" button, or if there is no settler just use
   the city you have), open the city screen and hover over a building. Screenshot `2_05_newgame_tooltip.jpg`.
   Report: proper or broken?
7. Exit the game to Windows. Make sure it is closed.

If the game crashes or quits by itself at any step: say so, note the step, the time and what was on screen just
before, then start the game again only if there are steps left that need it. If something expected is not found
within a few tries, skip the step and note it.

## Report

`report2.md` and the same text as the final message: every step, what was done and seen, PASS / FAIL / NOT DONE,
screenshot names, exact quotes of the tooltips and of any error dialogue. Then the list of problems, most serious
first.
