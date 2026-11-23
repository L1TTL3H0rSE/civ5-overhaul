# Client-owned playable 3D surface

`--play-3d` opts the existing `--m4 play` session into the client's own D3D11
terrain style. Keep `--sv-camera <camera.json>` for the existing strategic-view
toggle. The save, game rules, legal command admission, resource gates and original
Lua UI remain on their existing paths. The renderer does not modify the save.

The surface reads `svPlotSnapshot` after core callbacks and whenever the command,
decision boundary, same-turn continuation, viewer or turn changes. Only current visible terrain and
plot-type fields determine relief/material. Invisible units are already filtered
by that query. Hidden and unexplored cells have separate neutral textures and a
flat client-owned surface; this is not a claim of remembered terrain. A rejected
snapshot or an unreadable/in-flight state clears the own surface and its anchors.

Our original procedural texture atlas distinguishes grass, plains, desert,
tundra, snow, coast and ocean; other terrain types use a neutral fallback. Flat
land, hills and mountains keep own centre heights of 5, 25 and 64 world units;
water uses 0. Each land corner averages the centres of its up to three physically
incident visible land plots. Any incident water, fog or unexplored plot instead
pins that corner to 0, keeping neutral cells flat and shared edges watertight.
Missing cells at a physical map boundary are excluded. No opposite-edge sampling
occurs on X-wrap maps: the same canonical image and real boundaries govern mesh,
world queries, picks and camera motion. Six triangles per hex (18 ground vertices)
meet at bit-identical shared XYZ corners. Adjacent equal-height land therefore
forms a continuous level surface; mixed heights form connected slopes. Terrain
light comes from each facet's physical upward normal and one fixed world light,
so level land has one shade. Water and neutral cells retain shade 1. These values
do not fill in the unknown original height service.

Coast and ocean retain distinct authored colors with a subtle periodic two-axis
texture. Their atlas cells repeat every 128 world units in XY across same-type
water, independently of hex centres, pan and zoom. The pixel shader only wraps
the interpolated world coordinates and performs the existing texture lookup;
there is no animated or per-pixel wave calculation. Hidden materials never use
this water path, and neither material nor geometry samples hidden neighbours.

Visible cities receive four authored pitched-roof buildings in place of the old
white city marker. Wall feet follow the same terrain triangles; level eaves clear
the highest footprint corner. Visible land Warriors have an authored shield and
club. Scouts and Pathfinders have a hood, pack and staff. The live renderer
resolves native IDs against the mounted unit types. Preview observations carry
the same symbolic names. Embarked, air, water and other unit types use a
generic pennant. Up to three visible units share a tile, in front of the buildings
on a city tile. The original Lua unit flags and city banners handle interaction.
Ground height and terrain picking come from the terrain triangles underneath.
The models are static and use geometry authored for this client.

Current-visible `FEATURE_FOREST` plots additionally receive four authored
low-poly trees. Trunk feet use the same terrain triangles as world anchors;
crowns remain decorative and do not enter terrain picking. Hidden features are
neither inferred nor accepted as current facts. The geometry reuses our existing
procedural grass/plains materials and contains no original game models.

Only initial renderer setup normalizes zoom to `1.5 * viewport_height / 1080`,
within the existing 0.375..6 limits. At 3834 x 2120 this is 2.94444; at 1920 x 1080
it is 1.5, giving equal vertical world coverage. Snapshot refreshes retain the
player's wheel choice. Explicit preview scenario zoom values override this
initial value; preview reports record the actual startup camera separately.

The original YieldIconManager's `Scaling=True` anchors use a client-owned
tile-relative image layout: a 128-unit atlas crop spans 20 world units, so a
four-icon row with the original -40 padding fits one 64-unit hex. Camera zoom
scales the complete image subtree, including row offsets and numeric overlays;
UI scale converts the same physical bounds for rendering and hit testing. Atlas
crops, source sizes, yield/resource options and the player's zoom are unchanged.
This policy is admitted only for YieldIconManager in own Play3D; IGE overlays,
resource icons, city banners, flags and other render modes retain their sizing.
It is an own visual choice, not a reconstruction of the original scaling formula.

GridOn draws narrow client-owned bands on the same revealed hex edges and facets;
unexplored cells have no grid. The original grid events control display, with the
persisted current option supplying the initial state. Grid vertices are separate
from terrain picking and use the same camera/depth pass.

Resource icons use the original ResourceIconManager and its create/destroy events,
not a second icon layer. Population comes only from this snapshot's visible,
revealed, active-team `GetResourceType(team)` results; technology-hidden and
nonvisible resources are not inferred. Snapshot changes reconcile resource type,
improvement and viewer identity. Original resource toggles and strategic-view
container hiding remain in charge. Original icon offsets retain exact plot/viewer
identity for visibility checks while their anchors use the shared camera.

Before original InGame initialization completes, surface/camera publication must
work without resource subscribers and retain pending resource reconciliation.
After initialization, require the original manager's ready create/destroy handlers;
absence or callback failure remains fatal. Camera publication from a resource
callback must not recursively dispatch resource events.

