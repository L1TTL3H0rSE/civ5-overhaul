# C6i — unresolved rendering and measurement proposals

**PARTIAL — ANALYST 14a; implementers receive `client/spec` only.** There are twelve UNKNOWN rule groups. These are proposals, not performed measurements or claims that native behavior passes. The [contract](c6i-contract.md) and [manifest](c6i-map-render.json) identify their established surroundings.

## Common owner-assisted protocol

A6/RenderDoc remains owner-assisted because Steam is elevated. This task neither launches the game/engine nor attaches to it. A later approved measurement should use the existing [S1 protocol](s1-measurement-protocol.md), preserve the original files and record the executable/save/DB/mod identities, actual effective graphics profile, map dimensions/wrap, viewer/team and debug state, physical viewport, camera matrices, zoom/rotation, frame/time and relevant UI toggles. Capture a stable frame and the resource/draw metadata needed for the named question. Keep original resources and captures in private analysis storage; publish only qualified facts, names, hashes and small analytical vectors.

Start with the captured owner request `TerrainUseAdvancedGPU=0`, not a conveniently different GPU path. Establish whether that request is the effective loaded setting. The current DB hash differs from the historical C6h cache, so record the loaded content identity before comparing art. Screenshots alone cannot settle hidden input constants, geometry or bindings; draw/resource agreement alone cannot settle final pixels.

Each proposal below includes at least three discriminating cases. They do not authorize a new save, gameplay mutation, profile change, installation repair or fixture replacement. If the required situation is absent from the owner's approved observation, record it as unavailable and ask the owner to supply an appropriate future capture through the established process.

## A6-C6I-SURFACE — composed terrain raster

**Rule:** C6-TERRAIN3D-08. **Area:** C6I-TERRAIN-COMPOSE. **Priority:** first S2 visual gate.

Established: all 300 descriptor identities and 1200 declared masks, the 299-entry compiled catalog, C6h raster basis, bounded CPU grid arithmetic and the bicubic kernel. The static composition pipeline and its bounded accumulators were located, but selection, random state, masks, priority, rotations and the loaded result are not independently qualified. One selection-preparation entry led to an opaque indirect boundary; analysis stopped there without following protection/CEG internals.

Cases: (1) adjacent flat plots with the same terrain; (2) a grass/plains/desert or equivalent mixed transition; (3) flat-to-hill-to-mountain and a feature/wonder boundary. Include the Rome-area C6h anchors where the approved capture permits, but do not invent their loaded Z.

Obtain the composed height/material resources, dimensions, sampling interpretation and cell/world correspondence for those cases. Match candidate source identities and distinguish geometry height blending from material dominance. A second static derivation may instead close a bounded subrule, but two views of the same decompilation do not qualify. Acceptance requires repeatable selected inputs and final samples, including at least one shared cell boundary and one map-edge case, plus independently checked arithmetic. A source H sample is not a loaded height.

## A6-C6I-MESH — owner fallback mesh and LOD

**Rule:** C6-TERRAIN3D-09. **Areas:** C6I-TERRAIN-TESS, C6I-TERRAIN-CPUGRID, C6I-TERRAIN-INDICES.

Established: CPU grid dimensions and clamped sample coordinates, two independently derived index emitters, bicubic gates, sixteen-control-point basis and hull properties. Still missing: the actual owner cell partition, admitted sample/index steps, terrain-detail relationship, seams and LOD policy.

Cases: (1) one ordinary interior cell in the owner's non-advanced profile; (2) a cell boundary and a clipped outer-map cell; (3) the same patch at three approved camera distances. Capture input topology, vertex/index counts, effective dimensions and steps, world transform, height source and draw choice. Check counts against both CPU rules and actual topology, including odd/even diagonals and a six-column traversal boundary. Acceptance requires repeatable coverage with no cracks and a measured quality/LOD transition. Do not assume a constant number of triangles per hex or silently enable bicubic.

## A6-C6I-COAST — shore geometry and authored levels

**Rule:** C6-TERRAIN3D-10. **Area:** C6I-COAST.

