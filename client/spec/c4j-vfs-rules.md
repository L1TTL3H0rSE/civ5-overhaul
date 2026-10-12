# C4j — owner mod registry, VFS and include resolution

C4j is the **ANALYST** under decision 14a. Implementers receive `client/spec` only. [vfs-winners.json](vfs-winners.json) derives the owner profile from read-only DATA and static UI-area analysis. It contains all 1,868 import-query rows, 55 duplicate import buckets, the 25 retained M2 source-collision requests, all 382 corpus include sites, 61 distinct include patterns, 22 ordered InGameUIAddin entries and the nine descriptors' complete 47 entry declarations. It is not a newly captured native activation or IncludeFileList trace.

## Qualification and inputs

The profile is `owner-nine-active`, selected UI set `Expansion2`, platform `Common`, ordinary desktop UI. The nine descriptors, evaluated files and package declarations are hashed in the JSON. ModsDB SHA256 is `2c955b0c34cb65d3fe8c3f16091d935697d4c2df37eec05c6429cb323dd71d44`. The current cache has nine Enabled rows and **zero Activated rows**. A standalone SQLite **3.7.17** reader opened it read-only, backed it up into memory, and set only those nine Activated bits in that memory copy. Native query text was then executed with the entry-point Type bound as `InGameUIAddin`. No source database was changed.

The selected nine identities and gameplay package states agree with preserved CL0 `Lua.log`, SHA256 `a7fe03b15c0a38b9a4a81477249275f5c92e29031c5892a511cc76cb3d4c8446`, lines 89–112. That log supports the profile's membership and package sequence. Its mod list is **not** an import query trace. EUI and VPUI are installed UI packages, separately from the nine mods. BaseGame plus Expansion2 skin eligibility follows C2-LOAD-25; an active Expansion1 gameplay package does not add its Expansion1 UI skin.

The installed EXE SHA256 is `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`. UI areas are `UI-C4J-VFS-MODS`, `UI-C4J-VFS-IMPORT`, `UI-C4J-VFS-MOUNTS`, `UI-C4J-VFS-INCLUDE`, `UI-C4J-VFS-OPEN`. Existing C2-LOAD and C4-SOURCES rules remain intact. These results qualify a concrete DATA reconstruction; they do not retroactively certify an old client frame or a different cache/planner.

## Three distinct mod sequences

The native active-mod query is:

```sql
SELECT ModID, Version from Mods where Activated = 1;
```

There is no `ORDER BY`. In the identified cache, SQLite 3.7.17 scans Mods, producing this sequence:

| Query index | Mod | Version | Dependency/action index |
|---:|---|---:|---:|
| 0 | (1) Community Patch | 151 | 0 |
| 1 | (2) Vox Populi | 17 | 4 |
| 2 | (3a) VP - EUI Compatibility Files | 1 | 5 |
| 3 | (3b) 43 Civs Community Patch | 1 | 6 |
| 4 | (4a) Squads for VP | 1 | 7 |
| 5 | (5) Modpack Maker for VP | 1 | 8 |
| 6 | Gedemon's YnAEMP | 25 | 1 |
| 7 | InfoAddict | 22 | 2 |
| 8 | Ingame Editor | 39 | 3 |

The action-processing path separately expands active matching Type=2 dependencies, then Type=1 references, including version bounds. It appends their recursively collected relationships, removes adjacent equal mod/version entries, and records each resulting count. It first appends zero-count mods in original query order. It next visits the collected relationship lists in original order, decrementing the referenced mod's count and appending it when the count reaches zero. Finally it appends original mods still absent from the result. **Do not replace this bounded native operation with a preferred topological sort.** The owner result is CP → YnAEMP → InfoAddict → IGE → VP → 3a → 3b → Squads → Modpack Maker. All owner relationships are finite and acyclic; arbitrary cycles and malformed declarations are not qualified here.