An unreadable snapshot immediately culls anchors from drawing, hover and input.
Resource removals wait for a readable, revealed plot because the original destroy
callback queries `Map`. Deferred records remain bounded by map plots; they cannot
become visible through a display toggle. This is deferred reconciliation, not a
claim that the original instance was released while core reads were unavailable.

One float32 orthographic camera supplies the GPU matrices, Lua anchor projection,
visibility culling and terrain triangle picking. Arrow/edge motion and mouse wheel
operate that camera, refresh the stationary cursor pick and emit the original
CameraViewChanged event. In own 3D, the first arrow key-down accepted by the Lua
camera handler also moves the focus by 32 / zoom world units on that axis, so a
tap still moves when key-down and key-up arrive before the next frame. Auto-repeat
does not add this initial step; held motion retains its existing speed and key-up
stops it. This is a declared client control, not a measured Firaxis motion curve.
Original Lua still hides edge scrolling when its fullscreen option is false. Original `UI.LookAt` accepts the same checked core Plot
identity before focusing it. Ordinary mode shows one canonical map image; pan is
bounded at map edges, including on X-wrap maps. Seam-copy rendering, animated
models, roads/rivers/features, native materials and pixel parity are not claimed.

In this authored orthographic mode, the public `CameraViewChanged` notification
has an explicit HUD compatibility payload, rather than the raw GPU view matrix.
The mounted original CP `CameraView.lua` divides its first two columns by its
third column and never reads our separate projection or viewport. The adapter
therefore derives those screen ratios from the same render camera, maps the CP
extents `[-0.45,0.45]` and `[-0.25,0.275]` to the effective pixel window, and uses
a constant homogeneous denominator. Its scale keeps CP's determinant guard
stable. This is a declared client representation, not a reconstructed original
camera. `world_anchor_3d_projection.view` / `.projection`, rendering, picks,
world heights and measured C6 paths retain their existing matrix contracts.

The effective culling window preloads 64 world units on each screen-space axis
and includes the full authored terrain height range 0..64. It samples no hidden
terrain. Rounded frustum corners are limited to the one canonical map image,
including on X-wrap maps. `VisibilityUpdated` follows each delivered camera
matrix so CP recomputes its set; its eight arguments contain the clamped grid
rectangle followed by four zeros. Unchanged view/projection/viewport data
suppresses repeated notifications, while original InGame initialization and
return from strategic view each establish a fresh HUD delivery. Stationary yield
requests then reuse CP's bounded current set without requiring camera motion.

The retained native23 profile/callback readback has two camera subscribers:
the CP tracker consumes the matrix, and the mounted EUI PlotHelpManager resets
its tooltip timer without reading arguments. The installed optional IGE editor's
mouse refresh callback tests the first argument's truthiness rather than matrix
entries; both the previous view and HUD payload are truthy tables. Mod code
that subscribes in this mode must use the documented HUD ratios, or use the
separate authoritative view/projection for rendering or projection calculations.

`--c6-surface-snapshot` remains the separately qualified measured diagnostic. It
still refuses play and still requires its original save, legal phase, visibility,
viewport and input receipts. Play3D never reads its height table or surface file.

## Verification

Local, lightweight only:

```
python client/tools/test_play3d_contract.py
git diff --check
```

Remote only, after the normal gated build (all `src/*.cpp` are already included):

```
client/out/client.exe --play3d-self-test
```

That entry runs only CPU assertions: triangle pick/project/height agreement at
multiple zoom levels, shared corner XYZ, connected relief classes, flat unstriped
plains and water, refusal of
hidden current facts, anchor offset recovery on newly visible hills, same-turn
continuation invalidation, clearing and incompatible mode options. It creates no
window and compiles no shaders. It is not evidence of a GPU render.
The preview's existing `--self-test` also checks uniform mountain/hill plateaus,
mixed slope lighting, water/fog/unexplored boundaries, canonical X-wrap edges,
single-cell and maximum-width narrow maps, and tree/building grounding.
The ordinary CPU entry also checks HUD event deduplication and unchanged camera
ownership. The full self-test additionally runs the installed, unmodified CP
camera source with map/grid/timer fixtures and real host event publication:
initial and stationary requests, pan, near/far zoom, viewport changes, and
canonical boundaries on wrapping and nonwrapping maps. All fixture terrain is
unexplored; visible-centre checks use the declared possible height range without
inferring hidden terrain. No CP source is bundled. Hosts without that undeclared
private source retain the ordinary math/delivery tests; a declared missing or
changed source fails instead of substituting a fixture implementation.

Remote visual/game acceptance: launch the normal game with `--play-3d`; inspect
land, mountain, hill and water textures; verify unit/city banners track pan, zoom
and LookAt; select a visible own unit and submit one currently legal right-click
move; verify the moved marker and banner agree with the new authoritative plot;
verify newly hidden cells lose terrain/entities/anchors; toggle strategic view
and back; verify Grid/Resource off/on, camera tracking and fresh-process preference
restore, original resource tooltip behavior and zero callback errors; advance
through one decision/turn and save/reload through the existing
workflow. Capture the real client and report exact build/save/run identities.
Successful compilation or CPU tests alone do not establish this acceptance.
