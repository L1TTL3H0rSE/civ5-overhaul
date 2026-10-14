# C7-SAVEAUTO — Native autosave policy and private M4 checkpoint policy

ANALYST C7c under 14a; implementers consume client/spec only. Computational family.

The bounded rules below extend the inherited families. Every resolved group has at least three distinct stimuli; UNKNOWN is never a passing vector. P2 viewport/scale is a schema envelope, not pixel acceptance. Native behavior is derived, not executed; source spelling is not a substitute for current core legality. Read [C7c contract](../c7c-contract.md), [provenance](../c7c-provenance.md) and [unresolved proposals](../c7c-unresolved.md).

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C7-SAVEAUTO-01 | BINARY | UI-C5C-SAVELOAD/AutoCadence; C7-AUTOSAVE-01 | Bounded nonnegative turn/positive nonoverflowing interval: ordinary SP requires enabled, nonzero interval, no PBEM and absoluteTurn%interval==0. Initial bypasses those ordinary gates. Native request eligibility is not private checkpoint eligibility. |
| C7-SAVEAUTO-02 | BINARY | UI-C5C-SAVELOAD/AutoName; C7-AUTOSAVE-02 | Concatenate phase prefix, DLL-provided save calendar text and .Civ5Save. Initial wins over post; do not use host date or leader name. The supplied date string isolates concatenation, not calendar-format compatibility. |
| C7-SAVEAUTO-03 | BINARY | UI-C5C-SAVELOAD/AutoRetention; C7-AUTOSAVE-03 | Eligible noninitial native save computes old=current-interval*kept; delete only old>0 in same phase before writing. Missing file or changed cadence does not trigger global count-based cleanup. Overflow/negative settings excluded. |
| C7-SAVEAUTO-04 | BINARY | UI-C5C-SAVELOAD/InitialRotation; C7-AUTOSAVE-04 | Initial rotation deletes prev matches 0ldAutoSave*, copies current AutoSave* to prev as 0ld+basename with overwrite, deletes current matches, then writes Initial. Original copy failures do not create an atomic-success gate. |
| C7-SAVEAUTO-05 | CORPUS-public | vp/CvGame.cpp:1037,1664,8673-8676; vp/CvPlayer.cpp:33713-33718 | SP first-alive-player deactivation requests Post; examined regular Pre request is network-only. Initial request is its own initialization route. These labels do not prove a completed human return. |
| C7-SAVEAUTO-06 | DATA | profile/config.ini; m4-ten-turns-contract.md; C7-SAVE-10 | Current config2/20; private M4-P1 publishes at healthy completed rounds2,4,6,8,10 from H130, not native Post time. Retain <=20 private autos only after successful publication; preserve previous good checkpoint on failure. |
| C7-SAVEAUTO-99 | UNKNOWN | Q-C5C-AUTO-IO; Q-C7C-SAVE-FAILURE | Original filesystem outcomes/partial-copy errors and malformed settings remain unmeasured. Later private-profile inventory/hashes before and after bounded native cadence scenarios, separately comparing M4 private publication. |
