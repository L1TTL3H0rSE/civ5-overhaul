Civilization V UI-scale test — NOT DONE

Date: 2026-10-06. Stopped within the 40-minute limit.

Desktop control failed before any application UI could be observed or operated. Three discovery attempts, including a JavaScript-session reset and reinitialization, returned this exact tool error (not on-screen text):

> Computer Use native pipe is unavailable: failed to connect native pipe: Не удается найти указанный файл. (os error 2)

| Step | Status | Actions and observations | Screenshots |
| --- | --- | --- | --- |
| 1. Launch and initial menu | NOT DONE | Attempted desktop discovery. Could not access Steam or start the game. Enlargement, text sharpness, image smoothness, and pointer alignment were not observed. | 01_menu.png not captured. |
| 2. Options → Video | NOT DONE | No game screen was accessible. Slider presence, exact label, placement, and overlap with other controls or Accept could not be checked. | 02_video.png not captured. |
| 3. Maximum and 2.5 | NOT DONE | Slider was not operated. Maximum value, 0.25 increments, and pending-restart label could not be checked. | 03_slider.png not captured. |
| 4. Accept and reopen | NOT DONE | No setting was applied. Restart message and persistence after reopening Options were not checked. | None. |
| 5. Exit and relaunch | NOT DONE | The game was never launched by this run; no relaunch was attempted without working desktop control. | None. |
| 6. Verify 2.5 and other tabs | NOT DONE | Size increase, sharpness, smoothness, pointer alignment near edges, exact label, and other option-tab layouts were not checked. | 04_menu_2_5.png and 05_video_2_5.png not captured. |
| 7. Restore 2 and close | NOT DONE for scale restoration; PASS for process closure check | No scale change was made, and the initial scale remains unverified. A read-only process check at 03:37:34 Moscow time found zero processes matching CivilizationV*. The game was not running at that check. | None. |

No screenshots or on-screen text were obtained. No application windows were operated, saved games touched, settings changed, or existing files edited or deleted. Only this report was created.

Problems seen, most serious first:

1. Desktop-control infrastructure failure blocked every visual and interaction test. The launcher and UI-scale feature remain untested; no product PASS or FAIL can be established.
