# C2-LOCALE — menu strings and bounded substitution grammar

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LOCALE-01 | DATA | `user:config.ini`, Language=en_US, SteamLanguage=english, DisableFallbackLanguageSupport=0; `user:cache/Localization-Merged.db`, Languages.Type=en_US | Use the owner's English profile for M1. The localization database is a cached snapshot, not proof that a newly launched session activates precisely the same rows. Capture the active language with the later reference. |
| C2-LOCALE-02 | DATA | `user:cache/Localization-Merged.db`, LocalizedText/Language_en_US, Tag and Text fields | Resolve the seven keys exactly as in the table below. Do not title-case, translate, or replace the strings with host-platform labels. |
| C2-LOCALE-03 | BINARY | UI-LOCALE-LABEL | XML String and LocalizeAndSetText call the localization library's lookup/argument/UTF-8 output path. String, numeric and boolean arguments enter typed argument overloads. SetText itself does not perform localization. This bridge is evidence for reusing the measured library grammar, not for every Locale API. |
| C2-LOCALE-04 | CORPUS | `repo:stand/evidence/r2-localization-arguments.json:985-1047,1111-1116,1252-1256` (committed pre-C2 library evidence report) | In the measured en_US first-form grammar, `{1_Name}` references the first positional argument; the suffix is a descriptive name, not a separate lookup variable. Repeated and reordered references repeat/reorder substitutions. An empty string remains empty. `{@1_CityName}` preserves lowercase literal input in the preserved reference case. |
| C2-LOCALE-05 | CORPUS | `repo:stand/evidence/r2-localization-arguments.json:1168-1192` (preserved original x86 library reference trace) | The measured numeric form `{1_Num:number}` groups integers with commas in en_US. `{1_Num: plural 1?one; other?many;}` chooses one for 1 and many for 2,1000,−3. These exact cases are established; this is not a complete plural-language implementation. |
| C2-LOCALE-06 | UNKNOWN | MEASURE-LOCALE | Nested substitutions, gender/all plural forms, missing-key output, Unicode ToUpper/ToLower/Compare, ToNumber, HasTextKey and markup interaction outside the stated cases remain unresolved. Later log active language/database identity and results for missing keys, literal braces, nested keyed arguments, 0/1/2/−1/fractions and accented/cyrillic case pairs; render the returned strings and record measured sizes. |
| C2-LOCALE-07 | BINARY | UI-LOCALE-CALLS | Locale.ConvertTextKey and Locale.Lookup use equivalent first-form localization/argument/UTF-8 output paths and return one Lua string. Arguments after the format/key are accepted as strings, numbers or booleans; a table argument takes the Lua argument-error path. HasTextKey returns a Lua boolean from the active-language library query, not a numeric truth value. Missing-key content and fallback-language policy still belong to rule 06. |

| Key | Text |
|---|---|
| TXT_KEY_MODDING_SINGLE_PLAYER | SINGLE PLAYER |
| TXT_KEY_MULTIPLAYER | MULTIPLAYER |
| TXT_KEY_MODS | MODS |
| TXT_KEY_OPTIONS | OPTIONS |
| TXT_KEY_OTHER | OTHER |
| TXT_KEY_LOAD_MENU_DLC | DLC |
| TXT_KEY_EXIT_BUTTON | EXIT |

The prior trace is open repository evidence, reused without running its probe,
loading any original DLL or invoking an engine. C3's vectors contain the
literal formats and expected outputs and do not require that trace or any
analysis artifact. The cached database SHA256 is recorded in C2 provenance.
