# A6 r5 world measurements — BLOCKED

ANALYST 14a, 19 October 2026. **No game launch, no r5 capture, no measured Z (0/7),
no raster table, camera or strategic frame.** Machine-readable record:
[r5-a6-world-measurements.json](r5-a6-world-measurements.json). C5o handoff:
[r5-a6-handoff.md](r5-a6-handoff.md).

The mandatory Computer Use gate failed before B1: this session's `cua_repl` has
native APIs disabled, `cua.getState()` returned no native apps, and
`cua.listWindows()` returned **`cua.listWindows is not a function`**. There is no
separate `list_windows`/`node_repl` tool in the available inventory. The bundled
computer-use skill was read; its standalone Sky session entry point is unavailable.
No alternate UI automation or helper protocol was attempted. Brief-r2 explicitly
requires immediate BLOCKED on this gate failure. The r5 foreground permission is
understood and did not cause this stop; no further permission is needed.

First action: 2026-10-18 22:15:59 UTC / 19 October 01:15:59 Moscow. The 4.5-hour
deadline was 02:45:59 UTC / 05:45:59 Moscow. Stop was due to the gate, not budget.
Deviation: discovery, clock and required skill reads preceded the failed native
window-inventory call; no game action preceded it. No external-input pauses,
firewall prompts, gate waits, launches, replays, probes or listening sockets.

## C1 — seven plot centres

All raw16 and binary32 Z values are **null / NOT MEASURED**. These indices and XY
are inherited analytical targets from C6j, not observations from a GPU resource.

| Plot | Grid | Model raster index | raw16 | Z |
|---|---|---|---|---|
| Rome | 65,33 | 4319,2240 | null | null |
| east | 66,33 | 4383,2240 | null | null |
| northeast forest | 66,34 | 4351,2304 | null | null |
| northwest hill | 65,34 | 4287,2304 | null | null |
| west | 64,33 | 4255,2240 | null | null |
| southwest coast | 65,32 | 4287,2176 | null | null |
| southeast coast | 66,32 | 4351,2176 | null | null |

The derivation chain stops before resource identification: no capture → no
resource/texel/vertex → no composed raw16 → no measured Z. C6h's analytical XY
tolerance remains 0.003; it is not an uncertainty bound on an observed height.
Neither terrain/seabed nor visual water Z was observed. The hover plane Z=12 and
uncovered-sample raw16=15423 cannot populate any named plot.

## C2 — raster

NOT RUN. Dimensions, format and decoded raw16 hash are null; 0/19,588 samples.
There is no full table or systematic sample to deliver. No resource, shader,
vertex, constant-buffer, SRV, sampler or RTV states were observed.

## C3 — camera and Rome banner

NOT RUN. View, projection, viewport, near/far/FOV, banner UI coordinates and world
anchor are unknown. No comparison with C1 is possible. The source models and
constructor defaults are not a loaded native camera measurement.

## C4 — repeatability

**NOT RUN.** Neither load took place; B6 was skipped because the initial gate
failed, not because fewer than 60 minutes remained. No resource hashes to compare.

## C5 — strategic view and twelve C6i proposals

NOT RUN. No strategic frame, decoded texture hashes, geometry, layer ordering or
camera. No `3d/r5-a6-c6i-measurements.md` is emitted because C5 was not reached.
Part A is also NOT RUN under the mandatory stop. The r3 BC1 probe is unchanged
and was not rerun; it does not qualify terrain or the native main-menu pipeline.

## Provenance and acceptance

Save, exe and compiled-library file hashes were checked during r5 and match C6j;
the full hashes are in the JSON. This proves file identity, not a loaded state.
No rules are resolved, no new MEASURED vectors exist, and no context is completed.
The isolated `a6` suite checks this blocked report and rejects invented heights,
captures and resolution claims. Its PASS is report integrity only. All 16
inherited suite inventories remain intact; validation results are in the status.

C6h/C6j receive append-only addenda. C5p's load/turn producer findings remain
unchanged; the queue drain point stays UNKNOWN and is outside this capture task.
The only launch route for a later enabled session remains the approved Full-HD
scale-1 wrapper, with child hooking and resource references enabled. `EnableTuner`
and all configuration files remain unchanged; a Lua sweep is unavailable here.
