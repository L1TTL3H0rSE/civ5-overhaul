# C6d implementation questions and acceptance limits

IMPLEMENTER under decision 14a. Only the public contracts, vectors and
allowed sources were consumed. No private analysis, native binaries or
compiled game shaders were inspected. These questions do not reclassify an
implementation failure as an unknown contract.

1. **Native view and target.** C6d uses `C6c-declared-C6b-camera-v1`, explicitly
   a **declared test camera**: pan (14669,16448), zoom 1, phaseU 0, HD, normal
   overlay, grid off, 3834x2120 RGBA8 UNORM with one sample. A6-C6C-BASE/CAMERA
   must supply restored pan/zoom/phase, physical viewport, native SRV/target
   formats, color space, sample/resolve state and complete GPU ordering.
   Stable own frames and computational vectors are not native conformance.

2. **Cold-load knowledge.** Terrain, feature, relief and river facts are used
   only on currently visible and revealed active-team plots. The CL3 snapshot
   has no qualified remembered terrain/feature history. Hidden-revealed and
   unexplored plots are omitted and counted, including when fog display is
   disabled. The black clear color in these omissions is not a native fog
   implementation. A6-C6C-FOG must qualify remembered state and event/cache
   conversion before the client retains those facts.

3. **River topology.** C6-TERRAIN-08's 111x192 quad and supplied-cell 4x5 atlas
   UV are implemented as calculations. The T129 river edges do not supply
   qualified cells or anchors. Their draws stay absent. A6-C6C-LAYERS must
   identify isolated edges, bends, junctions, endpoints and wrap anchors;
   drawing a guessed straight segment would not close that request.

4. **Feature and wonder selection.** C6d joins each runtime ID through CL3's
   own Type/ArtDefineTag and selects only a unique qualified DDS. The same
   database's NaturalWonder flag separates ordinary features from wonders.
   Relief is suppressed under a qualified enabled wonder; an ordinary
   feature alone does not suppress it. This declared profile is not a claim
   to restore the native wonder list, compatibility flag, variant or fallback.
   Pseudo-natural-wonder classification and missing/ambiguous joins remain
   explicit gaps. A6-C6C-BASE/LAYERS should return the selected list, index,
   compatibility state and winning texture identities for each observed case.

5. **DATA and mount profile.** C6b's CL3 database and its runtime type IDs
   remain distinct from C6a's cached database. Core DLL, Lua, DB, registry,
   save and selected art identities are recorded without repinning either
   profile. A6 must identify its active database and mount winners before
   the two clients can be compared. The inherited resource pass retains its
   existing first-selected-mip HUD sprite sampler; the new terrain and
   feature/wonder/relief pass uploads every selected mip and uses the
   contracted repeat/linear sampler. Resource pixel-pipeline equivalence
   still needs A6; its C6b placement and knowledge barriers are preserved.

6. **Remaining layers and interaction.** Grid-on is the contracted terrain
   inset, with no invented grid texture or native gap composition. Roads,
   borders and fog require their topology/cache producers; procedural color
   calculations do not supply them. Native hex picking, selection, city/unit
   anchors, minimap and the second view-event flag remain their existing
   C6a/C6b requests. No rectangle picking or synthetic world provider was
   added. The incomplete C4b HUD and its diagnostics remain on CL3; C4d owns
   the separate CL4/HUD changes.

Native conformance remains **NOT VERIFIED until A6**. Execution,
repeatability, computational outcomes and coverage are reported separately
in `stand/evidence/c6d-strategic-terrain.json`.