This action sequence does not reorder the Mods table. Setting Activated flags also does not physically reorder its rows. The input caller's chronology of individual activation requests was not captured. The query sequence and action sequence above are reproducible derived results, not a claimed timestamped activation transcript.

The UI-addin query is independent:

```sql
SELECT * FROM ModEntryPoints inner join Mods
on ModEntryPoints.ModID = Mods.ModID and ModEntryPoints.Version = Mods.Version
WHERE Mods.Activated = 1 AND ModEntryPoints.Type = ?;
```

Its pinned plan scans Mods and searches an **automatic covering index** on ModEntryPoints with Type/ModID/Version. The trailing covering columns determine order within each mod. Therefore descriptor declaration order is not the returned order. For example CP's CameraView is first, and YnAEMP's ShareData precedes YnAEMP. Do not add `ORDER BY Name` as a universal replacement for the native query; the full ordered result is supplied.

| Indices | Mod | InGameUIAddin names in returned order |
|---|---|---|
| 0–8 | CP | CameraView; CityEvent; CityEventPopup; Destination; EspionageChoice; Event; EventChoice; EventOverview.lua; GlobalCityBombardRange |
| 9–15 | VP | CBP_IncaFunctions; Corporations Overview; GlobalArchaeologistDigSites; Minimap Antiquities; OverlayAntiquities; Random VC Popup; Vassalage Overview |
| 16 | Squads | Squads |
| 17 | Modpack Maker | Modpack Maker |
| 18–19 | YnAEMP | ShareData; YnAEMP |
| 20 | InfoAddict | Info Addict Init |
| 21 | IGE | InGameEditor |

CP `InGame.lua:1325–1349` consumes that iterator directly, evaluates each entry's mod-relative path, removes its extension and calls LoadNewContext. The JSON retains the evaluated stem, declared source and independently selected XML/Lua companion identities. An absent XML companion is recorded as absent; it is not a reason to discard a Lua-only addin or fabricate XML. Entry indices in this artifact are zero-based analysis indices, not a claim that the Lua iterator returns a numeric array.

## Import winner and ordinary VFS lookup

The native import registration query is:

```sql
Select EvaluatedPath from ModFiles natural join Mods
where Mods.Activated = 1 and Import = 1;
```

The pinned plan scans Mods, then searches the ModFiles primary key `(ModID,Version,Path)`. It yields nine mod groups in the query order above and BINARY Path order inside each group. Its 1,868 rows form 1,801 basename buckets; 264 are Lua candidate buckets, of which 260 have an existing imported file. Every row, existence result, source hash and position is in `import_rows`.

The mounted key is the ASCII-lowercased basename after slash normalization. Extension remains part of the key: `Popup.xml`, `Popup.lua` and `Popup.dds` are independent. A qualified directory in a UI context request does not pin that directory's Lua/XML. Within Modding, the last **successfully registered existing** row wins. Missing rows do not erase a previous hit. This identifies 48 missing declarations, including the absent 43-Civs DLL; the UI-only historical count of 47 does not include that DLL. Do not create files to satisfy these old declarations.

Modding is appended after the DLC/UI mounts and overrides their same-key hits. Earlier mounts are searched in reverse registration order, then Assets/root; fallback-only mount/file hits are deferred under C2-LOAD-15. Eligible UI mounts are ordered by twice package priority plus submount index, with later equal rank inserted after earlier equal rank. This is not an alphabetical sort of files or a global sort of every package mode.

All **55 duplicate import buckets** have a derived final winner in the owner profile. **24 contain differing existing bytes.** For `diplolist.lua`, both declared imported candidates are missing: there is no Modding entry, and the eligible EUI `NotificationPanel/DiploList.lua` wins over Expansion2 and base UI. The JSON distinguishes `import_winner` from the final `winner` so this fallthrough cannot be mistaken for a successful import.

The differing import winners are:

