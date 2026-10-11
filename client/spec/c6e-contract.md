# C6e strategic view — static contracts for the remaining layers and picking

**Role: ANALYST under decision 14a. C6f is the IMPLEMENTER and receives
`client/spec` only.** This pass supplies observable rules and analytical
vectors. It does not execute a renderer, game, core, native shader or A6.
Authority: mandate decisions 21, 22/14a, 27, 62, 67, 69; C6a §8ao,
C6c §8at, C6d §8au and the full §9a/§9b separation rules.

Worktree `civ5-c6e`, branch `codex/C6e`, launch/main base
`87acdb1992a490690f94dc0b052b7acbb9b204a4`. C6a–C6d rules and all existing
vectors remain intact. Headed C6e addenda point to narrower new resolutions;
an old UNKNOWN row is not silently rewritten into PASS.

## What becomes drawable

Every entry below requires the same-profile inputs and knowledge boundary
of its family. "Resolved" describes a static rule, not native pixel acceptance.

| Scope | Resolved contract | Remaining stop |
|---|---|---|
| 1. Units | Exact strategic-tag DATA join; five backdrops/highlights; stationary two-slot placement, tint, extra-stack marker, health and supplied-state composition; separate EUI flags | Culture/era/embark art producer, exact fallback trigger, full stack/selected/garrison/air priority and event history: UNITS-09/10 |
| 2. Cities | Fixed 256-square strategic base; supplied-metric native label rectangle/hit box and health; EUI banner/strike/capital policy | Restored native/EUI switch, font metrics, additional external markers and hidden city memory: CITIES-06, FOG-08 |
| 3. Rivers | Core W/NW/NE edges to doubled-row junctions, complete 4x5 atlas table including water endpoints, anchors, enumeration and immediate X wrapping | Missing knowledge at a dependency stops that junction; GPU cropping/filtering/edge confirmation: RIVERS-06 |
| 4. Routes | Qualified geometry-list consumer and road/rail/pillage color precedence; remembered route availability | No qualified mesh generator, widths, joins, mixed topology or bridges: ROUTES-04. Native routes stay omitted without a qualified mesh provider |
| 5. Borders | Six owner-difference bits, strips and corner predicates/geometry, major/minor owner palette and shader formula | Unknown neighbor owner blocks a mask; palette SRV, actual overlaps/coverage and hidden cache restoration: BORDERS-06 |
| 6. Fog/unexplored | Full hex masks, opaque unexplored and .6-alpha hidden occlusion; three distinct enum domains; source-backed cold-load memory limit | Native cache/core/Lua conversion and hidden city content: FOG-08. No historical hidden terrain/feature provider is supplied |
| 7. Grid gaps | Existing terrain inset; uninset river/border/fog geometry; destination-dependent gap composition | Actual clear attachment/value, sample ownership and resolve: GRID-03 |
| 8. Picking | Renderer-local screen → six candidates → float32 nearest center, strict first tie, post-selection X wrapping and off-map rejection | Actual window-message rounding, restored camera and input dispatch qualification: PICK-06 plus inherited camera requests |
| 9. C6f | Ordered implementation and stop boundaries in [c6f-handoff.md](c6f-handoff.md) | Implementer verifies its own behavior; A6 verifies native correspondence |

The new families are [UNITS](contracts/C6-UNITS.md),
[CITIES](contracts/C6-CITIES.md), [RIVERS](contracts/C6-RIVERS.md),
[ROUTES](contracts/C6-ROUTES.md), [BORDERS](contracts/C6-BORDERS.md),
[FOG](contracts/C6-FOG.md), [GRID](contracts/C6-GRID.md) and
[PICK](contracts/C6-PICK.md). They contain **49 rule rows: 29 BINARY,
10 CORPUS, 1 DATA and 9 UNKNOWN**. Each UNKNOWN names a concrete request in
[c6e-unresolved.md](c6e-unresolved.md); no passing vector references UNKNOWN.

## Inputs, camera and knowledge

Use C6-HEX artwork centers, C6-TERRAIN's repeated-image translation and
C6-CAMERA's explicit camera notation. C6d's diagnostic state was renderer
viewport 3834x2120, pan (14669,16448), zoom 1, phaseU 0, HD, normal overlay,
grid off, RGBA8 UNORM and one sample. C6e does not certify that state as the
owner's restored native state. The actual renderer viewport includes its
real window origin and dimensions; a HUD rectangle is not a replacement.

The copied cached DB has 274 ArtDefine_StrategicView rows, including 164
Unit rows. C6d's CL3 database has 380, including 232 Unit rows. Their hashes
and selected joins are in [c6e-source-profile.json](c6e-source-profile.json)
and [c6e-data-observations.json](c6e-data-observations.json). Never index one
profile by another profile's runtime IDs. An exact art tag, database match
and candidate DDS hash do not alone prove a live VFS winner. The 201-entry
base strategic package was copied before parsing and all DDS identities
rechecked against the inherited manifest.

