# C5c provenance, tools and verification

ANALYST under decision 22 / 14a. C5b/C7b consume client/spec only.

## Identity and evidence order

Launch branch codex/C5c at 223dfa146edb0a1f1167193ac6635af2307394ad. Work began 2026-10-12 01:24:25 UTC with a five-hour ceiling (06:24:25 UTC). Documentary work completed before that ceiling. The main worktree was read-only apart from the explicitly requested pipeline status file; its .env was never read. No rebase/merge follows later main changes.

Read C5a/C7a unresolved lists, command maps, handoffs and family tables first, then the CL5/CL6 engine boundary and mandate/brief. Mandate decision 82 was absent from this launch snapshot; its current main text was read without modifying either plan. Installed Lua/XML/settings and the nine mod descriptors were examined before contracting exe behavior. Public engine code settled core ownership, rather than assigning it to the executable.

The manifest [c5c-turnflow.json](c5c-turnflow.json) holds 37 raw-byte SHA-256 source identities, normalized-line citations, all nine rechecked descriptor identities, area evidence IDs and hashes of 61 bounded Ghidra assembly exports. Some exports are exploratory candidates; presence in that inventory alone does not make a rule. The copied executable was rehashed at completion and is exactly 5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf. All 37 source hashes matched on the final read. A descriptor match is not an observed loaded VFS/include order.

## Tool choice by area

| Area | What settled static rules | Approximate investigation effort | Remaining boundary |
|---|---|---|---|
| Q-POPUP | REA request conversion, admission, bypass/drain/ack and context priority; Ghidra11 immediate/native consumers; Lua nested choice paths | about 15 min | request persistence, reentrant callbacks, global delivery |
| G07/G12 | Public engine blocker/control call sites; Ghidra11 canEnd/dirty/turn wrappers; REA channel and parent-update corroboration | about 6 min | serial/update scheduling and frame acceptance |
| G02 | Ghidra11 CanDoInterfaceMode and both modifier providers; REA mode-transition assembly; source action/world/production/research tuples | about 5 min | provider synchronization, stale state, actual source winner |
| Q-TIMER | Ghidra11 increment/decrement/interrupt; REA event allocation corroboration; public clocks and Lua display math | about 4 min | enabled runtime display and excluded invalid durations |
| Q-AUTO/Q-SAVE-UI/Q-LOAD | REA autosave branches/name arithmetic and queue teardown; Ghidra11 save/quick/load wrappers and stop/cleanup; corpus menu handlers | about 12 min | IO failure surface, full bootstrap and rollback |

These are rough analyst estimates for interleaved investigation, not isolated speed measurements, and must not be summed as exclusive wall time. Both tools contributed to all five areas in the roles shown. REA was strongest for connected request-state paths and retained evidence; the reused Ghidra11 project was faster for missing small wrapper functions. Corpus/public source remained the authority for engine-owned clocks and gameplay gates.

## Measured REA/Ghidra observations

REA 6.4.0 used Ghidra 12.1.4 static tools only on the verified copy. The first procedure-assembly query after open_binary took 257.196 seconds, including auto-analysis. Warm queries were generally subsecond in this run; no isolated per-area latency benchmark or Java peak-memory monitor was run. This agrees with a significant cold-start cost, but does not reproduce RP1's exact timing/memory result.

REA reported missing procedures for some short wrappers, including CanDoInterfaceMode/QuickSave routes. Ghidra11 recovered the bounded targets using the copied prior project. Pseudocode lost branches or calling-convention arguments, so important request admission, acknowledgement, priority, mode, save/retention and cleanup branches were checked in assembly. No claim relies solely on a dropped pseudocode branch. General indirect dispatch and asynchronous lifecycle composition were not promoted to complete scheduling proof.

Five successful Ghidra11 batches took 11.149, 7.906, 7.797, 7.868 and 9.364 seconds (44.084 seconds total process time), excluding project copy and setup. Java used -Xmx3G, the MAXMEM=3G cap, with home/cache/temp inside the private analysis directory. Two setup failures were corrected: launcher class-loader setup and Windows wildcard expansion of the program selector. One failed selector batch is logged at 3.094 seconds. Two overlapping-function exports remained unavailable in Ghidra11; corresponding important popup branches were checked with REA instead. No binary bytes were patched.

Before closing REA, its complete bundle was saved and re-read: 124 retained records, zero authored REA unknown objects, 1,127,756 bytes; SHA-256 4ca6316fc8f8f5a4f38c12ecc6fadf873f77c753a9226007666bd929c5164072. Analyst UNKNOWNs are the seven explicit groups in this delivery, so zero provider unknown objects does not mean zero unresolved questions. close_binary completed successfully. The bundle and address-bearing exports remain ignored analyst artifacts; only sanitized facts/identities cross this handoff.

## Gates and limits

Memory admission required free commit at least 8192 MiB before open_binary and every headless batch. Large-write admission required C: at least 10 GiB and D: at least 60 GiB. No threshold failed: zero waits, zero 60-second rechecks. Retained samples range down to 12109.60 MiB free commit, 92.50 GiB C: and 241.28 GiB D: (the minimum sample is at final export, not a process-launch gate). The last headless launch had 12397.40 MiB free commit. No process was killed or storage deleted for admission. No monitor was started or left running.

No game/engine execution, live-process memory, CEG, dynamic REA/observe tool, installed corpus modification, save write, download, npm/npx, REA registration, push or merge occurred. The copied analysis project and all raw artifacts remained in the allowed ignored analysis tree. New tracked files are each below 1 MiB. Only client/spec, the additive validator extension, the requested HANDOFF paragraph/REPORT section and the explicitly authorized external status are deliverables.

## Verification result

| Suite | Families | Vectors | Self-test rejection cases | Result |
|---|---:|---:|---:|---|
| default | 65 | 1765 | 58 | PASS, unchanged vectors |
| 3d | 8 | 303 | 27 | PASS, unchanged vectors |
| sv | 18 | 1068 | 34 | PASS, unchanged vectors |
| m4 | 9 | 191 | 28 | PASS, unchanged vectors |
| c5c | 7 | 200 | 30 | PASS, new suite |

All self-tests also passed their synthetic family sets and rule-name parsing. Every one of 56 resolved C5c rule groups has at least three distinct vectors; all seven computational families exceed ten. The seven UNKNOWN rows have no passing vectors. Manifest/table rule identities and provenance match, asset references resolve, private-location scans and 1 MiB checks pass. Existing tracked vector files have no diff from launch HEAD. These are schema/reference/coverage results, not a Lua execution, engine experiment, UI acceptance, save/reload equality or original conformance PASS.

Final Ponytail/scope review was a self-review, not independent review. It corrected two important provider details before publication: ordinary city production reads UI native modifiers, and the button mission path forwards Alt=false/Shift=false. It also retained float32 countdown expectations and insertion-before-callback order on popup requeue. No behavior driver, rendering change, dependency or engine test was added.

## Local commits

1. 656c341 — contract and turnflow manifest.
2. 8c6e309 — seven families, 200 vectors and additive isolated validator suite.
3. The handoff/provenance commit is identified in the pipeline status after commit creation; no self-referential hash is embedded here.