| Keys | Winner mod/path family |
|---|---|
| cultureoverview.lua/.xml; declarewarpopup.lua/.xml; demographics.lua; diploglobalrelationships.lua; discussiondialog.lua; economicgeneralinfo.lua; espionageoverview.lua/.xml; gplist.lua; leagueoverview.lua; puppetcitypopup.lua; worldview.lua | VP, Core Files/Overrides |
| happinessinfo.lua/.xml; tradelogic.lua | 3a EUI Compatibility, LUA |
| assignstartingplots.lua; traderoutehelpers.lua | VP; exact path in JSON |
| boreal.lua; highlands.lua; terra.lua | VP map scripts |
| mapgenerator.lua; plotiterators.lua | YnAEMP; exact path in JSON |

The JSON maps each of the **12 C4h final failure rows** about UNKNOWN import/include winners, including the duplicate TradeLogic chunk diagnostic and Demographics occurrence count, to its exact winner/hash. It also covers all 17 Lua/XML collision requests retained by M2's source profile. Four additional DDS names occur in eight retained profile rows: their candidate payloads are identical, but physical FPK-container identity remains UNKNOWN (`MEASURE-C4J-PACKED-PATH`). Payload equality is not used to invent a container winner.

The XML/Lua distinction matters: WorldView's selected XML is CP's while its Lua is VP's. GPList resolves its two companions independently. A request naming Expansion1's EspionageOverview XML still selects the imported VP XML; it is not permission to mount Expansion1's entire UI set. All Popup variants obey their own basename/extension keys.

## Common packages, Shared and per-mod paths

The base recursive Assets index excludes DLC, scenario and speech directories on this route. A package's Common index is separately built from its explicit Common/root Directory and MapDirectory declarations, or recursively from its package directory when none are present. Other package modes' directories and the speech/scenario exclusions are removed from that recursive Common pass. Gameplay directories are admitted through the package's Gameplay mode. UISkin directories require the selected skin set and platform, separately from Common/Gameplay activation.

The `*.xml;*.ggxml` special pattern passed to directory indexing **changes file registration/replacement flags; it does not exclude those extensions**. This closes an important ambiguity in the Shared route. Shared has no UISkin or explicit Common Directory. Its recursive Common index therefore admits both XML and Lua twins for ConfirmKick and ChangeSmtpPassword. The four exact source identities are in `shared_sources`; neither mod imports a stronger same-name replacement. Shared's bootstrap GUID and preserved active state support this profile. A client limited to UISkin directories will incorrectly omit these files.

Expansion1's Gameplay `Tutorial/lua/TutorialChecks.lua` is eligible even with Expansion2 selected as the UI set. Its hash is `c9f8f720786ad4fabe215de1e1f091d80ef0850070a8c65e923e6af9e083a9c8`; it wins the corpus's TutorialChecks include. Mounting only UI directories and base Assets incorrectly chooses the older base file.

The low-level file-open path distinguishes a basename, a path beneath a registered indexed-directory prefix, and an arbitrary explicit path. A basename or indexed-directory path uses the VFS resolution path first. An explicit path outside those indexed roots can open physically before VFS fallback. Thus a returned include path under game Assets can be reopened through a stronger import; an evaluated per-mod path outside directory indexes can retain its physical source. Independently, the UI context companion resolver explicitly asks VFS before falling back to its original stem. Never implement a universal rule that every slash-bearing path bypasses VFS, or that every explicit OS path must collapse to a basename.

## include(), case and order

The verified corpus has 382 literal include sites, 61 patterns and no dynamic include expression. The JSON records every source hash and line, including conditional/inactive branches. This is static coverage, not 382 executed native calls.

`include` performs Lua `string.find(path, pattern)` over the captured IncludeFileList in order. Matching is case-sensitive and uses Lua patterns; it neither lowercases the pattern nor adds `.lua`. For example a supplied `.lua` contains an unescaped wildcard dot unless the script escaped it. The lexer spelling with doubled backslashes is decoded before matching. Default/false selects the first match, true selects all matches, repeated calls execute again, and the return value is an array of matched paths. Execution uses the caller's context environment. An error inside the selected file is not a missing-source result.

