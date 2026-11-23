# Playable terrain preview

`civ5-preview.exe` opens a scene in the same D3D11 terrain renderer and orthographic camera used by the x64 game. Use it to inspect terrain geometry, materials, markers and camera framing. The game client handles Lua HUD, gameplay commands, save files and loading screens.

## Run a scene

Open the executable for the bundled terrain sample, or drag another scene file onto it. Use the wheel to zoom, the arrows to pan, Tab to switch views, R to reset the view and Escape to exit. Batch mode captures each named view from one scene load. Choose a fresh output directory for each comparison.

```powershell
.\civ5-preview.exe --scene .\rome-t130.json
.\civ5-preview.exe --scene .\rome-t130.json --physical 3834x2120 --output-dir .\frames
```

Open the bundled coastal and hillside settlements with `civ5-preview.exe --scene settlements`. Keys 1, 2 and 3 show the harbor, the wooded hill town and the whole scene. Both the executable and this scenario work independently of a game installation.

Open the unit scenario with `civ5-preview.exe --scene units`. Press **1** to see the units together at normal camera scale, **2** for the Warrior and Pathfinder, and **3** for units sharing a city and the adjacent water. The scene uses invented terrain and public unit names. Existing observation scenes also carry unit type names.

## Build

From the checkout root, use the existing x64 toolchain and Lua 5.1 headers. The preview target links its own entry point. Incremental builds reuse the unchanged shared renderer objects.

```powershell
python -B client/build.py --target preview --incremental --toolchain <toolchain> --lua-include <headers>
```

The executable and bundled JSON scenarios are in `client/out/preview`. Add another scene under `client/preview/scenarios` to include it in the next preview build.

## Use another game state

Export an existing active-player v2 observation locally. Supply the camera focus in map coordinates and the map's X-wrap setting. The observation contains the dimensions and visible terrain symbols. It omits the wrap flag. The current renderer supports maps with no Y wrap.

```powershell
python -B client/preview/from_observation.py obs_initial_p0.json rome-t130.json --no-wrap-x --focus 65 33
```

The exporter copies terrain facts and entity markers only for visible cells, preserves explored fog and leaves unexplored cells empty. It writes a new file and records the input digest. The stock camera and closer view use the same focus. Private observations and exported scenes can stay outside the checkout.

Add a view by giving it a name, a focus and a zoom in the scene's `views` array. Put visual features in the shared playable renderer so the same implementation can be exercised in both applications. Verify HUD layering and interaction in the game when those consumers are affected.

This branch adds authored trees to visible `FEATURE_FOREST` cells and a
viewport-normalized initial camera (1.5 at 1080 pixels high). Explicit scene
zooms stay fixed for before/after comparisons. The report's `startup_camera`
records actual initialization before selecting those views; it does not prove
the full game HUD. `--self-test` runs bounded CPU geometry, grounding, visibility,
picking and framing assertions without creating a graphics device.
