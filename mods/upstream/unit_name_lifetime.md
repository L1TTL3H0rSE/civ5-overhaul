# Fix the lifetime of unique unit-name strings

Target: Community-Patch-DLL Release-5.4.6 (`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`).
Patch: `host/vp_unit_name_lifetime.patch`. Local PR text; nothing submitted upstream.

`CvUnitEntry::GetUnitNames` returns a pointer into a temporary `CvString`. In
`m_paszUnitNames ? m_paszUnitNames[i] : NULL`, the conditional has class type;
conversion to `const char*` exposes the temporary's buffer, and destruction occurs
before the caller can copy the name. Short strings likewise belong to the destroyed
temporary. The absent-table arm also produces a temporary instead of a null pointer.

Keep both conditional arms pointer-typed:

```diff
-return (m_paszUnitNames) ? m_paszUnitNames[i] : NULL;
+return (m_paszUnitNames) ? m_paszUnitNames[i].c_str() : NULL;
```

The table entry remains the owner. All six current caller sites immediately copy
the result. Bounds checks and signature stay unchanged. No allocation, string repair,
gameplay formula, layout, or serialization changes are introduced.

R9 measured the cause on the AMD64 engine: the table's intact buffer and the temporary
buffer had different addresses; `RtlFreeHeap` freed the temporary before the getter
returned it. The consumer's `std::string::_Copy` reused that freed address and wrote
a leading NUL. `stripSpecialCharacters` then removed the NUL, leaving `XT_KEY_...`.
This happened before Localization and was not caused by the adapter or its journal.
R9 observed 51 truncated Lookups in 3 of 13 unfixed fresh 50-turn processes, zero in
13 fixed processes, and two equal complete fixed journals. These are prior AMD64
results in `stand/evidence/r9-name-key.json`, not new V3 x64 runs.

V3 verification on I386/x86, LLVM19 Release, 43 civilizations:

- Exact production getter body compiled with the real `CvString`: V2 FAIL, V3 PASS
  for table-pointer identity with one-byte, short and long strings, plus absent-table
  NULL behavior. The probe does not dereference the dangling pointer.
- Three fresh processes per DLL on a bounded new-game fixture. On turn one, each
  creates three real Venetian merchants and calls each name getter three times.
  A private test host records actual `Localization::Lookup` inputs and forwards to
  the original Firaxis library unchanged. V2 truncated counts: **0, 3, 0**; V3:
  **0, 0, 0**. All 27 V3 merchant-name Lookups are intact, and all nine generated
  names belong to the database's 12-entry name table. V2 has a one-byte serialized
  size discrepancy; V3 snapshots repeat. This instrumented sample is not a frequency
  estimate for the original game client. A retained preliminary V2 triple had two
  empty-name assertion failures and truncated counts 3, 0, 3; it is not counted as
  acceptance. The native ownership control establishes the cause independently.
- V2's unchanged eight-scenario expectations: three batch and three Rust sessions
  each (48 x86 engine processes), plus 14 full/final diagnostic processes, PASS.
  All 4815 retained V2 candidate checkpoints across 85 comparisons match
  on the nine semantic paths; 250 retained command/gameplay journals are byte-identical.
  Raw map/support/player repeatability passes without the stock-map exception.
- Three additional Austria imports retain active team flags and write zero for
  `m_abHasMet[64..79]` for all 64 teams. Spain and Rome trait-cache repairs pass
  three fresh save/load pairs each (12 processes), preserving saved yield arrays.
- The five x86 patches reconstruct the candidate tree. All nine tracked x64 patches
  apply in the established order. No new x64 build or original-client launch.

Install candidate SHA256: `4e861bb0b31298ed325902d7437535fdb715d7e5fda1b2fd5949c5be9dc43d37`.
VP commit: `8b854145820fb2317dd708da78350f06d9eb37dd`. Its sole tracked source difference from
V2 `fc377593` is `CvUnitClasses.cpp`; the generated build-version marker changes
with the commit. Evidence and exact commands: `stand/evidence/v3-name-lifetime.json`,
`v3-build.json`, `v3-apply-check.json`, and the hash inventories in `v3-inputs.zip`.

Existing saves require no migration and are not rewritten by this change. Already
corrupted saved names are not repaired; newly generated names no longer copy this
dangling buffer. Full game/team raw determinism and multiplayer are outside this
verification. Candidate not installed by V3; independent acceptance remains with Fable.
