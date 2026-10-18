# A6 r5 world measurements — run 5b BLOCKED

ANALYST 14a, 19 October 2026. **Computer Use and D3D11 attachment succeeded; the
original game crashed during T128 load completion, before the first GPU capture.**
Seven measured heights: **0/7**. Raster, camera, banner and strategic view remain
unmeasured. This replaces the run-5 preflight failure in place; file names retain
`r5-`. [JSON](r5-a6-world-measurements.json), [C5o handoff](r5-a6-handoff.md).

## Run and stop evidence

First action: tool inventory inspection at 22:36:41 UTC on 18 October / 01:36:41
Moscow on 19 October. `mcp__node_repl__js` was present; the skill's `@oai/sky`
import and `sky.list_windows()` succeeded (two windows). No cua fallback needed.
The deadline was 03:06:41 UTC / 06:06:41 Moscow. The crash stop, not budget, ended
capture work. No external-input pause, firewall prompt or memory/disk wait.

The approved scale-1 wrapper started `CivilizationV_DX11.exe` at
22:38:04.997570 UTC under RenderDoc with child hooking and reference-all-resources
ON, validation and callstacks OFF. Target control and overlay confirmed D3D11.
Desktop 1920x1080; client 1914x1051, origin (3,26), DPI 96. The game was activated
without moving, resizing, minimizing or closing other windows. The launch gate
passed at 12,884.375 MiB free commit. The standalone qrenderdoc controller had
Python_DebugEnabled=false and no observed listening socket; no probe ran.

Route: Mods -> Next -> Single Player -> Load Game -> verified
`m2ref-T128-613bc25e`. Load was clicked between 22:40:39 and 22:40:44.143163 UTC.
The loading screen then exposed a faint world behind it and the
**Continue Your Journey** button, with a **Game Crash** modal in front. Continue
was never clicked; France, Back, Venice and Refuse were not reached. No capture
was triggered and no run-5b RDC exists. This is not an idle HUD frame.

The crash dialog reports **0xC0000005 (Access Violation)** at local
**01:41:21**, approximately 196 seconds after game start. The first read-only
window sample containing the modal is 22:41:26.479576 UTC; the first screenshot
showing it is 22:41:27.941033 UTC. Its saved PNG SHA256 is
`884b96b1f5f26a16ea505133bdec7faf38da4c5a4d25c8176bf67263cecbd080` (private E:).
The game's own minidump was created; its contents were not read. Exception code
is not process exit code: the game remains in its crash dialog, so exit code and
exit timing are unavailable. Normal exit **NO**. No crash dismissal, kill,
restart, option change or alternative launch was attempted. The standalone
target controller shut down cooperatively at 22:42:02.100847 UTC; launcher and
renderdoccmd remain associated with the resident game.

The dialog reports 51,336 KiB total free virtual address space and a largest
free block of 1,228 KiB. These are diagnostic observations, **not a proven crash
cause**. System free commit at 22:42:02 was 7,143.76 MiB. No claim that system
commit exhaustion or RenderDoc caused the access violation follows.

Procedural note: the last pre-input metadata sample already listed Game Crash,
but the automated guard checked process identity and last-input tick only. One
click on the game's title bar parked the pointer outside the client before the
returned screenshot was inspected. No world or crash-dialog control was clicked.
All further input stopped when the crash was recognized. Future guards must
reject a newly appeared modal before acting on a prior screenshot.

## C1 — seven plot centres

All raw16 and binary32 Z values are **null / NOT MEASURED**. These are inherited
C6j analytical targets; no GPU resource was identified.

| Plot | Grid | Model raster index | raw16 | Z |
|---|---|---|---|---|
| Rome | 65,33 | 4319,2240 | null | null |
| east | 66,33 | 4383,2240 | null | null |
| northeast forest | 66,34 | 4351,2304 | null | null |
| northwest hill | 65,34 | 4287,2304 | null | null |
| west | 64,33 | 4255,2240 | null | null |
| southwest coast | 65,32 | 4287,2176 | null | null |
| southeast coast | 66,32 | 4351,2176 | null | null |

No capture -> no resource/texel/vertex -> no composed raw16 -> no measured Z.
The analytical XY tolerance remains 0.003; no measured-height uncertainty can
be assigned. Terrain/seabed, visual water and the hover plane remain distinct.
Neither 12 nor 15423 nor a piece height may fill a named plot.

## C2 — raster

NOT RUN; 0/19,588 samples, no full table or systematic sample. Dimensions,
format and decoded hash remain null. No shader, input layout, buffer, constants,
SRV, sampler or RTV state was extracted. No replay process was started.

## C3 — camera and Rome banner

NOT RUN. View, projection, near/far/FOV and banner anchor remain unknown.
The observed client rectangle is not a captured renderer viewport or camera.
No C1 comparison or loaded basis precision measurement is available.

## C4 — repeatability

**NOT RUN.** The first load crashed before B1 capture; B6 was prohibited by the
crash stop, not skipped for lack of 60 minutes. No resource hashes to compare.

## C5 — strategic view and twelve C6i proposals

NOT RUN. No strategic-view toggle or frame. No r5 C6i file because C5 was not
reached. Part A NOT RUN. The r3 BC1 probe is unchanged and was not rerun.

## Integrity and acceptance

Before launch and at the 22:42:36 UTC crash-state snapshot, all 63 saves match
Fable's manifest and every protected ini/launcher/wrapper hash is identical.
This is not an after-exit audit. The game created its own crash log/minidump;
nothing was restored or changed by the analyst. Save/exe/library identities in
the JSON were verified in this run. Tuner remains disabled; no Lua sweep.

No rules resolved, no context completed, zero measured vectors. The `a6` suite
continues to check report integrity because no measurements exist; it now
requires successful Computer Use plus the actual load crash and rejects invented
measurements. It cannot honestly be replaced by measured vectors in this run.
All inherited suites remain intact; current validation results are in the status.
C6h/C6j run-5 addenda are replaced in place, leaving earlier rule text unchanged.
C5p's queue drain remains UNKNOWN and outside this task.
