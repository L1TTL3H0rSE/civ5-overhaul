# CL12 reproducible measurements

Run from the CL12 worktree on `codex/CL12`; all large files and run directories resolve through the owner's E junctions. `common.py` fixes the five-hour admission deadline, C/E disk minima, 40 GiB task cap, and 60-second memory waits. The library-only formatter link needs 6144 MiB; the 43-civ gamecore link always needs 8192 MiB. Native engine runs are serialized. Nothing is killed or downloaded.

`prepare.py` copies the retained CL10 recipe/objects and current open VP sources, then applies the existing 21 x64 patches in their recorded order. `refresh_aborts.py` removes only CL10's obsolete `Localization::String::PushArgument(float)` abort thunk, whose real implementation already exists in CL11. All remaining unresolved thunks still abort. `build.py` invokes selected compiler/linker commands from that private recipe, with source hashes before/after. `finish_build.py` packages only DLLs, exe, PDBs, import libraries, manifest, build receipt and hashes; it records incremental object reuse rather than claiming a fresh full VP compile.

`state12.py --name NAME [--scratch-fixture] [--spy-fixture] [--frames-only]` opens a private owner T128 copy, measures each admitted operation with complete raw snapshots, executes the selected original OnClose/OnBack bodies, then repeats every read and response in standalone `civ5host64.exe`. Nonempty scratch and spy cases are explicitly synthetic in-memory fixtures; no save input is changed. Reads must return the same values and every raw byte must match the standalone replay. `--frames-only` is a laboratory control that suppresses the adapter's End Turn button command while preserving native update processing.

`formatter_build.py --name NAME` and `formatter_run.py --build NAME` test the exact formatter object in a small own executable without loading the gamecore DLL. This does not replace `localization.py --name NAME`, which compares the integrated native String overload and attached `Locale.ConvertTextKey`, or the unchanged-client message test.

`client.py layout|build|m3|m3-direct --name NAME` checks every copied tracked client source against the worktree. `prepare_client.py` prepares private data and current paks using the unchanged client tools. `deploy_client.py` replaces only private runtime binaries and records both identities. `m3-direct` is a diagnostic bypass of the *driver's* M1 gate, not an M1 PASS: the installed UI_4K font inputs are missing in this environment. The executable and M3 implementation are unchanged. `client_report.py` emits bounded callback/response evidence instead of copying world snapshots into the tracked report.

`prepare_regressions.py` prepares declared retained inputs before any regression process. `regressions.py --preflight` names missing inputs. The final queue is `regressions.py --out host/work/cl8/NAME --workers 1 --deadline-utc ISO --bundle host/out/cl12`; it prioritizes all 78 CL11 PASS rows. `ledger.py --batch host/work/cl8/NAME/summary.json` verifies per-row exit/result/input/binary receipts against the final source manifest. Missing or unverified runs remain NOT RUN; results from provisional bundles cannot be promoted to final-bundle PASS.

See [audit.md](audit.md) for the source qualification and [../../stand/evidence/cl12-state12.json](../../stand/evidence/cl12-state12.json) for the final bounded evidence index and limits.

The actual frozen package is explicitly **PARTIAL**: `package_partial.py` retains
the accepted CL11 gamecore and omits its unavailable matching PDB. The changed
formatter is tested in a library executable but is not integrated. The completed
host/core package is still a concrete target for final-bundle regressions.

`running-memory-gates.jsonl` is admission telemetry containing PID, time and free
commit. Only with the explicit `CIV5_CL12_ROOT` profile, the CL3 replay comparator
retains both file identities, as for API-call
and request diagnostics, but does not compare this telemetry as gameplay state.
Every actual gameplay journal, observation and raw state comparison remains exact.
The two first CL12 rows that used the old classification remain failed attempts;
only separately completed corrected runs can supersede them.
`ledger_selftest.py` checks admission-only classification, retention of raw
FAIL evidence and earlier completed results, and refusal to relabel a run with
engine work, changed input, a later load gate or engine output. These are ledger checks, not native
regression PASS rows.
The frozen DLL additionally requires 6144 MiB at open/load_save. The CL12 runner
keeps those waits, despite lower task floors. `ledger.py` separately identifies
an exact open-admission refusal only when the last admitted gate is open, no
load-save gate was reached, the native command/state records are empty and the
output directory contains just the two prepared databases. It
retains the original FAIL receipt and validator result, reports NOT RUN for
that unexecuted attempt, and never erases an earlier completed result.
`regression_diagnostics.py` compares their saved gameplay journals, three
observation/snapshot boundaries and standalone observation audits without a
native launch; this offline diagnosis leaves both ledger results FAIL.

`pdb_identity.py` checks the four delivered own-build PDB GUID/age pairs against
the binaries' PE CodeView records. It does not substitute a PDB for the retained
CL11 gamecore, whose matching debug file is missing.

`deduplicate.py --name RECEIPT RUN...` links identical `state_*.bin` outputs only
after finalized private run receipts. It verifies bytes before replacement and
hashes afterward, retains all paths and excludes inputs, active runs and private
saves. Disk accounting counts each device/inode once. Earlier samples used the
larger logical-file sum; both accounting stages stay below the task cap.

`verify.py --name NAME` checks the final package hashes, frozen native sources,
unchanged client source copies, permitted Git scope, file sizes and Python syntax.
It neither launches an engine nor promotes unexecuted regressions.
