# S2b — open questions

S2b closed S2a's questions 3 (G02), 9 (G03), 7 and 11 (G04, as rules), and the part of question 2 (A07) that the C6i
catalogs can settle. The items below are what is left. Each one names who has to answer it. None of them blocks S1d.

1. **Olive pillaged texture: an alias or a missing texture (G02).** VP's `plantation_mid/ind_olive_pil.fxsxml` declare
   `Olive_Trees_PIL_DIFF.dds`. The mod ships and imports `pil_olive_trees_diff.dds`, with the same tokens in a different
   order. Under the C4j exact-key rule the lookup misses, so the loader skips that texture with a reason and does not
   alias it. *Needed (owner/A6):* what the original shows on a pillaged olive plantation (missing texture, fallback,
   or an alias we did not see), before anyone adds an alias.

2. **Whale breach trigger (G02).** `FX_Triggers_Resource_Whale_Breach.ftsxml` is declared by `resource_whale.fxsxml` and
   `resource_whale_industrial.fxsxml` (TimedTrigger, model `BreachWhaleRibCage`). It is not under any loose path, any of
   the FPK tables or any mod. The nearest real names are `fx_triggers_resource_whale.ftsxml` (already requested
   separately) and the animation `resource_whale_breach_breach.gr2` (a different kind). The trigger is skipped.
   *Needed (A6-C6I-FEATURES):* whether the breach animation plays without its trigger file.

3. **Which TerrainDef table the loader admits (G02).** `Generic_Gibraltar_H.dds` comes only from the Shared loose table
   (continent 0, material 54, heightmap). The packed `TerrainModels.fpk::terraindef.csv` uses `Euro_Mountain_Base_H.dds`
   for the same slot, and that file resolves. If the Shared table is admitted, the slot's height input is missing. If
   the packed table is admitted, nothing is missing. C6i marks this as "graphics-loader reopening still conditional".
   *Needed (Astra / A6-C6I-MATERIAL):* which table is admitted.

4. **C6i index gap for loose `.ftsxml` (new, G03).** `FX_Triggers_Bison_PL.ftsxml`, `FX_Triggers_PL_IND_Stone_Quarry.ftsxml`
   and `FX_Triggers_Plantation_MID_Cocoa_PIL.ftsxml` are `no-candidate` in C6i, but they are installed under exactly
   those names in `game/Assets/DLC/Shared/Buildings/...`. C6i's audited index has no loose `.ftsxml` at all. S2b
   reports them as `load-candidate` with `catalog_gap: true` and does not compute a C4j winner itself.
   *Needed (Astra):* extend the C6i request catalog with these files (and check whether other loose trigger files are
   missing too).

5. **31 client-DB landmark rows have no C6i closure (A07, Q2 continued).** These are Farm ×6 (Medieval/Modern_Farm1–3),
   generic hill Mine ×6, Sugar ×7, Moai ×3, Feitoria ×3, Pontoon ×3, Ford, Everest and Titicaca. Every one of their FXSXML
   files is installed under the exact key, but their dependencies are not cataloged. **This matters at T128:** the two
   visible farms join the 6 farm rows, and the visible mine joins the 6 hill-mine rows (G03 top-level unresolved: 18).
   S2a's "none used at T128" was true only for terrain/feature/resource symbols. *Needed (lead/Astra):* qualify one DB
   for S2 (client `91a08161…` or C6i's `0e65f626…`), or extend the C6i closure to these rows.

6. **Dead references inside closed rows.** `Feature_Sri_Pada.fxsxml` (the Victoria Falls row in the client DB) declares
   `Uluru_Decal_Diff.psd`. Only `uluru_decal_diff.dds` exists, in the Expansion1/2 packages. The extension differs, so
   the reference is skipped, and like item 1 it is not aliased. *Needed:* the same A6 question as item 1.

7. **Improvement row selection (G03).** 341 rows are candidates for 7 improvement types. `resource_relation`, `State`,
   `Era` and `LayoutHandler` are annotations only. Which row the original draws (era, constructed or pillaged, the
   resource-specific row versus ART_DEF_RESOURCE_NONE/ALL) is C6-FEATURE3D-10, UNKNOWN. All 16 visible improved plots
   are unpillaged at T128.

8. **Route parts and bridges (G03).** The `Road_*` parts of `RoadsandRails_new.gr2` (reg, PL1–3, HB1–4, Trade) are
   chosen by part-name prefix, not by a native rule. One of the 6 visible road plots has a river edge, so all bridge
   parts stay candidates. Their crossing predicate and era are UNKNOWN (C6-RIVERROAD3D-06).

9. **Where `identity.wrap` comes from (G04).** The v2 observation has no wrap field. The knowledge file stores the C6h
   save-record value (`[false, false]`), and `check_wrap` compares it with the map header (`flags & 1`). A live CL10
   consumer needs that save/map wrap from a provider. *Needed (engine/CL):* a wrap field next to `map` in the
   observation, or a pinned per-save identity.

10. **Who stamps the generation for a live consumer (G04).** `check_generation` requires producer, point, turn and file.
    For CL5's files these come from the run record. A live S2 client receiving observations over CL10 has no file
    name. *Needed (engine/CL):* a generation token (for example a turn plus a per-turn sequence) in the observation
    envelope, so that `same_generation` can work on live data.
