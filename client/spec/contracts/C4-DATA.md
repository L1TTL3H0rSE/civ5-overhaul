# C4-DATA — C4e GameInfo filter names

Computational/data family. This narrows C2-DB for the reached Units and
Buildings filters. It does not change the database schema or the Lua corpus.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-DATA-01 | CORPUS | mods/(1) Community Patch/Core Files/Overrides/Includes/TechButtonInclude.lua:380,387 | AddSmallButtonsToTechButton iterates GameInfo.Units{PreReqTech=kTechInfo.Type} and GameInfo.Buildings{PreReqTech=kTechInfo.Type}. The first diagnostic is the Units table, not Technologies, Unit_TechTypes or an invented compatibility view. The following Buildings call needs the same name-resolution rule. |
| C4-DATA-02 | DATA | user/cache/Civ5DebugDatabase.db; user/cache/Civ5CoreDatabase.db; c4e-data-profile.json | Both captured databases spell the schema column PrereqTech in Units and Buildings. Read-only SQLite queries using PreReqTech, PrereqTech and prereqtech address that same column. Keep the selected debug/core database identity explicit; successful case resolution does not prove that the cold core database contains the loaded VP rules. |
| C4-DATA-03 | BINARY | UI-C4E-GAMEINFO-FILTER | The native GameInfo table-call adapter converts string filter keys with supported scalar values into SQL equality clauses with bound parameters, then prepares the query. It does not first require a byte-case-exact key in a client column-name dictionary. For the valid ASCII identifier PreReqTech, SQLite identifier resolution therefore selects PrereqTech. Preserve parameter binding and SQL comparison semantics. Do not lowercase the supplied technology value or use a substring match. |
| C4-DATA-04 | BINARY | UI-C4E-GAMEINFO-FILTER; C2-DB-05/06/09 | The filter's SQL identifier resolution does not make Lua row tables case-insensitive. Result fields retain their actual column names under the existing GameInfo row contract. A row's PrereqTech field is distinct from a Lua lookup of PreReqTech. GameInfo's callable-table adapter is also distinct from EUI.GameInfoCache's source-owned tables. |
| C4-DATA-05 | CORPUS | C2-DB-09–11; TechButtonInclude.lua:380-387; c4e-data-profile.json | With a stipulated table containing rows for several technologies, the two spelling variants must select the same matching rows, including a valid empty result when no row matches. Preserve all qualifying rows and their real Type/ID; do not inject a placeholder unit/building to keep the button count positive. Row order without ORDER BY is not asserted by these set-comparison vectors. |
| C4-DATA-06 | UNKNOWN | MEASURE-C4E-DATA; C2-DB-13 | Truly absent columns, malicious/nonidentifier keys, unsupported filter-value types, table iteration order with mixed key types and query-error recovery are not generalized by this ASCII case fix. Confirm the owner session's attached database generation/hash and relevant schema after mod activation. Do not mutate cache databases or add an alias column/view as a repair. |

The analytical checks use read-only copies and SQLite to verify the concrete
case-resolution difference. Vector validation is separate from execution of
the original GameInfo DLL binding; no DLL or game engine was launched.
