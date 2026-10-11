# C6-LAYERS — computational family

ANALYST C6a. Layer selection and bounded placement. No shader/blend/depth equivalence is inferred from CPU enqueue order. Input field names in vectors describe explicit state, not a new engine ABI.

Sources and area identities: `../c6a-provenance.md`, `../sv-source-profile.json`.
UNKNOWN proposals: `../c6a-unresolved.md`. Vectors are explicit stimuli and
expected bounded observations, not recorded native outcomes. File hashes in
vector expectations are DATA identities even when a neighboring rule is BINARY.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-LAYERS-01 | BINARY | UI-C6-ICON-MODE | SetStrategicViewIconSetting accepts one Lua-integer-converted argument. Indices 1..5 select ALL/NONE/UNITS/RESOURCES/IMPROVEMENTS. ALL enables units/resources/improvements and split placement; NONE disables all four; category-only modes enable exactly that category and disable split. Out-of-range index leaves flags unchanged. Wrong arity diagnoses without change. Return count is zero. |
| C6-LAYERS-02 | BINARY | UI-C6-FEATURE-FOG | StrategicViewShowFeatures accepts one Lua-truth-converted value and changes ordinary-feature, natural-wonder and relief group enables together; it does not change icon-mode enables. StrategicViewShowFogOfWar changes its independent fog-drawing flag. Both return zero results; wrong arity diagnoses without change. 0 and empty string are true in Lua; false/nil are false. |
| C6-LAYERS-03 | BINARY | UI-C6-OVERLAY | SetStrategicViewOverlay accepts one Lua-integer-converted index 1..9 in C4-MINIMAP-03 order; invalid index leaves the current overlay unchanged, wrong arity diagnoses, zero results. This does not make each overlay a mere tint; native terrain branches differ and their complete colors/legends remain a capture gate. |
| C6-LAYERS-04 | BINARY | UI-C6-LAYER-DISPATCH | For enabled, nonempty stages, the dispatcher establishes this relative enqueue order: terrain, river, ordinary feature, natural wonder, relief, resource, improvement, city base, selection, units, city labels. Additional stages occur between these entries. This is a subsequence, not a complete order or proof that subsequent GPU batching preserves it. |
| C6-LAYERS-05 | BINARY | UI-C6-RESOURCE-PLACEMENT | For a valid resource cache index below min(resourceTextureCount,64), normal resource placement is a 256x256 primitive at plot artwork origin (center-128 on both axes). ALL split placement is 128x128 at origin+(128,64). A sentinel/out-of-range index emits no resource primitive. Eligibility of the cached resource is a separate active-team gate. |
| C6-LAYERS-06 | CORPUS | EUI UnitFlagManager.lua:1126-1133; EUI CityBannerManager.lua:1675-1680 | For (strategic,showCityBanners), civilian/military/airbase/selected flag containers hide when strategic; garrison hides when strategic and not showCityBanners. CityBanners hide when strategic and not showCityBanners; StrategicViewStrikeButtons hide when showCityBanners or not strategic. This does not imply every underlying instance is visible or clickable. |
| C6-LAYERS-07 | CORPUS | EUI CityBannerManager.lua:1667-1673,998-1010 | Outside INTERFACEMODE_SELECTION, city banner buttons are disabled and their tooltips disabled; selection reenables both. The strategic city strike button uses a separate WorldAnchor, positioned from GridToWorld. Do not put it into the ordinary unit-flag container or invent a fixed screen offset. |
| C6-LAYERS-08 | CORPUS | CP MiniMapPanel.lua:176-218,354-385; C4-MINIMAP-06 | Map option application calls UI.SetGridVisibleMode, UI.SetYieldVisibleMode, UI.SetResourceVisibleMode, trade-route display and recommendation hooks, then strategic feature/fog/icon/overlay providers. Mod overlay selection first sets native overlay 1 and calls global Events.ClearHexHighlights, disables the previous overlay callback if any, then enables the new callback. Unlike path cleanup this is a global clear. OverlayAntiquities is an InGameUIAddin path; MiniMapOverlayAddin registry remains separate. |
| C6-LAYERS-09 | CORPUS | CP InGame.lua:1181-1207 | RequestYieldDisplay uses civilian-yield option and core selection capability: work-capable selection with yields allowed requests EMPIRE; otherwise found-capable selection with a unit requests AREA radius 2 at that unit; otherwise, when no city screen is open, request AREA radius 0. The unit DontShowYields flag suppresses the work branch. Exact yield icon rasterization is not established here. |
| C6-LAYERS-10 | UNKNOWN | MEASURE-C6-PIPELINE; MEASURE-C6-LAYERS | Resolve actual draw order, blend factors/operations, alpha convention, color space, depth/stencil, MSAA/resolve, samplers, shaders, grid/yield passes, borders/fog/roads and all overlay colors. CPU order and DDS alpha are insufficient for pixel acceptance. |
| C6-LAYERS-11 | UNKNOWN | MEASURE-C6-STACK; MEASURE-C6-ANCHORS; MEASURE-C6-MINIMAP | Resolve unit priority/stack/selected/embarked/airbase placements, city label placement and collision, clipping against HUD, health/team colors, world-anchor camera bridge, minimap image/rectangle and texture-handle lifetime. Reuse C4 metadata arity but do not fabricate its image. |
| C6-LAYERS-12 | CORPUS | CP New UI/CameraView.lua:94-100,157-177,237-254,335-408 | When this CP addin is selected, its strategic UI-culling set is the inclusive grid rectangle center x plus/minus 14 and center y plus/minus 9. Y is first clamped to map bounds, even if WrapY is true; grid_to_index applies Lua modulo for wrapped X and deduplicates indices. This is a UI preload set, not team revelation or exact native renderer culling. A 0.1-second timer recomputes only when should_update and camera_data are present; VisibilityUpdated and StrategicViewStateChanged set the flag, CameraViewChanged stores the matrix. On a recompute, emit leaves, then enters, then queued full-set responses; iteration within a set has no declared order. |
| C6-LAYERS-13 | CORPUS | Base ResourceIconManager.lua:152-178; CP YieldIconManager.lua:319-352,469-496 | When the base ResourceIconManager is selected, its ordinary resource container always hides in strategic view; leaving restores its saved resource-hide flag. USER_ALL_RESOURCE_ON/OFF updates that flag but cannot unhide the container while strategic. Native strategic resource icons remain the separate icon-mode layer. CP YieldIconManager renders only non-null, active-team-revealed plots and consumes CameraView plot-set events; UI culling does not reveal hidden plots. |


