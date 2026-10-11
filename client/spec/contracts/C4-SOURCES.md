# C4-SOURCES — C4c registration and XML recovery

Computational family. All rules apply to the examined installed EXE and
the supplied inputs. The complete 24 collision groups, 47 missing declarations
and seven paired-Lua failures are retained in `../c4c-frontier.json`.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-SOURCES-01 | BINARY | UI-C4C-IMPORT-ORDER | Mod activation rebuilds the Modding mount from `Select EvaluatedPath from ModFiles natural join Mods where Mods.Activated = 1 and Import = 1`. Process returned rows sequentially. There is no ORDER BY. Descriptor parse order, Enabled flags, filesystem enumeration and GetActivatedMods order are not substitutes for this query's observed sequence. |
| C4-SOURCES-02 | BINARY | UI-C4C-IMPORT-ORDER; C2-LOAD-10/16/17 | Within this import mount, the later successfully registered existing file replaces the previous entry with the same normalized basename key. The import path requests replacement without a timestamp comparison; bytes are not compared. Same-byte and different-byte duplicates obey the same operation. This does not globally deduplicate entries across other mounts or change include's captured list order. |
| C4-SOURCES-03 | BINARY | UI-C4C-IMPORT-ORDER | A missing evaluated file fails the individual registration before replacing an entry. The activation loop ignores that false result and continues with subsequent rows. A missing later declaration does not remove an earlier existing file of the same name. This is a missing-file rule, not a claim about unreadable files, I/O races, corrupt data or failed SQL preparation. |
| C4-SOURCES-04 | BINARY | UI-C4C-ROOTLESS; DATA four EUI declaration-only files, c4c-source-index.json | The exact 38-byte `<?xml version="1.0" encoding="utf-8"?>` document parses successfully. With no root element the context definition's child scan is empty and construction succeeds with zero XML child controls/templates. Keep the context and its normal environment/ID lifecycle. Do not reject it as XML node/depth failure or try a lower-priority XML candidate as a repair. This closes the four identical EUI inputs, not arbitrary broken XML. |
| C4-SOURCES-05 | BINARY | UI-C4C-ROOTLESS; C2-LOAD-02; C4-LOAD | A declaration-only XML companion does not cancel the independent paired-Lua lookup/execution step. Select that companion through the normal mounted source rules, then execute it if present. An unresolved different-byte Lua winner remains unresolved; successful XML is not evidence that paired Lua was selected or completed. |
| C4-SOURCES-06 | BINARY | UI-C4C-INSTANCE; NotificationPanel.xml:329 | An Instance with a present `Name=""` attribute and a first child element is registered as a template under the empty name's ordinary lookup key. The declaration does not create a live child control. NotificationPanel's reached declaration has one Container root, so neither missing-name rejection nor multiple-root rejection describes it. An absent Name attribute is different: that declaration supplies no named template. C2-INSTANCE's existing first-child/build rules remain in force. |
| C4-SOURCES-07 | BINARY | UI-C4C-PAIR-RECOVERY; UnitPanel.xml:69; LeagueProjectPopup.xml:46 | For a nonempty numeric token containing none of the native pair separators, both pair components are read from that same token using decimal-integer-prefix conversion. Semicolon is not a pair separator. Thus `15;1` becomes (15,15) and `385` becomes (385,385), without a parser exception. This is the parsed Size before control-specific initialization: Label measurement may replace it. Empty tokens, overflow and arbitrary malformed pairs remain outside this rule. |
| C4-SOURCES-08 | DATA | c4c-frontier.json; c4c-source-index.json | All 47 retained descriptor-relative missing paths were still absent at C4c review; all 24 groups retain the recorded different source hashes. Seven XML contexts lack a selected paired Lua because of these collisions, not because their Lua candidates are absent. Apply rules 01–03 only after the actual native evaluated rows/order are supplied; do not select a winner by mod name or version sorting. |
| C4-SOURCES-09 | UNKNOWN | MEASURE-C4A-SOURCES | Actual ModFiles evaluated rows, query sequence, active package/mount order, equal-rank discovery order and include hash-chain enumeration remain uncaptured. Resolve each retained collision using that trace, preserving exact selected path and hash. The algorithm in rules 01–03 is resolved; the owner's 24 concrete winners are not. |

Rootless corpus files, all SHA256
`86e0a4d4f900f574d917587d8767680fdedc64da8e542a31f08b5a06c3fe389b`:

- `game/Assets/DLC/UI_bc1/PlotHelp/PlotHelpText.xml`
- `game/Assets/DLC/UI_bc1/TechTree/TechPopup.xml`
- `game/Assets/DLC/UI_bc1/NotificationPanel/DiploList.xml`
- `game/Assets/DLC/UI_bc1/CityView/ProductionPopup.xml`

The rules use conceptual file rows in vectors. A stipulated row order is an
input, never a claim that the native SQL engine returned that order. Pair
vectors observe parsing, not final label height or screen rectangles.

## Shared package construction

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-SOURCES-10 | BINARY | UI-C4C-SHARED-MOUNT | Common package indexing is separate from UISkin indexing. For an eligible, valid package's Common mode with no explicit Directory/MapDirectory, index the package directory recursively. Exclude the native speech/scenario patterns and directories assigned to its other package modes; do not require a UISkin declaration to admit every Common file. The Shared descriptor has no such UI exclusion, so Shared/UI files are candidates through this Common index. This is a package-scoped path, not a global fallback search of arbitrary DLC directories. |
| C4-SOURCES-11 | BINARY | UI-C4C-SHARED-MOUNT; DATA game/Assets/DLC/Shared/Upgrade1.Civ5Pkg; c4c-source-index.json | Shared's descriptor contains no UISkin and no explicit Common Directory/MapDirectory. ConfirmKick.xml/.lua are under Shared/UI/InGame/Popups; ChangeSmtpPassword.xml/.lua are under Shared/UI/FrontEnd/Multiplayer. The EXE bootstrap explicitly identifies this Shared package GUID in its package setup. Keep its Common package state distinct from selecting Expansion2's UI skin set. |
| C4-SOURCES-12 | UNKNOWN | MEASURE-C4C-SHARED; MEASURE-C4A-SOURCES | The exact owner-session enable/disable trace and final rank/override flags of the Common index, including its XML-versus-Lua file policy, still require recording. Rule 10 establishes the missing construction route; it does not prove the concrete winning files after every activation. C4d must expose an explicit qualified Common mount input and retain this acceptance gate instead of treating descriptor presence alone as a captured active mount. |


## C4e addendum

C4-PROFILE keeps the three requested different-byte import winners and TradeLogic/TradeRouteHelpers include winners UNKNOWN until the native ordered source inputs are supplied. Candidate hashes, 24 collision groups and 47 missing declarations are retained. The qualified source-absent VPUI_loader support request is a context route, not a newly invented modinfo entry.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
