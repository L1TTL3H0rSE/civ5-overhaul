# C4o provenance and qualification

**ANALYST under 14a. Implementers receive `client/spec` only.** Worktree `civ5-c4o`, branch `codex/C4o`, launch base `8cee379c6fba1501f101475615e6490ba6204f77`. Main and other worktrees were not modified, except the explicitly requested final pipeline status file. The main worktree's `.env` was not read.

## Evidence order and identities

The required C4m/C4l contracts and failures, C2-LOCALE/C4-UNICODE, C4j winner rules, CL7 API contracts and vocabulary receipts were read first. Corpus and immutable DATA were inspected before interpreting retained static outputs by area. All456 retained source/data identities were rehashed, then the extraction was repeated: the locale, palette and era datasets reproduced identically, and all196 IGE English rows were still missing. The IGE entry-point file attribute was read correctly as `IGE_Loader.lua`. The final [source manifest](c4o-sources.json) has **459 verified file identities**, including the three binaries below.

| Input | SHA256 |
|---|---|
| Installed CivilizationV_DX11.exe | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| CvLocalizationWin32Final Release.dll | `9b783bc3828f3e56b9a117cd59fb4e8957b485da24569deb01a988db4c50eac4` |
| Installed VP CvGameCore_Expansion2.dll | `4e861bb0b31298ed325902d7437535fdb715d7e5fda1b2fd5949c5be9dc43d37` |
| Loaded modded.db | `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4` |
| Loaded localization.db | `38fcd7bbb2d78e9e031ef3e1458a283eca5a6d116c01ebe4b4b6ab3a0d0e466b` |
| Winning VP EUI TopPanel.lua | `1161b88fe32a32974eff0dae857b1bf26200c81bfc59210205b60961f5ebb04c` |

SQLite inputs were opened with read-only immutable URIs. The IGE insertion experiment used only an in-memory clone of the loaded localization schema; neither original database was changed. The120 era selections are projections of a static selector over supplied hypothetical team eras, not live owner observations. C4j source winners and candidate inventories remain distinct: a textual Locale member-site count can include comments, function references and losing files, and is not an execution trace.

## Static areas and independence

The ignored analysis workspace already contained October12 C4o work: **18 Ghidra11 static export batches** with successful receipts, raw instruction and decompiler outputs, an independent LLVM decode, PE metadata, and a retained **17-record REA bundle** with snapshot. Their input hashes match the current installed inputs. The outputs were inspected for the specific adapter, conversion, branch and call-chain claims, not accepted merely because a process exited0. Decompiler register/calling-convention ambiguities were checked against instruction exports, including the F10 branch, Button conversion, palette miss and unit-era late-art condition.

| Area ID | Evidence used / bounded conclusion |
|---|---|
| UI-C4O-LOCALE-NUMBER | Ghidra11 EXE wrapper, localization export and PE imports; independent LLVM instruction decode plus literal/import resolution. Exact expression, double overload, form1 and shared localization DLL. |
| UI-C4O-LOCALE-ARGS | Ghidra11 Lookup/ConvertTextKey adapters, native parameter evaluation and textkey transform; public preserved native textkey trace. |
| UI-C4O-LOCALE-CASE | EXE templates and native string-parameter/key evaluation before the locale case transform. |
| UI-C4O-HOTKEY | Ghidra11 and retained REA assembly plus PE literal bytes: exact F10 match, no modifier effect, zero-result miss. |
| UI-C4O-BUTTON-TEXT | Ordinary Button adapter, unchecked Lua string conversion, internal text creation and null/empty setter path; retained REA branch corroboration. |
| UI-C4O-BUTTON-COLOR | Inherited adapter, float component conversion, constructors and concrete virtual store. |
| UI-C4O-PALETTE | Named four-color resolver, reverse active-skin stack, enabled layer order, global and context-default fallback; owner XML declaration DATA. |
| UI-C4O-UNIT-ERA | Owner/team interface path, descending era and conditional late-art branches, portrait/flag wrappers; public ICvTeam1::GetCurrentEra declaration and loaded rows. |
| UI-C4O-MODTEXT | Activation/action callbacks, UpdateDatabase registration and XML/SQL execution, dictionary update notification; independent registration decode; declared XML actions and schema reproduction. |

