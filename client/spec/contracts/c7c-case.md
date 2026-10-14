# C7-CASE — Full Unicode casing through the installed formatter

ANALYST C7c under 14a; implementers consume client/spec only. Computational family.

The bounded rules below extend the inherited families. Every resolved group has at least three distinct stimuli; UNKNOWN is never a passing vector. P2 viewport/scale is a schema envelope, not pixel acceptance. Native behavior is derived, not executed; source spelling is not a substitute for current core legality. Read [C7c contract](../c7c-contract.md), [provenance](../c7c-provenance.md) and [unresolved proposals](../c7c-unresolved.md).

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C7-CASE-01 | BINARY | UI-C7C-CASE-ROUTE; UI-C4O-LOCALE-CASE | ToUpper/ToLower route one checked string through literal {1: upper}/{1: lower}, form1. String argument resolves a matching current-language key first. Use active formatter locale, not OS locale; preserve full UTF8 result length. |
| C7-CASE-02 | BINARY | UI-C7C-CASE-TABLES; UI-C7C-CASE-ROUTE | Embedded ICU simple mappings include Cyrillic, Ё and Latin accents. Casing does not normalize composed/decomposed sequences; combining marks remain unless an explicit locale/context rule changes them. |
| C7-CASE-03 | BINARY | UI-C7C-CASE-TABLES; UI-C7C-CASE-UPPER | Full uppercase can expand one codepoint to multiple codepoints. Use full mapping, not simple one-to-one uppercase or fixed input-length allocation. Lowercase capital sharp-s maps to small sharp-s. |
| C7-CASE-04 | BINARY | UI-C7C-CASE-LOWER; UI-C7C-CASE-CONTEXT | Greek capital Sigma becomes final sigma only when a cased character precedes and no cased character follows, skipping case-ignorable characters. Otherwise normal sigma. Cased/context properties are from the embedded table, not arbitrary modern Unicode data. |
| C7-CASE-05 | BINARY | UI-C7C-CASE-LOCALE; UI-C7C-CASE-LOWER; UI-C7C-CASE-UPPER | tr/tur/az/aze language class: upper i=>dotted I; lower dotted I=>i; lower ASCII I=>dotless i unless Before_Dot. Remove combining dot above After_I. Root lower dotted I expands i+dot. Language-code parsing is case-insensitive with locale suffix boundary. |
| C7-CASE-06 | BINARY | UI-C7C-CASE-LOCALE; UI-C7C-CASE-CONTEXT | lt/lit class adds dot above when lowercasing I/J/I-ogonek with a following above accent; accented capital I grave/acute/tilde expands to i+dot+accent. Upper removes dot above after Soft_Dotted. Context scanning stops at blocking combining classes as defined by embedded ICU. |
| C7-CASE-07 | BINARY | UI-C7C-CASE-TABLES | Supplementary UTF16 pairs participate in mapping; verified Deseret letters differ by40 codepoints. Uncased Chinese/emoji and newer Mtavruli/Cherokee-small codepoints absent from this embedded table remain unchanged. Do not substitute the host language Unicode version. |
| C7-CASE-99 | UNKNOWN | Q-C7C-CASE; CL-C4O-CASE | Malformed UTF8, embedded NUL, arbitrary locales/locale switching, all Unicode table differences and actual CL9 formatter equivalence are not certified by these bounded examples. Later record exact input/output UTF8 bytes, locale, text-key resolution and formatter/DB hashes; do not call Windows casing as a substitute. |
