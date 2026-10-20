# S2a — open questions

S2a prepared S2 steps 1–3 of [the C6i handoff](../spec/3d/c6i-handoff.md) as data and checks, with no renderer and no stack choice.
The questions below are what S2a could not settle from `client/spec`, the qualified observation and the client DB. Each one
names whoever has to answer it. None of them blocks S1d.

1. **Per-plot art continent (A6-C6I-ARTCONTINENT, C6-FEATURE3D-11).** The CL5 v2 viewer observation has no such field.
   `knowledge-t128-p0.json` stores `art_continent: null` on every visible plot, and `assets-t128-p0.json` stores the
   explicit `art_continent_request` with `available: false`. Every continent's pieces, materials and forest/jungle slots
   are kept as candidates; `forest_slot` is `null`. *Needed:* a provider scoped by viewer knowledge (engine/CL), or an A6
   capture. Do not infer it from the map name (EuroGiant) or from geography.

2. **Which DB identity S2 runs against.** As the brief asks, S2a resolved IDs through the client input
   `modded.db` (`91a08161…`, the same DB as C6h's historical snapshot). C6i's tables come from a different DB, the owner's
   current `Civ5DebugDatabase` (`0e65f626…`). For Terrains/Features/Resources, ID, Type and all four art tags are
   identical (0 differences). `ArtDefine_Landmarks` is not: the client DB has 667 rows, C6i has 631 (591 distinct). Every
   C6i row is present in the client DB, and **36 client-DB rows are not in C6i**: Farm/Mine/Moai/Feitoria/Pontoon
   generic rows, Sugar, Lake Fish, Everest, Titicaca, Ford and Victoria Falls. Those rows have no C6i FXSXML closure. None
   of them joins a symbol visible at T128, so this run has no gap from it. *Needed (lead/analyst):* qualify one DB for the
   S2 runtime, or extend the C6i closure to the client DB's extra rows.

3. **Unresolved files in the closure (3).** `FX_Triggers_Resource_Whale_Breach.ftsxml` (Whale) and
   `Olive_Trees_PIL_DIFF.dds` (Olive, pillaged) are declared by candidate FXSXML but have no candidate in the audited
   installed index. `generic_gibraltar_h.dds` is the heightmap of TerrainDef row continent 0 / material 54 in the Shared
   table, also with no candidate. Under C6-FEATURE3D-03 these are unresolved declarations, not proof that runtime
   rendering fails. *Needed:* a loading diagnostic once S2 actually loads them.

4. **Terrain → piece and terrain → material binding (C6-TERRAIN3D-08, C6-MATERIAL3D-05).** The piece candidates
   (134 for the five visible terrains) come only from C6i's name-based `catalog_folders`. The material tables are
   resolved as whole tables, with no per-terrain row. These are candidate sets for loading budgets, not a selection.
   *Needed:* A6-C6I-SURFACE / A6-C6I-MATERIAL.

5. **Hidden plots have no terrain.** 2800 revealed-hidden plots carry only the remembered owner/improvement/route. A
   renderer cannot draw their terrain, feature or resource without a qualified history provider (C6-FOG3D-02). The
   knowledge file stores `remembered_terrain/feature/resource: null` explicitly; nothing is filled from an audit or a
   save. *Needed:* a decision on the history provider or native cache policy (engine owner + A6-C6I-FOW).

6. **The context qualification comes from the producing run, not from the observation.** "Complete, unrestricted,
   valid viewer" was established from the CL5 run record: status PASS, and the observation bytes are equal to the
   independent host's (`observation_bytes_equal`, the same SHA-256). C6i says this is consumer context, not a host JSON
   field. A live S2 client receiving observations over CL10 has no such record. *Needed (engine/CL):* how a live
   consumer gets the qualification. Without it, every omitted plot is `UNKNOWN`, not `unrevealed`.

7. **Which observation generation.** S2a uses `core/obs_initial_p0.json`: T128, immediately after load, before any
   command. It has 204 visible / 2800 hidden / 16584 unrevealed plots. The C6d/C6f strategic-view evidence counted 144
   visible with the same 3004 revealed, so it comes from a different observation point. Any later knowledge file must
   carry its own generation. A cold load of a different point needs a new knowledge file, not a patch of this one.

8. **River flow and lake status** are absent from the v2 projection (C6-RIVERROAD3D-05, C6-WATER3D-04). They are stored
   as `river_flow: null` (lake is listed under `unavailable`). 24 visible plots have at least one river edge.

9. **Remembered improvements and routes have no art resolved.** S2a's step 3 covers terrain, feature and resource, as
   the brief asks. Improvement art joins (`ImprovementType` in ArtDefine_Landmarks) and route models are left for the
   S2 step that draws them.

10. **172 vectors are outside S2a's scope and are not run.** Camera and viewport qualification (C6-CAMERA3D,
    44 vectors) follows C6h and the S1 protocol together with the chosen stack. The other 128 are C6i vectors for later
    steps: bicubic/CPU grid/indices/hull, piece descriptors, material parameters/lighting, water/coast, fog/forest/ice
    settings, river/route/bridge/decal assets and atlas cells. S2a reports them as not in scope, never as PASS.

11. **Interpretation of the wrap flag.** EuroGiant's header flags = 6. S2a reads X-wrap as `flags & 1`, which is
    consistent with C6h's "wrap bit 1 clear" and with the save's independent `wrap_x=false`. If the bit is meant
    differently, only this map-header check changes, because the save record decides the owner profile.

12. **Plan reference.** The brief cites "решение 161" for S2a, but in `civ5-plan.md` §0 on this branch decision 161
    is the Astra resume. I did not edit the plan (it is not mine to edit). *Lead:* renumber or add the S2a decision.
