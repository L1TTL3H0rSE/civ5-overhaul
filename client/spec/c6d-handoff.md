# C6d handoff — draw normal strategic terrain at a declared camera

**C6c is the ANALYST under decision 14a. C6d is the IMPLEMENTER and receives
`client/spec` only.** Start with [c6c-contract.md](c6c-contract.md), the three
new C6-TERRAIN/CAMERA/PIPELINE families, their vectors and the headed C6c
addenda in C6-HEX/ART/LAYERS. All original C6a rules and 225 vectors remain
valid within their stated scope. C6c supplies 210 additional analytical
vectors; none records native execution or implementation acceptance.

## Immediate milestone

Draw a **nonzero normal terrain pass** on currently visible, qualified plots
at `C6c-declared-C6b-camera-v1`. This removes the geometry/pipeline blocker
that left C6b drawing resources alone. The milestone is bounded terrain
implementation, not restored-view or complete-map conformance.

Use C6b's real human-active T129 core and its own Type/ArtDefineTag mapping.
Do not derive terrain from a stand-in world or index C6a's cached DB with
CL3 numeric IDs. The inherited map is 166x118; C6b reported 19,588 plots,
3,004 revealed and 144 visible. These are prior observations, not a promise
about another load or how many visible plots intersect the viewport.

The declared profile fixes pan=(14669,16448), zoom=1, viewport=3834x2120,
HD=true, phaseU=0, normal overlay and grid off. It centers plot (65,33).
Declare RGBA8 UNORM/one sample for this diagnostic, or record the actual
implementation target explicitly. If the real window has another viewport,
use and report it; never silently stretch the native reference or call the
result the restored P2 camera.

## Implementation order

1. **Qualify data and assets.** For a currently visible plot, join its real
   runtime terrain through the same-profile Type and ArtDefineTag to a
   qualified Terrain DDS candidate. Use existing VFS/FPK/DDS/mip support and
   `sv-assets.json`; keep C6b's profile distinction in `c6b-open-questions.md`
   item 5. Report missing or ambiguous art, rather than guessing a texture.
   C6-TERRAIN-05's cache-index limit describes the native consumer, not
   permission to invent a core-to-cache ABI or hidden terrain facts.
2. **Add the hex primitive.** C6-TERRAIN-01/02 gives six ordered normalized
   vertices, four triangles, 222x256 size and center-minus-(111,128) origin.
   Centers use global row parity and H-y from C6-HEX-02; cropped rendering
   must retain those coordinates. Repeated X images translate by 222*W and
   keep canonical plot identity. Preserve all triangles with culling off.
3. **Apply the declared camera and continuous UV.** Screen=V/2+z*(art-pan).
   Terrain UV=art/256 plus (phaseU,0), including wrap-copy translation.
   The texture is repeated over the map, not stretched separately into
   every hex. C6-PIPELINE-01 gives equivalent clip semantics; do not apply
   an extra HUD/font orthographic matrix. Native world coordinates are not
   required for this declared artwork-to-screen path.
4. **Use the contracted normal pass.** Sample RGB with alpha 1; use linear
   repeat sampling, the existing HD mip rule and C6-PIPELINE blend/depth/
   raster defaults. Ordinary DDS alpha does not shape terrain; triangles
   do. A transparent feature uses its own ordinary RGBA quad branch.
   Keep C6-LAYERS-04's known CPU subsequence when integrating existing
   resources; full native GPU ordering remains an A6 gate.
5. **Validate the isolated terrain result before adding layers.** Retain
   layer counts and a diagnostic capture. The explicit vectors cover both
   row parities, edge plots, wrap copies, grid inset, UV, projection and
   blending. After terrain works, feature/wonder/relief quads may be added
   where their visible facts, texture/list selection and eligibility are
   qualified. C6-TERRAIN-07 suppresses relief beneath a valid enabled
   wonder, not beneath every ordinary feature.

This sequence does not require a new engine, event provider or asset format.
C6c has made no implementation changes and does not prescribe a renderer
architecture or a replacement for C6b's existing code.

## Stop boundaries and diagnostic truth

| Available contract | C6d may implement | Must remain explicit |
|---|---|---|
| Normal terrain hex, UV and pass | Terrain at declared camera on eligible visible plots | Native restored pan/zoom/phase and target are UNKNOWN |
| Grid-on size/inset | Contracted inset at the same lattice | Native gap composition and other overlays are UNKNOWN |
| Feature/wonder/relief quad | Qualified visible sprites; conditional relief suppression | Restored wonder-list/variant/fallback state is UNKNOWN |
| River supplied-cell UV | Analytical UV cases or an explicitly supplied-cell diagnostic | Real edge-to-cell/anchor/join/wrap mapping is UNKNOWN |
| Procedural color outputs | Shader calculations for supplied inputs | Route/border/fog geometry and cache producers are UNKNOWN |
| Conditional world calibration | Conversion when paired samples are provided | P2 world/cube basis and native picking are UNKNOWN |

On cold load the current contract does not provide remembered terrain and
feature getters. **Never fill revealed-hidden or unrevealed terrain from
raw full-world state.** An unavailable knowledge state is omitted and
counted; a neutral omission is not a claimed native fog appearance. Keep
resource revelation/technology qualification and selection/path barriers
from C6a/C6b. A fog-display toggle is not a source of hidden data.

Do not substitute a terrain rectangle for native hex picking. No UI/core
provider, second strategic event flag, unit selection, city anchor or
minimap UNKNOWN is closed by having drawable terrain. CL4/C4d own their
respective bridge/HUD work; preserve those diagnostics.

## Acceptance and evidence to return

- Run `contract_vectors.py --suite sv` and its `--self-test`; the C6c set is
  10 families / 435 vectors. Default 1079 and 3d 303 must remain unchanged.
  Those commands validate schema/references. Separately execute the
  applicable vectors against the implementation and report each PASS,
  FAIL or NOT RUN; do not copy analyst analytical PASS into renderer PASS.
- Record source/DB/DLL/save identities, phase, viewport, declared pan/zoom/
  phase/grid/target and same-profile texture choices. Report per-layer
  eligible, drawn, offscreen, missing-art and knowledge-unavailable counts
  with reasons. A resource-only frame fails the terrain milestone.
- Inspect the resulting frame for complete hex caps, global row parity,
  continuous UV, wrap alignment and sprite alpha. Repeat the same declared
  load/camera once to establish implementation repeatability. Pixel equality
  with the original requires A6's matching capture and target qualification.
- Preserve the C6b command/selection limits and other-suite behavior. Report
  an implementation failure as a failure, rather than converting it to an
  UNKNOWN contract. New native unknowns go into questions with the exact
  missing observation.

The ordered remaining native requests are
[c6c-unresolved.md](c6c-unresolved.md). A6 can first qualify the baseline
terrain pass without waiting for every river, road, border and fog case.
No native or client execution occurred in C6c; native conformance is
**NOT VERIFIED**.
