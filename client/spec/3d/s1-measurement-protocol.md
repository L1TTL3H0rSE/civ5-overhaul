# S1 measurement protocol

Purpose: decide the map/unit stack from the same implemented scene and measured
costs, as required by mandate decisions 34/37/54. S1a supplies inputs, contracts
and vectors. S1b builds the C++/D3D11 spike; S1c builds the Bevy/wgpu spike.
The result is a numerical comparison and a recommendation for approval, not an
automatic change to the working M1–M4 stack or a claim of full-map compatibility.

## Eligibility before performance measurement

Freeze the S1a commit and SHA-256 of every specification/vector file, using
canonical UTF-8/LF bytes as in verification.md; game asset hashes use raw bytes. Both
implementers use the identical profile and manifest. Preserve original input
hashes, toolchain versions, lock files, configuration, build commands and
measurement commands. Verify the four FPK container hashes before a campaign;
each renderer hashes the 23 scene payloads during startup. Never alter an
installed asset or create an asset cache inside the installation.

All 303 computational vectors must execute and pass. Separately pass the
scene audit and specified screenshots/poses. A renderer with failed vectors,
different camera/geometry/material settings, substituted assets or unverified
scene acceptance is ineligible for a stack recommendation. Record schema
validation, vector execution, repeatability and visual acceptance separately.

The baseline requires CPU curve sampling and GPU vertex skinning, real GR2/GSD
decoding, the common generated terrain, BC3 uploads and the same simple shader.
Neither stack may use a preconverted glTF/FBX/PNG cache in place of these inputs.
Do not load the original Granny runtime, copy third-party reader code, consume
private analyst scripts or use native executable calls. Sharing static mesh
and texture resources within a renderer is allowed. All 50 heavy-unit palettes
must advance independently and reach the GPU each frame.

Keep the baseline and any optimizations as distinct result columns. Automatic
batching/instancing/culling supplied by the stack is permitted and documented;
geometry/quality/pose equivalence still applies. Record logical and submitted
draws/triangles, culled instances, uploads and pose counts. No distance LOD,
occlusion-only workload removal, baked animation, frame skipping or dynamic
resolution. Animation blending is not exercised by one idle clip and gets no
measured “free feature” credit from this baseline.

## Machine, interference and memory safety

Run sequentially on the same owner-approved Windows machine/GPU/driver/power
profile. Record OS build, CPU, RAM/commit limits, GPU adapter identifier,
driver, monitor refresh, display mode, physical client size, display scale,
compiler/Rust versions, flags, worker counts and background activity. Do not
reuse BV1's old hardware/driver numbers without live verification.

Do not benchmark while the owner is playing or while C3g/C4a/CL2/another build
or render is active. Do not kill their processes or modify power/driver settings
to obtain clean numbers. If contention cannot be removed within the authorized
session, report performance **NOT VALID — interference** and leave the campaign
pending. Report available/contended observations separately, without ranking
the stacks from contended runs.

Before Ghidra or any expected >1 GiB process, use the brief's free-commit gate:

```powershell
(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | ForEach-Object { ($_.CommitLimit - $_.CommittedBytes)/1MB })
```

Require at least 6144 MiB, otherwise record a wait and recheck after 60 seconds.
Never terminate another process to pass the gate. S1a uses MAXMEM=3G for Java;
later implementation briefs retain their own explicit process limits. A gate
pass is a point-in-time observation, not a reservation. No persistent monitor
or profiler process may be left running after a campaign.

## Build, size, dependencies and code burden

Use Release, no validation/debug GPU layers, ordinary optimization enabled,
no fast-math divergence. Record exact options and symbols/LTO state; compare
deployable artifacts separately from debug symbols. Use the same fixed build
parallelism, at most four jobs, and report actual settings. Do not silently
compare a debug Bevy build with an optimized C++ executable.

| Metric | Required procedure |
|---|---|
| Cold artifact build | Three builds in distinct empty **owned** output directories, with source/dependency packages already present. Time configure/codegen/compile/link to successful executable. Empty output does not mean cold OS filesystem cache. No global compiler/Cargo cache deletion. |
| Warm no-op build | Five runs against the completed directory, no changes. Report median/min/max. |
| Warm incremental build | Five runs after a timestamp-only change to the scene implementation translation unit/module, restored afterward. Record the file and rebuilt units; no dependency or lock change. Separate this from no-op time. |
| Download/setup | Record separately from build timing, including official URL, version and SHA-256 in the status **before use**, as §9a requires. Offline cached packages remain identified by lockfile/checksum. |
| Binary size | EXE bytes; required non-OS DLL bytes; total deployable own/dependency artifacts; debug-symbol bytes separately. Do not count owner game assets as distributable package size. |
| Dependency count | Unique resolved build packages, runtime non-OS modules and new dependencies beyond the existing spike. Record Cargo features/lock delta and equivalent C++ linked/loaded libraries, not only direct package declarations. |
| Our code | Added/nonblank source lines by category: import/container, mesh/skeleton/animation, terrain, material/shader, renderer/platform, diagnostics/vector runner. Include shaders and hand-written build glue. Separate new lines from reused in-repo code and changes to it. Exclude generated/third-party code and declarative vector/spec data; report generated volume separately. |
| Total burden | Report both incremental S1 additions and the whole executable's own-code/dependency footprint. Reusing C3/BV1 code is visible, not zero-cost code that disappears from totals. |

