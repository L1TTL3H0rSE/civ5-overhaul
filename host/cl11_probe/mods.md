# CL11 ModProperties failure qualification

The installer requires a real `ModProperties` table with `ModID TEXT`,
`Version INTEGER`, `Name TEXT`, and `Value TEXT`. Missing columns/table, a view,
wrong types and an activation set omitting a loaded identity refuse. The
installed owner-schema uses these types; extra columns remain allowed.

The property query separately checks Execute/prepare, both binds, and Step.
Only SQLITE_DONE means no matching row; SQL errors raise Lua errors. Embedded
NUL refuses. A failed registration releases its query before closing the private
connection, so a corrected Modding root can retry safely.

`mods.py --name mods-02` passed with exit 0 in 18.55 seconds: six invalid-schema/
activation cases, bad-root registration and retry, true/false/version/UI-only
queries, real SQLite SQL-length and value-length errors, a real exclusive-lock
step failure, recovery after each fault, and schema removal after installation.
SQLite discovered the last schema change during Step's automatic reprepare;
this is an error, never false. The first test attempt incorrectly expected only
a prepare-phase error for that change; its failed receipt is retained.

The opt-in `civ5core_cl11_probe_mod_sql_fault` requires
`CIV5_CL11_MODS_LAB=1`, a healthy idle loaded core, an installed provider and mode
0..2. It changes limits only on this private property connection. It does not
alter the game database, SQLite build options, or ordinary query semantics.
The initial build attempted SQLite authorization/progress callbacks, but this
historical SQLite build omits them. The final probe uses supported limits and
a private file lock; that failed link is retained as earlier evidence.

The rebuilt final bundle repeats all installer checks in `mods-final-v2`,
exit 0 in 18.17 seconds. `final-native-processes-v2.json` records the process
exit, and the final evidence identifies the binaries used for this repeat.
