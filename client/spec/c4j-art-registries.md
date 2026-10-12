# C4j — ArtInfo registries from owner DATA

C4j is the **ANALYST** under decision 14a. Implementers receive `client/spec` only. This contracts the six exe-owned registries unavailable in CL6-02; it does not add an engine provider. The computed result is [art-registries.json](art-registries.json). It is a derivation from identified DATA and static UI-area analysis, **not a native ArtInfo capture**.

## Input and qualification

Use the gameplay-loaded `modded.db`, SHA256 `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`, 7,582,720 bytes. Its five CL6 inventory counts are UnitInfos 274, UnitInfoMemberInfos 406, UnitMemberInfos 367, LandmarkTypes 178 and Landmarks 667. The current cold `Civ5DebugDatabase.db` has different rows and is not interchangeable with this input. SQLite 3.7.17 was built as a standalone analyst query reader; it opened sources read-only and used an in-memory backup. No game or engine was run.

The numeric results use a fresh normal unit-library reload, `member_scale=1`, `member_count_multiplier=1`. The normal loader reads `Debugging/GlobalUnitScale` and `GlobalUnitMemberMultiplier` from the user's `UnitVisConfig.ini`, each with default 100, then multiplies each by float32 0.01. That user file is absent in the inspected profile. The distinct alternate initialization branch supplies float32 0.95 and 2.0. **The final native graphics-mode choice for the preserved session is not captured.** These are explicit profile inputs, not settings that the engine can infer from `Units` or the save. See `MEASURE-C4J-ART-MODE` in the unresolved ledger. The key sets and ordering do not depend on that choice; scales and accepted member counts can.

Wonders use the ordered package profile preserved in CL0 `Lua.log`, SHA256 `a7fe03b15c0a38b9a4a81477249275f5c92e29031c5892a511cc76cb3d4c8446`, lines 89–103, together with the installed package descriptors. `EUI_context.lua:10–11` prints the `GetAllPackageIDs` array. Static analysis confirms its registry-order append and the installed Lua DLL's ascending array traversal. This supports the recorded package sequence; it is not a new activation trace. All packages contributing WonderDefines occur in that sequence, and the log identifies their gameplay state as active. No owner mod imports a WonderDefines XML replacement.

The six computed tables are:

| Registry | Entries | Lua keys / order | Canonical rows SHA256 |
|---|---:|---|---|
| Units | 207 | integer 0…206; filtered unit query order | `fd381c7e020e07f7619581814be3a26f2a575422db05766a8ad224a580727450` |
| UniqueUnits | 67 | integer 0…66; independently filtered unit query order | `0ce88338f807938fbef58e917306843baf266bb77e421c5ad33e424715d461d5` |
| UnitMembers | 367 | full case-sensitive Type strings | `898d0142a14435b659be2bcca5fa409c82581b545db7671b573906c629ceb17e` |
| Wonders | 76 | integer 0…67 and 77…84 | `de578383ff70134cc30c9b7c383708b6a80b060d779f9eb909164504e61e2c60` |
| Resources | 92 | sparse integers in the shared landmark type index | `7f463d34e44323bcd07e6be83797107a7130f35d62e71b39772eab45b02b261c` |
| Improvements | 56 | sparse integers in that same index; nested integer maps | `d8c4b735436d2a59b21b8032b5ad635e0b2107c638776d118cd0a1c6ca8fa476` |

Hashes cover UTF-8 JSON of each registry's rows with sorted object keys, no whitespace and `ensure_ascii=false`. JSON numeric-map keys must be decoded as Lua integers, including negative nested resource keys. They must not become string keys. Array position is not a substitute for a sparse key. The artifact also contains ordered member references, 274 unit attachment records, all 667 landmark attachment records, 151 shared landmark type names, and 85 native wonder records.

## Units and UniqueUnits

Provenance: **BINARY UI-C4J-ART-UNITS**, existing C4-RENDERAPI-14; **DATA** the database above; **CORPUS** `game/Assets/UI/InGame/DebugMode.lua:197–224`.

The loader prepares these queries, without `ORDER BY`:

```sql
SELECT Count(*) from ArtDefine_UnitInfos;
SELECT * from ArtDefine_UnitInfos;
SELECT Count(*) from ArtDefine_UnitInfoMemberInfos where UnitInfoType = ?;
SELECT * from ArtDefine_UnitInfoMemberInfos where UnitInfoType = ?;
```

On the pinned database the unit query is a table scan. Per-unit member queries preserve the returned row sequence; do not sort by member Type. The fresh native type index is the zero-based unit-record position, not `GameInfo.Units.ID`. The type dictionary compares strings case-sensitively and retains the first registration. The owner UnitInfos primary key is unique. Native chunk append uses preceding chunk lengths; this contract's computed profile starts with empty libraries.

