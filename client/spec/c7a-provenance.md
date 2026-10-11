# C7a — provenance and qualification limits

**Role: ANALYST under decision14a; implementer C7b receives `client/spec` only.**
This is the first contract pass for M4, not an implementation or acceptance
run. Worktree `C:/Dev/_Personal/_Mods/civ5-c7a`, branch `codex/C7a`, launch
base/main `3ec24bcc644c94d83df7c92092d07238511f47c4`. Work began
2026-10-11 07:28:13 UTC within the five-hour budget. No subagents were used.

## Evidence order and identities

Corpus/data were read and hashed first: mandate/HANDOFF, M3/C5 handoffs,
strategic-view/C6f contracts, CL3/CL4 open source, installed base/expansion/EUI/
VP Lua/XML and owner settings. The current plan governs historical handoff
wording: decision62 already selected strategic view. No owner `.env` was read.

[c7a-source-identities.json](c7a-source-identities.json) contains72 raw-byte
SHA-256 source identities, aliases, root mapping and input identities.
Candidate collection was wider than the selected subset; scenario/IGE files
are not substituted for owner EUI/VP sources. XML twins provide context
evidence, not a proven active load order. Runtime precedence of newly reached
contexts and TradeLogic includes remains Q-SOURCE. Lines cited in rules use
UTF-8 decoding with CRCRLF, CRLF and CR normalized to one newline; hashes
always cover original bytes, not normalized text.

| Protected owner input | Bytes | SHA-256 | C7a handling |
|---|---:|---|---|
| CL0 AutoSave_Post_0128 BC-0800.Civ5Save | 1842543 | `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff` | Hashed before copying and rechecked; private copy; not parsed or loaded. |
| CL0 astra-cl0-20261010.Civ5Save | 1983032 | `020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e` | Hashed before copying and rechecked; private copy; not parsed or loaded. |

Owner UserSettings.ini is DATA: TurnsBetweenAutosave=2,
NumAutosavesKept=20, AutoUnitCycle=0, QuickSelectionAdvance=0, quick combat/
movement enabled. Reading this does not authorize changing it, infer timer
enablement or prove original autosave phase. A source list/read never grants
permission to write the owner's real save folders.

Evidence classes on every rule are CORPUS, CORPUS-public, DATA, BINARY, UNKNOWN.
CORPUS means the identified installed/open source at its manifest hash.
No CORPUS-public rule was needed and nothing was downloaded. DATA explicitly
marks mandate/client-test requirements, including private directory, M4-P1
cadence, deterministic limits and view restoration. These are normative
project rules, not reconstructed executable behavior. BINARY rules are only
bounded observable semantics described below. UNKNOWN always names a proposal
in [c7a-unresolved.md](c7a-unresolved.md) and has no passing vectors.

## Bounded static areas under14a

After corpus/data, Ghidra11.0.3 headless was run on a private copy of the prior
analysis project, using the installed original executable as static data.
The target SHA-256 is
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
The tools and earlier project were read-only. Each pass selected named UI
area targets; no whole-executable port or decompiled implementation was made.
Ten headless passes produced59 successful bounded decompilation records,
all with explicit completed=true receipts. They are analysis receipts,
not59 native behavior tests. Private artefacts remain ignored; C7b consumes
the bounded contracts and vectors alone.

| Area ID / subarea | Private family targets | Resolved scope | Remaining limit |
|---|---:|---|---|
| UI-C7-SAVE: Bindings, FileList, DirectoryClasses | 23, shared with Load/FileTime below | Original save/quick zero-result bindings, list argument/count shape, original extension and relative normal/modded/auto/prev/quick classes. | Original file serialization, absolute profile resolution, scheduling/rotation/failure UI unqualified. |
| UI-C7-LOAD: Bindings, Header, PlayerChoseToLoadGame | Included in the23 above | Load wrapper zero results; header table or zero results; load event path plus cloud boolean/default false. | Native complete reload ordering and v2 header provider not established. |
| UI-C7-FILETIME: RawAndCompare | Included in the23 above | FILETIME high/low halves, failure arity, exact comparator sign. | Original list enumeration tie/order policy not generalized. |
| UI-C7-DIPLO: AILeaderMessage, RootLeave | 21 | Five-argument AI message, Lua boolean root flag, leave guarded by RootUp=false. | Native pending UI read safety, human wait, scene/queue acknowledgements and broad diplomatic state completion. |
| UI-C7-TIMER: Semaphore, Interrupt, EndTurnTimerUpdate | 15 | Native/UI-local semaphore distinction, interrupt increment behavior, float32 event transport. | Enabled timer runtime and scheduling/clock coupling not measured. |

Source-interface cross-checks use VP.Interfaces and VP.Game for native timer
method meaning. Integer enum/state values are checked against VP.Enums and
the pinned command contract. Only conclusions and named areas enter the
specification: no addresses, offsets, disassembly or decompiled source;
no pseudocode was needed. No executable patching, CEG work, original binary
execution or live-process memory reads occurred.

## Provisional R12 evidence, not a new C7a experiment

Read-only git blobs were pinned at
`dc2bfbef9f0ec5eb53c65967e44f63c45f5bd9de` from `codex/R12` in the
R12 worktree. The manifest retains each used blob hash. In particular,
`stand/evidence/r12-owner-game.json` is943697 bytes with SHA-256
`374fe452ef46956eb5614066adcbb2b93010aea965be391f23633d3f040095f1`.
It reports **PARTIAL**. Its source and results remain provisional until
R12/CL4 merge and requalification; C7a did not run or alter that worktree.

