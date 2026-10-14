# C4-MODTEXT — Mod localization activation and snapshot ownership

Computational/data family. Immutable original databases; inserts were reproduced only in a fresh in-memory schema. No mod activation or original executable was run.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-MODTEXT-01 | DATA | c4o-modtext-data.json; db/localization.db | All196 declared IGE English tags are absent from loaded Language_en_US; zero IGE-prefixed rows occur in LocalizedText across languages. Raw TXT_KEY_IGE_IGE is therefore explained by an incomplete localization snapshot. Historical omission mechanism is not proved. |
| C4-MODTEXT-02 | CORPUS | mods/Ingame Editor (v 39)/Ingame Editor (v 39).modinfo:OnModActivated | IGE declares eight UpdateDatabase localization actions, including English; the XML declares Language_en_US rows. ImportIntoVFS=0 and AffectsSavedGames=0 do not cancel these explicit database actions. The UI entry point is InGameUIAddin with file IGE_Loader.lua. |
| C4-MODTEXT-03 | BINARY | UI-C4O-MODTEXT | Native mod activation executes OnModActivated actions through the registered database XML/SQL callback before notifying the localization dictionary of database changes. Translation rows are database-build/activation responsibilities. The concrete IGE action is UpdateDatabase, not an inferred InGameText entry point. |
| C4-MODTEXT-04 | DATA | c4o-modtext-data.json:memory_only_reproduction/schema | The loaded Language_en_US view/insert-trigger schema maps inserted Tag/Text/Gender/Plurality to LocalizedText with en_US. Inserting the196 declared XML rows into a memory-only clone yields196 localized records including the icon-marked IGE caption. This demonstrates the missing input contribution, not original activation execution. |
| C4-MODTEXT-05 | UNKNOWN | MEASURE-C4O-MODTEXT-BUILD | Identify the historical snapshot builder omission separately. Future engine build must apply nine-mod declared actions in qualified order to a new disposable snapshot, record hashes and row counts, then verify identical client/core key lookup. Do not edit the pinned database or hardcode the caption. |

All vectors are declarative analyst expectations. `contract_vectors.py` validates schema/references and per-rule coverage; UI/engine behavior is NOT RUN. See [C4o provenance](../c4o-provenance.md) and [unresolved proposals](../c4o-unresolved.md).
