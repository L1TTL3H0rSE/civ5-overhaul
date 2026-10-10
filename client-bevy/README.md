# BV1 Bevy proposal spike

Bevy **0.20.0**, latest non-prerelease returned by `cargo info bevy` on
2026-10-10. This is a comparison study, not a stack decision. C++/D3D11 remains
the working spike until the owner decides. Exact dependency resolutions and
crates.io checksums are in Cargo.lock.

`python client-bevy/build.py --fetch` resolves/fetches through Cargo only.
`python client-bevy/build.py --label cold` builds with the portable Rust 1.99.0
GNU toolchain, isolated CARGO_HOME, the runtime README's RUSTC/RUSTFLAGS and four
jobs. Every build first requires 8192 MiB of free system commit; otherwise it
waits at 60-second intervals for at most 90 minutes. It never kills processes.
Use `--label warm` for a repeat. Build logs, command/environment/source hashes,
timings, memory samples, executable size and SHA256 are in `out/build.json`.
The bootstrap build is recorded separately from the final comparison builds.

Feature rationale (default features disabled):

| Explicit feature | Used for |
|---|---|
| std | Windows process and ordinary standard-library runtime |
| async_executor, multi_threaded | Bevy asset/render task execution |
| bevy_asset | GPU image asset ownership |
| bevy_log | Actual adapter/backend and pipeline diagnostics |
| bevy_window, bevy_winit | Native window and event loop |
| bevy_render, bevy_core_pipeline | wgpu rendering and 2D camera |
| bevy_sprite, bevy_sprite_render | Contract rectangles, DDS images and ggxml glyph quads |
| png | Actual rendered screenshot export |
| mouse, keyboard | Input forwarding into the contract UI tree |

No Bevy layout/text engine is enabled: M1's measured XML layout and ggxml bitmap
metrics require custom semantics. Bevy supplies sprite submission, image/GPU
ownership, event delivery and the application schedule. No audio, glTF/PBR,
default font, gamepads or hot reload is requested. Transitive Bevy crates are
recorded by Cargo.lock, even when their names cover broader capabilities.

Lua uses **mlua 0.12.2's non-vendored Lua 5.1 FFI** to our existing
`civ5-r10/host/out/x64/r1_lua.dll` and import library, the same runtime used by
C3. This avoids compiling a second Lua and preserves the comparison's runtime.
The build copies only this project-owned DLL next to our executable. No Firaxis
library or gamecore is linked or loaded. The system winsqlite3.dll reads the
owner's existing localization database with SQLITE_OPEN_READONLY.

Memory accounting: tasklist identifies rustc/linker processes every five
seconds and records its raw Mem Usage column (working set). Windows
GetProcessMemoryInfo separately records PrivateUsage; tasklist cannot report
private bytes. Samples currently include all visible compiler/linker PIDs, so
concurrent builds are a stated attribution limit. Registry download bytes mean
compressed .crate payload bytes; index disk bytes are separate, not wire bytes.
Every archive URL/SHA256 is written to the requested owner status and ignored
`out/downloads.json`. No Rust component download has been needed.