- Owner-game policy choice at T143: offered branches/policies; selected
  HONOR branch in the recorded R12 policy. This is conditional M4 coverage,
  outside canonical H130→H140.
- Mandatory player event at T178: MARKET_DEVELOPMENT parent18, choices60/61;
  selected60. A city event uses a different source and remains a separate gap.
- Organic states0/12/13/28/30 and trade/generous state41 evidence motivate
  explicit diplomatic decision chains. State12 is BLANK_DISCUSSION Back;
  state13's hostile answer is not Back and may have war consequences.
- Two native-filtered T139→T178 runs failed at request123 with the same
  deadline error after a declined native response. Matching124 observations/
  snapshots/non-PID journals prove failure repeatability, not a complete run.
- Two checkpoint continuations startT166 and report lastT189 but have status
  NOT RUN/runtime RUNNING in the pinned artifact; final save/reload is null.
- The intermediate T178 core-produced v2 reload is separately recorded PASS
  for the nine paths and observation bytes; it is not final-campaign reload.
  Bounded cooperative-war alternative cases also have producer-local reload
  receipts. Core v2 is not loadable by standalone EXE due to producer identity.
- Of34 unit cases marked PASS, only four use unchanged owner T139 for
  fortify/sleep/alert/wake; the rest include declared lab setups. Nineteen
  Rome worker-build cases are bounded coverage, not every map/legal context.
  No Congress or promotion occurrence was established by the organic trace.

The old main README claim that baseline unit commands lack fortify/Farm
generality and the newer R12 extension are both retained with their revisions.
CL4 already captures actual AutoSave requests when enabled; inspecting only
the generic CL3 event filter would miss its explicit engine override.

## Rule and vector receipt

| Family | CORPUS | DATA | BINARY | UNKNOWN | Vectors |
|---|---:|---:|---:|---:|---:|
| C7-CHOICE | 8 | 0 | 0 | 1 | 24 |
| C7-POPUP | 4 | 0 | 0 | 1 | 13 |
| C7-DIPLO | 4 | 0 | 2 | 1 | 18 |
| C7-TURN | 3 | 3 | 0 | 1 | 21 |
| C7-NOTIFY | 4 | 1 | 0 | 1 | 16 |
| C7-UNIT | 4 | 0 | 0 | 1 | 12 |
| C7-SAVE | 4 | 3 | 4 | 1 | 49 |
| C7-RELOAD | 2 | 3 | 1 | 1 | 19 |
| C7-TIMER | 2 | 0 | 3 | 1 | 19 |
| Total | 35 | 10 | 10 | 9 | 191 |

There are64 rules:55 bounded resolved rules and9 UNKNOWN groups. Every
resolved group has at least3 distinct vector stimuli; each of five
computational families has at least10. Counts and per-rule coverage are in
[c7a-vector-coverage.json](c7a-vector-coverage.json). Numeric boundary vectors
include strict wonder-animation completion, timer float32/countdown, FILETIME
ordering and private autosave-round counting. Provider cases include refusals,
separate choice domains, pending diplomacy and reload-generation reuse.

[c7a-validation.json](c7a-validation.json) records the executed checks and
validator identity. All passed:

| Suite | Families / vectors | Self-test |
|---|---|---|
| default | 56 / 1332 unchanged | 56 synthetic sets,49 rejection cases |
| 3d | 8 / 303 unchanged | 8 synthetic sets,27 rejection cases |
| sv | 18 / 1068 unchanged | 18 synthetic sets,34 rejection cases |
| m4 | 9 / 191 new | 9 synthetic sets,28 rejection cases |

The additive `--suite m4` validator also rejects missing/underfilled resolved
groups and rule/vector provenance mismatches. Old suite data, selectors and
results remain unchanged. This validates schema/references/coverage, not the
Lua scripts, client, core, renderer, game or expected runtime outcomes.

The interaction inventory has49 rows:41 2D-complete,6 world-dependent and2
3D-line groups. These are conditional classes, not49 observed dialogs.
The command map has51 bounded groups:20 mapped (8 contain provisional R12
extensions),18 ABI gaps,7 client providers,4 world providers,2 3D-line groups.
A mapped group may have several variants; counts are not button counts.

## Gates, scope and final meaning

Before every Ghidra run the free-commit gate was sampled using the prescribed
Win32_PerfFormattedData_PerfOS_Memory expression. Ten admission samples were
all above6144MiB; minimum16099.4MiB. Java used `-Xmx3G` / MAXMEM3G and at
most two analysis CPUs. C: free space was40.5GiB before corpus/project copy
and40.1GiB before the additional directory pass; all exceeded10GiB.
**Memory waits0; disk waits0.** No monitoring process was started or left running.
No process/file was killed or deleted to satisfy a gate. Gate receipts remain
with the private analysis evidence.

Only new allowed spec families/documents, the additive validator and the two
explicitly requested handoff/report summaries are tracked changes. No
client/src, client/tools other than contract_vectors.py, client/out, engine
implementation, fixture, pin, reference bundle, vp-src, installed game/mod/
save/launcher, main or another worktree was modified. The separately requested
final C7a impl-status is the sole write under the original main worktree.
All new git files are below1MiB. Local commits only; no push or merge.

**C7a contract delivery can be DONE while M4 remains NOT RUN.** M3 start
acceptance, human waiting, remaining native command/read/lifecycle gaps,
private save failure/reload integration, C6 visual omissions and owner-away
Astra conformance are explicit dependencies. Executable behavior and pixel
acceptance were deliberately not tested by this analyst task.
