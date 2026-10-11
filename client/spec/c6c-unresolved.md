# C6c unresolved — minimal ordered A6 terrain capture plan

**ANALYST under decision 14a; proposals only.** C6c never launched the game,
an engine, a GPU capture or a live-memory probe. A6 remains blocked until
the owner restarts Steam without administrator rights. This document does
not perform or expand A6 authorization; the operator follows its own brief.
C6d can meanwhile draw qualified visible terrain at the declared camera.

## What is still UNKNOWN

| C6c rule / earlier request | Exact missing fact | Capture bundle |
|---|---|---|
| C6-CAMERA-06; C6-HEX-08/09; MEASURE-C6-CAMERA/COORDINATES | Loaded camera/phase, saved vs selection/capital recenter, native world/cube samples, physical viewport/DPI bridge | BASE then CAMERA |
| C6-CAMERA-07; MEASURE-C6-CAMERA | Wheel direction/step/limits/anchor, pan/resize/re-entry effects | CAMERA |
| C6-TERRAIN-09; MEASURE-C6-GEOMETRY/LAYERS | River edge masks to atlas cells and anchors; bend/junction/endpoint/wrap | LAYERS |
| C6-TERRAIN-10; MEASURE-C6-GEOMETRY/LAYERS | Road/rail cached geometry, width, joins, bridges and pillage branches | LAYERS |
| C6-TERRAIN-11; MEASURE-C6-GEOMETRY/LAYERS | Owner/team edge masks, corner vertices, side/color/overlap | LAYERS |
| C6-TERRAIN-12; MEASURE-C6-FOG | Cold-load remembered terrain/features, visibility/cache conversion and fog edge coverage | BASE then FOG |
| C6-PIPELINE-07; MEASURE-C6-PIPELINE | Actual bindings, formats, target/color space, MSAA/resolve, later state overrides and GPU order | BASE; layer deltas only if needed |
| C6-ART-10; MEASURE-C6-ASSETS | Active DATA/mount winners, wonder list/variant/fallback, generated team-color inputs | BASE; missing cases in LAYERS |

The inherited C6-HEX-10 is narrowed: normal terrain and ordinary sprite
geometry, normal UV and river supplied-cell UV have static contracts.
Do not spend a separate session rediscovering them. A baseline draw verifies
their application to the actual loaded profile; a discrepancy becomes
evidence to review, not an assumed capture error.

## Ordered capture list

1. **A6-C6C-BASE — one reusable first-strategic-frame GPU capture.** Use the
   P2 input save SHA256
   `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`;
   record T128 input, actual resumed phase and first human-active T129.
   Before any camera input, record selected entity/capital identity and
   the camera/screen at load completion and at first human-active frame.
   Record the first strategic frame after the authorized toggle. Only that
   strategic frame needs the initial full GPU capture; earlier stages need
   camera/state values and screenshots, unless the operator cannot obtain
   them without a capture.

   Preserve viewport origin/size, window client/content bounds, physical
   resolution, DPI and UI scale; HD, grid/overlay/feature/fog/icon settings;
   save/DLL/EXE/DB/mount identities and selected texture payload hashes.
   Extract one identified even-row terrain draw and one odd-row draw:
   plot coordinates, vertex/index/instance bindings, vertex inputs/post-VS
   positions/UV, semantic constants, shader hashes, sampled SRV format/
   mip/sampler, blend/depth/raster state, target formats, sample count,
   resolve/postprocess chain and ordered draw IDs through the final image.
   Include a known visible plot, revealed-hidden plot and never-revealed
   neighbor in the same record where the view permits; absence is NOT RUN.

   **Deliverable:** capture plus address-free values sufficient to solve
   artwork pan/zoom/phase and to compare the new normal terrain rules.
   Recover pan from known plot art and screen locations, using at least
   two distinct centers to determine zoom and another to check it. Report
   UV phase modulo its texture period and any retained native phase value
   separately. Record which source profile actually won; C6a's 274 rows
   and CL3's 380 rows cannot be treated as interchangeable. If this capture
   contains the layer cases below, reuse its draws instead of recapturing.

