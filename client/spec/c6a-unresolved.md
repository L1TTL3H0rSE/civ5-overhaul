# C6a unresolved gates and A6 strategic-view capture request

ANALYST under 14a. **Native runtime/pixel acceptance NOT RUN.** The first
static pass has 67 rules: 54 resolved within stated bounds and 13 UNKNOWN.
Twenty bounded BINARY evidence areas support 20 rules; they do not establish
all native layer behavior. The 225 vectors are declarations, not native or
client execution results. C6b receives these specifications only.

`sv-command-map.json` additionally lists 26 command ABI gaps and four engine
provider requests. Three bounded submit mappings are documented, not
executed. Source/phase/pixel and command gates must remain separate.

## What must be resolved

| Proposal | Question and exact evidence needed | Owner / acceptance consequence |
|---|---|---|
| MEASURE-C6-ENTRY | Two independent primary loads: actual first human checkpoint, T129/calendar, active player/team, initial view, selected objects/mode, popups, default/restored camera/options and event occurrence. Record automatic remainder and autosaves. | A5/A6; missing phase or modal state blocks base reference |
| MEASURE-C6-SOURCES | Live nine-mod profile, selected CP/VP WorldView and XML/include companions, CameraView/YieldIconManager, native asset mount choices. VP source references SEALIFT while the pinned InterfaceModes table lacks it; do not invent a DB row. | A5/A6 approved source observation; cached names alone do not establish runtime closure |
| MEASURE-C6-EVENTS | Emission versus delivery, context/frame, sequence, arity/types and values for view changes, mouse-hex, visibility/FOW, camera, selection, path/range, minimap and world anchors. Establish second strategic flag producer and core-fog→Lua-event conversion. | Separate approved event observation; RenderDoc alone cannot close this |
| MEASURE-C6-ASSETS | Native texture/SRV identities and file candidates, unit culture/era overrides, feature/wonder choice, missing-type fallback, generated textures and loaded mip chains. Two different-byte candidate names: sv_greatartist.dds and sv_tercio.dds. | A6 texture/draw inspection plus source receipt; unresolved winner blocks affected pixels |
| MEASURE-C6-COORDINATES | Loaded grid↔native hex basis, GridToWorld/HexToWorld and WorldAnchor placement; actual renderer viewport and C2 physical/logical scale bridge. Match several global even/odd rows and a wrapped copy. | A6 matrices/vertex data and approved observable coordinate records; S1 is not a replacement |
| MEASURE-C6-CAMERA | Restored pan/zoom, interactive min/max, wheel/keyboard increments and anchors, drag/edge scrolling, recenter/clamps, resize behavior and world wrap. Static setup bounds are not proof of interactive limits. | A6 paired frames with exact actions and matrices; no guessed camera constants |
| MEASURE-C6-GEOMETRY | Actual per-layer positions/indices/topology/UVs, terrain versus feature quad bounds, hex shape, corner/edge coverage, grid variant and world-wrap seam geometry. | A6 mesh/pipeline export; no idealized hex/pixel-center substitution |
| MEASURE-C6-PICK | Screen→plot ties at centers/edges/corners, off-map, seams and zoom extrema; city/unit/resource/tooltip overlap; full ProcessStrategicViewMouseClick result/action. Static city-label rectangles are only one subroutine. | Astra observable selection/hover plus approved trace when necessary; GPU fragments are not input dispatch evidence |
| MEASURE-C6-INPUT | Exact live mode/modifier and UI consumption behavior; wheel/keyboard/touch/double-click; city/unit selection and cancellation; PLACE_UNIT's commented send/CP unitPlot ambiguity. | Astra input records without gameplay orders for this reference; unresolved action routes remain open |
| MEASURE-C6-FOG | Separate visible, revealed-nonvisible and unexplored render/pick/help state for active team; retained owner/improvement/route/city/unit data; border/rivers across exploration edge; active-player change behavior. | A6 paired layer/pixel data plus team-qualified core evidence; full-world events are not a player projection |
| MEASURE-C6-FOG-OFF | Same three knowledge states with only strategic fog checkbox changed. Identify exactly which textures/draws/pick/help change. Record and restore the option through UI. | A6; never infer reveal-all from the label |
| MEASURE-C6-LAYERS | Ordinary/natural feature eligibility, relief overlap, routes/pillage, all icon/overlay modes, grid/yields/trade/recommendations, border/fog layer placement and suppression. | A6 paired frames and draw removal/addition; unsupported active layer blocks composite acceptance |
| MEASURE-C6-PIPELINE | True GPU draw order, shaders, resources, vertex/constant data, blend/depth/raster/sampler state, alpha/color space, MSAA and resolve, map→HUD composition. | A6 RenderDoc records below; static CPU enqueue order is insufficient |
| MEASURE-C6-STACK | Multiple units, civilian+military, selected/garrison/embarked/air unit icons, priority/offsets, health/owner colors, city base versus labels, overlap and draw/pick order. | A6 on naturally present states; absent cases are NOT RUN |
| MEASURE-C6-ANCHORS | City banners/strike buttons, unit/garrison flags, yield/resource anchors and tooltip placement under camera/zoom/UI scaling; exact clipping against HUD. | A6 plus unchanged Lua context state; no fixed offsets guessed from one frame |
| MEASURE-C6-MINIMAP | Texture content/format/handle lifecycle, broadcast dimensions/padding, camera rectangle, strategic-view effects, click recenter, wrap seams and trim composition. | A6 frame resources plus separate event metadata trace; C4 payload shape alone is insufficient |
| MEASURE-C6-PREVIEW | Movement/range/attack/embark/route/waypoint previews, inaccessible nodes, turn/remaining-movement labels, glow/animation, named styles and update timing. Check concealed-blocker implications of candidate enumeration. | A6 preview-only frames and real core path results; no client pathfinder or command-based probing |