The Lua rows contain **only** `Type`, `MemberCount`, `TypeID`. A full Type containing the literal `U_` anywhere goes to UniqueUnits; the native operation then removes the first 15 bytes. All other rows go to Units and remove the first 13 bytes. These are separate dense zero-based counters. The owner strings use the expected `ART_DEF_UNIT_U_` / `ART_DEF_UNIT_` prefixes; do not broaden the qualified input into a prefix-validation rule.

Attachments read `UnitMemberInfoType` and `NumMembers`. Resolve the full member Type in the already loaded member dictionary. Skip a missing member or a nonpositive source count. Multiply the integer count by the supplied member-count multiplier, truncate toward zero, and use at least one. If accepting the whole group would exceed 32, skip that group and continue; do not clamp the group or stop reading later groups. `MemberCount` is the sum of accepted instances, not the number of attachment rows. The current owner data has no missing member references.

Unit records additionally read `Formation`, `DamageStates`, `UnitFlagAtlas`, `UnitFlagIconOffset`, `IconAtlas`, and `PortraitIndex`. These are renderer/flag attachments, not extra fields in the Lua rows. `Formation` identifies the separate formation library. A non-null positive DamageStates controls its damage interval; it does not change the registry order. The public artifact preserves Formation and member links; full flag fields remain directly available through the identified UnitInfos query.

## UnitMembers

Provenance: **BINARY UI-C4J-ART-UNITS**, **DATA** the three member tables and loaded schema.

```sql
SELECT Count(*) from ArtDefine_UnitMemberInfos;
SELECT * FROM ArtDefine_UnitMemberInfos;
SELECT * FROM ArtDefine_UnitMemberCombats WHERE UnitMemberType = ? LIMIT 1;
SELECT * FROM ArtDefine_UnitMemberCombatWeapons WHERE UnitMemberType = ?;
```

Member records register in member-query order before unit attachments are read. Lua exposes a string map: `UnitMembers[fullType] = {Type=fullType, Scale=number, ModelFilename=string}`. `Type` and `Model` are retained in fixed native string fields with room for 127 bytes plus terminator. Every owner Type is at most 53 bytes. `ModelFilename` comes from the `Model` column; it is not a generated `.gr2` name and is not cleared because a model resource is unavailable.

For non-null Scale the reader converts to float32, substitutes 1 for a nonpositive value, multiplies by the supplied global member scale and stores float32. All 367 owner values are non-null and positive. Null/default-constructor behavior is outside the qualified values, not an invented zero. The adjacent columns `ZOffset`, `Domain`, `MaterialTypeTag`, and `MaterialTypeSoundOverrideTag` feed native member render data. Combat and weapon rows are attached by full `UnitMemberType`; the weapon query follows its returned index/subindex sequence. They do not add Lua fields, replace member order or change a member's exposed model/scale. Rendering those combat fields is outside this UI-data contract.

## Shared landmark index, Resources and Improvements

Provenance: **BINARY UI-C4J-ART-LANDMARKS**, existing C4-RENDERAPI-15; **DATA** ArtDefine_Landmarks; **CORPUS** DebugMode's sparse-map selectors.

The type index comes from this exact query, not from ArtDefine_LandmarkTypes:

```sql
select distinct ImprovementType from ArtDefine_Landmarks where ImprovementType <> "ART_DEF_IMPROVEMENT_NONE"
union select distinct ResourceType from ArtDefine_Landmarks where ImprovementType = "ART_DEF_IMPROVEMENT_NONE" and ResourceType <> "ART_DEF_RESOURCE_NONE";
```

SQLite 3.7.17 produces 151 distinct names in BINARY text order using the UNION temporary set. Assign zero-based indices in that result order. Feature/route names can occupy this common dictionary too. Preserve those indices when projecting its two Lua tables; never renumber the filtered projections.

The attachment query is:

```sql
select ImprovementType, ResourceType, Era, State, Scale, TerrainContour, Model, LayoutHandler, Tech from ArtDefine_Landmarks;
```

For a row whose improvement is `ART_DEF_IMPROVEMENT_NONE`, its registry index is the ResourceType lookup and Lua `Resources[index]` contains only `{Type=ResourceType}`. Repeated rows overwrite that same Lua key. The special NONE/NONE native sentinel is index zero; there is no such row in this owner input. Resources contains natural-feature art names as well as economic resources; filtering against `Resources` gameplay rows would discard valid entries.

