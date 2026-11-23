# Recognizable units in playable 3D

Status: active. Baseline: published `cb98cd3`, CL30 R2. The original-menu turn, manual save, fresh T130 reload and stationary yield-icon round trip have passed. The map still draws the same small white marker for every unit outside a city.

Show an authored Warrior and Pathfinder/Scout on the live map and in the lightweight scenario executable. Use the existing active-team projection, terrain surface and camera. Preserve native selection, movement, fog and save behavior. Other unit types need an honest visible fallback. The stand uses the same renderer and can load private observation scenes.

1. Convert qualified visible units to grounded meshes. Check type lookup in live numeric IDs and exported names, hidden cells, stacked units and the town footprint.
2. Make the standalone unit scene runnable by name. Compare its normal and close views and a real T130 export. Independent review covers both source and actual frames.
3. Qualify the exact shared client revision, check the original-menu turn and reload, then inspect an actual Warrior beside its original HUD at ordinary camera scale. Retain a bounded blocker if integration or visual acceptance fails.

The renderer implementer owns the shared mesh and CPU tests. The coordinator owns the preview scene, packaging and plan. The native runner owns the guarded run and its receipts; one heavy workload at a time. Both builds use the existing toolchain and supervisor.