## A6 scope, safety and evidence ownership

Decision 63 gives A6 the approved RenderDoc mechanism. Its primary assignment
is M1; strategic view is a follow-on if time remains. Prioritize the **P0
base strategic frame and draw packet** below, then P1, then coverage cases.
This document requests measurements; it does not authorize this C6a session
to launch the original game/core or inspect live-process memory.

Use Fable's receipt for **RenderDoc 1.46 portable**, official archive
`https://renderdoc.org/stable/1.46/RenderDoc_1.46_64.zip`, SHA-256
`9ca4d09ecaba2cc791168660d6fc2a7e3d70fe67146e87ec05c5f8dea70772f7`.
The receipt records x86 capture support, signature verification and portable
extraction; C6a read it but did not download, execute or independently
revalidate the tool. A6 follows its own approved launcher/capture route and
memory limits. No CEG, executable patch, arbitrary injection, game/mod edit,
debug reveal, live-memory probe or configuration-file edit is requested.

Fable first backs up/hashes the saves as in A5. Record the actual selected
save hash, launcher/profile/settings and the game's automatic resume plus
autosaves. Do not overwrite either input save or save manually. No player
order, End Turn, war choice, production/research choice, editor or fabricated
map state is part of this capture plan. Select/hover/pan and reversible map
display options through the normal UI only, recording every action and
restoring original values. HD/MSAA/DPI are recorded, not changed. Any future
HD-off or other profile experiment is a separate approved reference.

All `.rdc`, screenshots, exported resource bytes/meshes, shader material,
private logs and raw draw records stay in A6's ignored analysis directory.
Only clean measured statements, hashes, public API/state names and numeric
behavior enter contracts. Never copy shader/decompiled code or addresses
into `client/spec`. A screenshot or replay resource is not a replacement
asset for the client.

If an already running game, popup or missing capture support prevents the
case, record the obstruction and stop that dependent case. Do not select a
decision or use another save to force the base reference. At the end Astra
exits normally without saving; Fable records generated autosaves, preserves
the evidence and restores the backed-up save directory via the A5 procedure.

## Exact frame matrix

Every frame carries a state record: capture/frame ID, timestamp, source save
hash and actual turn/phase, active player/team if observable, client rect and
DPI/scale, renderer viewport/scissor, camera values, selected unit/city,
interface mode, option vector, overlay/icon indices, hover coordinates,
modal state, animation/clock phase and exact input actions since the base.
Mark unavailable values explicitly; do not invent them from a screenshot.
Raw `.rdc` and exported PNG/data hashes identify the observation.

Use the primary save for base and ordinary cases. Locate examples only by
normal UI among already known plots. If it lacks a required state, T139 is
a separately labelled secondary reference after Fable's backup procedure;
otherwise the case remains NOT RUN. No turns/orders are used to manufacture
roads, enemies, stacks, embarkation or natural wonders.