For another row, the registry index is its ImprovementType lookup. The Improvements projection includes dictionary names containing `ART_DEF_IMPROVEMENT_`; its outer row is `{ImprovementType, ResourceTypes}`. Under `ResourceTypes`, a known ResourceType uses the shared dictionary index, an unresolved name uses -1, and unresolved `ART_DEF_RESOURCE_ALL` uses -2. Each resource row has `{ResourceType, Eras}`; each era row `{EraName, States}`; each state row `{StateName}`. Existing groups are reused in attachment-query order. Keep the first ResourceType spelling for an already-created resource-key group. Numeric Era/State keys are not dense counters.

Era conversion is case-sensitive: Ancient→1, Medieval→2, Industrial→3, Modern→4, everything else→0. The displayed fallback name is `AnyEra`. State conversion is UnderConstruction→2, Constructed→4, Pillaged→8, everything else→1, displayed as `AnyState`. Model, Scale, TerrainContour, LayoutHandler and Tech stay on the native attachment record; **they are not exposed as extra fields in Resources/Improvements**. Nonpositive landmark Scale becomes 1. Model is the source model string. Multiple model rows may share one Lua era/state key: a one-row Lua summary must not erase those renderer attachments.

## Wonders

Provenance: **BINARY UI-C4J-ART-WONDERS / UI-C4J-ART-PACKAGE-ORDER**, **DATA** the seven hashed XML sources in the JSON and historical CL0 package list. Installed exe SHA256 is `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`; the UI Lua DLL used for the array traversal check is `f58ceffeb317e42b7691d823b0db4da63da0b988d2b381ccec9c3c18a58c0e35`.

There is **no ArtDefine_Wonders database query** on this construction path. Start with `Assets\Buildings\Wonders\Civ5ArtDefines_Wonders.xml`, resolved in this installation to `Resource/Common/WonderModels.fpk!civ5artdefines_wonders.xml`. Then append the eligible packages' `WonderDefines` declarations in registry order, preserving declaration order inside each package. Parsing keeps file order and `WonderArtInfo` element order. The owner sequence is base (53), Polynesia (3), AncientWonders (3), DLC_07 (1), Expansion1 (8), Expansion2 inherited (9), Expansion2 new (8).

The record Type is registered at the current record index only if not already registered. Its first `WonderArtState` supplies `fScale` and `Granny`; a nonpositive supplied scale becomes 1, and Granny supplies ModelFilename. The owner has exactly one state per record. Type/Granny use the bounded native strings. Lua constructs `{Type}` and writes it at the dictionary's Type index, so later duplicate records rewrite the existing key. The nine repeated inherited Types consume native record positions but create no new Lua key: positions 68…76 are absent. Do not sort Types, derive keys from Buildings.ID, compact the holes, or expose Scale/ModelFilename in the Lua Wonder rows.

All 147 installed FPK entry tables were inspected: none contains a Lua script, and only WonderModels contains the base WonderDefines XML. Its payload SHA256 is `ee13bfb373a3c93c75ec13d23135fb3437d49cf136294750c5062b4c1374a9e0`. Loose DLC source hashes and attached models are in the JSON. This is a registry-source check, not model-format or rendering qualification.

## Shared Lua publication and implementation boundary

Apply C4-RENDERAPI-13–16: one shared `ArtInfo` table is assigned into context environments, with the native listener/refresh behavior. Units/UniqueUnits/UnitMembers refresh together; Wonders and landmark projections have their own refresh paths. Replace the appropriate child tables while preserving the shared outer-table identity and ordinary assignment behavior needed by InitLuaFramework. Do not synthesize a framework-ready flag or use GameInfo tables as placeholder ArtInfo registries.

The computed data is safe to consume only with its declared database/package/profile identity. A changed database, source query plan, package set or scale mode requires recomputation or an explicit unsupported result. It is not permission to silently reuse these owner rows for a different game. Malformed XML, null Scale constructors, non-ASCII/overlong identifier recovery, hot append/reload timing and the uncaptured final mode have named proposals in the C4j unresolved ledger.

## C4l addendum — corrected landmark display label

The input state `UnderConstruction` maps to key 2; the Lua exporter emits
`StateName="Under Construction"`. The old unspaced output in the C4j artifact
is superseded by [c4l-art-labels.json](c4l-art-labels.json), an explicit delta
and corrected Improvements payload. It changes 141 labels, keeps 56 rows,
and preserves the other five registry hashes. The original artifact remains
historical evidence. Read [C4-ARTLABELS](contracts/c4l-artlabels.md) and the
[supersession map](c4l-supersessions.json) for the two replacement vectors.
Mode/scale selection and hot-refresh qualification are still open.