For hidden plots, the inspected VP source is more specific than an absent
CL3 snapshot field: it stores and serializes per-team remembered owner,
improvement and route, but **no per-team remembered terrain or feature**.
Raw terrain/feature/river getters expose current fields. Pillage is also a
current field. The three remembered getters must use the active team and
debug=false. Terrain-only revelation may leave them unset; shared revelation
checks each remembered fact against current state before copying it.

The inherited CL3/CL4 reporting establishes remembered getter access;
it does not establish native engine render-cache history. C6e inspected
the copied source interfaces and existing REPORT/evidence, and did not run
either core. Availability of a remembered owner/route can qualify that
fact independently of terrain. A border also needs all its owner neighbors;
a river junction needs all relevant edge/water facts; a route still needs
a qualified mesh. Unknown, out-of-map and known unowned/absent are distinct.

Cold-load C6f can draw an unexplored mask from revelation and can darken a
declared unavailable-background diagnostic on revealed-hidden plots.
It cannot call that background remembered terrain, show current hidden
units/city population, or gain knowledge by turning fog display off.
Retaining newly observed facts later would be a separately declared client
history; it would not manufacture the missing pre-load history.

## Layers, UI and clicks

Use inherited C6-LAYERS order and the bounded CPU stage relations recorded
in the new rules. Owner borders precede occlusion; unit sprites and native
city labels follow it. The final GPU order, target/sampler formats, sample
coverage and resolve remain A6 facts. In particular, border corners can
extend beyond the ordinary hex and must not be clipped by an invented
per-plot scissor.

Native unit sprites and native city base/labels are separate from EUI
WorldAnchor unit flags, city banners and strike buttons. C6f must not add
a second banner to disguise an unavailable native label provider. Native
label font metrics in vectors are supplied synthetic inputs. Native base
city art does not change with population/capital in the inspected consumer;
capital/original-capital markers belong to the qualified EUI banner path.

Picking is independent of terrain alpha, grid gaps and fog. A geometric
plot hit does not expose contents, select an arbitrary stacked unit or make
a command legal. C5 input ownership and legality gates still apply. Retain
both geometric hit and final input owner in diagnostics so a HUD interception
cannot be mistaken for a wrong hex formula. Restored camera, WorldAnchor
calibration and command-provider work remain their original task boundaries.

## C6d omissions and acceptance accounting

Inherited `stand/evidence/c6d-strategic-terrain.json` and REPORT's C6d section
record a 166x118 map: 19,588 plots, 144 visible, 3,004 revealed, 2,860
revealed-hidden and 16,584 unexplored. The declared visible view drew 73
terrain, 9 feature, 20 relief and 12 resource instances. It identified
20 river plots / 27 river edges and 40 route plots; units 12 and cities 4
were observed, while river, route, border, fog, unit and city draws were zero.
These are inherited implementation observations, not a C6e execution.

C6f must separately report eligible, drawn, offscreen, unavailable-provider,
unknown-neighbor and unsupported-topology counts. River sprites count
junctions, not edges. Unit sprites count qualified representatives, not all
units. Fog masks do not count as restored hidden terrain. A zero-draw layer
with unmet inputs is an omission, never a conformance PASS.

## Vectors and verification

There are **633 new vectors in 42 groups**: 26 computational groups with
at least ten each and 16 provider groups with at least three each. The
[coverage ledger](c6e-vector-coverage.json) maps groups to rules. All 435
old SV vectors remain byte-for-byte unchanged, giving **1,068 SV vectors
in 18 families**. Default 1,079 and 3d 303 remain unchanged.

`contract_vectors.py --suite sv` and `--self-test` pass (34 rejection
cases). Default and 3d suites and self-tests pass as well. Those commands
validate schema, rule references and candidate identities, not formula
execution in C6f or native behavior. Private analytical checks verified
group minima, all 128 river atlas inputs, all 64 border masks and 1,296
ordinary picking samples against a wider independent geometric oracle.
Picking vectors additionally cover exact two/three-center ties, both sides,
negative/exact-period seams and rejected map-edge candidates.

The implementer must run these vectors against its own computations, report
each unimplemented group as NOT RUN and preserve tolerances/float32 order
where specified. Analytical consistency, implementation execution,
repeatability, native conformance and coverage are separate results.
See [c6e-provenance.md](c6e-provenance.md) for evidence areas, source hashes,
gates, checks and exclusions. A6 remains blocked until the owner restarts
Steam without administrator elevation; no launch was attempted here.
