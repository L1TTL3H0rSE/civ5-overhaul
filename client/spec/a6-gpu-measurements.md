# A6 GPU measurements — run 2 disposition

**BLOCKED before game launch. ANALYST under decision 14a.** No GPU frame was
captured, no RenderDoc replay ran, and no native rendering rule was resolved.
C3h receives `client/spec` only. Private analysis artifacts remain forbidden
to implementers. This document records an unperformed measurement campaign,
not a replacement for the A4b reference or a pixel acceptance result.

## Preflight evidence, 16 October 2026 UTC

The worktree was clean on `codex/A6-r2`, starting at
`b9a7167fa0e712eaeae3bd710d958ee6e8e08f05`. No rebase or branch reset was made.
The requested P2 is client 3834×2120, scale 2, logical 1917×1060.

At 21:13:40 UTC, the existing capture tool's read-only inventory reported
desktop and virtual desktop 1920×1080, system DPI 96. The live graphics ini
had `FullScreen=0`, `WindowResX=1920`, `WindowResY=1080`; the owner's launcher
ini had `scale=2`, `smooth=1`. The requested P2 prerequisite was therefore
not established. Actual game client geometry and effective scale are
**NOT MEASURED**, because no game was launched. Changing graphics settings,
the launcher or the display was outside this run's authorization.

The main checkout's A5 status read during preflight was **run 6**, rather
than the historical run 2 anticipated by this brief. Its SHA256 was
`98e0f6456139086578773a46e5fce40bd5772237e26eba2452c00ce98f8e0115`.
It reports an explicitly overridden scale-1 launch and measured client
1914×1051. That route was not substituted for this run's prescribed launcher
and P2. The permitted direct-x86 fallback requires a failed child-hook
attachment; no attachment was attempted, so that condition did not occur.

Computer Use **works**: importing the bundled `@oai/sky` in Node REPL and
calling `sky.list_windows()` succeeded. However, the literal first-action
requirement was missed: tool discovery and a preliminary BLOCKED status
write preceded that call. The preliminary claim that Computer Use was
unavailable was incorrect and is superseded here. No UI input was issued.
Browser-only `cua_repl` restrictions do not describe the separate Sky runtime.

At 21:13:18 UTC, free disk was C: 117202739200 bytes and E: 445167869952
bytes, above the required gates. Free commit samples were 5819.828125 MiB
at approximately 21:11:29, 5994.5546875 MiB at 21:12:41, and 5896.69921875 MiB at
21:13:18. None admitted a launch. These were preflight observations, not a
completed 60-second admission-wait sequence; after identifying the independent
profile blocker, no game or >1 GiB replay/analysis process was attempted.
The last diagnostic resample was about 36 seconds after the previous one,
shorter than the required 60-second wait cadence; it did not admit a process.

## Per-measure disposition

| ID | Observed GPU values | Rules resolved | Remaining work |
|---|---|---|---|
| MEASURE-C2E-PIPELINE | None; 0/12 observation groups | None | All twelve groups below remain UNKNOWN; all A4c rendering qualifications retained. |
| MEASURE-C2E-BC1 | None; device probe NOT RUN | None | GPU/driver/feature level, BC1 versus CPU-expanded upload, resource/view formats, device decoding/filtering/output precision. |
| MEASURE-C2E-SOURCES | 0 identified textures; total visible texture population UNKNOWN | None | Decoded-mip matching and source hashes; XML/Lua activation, index and font-source questions remain outside any claim of resolution. |
| MEASURE-C2E-CLIP | No menu scissor/viewport observations | None | Real-menu states unobserved; isolated control fixtures expressly NOT RUN. |
| MEASURE-C4A-COMPOSITE | HUD capture NOT RUN | None | World/HUD passes, RTVs, compositing and blend bindings. |
| C6a strategic-view capture | NOT RUN | None | Draws, textures, hex geometry, layer order and camera matrices. |

PIPELINE's reporting denominator is twelve observation groups, not twelve
existing contract rules: (1) shader hashes/replacement groups; (2) input
layout and vertices/UVs; (3) constant buffers; (4) texture/index SRVs;
(5) sampler filter/address/mip/LOD; (6) RGB/alpha blend enable/factors/ops;
(7) write masks; (8) rasterizer/scissor/viewport/sample state; (9) intermediate
RTVs; (10) swapchain format; (11) final composite/gamma-to-Present;
(12) isolated edge and sampling probes. Each remains UNKNOWN.

Capture IDs, sizes, hashes and capture trigger: none. PrintWindow reference
capture and comparison with A4b `a331d009…`: NOT RUN. RenderDoc influence
cannot be assessed. Requested settings (validation/callstacks off, children
and all resources on, overlay off if possible) were **not applied**.
RenderDoc itself was not launched. No shaders, textures or game pixels were
created or added to git.

## A6 measurement addendum

There are **no proposed measured amendments** to existing C2 families and
no new vectors. No rule acquires `MEASURED` provenance or a fabricated capture
ID. Existing rules, references, tolerances and expectations are unchanged.
All twelve C6i proposal groups remain UNKNOWN; see
[the Part C disposition](3d/a6-c6i-measurements.md).

## Ordered handoff to C3h and C6a/C4u

1. C3h must retain existing C2e/C2f qualifications. This run supplies no
   native sampler, blend, gamma, source-selection or BC1 answer to implement.
2. A future analyst run needs the requested P2 available, or an explicit
   revised measurement profile. Recheck disk, free commit, live ini/saves
   and Computer Use immediately before the authorized launcher route.
3. Obtain the settled three-frame M1 series and PrintWindow reference check,
   then publish additive rules with capture-qualified values and independent
   vectors. A different geometry cannot silently inherit P2 acceptance.
4. C3h may consume those qualified spec additions only, then rerun the exact
   M1 reference comparison without fitting unknown pipeline values to pixels.
5. C6a/C4u receive **no new HUD or strategic-view capture**. A5 run 6 reports
   transient T128/NEXT TURN followed by automatic processing and a France
   diplomacy popup, without End Turn input; it did not establish an idle
   human-turn reference. That report is a phase constraint, not an A6
   observation. A future run must stop at a blocking decision rather than
   dismiss it or label a transient frame idle. No strategic-view input was
   sent in A6, and Part C's prerequisite HUD frame does not exist.

## Preservation and validation

The 63-file save manifest SHA256 is
`eceebe8d3b7d98c89041a74b8102c28257e867cbffefb21afcfd9f5f2f88ad15`.
The approved input remains
`613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`.
Before and after this non-launch audit, exactly one file differed from that
manifest: `auto/AutoSave_Post_0128 BC-0800.Civ5Save`, baseline
`678a87a39670b0649c15af0e8959c117857123affbdf6745523334d5d53325a9`, current
`f6fdecab645f2d7ea332c6683f2063be2f5ae2aa182213c84b277a56f5a2078a`.
The latter matches A5's reported final hash. No new/deleted saves and no
before/after A6 save drift were observed. Nothing was restored.

All three game ini files, the launcher, launcher ini and smooth helper had
identical before/after hashes, recorded in the JSON companion. No game,
launcher or RenderDoc processes were present in the process check; ChatGPT
remained running. C7d/CL11 processes and windows were not controlled.

Every requested existing suite and its separate `--self-test` passed:
default/c2 1840, 3d 303, sv 1068, m4 191, c5c 200, c4l 222, c6h 141,
c5e 112, c4o 347, c7c 277, c4q 152, c4s 141, c6i 185 vectors.
These are schema/reference checks, with 58 bounded arithmetic cases in
C6i; they are **not native rendering tests**. No implementation was changed.
