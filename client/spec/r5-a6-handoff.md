# A6 r5 → C5o / C6k / CL19+ handoff

**Run 5c PARTIAL: two D1 memory dumps and an idle PNG; zero GPU captures.**
Both approved RenderDoc routes with ref-all OFF crashed while completing the
load. Their dialogs were closed through OK; exit codes were `0xE06D7363` and
`0xC0000005`. The intervening unhooked run completed Back/REFUSE, settled at
**T129 / 775 BC**, produced the two dumps and PNG, visited strategic view and
exited normally without saving (code 0). All associated game/launcher/capture
processes have ended. [Report](r5-a6-world-measurements.md) and
[JSON](r5-a6-world-measurements.json) replace the run-5/5b artifacts in place.

For C5o, keep decision 130 exactly: a complete loaded basis supplies C6h analytical
XY and w=1; missing composed height remains null internally and NaN in Lua,
recorded as `UNRESOLVED-Z`. World anchors consuming it stay unprojected and their
subtrees do not draw. An incomplete basis still refuses as before. There is no
r5 plot-centre table to consume and no increase in context completion.

For C6k, the private analyst artifacts are under
`E:/civ5-a6-20261016/analysis/memory/`:

| File | Bytes | SHA256 |
|---|---:|---|
| r5c-T128-idle-1.dmp | 2976301356 | `196b9e0bcb541dc42cb5c18c47fb6566fa0047cda289f05b955bc13072535412` |
| r5c-T128-idle-2.dmp | 2977609132 | `7e0896e93318acbaddf78bd1bb6c45cb6916b686d0e7448285c25f25fcf28d82` |

The requested filenames contain T128; the observed idle HUD was T129. Preserve
that qualification. Adjacent private JSON records contain complete module/base
lists, timestamps and main-thread samples. Required listed names include
CivilizationV_DX11.exe, CvGameCore_Expansion2.dll and d3dx9_42.dll; no separately
named terrain/granny DLL was found. A6 only wrote/hashed the dumps and listed
modules: no height raster, protected placement code, camera getter or queue was
analysed. Decision 139 makes these analyst inputs; raw dumps, addresses, code,
textures and shaders must not be passed to client implementers or put in git.

A later qualified table must bind each centre to its save/exe/library identities,
actual phase and resource/raster sample, with exact binary32 Z. Use C6j storage
rules and demonstrate the composed raster's identity/mapping. For a composed
raw16 sample, C6-WORLDZ-15 is the ordered conversion
`f32(f32(raw16 * f32(1/255)) * f32(0.2))`. A GPU vertex must independently be
shown to represent the named plot centre and terrain/seabed. Use C6h basis/C6j
model indices only as analytical targets; 15423 alone is not resource proof.

A qualified table supplies Z only at its recorded plot centres. Off-centre
anchors and terrain picking require a full raster and qualified mapping;
visual water is separate. Missing samples retain UNRESOLVED-Z, never constant
12/15423/piece-height substitutions. Two dumps of the same load do not establish
second-load repeatability. Camera and banner projection require same-state
measurements. C5p event-queue drain timing remains UNKNOWN.

For CL19+, **run-5c GPU capture hashes: none**. The historical r4 diagnostic
capture `4b8520c5dc0e38383848732d4fd084dd18d3fa1310f9867ae2cfc46a2e6268d1`
is documented in r4-a6-gpu-measurements.json as an ordinary main-menu frame;
it is not a terrain-height or M3 event-order source. The unhooked idle PNG
hash is `23ae776e190e24afd6212701a7884ccac4837b0cb5eb704f5d9cf082dcf145cf`,
for phase/layout reference only. No usable world capture is handed off.

All 17 suites and all 17 self-tests PASS: 5,285 inherited vectors unchanged.
The `a6` suite rejects 23 corrupted reports and checks artifact identities and
seven null heights; **zero measured world vectors**, no native conformance.
Measured-vector replacement remains unfulfilled because no qualifying source
was obtained. No replay or BC1 probe was run. The authorized retry chain ended
after the direct fallback; Part A/B6/C1–C5 were not attempted afterward.

Post-exit audit: 63 saves, two game-written automatic saves changed, no additions
or deletions; reference save and protected INI/launcher hashes unchanged. Nothing
restored. See report/JSON for drift hashes. Local commits only; no push/merge.
