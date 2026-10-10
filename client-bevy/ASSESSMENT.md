# BV1 — measured Bevy M1 proposal, 10 October 2026

**Proposal only. C++/D3D11 remains the working spike pending the owner's decision.**
Both clients stop at the same unsupported providers. The screenshot contains the
industrial background and a diagnostic band, without logo or menu buttons.
This is a comparison of that partial static scene, not completed M1 acceptance.

| Measurement | BV1: Bevy 0.20.0 / Rust 1.99 GNU | C3: C++ / D3D11 |
|---|---:|---:|
| Release build, cold / unchanged warm | 452.956 s / 0.781 s | 15.821 s reported; cold/warm distinction NOT RUN |
| Sampled compiler/linker peak private memory | 3,492,343,808 bytes | NOT RUN |
| Executable bytes, excluding shared Lua DLL | 101,492,224 | 978,944 measured |
| Registry crates, locked / downloaded | 416 / 298 | 0 / 0 reported |
| Downloaded crate archive payload | 39,853,664 bytes (39.854 MB) | 0 reported |
| Startup: process creation → first PresentStop | 1.716640 s | 0.766928 s re-measured |
| Private memory at menu, median | 693,553,152 bytes | 309,121,024 bytes re-measured |
| 4K frame interval, median of 300 | 6.249650 ms | 20.943750 ms re-measured |
| Contract vectors | 189 PASS / 1 FAIL, all 190 run | 189 PASS / 1 FAIL reported |
| C1 loader checks | 728 PASS | 728 PASS reported |
| DDS pixel decode, separate from headers | 104 PASS / 13 UNSUPPORTED | 104 PASS / 13 UNSUPPORTED reported |
| Our native source, physical lines | 4,477 | 4,298 |
| Bevy framework source supplied, physical lines | 385,311 in 902 src files | No application framework; OS/SDK source volume NOT RUN |

Cold means empty target, with crates already fetched; warm is an unchanged
release command. Build memory covers all visible rustc/linker PIDs at 5 s
intervals, a sampled upper bound if another build overlaps. No gate waits.
Registry index cache occupies 28,107,038 bytes; its HTTP payload
and transport overhead were not measured. The optional, verified official
Rustfmt component archive adds 3,313,920 bytes, outside crate totals. Source-line
counts include comments/blank lines and tests, exclude Python tooling, and do
not estimate engineering effort saved. Release strips debug information, not
all PE symbols. Both clients also require the same 126,464-byte project Lua DLL.

Timing uses Windows DXGI ETW for both existing executables: 30 warmup presents,
then 300 intervals from one swap chain. Tasklist identifies the process;
GetProcessMemoryInfo supplies private bytes (tasklist's Mem Usage is working
set). Startup/file caches were warm; first PresentStop is not proof of complete
UI readiness. C3's loop includes Sleep(16) after Present(1), while Bevy uses
AutoVsync/Continuous. The table measures application cadence, **not relative
GPU throughput**. Default BV1 actually selected Vulkan on NVIDIA RTX 3060 Ti,
driver 616.92. A separate D3D12 run produced an identical PNG: startup 2.037810 s,
frame interval 7.895350 ms, private memory 1,066,733,568 bytes. These single runs
do not establish a backend ranking. GPU-only timings/long stability: NOT RUN.

The custom Rust VFS, FPK/DDS/ggxml loaders, XML arena, layout, style, lifetime,
popup/event/input rules and Lua environment port C3's own implementation.
Bevy supplies the window/event loop, ECS schedules, image/GPU ownership,
Material2d submission and screenshot readback. Its stock UI/text layout is
disabled: it does not directly express the measured XML/bitmap-font semantics.
Custom quads implement C2 clipping, four-tap alpha-weighted sampling and glyph
layers. Blend/reference-pixel equivalence remains unverified. Bevy assets can
own upload lifetimes; the contracted VFS still chooses sources. Bevy input feeds
the existing hit-test/callback tree, which stays a main-thread NonSend resource.

`mlua` uses Lua 5.1 through our host's existing DLL/import library, keeping C3's
runtime and avoiding another Lua build. Unknown providers and absent-gamecore
tables fail explicitly. All 2,282 exported nodes, the 95-chunk source/order/
completion trace and per-API diagnostic counts match C3: 45 eager contexts,
30 completed chunks, 65 failed, 575 diagnostics across 27 labels. The failing
promotion vector remains FAIL; full startup still stops at UI.GetVersionInfo
and UI.CheckForCommandLineInvitation. These observations do not extend coverage
beyond the supplied vectors and this startup path.

Future gamecore FFI is a **design only**: an AMD64 C++ shim built with the
gamecore-compatible toolchain calls ICvGameContext/ICvUnknown vtables,
QueryInterface and Destroy. Rust imports a versioned C ABI with opaque handles,
fixed-width values, explicit buffer lengths and status codes. The shim owns
allocation/destruction, catches C++ exceptions, copies transient strings and
marshals callbacks to the agreed thread. No Rust trait object, STL object,
allocator ownership or exception crosses that boundary. GNU/MSVC C++ ABI
compatibility is not assumed. No shim/gamecore integration was run here.

For later maps/units, Bevy ECS and render scheduling offer entity storage,
visibility work and custom passes. They do not supply Civ5 gr2 import, skeletons,
terrain materials/LOD, fog, rivers or animation rules; those require contracted
loaders and render-graph/material work. Huge-map/43-civ memory, draw calls,
simulation scheduling and frame time are NOT RUN; this static menu predicts
none of them. Feature minimality also leaves the later 3D pipeline unevaluated.

On this machine the default GNU linker produced a pre-main import-table crash;
the bundled rust-lld fixed it without changing RUSTC/RUSTFLAGS or downloading an
MSVC target. Subsequent incremental release compile+link took 19.037 s; isolated
link time/debugger workflow is NOT RUN. Cold compilation, the dependency graph
and future Bevy/wgpu API churn are concrete maintenance costs. Cargo.lock pins
today's versions; it does not remove upgrade work or GPU/driver variation.
All builds used four jobs and the 8,192 MiB free-commit gate. See the committed
[evidence](../stand/evidence/bv1-bevy-spike.json) and ignored raw build/ETW logs.
