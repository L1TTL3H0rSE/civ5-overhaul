# Task 3: close-ups of the drawing defects at UI size 2.5 (computer use in Sid Meier's Civilization V)

Same rules as in `brief.md` (only Steam and Civilization V; no purchases, no multiplayer; start the game only
through Steam; nobody will answer questions; no saved games this time). Report `report3.md`, screenshots `3_*`,
all in `C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\`. Time limit 30 minutes.

In the first task you saw, at UI size 2.5, "thin golden horizontal lines and tears" around the ornament above the
main menu and small protruding strips at the frames of the options window and the highlighted Accept button.
We need to see them at full resolution and learn how they behave.

## Steps

1. Start the game (UI size should be 2 now). Options -> Video: confirm the label reads `UI size: 2`; also note
   whether the label text now stays inside the window frame when you move the slider (it was fixed since).
   Set the slider to 2.5, Accept, Exit to Windows, start the game again.
2. At the main menu (size 2.5): take a zoomed capture of the ornament above the menu and the area around it, as
   large and sharp as your tools allow (a capture of a region at native resolution, not a downscaled full
   screen): `3_01_ornament_zoom`. Then watch that area for about ten seconds: do the lines stay, flicker, move,
   or appear only at moments? Move the mouse pointer across the menu: does anything change? Note it.
3. Open Options. Zoomed captures of: the left frame edge of the options window (`3_02_frame_left`), the Accept
   button while the pointer hovers over it (`3_03_accept_hover`), and the top decoration of the window
   (`3_04_window_top`). Note where exactly the protruding strips are (which edge, how long, which colour).
4. Go to Single Player -> Set Up Game, then Back (just to see another screen). Any similar lines there?
   One zoomed capture of anything suspicious (`3_05_other`), else skip.
5. Options -> Video -> set the slider back to 2 -> Accept -> Exit to Windows. Make sure the game is closed.

## Report

`report3.md` and the same text as the final message: for each capture what is on it, exact description of the
defects (position, size in screen pixels if you can tell, colour, static or moving), and the list of problems,
most serious first.
