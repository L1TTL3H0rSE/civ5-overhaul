# C6i — handoff to S2

**PARTIAL — ANALYST under 14a. Implementers receive `client/spec` only.** S1d chooses the stack. This contract works for either C++/D3D11 or Bevy and targets the original Civ5 map appearance, 1:1. Enhanced graphics under decision 93 remain a deferred proposal.

S2 can begin the world, knowledge, asset and bounded mesh work immediately after S1d. C6i does **not** supply the loaded owner's terrain height raster, final material shader or a native image acceptance. Those remain explicit gates. All six requested areas have established subsets; none is fully settled.

## Read and pin

Read [the contract](c6i-contract.md), [machine-readable entry](c6i-map-render.json), [unresolved ledger](c6i-unresolved.md) and [provenance](c6i-provenance.md). Continue to use [C6h](../c6h-contract.md), [its world basis](../c6h-world-basis.json), [S1 scene](s1-scene.md), [S1 measurement protocol](s1-measurement-protocol.md), [C4j VFS rules](../c4j-vfs-rules.md) and the existing C6 logical visibility/river contracts.

The manifest pins the executable, T128 save, effective DB snapshot, nine installed mod descriptors and source identities. The current DB differs from C6h's historical cache. A matching filename or map name cannot bridge that difference. The nine descriptors are an inventory; they do not activate mods or override the current client selection, including C4t's IGE exclusion. No C6i art request has an IGE winner.

All repository catalogs are metadata. The consumer reads asset bytes from the owner's qualified installation and applies the existing VFS policy. Preserve candidate ambiguity, missing declarations and the distinction between identical payloads and a known physical package winner. Do not copy assets into git or change an installed file to match a catalog.

