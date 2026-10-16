# C4-QLOCALE — RelationsPanel missing argument

ANALYST 14a. The selected CityStateStatusHelper and frozen en_US template; read-only DB query and native DLL static evidence.

See [C4q contract](../c4q-contract.md) and [data](../c4q-data.json).
Every numerical result is a contract expectation, not an original-client run.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-QLOCALE-01 | CORPUS | CityStateStatusHelper.lua:25,535-541 | Local L is Locale.ConvertTextKey. The at-war call supplies TXT_KEY_AT_WAR_WITH followed by one string: table.concat(wars, comma-space). It supplies no warscore argument; preserve this call and the original Lua. |
| C4-QLOCALE-02 | DATA | c4q-data.json locale; localization.db LocalizedText | The exact en_US template references positional arguments 1_enemy and 2_Num. With only the joined enemy-list string, argument 1 exists and argument 2 is absent regardless of how many enemy names occur inside the first string. Descriptive suffix Num does not synthesize a numeric argument. |
| C4-QLOCALE-03 | BINARY | UI-LOCALE-MISSING-ARGUMENT; UI-LOCALE-FORM-OUTPUT; UI-C4O-LOCALE-RETURN | A missing positive positional argument emits a native diagnostic and fails the entire evaluated form. toUTF8 returns length zero; the Lua wrapper returns one empty string, including for the exact key plus Monaco call. No partial prefix, raw key, raw token or default warscore is returned. This extends the existing C2-TEXT-19 application, not the set of accepted arbitrary argument types. |
| C4-QLOCALE-04 | UNKNOWN | MEASURE-C4Q-LOCALE | CL8 currently rejects this argument path with the preserved C5d guard. A later host task must demonstrate safe contract behavior and a new receipt before removing the guard. Malformed/foreign argument types, alternate translations and native diagnostic UI side effects remain outside this bounded result. |
