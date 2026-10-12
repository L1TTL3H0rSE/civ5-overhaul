# C4j provenance and verification

C4j is the **ANALYST** under decision 14a. Implementers receive `client/spec`
only. Work started 2026-10-12 00:39:31 UTC in `civ5-c4j`, on `codex/C4j`, from
main HEAD `7d4b6024d1c63313ce9e15b36fb12b45d5e69cea`. The task had a five-hour
maximum; it did not authorize runtime game/engine measurements. Local commits
only; no push or merge.

## Evidence order and inputs

The first pass read C4h's open questions, C4g's contract/unresolved ledger,
C4h handoff (CL-C4G-ART-DATA/MOD-REGISTRY), the M2 manifest and its parts,
C4h final failures, CL6 evidence, REPORT and the specified plan mandate/brief
sections. Source/DATA inventory preceded new static analysis. All 435 corpus
source hashes and every manifest-part hash were checked; the independent
literal include extraction agrees with the manifest's 382 sites and found no
dynamic include expression.

| Input | Identity / use |
|---|---|
| Installed CivilizationV_DX11.exe | SHA256 `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`; static UI areas only |
| Installed lua51_Win32.dll | SHA256 `f58ceffeb317e42b7691d823b0db4da63da0b988d2b381ccec9c3c18a58c0e35`; static dense-array traversal used for the preserved package list; never loaded as code |
| Loaded modded.db | SHA256 `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`; 7,582,720 bytes; gameplay-loaded art input from the preserved R12 input set |
| Current cold Civ5DebugDatabase.db | SHA256 `0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c`; different rows; explicitly excluded from the owner art derivation |
| Current Civ5ModsDatabase.db | SHA256 `2c955b0c34cb65d3fe8c3f16091d935697d4c2df37eec05c6429cb323dd71d44`; 1,286,144 bytes; nine Enabled, zero Activated source rows |
| SQLite 3.7.17 source | Pinned source SHA256 `38286d912279110582e1eb2dcc3758e8eec504c613dee1c739d77bd3b84c110b`; standalone analyst reader compiled locally, sources opened READONLY then backed up into memory |
| CL0 game-session Lua.log | SHA256 `a7fe03b15c0a38b9a4a81477249275f5c92e29031c5892a511cc76cb3d4c8446`; historical package/mod membership, with source print-loop and static array-traversal qualification; not a new activation trace |
| Installed nine .modinfo files | All paths, hashes, IDs, versions and 47 entry declarations in vfs-winners.json; 22 are InGameUIAddin |
| Installed game and mod Lua/XML/resources | Read-only source identities and candidate rows in the artifacts; all 147 FPK entry tables inspected, no Lua entries found |

The loaded ArtDefine counts match CL6: UnitInfos **274**, UnitInfoMemberInfos
**406**, UnitMemberInfos **367**, LandmarkTypes **178**, Landmarks **667**.
The cold counts are 204/302/291/142/497 and do not qualify the loaded result.
ArtDefine_LandmarkTypes is retained as an inventory fact; the native shared
Lua landmark index instead uses the documented Landmarks UNION query.

SQLite tests reproduced the active-mod scan, Type-bound addin join and import
natural join. The 22-entry addin order uses an automatic covering index, not
descriptor order. The ModFiles join uses its primary key. All 274 per-unit
member queries were independently rerun and matched the ordered attachment
derivation. The source ModsDB was never updated: only its transient in-memory
backup received the nine activation flags.

## Static UI areas

| Area ID | Bounded result |
|---|---|
| UI-C4J-ART-UNITS | Exact unit/member/attachment queries, dictionary registration, projection keys, member-count acceptance, supplied scale/count parameters and member model strings |
| UI-C4J-ART-LANDMARKS | Shared type UNION, nine-column attachment read, era/state conversions, Resources and nested Improvements projections |
| UI-C4J-ART-WONDERS | Base/package XML source route, record order, first Type registration, first state model/scale and sparse Lua keys |
| UI-C4J-ART-PACKAGE-ORDER | Ordered package list construction, WonderDefines declaration traversal and installed Lua array iteration; qualification of the historical CL0 sequence |
| UI-C4J-VFS-MODS | Native activation/entry-point queries, bounded dependency/action processing, and distinction from descriptor/query order |
| UI-C4J-VFS-IMPORT | Native ModFiles query, missing-file skip, replacement, last-appended Modding mount and ASCII basename keys |
| UI-C4J-VFS-MOUNTS | Common/Gameplay/UISkin eligibility, directory exclusions, XML special flags, Shared route and ordinary reverse-overlay lookup |
| UI-C4J-VFS-INCLUDE | Case-sensitive Lua pattern wrapper, CRC/bucket/chain enumeration, table refresh and additional-index boundary |
| UI-C4J-VFS-OPEN | Indexed-directory prefix versus explicit physical open, UI companion pre-resolution and matched/opened path distinction |

