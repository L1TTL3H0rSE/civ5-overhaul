# C4-PROVIDERS — C4c EXE provider refinement

ANALYST under decision 14a. These are Lua-facing contracts, not a core ABI
design. C4d must obtain the real interfaces from CL4. BINARY area identities
and source hashes are in `../c4c-provenance.md` and `../c4c-source-index.json`.
Inputs in vectors stipulate valid underlying providers; they are not a
measurement of the owner's cold or loaded state.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-PROVIDERS-01 | BINARY | UI-C4C-ACTIVATED-MODS | `Modding.GetActivatedMods()` prepares `SELECT ModID, Version from Mods where Mods.Activated = 1`. A successful query returns exactly one fresh, dense, one-based Lua array. Each row is a fresh table with string `ID` and integer `Version`. Empty results produce an empty table. No Name, ModID, Enabled or Installed field is added. This is a query of the mod registry; it does not activate mods or read the save's mod list on each call. |
| C4-PROVIDERS-02 | BINARY | UI-C4C-ACTIVATED-MODS | Preserve the query's row sequence. The native statement has no ORDER BY and no additional Enabled/Installed filter. A query preparation failure returns zero Lua results, distinct from a successfully returned empty table. Neither descriptor order, GUID order nor GetActivatedMods array order establishes the separate ModFiles import-query order. |
| C4-PROVIDERS-03 | BINARY | UI-C4C-PREGAME-SEEDS; vp-src/CvDllPreGame.cpp:1030-1032; ICvPreGame1.syncRandomSeed | `Network.GetSynchRandSeed()` obtains the game-context PreGame interface, reads its syncRandomSeed, releases the acquired interface and returns one Lua integer. It does not request a new random draw, advance either RNG, consult a peer or emit an event. On each call the source is the current PreGame configuration; it is not a client-maintained seed constant or the current game RNG state. |
| C4-PROVIDERS-04 | BINARY | UI-C4C-PREGAME-SEEDS; vp-src/CvDllPreGame.cpp:415-417; game/Assets/UI/InGame/DebugMenu.lua:9 | The immediately adjacent `Network.GetMapRandSeed()` follows the same call shape and ownership path, reading PreGame.mapRandomSeed instead. Map and sync seeds remain separate values. Vectors cover the nonnegative signed-integer range; high-bit unsigned conversion and invalid arguments are not generalized here. |
| C4-PROVIDERS-05 | BINARY | UI-C4A-SCRATCH-DEAL rechecked in UI-C4C-SELECTION; vp-src/CvDllScriptSystemUtility.cpp:87-99 | `UI.GetScratchDeal()` obtains the current scratch-deal interface and passes it to the core script-system utility's deal-push operation, then returns exactly one Lua result. Null passed to the public push bridge becomes nil; a valid deal becomes the actual core Deal binding. It neither constructs a new deal per query nor clears it. The EXE wrapper has no IsLoadedGame-based nil shortcut. A missing bridge is an integration failure, not a null deal. |
| C4-PROVIDERS-06 | BINARY | UI-C4A-SELECTION rechecked in UI-C4C-SELECTION; C4-STATE-01/02 | `UI.GetHeadSelectedUnit()` queries current selection on each call. No unit or a delayed-death unit returns one nil without pushing a live unit. Otherwise use the core unit-push bridge and return its one unit value. `GetSelectedUnitID` retains its distinct rule C4-STATE-02; the delayed-death filter must not be applied to it by aliasing these queries. |
| C4-PROVIDERS-07 | BINARY | UI-C4A-SELECTION rechecked in UI-C4C-SELECTION; vp-src/CvDllScriptSystemUtility.cpp:67-78 | `UI.GetHeadSelectedCity()` queries current selection, invokes the core city-push bridge with that interface, and returns one result. The null route is one nil. A selected city is the real core City binding. Reading a city/unit alias in Lua does not require manufacturing a selected object. |
| C4-PROVIDERS-08 | BINARY | UI-C4C-MINIMAP-REQUEST; C4-MINIMAP-09; CP MiniMapPanel.lua:92 | `UI.RequestMinimapBroadcast()` returns zero Lua results. The reached wrapper also accepts the corpus colon form `UI:RequestMinimapBroadcast()`; it does not enforce a zero-stack arity. It requests dispatch using the EXE's current cached minimap resource metadata. This request path does not query the gamecore or allocate a fresh texture. Preserve handle, width, height and signed padding as distinct values under C4-MINIMAP-09. |
| C4-PROVIDERS-09 | UNKNOWN | MEASURE-C4C-PHASE; MEASURE-C4A-MINIMAP | The actual cold/pre-load/loaded values, missing-manager behavior, metadata availability, event delivery time and resource lifetime are not established by these wrappers. The seed wrappers require a valid PreGame provider; there is no demonstrated nil/zero fallback for an absent provider. Loaded=false alone does not imply a null deal/selection or a zero minimap. Capture the phase matrix in c4c-unresolved.md. |
| C4-PROVIDERS-10 | CORPUS | mods/(3a) VP - EUI Compatibility Files/LUA/EUI_core_library.lua:42; CORPUS-public vp-src/CvGameCoreDLL_Expansion2/Lua/CvLuaSupport.cpp:52-86,183-196; c4b-open-questions.md public ABI frontier; C4-CORE-01/02/04, C4-EVENT | CL4 must supply scratch deal, selected-object push/lifetime, actual notification producers/callback transport, and InitLuaFramework attachment to the same Lua runtime used by the contexts. Client wrappers forward the real values and callbacks. RegisterScriptData does not substitute for InitLuaFramework; neither replay two historical bootstrap failures nor invent notifications to advance the frontier. |

Before and after a load, the **algorithm** above is the same whenever its
underlying subsystem is valid. The subsystem's state is an input from CL4 or
a native observation. Null selected objects are valid states; unavailable
subsystems are a different condition. These rules do not authorize C4d to
choose a new C ABI, retain raw interfaces beyond their owner's lifetime, or
cache Lua userdata across a load. That ownership contract is a named CL4
dependency, not a passing C4c vector.


## C4e addendum

C4-SESSION extends GetModProperty, current waiting, slot claim, cloud limit, research tuple, player list and mouse-over reads. Existing seed and scratch/selection contracts still require CL4 providers. C4-PROFILE-05/06 correct only the historical-log inference in rule 10: missing VPUI_loader Lua followed by context-created output is not two proven context-creation failures.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
