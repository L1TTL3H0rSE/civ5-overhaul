# S1c Bevy S1-3D-v1

Steps 1–3 pass: **303/303 actual vectors**, scene audit and prescribed captures,
plus unchanged BV1 behavior within its original known limits. The formal
3 cold / 5 no-op / 5 incremental build series is pending. S1d owns the paired
performance campaign; all smoke times here are **NOT VALID — interference**.
No stack recommendation or full-map compatibility claim follows.

The frozen analyst commit is `c6afea28ee8a86a26c857d3f87449d87f7fbbf91`, launch
`ce74fdd3809e373035731e5686d719703670c3b2`, branch `codex/S1c`.
[s1-profile.json](s1-profile.json) pins 24 canonical specification hashes,
48 raw payload identities, four FPK containers and the original BV1 lock.
The executable receives vector IDs/inputs only; Python retains expectations,
exact integer/hash comparisons and separate channel/matrix/skin tolerances.
Schema validation, execution, repeatability and scene inspection are separate.

## Reproduce

Use the existing portable Rust 1.99.0 GNU toolchain and crate-local Cargo home.
`s1_build.py` gates every Cargo build and linker at 8192 MiB free commit, every
scene at 6144 MiB, with recorded 60-second waits and no process termination.
All builds use `-j 2`, Release and rust-lld. Its stable `ld.lld` flavor plus
`link-self-contained=yes` preserve GNU CRT lookup through the gated wrapper.
The local `s1` feature enables `bevy/bevy_pbr`; the required-feature binary and
`default-run` preserve the normal menu target. BV1 source/build.py is unchanged.

```powershell
python client-bevy/s1_build.py fetch --label locked-fetch
python client-bevy/s1_build.py build --label scene
client-bevy/target/release/civ5-s1.exe --self-test 1
python client-bevy/s1_vectors.py --label vectors-new
python client-bevy/s1_audit.py --cell all --suffix=-new
python client-bevy/s1_build.py build --bin civ5-client-bevy --label bv1
python client-bevy/s1_bv1.py
python client-bevy/s1_account.py --builds
```

Use a fresh suffix to retain failed attempts. Scene smokes stop after readiness
and lossless readback; `heavy-advance-smoke` advances integer simulation frames
and all 50 independently phased palettes. This is not a throughput campaign.
The build series requires three previously absent owned target directories;
it preserves each EXE/hash/log, then removes only its verified disposable
cold-1/cold-2 directory. No shared cache is cleared. Incremental tests touch
only the scene module timestamp and restore it.

## Executed acceptance

Both small/heavy pass at physical 3834×2120 and 1920×1080. Win32 client rectangles
independently confirm these sizes, despite the current desktop being 1920×1080.
P2 small frames 0/90/180 and heavy frame 0 were inspected: complete patch,
relief, forests and Warrior. Frame changes are confined to the Warrior region.
All 42/1368 forests and 1/50 units are present in the semantic audit and engine
submission. Seven direct instanced 3D draw groups submit 76,274 / 2,502,244
triangles; Vulkan GPU primitive statistics confirm those exact totals.

The 50 source-space heavy poses are distinct. Every observed engine skin staging
palette equals the CPU reference after placement (maximum error zero in these
runs); the moving smoke records changed uploads across consecutive frames.
This observes Bevy's staging and actual vertex rendering, not a GPU readback
of its palette buffer. All eight images repeat across the verified builds.
The separately labelled D3D12 small diagnostic matches the Vulkan PNG exactly;
GPU timestamps/statistics were unavailable on that observed D3D12 path.

The original BV1 corpus is copied unchanged from `cddeb5c` into ignored owned
output, never written under client/. It reproduces **189 PASS / 1 known FAIL**
(`C2-TIME.promotions-expired`, blocked by unknown startup providers), **728
loader PASS**, and **104 pixel-decode PASS / 13 UNSUPPORTED**. Its partial menu
still has 2,282 nodes, 95 chunks/30 completed and 575 diagnostics across 27 labels.
The industrial background/diagnostic band is preserved. Full M1/native pixel
acceptance remains unverified; the newer C++ corpus is not a BV1 acceptance claim.

## Facilities and overrides

All engine facilities below are pinned Bevy 0.20.0 / wgpu 30.0.1.

