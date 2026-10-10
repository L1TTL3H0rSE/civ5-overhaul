# C2f provenance — fifth M1 contract pass

10 October 2026. **ANALYST under 14a**; C3g receives `client/spec` only.
Launch branch `codex/C2f`, clean HEAD equal to then-main
`a2a2359827a803e2646e6edaf8f2fd21e79b7232`. Worktree:
`C:\Dev\_Personal\_Mods\civ5-c2f`. No source/tool/output implementation was
changed. The only authorized write outside this worktree is the owner's
requested C2f pipeline status. Local commits only; no push/merge.

Evidence order was installed/open corpus and DATA first, then static native
analysis by area, then explicit proposals for later Astra observations. C3e
diagnostics identify own-client stops; they are not native-client evidence.
The corpus line numbers normalize CRCRLF/CRLF/CR line endings to one newline,
while hashes always identify the original unmodified bytes.

No game, engine or original target code was executed. No patch, CEG operation,
live-process memory read, credential read, save inspection, installation/mod
mutation, download, preserved-fixture/pin/reference change or provider write occurred.
The SMTP contract uses only static function behavior, absent/present state and
the public mask already returned by its getter; no credential value was read
or recorded. INI credential fields and `.env` were not read.

## Static areas and clean-room boundary

Only named observable rules, data identities and independent vectors enter
the handoff. **No analysis artefact is referenced from the contracts.** No
addresses, native layouts, disassembly, decompiled code or copied algorithm
implementation enter `client/spec`. Sequential map-file field lengths describe
DATA, not native object layouts. Private working material stayed under the
ignored `host/work/analysis/ui/<family>/` inside this worktree. Earlier C2c DB
and C2d UI projects/notes were copied to own ignored storage before use; the
original projects/tool installation remained read-only. The implementer does
not need any private output, script, project or path.

| Area ID | Input | Purpose |
|---|---|---|
| UI-C2F-DB-REAL | native database library | SQLite real retrieval, GetFloat transit and double Lua-number push; no binary32 materialization |
| UI-C2F-GAMEINFO-ROW | native database library | GameInfo ID/Type index and iterator reach the same row builder |
| UI-C2F-OPTIONS-CACHE | DX11 EXE | cached SMTP setter/getter, zero-result setter and public mask; no stored value read |
| UI-C2F-TEXT-NAMED-COLOR | DX11 EXE | text string-method wrapper, initialized-label palette lookup and text rebuild |
| UI-C2F-MAP-PREVIEW | stock Expansion2 DLL | nine-field Lua result, speed/era/victory mapping and failed-read nil |
| UI-C2F-MAP-WORLD-SIZE | stock Expansion2 DLL | explicit world type versus nearest database area, strict tie and initial bound |
| UI-C2F-MAP-READ | stock Expansion2 DLL | version dispatch, version-7 and version-11/12 readers, scenario clearing and read bounds |
| UI-C2F-MOD-CANENABLE | DX11 EXE | scalar/batch wrapper, enabled-set query and independent candidate evaluation |
| UI-C2F-MOD-DUPLICATE | DX11 EXE | case-insensitive repeated mod identity and status 2 precedence |
| UI-C2F-MOD-DEPENDENCIES | DX11 EXE | game/DLC/mod required relationships, inclusive version intervals |
| UI-C2F-MOD-BLOCKS | DX11 EXE | game/mod blocks and blocked-DLC versus required-DLC conflicts |
| UI-C2F-MOD-EXCLUSIVITY | DX11 EXE | Firaxis scenario count, positive Exclusivity and acyclic relationship closure |
| UI-C2F-ENV-ENUMS | DX11 EXE | cold enum table registration, including two GameTypes contributions |
| UI-C2F-ENV-CONTEXT | DX11 EXE | native enum environment merge before gamecore state gate |
| UI-C2F-CONTROL-ID | DX11 EXE | valid control ID getter used by LoadMenu parent-context lookup |

