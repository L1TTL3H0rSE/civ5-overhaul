# C4l unresolved boundaries and measurement proposals

**STATUS: PARTIAL. ANALYST under 14a; implementers receive `client/spec` only.**
There are **46 resolved rule groups and eight UNKNOWN groups**. The exact
32-row frontier is retained in [c4l-context-outcomes.json](c4l-context-outcomes.json).
Its **22 contract-covered** rows are recorded-cause dispositions, including
two correctly deferred contexts. They are not 22 newly completed lifecycles.
All C4l client/game/engine execution is **NOT RUN**.

## Eight UNKNOWN rule groups

| Rule / proposal | Established | Remaining evidence and acceptance condition |
|---|---|---|
| C4-RICHTEXT-09; MEASURE-C4C-INLINE; MEASURE-C4C-TEXTBUTTON; MEASURE-C4L-TEXT-EDGE | Bounded bitmap grammar, omitted tokens, 224 icon mappings, mixed-run advances/wrap/truncation and retained GetText. | In one later authorized owner run, record final text, actual selected main/icon font and texture hashes, font metrics, wrap/truncate/leading settings, logical line/run geometry, tint/state and pixels for Civilopedia, DeclareWarPopup, MilitaryOverview, ReligionOverview and LeagueSplash. Compare geometry before compositing. Separately qualify ReduceOnTruncate, non-bitmap fonts, Unicode lookbehind and malformed syntax through safe bounded cases or further static analysis; do not probe unsafe reads. |
| C4-WORLDHUD-09; A6-C6C-BASE/CAMERA; MEASURE-C4L-WORLD-BASIS | Grid/hex orientation path, supplied-basis native XY/height arithmetic, C6 anchor composition and Z independence in strategic view. | Supply loaded orientation and three noncollinear GridToWorld samples, paired artwork/world calibration, raster dimensions/stride/scales and relevant terrain samples from the same map/view phase. Verify round trips and CityBanner/UnitFlag anchors. Keep the declared C6 camera label until actual load/first-active/first-strategic pan/zoom is known. Context 7 remains unresolved; contexts 2/6 can encounter this after their recorded causes are fixed. |
| C4-WORLDHUD-10; A6-C6E-PICK; MEASURE-C4L-WORLD-3D | Strategic normalized-cursor conversion and raw rejected hover winner are statically traced; coordinates are stored before event posting. | Capture actual window-to-renderer input and delivery at a shared midpoint, one representable step either side, X seam, outside-Y point and HUD-owned input. For 3D, additionally capture view/projection/world matrices, viewport/depth, terrain raycast/height and clipping/occlusion. D3DX projection is a different branch from the C6 orthographic equation. |
| C4-GAMEEVENTS-11; MEASURE-C4L-GAMEEVENTS-ORDER; MEASURE-C4L-LUA-ROUNDING; MEASURE-C4G-EVENT-PHASE | Context-local wrappers share a named bus; ordinary dense-list iteration, protected errors, no early exit, return arity, float32 accumulation and native handled/seed behavior are contracted. | In the same retained Lua runtime, record wrapper identities/visit order, GC, add/remove during dispatch, nested hooks, sparse/nonfunction/yield cases, callback errors and native handled/output values. For fractional integer conversion, record the active x87 rounding mode and installed Lua DLL identity. Integral nonoverflowing vectors do not decide fractional rounding. Exact engine emission phases still belong to CL. |
| C4-SPSESSION-04; MEASURE-C4L-SESSION-PROFILE; CL-C4G-PREGAME | Reset/wait predicate, 64 kicked flags and explicit one-participant SP outcomes; public loaded victory-vector lookup. | Bind real session initialization and membership/exclusions at load, then reset/start/stop/kick transitions. Export the same engine session's loaded PreGame identity and victory vector. Qualify MP/disconnect/hotjoin separately. A missing state provider is not false, and AI/player-slot count is not network membership. |
| C4-UNITICONS-05; MEASURE-C4L-UNIT-ART-ERA; A6-C6E-UNITS | No-era owner-art lookup, SQL-null defaults and portrait/flag fallback for types 0/83. | Qualify era-varying art, minor/invalid owner, missing fallback art and embark/other selection routes with identified owner/era/provider inputs and DATA rows. The supplied `_EURO`/`_MED`/`_ASIA` cases do not identify player 0's civilization. |
| C4-LIFECYCLE-05; C4i-DEFERRED-CONTEXTS; MEASURE-C4L-DEFERRED-ACTIVATION | Replay and Touch Help source-owned show paths and once-per-live-generation construction. | Reach Replay with real replay prerequisites and Touch Help in an eligible touch session. Record construction, init, show/hide and descendant errors. Hidden ordinary HUD children remain NOT RUN. Do not silently force desktop touch state or eager-load a hidden child to increase the completion count. |
| C4-LIFECYCLE-08; MEASURE-C4J-ACTIVATION; MEASURE-C4J-INCLUDE-SECOND-PASS/ORDER | Successful ordinary owner activation stores the same Modding index for the second pass. SQL reproduction gives 260 ordered Lua entries; GenericPopup has 21 matches and TutorialInclude has two. | Correlate a later native full IncludeFileList with actual activation requests, cache/query plan, loaded packages, matched paths, opened hashes and execution counts. Requalify failed/partial reloads, changed profiles and explicit tutorial modes. The ordinary owner suffix is resolved; unrelated directory-discovery ties and changed-state behavior remain unqualified. |

