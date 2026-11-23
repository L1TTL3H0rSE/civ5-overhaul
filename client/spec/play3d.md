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
land, hills and mountains have own centre heights of 5, 25 and 64 world units;
water and shared tile edges use 0. Six triangular facets per hex meet at exact
shared corners. These values do not fill in the unknown original height service.
Simple white city/unit markers accompany the original Lua banners/flags.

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
multiple zoom levels, shared corners/edge heights, relief classes, refusal of
hidden current facts, anchor offset recovery on newly visible hills, same-turn
continuation invalidation, clearing and incompatible mode options. It creates no
window and compiles no shaders. It is not evidence of a GPU render.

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
