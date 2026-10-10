# S1b C++ / D3D11

Isolated implementation of `client/spec/3d` profile S1-3D-v1.
S1a profile commit: `c6afea28ee8a86a26c857d3f87449d87f7fbbf91`.
Launch/main commit: `ce74fdd3809e373035731e5686d719703670c3b2`.

**DONE for S1b steps 1–5:** 303 PASS / 0 FAIL / 0 ERROR / 0 SKIP;
scene audit PASS for small/heavy at 3834×2120 and 1920×1080. M1 regression
707/707 plus three unchanged P2 frames. M2 **NOT VERIFIED (absent)**.
The timing campaign belongs to paired S1d. Assessment: **NO DECISION**.

The target compiles `client/src/common.cpp` and `assets.cpp` read-only for the
existing JSON/XML/SHA, FPK and DDS facilities. No production M1 source is edited.
All generated files, logs and asset-derived outputs stay in ignored `out/`.
Build/run gates require 6144 MiB free commit and record 60-second waits.

## What was executed

The checked GR2/GSD decoder implements the supplied container, arithmetic/LZ,
fixup and descriptor rules. It preserves file-width references and reads real
mesh, material, skeleton and IdleA data. Expectations stay in Python and never
reach the executable. All eight actual-result families repeat identically,
including after linking the renderer and in the accounted release executable.
Additional assertions reject seven malformed GR2s, three malformed maps and a
missing transform; all 863 bind vertices reconstruct within 0.00002 source units.

The renderer uses five shared generated terrain meshes, raw Object11 geometry,
six complete BC3 UNORM mip chains and the prescribed shader/camera. CPU sampling
produces a separate 20-binding palette for every Warrior, uploaded every frame;
the vertex shader skins all four UNORM8 influences. No batching or culling is
applied: small submits 92 draws / 76,274 triangles, heavy 3,018 / 2,502,244.

The independent audit verifies the source crop bytes/census, every placement
against H-map heights, texture/state settings, all palette upload bytes and
simulation clocks. Stream-output readback of the actual vertex shader checks
all 863 vertices per unit, including 43,150 heavy vertices, against CPU positions
and normals. Small frames 0/90/180 match the contracted world-matrix oracles.
The patch stays inside each image; only the unit region changes between poses.
Eight lossless captures repeated byte for byte. P2 poses and both 1080p workloads
were visually reviewed by the implementer using saved artifacts, without
Computer Use. This is not independent owner/native acceptance.

M1 was built with the unchanged `python client/build.py` in this worktree.
The first vector attempt found a missing historical DATA snapshot; existing
read-only main snapshots were copied into our output only after matching the
full contracted hashes. The rerun passed 707/707 and self-test. All three frames
remain `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`.
Capture exit 2 retains the inherited EULA/hidden-text diagnostics. Current owner
M1 pixel acceptance is still NOT VERIFIED; this task preserves the C3g baseline.

## Reproduce from the repository root

The existing toolchain and owner's installed game DATA are prerequisites.
No download, asset cache, engine, mod or save mutation is required.

```powershell
python client/tools/contract_vectors.py --suite 3d --self-test
python client/tools/contract_vectors.py --suite 3d
python client/s1/test_runner.py
python client/s1/run_scene.py --self-test
python client/s1/preflight.py --out client/s1/out/preflight-new.json
python client/s1/build.py
python client/s1/run_vectors.py --out client/s1/out/vectors-new
python client/s1/run_scene.py --workload small --physical 3834x2120 --out client/s1/out/new/small-p2
python client/s1/audit.py client/s1/out/new/small-p2
python client/s1/run_scene.py --workload heavy --physical 3834x2120 --out client/s1/out/new/heavy-p2
python client/s1/audit.py client/s1/out/new/heavy-p2
python client/s1/run_scene.py --workload small --physical 1920x1080 --out client/s1/out/new/small-1080
python client/s1/audit.py client/s1/out/new/small-1080
python client/s1/run_scene.py --workload heavy --physical 1920x1080 --out client/s1/out/new/heavy-1080
python client/s1/audit.py client/s1/out/new/heavy-1080
python client/s1/account.py --out client/s1/out/accounting-new --scene-run client/s1/out/new/small-p2/run.json
```

Use fresh output names to preserve evidence. `--install` selects the same hashed
DATA installation. Each scene opens a hidden window with the exact client and
render-target extent. Captures are direct RGBA8 readback encoded losslessly;
no rescaling or cropping. Detailed actual/expected vector values, full scene
audits and screenshots stay ignored. Committed evidence contains hashes,
counts, configuration and limited numerical measurements only.