Established: thirteen CoastStyles and nine ordered character file identities, with raw HighBeach/LowBeach/Waterline values. Their world conversion and interpolation remain unknown.

Cases: (1) straight ordinary coast; (2) concave and convex coast corners; (3) mountain coast and a shallow/lake boundary. Capture terrain and water depth/position at the same shoreline, character/mask selection and the final transition footprint. Resolve whether authored levels are normalized source values, intermediate raster values or another domain before converting them to C6h world Z. Acceptance requires a consistent conversion and agreement across different coast styles, neighbor orientations and one cell seam.

## A6-C6I-MATERIAL — terrain blending and sampling

**Rule:** C6-MATERIAL3D-05. **Area:** C6I-MATERIAL-SHADERS.

Established: both 41-row material tables, projection labels, scale/dominance and diffuse/height/spec candidates. Shared loose and packed base rows differ; ambiguous graphics-package admission remains explicit.

Cases: (1) a flat uniform grass/plains/desert patch; (2) a mixed material boundary; (3) steep mountain and marsh surfaces. Capture actual texture identities, samplers, UV/position inputs, material lookup, blend weights, normal derivation and specular contribution. Trace the CPU parameter producer and independent shader consumer for any promoted binary formula. Acceptance distinguishes material-table choice from texture payload choice and establishes scale/projection, height-map use, transition rule, gamma/color-space and precision. No PBR substitution or generic normal map is authorized by the table name.

## A6-C6I-LIGHT — default map lighting

**Rule:** C6-MATERIAL3D-06. **Area:** C6I-MATERIAL-LIGHT.

Established: map sunlight/shadow-light and screen-map texture candidates and shader families. No qualified default world sun direction, sun color, ambient equation or full shadow model is supplied. Leader-scene lights are outside this default-map claim.

Cases: (1) an unoccluded flat patch; (2) two differently facing hill/mountain slopes; (3) a shadowed patch next to its lit counterpart. Record active lighting resources and constants, world/view transformation, shadow inputs and resulting pixels. Require the CPU default/setup path plus independent shader consumption or an owner-assisted capture that isolates the relevant terms. Acceptance includes direction convention, intensity/color units, ambient contribution and shadow application without fitting arbitrary light values to one screenshot.

## A6-C6I-ATMOSPHERE — distance fog

**Rule:** C6-MATERIAL3D-07. **Area:** C6I-DISTANCE-FOG.

Established: FogColor RGB bytes [146,182,243], FogRamp identity and the distance-fog consumer area. Near/far values, units, ramp coordinates and blend/color space remain open.

Cases: (1) near terrain; (2) the same material at medium range; (3) distant terrain/horizon with the camera matrices retained. Capture the active constants, depth domain and ramp sampler. Repeat with a different approved zoom to distinguish eye distance, clip depth and world height. Acceptance gives the actual distance equation and endpoints or documents a non-endpoint ramp model; normalized RGB bytes alone are not fog pixels.

## A6-C6I-WATER — ocean, coast and lake surface

**Rule:** C6-WATER3D-05. **Area:** C6I-WATER.

Established: water/river normal resources, depth-color texture and core lake semantics. Unknown: water plane, depth-color sampling, transparency, normal scale, UV speed, phase, reflection/refraction and quality choice.

Cases: (1) deep ocean; (2) shallow coast; (3) a core-qualified lake. Record surface geometry, depth/color and normal bindings, constants, blend state and three time-separated frames with stable camera. Compare time deltas to UV/normal changes; do not infer a lake merely from TERRAIN_COAST. Acceptance states coordinate/time units and the water-to-terrain depth relation for all three classes. An authored Waterline value is not proof of the water plane.

## A6-C6I-FOAM — shoreline waves

**Rule:** C6-WATER3D-06. **Areas:** C6I-COAST, C6I-WATER.

Established: coastline-wave asset and shader family. Unknown: strip construction, width, amplitude, phase, UVs, suppression and river-mouth joins.

