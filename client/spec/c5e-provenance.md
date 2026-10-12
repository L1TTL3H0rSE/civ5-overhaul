# C5e — Provenance, validation and limits

**STATUS: PARTIAL — ANALYST under mandate14a, branch codex/C5e.** Implementers
receive **client/spec only**, not private binary-analysis output. Launch HEAD
was `2df6c05071749a609c34d2eeb99a9ffe81f6a3a5`. Work followed corpus/data first,
then static analysis by area, then [measurement proposals](c5e-unresolved.md).

## Scope and evidence classification

The task applies mandate decisions21,22/14a,27,83,87,88, C5b §8bl, C5c §8bg and
§9a/§9b. Initial inputs were C5b open questions/evidence, C5c contract, C7a
Q-DIPLO/Q-HUMAN-WAIT, M3/M4 command maps, C7b handoff, C5/C7 families, CL5/R12
retained evidence, the core README's CL5 contract and REPORT C5b/CL7 sections.
Concurrent C4m client sources and CL8 engine work were not changed.

[c5e-diplo.json](c5e-diplo.json) supplies 42 hashed file identities, including
the nine mod descriptors, line normalization, C4j selection evidence, numeric
enums, retained labels, seven observed pending states, exact T128 receipts,
15 bounded answer rows and all 35 rules. CORPUS is the selected installed Lua/XML;
CORPUS-public is readable VP DLL source; DATA is a retained receipt or explicitly
identified adapter requirement; BINARY cites a static area/slice. Each UNKNOWN
has a proposal. Source facts and required adapter behavior are stated separately.

C4j's owner-nine-active VFS reconstruction selects EUI Root/TradeLogic,
VP Discussion and CP DiploTrade XML. DiploTrade Lua comes from the installed
EUI Improvements skin. NotificationPanel and SimpleDiploTrade are relevant
cross-context consumers; DiploCorner has no leader-message listener in this
selected source. No DiplomacyUIAddin appears in the nine sealed descriptors.
This is source selection for the specified profile, not a new native VFS trace.

## Retained owner data

The CL5 canonical receipt was read and hashed again:
`17acc0450e8ddb252daee199e5da34e5a28de8850dbeac9bfebd56e23b27cfd2`, 3,881,717 bytes.
The manifest separately seals the localization database and diplomacy/offer/
action journals. Localization used SQLite read-only mode and SELECTs.
Save inputs were not written. No retained run or journal was regenerated.

| Decision | Recorded state and source control | Exact recorded request | Retained result |
|---|---|---|---|
| T128 first | Speaker9, state12; Discussion Back | `1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -` | Friendship [1,1] before and after |
| T128 second | Speaker16, state4; Trade Refuse | `1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -` | declined; scratch after is empty |

The first speech is not a state28 friendship invitation. The second offer's
optional Equalize and ACCEPT/PROPOSE label remain conditional on an unrecorded
native value. Seven observed states (0,4,12,13,28,30,41) are an evidence union,
not exhaustive future reachability. Public producer animation/data predictions
are explicitly distinguished from recorded callback fields.

## Static areas and retained tools

The inspected executable SHA-256 is
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
Ghidra **11.0.3**, MAXMEM=3G, ran eight bounded batches against a private copied
project, producing 37 target exports. Existing tools/project inputs were read-only.
REA was the session-only static server; its provider reported Ghidra **12.1.4**,
so REA evidence is not mislabeled as Ghidra11 output. Branch conclusions were
checked against instruction views. Decompiler success alone was not treated
as full function coverage or proof of event order.

| Binary area | Bounded findings | Remaining boundary |
|---|---|---|
| UI-C5E-DISPATCH | Five payload arguments; initialization/victory guards; first/current/queued speaker branches; priorities63/64/65; startup context; separate scene consumers | Total listener/frame order and application-state entry/exit |
| UI-C5E-ROOT | Lua truth conversion and GetLeaderHeadRootUp; separate native waiting predicates | Entry reset, focus and interface-mode synchronization |
| UI-C5E-ANS | Propose/Equalize native AI route; no-deal-in-transit gate | Complete pending provider/hook behavior and actual T128 value |
| UI-C5E-EXIT | RootUp no-op, FIFO advance versus final completion; zero-argument Leaving payload | Actual Leaving emission point and acknowledgement lifecycle |

