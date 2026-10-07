# civ5-runtime (P2)

One Windows Rust binary, using the existing Python stand for preparation, private input copies,
hashes, repetitions and conformance. Session mode owns one host process and sends one command
only after validating the previous acknowledgment and its on-disk v2 snapshot.

```powershell
cargo build --manifest-path runtime/Cargo.toml --locked
runtime/target/debug/civ5-runtime.exe run --stand stand/run.py -- --experiment stand/scenarios/tiny_map_move_turn.json
```

`run` adds `--session-client <current executable>` and preserves the stand's exit code.
It uses `python` from PATH; `CIV5_PYTHON` can select a specific Python executable.
Direct transport use, after the caller prepares a private run directory:

```text
civ5-runtime session --host <civ5host.exe> --actions <actions.txt> --out <run-dir> --timeout-ms 120000 -- <host arguments>
```

Host arguments include the same `--out`, `--command none`, `--mode new|load` and private
inputs. The driver adds `--session stdio`; `--actions`, `--turns` and `--session` in host
arguments are refused. Actions use the existing nine-token ASCII format, including contiguous
IDs beginning at 1 and a final newline. `step_` checkpoint names are reserved for protocol snapshots.
The P2 move scope is one adjacent legal plot; multi-plot routes are unsupported.

The driver checks envelope keys (including duplicates), version, ID, PID, status, phase,
snapshot filename and containment, v2 snapshot turn/player, active human and concrete unit IDs.
Move acknowledgment must show the requested coordinates and movement spent; End Turn must
advance exactly once and restore the moved units' movement. Rejection, error, malformed or
truncated output, missing state and timeouts stop the sequence. `closed`, stdout EOF,
host exit 0 and a passing host teardown/result are all required for success.

Artifacts are `protocol.jsonl` (`direction` plus raw `line` in wire order) and
`session_result.json` (`version`, `status`, `error`, `host_exit_code`, `host_pid`). Exit 0
means session success; failure is exit 2. Deadline errors start with `timeout:`. During
execution the result says `running`, so an externally killed client cannot leave a PASS.
Existing session logs/results or host snapshots are refused to avoid accepting stale files.

The session joins a kill-on-close Windows Job before spawning the host. Its handle is retained
until process exit, so children inherit containment without a spawn/assignment race. Ctrl+C /
Ctrl+Break set a cancellation flag; the driver stops and reaps its child. Forced driver death
closes the Job and kills its descendants. Only the stdout reader uses a background thread;
decisions and bounded nonblocking stdin writes stay on the calling thread. Responses are
limited to 64 KiB and input/snapshot files to 32 MiB. Windows is required for this containment.

## Checks (fake host only)

```powershell
python runtime/tests/test_session.py runtime/target/debug/civ5-runtime.exe
```

The suite runs no game code. It covers acknowledgment ordering, state/effect checks,
31 invalid response/state cases, action preflight, stand argument forwarding, stalled reads
and writes, console cancellation, forced parent death and an unrelated surviving process.

## Local portable toolchain used for validation

Rust 1.99.0 (`b940084d7`, x86_64-pc-windows-gnu) was extracted from official standalone
`rustc`, `cargo`, `rust-std` and `rust-mingw` archives into ignored `runtime/toolchain/rust`.
Archive SHA256s were checked against the saved official stable manifest. No global installer
or user/system PATH change was used. The existing LLVM 19 `llvm-dlltool.exe` supplies GNU
import libraries; the bundled GNU linker supplies linking. For this machine, from repository root:

```powershell
$rustRoot = 'C:/Dev/_Personal/_Mods/civ5-p2-rust/runtime/toolchain/rust'
$env:RUSTC = "$rustRoot/bin/rustc.exe"
$env:CARGO_HOME = 'C:/Dev/_Personal/_Mods/civ5-p2-rust/runtime/toolchain/cargo-home'
$env:RUSTFLAGS = '-C dlltool=C:/Dev/_Personal/_Mods/civ5/toolchain/llvm19/bin/llvm-dlltool.exe'
& "$rustRoot/bin/cargo.exe" build --manifest-path runtime/Cargo.toml --locked
```

Build output stays in this crate's ignored `runtime/target`. Standard Rust installations can
use the first build command directly. Installation provenance:
[official standalone distributions](https://forge.rust-lang.org/infra/other-installation-methods.html),
[compiler dlltool selection](https://doc.rust-lang.org/rustc/codegen-options/#dlltool).