## Code, builds and deployment

Nonblank source lines include comments and handwritten build/verification glue:

| Area | New lines |
|---|---:|
| Import/container | 641 |
| Mesh/skeleton/animation | 629 |
| Terrain | 764 |
| Material/shader | 146 |
| Renderer/platform | 496 |
| Diagnostics/vector runner/build | 855 |
| Total added | 3,531 |

Reused compiled source/headers: 1,282 lines, zero modified; total target own-code
footprint 4,813 lines. The reused offline FPK preflight tool is accounted separately
per file. Generated source: zero; generated XML manifest: five nonblank lines,
548 bytes. Full file lists and hashes are in the evidence.

| Facility | Supplied and exercised |
|---|---|
| Import and terrain | Our checked loaders/generator, with unchanged in-repo FPK/DDS helpers; vectors and real inputs pass. |
| Hierarchy and pose | Our CPU curve sampling, local/world transforms and binding palettes; all vectors and 50 advancing heavy poses pass. |
| GPU skinning | Our HLSL, palette uploads and D3D11 vertex execution; stream-output verification passes for every unit vertex. |
| Animation blending | Not implemented or exercised; one IdleA clip. |
| Culling and batching | No instance culling or batching; one draw per instance, static meshes/textures shared. |
| Render graph | Our fixed immediate-context pass; no graph framework. |
| Texture upload | Our mip/subresource setup with D3D11 immutable BC3 textures; all six textures exercised. |
| Shader/pipeline | Our state and shader management; system D3DCompile and D3D11 objects exercised. |
| Instrumentation | Our counters/audits/readbacks plus D3D11 queries and QPC; acceptance exercised, performance campaign NOT RUN. |

Evidence maps these facilities to source files and their nonblank counts. Those
file sets overlap; the area totals above are the non-overlapping code accounting.

Release AMD64 clang-cl/lld-link 19.1.7, VC9 `/MD`, SDK 7.0, `/O2`, jobs=1;
no LTO, debug symbols or fast-math option. Runtime HLSL uses the system
`d3dcompiler_47.dll`. On this concurrent-session machine:

| Build procedure | Runs | Median seconds | Min–max seconds |
|---|---:|---:|---:|
| Empty owned output directories | 3 | 27.421 | 26.703–28.342 |
| Warm no-op | 5 | 0.087 | 0.084–0.095 |
| Timestamp-only scene.cpp + link | 5 | 3.434 | 3.090–3.485 |

These include mandatory memory-gate query overhead; actual compiler/linker
durations are also retained. Empty output does not mean a cold OS cache.
The scene.cpp timestamp and content were restored. Binaries differ only in the
PE COFF timestamp; the accepted renderer and measured builds are otherwise
byte-identical. No binary on disk was normalized or rewritten for this check.

EXE: **1,306,624 bytes**. Own deployable files (EXE, HLSL, hash-only asset
manifest): **1,329,914 bytes**. Two loaded non-OS CRT DLLs: **1,500,952 bytes**.
Including the complete installed VC90 assembly (also its unused managed DLL
and assembly manifest): **3,078,756 bytes total**. This is byte accounting,
not a new installer or redistributed CRT package. Owner game DATA, Windows
components and GPU drivers are excluded. New external dependencies beyond the
existing C++ spike: **zero**. Four reused build components—LLVM, SDK, VC9 and
Python—plus linked libraries and observed modules are listed in the evidence.

## Measurement limits and evidence

[s1b-cpp-scene.json](../../stand/evidence/s1b-cpp-scene.json) is the compact
committed record. Raw runs are under `out/final-scene/`, vector comparisons under
`out/vectors-release-accounted/`, and build/accounting logs under
`out/accounting-final/`. [Open questions](OPEN-QUESTIONS.md) retain all eight
native UNKNOWN rules. Successful S1 conventions do not establish native
terrain/shader behavior or full-map compatibility.

First-frame timing samples are **NOT VALID — interference**. The hidden
acceptance window and serialized GPU query reads are not a throughput harness.
S1d must add equivalent visible presentation, a delayed query ring, bounded
memory sampling and quiet paired startup/frame measurements. No campaign or
stack recommendation was attempted. Culling coverage is limited by the fixed
full-patch camera; blending, rivers, roads, water, fog, LOD and effects are untested.

Role 14a: only contracts, vectors, permitted client source and own loaders.
No analyst artifacts, Firaxis executable/library inspection, third-party Granny
reader source, game/engine launch, Computer Use, downloads, push or merge.