Prior area IDs reused by reference retain their earlier provenance:
UI-GAME-MAP-PREVIEW (EXE .lua shortcut), UI-MOD-PACKAGE-QUERIES (ContentType),
UI-POPUP-PRIORITIES and C2-INPUT's enum rules. They are not new runtime captures.

The five requested provider areas were examined with Ghidra headless and
targeted static instruction checks. The following small GetID leaf was
resolved by its registered method, static argument/return path and empty-string
constant using LLVM/PE reads within the EXE environment investigation. An
additional headless corroboration pass for that leaf and already-established
text helpers was repeatedly memory-gated and never started. Once the static
valid-handle result was fully checked, only the pending timer/recheck task was
cancelled; no operating-system process was killed. This does not leave a
missing observable rule or imply that the extra decompilation ran.

The inspected stock Expansion2 map service matches the cited open preview
mapping. That does not prove the owner's active VP DLL/data/localization
profile, cache lifetime or native pixels. DB/GameInfo numeric conversion is
the EXE-installed database-library path; GameTypes/control/options/mod-manager
providers are EXE-side. The map read is DLL-origin but may be reproduced by a
bounded own DATA adapter at M1. Gameplay Game/Map/Players/Teams stay M3-only.

## Tools and execution checks

- Ghidra **11.0.3 PUBLIC**, build 2024-Apr-10 1518 EDT; headless Java entry
  point, existing copied projects and one stock-DLL import, `-noanalysis`,
  scoped function decompilation, maximum Java heap **3G**, maximum CPU **2**.
- Microsoft OpenJDK **17.0.19+10-LTS**, Microsoft-13877129, x64.
- LLVM llvm-objdump **19.1.7** for targeted static instruction/call/import
  cross-checks; pefile **2024.8.26** for PE parsing. Target files were read as
  data and never loaded for execution.
- Python **3.13.2**, SQLite **3.45.3**. SQLite connections used read-only,
  immutable URI mode. These Python/SQLite versions describe the DATA tools,
  not an assertion about the native game's SQLite implementation.
- No downloads. No new dependency installed. Preliminary decompiler type/
  boundary artifacts were checked against call sites and raw instructions;
  the floating-result rule follows actual value delivery, not a GetFloat name
  or a guessed decompiler type. A missing optional disassembler module was
  not installed; the already available LLVM tool was used.

## Memory gate ledger

Before every headless attempt, free commit was computed from
Win32_PerfFormattedData_PerfOS_Memory (CommitLimit minus CommittedBytes),
in MiB. Admission required at least **6144 MiB**. Low-memory attempts did not
start Java; no process was killed. Rechecks below include time spent doing
independent documentation work while waiting. The final optional control-ID
corroboration attempt used bounded rechecks at approximately 60-second intervals
and was cancelled without launching Java after its result had been resolved
by the static checks described above.

