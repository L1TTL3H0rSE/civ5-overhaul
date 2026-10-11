# C2-DB — menu SQLite providers and GameInfo metatables

The supplier is the EXE using CvGameDatabase, independently of a loaded game.
M1 consumes a named read-only SQLite snapshot as DATA. This document describes
the observable Lua surface needed by the menu, not native layouts or code.
SQL execution must remain read-only in the own client's M1 profile.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-DB-01 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:25,352-457,526-535`; `game-dlc:UI_bc1/GameSetup/PopulateUniques.lua:52-72`; `game-dlc:UI_bc1/GameSetup/SelectCivilization.lua:80-110` | The closure needs Query(sql,...) and CreateQuery(sql), SQL joins/WHERE/PRAGMA, ordinary generic-for iterators, direct one-row iterator calls, and GameInfo table/row indexing. A list of precomputed menu rows does not satisfy the EUI cache builder. |
| C2-DB-02 | BINARY | UI-DB-QUERY; UI-DB-BIND | DB.Query is a dot-call function. It accepts SQL string followed by positional nil, boolean, number or string bindings; numbers use the numeric binding path, booleans bind their truth value, nil is SQL NULL. It returns one iterator closure. Unsupported binding types report an argument error; do not silently stringify tables/functions. |
| C2-DB-03 | BINARY | UI-DB-ITERATOR | Each successful iterator invocation returns one fresh row table. Exhaustion returns one nil, not an empty row or false. The native statement is reset at exhaustion; another invocation can restart it. Generic-for terminates at the first nil. The iterator does not require a host-generated numeric index/state tuple. |
| C2-DB-04 | BINARY | UI-DB-CREATEQUERY | DB.CreateQuery(sql) returns one reusable binder closure. Calling the binder resets/binds the retained statement and returns one iterator over that statement. Two iterators obtained by rebinding the same query do not own independent cursors. Menu callers finish one traversal before rebinding. Preserve this distinction from calling DB.Query twice. |
| C2-DB-05 | BINARY | UI-DB-ROW-TYPES | Row fields are column names. Integers are Lua numbers; a SQLite integer column declared exactly `boolean` is exposed as a Lua boolean. Real values use the native float conversion before Lua-number exposure. Text is a string. SQL NULL reads as nil and is absent from pairs. Do not turn every 0/1 into a boolean or every ID into a string. The vectors use exact integer/text/bool values, avoiding floating-point precision disputes. |
| C2-DB-06 | BINARY | UI-DB-ROW-METATABLE | Rows are ordinary Lua tables with a metatable. Reading a defined but NULL column yields nil. Reading an unknown column emits a native diagnostic and yields nil. Adding a previously absent field invokes a read-only error through __newindex; ordinary Lua replacement of an already present field changes that row table only. Neither operation updates SQLite. This is not a fully immutable proxy. |
| C2-DB-07 | BINARY | UI-DB-GAMEINFO-TABLE | GameInfo is a table with lazy __index. It checks the named table against sqlite_master; an existing table produces a cached callable userdata proxy, an absent one produces nil. The proxy has __index, __call, __len and a rejecting __newindex. It does not eagerly materialize all database tables. |
| C2-DB-08 | BINARY | UI-DB-GAMEINFO-INDEX; UI-DB-GAMEINFO-ITERATOR | Table proxy indexing by a number queries ID; indexing by a string queries Type. A found row is cached under its available ID and Type, so repeated ID/Type lookup returns the same cached row object. A missing row returns one nil. An unsupported key type is an argument error. A requested ID/Type index unavailable in that table is an error, not a fabricated column. GameInfo iterators consult/populate this same row cache; ordinary DB.Query rows do not. |
| C2-DB-09 | BINARY | UI-DB-GAMEINFO-CALL; UI-DB-GAMEINFO-ITERATOR | Calling a table proxy with no filter iterates its rows. A string filter is a SQL WHERE expression, as used by Civilization_Leaders("CivilizationType = 'CIVILIZATION_ROME'"). A table filter builds an equality conjunction for named columns and binds supported scalar values; the menu's relevant filters use string/integer values. Each returns one iterator and terminates with one nil, releasing its query at exhaustion. Do not apply the DB.Query restart behavior to this iterator. No implicit alphabetical ordering is promised without ORDER BY. Boolean/table-filter corner cases remain rule 13. |
| C2-DB-10 | BINARY | UI-DB-GAMEINFO-LENGTH; UI-DB-DEFINES | The table proxy's length is its SQL row count, not the largest ID plus one. GameDefines uses a separate lazy name-to-Value query/cache and returns nil for no row. GameInfo's native cache and EUI.GameInfoCache are different layers. |
| C2-DB-11 | DATA | `user:cache/Civ5CoreDatabase.db`, sqlite_master/Yields/Civilizations/Defines; `user:cache/Civ5DebugDatabase.db`, same fields | Core: 365 tables, 20 Civilizations, 6 Yields, 1643 Defines. Debug: 1224 tables, 45 Civilizations, 17 Yields, 2630 Defines. The fixture vectors explicitly select the Debug snapshot identified in c2c-provenance, with named rows/columns; an active FrontEnd snapshot is not inferred from these counts. |
| C2-DB-12 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:364-450` | EUI obtains column names through PRAGMA table_info and copies rows into its own Lua cache. Its wrapper adds Lua filtering and indexes; implement the native primitives first and execute the existing Lua. Preserve iterator exhaustion, nil, booleans, and ID 0 so that the fallback can complete. |
| C2-DB-13 | UNKNOWN | MEASURE-C2C-DB | Exact native diagnostics/error timing for malformed SQL, boolean table-filter coercion, duplicate aliases, exotic column types, cursor mutation during iteration and cache invalidation across database rebuilds are not generalized. Probe only read-only SQL in a later authorized session; preserve arity and identity observations. DB.Query's native ability to execute writes is outside the authorized M1 read-only profile. |
| C2-DB-14 | UNKNOWN | MEASURE-C2C-DATABASE-PROFILE | Capture the live FrontEnd data view after ActivateDLC, including Defines introduced by DLL initialization and schema/cache generation. A stale Debug or base Core cache alone is insufficient to certify the original menu's rows. Use a declared immutable snapshot for C3c and label this limit. |

An iterator that raises UNKNOWN is not an empty iterator. Missing required
tables, columns or constants must remain a profile/schema error. The real
table names above and in the vectors are data identifiers, not bundled assets.

## C2f addendum — C3e-01, 10 October 2026

The following rule supersedes **only the real-number conversion clause** of
C2-DB-05. Its earlier wording confused a C++ method name/type with the examined
machine-level value path. All other clauses and existing vectors remain.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-DB-15 | BINARY | UI-C2F-DB-REAL; UI-C2F-GAMEINFO-ROW | For a SQLite real column, the examined DB row bridge obtains SQLite's double value and passes it to Lua's double-number push without a single-precision rounding step. The native method called GetFloat does not introduce that step on this examined x86 path. DB.Query, GameInfo ID/Type indexing and GameInfo iteration share the row conversion. Preserve the binary64 SQLite value; do not round through binary32. This is the EXE-installed database-library bridge, not gameplay DLL color logic. |
| C2-DB-16 | DATA | `user:cache/Civ5DebugDatabase.db`, pinned C2c snapshot, Colors.Red/Green/Blue/Alpha, PlayerColors.PrimaryColor/SecondaryColor | The Rome and minor color rows contain real components 0.941, 0.78, 0.275, 0.463 and 0.9 as SQLite doubles. Their binary32-widened alternatives are different values. JSON decimal expectations denote the corresponding binary64 values; they do not assert exact rational decimal arithmetic. |
| C2-DB-17 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:333-345,540-556`; `repo:client/spec/contract-vectors/C2-GAMECORE-exposure.json`, rome-default-colors/minor-colors-swap | C3e's two color failures require the shared DB conversion correction in the implementer. Keep both expected objects unchanged and keep the existing numeric comparator tolerance 1e-9. No per-vector tolerance field or schema extension is needed. The same correction must cover direct DB rows, native GameInfo and the Lua-built EUI cache. |

Vector changelog, C2f: **A outcome = unchanged expectations**. C2-DB-15 is the
recorded binary provenance correcting the old contract, not permission to
relax comparison until a float32 implementation passes. New real-number
vectors distinguish the two representations on each access route.


## C4e addendum

C4-DATA-01–05 distinguish SQL filter identifier resolution from Lua row-field lookup. PreReqTech in Units/Buildings filters resolves the real PrereqTech column; no schema alias or case-insensitive row table is authorized. Existing result caching, scalar conversion and iterator rules remain, including the C2f real-number correction.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
