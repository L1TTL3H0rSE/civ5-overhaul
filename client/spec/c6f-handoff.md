# C6f handoff — implement qualified strategic layers and plot clicks

**C6e is the ANALYST under decision 14a. C6f is the IMPLEMENTER and receives
`client/spec` only.** The handoff contains observable rules, immutable
source/asset identities and analytical vectors. Private projects, native
addresses, decompilations and shader listings are not implementation inputs.
Use independently written client code and the already authorized DATA/VFS
and core providers. Do not run the original client to fill a contract gap.

Start from [c6e-contract.md](c6e-contract.md), the eight linked families,
[c6e-vector-coverage.json](c6e-vector-coverage.json),
[c6e-source-profile.json](c6e-source-profile.json), and C6d's handoff/open
questions. Preserve the older C6 rules and 435 SV vectors. The complete SV
schema suite now has 1,068 vectors; default 1,079 and 3d 303 are unchanged.
Native A6 remains blocked on the owner restarting Steam without admin.

## Implementation order and stop boundaries

| Step | Implement and verify | Stop boundary |
|---|---|---|
| 1. Preserve the inherited result | Record the actual revision, database/art profile, renderer viewport, explicit camera, layer toggles and C6d omission counts. Run existing relevant acceptance before changes. Keep R12 core and C4d HUD integration under their own contracts. | No repinning, invented native camera, fixture repair, or silent adoption of concurrent changes. C6e did not certify a new CL4/HUD build. |
| 2. Separate knowledge from draw data | For each dependency retain source, active team, revealed/visible state and whether its value is unavailable. Use remembered owner/improvement/route with debug=false. Resolve all DB joins in the active profile. Distinguish absent/out-of-map from unavailable. | No raw hidden terrain/feature/river/pillage/unit/city substitution. Unknown river/border dependencies stop that primitive; fog-off is not knowledge. |
| 3. Make geometric plot clicks work | Implement C6-PICK against the actual renderer-local viewport and rendering camera. Match binary32 operation order, six candidates, strict tie, wrap and bounds. Return a plot only on acceptance. Feed an accepted hit into the existing C5 ownership/legality/command path. | No generic axial rounding, rectangle picking, early rejection of individual off-map candidates, nearest-visible-plot clamping or arbitrary stacked-unit selection. Unknown input ownership prevents action dispatch, not reporting the geometric hit. |
| 4. Add declared fog masks and grid composition | Draw full uninset unexplored hexes and hidden darkening with the contracted blend equation. Preserve terrain grid inset. If hidden terrain is unavailable, use and count a declared diagnostic background separately. | Cache/core/Lua integer conversion and native clear/target/sample state remain UNKNOWN. Do not call a darkened diagnostic background remembered terrain or native fog equivalence. |
| 5. Draw qualified rivers | Derive junction dependencies, edges and water state; apply parity table, anchors and enumeration; use existing river DDS/atlas sampling and repeated-image translation. Count junctions, not raw edges. | An unavailable endpoint/water fact stops that junction. Preserve supplied cache bounds. No guessed straight segments or claim that 27 C6d edges imply 27 sprites. |
| 6. Add owner palette and borders | Resolve the actual PlayerColor provider and same-profile Colors; swap A/B for minors; quantize the palette. Compute owner masks, strips and six supplemental corner predicates. Keep geometry uninset and permit corners outside a hex. | Missing runtime color or required neighbor owner stops the affected draw. Do not infer color from Civilization.DefaultPlayerColor alone, compare teams instead of owners, or clip extended corners. Native palette sampling/coverage remains A6. |
| 7. Draw city base, then qualify labels | Draw the fixed base for a qualified visible city. Implement label/health layout with supplied text metrics separately from its font provider. Coordinate EUI banner/strike visibility through the existing UI contract. | Do not use population/capital to resize the base, bake EUI markers into its DDS, duplicate banners, or substitute current hidden city data. Native font and restored native/EUI switch remain UNKNOWN. |
| 8. Draw bounded unit descriptors | Resolve an explicit art tag and qualified texture index; implement five backdrops, slot placement, supplied highlight/dim/stack state, tint and health. Begin with visible stationary descriptors whose representative/art/state inputs are qualified. | Do not sort an unordered snapshot to imitate native stack priority, invent culture/era suffixes, infer native selection/pulse history, or promote an air/garrison/embark approximation. UNITS-09/10 remain provider gates even when all drawing formulas pass. |
| 9. Retain route refusal and report | Implement/test supplied route color and geometry-list consumption only if useful to the existing path. Keep missing road/rail mesh generation visible in coverage reporting; send the exact unresolved cases to A6. | No six-neighbor road polyline, generic bridge or guessed join geometry labelled native. Routes remain omitted without an independently qualified mesh provider. |