| UTC | Family/project | Free commit MiB | Decision |
|---|---|---:|---|
| 2026-10-10 19:07:27 | C2-DB, pass1.tsv | 9992.88 | admitted, MAXMEM=3G |
| 2026-10-10 19:08:20 | C2-ENV, pass1.tsv | 9600.25 | admitted, MAXMEM=3G |
| 2026-10-10 19:09:36 | C2-GAME-menu, pass1.tsv | 5024.25 | WAIT; not started |
| 2026-10-10 19:10:45 | C2-GAME-menu, pass1.tsv | 8880.36 | admitted, MAXMEM=3G |
| 2026-10-10 19:11:46 | C2-GAME-menu, pass2.tsv | 7198.81 | admitted, MAXMEM=3G |
| 2026-10-10 19:12:31 | C2-ENV, pass2.tsv | 12430.14 | admitted, MAXMEM=3G |
| 2026-10-10 19:15:52 | C2-DB, pass2.tsv | 6317.97 | admitted, MAXMEM=3G |
| 2026-10-10 19:28:38 | C2-ENV, pass3.tsv | 5761.64 | WAIT; not started |
| 2026-10-10 19:29:52 | C2-ENV, pass3.tsv | 5704.61 | WAIT; not started |
| 2026-10-10 19:31:02 | C2-ENV, pass3.tsv | 5788.39 | WAIT; not started |
| 2026-10-10 19:32:43 | C2-ENV, pass3.tsv | 5706.55 | WAIT; not started |
| 2026-10-10 19:33:44 | C2-ENV, pass3.tsv | 5771.47 | WAIT; not started |
| 2026-10-10 19:34:45 | C2-ENV, pass3.tsv | 5718.27 | WAIT; not started |
| 2026-10-10 19:35:47 | C2-ENV, pass3.tsv | 5730.48 | WAIT; not started |
| 2026-10-10 19:36:48 | C2-ENV, pass3.tsv | 5703.19 | WAIT; not started |
| 2026-10-10 19:37:49 | C2-ENV, pass3.tsv | 5645.41 | WAIT; not started |
| 2026-10-10 19:38:50 | C2-ENV, pass3.tsv | 5649.50 | WAIT; not started |
| 2026-10-10 19:39:52 | C2-ENV, pass3.tsv | 5067.42 | WAIT; not started |
| 2026-10-10 19:40:53 | C2-ENV, pass3.tsv | 5498.51 | WAIT; not started |
| 2026-10-10 19:41:54 | C2-ENV, pass3.tsv | 5512.59 | WAIT; not started |
| 2026-10-10 19:42:55 | C2-ENV, pass3.tsv | 5505.23 | WAIT; not started |
| 2026-10-10 19:43:57 | C2-ENV, pass3.tsv | 5495.57 | WAIT; not started |

Wait checks: **16**. No monitor or headless process from C2f remains running at handoff.

## Input identities

Aliases: `game:` is the installed Steam Civilization V directory;
`user:` is Documents/My Games/Sid Meier's Civilization 5;
`vp-src:` is the read-only open source checkout in the main worktree;
`repo:` is this worktree. `C3e-output:` and `C3e-DATA:` name retained inputs in
the read-only C3e worktree. They are diagnostic/data identities, not analysis
artifacts or a permission to modify/regenerate files there. Old contract
references retain their earlier provenance. Hashes are SHA256.

