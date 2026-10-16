# CL11 case qualification

The implementation uses the official Unicode 5.1.0 UCD. Every downloaded URL
and SHA-256 was written to the requested pipeline status before parsing; the
committed `ucd-manifest.json` retains those identities. Downloads and candidate
receipts live in `E:/civ5-cl11-20261016/ucd`.

All 33 C7c vectors were evaluated against 5.0, 5.1, 5.2, 6.0, 6.1, 6.2, 6.3,
7.0, 8.0 and 11.0. Versions 5.1 through 7.0 fit all 33. Version 5.0 fails capital
sharp-s; 8.0 fails the Cherokee-small identity; 11.0 also fails Mtavruli identity.
5.1 is the earliest fitting candidate. This selection is bounded by the supplied
vectors, not proof of the original embedded table's unique version or exhaustive
equivalence. No original executable, Firaxis binary, or analyst artifact was read.

`generate_case.py` verifies the recorded download hashes, reads UnicodeData,
SpecialCasing, DerivedCoreProperties, PropList and WordBreakProperty, and emits
`host/cl11_case_data.h` (114167 bytes). For pre-5.2 data it derives Cased and
Case_Ignorable from that version's own properties. It never calls the Python
runtime's Unicode case/category functions. CaseFolding is unnecessary for
uppercase/lowercase; these are not case-fold operations.

The native formatter and attached Locale provider use the same case mapper:
strict UTF-8 -> UTF-16 -> contextual/full mapping -> UTF-8. Contexts use the
original input and linear passes; no normalization occurs. Old mode behavior
and CL10's missing-argument policy are retained. Invalid UTF-8, embedded NUL and
input/output beyond 1 MiB refuse. The existing loaded dictionary/formatter is
en_US. General dictionary or locale switching is not added by this task.

`cases.py --name cases-03` passes all 33 C7c vectors through the native formatter,
21 additional explicit cases, all generated case-mapping entries in eight
locale/direction corpora, attached Lua/public ABI root-locale paths, Unicode at
the actual first T128 pending decision, and 35 refusal cases. Exit 0 is required.
Non-en_US formatter tests use the opt-in `Civ5CL11CaseProbe` scoped locale
(`CIV5_CL11_CASE_LAB=1`); it does not replace the dictionary or expose a client
locale-switch service. The disabled lab refuses. The same core continues to use
en_US after the scoped tests.

Earlier attempts are retained: cases-01 failed because the lab read a stale
CRT environment; cases-02 passed its assertions but failed at process shutdown
because the harness retained an extra gamecore DLL reference. The lab now reads
the process environment and the harness borrows the already-loaded module handle.
Neither failed process is counted as PASS.

The rebuilt final bundle repeats this qualification in `cases-final-v2`, exit 0:
33/33 vectors, 21 explicit additions, eight table corpora, 37 Lua checks and
35 refusals. It also verifies that the disabled ModProperties fault lab refuses.
`final-native-processes-v2.json` records the process exit; the final evidence
and regression ledger identify the exact rebuilt binaries.
