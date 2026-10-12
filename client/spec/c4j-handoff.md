# C4j handoff — deterministic UI DATA for C4i's successor

**STATUS: PARTIAL — ANALYST 14a, `codex/C4j`. Implementers receive `client/spec` only.**
All six fresh ArtInfo construction algorithms are contracted. Owner DATA results
are supplied for an explicit normal scale/count profile. All 55 duplicate mod
import buckets have final winners; four additional physical FPK-container
winners remain open. Of 382 corpus include sites, 374 have derived first-match
winners, one has a partial all-match sequence and seven retain UNKNOWN outcomes.
This does not change CL6's finding that the engine cannot supply these UI registries.

## What to implement

1. **Establish a UI-owned DATA profile.** Identify the gameplay-loaded database,
   active UI mod/version set, package modes, chosen UI set/platform, SQL query
   profile and graphics scale/count parameters. The cold DebugDB and Enabled
   mod cache are not substitutes. Use the supplied JSON as the owner derivation
   oracle, not as a universal hardcoded database or a new engine capability.
2. **Build all six art registries before their consumers run.** Follow
   [c4j-art-registries.md](c4j-art-registries.md) and
   [C4-ARTREG](contracts/C4-ARTREG.md). Preserve ordered unit/member links,
   float32 scales, the 32-member group limit, shared sparse landmark indices,
   nested integer keys and Wonder duplicate holes. Keep model attachments even
   when multiple native records collapse to one Lua selector key. Supply the
   explicit graphics parameters; the preserved native session's final mode is
   not inferred by this analysis.
3. **Publish the shared ArtInfo object.** Reuse the C4g table/listener contract.
   Contexts share the outer table; each of the three refresh families replaces
   only its appropriate children. Do not create placeholder empty ArtInfo tables
   or a synthetic framework-ready flag. Exact hot-refresh timing remains open.
4. **Build mod/API rows from the selected UI mod registry.** Follow
   [c4j-vfs-rules.md](c4j-vfs-rules.md) and [C4-VFS](contracts/C4-VFS.md).
   Preserve the distinct active query order, dependency/action order, import
   query order and 22-entry InGameUIAddin query order. The supplied nine
   descriptors contain 47 declarations of all entry types. Use the existing
   C4g Lua API signatures and value conversions; these data rules do not change
   wrapper argument/return contracts.
5. **Mount eligible sources and select companions independently.** Implement
   last-existing imported replacement and missing-file fallthrough. Include
   Common/Gameplay package roots, notably Shared's XML/Lua twins and
   Expansion1's Gameplay TutorialChecks, independently of Expansion2 UI-skin
   eligibility. WorldView XML is CP's while its Lua is VP's. The JSON maps all
   12 relevant final C4h failure rows to exact source hashes.
6. **Keep include matching and opening separate.** Use case-sensitive Lua
   patterns, the supplied/global-plus-additional list, bucket/chain order and
   repeat execution. Preserve returned matched paths separately from opened
   source identities. GenericPopup's 21-path ordinary prefix can reopen VP/EUI
   or Expansion2 code through VFS. Do not drop the still-unqualified additional
   pass or silently satisfy a request from an unmounted directory.
7. **Add actual behavior adapters for the 75 new vectors.** The analyst changed
   only the schema validator, adding the two new families and their minimum
   three-vector group coverage. Implement C4-ARTREG's 36 and C4-VFS's 39 vectors
   without weakening the inherited expected results. Emit NOT RUN/UNKNOWN for
   unsupported observations; schema PASS is not client execution.

## Owner outputs and source identity

| Artifact | Bytes in delivered LF file | Raw SHA256 |
|---|---:|---|
| [art-registries.json](art-registries.json) | 471393 | `9566c113af659166169ac13a1059d156bebea7d6133db365784d35257bbf7e2e` |
| [vfs-winners.json](vfs-winners.json) | 712791 | `d4baedf835a074e6e291683bf1f9a290c41e2dec92b741910cfd1622413f9bef` |

