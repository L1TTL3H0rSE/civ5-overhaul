# Visible settlements in playable 3D

Status: `done`. Visible settlements are accepted in the standalone preview and in the original-menu T130 session. The previous build at `058971a` used one small pyramid at each visible city. On its Rome frame the original banner covered most of that marker.

Replace the marker with recognizable houses on the real tile surface. The artwork belongs to the client. Use current visibility and the existing city fact, and keep the original banner, selection, unit markers, fog and camera. A visible forest on a city tile should remain distinguishable.

The renderer owner implements the geometry in the shared Play3D mesh. The coordinator supplies a public coastal and hillside scene, bundles it with the preview and prepares the handoff. Iterate in the preview at playable zoom. Check the Rome scene and a wooded hillside city, terrain grounding, fog and picking. Independent review covers the visible result and shared renderer consumers.

Game acceptance requires the untouched starting frame with the original Rome banner, visible buildings around it, and a working original city-selection path on the consolidated candidate.

The preview at `e850393` draws four buildings with pitched roofs per visible city. Their walls meet the terrain triangles at all four corners. The wooded hillside keeps a tree at the edge of the settlement. Both Roman and synthetic scenes retain their previous ground picking. The Rome scene contains four visible cities. In the second iteration the taller building moved to the near right and the houses turned to expose their side walls. Against the recorded Rome interface, the predicted number of distinguishable town pixels in the same crop rose from 2,082 to 3,191.

The independently reviewed preview is in `E:/civ5-overnight-20261123/settlements-preview/app`. Open the settlements shortcut for the public sample or the Rome shortcut for the locally exported T130 scene. The review covers the source, five captured views and unchanged ground picking. See `E:/civ5-overnight-20261123/settlements-game22/qualification/independent-source-review.json`.

One original-menu T130 load on the full client produced an untouched starting frame with pale façades and a dark entrance visible below Rome's original banner. The yield symbols still cover part of the roofs. At the same camera and HUD settings, 3,144 of the 3,191 comparison pixels were closer to the new town preview than the previous pyramid. Opening Rome displayed the original CityView, Return restored the map, and clicking (68,31) selected Warrior 1002. The native default, city and unit captures are in `E:/civ5-overnight-20261123/settlements-t130-22-01/frames` alongside a side-by-side crop of the previous and current game frames.

Independent visual and interaction acceptance is in `E:/civ5-overnight-20261123/settlements-t130-22-01/independent-settlements-game-review.json`. It verifies three visible façades, clean exit at T130, eight matching native observations and the original and copied saves. The scope is startup visibility and selection. The earlier turn/save/reload result remains on its recorded build.

For ordinary play on the owner's PC, run `& 'E:/civ5-overnight-20261123/settlements-player/Play-T130.ps1'` and choose Single Player → Load Game. It uses the qualified executable and separate T130/T131 copies. The normal launcher passed `-CheckOnly`. The standalone alternative is `civ5-preview.exe --scene settlements` in the preview package above.
