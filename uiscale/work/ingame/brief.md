# Task: check a UI-scale tool inside Sid Meier's Civilization V (computer use)

You are testing, on the owner's own PC and at his request, a launcher that enlarges the Civilization V interface
for a 4K screen. The owner is asleep: nobody can answer questions, so never wait for input. Work through the
steps below with computer use (screenshots, mouse, keyboard), write the report, close the game, and stop.

## Hard limits

- Touch only two programs: **Steam** (only to start the game) and **Sid Meier's Civilization V**.
  No other windows, no browser, no settings of Windows or Steam.
- No purchases, no store pages, no multiplayer or online lobbies, no mods browser, no account or login screens.
  If Steam or the game asks to log in, pay, accept an agreement, or shows anything else unexpected: stop,
  close the game if it is open, and say so in the report.
- Do not load, save, overwrite or delete any saved game in this run. Do not start a new game.
- Do not edit or delete any file. The only files you may create are the report and screenshots in
  `C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\`.
- Start the game only through Steam (library entry "Sid Meier's Civilization V" -> Play, or the URL
  `steam://rungameid/8930`). Never run `CivilizationV_DX11.exe` directly: Steam's launch options start the
  launcher under test.
- Time limit: 40 minutes in total. If a step cannot be done after a few tries, note it and go on; if the game
  hangs, close it and finish the report with what you have.

## Background (what should be seen)

- The game runs in a window on a 3840x2160 screen. The launcher draws the whole interface at a "UI size":
  2 now (every element twice as large as in the plain game). Text should be crisp, pictures smooth (not blocky).
- New: in the game's options, tab **Video**, bottom right under the column of quality drop-downs, there should be
  a label like `UI size: 2` with a slider under it. Steps of 0.25, from 1 up to 2.75 on this screen.
  After moving it the label reads e.g. `UI size: 2.5 (after the game is restarted)`. The new size is applied
  the next time the game starts.
- If Steam shows a choice of how to start the game, pick "DirectX 10 & 11". The intro video can be skipped
  with a click or Esc.

## Steps

1. Start the game through Steam and wait for the main menu. Screenshot `01_menu.png`.
   Note: does the menu look enlarged about 2x, is the text crisp, does the mouse pointer hit the buttons where
   they are drawn (hover over menu items: does the highlighted item match the pointer)?
2. Main menu -> **Options** -> tab **Video**. Screenshot `02_video.png`.
   Report: is there a `UI size` label and slider at the bottom right? Exact label text? Does it overlap or touch
   other controls or the Accept button? If there is no slider at all, say so, screenshot, and skip to step 7.
3. Drag the slider to the right end. Report the label text (expected `UI size: 2.75 (after the game is
   restarted)`). Then set it to **2.5** (two steps from the right end; the mouse wheel over the slider may also
   work). Screenshot `03_slider.png`.
4. Press **Accept**. If a message about restarting appears, confirm it. Open Options -> Video again: the label
   should still say 2.5 (after restart). Close options.
5. Exit the game to Windows from its main menu (Exit). Wait until it is gone. Start it again through Steam.
6. At the main menu: screenshot `04_menu_2_5.png`. Is everything larger than in step 1 (the 2.5 size)? Is text
   still crisp, are pictures smooth, does the pointer still hit buttons exactly (check the items near the right
   and bottom edges of the menu and of the Options window too)? Open Options -> Video: the label should read
   `UI size: 2.5`. Screenshot `05_video_2_5.png`. Also look through the other option tabs for anything drawn
   broken (cut off, overlapping, missing text) and note it.
7. Set the slider back to **2** (label `UI size: 2 (after the game is restarted)`), press **Accept**, exit the
   game to Windows. Make sure the game is closed.

## Report

Write `C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\report.md` (and give the same text as your final
message): for every step what you did, what you saw, PASS / FAIL / NOT DONE, and the screenshot file names.
Quote on-screen text exactly. End with a short list of every problem seen, most serious first. Save screenshots
into the same folder if your tools can save them; if they cannot, describe what was on screen instead.