Cases: (1) straight shore; (2) concave/convex junction; (3) lake edge or river mouth. Separate foam draw/resource identity from the underlying water and beach material. Capture geometry and several frames to identify time dependence. Acceptance covers the visible start/end of strips, joins, blending and suppression predicates, not just a matching foam texture.

## A6-C6I-RIVERROAD — rivers, routes and bridges

**Rule:** C6-RIVERROAD3D-06. **Area:** C6I-RIVERROAD.

Established: core/map-file river presence versus flow, version-2 observer presence names, eighteen road/rail model parts, six bridge parts and ten decal parent groups. Unknown: splines, widths, confluences, draping, native part choice and crossings.

Cases: (1) each river edge orientation plus a bend/confluence; (2) road and rail straight/turn/junction cases; (3) a river crossing and, when approved/available, a pillaged segment. Capture center/edge curves, vertex positions, textures/UVs, ground samples, bridge parts and per-plot route state. Current observation presence alone does not supply flow or unknown neighbors. Acceptance must distinguish geometric width from raw model bounds and explain junction orientation, era choice and terrain draping for each established subset.

## A6-C6I-FOW — normal-view knowledge rendering

**Rule:** C6-FOG3D-05. **Area:** C6I-FOW.

Established: core OFF/UNEXPLORED/NOVIS semantics, observer knowledge limits, eighteen authored fluid-fog parameters and separate cloud/distance-fog assets. Unknown: normal-view masks, hidden darkening, frontier width, particle units and cache transitions.

Cases: (1) visible/revealed-hidden boundary; (2) revealed/unrevealed boundary; (3) an owner-provided before/after revelation or visibility transition, including a cold-load hidden plot. Pair the qualified core/observer state with the actual frame and mask resources. Record renderer-cache population and which remembered art is retained without reading a hidden current value. Acceptance includes alpha/color equations and transition behavior; SV .6 darkening, a black unexplored mask and integer enum coincidence do not establish this result.

## A6-C6I-FEATURES — placement, variants and density

**Rule:** C6-FEATURE3D-10. **Areas:** C6I-FOREST-ART, C6I-FOREST-BATCH, C6I-RIVERROAD.

Established: complete per-feature/resource DB rows, exact-tag landmark candidates, declared FXSXML closure, specialized forest/jungle `_2` assets, batch arithmetic and high/low ice settings. Unknown: seeds, placement, density, culling, contour application and alt/heavy/state/layout selection.

Cases: (1) forest/jungle on flat and hill plots, including neighboring plots; (2) marsh/floodplain/oasis or a natural wonder; (3) a team-visible resource with alternate/heavy or improvement-state candidates. Record selected asset hashes, instance transforms, layout predicates and repeated stable frames. Compare separate draws/decals before declaring a billboard or a model path. Acceptance must explain selected variants and deterministic placement; a batch of 90, a model's mesh count or ART_DEF_RESOURCE_ALL does not specify density.

## A6-C6I-ARTCONTINENT — per-plot art identity

**Rule:** C6-FEATURE3D-11. **Area:** core/observation boundary, plus C6I-FOREST-ART.

Established: art continent is distinct from geographic landmass and can change in public core farm-appearance logic. Forest/jungle slots 0 and 4 both use Europe, with other slots mapped explicitly. The current viewer observation lacks this field.

Cases: (1) an ordinary owner plot; (2) neighboring plots across an art-style boundary; (3) a farm/resource plot whose core art value differs from a geographic assumption, if available in an approved observation. Obtain a qualified per-plot art value through a separately scoped provider/capture and compare actual material/model bindings. The provider must honor viewer knowledge and survive save/load identity changes. Acceptance is a documented value domain and consumer mapping, not map-name inference or a renderer reading an unrestricted core object.

## Closure criteria

An UNKNOWN is closed only for the stated profile and cases when its actual inputs, rule and observable result are independently supported. Add a rule with the appropriate provenance, at least three cases for that rule and at least ten for a new computational family. Preserve existing vectors byte-for-byte. Keep any remaining generalization UNKNOWN. Completing a catalog, passing synthetic arithmetic, finding a shader name or exporting a function twice does not settle an entire rendering area.
