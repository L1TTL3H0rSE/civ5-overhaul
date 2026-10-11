# C2-LOAD — context and include resolution

The installed trees prove candidate files. Native static reading resolves
loader operations, but does not identify the complete active mount order.
Never silently turn C1's `priority_derived` ranking into native evidence.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LOAD-01 | CORPUS | `game-ui:FrontEnd/FrontEnd.xml:9-14`; `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:193-206`; `game-ui:FrontEnd/MainMenu.lua:4` | Load the declared FrontEnd children and the MainMenu child declarations; MainMenu's Lua synchronously includes MPGameDefaults. Preserve slash-bearing names such as Modding/EULA. MainMenu XML and Lua may come from different physical roots. |
| C2-LOAD-02 | BINARY | UI-LOAD-CONTEXT | A context stem resolves its `.xml` and `.lua` companions independently through the UI/VFS path. Build Controls from XML, initialize child controls/contexts, then execute the context's paired Lua, then deliver its initialization show/hide notification. Child context initialization is depth first in declaration order unless DeferLoad suppresses it. A context's own top-level Lua sees its already constructed Controls. |
| C2-LOAD-03 | BINARY | UI-LOAD-INCLUDE | `include(pattern, all)` searches the captured IncludeFileList in list order with Lua `string.find(path, pattern)`. This is a case-sensitive Lua pattern, not an exact basename lookup. No implicit `.lua` is appended to the pattern. Default/false all executes the first match; true all executes every matching entry in order. Return an array of matched file paths. No match returns an empty array. |
| C2-LOAD-04 | BINARY | UI-LOAD-INCLUDE | A repeated include executes the matched file again in the caller's context environment. There is no require-style once-only cache or recursion guard in this wrapper. RefreshIncludeFileList rebuilds the file list from mounted Lua files; it is not a module-result cache. Enumeration order across mounts remains rule 09. |
| C2-LOAD-05 | BINARY | UI-LOAD-LOOKUP | LookUpControl returns nil for an unresolved path. Relative paths use slash-separated context/control names; a leading slash delegates to the UI root lookup. A context also registers `..` for its parent (itself if root). Names use exact byte case. The menu's named Controls bindings are available before its Lua runs. |
| C2-LOAD-06 | BINARY | UI-LOAD-NEWCONTEXT | LoadNewContext constructs and initializes the new context synchronously, then attaches it as a child of the caller and returns it. Do not schedule its Lua for an arbitrary later frame. Failure and parent-relative lookup during this construction are not generalized beyond the known success path. |
| C2-LOAD-07 | DATA | `game:Assets/DLC/Expansion/Expansion1.Civ5Pkg`, Priority=100 and UISkin Expansion1/Common; `game:Assets/DLC/Expansion2/Expansion2.Civ5Pkg`, Priority=200 and UISkin Expansion2/Common | The packages declare UI paths/styles/textures and numeric priorities. These are data inputs to activation, not proof of a loose/FPK/skin precedence rule. Expansion1 supplies the Grid9Detail162 style needed by the candidate MainMenu XML. |
| C2-LOAD-08 | CORPUS | `game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:6-26`; `game-dlc:VPUI/FrontEnd/FrontEnd.lua:6-26` | The EUI and VPUI FrontEnd Lua candidates have identical bytes and suppress the base LegalScreen queue request. If either wins, their observable menu behavior is the same. This equality does not prove that either wins over the base file. |
| C2-LOAD-09 | UNKNOWN | MEASURE-LOAD | Exact active package/skin/loose precedence, duplicate basename choice, include enumeration order, non-ASCII filesystem case normalization, XML Include behavior and missing/invalid file recovery remain unresolved. Later log resolved full paths and hashes for FrontEnd/MainMenu/MPGameDefaults, all startup children and Grid9Detail162; log include list order and load/show callbacks. Obtain the active skin/package list at the same time. Do not alter assets to force a winner. |
| C2-LOAD-10 | BINARY | UI-LOAD-VFS-NAME | On the examined mounted-file lookup path, normalize slash to backslash, retain the basename after the final separator, and lowercase it before indexed lookup. For ASCII menu names, directory-qualified and case-varied spellings therefore share the same lookup key. A directory in an XML Texture/FileName reference does not by itself pin a physical package. This differs from include's case-sensitive Lua pattern matching and from control-ID matching. |
| C2-LOAD-11 | CORPUS | `game-dlc:UI_bc1/Core/EUI_utilities.lua:7-15`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:1` | EUI_utilities loads EUI_context only when EUI is absent and its parent context ID is InGame. The declared M1 menu parents are not InGame: when EUI is absent there, include EUI_core_library instead. Do not eagerly load EUI_context merely because C1's conservative literal scanner found its name. |

Static VFS reading establishes reverse traversal of the registered overlay
list, followed by a root fallback on the examined path (**BINARY
UI-LOAD-VFS**, supporting rule 09's boundary). It does not establish what was
registered, in what order, during this owner's session. Consequently the M1
document provides an exact conditional sequence and a source-selection gate,
not an invented unconditional startup trace.

## C2b addendum to C2-LOAD-09 — precedence and enumeration

Rules 01–11 above are preserved. The following resolves bounded parts of
rule 09 from data and static reading. It supplies a precedence algorithm
given eligible mounts, not an observed list of the owner's active mounts.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LOAD-12 | DATA | `game:Assets/DLC/Expansion/Expansion1.Civ5Pkg`, Priority/UISkin; `game:Assets/DLC/Expansion2/Expansion2.Civ5Pkg`, Priority/UISkin; `game:Assets/DLC/UI_4K/UI_4K_0.Civ5Pkg`, `_1`, `_2`; `game:Assets/DLC/UI_bc1/EUI_0.Civ5Pkg`, `_1`, `_2`; `game:Assets/DLC/VPUI/VPUI_0.Civ5Pkg`, `_1`, `_2`, Priority/UISkin/Common fields | Expansion priorities are 100 and 200. UI_4K declares 51/151/251; EUI and VPUI each declare 50/150/250 for BaseGame/Expansion1/Expansion2 skins. Shared GUID across a family's descriptors is not permission to discard its skin definitions. EUI is installed as DLC, not an enabled mod. Package identity/eligibility is separate from a matching skin. |
| C2-LOAD-13 | BINARY | UI-LOAD-SKIN-SELECTION | Select the highest-priority eligible skin set for the chosen skin name; include its matching Common/platform UI roots. Eligibility includes active gameplay-package state where a gameplay section is present; no-gameplay UI packages follow their UI eligibility path. A descriptor's mere presence does not prove activation. A strict higher-priority comparison does not resolve a tied candidate's discovery order. |
| C2-LOAD-14 | BINARY | UI-LOAD-MOUNT-ORDER | UI-skin mounts share one ordering group. Their rank is twice the package priority plus the submount index (0 or 1). Insertion orders mounts of that group by ascending rank, placing an equal rank after existing equal ranks; file lookup visits the list backwards. Consequently higher eligible skin priority wins a collision, submount 1 precedes 0, and later registration wins equal-rank collisions. This is not a global alphabetical or numeric sort of every filesystem group. |
| C2-LOAD-15 | BINARY | UI-LOAD-VFS-RESOLUTION | For the same normalized lookup key, traverse active overlays from the end. A normal overriding hit wins immediately; absent such a hit, consult the Assets/root path. A fallback-only mount or fallback-only file entry is retained as a candidate while search continues, and is used only if no stronger/root result wins. Distinguish these flags instead of assuming that every FPK or loose file is always stronger. With supplied normal overriding eligible mounts, UI_4K priority 251 beats EUI priority 250 for a file both contain; a DLC UI hit beats the Assets fallback. Different XML/Lua companions still resolve independently. |
| C2-LOAD-16 | BINARY | UI-LOAD-MOD-IMPORT | The activation pipeline builds a Modding import mount after its DLC/UI mounts; its selected imports require the matching mod/version's Activated=1 and file ImportIntoVFS=1. Enabled alone does not select a file. On this append-last, overriding import path, an imported collision wins over earlier DLC/Assets candidates. ActivateDLC supplies an empty active-mod set, so last-game enabled/activated cache rows are not a mandate to retain those imports at fresh MainMenu. Duplicate imports within the mount depend on registration/query order, not an established mod-ID sort. |
| C2-LOAD-17 | BINARY | UI-LOAD-INCLUDE-ENUMERATION | Building the Lua include file list visits active overlays in reverse mount order, then the root. Within a mounted index, traversal follows its hash buckets/chains, not a filename sort. Entries from different mounts are appended without global deduplication. Preserve that supplied order for C2-LOAD-03: default include executes the first matching path, include(pattern,true) executes all matching entries, including duplicates. The ordinary file winner and the full include-enumeration list are different observations. |
| C2-LOAD-18 | CORPUS | `game-dlc:UI_bc1/Core/EUI_utilities.lua:7-15`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:23-39,519-572`; `game-ui:FrontEnd/MainMenu.lua:19-41` | An include can find and begin the correct file but fail inside that file because a provider is missing. EUI's core include reads ContentManager/GameInfo/PreGame state; the cold MainMenu itself asks for DLC activation. A failed include is not evidence of an incorrect winner, and activation can require rebuilding the source list. |
| C2-LOAD-19 | UNKNOWN | MEASURE-C2B-LOAD | The exact eligible owner-session package/skin list, equal-priority EUI/VPUI discovery order, loose/packed override flags, duplicate mod-import winner and concrete within-mount include hash-chain order are not captured. Later record registration order/rank/eligibility, selected path+hash for each companion, complete IncludeFileList before/after activation, and execution/exception at each include. Include a same-basename collision already present in the install; do not modify assets to create one. Retain original rule 09's non-ASCII, XML Include and recovery proposals. |

