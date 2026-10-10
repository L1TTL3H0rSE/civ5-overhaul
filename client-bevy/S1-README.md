# S1c Bevy scene implementation

Profile: **S1-3D-v1**, analyst commit `c6afea2`, launch `ce74fdd`, branch
`codex/S1c`. Exact canonical specification hashes, raw asset identities and the
starting BV1 lock hash are in [s1-profile.json](s1-profile.json).

This target is separate from `civ5-client-bevy`. The existing BV1 source and
build defaults are retained. Use the read-only portable Rust 1.99.0 GNU
toolchain, crate-local Cargo home, the existing lock and rust-lld. S1 builds
use two jobs. `s1_build.py` checks free system commit before Cargo and every
link (8192 MiB), and before scene launches (6144 MiB). A closed gate records a
60-second wait; it never terminates another process.

The local `s1` feature selects the new binary. Ordinary Cargo builds/runs keep
the menu target; the S1 wrapper supplies `--features s1 --bin civ5-s1` explicitly.
The link wrapper keeps rust-lld's stable `ld.lld` flavor explicit because its own
filename must not make rustc infer a different linker's argument convention.
`link-self-contained=yes` retains the GNU target's bundled CRT/library search.

The implementation is independent under role 14a: only the public handoff and
permitted BV1 code are inputs. No S1b code/branch/worktree, private analysis,
Firaxis executable/library, third-party Granny reader, `.env`, game or engine
process is used. Installed data is read only through our own checked loaders.
FPK/DDS header/hash support reuses BV1's own `src/assets.rs`. S1 supplies the
GR2/GSD codec and graph, mesh/bind/curve calculations and terrain conventions.

Commands from the repository root:

```powershell
python client-bevy/s1_build.py fetch --label locked-fetch
python client-bevy/s1_build.py build --label cpu
client-bevy/target/release/civ5-s1.exe --self-test 1
python client-bevy/s1_vectors.py
python client-bevy/s1_account.py
```

The vector runner passes only each ID and input to the executable. All
expectations and tolerance selection remain in Python. It retains actual and
expected values in ignored `out/s1/vectors/`, with separate PASS, FAIL, ERROR
and SKIP totals. No expected object, golden decoded asset or native runtime
enters the executable. Exact integers/hashes and finite numeric tolerances are
compared independently. A failed/missing result is never a success.

The 303 S1 schema checks and the unchanged current 791-case schema are separate
from computational conformance. After the owner's reboot, the CPU release build
and all **303 actual vectors PASS**, with zero FAIL/ERROR/SKIP. The native boundary
self-check and eight Python checks pass. Raw `resume-vectors1` (223/1/79) and
`resume-vectors2` (273/0/30) failures remain alongside `resume-vectors3` (303/0/0).
The fixes consume actual descriptor fields and hexadecimal CSV masks; no
expectation was changed. Scene audit and menu binary checks are still pending.

All original eight UNKNOWN areas remain in
[S1-OPEN-QUESTIONS.md](S1-OPEN-QUESTIONS.md). The paired timed campaign is **not
part of S1c**; it belongs to S1d on a quiet machine. Any instrumentation smoke
timing is **NOT VALID — interference**. No stack recommendation follows from
this implementation alone.

All raw outputs, archive caches, binary products, decoded diagnostic graphs
and screenshots remain ignored. Only source, names, counts, hashes and small
numeric differences enter committed evidence. No push or merge is authorized.