## Remaining frontier dependencies

These are **UNKNOWN/provider dependencies**, not new passing rule groups.
They account for the ten rows not counted contract-covered, together with
world context 7 above.

| Context IDs / dependency | Required next result |
|---|---|
| 28, 67, 71, 77, 78, 103 — CL-C4G-LOCALIZATION / MEASURE-C4G-LOCALE | Qualified installed-language `textkey`, `ToNumber` patterns `#,##0`, `#,##0.00`, `#,###,###,###`, locale symbols/rounding and positional argument behavior. Keep exact source/hash/line and input/output/error shape. Coordinate through the CL handoff; do not add a generic UI parser and call it native parity. |
| 71 — C4i-DLC04-PAK-MOUNT / MEASURE-C4J-PACKED-PATH | Qualified registration and physical-source selection for `CivSymbolsColor32_DLC_04.dds`. The retained 8,640-byte DenmarkTextures candidate and descriptor declaration establish availability, not a native mounted winner. Its `missing positional argument 2` remains visible separately from rich text. |
| 95 — CL6-LOCALIZATION-FLOAT | Qualify a new exact engine bundle against the actual `City.GetYieldRateTooltip(6)` call from CultureOverview.lua:845 and the float argument path. C4i's pinned-bundle containment remains a named error, never a fabricated tooltip. C4l does not validate concurrent CL7 execution. |
| 104 — CL-C4G-PREGAME plus CL-C4G-LOCALIZATION | Supply shared loaded `ICvPreGame1.isVictory` and qualify the whitespace-prefixed `upper` modifier. The public getter contract alone does not close GameMenu. |
| 118 — CL-C4G-ART-DATA / CL6-02; MEASURE-C4J-ART-MODE/REFRESH | Supply actual member scale/count mode, user UnitVisConfig identity, ordered tables and refresh timing. C4j's 1/1 profile and the distinct float32 0.95/2 initialization parameters do not establish the active owner mode. Apply C4l's label correction independently; it does not provide an ArtInfo service. |

The dynamic-hook contract is resolved for contexts 16/30, but its
**CL-C4G-GAMECORE-SURFACE / ICvEngineScriptSystem1** implementation remains
necessary. UI owns registration/aggregation and control reactions. CL owns
real hook emission, typed arguments, synchronous decisions and the retained
shared script state. A disconnected UI GameEvents table is insufficient.

## Preserved observations outside the 32-row contract count

C4i's T129 OneBounce/ScrollAnim, OpenSaveData/addin descendants, duplicate
tooltip declarations, installed-mod metadata and physical FPK ambiguities
retain their existing proposals. C4l does not count 22 executed addins as 22
complete descendant lifecycles. The fixed-C4i result remains 93/125 complete,
with 1607 PASS / 2 FAIL / 231 NOT RUN of 1840 historical C4 vectors; the two
conflicting art expectations are now explicitly superseded, not rerun.

Owner M2 pixels still need A5/MEASURE-C4A-FRAME/COMPOSITE and the qualified
viewport/camera captures. The task records Astra blocked while Steam is
elevated. These proposals authorize no game/engine launch, elevation bypass,
dynamic REA, live-memory read or installed-data change in this task.


## C4o addendum — later analyst findings

[C4o contract](c4o-contract.md) supplies the exact shared ToNumber route, reached textkey and F10 hotkey behavior, ordinary Button text/color receivers, named-palette misses, era-only unit art and the exact tutorial engine interface. [C4o handoff](c4o-handoff.md) tracks all19 remaining C4m contexts. None of these static/DATA findings certifies a new context run, standalone TextButton bounds, composed terrain height, loaded tutorial state or original-client pixels. IGE text is missing from the pinned localization snapshot; the repair owner is engine database build/activation.