Define a nonblank source line as any source line with a non-whitespace character,
including comments. This avoids tool-specific comment stripping. Record file
lists and per-file counts for reproducibility; also report elapsed engineering
hours and unresolved issues, without treating hours from different people as a
controlled performance benchmark.

## Startup and resource timing

Measure five fresh processes per stack/workload/viewport after one discarded
priming run. This is a **warm OS-cache / cold process** metric; a genuine cold
OS-cache startup requires a separately authorized reboot/cold-cache experiment
and must not be faked by deleting shared caches or relabeling these runs.

An external launcher records monotonic process-creation time. The renderer
records asset I/O+hashing, GR2/GSD/map decode, terrain generation, shader/pipeline
creation, GPU upload and first fully ready frame. Report both process-create
to first correct Present and to completion of that frame's GPU fence/query.
An empty window or partially loaded frame does not stop the startup timer.
First-present timing includes engine initialization and shader preparation.

Do not mix container-wide preflight hashing into one stack's startup but not
the other's. Record read bytes, uploaded texture bytes, vertex/index bytes and
per-frame palette bytes. No persistent decoded asset cache for the baseline.
If either stack creates a driver pipeline cache, record it and preserve equal
cache conditions across paired runs; report first-ever pipeline cost separately.

## Frame time, presentation and memory

Required matrix: both **small** and **heavy** at **3834×2120 (P2)** and
1920×1080. The P2 pair is the decision input; 1080p identifies CPU/fill effects.
Use the same physical client area, window/display mode, output format, sample
count and common camera/shader settings. No on-screen timing overlay.

For throughput runs, disable application sleeps, FPS limits and vsync in both.
Request equivalent unthrottled presentation and verify the actual present
mode. Record maximum frames in flight (target two), queue depth and Present
blocking time. If one backend cannot provide an equivalent path, mark
throughput comparison invalid and additionally run both with the same vsync;
do not compare unthrottled GPU work with display-paced frame cadence. Bevy/wgpu's
actual adapter/backend must be logged, never selected silently by a default.

C++ primary backend is D3D11. Bevy primary is the BV1-default wgpu Vulkan path,
explicitly selected and reported; run wgpu D3D12 as a separately labelled
diagnostic when available. This compares deployable stacks, not a claim that
API choice is controlled. A backend change cannot be selected afterward merely
because it produced the better timing; the primary comparison remains frozen.

Warm each run for at least ten wall-clock seconds with complete frames. Measure
at least sixty wall-clock seconds and 1800 complete frames; continue until both
are satisfied. Simulation time remains integer frame/60, independent of wall
time. Use five valid runs per cell, interleaved A-B-B-A / B-A-A-B blocks with
ordering recorded, so thermal/cache/order effects are visible. No other spike
runs concurrently. Repeat an invalid run with its paired counterpart and keep
the invalid log/reason; do not discard merely slow valid runs.

Collect these independently, without a CPU wait for every GPU timestamp:

- CPU animation/pose, scene update/culling, render preparation/submission,
  Present blocking and end-to-end frame interval from a monotonic clock.
- GPU frame work from D3D11 timestamp/disjoint queries and the corresponding
  wgpu timestamp-query feature with its actual timestamp period. Use a delayed
  query ring; validate disjoint/unsupported results. Report GPU NOT AVAILABLE
  when unsupported, never substitute CPU cadence and label it GPU time.
- Per-run p50/p95/p99 and mean for each timing stream, actual frame count,
  frames in flight, total wall time and lost/invalid timestamp counts.
- Process private committed bytes and working set at ready state, steady
  median, and peak from startup through measurement. Sample at 100 ms with a
  bounded helper that exits with the run. Log the sampler's cost/configuration.
- GPU committed/resident allocation or budget telemetry when the platform can
  attribute it to the process; distinguish this from requested resource sizes.
  Report unavailable attribution honestly, and always report owned resource
  byte totals. A missing VRAM API is not zero VRAM.