The 20 October correction closes S2b Q4's three loose-game `.ftsxml` gaps in the existing catalogs. Unchanged S2b
now resolves their declared references, reducing G03's unresolved requests from 23 to 20. C4j loader admission
remains conditional; this does not establish effect playback or close the 18 top-level model gaps. See
[the correction's provenance](c6i-provenance.md#20-october-s2b-loose-trigger-correction).
The same correction retains both loose and packed candidates for the already-resolved Trading Post trigger;
identical payloads do not establish the original's physical file choice.

The following eighteen-model supplement closes the remaining G03 top-level requests for farms, hill mines and
sugar plantations through the existing request/dependency schemas. Full unchanged S2b now reports two remaining
G03 gaps (whale breach trigger and pillaged olive texture) and 23/36 A07 rows closed. The 631 landmark rows/IDs
and DB profile remain unchanged; row selection and rendering are still unqualified.

**Offline integration accepted, 21 October:** the implementation owner updated the two historical absence
expectations in `client/s2/test_s2b.py`; combined main `791f2fd` passed all 20 S2 consumer tests without skips
using the qualified staged DB, plus all 67 required integration commands. Existing skips and the expected
failure in the wider checks are recorded in the acceptance receipt. No product algorithm changed.
G03's visible-only result resolves Farm1 while retaining the whale-negative and hidden-plot checks. A07 retains
36 rows: 23 closed and 13 unclosed, with `ART_DEF_RESOURCE_NONE`/`ART_DEF_RESOURCE_SUGAR` in the closed set.
Farm1 is `closed` with `installed_exact: []` (that diagnostic is only populated for an unclosed row).
Negative declarations and ID mismatch checks remain intact. Native row selection, art binding, effect playback
and visual acceptance remain open.
See [the source and consumer boundaries](c6i-provenance.md#20-october-the-eighteen-model-closures-requested-by-s2b).

**Next G03 dependency, 21 October:** the thirteen remaining A07 rows have installed logical-name candidates but do not occur in the accepted T128 S2a/G03 model requests or visible types. They are an audit remainder, not the next visible-world omission. Of G03's two unresolved declarations, Whale Breach belongs to candidates for visible, unpillaged fishing-boats plots (66,16) and (70,36); the olive gap belongs to Pillaged candidates while the observed olive plantation is unpillaged. The frozen installed inventory has no matching logical basename for `FX_Triggers_Resource_Whale_Breach.ftsxml`; case-insensitive basename matching with the extension preserved is not a runtime winner or permission to use a similarly named trigger. The next bounded observation must first establish the selected whale model/Era/part in the same qualified original session, then its exact trigger request and missing-resource consequence. An authored declaration alone does not prove that the resource is required or that rendering fails. No new catalog supplement, input replacement, native run or visual acceptance follows from this triage.

**Art-continent provider boundary, 21 October (S2a Q1 / A6-C6I-ARTCONTINENT):** the SDK already exposes the per-plot continent value through its native plot interface and Lua `GetContinentArtType`. It is mutable plot state; the landmass's separate continent member or an earlier generation cannot substitute for it. Current viewer observation v2 omits it from visible `current`; the live strategic snapshot also omits it. The accepted T128 S2 knowledge output consequently has `art_continent: null` on all 204 visible plots. This is an existing-provider integration gap, not a need for a new native export or an inference from EuroGiant's name.

The next CL/client change should supply that existing getter through a qualified visible-plot observation and preserve it through S2 knowledge to its art-continent request. Keep the accepted v2 fixture and its identity intact; make any extension and newly measured generation explicit, with legacy input retaining UNKNOWN. Hidden `current` remains null, and omitted plots still need complete/viewer-qualified context. A missing/null plot is not continent zero: zero is a supported catalog identifier, while the source's null-receiver fallback does not establish a value. Catalog IDs 0–4 are not proof of the getter's complete numerical range. The current returned-decision snapshot allowlist does not admit this getter; that state needs explicit qualification or its existing refusal, rather than a new unrestricted read.

Acceptance must compare the same-session visible getter values with the emitted observation, S2 per-plot value and request, preserve hidden/legacy/missing cases, and exercise the relevant decision gate without repinning old evidence. This unblocks a real input for terrain/material and vegetation candidates; it does not select the effective TerrainDef table, native layout row or shader binding. Implementation, the new live sample and visual acceptance remain open.

**S2b Q3 — Gibraltar:** retain both TerrainDef tables. The Shared loose table is the
conditional winner for the ordinary C4j request; actual renderer admission remains
UNKNOWN. S2a `materials()` retains both tables, and S2b G02 correctly reports the missing
`Generic_Gibraltar_H.dds` with `skip-with-reason`, preserving the packed row as a diagnostic
alternative. At continent 0 / material 54, Shared requests that missing key with scale
0.1; the packed table requests `Euro_Mountain_Base_H.dds` with scale 0.2. Neither is an
alias or an authorized fallback for the other. A fresh bounded read matched all 41 rows
of each known source to the accepted catalog and reproduced the existing consumer output.

C6j/C6m admission of the compiled TerrainPiecesLibrary concerns geometry-piece channels;
it does not select TerrainDef or supply its missing material texture. The next necessary
observation is the table source/payload actually reaching the native material reader,
its registered row 0/54, and the resulting height-resource load. That would unblock
table-specific material binding; native table choice, missing-resource behavior and
visual effect remain unmeasured. No catalog or consumer algorithm change is required.

## Build order

1. **World and map identity.** Apply C6h's native Z-up basis, global odd-row parity, map dimensions and wrapping. Keep renderer axis conversion at a single boundary, including normals, culling and picking. The T128 profile is 166×118, neither axis wraps. Check the seven inherited named anchors and keep their loaded ground Z unavailable. Camera/viewport qualification follows C6h and the S1 protocol.

2. **Player knowledge before art.** Consume the CL4/CL5 qualified viewer observation. A complete successful unrestricted projection can distinguish omitted/unrevealed, present hidden, and visible plots. An incomplete projection cannot. Hidden `current` is null; remembered owner/improvement/route is not a remembered terrain/feature/resource snapshot. Never fill that gap from a full-world audit or an unrestricted core getter. Store any later acquired history with viewer, map/save identity and observation generation; a cold load still needs a qualified history provider.

3. **Symbolic tables and candidate assets.** Resolve terrain, feature and resource IDs through the actual DB identity, retaining symbolic types. Use the per-type tables, piece catalog, two material tables and exact-tag landmark joins. Request the per-plot art continent explicitly. It is absent from the audited observation interface; `EuroGiant` does not mean Europe art. Close each selected candidate FXSXML through the asset-request catalogs. A candidate set is useful for loading diagnostics and budgets, but is not a list of every object to draw.

4. **Surface provider and mesh.** Make the loaded raster, dimensions, sample basis, effective rendering mode and cell partition explicit inputs. A missing raster is UNKNOWN; neither a terrain-name constant nor S1 relief supplies it. The bounded CPU grid dimensions, clamped sample coordinates and alternating-diagonal index generation are ready to implement from C6-TERRAIN3D-11/12. Keep sample step and index step explicit. The bicubic basis and hull-stage properties are also established for their qualified path. The owner's captured advanced-GPU setting is zero, so bicubic alone is insufficient. Resolve A6-C6I-SURFACE and A6-C6I-MESH before claiming that the displayed mesh is the owner's native landscape.

5. **Terrain materials and coasts.** Preserve table identity, art continent, material ID, diffuse/height/spec inputs, scale, projection and dominance. Do not rename the height input to a normal map or reinterpret its scale as a proven world-UV transform. Implement the final blend, normal generation, lighting and atmosphere only against their resolved contracts. Treat the thirteen CoastStyles and nine ordered character files as authored inputs pending the coast/world conversion. Surface seams, shadows, gamma and material transitions belong in native acceptance.

6. **Water.** Keep a separate water layer and core-qualified lake status. Terrain coast/ocean materials do not establish the water plane. Resolve actual resource bindings, depth/color sampling, animation and foam before native acceptance. Preserve river-water and shore-wave dependencies separately from the terrain piece mask.

7. **Rivers, roads and railroads.** Consume river presence in `current.river_edges.east/southeast/southwest`, which wrap IsWOfRiver/IsNWOfRiver/IsNEOfRiver. The projection does not supply flow. Require coverage and boolean values; null is not false. Road/rail model parts, bridge parts and decal parent groups are cataloged, while native curves, widths, joins, draping and crossings remain gated. Do not transplant SV atlas geometry into the normal view.

8. **Normal-view FOW, features and resources.** Wire core knowledge states first, retaining their enum domain. Resolve normal-view cloud masks, hidden darkening and transitions separately from distance fog. Forest/jungle art slots select the `_2` models and overlays; batches of 90 describe an internal capacity, not trees per plot. Use ice profiles as ice settings, preserve resource visibility from the team-qualified core value, and keep UI resource icons separate from resource models. Placement, density, variants and loaded snapshots need the listed measurements.

9. **Native comparison.** Use the owner-assisted proposals in the unresolved ledger and the existing measurement protocol. Compare the exact owner profile first. Any optional alternative quality profile must be separately named and cannot replace it. Record geometry/resource agreement separately from pixel differences and from schema/arithmetic vector results. None of those measurements was performed in C6i.

## What S1 and SV already contribute

| Existing work | Safe reuse | Boundary |
|---|---|---|
| S1a contracts | DDS/FPK/GR2 data interpretation within the documented format slice, mesh/material ownership, explicit absent/error states | No new original asset bytes or private analysis are required |
| S1b/S1c spikes | The selected stack's asset-loading, upload, indexed-draw, camera and instrumentation plumbing, to the extent already validated by S1 | Do not transfer the spike's visual defaults as native map facts |
| S1 synthetic terrain | A separately labeled engineering smoke scene | Radius-one Y-up geometry, fixed subdivision count, artificial relief and constant lighting are not S2 acceptance data |
| S1 forest sample | Generic model decoding and draw plumbing | The normal map's specialized forest/jungle path uses the qualified `_2` families; old `forest_europe.gr2` is not its asset selection |
| C6h | Native world/camera/pick basis and qualified owner XY anchors | Loaded heights and final owner matrices remain subject to C6h's own UNKNOWNs |
| C6 strategic view | Logical player knowledge, symbolic plot state, river presence/flow semantics when supplied, route ownership and invalidation discipline | Its 222×192/256 geometry, river atlas, black mask and .6 darkening are not normal-view rendering |

## Consumer boundary and missing providers

These are conceptual requirements, not new CL10 wire fields or an instruction to edit the host in this task.

| Required information | Currently available | Missing qualification |
|---|---|---|
| Map identity, dimensions, wrap and native XY | C6h owner profile | Actual loaded rendering state and camera capture |
| Visible terrain, feature, team-qualified resource, route pillage, river presence | Qualified version-2 observation fields | Per-getter coverage and observer restrictions must remain attached |
| Hidden plot art | Only limited remembered fields | Cold-load terrain/feature/resource history and native cache policy |
| Art continent | Core has a distinct mutable value | No audited viewer observation field exposes it |
| Loaded terrain surface | Source pieces and C6h sampling basis | Selected pieces, transforms, composition and final raster |
| Cell mesh | Bounded CPU and bicubic arithmetic | Admitted cell dimensions/steps, LOD and seams for this owner |
| River flow and lake status | Core concepts and map-file semantics | Not present in the audited current observation projection |
| Models per plot | Hashed candidates and declared dependencies | Native variant, layout, random seed, density and draping |

S2 should report which of these inputs is unavailable in its engineering diagnostics. Placeholder art or a synthetic scene must not produce a 1:1 acceptance result. Coordinate any future provider extension with its engine owner; C6i has not changed CL10, host implementation, pins or fixtures.

## Validation handoff

Run `python client/tools/contract_vectors.py --suite c6i` and the same command with `--self-test`. The suite has **185 vectors in six families**, covering every established rule with at least three cases and every family with at least ten. **58 cases recompute bounded arithmetic**; the rest validate schema, provenance and catalog references. UNKNOWN groups deliberately have no passing behavior vectors. The twelve unresolved groups each have at least three proposed discriminating cases in the ledger.

All thirteen existing/new suites and their self-tests passed, and all 150 inherited vector files remain byte-identical. A consumer still needs its own implementation checks and owner-assisted native comparison. No game, engine, GPU scene, RenderDoc session or original-client pixels were run here.