Existing C4g ArtInfo publication/listener evidence is reused as
`UI-C4G-ARTINFO`; it is not presented as a newly measured event lifecycle.
Private analysis used Ghidra **11.0.3 headless**, a copied C4g project and local
Microsoft JDK 17. Installed tools and old worktrees were read-only. Relevant
native control-flow branches were checked against static instructions where
decompiler calling conventions were incomplete. Speculative helper labels or
incorrect function boundaries were not treated as evidence. No decompiled
implementation, addresses or disassembly were copied into public contracts.

## Resource gates and limits

The local gate ledger has **34 samples**: the initial project-copy check and
33 headless admissions. Every sample passed; **zero waits** were required.
Minimum recorded free commit was **12,587.945 MB**, C: free **92.9607 GB**,
D: free **248.4446 GB**. Thresholds were 6,144 MB / 10 GB / 60 GB. Every headless
JVM used **MAXMEM=3G**. No monitor was started; all headless calls completed and
no C4j Java process remained at the final check. No deletion or forced process
termination was used to obtain admission.

All private outputs, the copied Ghidra project, temporary reader and calculation
scripts are confined to ignored UI analysis area directories in this worktree.
No installed executable/DLL was executed, no engine/client was launched, no
live-process memory was read, no CEG/REA was used and nothing was downloaded.
Installed files, mods, saves, launcher, fixtures, pins, reference bundles,
vp-src, main and other worktrees were not modified. The one explicitly requested
external write is the main-worktree C4j pipeline `impl-status.md`. Main's `.env`
was not read. C4i's client implementation and CL7's engine work were untouched.

## Public artifact identities

Each new tracked file is below 1 MiB. Canonical hashes below cover parsed JSON
serialized as UTF-8 with sorted object keys, no whitespace, `ensure_ascii=false`
and no trailing newline. Arrays preserve order. The raw hashes identify the
delivered LF bytes, including their final newline.

| Artifact | Raw SHA256 | Canonical parsed-payload SHA256 |
|---|---|---|
| art-registries.json | `9566c113af659166169ac13a1059d156bebea7d6133db365784d35257bbf7e2e` | `1a5cf18b326fb52ad88e1e6af1fc7da7c487776a66aa9c6d78e47b8485e9d0fc` |
| vfs-winners.json | `d4baedf835a074e6e291683bf1f9a290c41e2dec92b741910cfd1622413f9bef` | `34607e757c28384604774d84eb67151f1be74e8a5ca432c93e4b73425adfbfeb` |

The six per-registry canonical hashes are in art-registries.json and its
companion document. The ordered import-query row list has its own canonical
hash in vfs-winners.json. The two new vector files have raw SHA256:
ARTREG `45302def1f18cff03c111ac2b2d937cb5c41e42cda56ae928758c67cfc55c85d`;
VFS `74d96a6362dd89ba4662bc931d9ddcbfa55d300f315867bc721629945febe4f3`.

## Verification and interpretation

| Check | Result | Scope |
|---|---|---|
| Default contract_vectors.py | PASS, 67 families / 1840 vectors | Schema/references; 1765 inherited + 75 new |
| Default --self-test | PASS, 67 synthetic families / 68 rejection cases | Includes both new families' group coverage/provenance rejections |
| --suite 3d; its --self-test | PASS, 303 vectors; 8 families / 27 rejection cases | Existing suite unchanged |
| --suite sv; its --self-test | PASS, 1068 vectors; 18 families / 34 rejection cases | Existing suite unchanged |
| --suite m4; its --self-test | PASS, 191 vectors; 9 families / 28 rejection cases | Existing suite unchanged |
| Inherited contract/vector Git identities | PASS, all 201 files unchanged from launch HEAD | No old expectation, family member or tolerance edited |
| Owner derivation checks | PASS, six registry hashes, sparse Wonder keys, 274 member queries, 667 landmark attachments, 55 final collision winners, all 382 include-site references | Analyst computations against identified DATA |
| Final source integrity | PASS, 1823 input hashes unchanged, nine descriptors rechecked, all imported candidates' existence rechecked | Read-only source stability, including EXE, loaded DB and ModsDB |
| git diff --check; new-file size and private-detail scans | PASS | Delivery hygiene |
| New client behavior / native ArtInfo parity / full native include list / owner HUD pixels | NOT RUN / NOT VERIFIED | No game, client or engine execution authorized for C4j |

This was a combined contract/provenance/Ponytail **self-review**, not independent
review. The validator change is 29 additive lines limited to the two new family
names and their checks. No runtime abstraction, engine export, fallback module,
asset repair, fixture rewrite or expectation relaxation was added. Remaining
UNKNOWNs and their proposals are in [c4j-unresolved.md](c4j-unresolved.md).
