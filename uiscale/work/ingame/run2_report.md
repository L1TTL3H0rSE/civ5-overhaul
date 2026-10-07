Civilization V UI-scale test — 2026-10-06 (MSK)

Result: NOT DONE. Computer use failed before either application could be accessed. Three connection attempts, including a session reset, returned this exact tool error:

`Computer Use native pipe is unavailable: failed to connect native pipe: Не удается найти указанный файл. (os error 2)`

No on-screen text or images were available. This is a test-infrastructure failure; the launcher was not evaluated.

| Step | Status | Actions and observations | Screenshots |
|---|---|---|---|
| 1 | NOT DONE | Attempted to connect to computer controls. Could not launch through Steam or inspect menu size, text, pictures, or pointer alignment. | `01_menu.png` not created. |
| 2 | NOT DONE | Could not open Options → Video. Slider presence, exact label, and spacing could not be checked. | `02_video.png` not created. |
| 3 | NOT DONE | Could not move the slider to its maximum or select 2.5. No label text observed. | `03_slider.png` not created. |
| 4 | NOT DONE | Could not press Accept or verify persistence after reopening Options. | None. |
| 5 | NOT DONE | No game launch, exit, or restart was performed. | None. |
| 6 | NOT DONE | Could not inspect size 2.5, pointer alignment, image quality, or other option tabs. | `04_menu_2_5.png` and `05_video_2_5.png` not created. |
| 7 | NOT DONE | Could not verify or restore UI size 2. No settings were changed. A read-only process check at 03:34:37 MSK found no `CivilizationV`, `CivilizationV_DX11`, or `CivilizationV_Tablet` process running. Closure was not visually verified. | None. |

No application UI was controlled, no saved games were accessed, and no game settings or existing files were edited. The run stopped without waiting for input and within the 40-minute limit. Only this report was created.

Problems, most serious first:

1. BLOCKER: the native computer-use connection was unavailable, preventing every UI test and screenshot.
2. Verification gap: the current UI size and visual closed state remain unverified. No Civilization V game process was detected.