| ID / priority | Native state and action | Capture and comparison purpose |
|---|---|---|
| SV00 / P0 | First stable primary human checkpoint before strategic toggle; record current view/camera/options. | One cursorless PNG and optional frame establish entry conditions; normal 3D world is not a C6 pixel target. |
| SV01 / P0 | Enter strategic with button; no selection/order change. Keep current options and restored camera; record actual values rather than forcing ALL. | One complete GPU frame plus three cursorless PNGs at least 500 ms apart; full draw/state packet below. This is the primary strategic reference. |
| SV02 / P1 | F10 exit, record; F10 reenter; preserve option state. | Entry/exit UI containers, second event flag where observable, camera persistence and resource lifetime; pair with SV01, without asserting same pan until verified. |
| SV03-1…5 / P1 | At fixed camera set each icon dropdown index ALL, NONE, UNITS, RESOURCES, IMPROVEMENTS, changing only that control. Restore base index. | One frame per distinct state; identify disabled categories, resource split bounds, unit/icon draw counts and overlap. SV01 can serve one row only if all state agrees. |
| SV04 / P1 | Same camera, ordinary features/natural wonder/relief in view if present; toggle Features off then restore. | Before/after frames, suppressed feature/relief draws and unchanged other layers; do not assume every terrain example exists. |
| SV05a/b / P1 | A fixed view containing visible, revealed-nonvisible and unexplored regions if available; Fog on then off then restore. | Two frames, texture/pixel histories for all three classes, exploration seams, borders/rivers, unit/city visibility and help/pick eligibility. |
| SV06a/b / P1 | Use normal zoom to actual minimum and maximum without changing window/DPI. | Endpoint frames plus recorded input counts/positions and matrices; inspect sprite footprint, mip/SRV levels, clamps and anchored HUD. |
| SV07a/b / P1 | Pan to X seam if map wraps; record both sides and a duplicate visual plot if visible. | Paired frames/matrices/draw bounds and hover/selection records; identify repeat period and canonical plot identity. Nonwrap maps do not establish this case. |
| SV08a/b / P1 | Select a known owned unit, then a known owned city using normal UI; no order. | Unit selection/highlight/health/stack and city labels/banner/strike anchor, including HUD overlap; record whether city screen changes visible map regions. |
| SV09-1…9 / P2 | Fixed camera, native overlay dropdown indices 1…9 in C4 order; restore base. | One frame per mode, terrain/owner/unit/resource colors, legend and added/removed draws. Do not substitute custom mod overlays for native indices. |
| SV10 / P2 | Select the applicable mod Antiquities overlay, if present; restore the previous overlay. | Global highlight clear versus named path styles, custom legend/nav and callback output. Absence is recorded. |
| SV11a/b / P2 | Same state, Grid off/on; restore. | Geometry, UV, line width/coverage and changed terrain bounds. No map-wide AA tolerance exemption. |
| SV12a/b / P2 | Same state, Yields off/on with a revealed plot; restore. | Yield anchors, text/icons/stacking, CP CameraView preload set, glyph rendering and map/HUD clipping. |
| SV13a/b / P2 | Trade display/recommendations off/on separately where controls exist; restore each. | Their actual strategic visibility and draw membership; not inferred from option name. |
| SV14a/b / P1 | Hover plain plot then strategic resource at same camera. Wait beyond recorded first/second tooltip thresholds without clicking. | Tooltip source/content, timer/reset, resource hit area and anchors; cursorless capture surface retains hover point in metadata. Never erase cursor pixels afterward. |
| SV15 / P1 | Select owned unit, enter explicit Move To mode through its existing UI button, hover a candidate destination, cancel with verified UI cancellation before any target click. | Core-driven path/range, one/two/three-turn and unreachable markers where naturally obtainable, turn labels and named highlight draws. No movement order. |
| SV16 / P2 | Enter available range-attack or city-range mode; hover a target and cancel without clicking it. | Fire/range/valid-target overlays, city strike anchor, attack preview and tooltip coexistence. No war dialog response or attack. |
| SV17 / P2 | Available route/embark/disembark/air preview modes, one at a time, hover then cancel. | Corresponding preview resource/state mapping; unsupported/absent modes are NOT RUN, not emulated. |
| SV18 / P2 | Naturally present military+civilian stack, garrison, embarked/air units or city overlap; use selection only. | Actual priority, offsets, colors, hit routing and ALL versus UNITS comparison. Each absent category stays an explicit coverage gap. |
| SV19 / P1 | Observe minimap, move camera by normal minimap click, no gameplay input. | Minimap image/camera rectangle, normalized-click interpretation, padding/handle update and trim transparency. |
| SV20 / P0 repeat | Independent primary reload through same authorized route and the same strategic-entry actions. | Repeat phase/state and base capture. Compare only after state identity; a single run is not repeatability. |

