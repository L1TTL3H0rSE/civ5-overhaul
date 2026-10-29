# C7c provenance and qualification

## 29 October: bounded original-header GameType dependency

The layout8 clarification in `c7c-handoff.md` was established by a targeted
reader/field-accessor/wrapper analysis of the same original EXE hash listed
below. Two read-only, no-analysis Ghidra runs exported six functions, each
under fresh resource gates. Root independently checked the assembly chain,
signed read width and the incompatible older-layout branch. Only layout8 is
admitted by this addition. Public enum declarations support names and values,
but do not independently establish the outer-header location.

The owner save hash `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`
was read and rehashed unchanged. Local checks covered seven byte values,
short prefixes, different string lengths and malformed framing. They are not
native malformed-save behavior or consumer acceptance. Private evidence SHA256:
`d1275726190dcee5cbb0d89dad1c2d96d7556700f08f9809254f67d98e8acf3c`;
reviewed source-only draft SHA256:
`e045ce6b82eac3aac9f690dbd7e0fa314fe72e8264acf8ba7a4e205d949148be`.
Earlier statements below about unread save contents describe the original
C7c investigation, not this separately scoped follow-up.

**ANALYST under mandate14a. Implementers receive client/spec only.** This
checkout started clean on `codex/C7c` from main
`e3c2b87d39cd430b8f4e641133ee3b10b6cdae5f`. It remains an analyst checkout;
concurrent CL9 engine and C5d client implementations are not assumed present.
The requested CL8 top sections were absent from the launch host documentation.

## Evidence order and identities

Corpus/source and read-only DATA were inspected first; static work was scoped
by area. [c7c-sources.json](c7c-sources.json) contains226 SHA-256 source/input
identities,35 context selections and the recursive include closure. Lua and
XML resolve independently under C4j; evaluated addin companions and C4l
secondary include enumeration are preserved. Original-byte hashes are distinct
from normalized line numbers. No original activation trace is claimed.

| Input | SHA-256 |
|---|---|
| CivilizationV_DX11.exe,16982584 bytes | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| CvLocalizationWin32Final Release.dll,822784 bytes | `9b783bc3828f3e56b9a117cd59fb4e8957b485da24569deb01a988db4c50eac4` |
| loaded localization.db | `38fcd7bbb2d78e9e031ef3e1458a283eca5a6d116c01ebe4b4b6ab3a0d0e466b` |
| loaded modded.db | `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4` |
| owner config.ini | `22de2b1e0f3f4693eb68907b2b38dcd3d04ea9db821b5239578eda10a80ecb4d` |

Installed game, mods, profile and loaded DB snapshots were read-only. Owner
save access was limited to65 names/sizes/timestamps, with no save contents read
or hashed. The final source verification rehashed all226 declared identities.
Denmark asset inspection read147 FPK tables and found one matching packed DDS
and no loose candidate; package, container and payload hashes are in
[c7c-tail.json](c7c-tail.json). It does not prove current cold Steam ownership.

Public VP sources support producer payloads and answer semantics; they are
labeled CORPUS-public, not binary/runtime observations. Existing C7a/C5c/C5e,
C4j/C4l/C4o and host CL5–CL7 contracts retain their own provenance. The loaded
core/DB/command contract is not inferred from an upstream version number.

## Static areas and tools

[c7c-provenance.json](c7c-provenance.json) identifies all20 BINARY areas,
methods, matching rule groups, target identities,94 private export/assembly
hash pairs,51 retained C4g provider receipt hashes, analyzer batches and gates.
Only behavior, identities and hashes cross the analyst boundary; no addresses,
offsets, disassembly, decompiled implementation or private artifact paths are
included in the consumer contract.

| Area group | What was established |
|---|---|
| UI-C7C-SAVE-FILELIST / HEADER / REQUIREMENTS | Actual zero-based append/count, directory/filter groups, optional-argument slot quirk,13-field projection, local/cloud requirement differences and compatibility statuses. |
| UI-C7C-SAVE-TIME / DELETE / CLOUD / PROVIDERS | FILETIME order/failure returns, shell-delete acceptance/result, ten cloud slots, write Boolean and exact32-bit quota gate, save/load wrapper outcomes. |
| UI-C7C-PREGAME / PRESENTATION | Current-session ownership, checked/conversion argument shapes, zero-results versus0, suppression/loaded state, scratch bridge and explicit map-preview delegation gap. |
| UI-C7C-CASE-ROUTE / UPPER / LOWER / TABLES / CONTEXT / LOCALE | Literal formatter route, UTF8/UTF16 mapping, embedded old-version data, expansions, cased/soft-dotted/combining context and active-locale branches. |
| UI-C7C-TEXTBUTTON / DLC-PAK / ART-MODE | Text receiver extent/reanchor path, eligible package Pak lookup and reload flags/profile percentages. |
| UI-C7C-POPUP-ENUM / ENDGAME-PRODUCER | Actual priority numbers and ordinary core-victory→typed EndGameShow payload. Global event delivery remains unmeasured. |

