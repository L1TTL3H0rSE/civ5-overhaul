# C6c — strategic terrain contract, second static pass

**Role: ANALYST under decision 14a. C6d is the IMPLEMENTER and receives
`client/spec` only.** This pass makes normal strategic terrain drawable at
an explicitly declared camera. It does not establish the restored P2 view,
complete hidden-map history, all map layers, or native pixel conformance.

Authority: `civ5-plan.md` mandate decisions 21, 22/14a, 27, 62, 63, 66 and
C6c launch decision 67; C6a §8ao, C6b §8ar and §9a/§9b. Launch branch
`codex/C6c`, base `011b658`. Existing C6a rules and all 225 vectors are
preserved. New rules refine bounded parts of their UNKNOWNs; the original
UNKNOWN rows are not silently promoted to PASS.

## What C6d can draw now

Use [C6-TERRAIN](contracts/C6-TERRAIN.md),
[C6-PIPELINE](contracts/C6-PIPELINE.md) and
[C6-CAMERA](contracts/C6-CAMERA.md). They add **28 rules: 21 bounded resolved
and 7 UNKNOWN**, with **210 new vectors in 21 computational groups**.
Each group has ten explicit input/expected cases. The complete SV set is
435 vectors; default 1079 and 3d 303 remain separate and unchanged.

Normal terrain uses a 222x256 six-vertex/four-triangle hex. Plot centers
retain C6a's 222x192 staggered lattice, including the H-y convention.
Terrain UV repeats continuously in artwork coordinates at one 256-unit
texture period. Grid-on reduces tile dimensions without changing the
lattice. Feature/wonder/relief primitives instead use 256x256 quads with
UV 0..1. Relief eligibility and the existing snow/tundra choices are now
joined to their primitive. No S1 mesh or perspective camera is involved.

The terrain shader's required semantic constants, orthographic clip
conversion, sampled RGB/opaque alpha, linear repeat sampler, alpha blending
and depth/raster defaults are specified. These remove C6b's specific
geometry/pipeline reason for drawing resources alone. Supplied-cell river
UVs and several procedural shader outputs are also bounded; their missing
topology/state producers remain capture requests.

## A declared camera is usable immediately

The reproducible declared profile is `C6c-declared-C6b-camera-v1`:

| Property | Declaration / evidence |
|---|---|
| Core map / phase | Real loaded 166x118 map, human-active T129; C6b evidence, not a new analyst run |
| Renderer viewport | 3834x2120 pixels; record actual viewport separately on another window |
| Pan / zoom | (14669,16448) artwork units / 1; center of (65,33) |
| Texture mode / overlay / grid | HD true / normal / off |
| Texture phase | phaseU=0, an explicit C6c test declaration |
| Declared diagnostic target | RGBA8 UNORM, one sample; record any implementation's different target |
| Required map knowledge | Currently visible plots with qualified terrain facts and same-profile asset joins |
| Other plots | Omitted with a reported coverage count until their player-safe terrain cache is qualified |

The target declaration is for a reviewable diagnostic image, not a claim
about the original render target. Native startup zoom bounds from C6-HEX-07
do not supply the restored zoom. If C6d uses a different viewport, retain
the explicit pan/zoom declaration and log it; do not relabel it native P2.

At this camera, C=(128+222*x+111*(y mod 2),128+192*(118-y));
terrain origin is C-(111,128). Project each contracted vertex through
screen=V/2+zoom*(art-pan). Bind the qualified Terrain DDS, repeat its UV,
apply the normal terrain pixel semantics and the contracted blend/depth
state. The first acceptance milestone is a nonzero, correctly positioned
terrain pass on eligible visible plots. A resource-only frame cannot pass
that milestone. This is sufficient to implement terrain without knowing
native GridToWorld numbers or inventing a native restored camera.

Do not use raw full-world terrain/features for revealed-hidden plots.
C6b reported 19588 total, 3004 revealed and 144 visible plots. This pass
does not promise all 144 lie in the declared viewport or all have a
qualified texture. Publish eligible/drawn/offscreen/missing-art/knowledge-
unavailable counts separately. Omitted hidden terrain means incomplete map
coverage, not successful native fog rendering.

## Asset and layer boundary

Use the existing `sv-assets.json` DDS candidates and the same-profile
qualification described in `c6b-open-questions.md` item 5. C6b's draw-ownership
ledger is prior implementation evidence, not an additional input required
from the C6d analyst handoff. The rechecked StrategicViewTextures package has 201 entries
and matches the C6a container hash. No new asset payload is distributed.
The cached C6a DB still has 274 strategic rows; C6b's CL3 profile has 380.
Keep each runtime numeric ID joined through its own Type/ArtDefineTag.
Neither this pass nor a matching texture basename selects a live VFS winner.

| Layer | Statically supplied now | Remaining native qualification |
|---|---|---|
| Terrain | Hex geometry, grid inset, UV, normal shader and pipeline | Actual view/target, active DB and mount winners, hidden knowledge |
| Hills/mountains | Quad, UV, wonder suppression, prior texture choices | Loaded list/profile and visibility history |
| Features/wonders | Quad, UV, sampled RGBA; ordinary category join | Native variant/wonder-list selection and any missing-art fallback |
| Rivers | 111x192 quad and supplied-cell 4x5 atlas UV on SV_Rivers | Edge-to-cell selection, anchors, joins, endpoints and wrap |
| Routes | Cached geometry plus color-only shader; no route ArtDefine DDS | Connected geometry, road/rail/pillage/bridge semantics |
| Borders | Edge/corner primitive families; generated team colors or palette | Ownership mask, joins, side, ordering and full vertex mapping |
| Fog/unexplored | Cache exclusion and bounded color-only branches | Cold-load history, numeric/event conversion, edge coverage and sequencing |
| Grid | Normal terrain inset | Gap color/composition and other overlay branches |

The MapEditor UI material and SV_RiverWidget asset are not evidence for a
fog texture. Native analyst labels on intermediate artifacts were treated
as search hints and checked against consumers/shader linkage. No such
label is a contract fact by itself.

## Evidence and acceptance

[c6c-source-profile.json](c6c-source-profile.json) pins the selected corpus,
DATA, executable and analysis-tool identities and address-free area IDs.
[c6c-provenance.md](c6c-provenance.md) records bounded analysis and gate
results. [c6c-unresolved.md](c6c-unresolved.md) is the minimal ordered A6
plan. [c6d-handoff.md](c6d-handoff.md) gives implementation order and gates.

Evidence order was corpus/DATA, then bounded Ghidra headless analysis and
offline shader disassembly, then measurement proposals. The game and every
engine remained unexecuted. All binary copies, shader bytecode/listings,
decompilations, analysis scripts and projects remain ignored private
artifacts. Public files contain prose, numerical contracts, hashes and
vectors only. No code or shader listing is part of this handoff.

Validation distinguishes four claims: schema/reference validity; analytical
formula consistency; future C6d implementation outcomes; future native A6
agreement. Passing the first two does not pass the latter two. GPU order,
color conversion, raster edge coverage and complete P2 pixels remain
**NOT VERIFIED**. Existing picking, event/selection, world-anchor, minimap
and overlay UNKNOWNs outside this terrain slice retain their C6a requests.
