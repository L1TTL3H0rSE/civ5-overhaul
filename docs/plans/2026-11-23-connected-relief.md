# Connected relief in playable 3D

Status: `active`. The accepted settlement build grounds every hex corner at zero. Two neighboring hills therefore descend to sea level along their shared edge. Flat water also carries the six directional bands used on mountains.

Use the visible land around each shared corner to draw continuous slopes. Keep land centers, sea level, flat fog, current-visibility limits and the canonical map boundary. The world provider, object anchors, mesh picking and grid must see the same surface. This is authored terrain on the C++/D3D11 path. The measured T129 snapshot and H6 reconstruction have their own scope.

The renderer owner handles the shared mesh and its direct consumers. Use the existing settlements and private Rome scenes, cameras and before frames. Check adjoining heights, water and fog boundaries, world height and picking on both sides of an edge, and the placement of houses and trees. Inspect the actual overview and close captures before proposing a game integration.

In parallel, exercise the published settlement build through the existing C5z cycle from an original-menu load to a new manual save and fresh 3D reload. This uses the single native slot first. The relief preview follows. Retain the original package, user profiles, save identities and independent acceptance.

The first five preview captures preserve their cameras and show connected mountain shoulders and level plains. The physical terrain no longer gives flat water six radial light bands. The atlas still repeats a broad diagonal stripe across every water tile. The next material pass addresses that visible issue in the same preview before game integration. The first canonical setup stopped before launching the game because its settings had already been relocated. Use the approved original profile inputs to prepare the next isolated data directory.

The second iteration replaces the per-tile water stripes with a low-contrast periodic texture sampled in world coordinates. Coast and ocean keep distinct colors. All five views preserved their camera matrices and focus picks. The reviewed standalone package is `E:/civ5-preview/civ5-preview.exe`; the adjacent shortcuts open the coastal towns or the private T130 scene. Assets and checkpoints from the installed game stay local.

The settlements player completed the full original-menu C5z cycle after its driver started respecting the 32-character SaveMenu limit. Its [acceptance](2026-11-23-playable-settlements.md) is published. The connected surface changes the geometry used by the movement picker. Run the same cycle on its qualified executable using the now-included stock driver.

The new renderer is visible in the actual T130 client, source `1f224b8`, executable SHA-256 `12601307b69cc31cd2da51c00458100edee4b849ddbd2bc386859c89fc5b5058`. The first screenshot request landed during loading. The subsequent settled frame was captured in the same process before the first map input. See `E:/civ5-overnight-20261123/connected-relief-t130-23-01/frames/terrain-game-before-after.jpg` for the same stretch of coast and mountains in the two versions. The native Rome CityView and Warrior selection were exercised.

In that session the original Map Options checkbox hid tile yields while resource icons remained. Turning the checkbox on again saved the expected preference but left the yields invisible. The restored and off map crops were identical. The journal also reported `Lua trace table too large`, and the observer ended with a failed result despite the normal game exit. Retain the original failed capture, the settled capture, the private preference record, and both toggle frames. Investigate the restoration on the ordinary UI path; a correct preference file alone cannot close the defect.
