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
The bootstrap and failed diagnostic builds are recorded separately from the
final comparison builds. Cold means an empty target directory with the already
downloaded registry; warm means an unchanged no-op release build. Gate waiting
is recorded separately from command wall time.

The GNU target uses the toolchain's bundled **rust-lld**. The default GNU linker
produced an unresolved GetModuleHandleA import and a pre-main access violation
in this dependency graph; the lld-linked executable was actually run. RUSTFLAGS
remains exactly the runtime README value. The resource build uses existing LLVM
tools and an application-local VC90 CRT manifest for our Lua DLL. No shared
toolchain files or global environment settings are changed.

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
`out/downloads.json`. The optional Rustfmt 1.99.0 component was downloaded from
static.rust-lang.org into ignored `out/components`, verified against the official
manifest and recorded in the owner status before extraction/use. It is not a
build dependency; `out/components.json` preserves its provenance.

## Run from repository root

```powershell
$exe = 'client-bevy/target/release/civ5-client-bevy.exe'
& $exe --self-test
python client/tools/run_vectors.py --exe $exe
& $exe --install "Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V" --mods "C:/Users/Maks/Documents/My Games/Sid Meier's Civilization 5/MODS" --loader-tests
& $exe --install "Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V" --mods "C:/Users/Maks/Documents/My Games/Sid Meier's Civilization 5/MODS" --m1 --screenshot client-bevy/out/m1.png --dump-tree client-bevy/out/m1-tree.json
```

`--vectors <json>` accepts the same input-only protocol as C3. Expectations stay
in Python. All 190 are attempted; a blocked promotion function remains FAIL.
No original Lua/XML bytes are patched. The VFS loads installed data read-only
using the same conditional C1/C2 winners and traces source hashes. P1 controls,
Instance ownership and unresolved providers remain explicit failures.

The screenshot run collects 300 intervals after 30 render warmup frames,
captures the real window, exports tree/Lua/missing/asset/profile JSON and exits
2 when contracts are missing. A static background with diagnostic text does
not satisfy full M1. MainMenu remains hidden at UI.GetVersionInfo and
UI.CheckForCommandLineInvitation. Animation nodes use C3's authorized static
final state. No gamecore DLL is loaded; Game/Players/Map use the absent-gamecore
contract. Bevy uploads our DDS pixels and renders custom Material2d quads with
an embedded C2 sampling/clipping shader and ggxml glyph layers.

Default backend selection is recorded from RenderAdapterInfo, not assumed.
The owner profile is 3840×2160 physical / 1920×1080 logical / scale 2. Window
input is forwarded to our tree; capture mode sends no hover/click stimulus.

## Comparable external measurements

`python client-bevy/measure.py --exe <spike.exe> --label <name> -- <M1 arguments>`
records Windows process creation to first DXGI PresentStop, then 300 PresentStop
intervals after 30 warmup frames. It uses built-in logman/tracerpt, filters the
launched PID, verifies a single swap chain and retains ETL/XML in ignored out.
Tasklist and PrivateUsage are sampled once per second. The menu memory number
is the median after warmup; it excludes pre-window samples. The internal Bevy
clock is supplementary: render-schedule completion can precede actual present.

For C3, omit `--screenshot` to keep the existing binary alive for measurement.
After the requested duration the script sends WM_CLOSE only to that spike's
window. It never kills a process. C3 runs with this workspace as cwd so even its
hard-coded `client/out` exports cannot modify the C3 worktree. Its binary hash
is retained. C3 uses Present(1) plus Sleep(16); BV1 uses AutoVsync/Continuous.
These are observed application cadences, not comparable GPU throughput tests.
No original-client capture, acceptance diff or engine run is performed.