| Input | Bytes | SHA256 | Role |
|---|---:|---|---|
| `game:CivilizationV_DX11.exe` | 16982584 | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` | EXE native UI/provider static areas |
| `game:CvGameDatabaseWin32Final Release.dll` | 579584 | `f95637398ce10012c785b0dc952686db82613f702a8511bbc7ac822896949563` | native database row conversion |
| `game:Assets/DLC/Expansion2/CvGameCore_Expansion2.dll` | 4061696 | `c5483b5857a6fb7ef107af93c5d34282eb713472e2a84d0eb9d3fdc104e155a5` | stock map reader/preview mapping |
| `game:Assets/DLC/UI_4K/Fonts/OptionsMenu.lua` | 72731 | `62f6b84f0caba160fb28bfc9a07cc9fd4b7762469250deb35e97fd3a8e163f23` | installed open corpus / DATA |
| `game:Assets/DLC/UI_bc1/Core/EUI_core_library.lua` | 25032 | `67b5244d54d387858b67fb4cfcdd9e495b6c2f674b6873bbec787f69916f2563` | installed open corpus / DATA |
| `game:Assets/UI/FrontEnd/LoadMenu.lua` | 25300 | `dad6001a9ab024d0d9d5df35cfac608f830afc4161215aece9bb7b2210edc413` | installed open corpus / DATA |
| `game:Assets/UI/FrontEnd/GameSetup/SelectMapType.lua` | 11069 | `c85f57bbd78c56e1a077996c1302a95c06a4e03a22f3f417885dd80f038e8eb6` | installed open corpus / DATA |
| `game:Assets/UI/FrontEnd/Modding/InstalledPanel.lua` | 28907 | `6eed4610fe9a270f65007af814299f46d1c2f0f910b7f3c42cebc21c40f7b81e` | installed open corpus / DATA |
| `game:Assets/UI/ColorAtlas.xml` | 2133 | `f5796603d1d904a711765c48750ea5e10380b36bd17f36cb5cb3658017ae8561` | installed open corpus / DATA |
| `vp-src:CvGameCoreDLL_Expansion2/CvWorldBuilderMapLoader.cpp` | 66436 | `8af5096d94df5db14e48a0ec52997dffb36dc8f0df73b5c03cb63f69d620f194` | open corpus corroboration; HEAD dcb33a654cd9e8efb038a0733b4025e19cbcd8ba |
| `vp-src:CvGameCoreDLL_Expansion2/CvDllWorldBuilderMapLoader.cpp` | 6949 | `af6c233416cac60c3f626469fff6ed272aa369f035d3aa0c90ff92829a962e15` | open corpus corroboration; HEAD dcb33a654cd9e8efb038a0733b4025e19cbcd8ba |
| `vp-src:CvGameCoreDLL_Expansion2/CvInfos.cpp` | 456387 | `bf39a27b54adada2e1fb447ff036273f0655c00d4c9b6153b284d3256d39df95` | open corpus corroboration; HEAD dcb33a654cd9e8efb038a0733b4025e19cbcd8ba |
| `vp-src:CvGameCoreDLLUtil/include/CvEnums.h` | 108480 | `3dbc2fd222fd7f3f8435058305774ab0eef23cfc1deb617f231f9f24bc1cf239` | open enum definitions; EXE exposure established separately |
| `C3e-output:m1-providers.json` | 22158582 | `4dcc66368633d14897500051abb2a0990121474934c8158b3135f58f68f40151` | regenerable own-client diagnostic; not native observation |
| `C3e-output:m1-missing.json` | 3562 | `7cfb59eff1024eb2f96ce93a1f3b42c31c1d3b9a9a78cc72fa1c87edea6637a9` | regenerable own-client diagnostic; not native observation |
| `C3e-output:m1-contexts.json` | 80212 | `14cc37576ff5a31afec003c37e08b367cc20363fe8516215306bd6ea027601de` | regenerable own-client diagnostic; not native observation |
| `C3e-output:m1-tree.json` | 2351411 | `f89a3ba6eed5fcc4d4daa64f27cd507fed51e3f5fad02ed0e365a228a12d456b` | regenerable own-client diagnostic; not native observation |
| `C3e-DATA:Civ5ModsDatabase.db` | 1286144 | `ca97ef5ad26ea3dea40e0b76f5d79e983576bbd2c74c7a5c90f38e9dc0ebb9bb` | retained immutable DATA input; not new active-profile observation |
| `C3e-DATA:Civ5DebugDatabase-d8a50c5a386b.db` | 7582720 | `d8a50c5a386b3c650791d15fb336af2aaa657e704ec8ca3076d54df77dea49bd` | retained immutable DATA input; not new active-profile observation |
| `C3e-DATA:Civ5DebugDatabase-0feb99dc6dd9.db` | 8223744 | `0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c` | retained immutable DATA input; not new active-profile observation |
| `user:cache/Civ5ModsDatabase.db` | 1286144 | `2c955b0c34cb65d3fe8c3f16091d935697d4c2df37eec05c6429cb323dd71d44` | current read-only DATA; compare retained snapshot |
| `user:MODS/(1) Community Patch/(1) Community Patch (v 151).modinfo` | 99240 | `f0a183fe86cbd5b46860600d2e482bc6e83c1daac4249eb48b0d2425896519ff` | installed mod metadata; no activation |
| `user:MODS/(2) Vox Populi/(2) Vox Populi (v 17).modinfo` | 190256 | `5425ab121d431749c6c530db6002bcf055c609ce8f2b89e6961e251f77d38dc0` | installed mod metadata; no activation |
| `user:MODS/Gedemon's YnAEMP v25/Gedemon's YnAEMP (v 25).modinfo` | 14307 | `6d0b6d35c3ad9b61fe5d9b4e01586e5f14b00ff9fcc9902a2bb3b645afb691f8` | installed mod metadata; no activation |
| `user:MODS/Yet not another map pack/Yet (not) Another Earth Maps Pack (v 22).modinfo` | 7448 | `76bef2493e3cd99a937b382a1ef2d8c822e67f4858a85bd394a759cbb72fd842` | installed mod metadata; no activation |
| `repo:civ5-plan.md` | 296307 | `89da2f949aaed844f7f9bf46fd2c540035f7206bb07583e8181b56401d176a8b` | mandate/handoff/evidence input at C2f launch |
| `repo:HANDOFF.md` | 77513 | `3b5128145ea436788656aeb654d07cefe5cc99c6d4859544408a1d97b3b9ca6f` | mandate/handoff/evidence input at C2f launch |
| `repo:host/REPORT.md` | 357177 | `3f76605e73e363f2ed5e5d1cc8664dfec3903ab4f984e4f90a170a016530e9d1` | mandate/handoff/evidence input at C2f launch |
| `repo:stand/evidence/c3e-m1.json` | 186886 | `1c37859722effb543885a07450a546e1cae7eca9c264b0e4bc229d52b60129f0` | mandate/handoff/evidence input at C2f launch |
| `repo:client/spec/c3e-open-questions.md` | 5333 | `971f209b6b16e31bd1d604b2243db9e56413024d77b75a623360f1e9de9e56de` | mandate/handoff/evidence input at C2f launch |
| `repo:client/spec/c2d-unresolved.md` | 10999 | `512c9d07e090f782851f56db0ae38d96c4751134096ea75027bbbf5e17e65722` | mandate/handoff/evidence input at C2f launch |
| `repo:client/spec/c2d-provenance.md` | 19102 | `6b6f89bf48063426634db7534d06206968efcca0f13cf6b96c1102f97f785b71` | mandate/handoff/evidence input at C2f launch |
| `C3e-output:c3e/step3/m1.log` | 12166 | `ce01939428594f8cd33d69f4c72710bbdd4c3207d7cd14e5997da64cf6f6363c` | regenerable earlier own-client stage diagnostics |
| `C3e-output:c3e/step4/m1.log` | 12278 | `f344797bc367f64d6151a07f5dda1ba729792a7902dd91e2d6ae34c05a6db326` | regenerable earlier own-client stage diagnostics |
| `C3e-output:c3e/step5/m1.log` | 2051 | `03b3fa9a1427a918c19b1dbaadf59c6de4211e84c79d3ede2474ecefb5c05b15` | regenerable earlier own-client stage diagnostics |
| `C3e-output:c3e/step6b/m1.log` | 1997 | `fe360169df79bf7a76947df6bcfab2b4ae4919e1946716234e9dcd479256de27` | regenerable earlier own-client stage diagnostics |
| `C3e-output:c3e/step7/m1.log` | 1997 | `d4108f46f9f629324d8c9900d701fd33c332e26bc88c0360dd6fd96c327edbef` | regenerable earlier own-client stage diagnostics |
| `C3e-output:c3e/step8/m1.log` | 1997 | `4e9ea1856eac718bb930237bc1d06651e075c598fc4c09bfeddb6012b7963754` | regenerable earlier own-client stage diagnostics |

The current mod database hash was checked again during authoring and still
matched the earlier read. Retained versus current Mods rows differ only in
Activated=1 versus 0 for the nine enabled rows; the relevant relationship,
property and settings tables compare equal. CanEnableMod uses Enabled,
not Activated. No current database replaced the old pinned input.

## Independently parsed map DATA

All fourteen files below were parsed from original installed bytes by a small
bounded reader written for this investigation. Each structural traversal ended
at exact EOF. Six truncation points per file (84 total) were rejected by that
reader. This verifies the DATA extraction, not execution of native or own-client
GetMapPreview and not complete malformed-format conformance.

| Installed file | Bytes | SHA256 | Version; dimensions; major/minor; max turns |
|---|---:|---|---|
| `game/Assets/Maps/Americas.Civ5Map` | 61822 | `d32437cb690599114da1b389b62ec095ed3827ce061bb5fa9903b98bf1ac9a03` | 7; 63x54; 0/0; 0 |
| `game/Assets/Maps/Asia.Civ5Map` | 112067 | `74eb892ead0796ac56c990ea5b3b5220680e9f3f026208cff7b173a6896c161e` | 7; 104x64; 0/0; 0 |
| `game/Assets/Maps/Earth_Duel.Civ5Map` | 24084 | `6626252e8a8646a6cea818108bd55ecf4f18d0f7e6b2a9a5f330ddaf5a7ead34` | 12; 40x24; 0/0; 0 |
| `game/Assets/Maps/Earth_Huge.Civ5Map` | 169413 | `7966d1b0d6650feb16d4abd33f394041f4715dee2f53f07261db8c6fa5d6f6cb` | 7; 128x80; 0/0; 0 |
| `game/Assets/Maps/Earth_Large.Civ5Map` | 112069 | `135a5c82444292ef5e13b3d15ac1263898c95c2a96a4952df5e4e7b7af77f855` | 7; 104x64; 0/0; 0 |
| `game/Assets/Maps/Earth_Small.Civ5Map` | 49925 | `e60e6ab4e86d1ffea5a8b9ff3ecb19ac63b8f36a65caf44fcf051fb7dd31c9ab` | 7; 66x42; 0/0; 0 |
| `game/Assets/Maps/Earth_Standard.Civ5Map` | 72133 | `27fa716aa8c7c0c6e3e3067757554aaaae9d961ab61cb9b88680ed66b4044327` | 7; 80x52; 0/0; 0 |
| `game/Assets/Maps/Earth_Tiny.Civ5Map` | 37829 | `3042437a0353ffd553295a352b33d0804b38e38196c805dbb5b5f6bcb3d5a11f` | 7; 56x36; 0/0; 0 |
| `game/Assets/Maps/M_AncientLake.Civ5Map` | 56042 | `c6c13322a4301b1534adf1902d99e4485475780fc6d9e31586e0a2c02ba272e4` | 11; 56x56; 0/0; 0 |
| `game/Assets/Maps/Mediterranean.Civ5Map` | 113884 | `8a807834ab913e3cb500338c0b15cdceb6846c69ec63eb7fc0b97dd99bedbd1f` | 7; 104x64; 0/0; 0 |
| `game/Assets/Maps/Mesopotamia.Civ5Map` | 71390 | `eb59f79add335b9e90dad085a852527478fefec8565e821c6a11361755de646a` | 7; 80x50; 0/0; 0 |
| `game/Assets/DLC/Expansion2/Scenarios/CivilWarScenario/CivilWarEasternTheater.Civ5Map` | 88187 | `9c21781f3bfe9170adc3e8e5d7b1f282160ede66cf22083e60cc027b3818a0d5` | 12; 52x75; 2/0; 50 |
| `game/Assets/DLC/Expansion/Scenarios/FallOfRomeScenario/FoRScenario.Civ5Map` | 138886 | `ddebab29d3be410b57f54637537f03a04e7802eea14954bd46953c4a45a3f4d4` | 11; 90x62; 8/0; 70 |
| `game/Assets/DLC/DLC_01/Scenarios/Mongol Scenario/MongolScenario.Civ5Map` | 119368 | `4fb71c6274577dabbbf5f0497d5f934981ae1ebe8f420296b0f6460dca1d8cf5` | 12; 85x40; 9/11; 100 |

The eleven base map-list files have zero scenario player/city-state counts;
their preview counts are not guessed from Worlds.DefaultPlayers/DefaultMinorCivs.
CivilWar supplies 2/0 and 50 turns, Fall of Rome 8/0 and 70 turns, and Mongol
9/11 and 100 turns. Fall of Rome explicitly stores WORLDSIZE_LARGE and
GAMESPEED_QUICK; version-7 files use area fallback. Mongol's early leading
player marker is 1, distinct from its actual game-description player count 9.
Scenario samples were only parsed, never activated or loaded into an engine.

The 29-row C3e map list has 11 Civ5Map and 18 Lua files. Applying the corpus's
Map_Sizes basename filter with the declared Debug snapshot removes the six
Earth size variants, leaving five non-Lua preview calls plus 18 Lua shortcuts
per route. This is a DATA/source derivation, not a new native mount trace.

## Mod metadata reconciliation

The two installed YnAEMP .modinfo files agree with the selected database on
their ID/versions: v22 has no dependency/reference/block entries; v25 has two
optional references (More Luxuries and City States Expansion), no mandatory
dependencies. Community Patch v151 metadata supplies required game version
1.0.3.124..1.0.3.999, ten DLC dependencies and five blocked mods; VP v17
requires CP v151..999. The parsed XML identities/hashes are in the input table.
Relationship Type=2 is required, Type=1 reference and Type=-1 block in the
database. Names/descriptions do not replace IDs/versions for the decision.

Nine enabled pairs in both snapshots:

| Mod ID | Version |
|---|---:|
| `d1b6328c-ff44-4b0d-aad7-c657f83610cd` | 151 |
| `8411a7a8-dad3-4622-a18e-fcc18324c799` | 17 |
| `24923240-e4fb-4bf6-8f0e-6e5b6cf4d3c2` | 1 |
| `6521c02b-1c78-4826-a5b0-faed86235e98` | 1 |
| `3645dbca-bdfb-4d86-bdc5-46cb5a426cc2` | 1 |
| `eb8f6ed3-109d-4f2f-a81d-516c8d2f91c1` | 1 |
| `36e88483-48fe-4545-b85f-bafc50dde315` | 25 |
| `aec5d10d-f00f-4fc7-b330-c3a1e86c91c3` | 22 |
| `170c8ed1-b516-4fe2-b571-befeac39d220` | 39 |

The browser's v22 candidate shares the enabled v25 ID and returns 2 before
dependency/content tests. That prediction needs no inferred DLC ownership.
Vectors needing eligible DLC declare a supplied package/version list. Tests
of missing dependencies remove only fixture enabled pairs; version and block
tests identify synthetic modifications explicitly. Two actual installed
scenario identities exercise FiraxisScenario exclusivity in an isolated
projection. No positive Exclusivity property or active installed mod-block
conflict was found in the selected owner data; those general-rule cases use
clearly synthetic rows. They do not describe an observed blocked owner session.

## Validation and limits

| Check | Result |
|---|---|
| `python -X utf8 client/tools/contract_vectors.py` | PASS: 27 families, 707 vectors; schema/references only |
| `python -X utf8 client/tools/contract_vectors.py --self-test` | PASS: 27 synthetic family sets, 34 rejection cases, rule-name parsing |
| Baseline comparison | All 650 prior input/expected objects unchanged; 57 additions; existing IDs retained |
| Map DATA reader assertions | 14 installed files, exact structural EOF; 84 truncation rejections |
| Mod fixture arithmetic audit | 18 declared decision fixtures agree with the ordered rules; not native measurements |
| Numerical distinction | New real vectors differ from float32-widened values by more than unchanged 1e-9 tolerance |
| Scope/size review | Contracts append-only; tracked changes only client/spec; each changed/new file at most 1 MiB |
| Own-client/native behavioral runs | NOT RUN in this ANALYST task |

Question A outcome: **no expectation correction**. Recorded provenance
UI-C2F-DB-REAL/UI-C2F-GAMEINFO-ROW corrects the earlier contract's narrowing
clause. Three DB vectors are added; existing EUI fallback/Rome/minor vectors
and shared relative/absolute tolerance 1e-9 remain unchanged. No vector schema
or contract_vectors.py change was needed. C3g must support the new stimuli and
execute all vectors; schema success does not certify behavior.

New vectors by question: A 3, B 5, C 24 (22 computations, including 14 real
maps, plus 2 failure/arity cases), D 18, E 7 (4 enum, 3 following control-ID).
The five questions touch six existing contract files because A spans DB
and GAMECORE-exposure. No new provider family was required.

The final combined scope/complexity review kept this pass to contracts,
independent fixtures and documentation; no runner extension, runtime probe,
asset bundle, dependency or speculative implementation was added. Remaining
runtime/profile and malformed-input limits are explicit in
[c2f-unresolved.md](c2f-unresolved.md). This is an analyst-contract completion,
not C3g implementation completion or M1/native/reference acceptance.
