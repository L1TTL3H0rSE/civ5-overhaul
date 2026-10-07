Civilization V UI-scale test — 2026-10-06

Overall: **NOT DONE.** Computer-use initialization failed twice before any UI action. No evidence was obtained about the launcher or UI-scale behavior. Saving `C:\Dev\_Personal\_Mods\civ5\uiscale\work\ingame\report.md` could not be confirmed: the write remained unresponsive and was stopped.

1. **NOT DONE — Launch and initial menu.** Both computer-control initialization attempts returned: `js execution timed out; kernel reset, rerun your request`. Steam and Civilization V were not launched or controlled by this run. Enlargement, text sharpness, picture quality, and pointer alignment were not observed. `01_menu.png` was not captured.
2. **NOT DONE — Options → Video.** Slider presence, exact label text, spacing, and overlap with Accept could not be checked. `02_video.png` was not captured.
3. **NOT DONE — Maximum and 2.5 settings.** The slider was not moved. Neither the maximum value nor the 2.5 label was observed. `03_slider.png` was not captured.
4. **NOT DONE — Accept and persistence.** Accept was not pressed; no restart message or retained setting was observed.
5. **NOT DONE — Exit and relaunch.** The game was not launched by this run, so no exit or relaunch was performed.
6. **NOT DONE — Verification at 2.5.** Menu size, text and picture quality, pointer alignment near edges, Video label, and other option tabs were not inspected. `04_menu_2_5.png` and `05_video_2_5.png` were not captured.
7. **NOT DONE — Restore 2 and close.** No UI setting was changed by this run. The existing setting and whether the game was already open could not be verified. **Game closure is unconfirmed.**

No on-screen text was observed. The quoted error is tool output, not game text. No screenshots were obtained. No saved game was accessed, no new game was started, and no other application window was opened or controlled by this run.

Problems, most serious first:

- Computer controls failed, preventing every requested UI check and confirmation that the game is closed.
- Shell access failed with `orchestrator_helper_launch_canceled: ShellExecuteExW failed to launch setup helper: 1223`.
- Report saving could not be confirmed.
- No screenshots or game observations are available. No product PASS or FAIL can be established.