Ordinary enumeration visits active overlays in reverse mount order, then root, without cross-mount deduplication. Within each native index it walks 16,383 buckets in ascending order and each chain forward. The key hash is reflected CRC-32 over the lowercase ASCII basename, initialized with all bits set and **without the final complement**. Bucket selection is the unsigned 32-bit product of that hash and 127, modulo 16,383. New chain entries append; allocation growth preserves chain order. Equal hash buckets do not imply alphabetical ordering. The qualified owner candidate set has no differently cased spellings for an eligible Lua basename, and no same-mount duplicate among relevant matches. True CRC-name collisions and non-ASCII folding remain outside qualification.

The computed results identify **374 of 382 site winners** (53 distinct patterns). The GenericPopup all-match call has a derived **21-entry ordinary enumeration prefix**: five Expansion2 GameplaySkin paths, then sixteen base paths in bucket order. Its requested pattern contains `InGame\\PopupsGeneric\\%w+Popup.lua`. A matched base path can open a different file: PuppetCityPopup opens VP's import; ConfirmCommandPopup and ConfirmCityTaskPopup open EUI files; base DeclareWarMovePopup and DeclareWarRangeStrikePopup reopen the corresponding Expansion2 files. Both `path` and `opened_source` are supplied. Preserving the 21 matched paths while reading those matched paths directly from disk would give the wrong code.

RefreshIncludeFileList performs a second native enumeration using an application-owned index. The owner index's contents were not captured, and a null index follows the ordinary global-enumeration branch again. Therefore the all-match call's full suffix/multiplicity is **PARTIAL**, not a 21-file native conformance claim. Its first global prefix is sufficient to settle default first-match winners that already have an ordinary match. It is insufficient to turn an ordinary no-match into an empty final return.

Seven patterns retain **UNKNOWN** final outcomes: IntrigueHelper, RSD_Utils, and the five Tutorial_1…Tutorial_5 names. The first two have no source in the inspected loose game/mod trees or any of the 147 FPK entry tables; the tutorial files exist under the separate `game/Tutorials/Lua` tree, outside ordinary Assets/package mounts. The five calls occur only in their corresponding GameDefines.TUTORIAL branches. Their physical candidates and measurement proposal are retained individually. No current default include winner was silently selected from an unmounted directory.

## Consumer boundary

Implement the rules in new C4-ARTREG/C4-VFS families and consume this artifact only after checking its DATA/profile identity. Preserve unknown outcomes and the additional include-index input. Recompute against a changed ModsDB, package set or query plan; do not hardcode “VP always wins”, descriptor order, or a global recursive file search. Measurement proposals and remaining qualification limits are collected in `c4j-unresolved.md`. C4j did not run the game, any engine, the client HUD or an original DLL.

## C4l addendum — secondary index and complete ordinary matches

[c4l-include-index.json](c4l-include-index.json) resolves the application's
secondary index as the same Modding index registered during successful
ordinary activation. It includes 260 ordered Lua entries, two settled
same-bucket groups and repeat checks of all 1,868 import rows. The entire
second pass is retained; its matches for GenericPopup and Tutorial_MainGame's
TutorialInclude pattern are empty. Their complete sequences have 21 and two
matches respectively; the latter is Expansion2 then Expansion1.

The seven previously unresolved names have zero matches in this ordinary
owner profile. Explicit tutorial-mode mounts, changed query/profile inputs,
native activation chronology and chunk execution are not qualified by that
result. C4j's original artifact stays unchanged; consume the C4l addendum
under the exact identified inputs. The static identity and insertion areas
are UI-C4L-INCLUDE-IDENTITY/INSERT; ordering is independently reproduced from
DATA, not inferred solely from decompiler output.
