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


## C2d addendum — en_US collation, case and Options providers

Rules 01–07 are preserved. This resolves the bounded Compare/case and language
parts of rule 06; it does not claim every Unicode, markup or plural case.
The library is CvLocalization, supplied with the executable, not the M3
gamecore DLL. Locale tables and ICU resource data are both relevant: the
Languages row selects en_US, while icudt44l.dat supplies its text behavior.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LOCALE-08 | CORPUS | `game-ui:FrontEnd/Modding/InstalledPanel.lua:39`; `game-ui:FrontEnd/PremiumContentMenu.lua:74`; `game-dlc:UI_bc1/Core/EUI_tooltip_library.lua:49-50`; `game-dlc:UI_4K/Fonts/OptionsMenu.lua:78-79,520-523,754-765,1530-1544,1662-1664` | Compare is a signed three-way comparison used by sorting, not a boolean predicate. EUI captures ToLower/ToUpper as function values while including its tooltip library. Options eagerly needs both language arrays, both current-language records and ToPercent in addition to its already contracted option getters. |
| C2-LOCALE-09 | BINARY | UI-C2D-LOCALE-COLLATION | Locale.Compare(a,b) passes the two strings as UTF-8 with lengths to the current language's collator and returns exactly one integer-valued Lua number: −1, 0 or 1. The language initializes an ICU collator from its locale name, retaining the resource defaults. This is locale collation, not byte ordering, ToLower plus strcmp, or the host OS's current collation. |
| C2-LOCALE-10 | DATA | `game:Locale/icudt44l.dat`, coll/en_US fallback, coll/en collations.standard.Sequence and binary options; coll/root UCARules | The installed en_US resource inherits English standard collation. Its default strength is tertiary: letter case and accents can distinguish strings; lowercase precedes uppercase at the case distinction, numeric collation is off and punctuation is non-ignorable. The English tailoring puts the ae expansion before æ, and æ before Æ at their distinguishing levels. Canonically equivalent text follows ICU collation; these data do not authorize replacing all Unicode comparison with a small ASCII table. Examples for this profile: a precedes A; A precedes b; string 10 precedes string 2; ae precedes æ. |
| C2-LOCALE-11 | BINARY | UI-C2D-LOCALE-CASE | ToLower(text) and ToUpper(text) return one string through the localization library's locale-aware Unicode case conversion: UTF-8 input, Unicode case mapping for the active language, UTF-8 output. The argument is literal text, not a key to translate. ASCII en_US mapping, preserved digits/punctuation and empty string are established. Do not use host-language locale defaults or strip formatting tokens as a side effect. Full contextual case/expansion and malformed UTF-8 cases remain rule 18. |
| C2-LOCALE-12 | DATA | `game:Locale/icudt44l.dat`, en/root NumberPatterns percent entry and NumberElements; en_US lacks a number-pattern override | The installed English percent pattern is #,##0%, with decimal '.', grouping ',', percent '%' and no displayed fraction digits. The en_US resource inherits it. It formats a fraction as a percentage: 0 → 0%, 0.44 → 44%, 0.45 → 45%, 1 → 100%, 12.34 → 1,234%. These are data-derived expectations, not results from executing the original library in C2d. |
| C2-LOCALE-13 | BINARY | UI-C2D-LOCALE-PERCENT | ToPercent(value) passes a numeric argument through the current language's percent formatter and returns one string. Apply the locale's multiplier, grouping and percent pattern, not an integer followed by '%'. Return text can then be passed as an argument to the caller's localized slider label. Rounding ties, invalid/nonfinite arguments and general coercion remain rule 18. |
| C2-LOCALE-14 | BINARY | UI-C2D-LOCALE-LANGUAGES | GetSupportedLanguages() returns one dense, one-based array of records containing Type and DisplayName strings. GetCurrentLanguage() returns one record with these same two fields for the active localization language. The list is the initialized language registry's enumeration, not every Language_* table, a sorted ISO-language catalog, or all languages supported by the host system. ID, TableName and font metadata are not returned record fields. Multi-language order is not established by the single-language profile. |
| C2-LOCALE-15 | BINARY | UI-C2D-LOCALE-SPOKEN | GetSupportedSpokenLanguages() reads Type, DisplayName and Path from Localization.SpokenLanguages and returns one dense, one-based array of records with those three string fields, in query enumeration order (no sorting clause). GetCurrentSpokenLanguage() reads AudioLanguage and returns one matching record with those three fields; no matching row yields zero results. It does not silently choose an arbitrary available language. |
| C2-LOCALE-16 | DATA | `user:cache/Localization-Merged.db`, Languages/SpokenLanguages/LanguagePriorities; `user:config.ini`, Language and AudioLanguage; `game:Assets/Gameplay/XML/NewText/English.xml`, Languages/SpokenLanguages rows | On the inspected install the language table contains only Type=en_US, Name=English, TableName=Language_en_US; the spoken table contains only Type=en_US, DisplayName=English, Path=English. Both selected INI types are en_US. Thus the declared C2d profile lists [{Type:en_US,DisplayName:English}] and [{Type:en_US,DisplayName:English,Path:English}], with corresponding current records. Other Language_* text tables do not add supported list entries. This refreshed cache identity differs from C3c and must not silently overwrite an older pinned profile. |
| C2-LOCALE-17 | BINARY | UI-C2D-LOCALE-WHITESPACE | IsNilOrWhitespace(value) returns one boolean. Missing/nil and empty text are true; for valid UTF-8 a nonempty string is true only if every decoded character is in the examined whitespace set: U+0009–000D, U+0020, U+0085, U+00A0, U+1680, U+180E, U+2000–200A, U+2028–2029, U+202F, U+205F, U+3000. Other text is false. This is the installed library's set, not the current Unicode version of an unrelated host library. |
| C2-LOCALE-18 | UNKNOWN | MEASURE-C2D-LOCALE | Live active registry/cache correspondence, multi-language list order, locale switching and persistence, malformed text, embedded NUL, non-ASCII case expansions/contextual mappings, percent rounding ties and collation edge cases remain unmeasured. Later Astra should record active Type/DisplayName, full arrays and database/resource hashes before Options, then a labelled matrix of Compare antisymmetry/equality, composed/decomposed accents, ß/SS, dotted I, whitespace, format tokens and percent ties. Do not run the original DLL or change the owner's language in this task. |

The computational vectors are bounded consequences of these rules. They do
not constitute a comprehensive ICU conformance suite. Font selection,
shaping and line wrapping remain C2-TEXT responsibilities.


## C4o addendum — shared formatter route and key-aware case arguments

[C4o Locale bridge](c4o-locale.md) supplies the exact ToNumber-to-CL7 route and the reached textkey/hotkey contracts. Its UI-C4O-LOCALE-ARGS/CASE static derivation supersedes only the blanket literal-only phrase in C2-LOCALE-11: the native parameter evaluator can resolve a string argument as a localization key before upper/lower transformation. Existing plain ASCII examples remain intact. CL7 currently lacks upper/lower/percent/currency/roman/spellout/ordinal transforms; formatter identity is not proof that those modes are implemented. Remaining Unicode/rounding/localization edges stay named UNKNOWNs. No inherited vector was changed.