2. **A6-C6C-CAMERA — short state sequence, targeted GPU capture only on
   change.** From BASE, obtain paired native GridToWorld and ToHexFromGrid/
   ToGridFromHex/HexToWorld results for (0,0),(1,0),(0,1),(1,1), plus one
   identified on-screen landmark of each row parity. Record all components,
   map dimensions, wrap flags and the same loaded phase/view orientation;
   use supported observation hooks, not guessed basis constants. Measure
   the existing WorldAnchor screen location for one of these landmarks if
   available, including viewport offset. Missing access stays UNKNOWN.

   Keep the cursor at a recorded point; take one positive and one negative
   zoom step, then reach each interactive limit while logging the steps and
   resulting pan/zoom. Record one known pan, one viewport resize and one
   strategic exit/re-entry with no intervening selection. For X wrap, use
   one seam crossing and record both image translation and UV phase. Y-wrap
   behavior is requested only if enabled. Capture a second GPU frame only
   where the constants/bindings cannot otherwise be read. Distinguish
   configured bounds from actual input limits, and a camera preserved on
   re-entry from a camera reset on load. If saved-position versus native
   load recentering remains indistinguishable, report it UNKNOWN; a second
   owner-authorized reference load is conditional, not mandatory new play.

   **Deliverable:** paired numbers and an ordered stimulus/state ledger,
   enough to qualify the grid/world/art/screen bridge and camera behavior.
   Native pixel-exact hit testing and mouse-command selection are separate
   inherited requests, not inferred from these centers.

3. **A6-C6C-LAYERS — only draws missing from BASE.** Prefer a single area
   that contains an isolated river edge, bend/junction/end, connected road
   pair, rail segment and an owned border with a concave/convex corner.
   Include a seam instance only for wrap-specific topology. Record known
   core edge/route/owner/team facts and plot IDs alongside each draw's
   buffers, indices, UV, color inputs, constants, resources and draw order.
   For river, return the selected atlas cell and artwork anchor per core
   edge configuration. For routes, distinguish actual connected/disconnected,
   road/rail, bridge and pillage cases; an absent case remains NOT RUN.
   For borders, identify owner selector, generated team-color entries,
   inner/outer side, edge masks and corner mapping.

   Reuse baseline feature/hill/wonder draws to verify texture/list selection
   and relief suppression. If ambiguous, add only the required feature or
   wonder example. Compare grid off/on on the same terrain to identify the
   gap's underlying pass/color; compare feature enabled/disabled only when
   required to identify a layer. Each toggle is a paired delta with other
   state held fixed. Non-normal overlays and unrelated icon stacks do not
   require a new full capture in this terrain pass.

   **Deliverable:** a small case table from core facts to primitive/atlas/
   color/order, with captured draw IDs. No invented vertices or blanket PASS
   for variants missing from the available map.

4. **A6-C6C-FOG — cold-load knowledge plus the minimum history observation.**
   First classify the visible/revealed-hidden/never-revealed plots already
   recorded in BASE, before any fog-display toggle. Compare available
   player-safe terrain/feature/owner/route facts, emitted native cache/event
   states, excluded/emitted draws and boundary primitives. Name the exact
   conversion between observation enums; do not equate a private cache
   number with HexFOW or a core boolean because the values look similar.

   Only if the cold-load record cannot establish remembered terrain/
   features, use an operator-authorized reference/history case in which the
   same plot was observed, became hidden and later reappeared. Record the
   actual change and available remembered fact; no synthetic full-world
   substitution. Reuse the permitted captures of that sequence. A paired
   fog-display toggle may isolate the draw group, but supplies no knowledge.
   If a qualifying history case is unavailable, leave the hidden terrain
   producer UNKNOWN and retain C6d's visible-only declared milestone.

   **Deliverable:** knowledge-to-draw table, history qualification and fog
   edge/order evidence. Color-only shader equations alone do not pass this.

## Recording and closure

Every bundle records time, phase, immutable input hashes, viewport/camera,
stimulus order and per-case PASS/FAIL/NOT RUN. Keep game assets, capture
payloads, bytecode and listings out of git; the analyst translates observations
to address-free rules/vectors before C6d consumes them. A repeated native
frame at unchanged state is the reference repeatability check, not ten
independent measurements. Use the same capture for multiple rules where
its evidence actually covers them.

Native picking/ties, click/selection behavior, second strategic event flag,
unit stacks, minimap and full HUD/world-anchor acceptance retain their
existing C6a/C4 requests. This focused list neither erases them nor silently
expands A6 into another full UI campaign. **Terrain at a declared camera is
drawable; restored native view and complete strategic-map conformance are
still NOT VERIFIED.**