| Area | What ran and what we supplied |
|---|---|
| Import/container | Own bounded FPK/DDS helpers reused from BV1; own GR2/GSD codec, CRC, fixups/type graph and checked model readers. No Granny runtime or reader code. |
| Pose/hierarchy | Own contracted quadratic sampling, channel semantics and 23-bone composition. Published through GlobalTransform; no stock animation interpolation substituted. |
| GPU skinning | Stock SkinnedMesh, inverse-bind assets, SkinUniforms upload and WESL skin_model. Own binding/placement bridge; common shader replaces stock inverse-transpose normals with contracted upper-3×3 weighted normals. |
| Mesh/upload/material | Stock Mesh3d, asset ownership, mesh allocation, BC3 upload, Material specialization and shader/pipeline management. Our seven material configurations and common shader. |
| Visibility/batching | Stock static frustum visibility and direct instancing. NoIndirectDrawing makes submitted groups observable; skinned culling is disabled so every prescribed palette/unit participates. Entire patch is visible, so culling coverage is limited. |
| Render/window | Stock render graph, camera/window lifecycle and screenshot readback. Finite reverse-Z projection preserves canonical geometry/depth ordering; axes and camera target explicitly set. |
| Diagnostics | Stock delayed GPU per-pass timestamp/statistics recorder; our CPU sample/publish timer, palette/phase audit, process memory, module metadata and Win32 client-size checks. |
| Available, not exercised | Animation blending/retargeting, morphs/tangent generation, LOD, native terrain composition, rivers/water/fog, shadows and gamecore integration receive no measured feature credit. |

Scene textures are native BC3 UNORM with every supplied mip; sampling is explicit
LOD 0, bilinear repeat. Output is RGBA8 UNORM, one sample, no HDR/tonemapping/
dither/exposure/postprocess or blending. Terrain culls back faces; unit/forest
are double-sided with flipped backface normals, forest alpha cutoff 128/255.
Finite near/far are 0.1/250 with GreaterEqual depth writes and clear zero.
No implicit interpolation, axis conversion, quality change or asset substitution.

A same-size Image target preserves RGBA8 UNORM. A one-to-one Material2d preview
adds one 2-triangle draw, plus stock view/upscaling work; it uses sRGB compositing
metadata to preserve the displayed byte values. Scene geometry counts exclude
that presentation work. Bevy's PNG adapter rejects the UNORM enum, so only the
CPU readback tag is reinterpreted for encoding. Raw RGBA hashes are checked
before encoding and again by Python after PNG decoding: no transfer or rescale.

## Cost and provenance

The deployable S1 EXE is 121854464 bytes, SHA256 `564771e733359c187815589fa39eb5a4ee34a190baf1774ac57b5180043a75d9`; no project Lua DLL is
imported by this target. OS/graphics-driver runtime components are prerequisites,
not redistributable game assets. Module telemetry additionally observed the
owner's 303,576-byte OBS graphics-hook64.dll in Vulkan; it is not our dependency.
Neither that hook nor any concurrent process was stopped.

Resolved Windows build packages: 301 including this crate (BV1 299). Locked
packages: 419 including this crate; 300 fetched archives match lock checksums.
The bounded package update preserved every previous version/checksum and added:

- bevy_pbr 0.20.0 — `fb760932d1e683e7c00011f5c99e4e1cc893646a3a7b7224da6daf9bfa94853d`
- bevy_mikktspace 1.0.0 — `bff34eb29ff4b8a8688bc7299f14fb6b597461ca80fec03ed7d22939ab33e48f`

Full transitive feature deltas, file-by-file nonblank line counts, artifact
hashes and raw-log references are in [the evidence](../stand/evidence/s1c-bevy-scene.json).
Forced morph/tangent features of the PBR dependency are recorded but unexercised.
Official crate URLs/checksums were declared in owner status before fetch/use.
The existing verified official Rustfmt component was reused; no Rust download
occurred after reboot. The three interrupted edits were reviewed and completed
in `1354903`; interrupted pre-reboot native work remains NOT RUN.

Initial API/BC3-extent/pipeline-readiness/PNG-adapter failures are retained.
Eight Python checks and native boundary/projection/axis self-checks pass.
The final combined implementation/Ponytail review is self-review, not independent.
Formal cold/warm/incremental results will be added after the owned build series.

[All eight native UNKNOWN areas](S1-OPEN-QUESTIONS.md) remain. First correct
Present and GPU-fence startup, presentation blocking/actual queue depth and
attributed GPU resident memory are unavailable in these short smokes. Per-pass
GPU timings are not relabelled as whole-frame times. S1d must establish quiet,
paired conditions and complete its campaign instrumentation before comparison.

Role 14a complied: no private analysis, S1b branch/worktree, Firaxis EXE/DLL,
third-party Granny reader, .env, Civilization/GameCore engine or Computer Use.
Only own targets ran; installed data passed through own loaders. Only this
worktree and the expressly requested owner status were written. All assets,
decoded graphs, screenshots, binaries and caches are ignored; Git holds hashes
and small evidence only. No push, merge or stack adoption.
