# C4-LOAD — in-game activation and eager context frontier

ANALYST C4a; provider family. Reuse C2-LOAD/C2-LIFETIME rather than replacing
the loader. Source aliases and hashes: `../c4a-provenance.md`,
`../m2-source-profile.json`, `../m2-contexts.json`. Conditions are explicit;
these are not observations of a native frame.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-LOAD-01 | DATA | Owner save registry; CL0 Lua.log:104-112; nine modinfo identities in m2-source-profile.json | The save declares three save-affecting mods. The historical owner UI profile has nine active mods. Preserve all nine when constructing the declared M2 profile; do not infer the other six from the save alone. |
| C4-LOAD-02 | DATA | Expansion2 InGame.xml; CP InGame.lua; m2-contexts.json; existing C2-LOAD-25/16 | Given the declared eligible Expansion2 profile and imported CP, InGame XML is Expansion2 and Lua is CP. Expansion1 UI is excluded by set eligibility. Both companions keep their measured identities; a single physical-root assumption is invalid. |
| C4-LOAD-03 | BINARY | UI-C4A-ENTRYPOINTS | GetActivatedModEntryPoints(type) creates a query iterator selecting matching ModEntryPoints joined to Mods by ID/version, restricted to Activated=1 and the supplied type. It does not select Enabled-only mods and has no explicit ORDER BY. Do not impose alphabetical order or mistake current zero results for the historical session. |
| C4-LOAD-04 | BINARY | UI-C4A-EVALUATED-PATH | GetEvaluatedFilePath(modID,version,path) queries matching ModFiles and returns one table on a found row, including ModID, Version, Path, md5 and EvaluatedPath; no matching row returns zero Lua results. The caller must encounter the native missing-result behavior, not a fabricated path. This rule specifies the found/missing route; duplicate-row ordering is not generalized. |
| C4-LOAD-05 | CORPUS | CP InGame.lua:1325-1349; CP MiniMapPanel.lua:682-706 | Addin enumeration requests InGameUIAddin or MiniMapOverlayAddin respectively, obtains EvaluatedPath, strips its extension and synchronously LoadNewContext through the addin table's __newindex. That metamethod intentionally does not rawset an array element. Execute these statements unchanged; do not invent a retained addin-array length. |
| C4-LOAD-06 | DATA | Nine installed modinfo files and Mods DB snapshot, entrypoint rows | There are 22 InGameUIAddin declarations in the declared nine-mod set and zero MiniMapOverlayAddin declarations. The installed descriptor set agrees with the Enabled-row entrypoint set. Activated is zero in the captured DB, so these 22 are conditional session inputs, not results of its actual native query. |
| C4-LOAD-07 | CORPUS | InfoAddictInit.lua:16-28; EUI_utilities.lua:7-15; CP VPUI_core.lua:197-198 | InfoAddict loads DataManager, Screen and Hooks in source order and hides Screen after constructing it. EUI_context and VPUI_common have their existing-value/parent guards. Preserve synchronous construction and side effects; neither unconditional duplication nor skipping hidden scripts is conformant. |
| C4-LOAD-08 | CORPUS | Expansion2 InGame.xml; EndGameMenu.xml; GameMenu.xml; IGE_Loader.xml/IGE_Window.xml | Hidden descendants construct eagerly under C2-LOAD. EndGameReplay and TouchControlsMenu explicitly defer. IGE's hidden editor Container still constructs its nested contexts, including its own TopPanel. Only explicit defer controls defer construction. |
| C4-LOAD-09 | DATA | m2-contexts.json and source hashes | The declared graph is 183 source-context instances, with 135 effective declaration hides and two deferred instances. The source walk is not a native creation/delivery trace. Source-declared unhidden does not establish runtime visibility. |
| C4-LOAD-10 | UNKNOWN | MEASURE-C4A-SOURCES | Capture native selected set/platform, eligible mounts/flags and import order, every XML/Lua winner with hash, IncludeFileList order, dynamic parent/creation identity and evaluated addin paths. Resolve different-byte duplicate imports and stale ModFiles rows before unconditional source parity. |

The vectors use explicit fixture rows and selected-set conditions. They do
not edit or activate the owner's Mods DB. A no-match include follows the
existing C2 rule; failure inside a matched chunk is a separate diagnostic.


## C4c addendum

C4-SOURCES refines C4b's 12 XML/source failures and seven unselected Lua companions. Declaration-only XML succeeds; source collisions still require the native query order. The Shared Common-index construction route is distinct from UI skin selection. See c4c-frontier.json for every retained collision/missing path and c4d-handoff.md for ordered integration.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4e addendum

C4-EXPORTS-01/02 supply the exact InGame.lua:197 nil key, MouseEvents.PointerUp=583, before the unchanged 22-entry addin loop. C4-PROFILE-04–07 distinguish that loop from the native ToolTips/VPUI_loader support-context request. Successful early statements do not certify the rest of initialization.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