## C6c addendum — normal terrain pass and safe knowledge boundary

C6-LAYERS-04 remains a CPU enqueue subsequence, not a full GPU order.
C6-PIPELINE-01..06 now supplies normal terrain/ordinary-sprite shader
semantics and bounded blend/sampler/depth/raster defaults (BINARY
UI-C6C-MAPSHADER/DRAW-ENTRY/SAMPLER/BLEND/RASTER). This narrows rule 10's
UNKNOWN; the actual render target, color space, MSAA and later overrides
still require A6-C6C-BASE. Rules and previous vectors are preserved.

C6-TERRAIN supplies terrain/feature/relief geometry and river UV. Routes,
border masks/joins, complete fog topology and grid-gap composition remain
A6-C6C-LAYERS/FOG. Color-only shader branches in C6-PIPELINE-08 are not
proof of their producer inputs or complete layer behavior.

The declared C6d terrain milestone uses currently visible, qualified facts
and same-profile asset joins. C6b's open question 3 still applies: cold-load
remembered terrain/features are not supplied by a full-world snapshot.
Omit unavailable knowledge and report coverage; a fog-display toggle cannot
grant hidden state. CameraView's UI-culling rectangle is not revelation.
See ../c6d-handoff.md and ../c6c-unresolved.md for implementation/capture gates.

## C6e addendum

[C6-UNITS](C6-UNITS.md), [C6-CITIES](C6-CITIES.md),
[C6-RIVERS](C6-RIVERS.md), [C6-ROUTES](C6-ROUTES.md),
[C6-BORDERS](C6-BORDERS.md) and [C6-FOG](C6-FOG.md) add bounded native
consumers and explicit provider stops. EUI WorldAnchor flags/banners stay
separate UI. Native city base and owner borders precede occlusion; unit
sprites and native labels follow it in the inspected CPU dispatch. This
does not replace the earlier GPU-order/state gate. C6e does not resolve
full stack priority, hidden city memory or route mesh generation.
