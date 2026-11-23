# Readable terrain in playable 3D

Status: `done`. The standalone terrain preview, the T130 yield fix, visible forests and the new starting camera are accepted. The game check covers the original HUD, city and unit selection at T130.

The accepted x64 client can load the Roman T130 checkpoint, advance to T131 and reload. In the accepted T130 frame, tile yield images cover much of the visible terrain. The player profile enables yields and resources. Preserve both preferences, the original HUD and the native visibility and selection rules.

1. Identify the responsible controls on the accepted frame and measure their size relative to a projected tile at different zoom levels.
2. Correct the smallest confirmed cause in the playable client. Keep terrain, world anchors, pointer targeting and camera motion aligned. Leave the snapshot-only T129 path scoped to its fixture.
3. Check the affected UI and game consumers independently and qualify the changed executable using the existing runner. On a private copy of the same save, capture the real world at the starting zoom and after a wheel step. Check terrain readability with both overlays on, visible city and unit anchors, HUD interaction, fog and clean exit. Preserve the accepted player installation and saves.

The implementation owner works in `client/src`; the runtime owner handles qualification and gameplay evidence outside the checkout. Link the component result, integrated result and visual decision here when each is available. The previous [playthrough and launcher](2026-11-17-overnight-playable-x64.md) remain available.

## Starting measurement

On the T130 reload at 3834 × 2120, the UI scale is 2. An eastward hex step is about 96 physical pixels at the initial playable zoom of 1.5. Each yield image occupies a 256 × 256 physical-pixel rectangle before transparency. The 100 on-screen yield anchors contain 164 icons and one numeric overlay. The green apples represent food. Of 145 visible plots, 30 contain a team-visible resource. The yield XML opts into world scaling and uses negative stack padding to arrange its images. The client projects the anchor but lays out these images at ordinary HUD scale. Fit the group to the projected cell while preserving the atlas regions and native facts. Compare at fixed camera framing and after changing zoom.

The reference group has two images and projects to (2397, 1322). Its western neighbour projects to (2301, 1326). The original 500 × 350 crop starts at (2150, 1140) in `play-shot-human130-settled.png` and is preserved at `E:/civ5-overnight-20261123/readability-baseline/t130-yield-group-832.png`.

## Implementation

`3879890` maps one 128-unit yield sprite to 20 world units in playable 3D. Four original sprites with the original row spacing fit within one 64-unit tile. The UI uses the same projected geometry for drawing and hit testing and retains its original texture coordinates. Independent review, x64 qualification and the Play3D CPU test passed. The original T130 HUD showed yields and resources together. A wheel step reduced projected distances to 0.8 of their initial values. Returning restored all three unit anchors exactly. The new ordinary player entry is `E:/civ5-overnight-20261123/player/Play-T130.ps1`, with independent copies of T130 and T131.

The owner rejected the baseline as a visual result. In the new full frame the smaller yield groups uncover land and water, but much of the starting view is still fog. In the same game process three more wheel steps brought Rome to 1.953125 times the original scale. The land remains sparsely drawn. See `E:/civ5-overnight-20261123/terrain-t130-20-01/frames`. The capture wrapper reported `FAILED` because the client window was 3674 × 2032 while the backbuffer was 3834 × 2120. The journal also omits wheel events. Independent review checked the four original PNGs, actual input and anchor displacements, unchanged saves, four matching native observations and normal exit on that run. The scoped T130 acceptance is in `independent-terrain-review.json`.

## Standalone preview

Use a separate `civ5-preview.exe` for visual iteration. Link the playable D3D11 terrain renderer and camera. Load multiple scenario files, support interactive navigation and batch captures, and measure startup and memory against the integrated run. Start with a small synthetic terrain scene and a private copy of the actual team-visible T130 observation. Check both scenarios and compare terrain landmarks with the real T130 game frame. Gameplay and original Lua HUD acceptance stay in the integrated client.

The local T130 scenario already includes all 19,588 cells, with current terrain and entities only on the 145 visible cells. Its 2,859 previously explored cells outside sight retain their fog state. The import recovered four visible cities and ten units. Its source observation matches all 399,278 bytes of the accepted T130 reload. The preview implementer owns the executable and build target; the coordinator owns the converter and usage notes.

`e8d3a0a` built the independent AMD64 application. [Build and usage](../../client/preview/README.md). On this PC the executable is `E:/civ5-overnight-20261123/preview/app/civ5-preview.exe`. Open it for the terrain sample or use the adjacent `Рим T130.lnk` for Rome. The two Rome captures at 3834 × 2120 took 7.63 seconds in one invocation and peaked at 496 MiB of private commit. In the predetermined 500 × 350 crop, 165,673 of 175,000 RGB pixels matched the actual default game frame exactly with no shift or rescaling. The preview omits the Lua overlays. The interactive check exercised presets, wheel, pan, reset and normal exit using a Unicode scenario path. The independent review is in `E:/civ5-overnight-20261123/preview/independent-final-review.json`.

The first new feature was developed in the standalone preview. [Forest candidate `3b32334`](https://github.com/L1TTL3H0rSE/civ5-overhaul/commit/3b32334aa9cdc495403542393f755aead9ec672a) draws authored trees on the 23 visible forest plots of T130. Two visual iterations used the same private scene. The second one separates the lit crowns from the ground. Picking, preset camera matrices and the underlying terrain remained consistent with the baseline. An independent reviewer accepted the full frame and close view. Two full-resolution Rome views took 6.80 seconds together, with 497 MiB peak process commit. On this PC the latest preview and the Rome shortcut are in `E:/civ5-overnight-20261123/forest-preview/app`; captures and the independent review are in the parent directory.

## Forests in the playable client

The full x64 client built from `3b32334` passed the existing qualification with the previously recorded strategic-view failures and partial M1/M2 coverage. The component review is in `E:/civ5-overnight-20261123/forest-game21/qualification/independent-final-qualification-review.json`.

One original-menu T130 load produced the first game frame before any camera input. Three Roman unit anchors measured 1.963 times the old scale, matching initial zoom 2.944 at 2120 pixels. The full frame shows tree crowns, hills, yields, resources and the fog boundary under the original HUD. Rome's banner opened the original CityView with six citizens and Archer production. Return restored WorldView. Clicking the Warrior at (68,31) selected native unit 1002 and displayed its original unit panel. The game exited normally at T130. The screenshots and native evidence are in `E:/civ5-overnight-20261123/forest-t130-21-01`.

The frozen capture helper reported a failure. It expected the city title among clickable controls and allowed only one native city-selection command. The original screen displayed the title and automatically sent its standard citizen refresh on entry. Both native requests succeeded. The native observations after both calls matched the accepted T130 bytes. The original checkpoint and its isolated copy were preserved.

Independent game acceptance is in `E:/civ5-overnight-20261123/forest-t130-21-01/independent-forest-game-review.json`. The same run supplies the startup, CityView, Warrior and exit evidence. The earlier full turn/save/reload acceptance remains associated with its recorded build.

To play this build on the owner's PC, run `& 'E:/civ5-overnight-20261123/forest-player/Play-T130.ps1'` in PowerShell and open Single Player → Load Game. This entry has its own T130 and T131 copies and uses the qualified executable without the capture flag. The launcher passed `-CheckOnly` and both saves and the deployed binary were verified.