For SV15–17 prefer explicit interface modes and hover. A right-button-down
preview must not be followed by an order-producing release on the map. If a
safe cancellation path is not already verified, omit that variant and record
NOT RUN. Do not probe gameplay legality by issuing/refusing commands in the
reference capture. Queued-waypoint previews require an already queued order
in the input; do not create one for coverage.

## Required P0 GPU draw packet

SV01 is useful even if no other strategic frame fits A6's remaining time.
Preserve the complete `.rdc`, not just the final backbuffer PNG. Enumerate
all draws/dispatches/resolves/copies contributing to strategic map and HUD;
do not rely only on a software draw label. For each distinguishable layer
record the first/last contributing event and every draw at overlap probes.
For all selected draws export/record:

1. Event ordinal, bound render targets/depth target, resource IDs and
   dimensions/formats, sample count/quality, clear/load behavior, resolve and
   final backbuffer transfer. Distinguish map intermediate from swapchain.
2. Primitive topology, vertex/index count and ranges, instance count,
   vertex/index buffers and strides, input-layout semantics, transformed
   mesh positions and UVs. Keep raw bytes private; publish behavior/hashes.
3. VS/PS/GS and other active shader hashes, stage bindings and reflection;
   constant-buffer values for projection/pan/zoom, per-layer placement,
   opacity/color, texture size and time. Do not distribute shader source or
   infer a parameter's meaning from its label alone.
4. Every SRV: resource/view format, sRGB status, mip range/most-detailed mip,
   array slice, original and viewed dimensions; per-mip payload hashes and
   decoded-subresource hashes where available. Link to the DDS candidate
   only through exact format/dimensions/content evidence. Record swizzles,
   decompression and conversion if used; a decoded match is not a file hash.
5. Sampler filtering, anisotropy, address modes, LOD bias/min/max and border
   color; raster fill/cull/front winding, viewport and scissor; blend enable,
   color/alpha source/destination factors and operations, write masks,
   sample mask/alpha-to-coverage; depth/stencil functions, writes and refs.
6. Actual GPU draw order and blending at terrain/river, feature/relief,
   resource/improvement/unit/city, ownership/fog, selection/path and map/HUD
   intersections. CPU enqueue order is only the comparison hypothesis.
7. Minimap render target and camera rectangle draws, generated city labels,
   strategic strike/world anchors, yield/resource/flag containers and HUD
   composition. Establish whether a nominally hidden container emits draws.

Before comparing any candidate image, select native-frame landmarks and
freeze their coordinates/IDs in the case record: centers of at least three
terrain types, an odd/even neighboring row pair, river edge and junction,
feature on relief, resource icon interior/alpha edge, improvement, city
base/label, unit overlap, border, all available fog states, selection outline,
minimap trim/content and map behind a translucent HUD area. Add seam/preview
points in their cases. For each, obtain pixel history, contributing draw
list and source/destination values. Record missing landmarks, never replace
them with a guessed semantic label or an error-selected mask.

Retain both raw captured final image and replay output, GPU/driver/API and
capture-tool identities. Check whether replay changes pixels. A replay
discrepancy is a separate capture limitation, not a license to tune the
client toward replay artifacts. The P2 PNG reference remains independently
identified. Geometry and the region union are sealed before diff, with
M1/M2 tolerances unchanged as specified in `sv-contract.md`.

## Non-GPU evidence and stop conditions

Screenshots can show selection, visibility, text and UI effects; RenderDoc
can show render resources/state. Neither automatically reveals Lua provider
results, core grid identities, source/include order, hidden state or event
delivery. Use only an already approved observable trace surface for those
records. If none exists, leave the matching proposal blocked; do not patch,
inject a Lua tracer or read live-process memory under this request.

No runtime records from A6 were available at the final static-pass check;
`c6a-provenance.md` records the check time/path disposition. No rule here is
classified MEASURED. A6 can return a partial packet with exact case/draw
coverage, then a later analyst can promote only the observations it proves.
Do not reclassify absent captures, synthetic vectors or source comments as
measured native behavior.

The first handoff is usable for resolved providers, data joins, geometry and
bounded input integration. Full map conformance remains open on runtime
state/source selection, projection bridge/picking, layers/pipeline, unit/city
placement, minimap, previews/events and the command gaps. Status is PARTIAL
for native strategic-view compatibility, even with all delivery commits and
schema checks complete.