Direct **Ghidra11.0.3 ran14 launches with maximum heap3G** on own copies:
11 export batches, two successful finder batches and one failed finder
compilation. There are13 successful script launches and94 distinct function
exports. The failed `endfind` process returned0 despite script errors; it is
recorded as failed, then the corrected `endfind2` succeeded. No game target was
executed. Calling-convention artifacts in pseudocode were checked against
assembly for the file-list index, optional argument, output Boolean and quota
branches; the pseudocode alone was not treated as an exact return contract.

**REA opened one session**, used static queries only and retained31 evidence
records. Its provider reports Ghidra12.1.4, distinct from the direct Ghidra11
tool. First analysis took approximately six minutes. The complete evidence
bundle was saved before successful close; the close snapshot has zero
primitive/workflow journal entries. No dynamic tool or persistent registration
was used. Bundle SHA-256:
`210c256c1be18154456bfc9d0f43a6f29801df0d05a023330ac835d7f97219d8`.
Close snapshot SHA-256:
`ae9db234e3f877509baa69d3b5c651d548c7418d57aaa567646d86fe2f05ddf1`.
REA is closed; no C7c monitor or analysis Java process remains.

## Resource gates and deviation

Before each Ghidra launch and REA open, free commit passed8192MiB; all disk
admissions passed C≥10GiB and D≥60GiB. The exact requested CIM calculation was
used. Copies, exports and snapshots stayed inside the ignored analyst area;
Ghidra source projects/tools remained read-only. No process was killed or file
deleted to free resources.

**Recheck cadence was not fully conformant.** Four sampled memory gates
failed. Three were rechecked too early; the fourth used a nominal60-second
wait, measured59.903seconds between samples. Subsequent launcher logic enforced
a60-second cooldown. This correction does not erase the earlier deviation.

| Failed UTC sample | Free commit MiB | Next sample UTC | Observed interval | Disposition |
|---|---:|---|---:|---|
| 2026-10-14 22:22:48.008 | 7509.227 | 22:23:03.861 | 15.853s | Early recheck during copy-admission check; next analyzer admission passed. |
| 2026-10-14 22:32:02.130 | 8167.152 | 22:32:17.033 | 14.902s | Early recheck; analyzer then admitted above threshold. |
| 2026-10-14 22:32:47.984 | 8056.523 | 22:33:15.437 | 27.453s | Early recheck; analyzer then admitted above threshold. |
| 2026-10-14 22:33:36.535 | 7916.195 | 22:34:36.438 | 59.903s | Nominal60-second wait; analyzer then admitted above threshold. |

There were zero failed disk gates. The final evidence/close admission sampled
free commit8979.555MiB, C70.322GiB and D79.222GiB. Full timestamped samples and
gate/run log hashes are in the provenance JSON. Source/DATA work continued
between analysis steps; no background monitor was left running.

## Validation and scope

Eight computational families:87 groups,79 resolved plus8 UNKNOWN,277 vectors.
Every resolved group has at least3 vectors and every family at least10.
UNKNOWN groups retain proposals and cannot be passing vectors. The runner
adds isolated `--suite c7c` selection and source manifests; inherited suite
inventories and all132 inherited vector files remain byte-identical.

| Suite | Families | Vectors | Document validation and self-test |
|---|---:|---:|---|
| c2 | 67 | 1840 | PASS |
| 3d | 8 | 303 | PASS |
| sv | 18 | 1068 | PASS |
| m4 | 9 | 191 | PASS |
| c5c | 7 | 200 | PASS |
| c4l | 8 | 222 | PASS |
| c6h | 3 | 141 | PASS |
| c5e | 5 | 112 | PASS |
| c4o | 7 | 347 | PASS |
| c7c | 8 | 277 | PASS |

[c7c-verification.json](c7c-verification.json) retains20 successful suite /
self-test results, inherited SHA-256 identities and source/boundary checks.
C7c self-test has8 synthetic family sets and31 rejection cases. These results
are schema/reference/provenance validation only. Combined evidence/contract
consistency and Ponytail complexity self-review was performed; it is not an
independent review. No tests execute a native or client implementation.

No game, engine, original DLL, live-process memory, attached Lua, UI preview,
download, npm/npx, CEG or binary patch was used. Installed assets/mods/saves,
launcher, fixtures, pins, reference bundle, vp-src and other worktrees were not
modified. The sole explicit external write is the requested final C7c pipeline
status. New tracked files remain below1MiB; no analysis artifacts are tracked.

Deliveries are three local commits: `ef85d4c` contract/data, `09bcc6f`
families/vectors with final provider clarifications, and this handoff/report
commit. Its full hash is recorded in the external final pipeline status to
avoid a self-referential commit identifier. No push/merge was performed.
Execution, repeatability, engine/core parity, original conformance, private
reload equality and encounter coverage all remain separately NOT RUN here.