Steps 5–8 reuse the established map camera and palette; they do not require
adding a new rendering framework. A supplied descriptor is a contract input,
not permission to fabricate the native provider that produced it. A clearly
labelled implementation diagnostic may exercise synthetic values; it must
not be counted as the real-core layer result.

## Acceptance for the implementation

1. Run `python client/tools/contract_vectors.py --suite sv` and its
   `--self-test`. They validate schema and references only. Execute every
   implemented computational/provider group against C6f's own functions;
   report all others as NOT RUN with their rule/request IDs. Preserve the
   0.00001 position / 0.000001 color or UV tolerances where stated and exact
   integer/boolean outcomes; picking's float32 tie order is exact.
2. Exercise the 64 border masks, river endpoint/parity/seam cases, palette
   major/minor behavior, health thresholds, empty/single/two unit slots and
   every implemented provider refusal. Do not turn unsupported input into a
   default plausible sprite. The group minima are in the coverage ledger.
3. Picking must retain exact midpoint and three-center ties, nearby points,
   both copies of the X seam, negative/exact-period pan and top/bottom
   rejection. Test real window origin/resize and HUD interception separately
   from the formula. If zoom/pan changes, use the same frame's camera for
   drawing and hit testing. A valid hit in a grid gap remains valid.
4. Use the actual authorized core snapshot and active team for a real layer
   pass. Record selected DB rows, asset hashes and knowledge sources; keep
   C6d's declared camera if used as the comparison stimulus. Verify the real
   user viewport before optional controlled capture dimensions. No result
   at an overridden viewport proves normal-window usability.
5. Check a cold-load revealed-hidden frontier with fog display on/off:
   remembered owner/route may remain available, while unremembered terrain,
   feature and pillage stay unavailable. An unexplored mask can be drawn
   without disclosing contents. City/units require their qualified provider.
6. Report execution, repeatability, contract outcomes, native conformance and
   coverage separately. Preserve the original suite totals and omissions;
   no new vector pass establishes an A6 pixel match. Restore temporary
   viewport overrides and leave no monitoring process running.

The inherited C6d visible-view stimulus has 20 river plots / 27 edges,
40 route plots, 12 units and 4 cities with zero draws in those layers.
New counts need not equal these: offscreen instances, junction duplication,
unknown neighbors, unavailable representatives and camera changes all need
separate accounting. Report at least eligible, drawn, offscreen, unknown
knowledge/provider and unsupported topology per layer. Do not combine fog
mask count with successfully restored hidden terrain count.

## Questions to return to the analyst/A6

For a rule disagreement, provide the vector ID, exact inputs, expected and
actual output, selected profile, client revision and minimal reproduction.
First distinguish a violated resolved rule from an unqualified provider.
For UNKNOWN, use the matching minimal request in
[c6e-unresolved.md](c6e-unresolved.md); do not replace it with a heuristic.

Carry forward inherited A6-C6C-BASE/CAMERA (restored view, target and phase),
feature/wonder list/variant selection, WorldAnchor calibration, minimap,
second view-event flag and path requests. C6e neither widens C6f into those
tasks nor closes them by adding drawable rivers, borders, masks or clicks.
The implementer's final report must state which of the nine steps ran,
which stopped, and why; native conformance remains NOT VERIFIED until A6.