Art registry counts are Units **207**, UniqueUnits **67**, UnitMembers **367**,
Wonders **76**, Resources **92**, Improvements **56**. All six canonical row
hashes, source queries, 274 unit attachments, 667 landmark attachments and 85
native wonder records are in the art artifact. Wonders has keys 0–67 and
77–84. The loaded database SHA256 is
`91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`.

VFS records include 1,868 native-query rows, 1,801 import buckets, 264 Lua
candidate buckets, 48 missing declarations, 55 duplicate buckets and all 382
include sites. One of those duplicate buckets has no existing import:
`diplolist.lua` falls through to EUI. Four DDS names represented by eight M2
profile rows retain physical-container UNKNOWNs despite identical payloads.
The collision denominator is therefore **55 of 59 distinct import/packed
collision keys resolved**, with their scopes explicitly separated.

Raw artifact hashes identify the delivered LF files. A newline conversion can
change those bytes. Canonical parsed-payload hashes and their encoding are in
[c4j-provenance.md](c4j-provenance.md); per-registry hashes remain independent
of JSON object formatting. Do not confuse JSON string encodings of integer
keys with the Lua key type.

## Acceptance boundary

The schema/reference validator passes **1,840** default vectors: all previous
1,765 plus 75 new. Existing 3D/SV/M4 suites remain **303 / 1,068 / 191**; every
suite's self-test passes. All 201 inherited contract/vector files have unchanged
Git object identities. The 274 per-unit attachment queries were independently
rerun against the pinned SQLite reader and agree with the computed attachment
ordering. Source rechecks cover 1,823 hashed input identities and all nine
descriptors.

C4j did **not** run a client, game or engine. The successor should separately
report source selection, Lua execution, fixed 125-context lifecycle coverage,
repeatability and native conformance. These contracts alone do not fix unrelated
PreGame/localization/event/world providers, complete the HUD or accept its
pixels. Coordinate the client work with the C4i/CL7 results; no engine exports
or client implementation were changed here.

Native qualification still needs the measurements in
[c4j-unresolved.md](c4j-unresolved.md). Astra's elevated-Steam block remains;
C4j did not bypass it, launch the game or change assets to force a source winner.

## Delivery commits

- `0f3ae4b` — six art registry contracts and owner derivation.
- `8584c01` — owner mod/VFS rules and source outcomes.
- `9effd50` — 32 rules, 75 vectors and additive validator checks.
- The following handoff commit contains this file, the unresolved/provenance
  ledgers and the requested HANDOFF/REPORT addenda. Its final ID is recorded in
  the external pipeline status after the commit is created.

## C4l addendum — apply before accepting landmark vectors

C4l separately verifies the DATA input spelling `UnderConstruction` and the
native Lua output label `Under Construction`. Apply
[c4l-art-labels.json](c4l-art-labels.json) and
[C4-ARTLABELS](contracts/c4l-artlabels.md). Both C4j vectors named in
[c4l-supersessions.json](c4l-supersessions.json) retain their old bodies and
are marked superseded in the vector document changelog. The default suite
still validates 1840 historical vectors; the corrected behavioral expectations
are in `--suite c4l`. No original-client execution or graphics-mode capture
is implied by the correction.

## C4l addendum — ordinary all-match includes

Consume [c4l-include-index.json](c4l-include-index.json) with
[C4-LIFECYCLE](contracts/c4l-lifecycle.md). The successful ordinary mod rebuild
stores the same Modding index that global enumeration already visits. Its
260 ordered Lua paths are therefore appended again. Neither GenericPopup's
pattern nor Tutorial_MainGame's TutorialInclude pattern matches that suffix;
their complete results are 21 and two paths respectively. The two tutorial
includes execute in Expansion2, Expansion1 order. Pinned SQL/file reproduction
settles the owner Modding ties; native activation correlation and other modes
remain separate measurements. Existing C4j vectors and artifact stay intact.
