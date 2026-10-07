# Task 7: full screen mode (computer use in Civilization V)

Same rules as `brief.md` and `brief4.md` (only Steam and Civilization V; no purchases, no multiplayer; start only
through Steam; never save manually, never overwrite or delete a save; nobody answers questions). Report
`report7.md`, screenshots `7_*`, in `C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\`. Time limit 30 minutes.

The game runs in a window now; we check whether the enlarged interface survives full screen mode. Only the
"Full Screen" tick in Options -> Video may be changed, and it must be put back the way it was (off) at the end,
even if something goes wrong. Loading goes through **Mods -> Next** as always.

If a screenshot comes out black or empty in full screen mode, say so in the report and describe what you can
see yourself; do not try other capture tools.

## Steps

1. Start the game. Main menu: screenshot `7_00_window.jpg`. Note how the window looks (border, size).
2. Options -> Video: tick "Full Screen" and press Accept (or OK). What happens: does the game switch at once,
   ask for a restart, or do nothing? Screenshot `7_01_switch.jpg`. If a confirmation dialogue with a countdown
   appears, confirm keeping the mode.
3. If the game is now full screen: screenshot the main menu `7_02_fullscreen_menu.jpg`. Check: is the text the
   same size and sharpness as in the window; does the cursor hit what it points at (hover each main menu
   button, open Options and close it); is anything cut off at the edges. Then Exit to Windows.
4. Start the game again (it should start full screen now). Screenshot `7_03_restart_menu.jpg`. Same checks.
5. Mods (do not change the ticks) -> Next -> Single Player -> Load Game -> QuickSave (Augustus Caesar, 135
   turns). When the map is up: screenshot `7_04_loaded.jpg`. Open Rome, hover over a building for two seconds:
   `7_05_tooltip.jpg`. Close the city screen. Hover over the End Turn button and over a unit on the map: does the
   highlight follow the cursor exactly? Do not press End Turn. Esc -> Exit to Main Menu.
6. Options -> Video: untick "Full Screen", Accept. What happens: `7_06_back.jpg`. If the game is windowed again,
   check the main menu once more (text, cursor). Exit to Windows.
7. Start the game once more, make sure it starts in a window (`7_07_window_again.jpg`), Exit to Windows. If it
   still starts full screen, go to Options -> Video, untick "Full Screen", Accept, exit, and say so in the report.

## Report

`report7.md` and the same text as the final message: every step, PASS / FAIL / NOT DONE, what was seen (window or
full screen, text size, cursor accuracy, anything cut off), exact quotes of dialogues, then the problems, most
serious first. State clearly in which mode the game was left.
