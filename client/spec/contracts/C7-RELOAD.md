# C7-RELOAD — load-menu metadata and fresh core generations

ANALYST C7a under 14a; provider family. C7b consumes this specification only.
Additive to C2/C4/C5 and C6; their contracts and vectors remain unchanged.
Source aliases and raw SHA-256 identities: `../c7a-source-identities.json`.
Line numbers use its normalized newline convention. CORPUS names a specific
installed candidate or open engine source; Q-SOURCE retains runtime precedence.
DATA / project requirement is normative client/test policy, not native evidence.
BINARY identifies a bounded static area, not observed execution or timing.
UNKNOWN rows have no passing vectors and refer to `../c7a-unresolved.md`.
Each resolved row is one rule group, with at least three distinct stimuli.
Vectors are synthetic expectations; validation is schema/reference coverage,
not Lua, UI, engine, gameplay or original-reference acceptance.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C7-RELOAD-01 | CORPUS | Base.Load:30-44,91-113,210-228,545-563,601-646 | Local SP Start emits PlayerChoseToLoadGame(selectedPath), disables Start and dequeues the LoadMenu. AutoCheck and CloudCheck are mutually exclusive. Missing/wrong-game-type headers disable Start; alphabetic uses Locale.Compare, autos use reverse name order, modification-time sorting uses CompareFileTime==1. These UI checks do not replace strict file validation. |
| C7-RELOAD-02 | BINARY | UI-C7-LOAD/PlayerChoseToLoadGame; UI-C7-LOAD/Header | The native PlayerChoseToLoadGame transport delivers exactly two Lua arguments, path string then cloud boolean; omitted construction cloud defaults false. PreGame.GetFileHeader accepts path and optional cloud=false and returns a table on examined success, zero results on failure. This establishes transport, not actual reload scheduling or a v2-compatible original header reader. |
| C7-RELOAD-03 | CORPUS | CL3.Save:format/identity validation; CL3.README:13,173-176 | Original CIV5 input loads through CL2 original-loader handling; runtime C5RTSAVE layout2 through runtime validation, both on a new core via civ5core_load_save. Validate content/checksums and all compatible identities, never extension alone. Core DLL and standalone EXE have different producer identities; each saves/reloads its own file for semantic parity. |
| C7-RELOAD-04 | DATA | m4-ten-turns-contract.md:Reload in the same and a fresh process (project requirement); CL3.README:lifecycle | Same-process reload preflights the selected private file, stops input, closes old contexts/Lua before old core, creates fresh DB copies and one new core/Lua/bridge generation, then loads once and rebuilds HUD/SV. Fresh-process load uses persisted file/metadata, not old borrowed values. Failure after teardown returns a recoverable error/menu, never a resurrected old core. |
| C7-RELOAD-05 | DATA | m4-ten-turns-contract.md:restoration requirement; CL3.Save:selection history | Restore core state and valid saved unit selection from native v2; rebuild notifications from native new generation. Persist SV enabled/camera/zoom/layers in checkpoint-hash-bound client metadata when absent from core. Reset transient keys, focus, drag/path previews, menus, tooltips, animation and semaphore; reconstruct mandatory choices only from current native state, not old popup tables. |
| C7-RELOAD-06 | DATA | m4-ten-turns-contract.md:Per-turn equality and continuation (project acceptance) | Compare pre-save H140 to same-process and fresh-process reload on exact native readback and all nine shared semantic paths. Each adapter performs its own compatible save. A matched extra H140→H141 continuation checks latent persistence and is labelled outside the ten-turn milestone. Missing exposure and NOT RUN are not equality. |
| C7-RELOAD-07 | UNKNOWN | Q-LOAD; Q-SAVE-UI; Q-OBSERVE; Q-NATIVE-REF | Qualify v2 metadata/header provider, failure UI, native lifecycle order and restored selection/view/notifications on both process paths. Original camera/selection policy and original save-menu reload are reference measurements, distinct from v2 state equality. |