C3's 37 include diagnostics are failed executions, not 37 proven precedence
mismatches. The supplied conditional source hashes remain useful identities;
these added rules do not convert them into a measured reference trace.


## C2d addendum — include execution failure and next provider exposure

Rules 01–19 remain unchanged; this also covers the requested runtime-side
include addendum. There is no separate C2-RUNTIME family in the existing
contract set. Execution/environment ownership remains C2-ENV.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LOAD-20 | CORPUS | `game-dlc:UI_bc1/GameSetup/PopulateUniques.lua:15`; `game-dlc:UI_bc1/ToolTips/UniqueBonuses.lua:23`; `game-dlc:UI_bc1/Core/EUI_tooltips.lua:1-6`; `game-dlc:UI_bc1/Core/EUI_tooltip_library.lua:49-50`; C3c include records (context/source/hash/stage) | In the supplied C3c run both entry includes resolve and begin execution, then EUI_tooltips includes EUI_tooltip_library, which fails at the Locale.ToLower member capture. The 24 failed include records are three nested records in each of eight contexts: six setup/civilization contexts plus two LoadGameScreen contexts. This is a missing provider inside an included chunk, not evidence of a path-resolution failure or a separate include environment. |
| C2-LOAD-21 | CORPUS | `game-dlc:UI_bc1/Core/EUI_tooltip_library.lua:17-18,49,3516-3518`; `game-dlc:UI_bc1/Core/EUI_tooltips.lua:4-6` | The failing library assigns EUI.InfoTooltipInclude before the missing-member failure; normal Lua assignments already performed are not rolled back. The exported tooltip functions are published only at the end. Do not regard the partially assigned table as proof of completed initialization, mark failed chunks successful, or add a once-only success cache. To evaluate a repaired provider set, rebuild the affected context generation and run its unchanged include chain. |
| C2-LOAD-22 | BINARY | UI-C2D-LOAD-UI-CAPTURE | The native UI namespace registers GetHeadSelectedCity, GetNumCurrentDeals and LoadCurrentDeal as functions. Their function values can be captured without exposing Game/Players/Teams or calling gameplay. The eager EUI tooltip library captures them after ToLower/ToUpper; missing members cannot be replaced by throwing on the mere read of these established exports. Gameplay calls through those captured functions are outside this cold-menu rule. |
| C2-LOAD-23 | CORPUS | `game-dlc:UI_bc1/Core/EUI_tooltip_library.lua:45-76`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:23-39`; `game-ui:FrontEnd/GameSetup/SelectMapType.lua:197-225,310-328` | The next include frontier is the three UI captures at lines 58–60, then the unconditional UI.GetScratchDeal call at line 70 (C2-GAME-menu-12). Game-dependent calls are guarded when Game is nil. The next map-list frontier after Path is Modding.GetMapFiles and conditional UI.GetMapPreview, followed by IsNilOrWhitespace/Compare and row tooltip setters. Preserve real data and the existing map-preview/gamecore boundary; do not replace a valid map or missing provider with an empty success. |
| C2-LOAD-24 | UNKNOWN | MEASURE-C2D-LOAD | No original-client runtime trace establishes all eight repaired chains, partial-state recovery, dynamic map-list/preview state or every later consumer branch. Later Astra should record the resolved source/hash, environment identity, provider read/call/result, include success/failure and selected database state in a fresh generation. C3e should first execute the own-client closure and report each following missing provider. Neither exercise is performed or reported as native conformance by C2d. |

C3c's source/hash/stage accounting identifies **eight**, not nine, contexts
with this include failure. The 23 incomplete eager contexts include other
independent blockers. See the ordered C2d handoff and unresolved ledger for
the complete accounting; diagnostic totals are not distinct missing APIs.

## C2e addendum — select a UI set before ranking its mounts

Rules 01–24 are retained. Rule 25 refines rule 13; priority ordering in rule
14 operates **after eligibility**, not across every installed UI directory.
This corrects the unconditional use of Expansion1 MainMenu in the earlier
M1 landmark profile. It does not assert the active set of the A4b session.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LOAD-25 | BINARY | UI-C2E-SKIN-SET | For each UI activation mode, retain matching BaseGame skins for Common and the current platform, then matching skins of the one selected non-BaseGame set for Common/current platform. All supplied criteria must match the skin's attributes. Skins outside that union are deactivated for that mode. Installed Expansion1 and Expansion2 UI roots are not automatically cumulative. Selection of the eligible highest-priority set remains rule 13; ordering of its eligible mounts remains rules 14–15. Common package art and UI-skin eligibility are distinct: excluding an Expansion1 UI directory does not itself exclude every Expansion1 FPK. |
| C2-LOAD-26 | DATA | `game:Assets/DLC/Expansion/Expansion1.Civ5Pkg`, UISkin set=Expansion1; `game:Assets/DLC/Expansion2/Expansion2.Civ5Pkg`, UISkin set=Expansion2; installed MainMenu.xml basename inventory; `game-ui:FrontEnd/MainMenu.xml`, Grid/ExitButton fields | Given selected set Expansion2, no overriding MainMenu import, and the installed scoped candidates, rule 25 excludes Expansion1 MainMenu.xml. No MainMenu.xml occurs in the Expansion2/UI_4K/EUI/VPUI UI roots. The Assets fallback is `game/Assets/UI/FrontEnd/MainMenu.xml`, SHA256 `24182a32479ba935563da7fd6afaa0d8fea5f9d46f2407175893cfc4f9d4bbc3`. It declares Grid 480×480, Grid9Detail140, MainStack offset (0,54), Exit offset (0,44), and no topframe_MainMenu_Detail Image. The Expansion1 alternative, hash `6bbedbae42552bb76ac1a5f583b3e70016f3262726be5ffd767d3fde1f606138`, declares 484×504, Grid9Detail162 and Exit offset (0,60). XML and Lua still resolve separately. |
| C2-LOAD-27 | DATA | Installed game's 147 FPK entry tables, matching entry names; `game:Resource/DX9/Expansion1UITextures.fpk`, matching payload SHA256; installed Assets basename inventory | The scoped `topframe_mainmenu_detail.dds` candidate is Expansion1UITextures.fpk, hash `6f43f9139cb1ba2c5b8460a2ffd900724e4396efe2b3a57ebd04bf3fb0258f72`; its index hash is `6d44ea7aead2cd7eb0455a5b00f880de93eeaf6174b838ff2cdb2fce652cc881`. There is no Expansion2 candidate for either name in this inventory. With that package entry eligible and no stronger hit, rules 10/15 select that pair. Higher Expansion2 priority cannot select a nonexistent entry. Under rule 26's XML the detail Image is absent, so this pair is not requested by that menu. |
| C2-LOAD-28 | UNKNOWN | MEASURE-C2E-SOURCES | A4b's actual post-ActivateDLC selected set, mount registration/override flags and resource winners were not recorded. In a later authorized Astra session record the UI mode, selected set/platform, eligible roots and Common FPKs before/after activation, plus final XML/Lua/stylesheet/texture/index paths and hashes, including BaseGame MainMenu and Grid9Detail140. Keep the A4b bundle unchanged. The supplied C3d six-mount profile is an own-client input, not this missing native trace. |


## C4c addendum

C4-SOURCES-01–03 resolves within-Modding replacement and missing-file handling given native query order. The last successfully registered existing evaluated file wins; a missing row is skipped without erasing an earlier entry. Rule 19 remains open for concrete native query/mount/include order. C4-SOURCES-10–12 identifies package Common indexing as the Shared/UI route, while keeping actual activation and precedence as a named measurement.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4e addendum

C4-PROFILE-02/03 retain separate import and IncludeFileList order. C4-PROFILE-04–07 contract the qualified VPUI_loader context without a physical companion: a missing paired-Lua diagnostic does not by itself discard the constructed context. This corrects the earlier broad interpretation of two CL0 bootstrap messages; it does not establish complete framework registration or arbitrary script-error recovery.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