The private evidence index maps these slices to retained exports and excludes
misleading discovery labels from semantic conclusions: registration is not
dispatch, startup initialization is not leader Begin, and a reference counter
is not interface-mode transition. No addresses, offsets, instruction listings
or decompiled implementation are exported in this handoff. No protection bypass,
CEG analysis or live-process memory access was performed.

REA's complete evidence bundle was saved **before** successful close: 29 retained
evidence records (not 29 tool calls). Bundle SHA-256
`41eff7341b5ebee7599a70096e76bddf54e088581980f9cffdfbb0c1b301a7aa`, 188,510 bytes;
close snapshot SHA-256
`61e4048dfdca3b34ff9c1b5e41a6574e944eb6a2551783b1150a20a8bc5bd47c`, 190,105 bytes.
Raw analysis remains ignored and private. All eight Ghidra batches exited0;
REA close succeeded. No monitor was started or left running.

## Gates and protected inputs

All 12 recorded gate samples passed; **zero waits**. Free commit before REA
open was 21,974.17 MiB; the minimum Ghidra launch sample was **9,947.69 MiB**,
above 8,192 MiB. Minimum recorded free disk was **89.01 GiB on C:** and
**142.09 GiB on D:**, above 10/60 GiB. The copied project and evidence writes
followed disk checks. No deletion or process kill was used to satisfy a gate.

The game, engine, client and attached Lua were **NOT RUN**. Installed game,
mods, launcher, saves, fixtures, pins, reference bundles, vp-src and other
worktrees were not modified. The main worktree's .env was not read. The sole
explicit external write is the requested final C5e pipeline status. No downloads,
npm/npx, REA registration, push or merge occurred. All new tracked files are
below 1 MiB. HANDOFF's H1 remains on line1, unchanged.

## Validation and completion accounting

Five new computational families contain **35 rules: 30 resolved groups and five
UNKNOWN groups; 112 vectors**. Every resolved group has at least three stimuli;
every family has at least ten vectors. UNKNOWN is a proposal, not a PASS.

| Suite | Families | Vectors | Self-test rejected invalid examples |
|---|---:|---:|---:|
| c2 | 67 | 1840 | 68 |
| 3d | 8 | 303 | 27 |
| sv | 18 | 1068 | 34 |
| m4 | 9 | 191 | 28 |
| c5c | 7 | 200 | 30 |
| c4l | 8 | 222 | 59 |
| c6h | 3 | 141 | 34 |
| c5e | 5 | 112 | 44 |

For each suite, `python client/tools/contract_vectors.py --suite SUITE` and the
same command with `--self-test` passed. Total: **125 families / 4,077 vectors**.
The 120 inherited vector files (3,965 vectors) remain byte-identical to launch;
comparison uses the launch hash inventory and Git checkout filters for CRLF.
The [validation receipt](c5e-validation.json) records schema/reference checks,
rule/manifest consistency, per-group coverage, size and private-data checks.
These are document checks, not execution, repeatability or native conformance.

| Requested area | Status | Reason |
|---|---|---|
| 1 Dispatch | PARTIAL | Payload/queue/source routes established; delivery/mode timing unmeasured |
| 2 Answers | PARTIAL | Bounded terminal calls and edits mapped; full control/provider closure incomplete |
| 3 Exit/resume | PARTIAL | Native leave gates and CL5 continuation established; hooks/acknowledgements unqualified |
| 4 Text | SETTLED, bounded | Both retained speeches and source labels; overlong/other-locale/pixel cases excluded |
| 5 T128 vectors | PARTIAL, 2/2 answer mappings | Required Back/Refuse mapped; optional second-screen controls and original UI not measured |

Thus **areas settled1/5; T128 decisions mapped2/2**. No C5b human-action,
context-lifecycle or pixel PASS count is increased. Commits are separated into
contract/data (`34a248f`), families/validator (`4fee8ba`), and the commit containing
this handoff/report. Their full hashes are recorded in the requested final status.