Aggregate by the median of the five per-run values and show min/max across
runs. Also show paired ratios (Bevy/C++) and all raw per-run values. Timing
differences below 5% or overlapping run ranges are inconclusive unless a longer
paired campaign resolves them. Do not pool thousands of correlated frame
samples and claim five independent runs became thousands of independent trials.

## What the stack actually supplied

For import, hierarchy/pose evaluation, GPU skinning, blending, culling,
batching, render graph, texture upload, shader/pipeline management and
instrumentation, record:

1. Exact pinned engine/library facility used, or “our implementation.”
2. Our adapter/integration/shader lines and any replacement of stock behavior.
3. Evidence that it ran on the scene; otherwise **AVAILABLE / NOT EXERCISED**.
4. Constraints or missing features that remain before the native full map.

Do not mark a built-in skinning path free when the comparison uses a separate
hand-written skinning shader, or mark blending tested because an API exists.
The fixed camera with the entire patch visible gives little culling coverage;
record that limitation. Optional feature probes belong in separate columns and
must use the same additional stimuli on both stacks before comparing them.

## Numerical recommendation rule

First exclude ineligible or interfered measurements. Report the P2 small/heavy
p95 CPU and GPU timings, startup, steady/peak memory, own-code burden, build
times, deployable bytes and dependency counts in one table, with ratios and
run spread. Keep absolute values beside ratios: a large ratio on a tiny fixed
cost is not automatically the controlling map constraint.

A candidate that is no worse within the timing uncertainty band and reduces
the measured code/cost dimensions has an evidence-based dominance argument.
When the metrics trade off, the recommendation must state the exact measured
exchange (for example, removed renderer/animation lines versus additional
milliseconds/MiB/build seconds), identify the controlling map requirement and
justify it explicitly. Do not hide that judgment in arbitrary weighted scores
or count hypothetical future engine features as measured savings. If neither
candidate has valid results, the verdict is **NO DECISION**, with the missing
measurement and next action. No default stack preference substitutes for data.

Attach the [written assessment](s1-assessment-template.md), retain every UNKNOWN
listed by S1a, and send the numerical recommendation for the owner's approval
as decision 54 requires. This protocol authorizes no merge, push or migration
of M1/M2 by itself.

## Ordered implementation handoffs

**S1b — C++/D3D11**

1. Start the assigned isolated branch from the agreed main revision; pin the
   S1a profile commit and input hashes. Receive `client/spec` only from analysis.
2. Implement a separate module/executable target under `client/`; keep the
   working M1/M2 source interfaces and normal target behavior intact. Reuse
   existing FPK/DDS helpers where applicable and record reuse in code counts.
3. Implement checked GR2/GSD decoding, mesh/binding/skeleton and IdleA sampling;
   run all vectors before GPU work. Report genuine contract gaps by rule/vector.
4. Build terrain, forest placements and common unit/terrain material; finish
   scene audit and visual checks before timed tests.
5. Run the current M1/M2 checks applicable at S1b's launch revision and record
   baseline versus after results. An absent/unavailable M2 acceptance result is
   NOT VERIFIED, not a silently passing regression gate.
6. Execute the campaign and fill the assessment. Deliver source/local commit,
   commands, hashes and reports; no game assets or analysis artifacts in Git.

**S1c — Bevy/wgpu**

1. Receive the same frozen S1a `client/spec` and profile corrections, not S1b
   implementation code or private analysis. Use BV1's pinned Bevy **0.20.0**,
   Rust **1.99.0 GNU**, and existing Cargo.lock as the starting dependency set.
2. Add an isolated 3D target under `client-bevy/`; do not replace the measured
   menu target. Enable only features needed for this scene. Record every
   feature/lock delta and retain exact versions/checksums; do not run an
   unbounded dependency update to make the spike compile.
3. Implement the same checked loaders, CPU animation semantics, scene and common
   shader, using engine facilities where they actually fit. Identify bridges
   and overrides needed to preserve the contract. Execute the identical vectors.
4. Pass the same scene audit/screenshots and relevant existing BV1/menu checks.
   Defaults such as tone mapping, sRGB loading, reverse depth, animation
   interpolation or camera orientation must preserve the prescribed behavior.
5. Re-run both stacks on the same quiet machine under this protocol; S1b's
   earlier numbers alone are not a contemporary controlled comparison.
6. Produce the paired table, feature accounting and recommendation. Preserve
   the ordered approval step before any map-stack adoption.

Implementation briefs must supply their authorized output locations and launch
permissions. The analyst has not launched either engine or modified their
sources. Any newly necessary official download remains subject to §9a's
URL+SHA-256-before-use rule; no downloaded reader code may be copied into this
project under this task's stricter constraint.