Formatter identity has **two independent static derivations**, not two differently worded readings of one decompilation: Ghidra's wrapper/library path and LLVM's instruction decoding tied to PE imports/literals. Both modules import the same localization DLL but their overload sets differ: the EXE's ToNumber uses double; the installed VP imports float/int/text for its callers. The sanitized import inventory records that distinction. The host's reimplementation is not the original library; SAME-FORMATTER identifies the intended provider and exact bridge, not universal conformance.

For evidence integrity, selected retained artifact digests are given without exposing private instructions or locations:

| Private evidence label | SHA256 |
|---|---|
| Ghidra11 ToNumber instruction export | `b54c147a9b197693222fd0baa622b9753647d0f2efa72bdee0ece9e5bbab1068` |
| Ghidra11 native FormatNumber instruction export | `e168b152caa121802cb6f0942d85307a3d1df8c62a4f5ac1fe305038ec5e80bf` |
| Independent LLVM ToNumber export | `7b34f6e2a8d5a617f454c05b03ba202003d0ab52763948473ac671e99cab3101` |
| Retained PE localization import/export inventory | `73f090e56549ff56f90b36c7379ebcd10f265c9a5e55055fda9b5df0beeb9d2b` |
| Retained REA evidence bundle,17 records | `4483bf6658b1acb33e5ee715adcce62fa1314117b6d0252145ff74c17015ca35` |
| Retained REA snapshot | `6a193ff935d8f5fe82a8c683dea771d4627c8f8f2cb73ec8e654d50de5583f61` |

## Gates, tool use and cleanup in this delivery run

The optional fresh static-analysis retry encountered **28 failed memory-gate checks**, at approximately60-second intervals from **2026-10-14 18:22:47 UTC through18:49:55 UTC**. Free commit ranged **578.01–7826.12 MiB**, always below8192. No new Ghidra process or REA target was opened. The separate disk-only DATA-write gate passed; observed minima across this run's checks were **C:64.70 GiB and D:90.66 GiB**, above10/60 GiB.

After the repeated DATA work and retained independent static evidence sufficed, the optional retry was withdrawn and its own foreground wait was cancelled by console interrupt; that command returned exit1. No unrelated process was targeted and no monitor remains. REA was inspected through two `binary_session` metadata calls; it was closed/not open both times, finally at **18:51:25 UTC**, with no analysis activity or provider binding. Thus this run made **0 new Ghidra11 batches, 2 REA status calls, 0 REA deep/static queries and 0 open_binary calls**. No close_binary was necessary because no session was opened. The saved17-record evidence bundle and snapshot are retained historical artifacts, not newly collected records. Historical Ghidra11 commands used MAXMEM=3G; the fresh memory gate was not bypassed by using another analyzer.

No game/engine/original DLL, CEG path, live-process memory read, REA dynamic tool, download, npm/npx command, fixture/pin/reference rewrite, installed-game/mod/save modification, push or merge occurred. Analysis artifacts remained ignored and outside the implementer handoff. Every new Git file is below1 MiB.

## Validation and limits

The isolated C4o suite has **7 computational families,41 rules (34 resolved,7 UNKNOWN),347 vectors**. Every resolved rule group has at least3 vectors and every computational family at least10. All nine suite runs and all nine self-tests passed. The inherited eight suites retain **125 families /4077 vectors**; the aggregate is **132 families /4424 vectors**. The117 top-level vector-file byte hashes are unchanged; all125 inherited vector files, including the8 under3d, match their launch Git contents. No inherited vector was removed or relabeled.

These are schema/reference/provenance/coverage checks, not engine or UI execution. DATA reproduction verifies rows, identities, declared inputs and bounded arithmetic; it does not prove native activation, full original-client behavior or pixels. The final summary and exact validation receipts are in [c4o-validation.json](c4o-validation.json). The unresolved provider/layout/lifecycle proposals remain [explicit](c4o-unresolved.md).

Local deliverable commits begin with `2805bbd` (contract/data) and `49d5175` (families/vectors/runner). This provenance, per-context handoff and status/report update form the third deliverable commit. No merge or push is authorized or performed.
