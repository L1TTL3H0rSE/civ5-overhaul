# C2b provenance and analyst boundary

ANALYST under mandate 14a; owner decision “Выбираю свой клиент”, 10 October
2026. Worktree `civ5-c2b`, branch `codex/C2b`, base/main-at-launch
`5f971e2b1dec52d8071fda80de926073ef529264`. C3b receives `client/spec` only.

**No analysis artifact is referenced from the contracts or vectors.** Area
IDs below name purposes, not addresses or links into a project. No native
addresses, field layouts, disassembly, decompiled code or transcribed native
logic are delivered. The contracts state bounded observable behavior in
words, tables and arithmetic; they have no dependency on private analysis
outputs. The only tool change is the public vector validator's family/rule
recognition and its self-tests. No client runtime implementation was changed.

## Evidence order and source notation

The requested plan sections (8r/8q/9b/9a and mandate 21–32), HANDOFF, C3 report
and evidence, client README, existing C2 contracts/vectors and P1/API/unknown
catalogs were read before analysis. C3's five regenerable diagnostic files
were read from its worktree without mutation. The open Lua/XML/data corpus
was examined before targeted native areas; runtime-only gaps became explicit
measurement proposals, not guessed defaults.

| Prefix | Read-only source |
|---|---|
| game: | `Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V` |
| game-ui: | `game:Assets/UI` |
| game-dlc: | `game:Assets/DLC` |
| user: | `C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5` |
| steam: | `Z:\SteamLibrary\steamapps` |
| repo: | This C2b checkout, at the identified launch base unless stated |
| vp-src: | The read-only open VP source checkout in the original workspace; HEAD `dcb33a654cd9e8efb038a0733b4025e19cbcd8ba` |

CORPUS line numbers normalize CRCRLF/CRLF/CR to one newline before counting;
source bytes and hashes are unchanged. DATA citations identify file and
field/table; BINARY citations identify only the area; UNKNOWN citations name
a proposal in [c2b-unresolved.md](c2b-unresolved.md). Classification counts use
each rule's primary class; a rule may also cite corroborating open data.

| Corpus/data examined first | Resolved without a native behavioral guess | Limit |
|---|---|---|
| Actual FrontEnd/MainMenu, Options, tutorial, multiplayer, PremiumContent, InstalledPanel and EUI includes | Eager call sites and guards; Lua selection/disable consequences; real template IDs; the seven one-function EditBox registrations; EUI's UI_bc1 assignment | Does not establish provider return arity, native ownership or runtime branch exposure |
| Executable's version resource and Steam install manifest | Four fixed components, textual version class/format, distribution build identity | UI string formatting/cache needed separate static analysis |
| 24 Civ5Pkg descriptors | 18 distinct GUIDs, Upgrade/Ownership declarations, skins/priorities, UI_4K and EUI installed as DLC | Does not prove entitlements, active registry order or duplicate-GUID lookup |
| Three ModUserData SQLite stores and cached mod database | Actual location/schema/storage types; Scale=2, absent Wanted; empty tutorial completions; 12 scenario rows; 23 installed mods and nine cached enabled/activated rows | Persisted cache is not a current FrontEnd activation trace |
| Styles, Options XML and real templates | Check/slider/scroll dimensions, PullDown sections/padding, actual ScrollAnim textures, LoadButton/ListingButtonInstance/InstanceOne IDs | Native composite construction/calculation needed separate reading |
| Existing ggxml metrics | Integer A/V/space/period advances and baseline/line step inputs | Word-boundary/space handling needed separate native reading |
| Open VP map-preview and Lua-bridge sources | Preview field shapes and null scratch-deal bridge result | Does not identify owner-session exposure or prove parity with the selected installed gamecore |

SQLite inspection used `mode=ro&immutable=1`; hashes before/after each query
set matched. The final source identities below still match those snapshots.
All 399 conditional M1 candidate identities remain in the existing manifest;
the Lua/XML files scanned for this pass were checked against their manifest
hashes. The inactive EUI_context source is separately fingerprinted solely to
establish Lua ownership; it was not added as an eager M1 input or vector asset.

## Static tools and memory gate

- Reused Ghidra **11.0.3 PUBLIC** and the existing C2 UI project, copied into
  the current worktree's ignored analysis area. The original project/tools
  were read-only. Headless processing used `-noanalysis`, targeted functions
  and direct-call/adapter checks, with Java heap capped at **3G** and two CPUs.
- Microsoft OpenJDK **17.0.19+10 LTS**, Python **3.13.2**, existing pefile
  **2024.8.26**, LLVM **19.1.7** static disassembly and Python SQLite
  **3.45.3**. File-backed PE byte arrays were never executed or obtained from
  live-process memory.
- **No downloads.** No game, engine, original DLL, C++ compiler/linker or own
  C++ client was run. Regenerable C3 inputs sufficed; no target executable was
  patched and no CEG handling was attempted.
- Ten headless starts passed the **6144 MiB free system commit** gate;
  observed range **10213.6–13789.5 MiB**. **Zero waits, zero processes killed.**
  Exact gate timestamps/values are in the requested pipeline status. Other
  static/data helpers were bounded below 1 GiB. Failed/provisional function
  candidates were checked or discarded; their names were not treated as proof.

## Areas by name and purpose

This table lists the new C2b areas. Original C2 area definitions remain in
[c2-provenance.md](c2-provenance.md). “BINARY” means static evidence within the
specified bounds, not execution, rendering acceptance or full native ABI
compatibility.

| Area ID(s) | Purpose |
|---|---|
| UI-GAME-VERSION | Resource-to-cached-UI version formatting and repeated query effects |
| UI-GAME-INVITATION | No-pending-token return and boundary of positive navigation |
| UI-GAME-DESKTOP-CAPS; UI-GAME-LEADER-CAPS | DX11/touch constants versus initialized leader capability |
| UI-GAME-DISPLAY-MODES; UI-GAME-CURSOR | Mode count/six-result tuple, index range, cursor previous-value return |
| UI-GAME-MAP-PREVIEW; UI-GAME-SCRATCH-DEAL; UI-GAME-VISIBLE-CONTEXT | Script-preview short circuit, gamecore bridge, absent/present context result |
| UI-NET-STEAM-STATE; UI-NET-LAUNCH-STATE | Missing interface versus offline boolean; absent matchmaking guard |
| UI-NET-DEDICATED-STATE; UI-NET-RECONNECT-HOST | Ordinary network mode, reconnect constant and no-lobby host result |
| UI-NET-OVERLAY-POSITION; UI-NET-OVERLAY-STATE | Option validation/default and absent-utilities effects |
| UI-MOD-USERDATA-OPEN; UI-MOD-USERDATA-VALUE; UI-MOD-USERDATA-WRITE | Named/versioned SQLite store, bound dot-call closures, typed values and persistent writes |
| UI-MOD-SCENARIOS; UI-MOD-TUTORIAL-VERSION | Scenario query iterator/end result and tutorial version query |
| UI-MOD-PACKAGE-LIST; UI-MOD-PACKAGE-QUERIES | GUID serialization, duplicate-preserving append, package getters and ContentType constants |
| UI-MOD-ACTIVATE-DLC | Empty active-mod request and data/VFS/UI rebuild boundary |
| UI-MOD-BROWSER-LIST; UI-MOD-IDLE-WORKSHOP; UI-MOD-MAP-LIST | Local installed listings, idle download/install results, batch status shape and map enumeration shape |
| UI-INSTANCE-TEMPLATE-REGISTRY; UI-INSTANCE-CREATE; UI-INSTANCE-PARENT | Local deferred templates, creation/return and context versus parent ownership |
| UI-INSTANCE-OUTPUT; UI-INSTANCE-ENTRY | ID-to-handle output population and PullDown entry binding |
| UI-INSTANCE-PULLDOWN-OWNERSHIP; UI-INSTANCE-DESTROY | GetButton/ClearEntries, owned descendants and DestroyAllChildren |
| UI-EDIT-CHECKBOX-XML; UI-EDIT-CHECKBOX-LAYOUT; UI-EDIT-CHECKBOX-VALUE | Defaults, image/caption geometry, Lua truth and check-handler registration/setter effects |
| UI-EDIT-EDITBOX-XML; UI-EDIT-EDITBOX-TEXT; UI-EDIT-EDITBOX-CALLBACK | Edit defaults, stored text/programmatic setter, one-function callback overload |
| UI-EDIT-SLIDER-XML; UI-EDIT-SLIDER-VALUE | Shuttle/track defaults and normalized-value geometry without callback |
| UI-EDIT-PULLDOWN-XML; UI-EDIT-PULLDOWN-GEOMETRY | Embedded data sections, popup threshold/padding/entry width and calculation |
| UI-SCROLL-XML; UI-SCROLL-INITIALIZE | Scroll chrome construction/ownership and initialized native wiring |
| UI-SCROLL-EXTENT; UI-SCROLL-VALUE | Visible inside-child bounds, internal extent and normalized translation |
| UI-SCROLL-CHROME; UI-SCROLL-TRACK; UI-SCROLL-ANIM-XML | Hide versus disable, track/shuttle sizing and ScrollAnim construction boundary |
| UI-LOAD-SKIN-SELECTION; UI-LOAD-MOUNT-ORDER | Eligible skin selection, grouped priority/submount insertion and ties |
| UI-LOAD-VFS-RESOLUTION; UI-LOAD-MOD-IMPORT | Overriding/fallback paths, Assets, activated import predicate and activation-phase mounting |
| UI-LOAD-INCLUDE-ENUMERATION | Reverse mount traversal, within-index traversal and duplicate retention |
| UI-TEXT-WORD-BOUNDARY; UI-TEXT-WORD-SPACES | Plain-space lookahead/equality and automatic-wrap whitespace behavior |
| UI-ENV-MAPMODDATA | Native empty-table creation versus EUI's later Lua-owned field |

## Rule and vector accounting

Counts below are **new C2b rules only**; LOAD/TEXT/ENV originals are preserved
verbatim before their appendices. Resolved-class counts are not runtime PASS
counts. There are **100 new rules: 20 CORPUS, 12 DATA, 57 BINARY, 11 UNKNOWN**.

| Family | CORPUS | DATA | BINARY | UNKNOWN | New vectors | Family total vectors |
|---|---:|---:|---:|---:|---:|---:|
| C2-GAME-menu | 3 | 1 | 8 | 2 | 8 | 8 |
| C2-NET-menu | 2 | 0 | 6 | 1 | 7 | 7 |
| C2-MOD-menu | 3 | 5 | 11 | 2 | 10 | 10 |
| C2-INSTANCE | 3 | 0 | 7 | 1 | 12 | 12 |
| C2-EDIT | 4 | 2 | 10 | 1 | 17 | 17 |
| C2-SCROLL | 1 | 2 | 7 | 1 | 15 | 15 |
| C2-LOAD addendum | 1 | 1 | 5 | 1 | 16 | 28 |
| C2-TEXT addendum | 1 | 1 | 2 | 1 | 13 | 38 |
| C2-ENV addendum | 2 | 0 | 1 | 1 | 3 | 7 |

**101 added vectors; 291 total in 21 families.** Original 190 vectors are
preserved. All new computational families and each computational addendum
have at least ten new vectors; each provider family has at least three.
Provider fixtures explicitly supply state; LOAD collision fixtures reuse
real M1 payload names in declared isolated mounts, not claimed installed
package contents. Vector asset references all belong to the pinned 399-file
M1 candidate set. UNKNOWN rules are not accepted as passing-vector references.

The schema remains version 1. The validator adds six families, the `-menu`
rule suffix and computational minimums for LOAD/INSTANCE/EDIT/SCROLL.
Self-tests cover 21 family sets, 26 rejection cases and rule-name parsing.
Schema/reference validation of all 291 vectors passes. **UI behavior NOT
RUN** in C2b; C3's earlier 189/190 behavior result is not a result for these
new vectors. No build/render test is implied by a JSON validator exit code.

## All 27 C3 diagnostic labels

The counts below sum to **575**. They retain the observed failure frontier;
no row claims that a C3b implementation has cleared it.

| Label | Count | Contract disposition |
|---|---:|---|
| Locale/XML.String | 52 | C2-TEXT addendum: 30 wrap rejections, 22 missing-argument rejections; latter UNKNOWN |
| CheckBox | 56 | C2-EDIT defaults/layout/value/registration |
| EditBox | 31 | C2-EDIT defaults/text and distinct callback overload |
| PullDown | 18 | C2-EDIT composite geometry and C2-INSTANCE ownership |
| ButtonData | 18 | PullDown section, C2-INSTANCE-01 and C2-EDIT-11 |
| ScrollPanelData | 18 | Embedded viewport definition, C2-EDIT/C2-SCROLL |
| ScrollBar | 48 | Embedded Slider, C2-SCROLL |
| Shuttle | 57 | Embedded slider grid, C2-EDIT/C2-SCROLL |
| UpButton | 44 | Embedded Button, C2-SCROLL |
| DownButton | 44 | Embedded Button, C2-SCROLL |
| StackData | 18 | PullDown embedded stack definition, C2-INSTANCE/C2-EDIT |
| InstanceData | 18 | PullDown local entry template, C2-INSTANCE |
| ScrollAnim | 4 | C2-SCROLL construction/geometry; visible animation pixels UNKNOWN |
| Slider | 9 | C2-EDIT normalized state/geometry |
| Modding.OpenUserData | 2 | C2-MOD-menu SQLite store/closure/types |
| Lua.execute | 65 | Mixed failures, broken down below; not one missing provider |
| MapModData.UI_bc1 | 20 | C2-ENV ordinary nil lookup and EUI Lua ownership |
| include | 37 | Execution cascades plus LOAD order boundary; not 37 established wrong winners |
| Control.SetText | 2 | LoadTutorial plain wrap; ContentSwitch markup remains UNKNOWN |
| Modding.GetInstalledFiraxisScenarios | 1 | C2-MOD-menu row iterator and local DATA |
| Lua.callback | 6 | Five provider failures and one markup failure; sites below |
| Network.IsConnectedToSteam | 2 | C2-NET-menu missing/offline/online types and Internet consequence |
| Control.RegisterCheckHandler | 1 | C2-EDIT registration without invocation |
| ContentManager.GetAllPackageIDs | 1 | C2-MOD-menu descriptor IDs and eligible registry serialization |
| Matchmaking.IsLaunchingGame | 1 | C2-NET-menu no-launch state |
| UI.GetVersionInfo | 1 | C2-GAME-menu version DATA plus formatting/cache BINARY |
| UI.CheckForCommandLineInvitation | 1 | C2-GAME-menu no-pending-invitation state |

The 65 Lua.execute entries consist of **20 direct UI_bc1 field failures,
37 include-execution cascades, 3 SetCivNames EditBox callback-signature
failures, and one each for OpenUserData, LoadTutorial wrap,
RegisterCheckHandler, GetAllPackageIDs and GetVersionInfo**. That accounts
for all 65 without assuming every later include will succeed after a fix.

The six Lua.callback roots are: SinglePlayer.lua:94 (scenario iterator),
MultiplayerSelect.lua:154 and ModsMultiplayer.lua:87 (Steam state),
DedicatedServer.lua:5 (launch state), EUI FrontEnd.lua:10 (invitation), and
FrontEnd/ContentSwitch (inline markup, UNKNOWN). Their provider failures do
not establish a new generic callback-delivery rule.

## Input identities

C3 files were read-only inputs from `civ5-c3/client/out`, generated by the
already committed C3 spike. They are not new pinned reference fixtures and
need not be transferred to the implementer to understand the contracts.

| Input | Bytes | SHA256 |
|---|---:|---|
| m1-missing.json | 117562 | `29dd4eca68f364df499f200179c532d2de7870d0751a7e7a8f0cec26bfec6a4d` |
| m1-tree.json | 921266 | `ea1a2e6d969b3dfb6af48f9f29203d19c1d0d594efce298ac1e3ed8c6412bd61` |
| m1-stderr.log | 48034 | `cee1dd3843275a0873e255bc462b0dd1f372503f6427d0de337d93fed9c96b95` |
| m1-calls.json | 28894 | `5394aa7583a52ffd391fca1e7c186736c210ee54d43f2ec12c29d2d94c2d2704` |
| m1-lua.json | 23765 | `b5f5eec94841eeb215cb60c00a1808ca524bf6c0371b06f7f2c0ae4d81c0d296` |

Additional corpus/data identities and all descriptor hashes follow. Only
version/install identity fields were used from the Steam manifest; no account
identifier or descriptor key is reproduced.

| Source | SHA256 |
|---|---|
| game:CivilizationV_DX11.exe | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| steam:appmanifest_8930.acf | `db4db25296fd0204b1357ee9be5b423f0684cfe652800addc9a86dcaff36435c` |
| repo:client/spec/m1-main-menu-assets.json | `96a88e33745f8f65283e6e74a7c632f6501610fdf78490aa4dcf327a3297030c` |
| game-dlc:UI_bc1/Core/EUI_context.lua | `d9eba071a73353f57230f1c05aead6e567735a4a23ee4d071d5ba42aab418b12` |
| user:ModUserData/civ5_uiscale-1.db | `268cfcda5bf66e564b2cefb83ee978646ee6cb015014701d6c85e5ebe9b653ae` |
| user:ModUserData/Enhanced User Interface Options-1.db | `5f5e021f9e9b583f34df0f369ecf6962108953d0e4362436964e24b6658f53cb` |
| user:ModUserData/df3333a4-44be-4fc3-9143-21706ff451d5-1.db | `1b36fbd3619715451a12ee39ca42b0588ff9f749ec9e1a784dd7cc206c685912` |
| user:cache/Civ5ModsDatabase.db | `ca97ef5ad26ea3dea40e0b76f5d79e983576bbd2c74c7a5c90f38e9dc0ebb9bb` |
| vp-src:CvGameCoreDLL_Expansion2/CvDllWorldBuilderMapLoader.cpp | `af6c233416cac60c3f626469fff6ed272aa369f035d3aa0c90ff92829a962e15` |
| vp-src:CvGameCoreDLL_Expansion2/CvWorldBuilderMapLoader.cpp | `8af5096d94df5db14e48a0ec52997dffb36dc8f0df73b5c03cb63f69d620f194` |
| vp-src:CvGameCoreDLL_Expansion2/CvDllScriptSystemUtility.cpp | `bd8340f0923393f8967ef33e28c62eab1a3b1a68c9c3feb27132fbcdeae5e003` |
| vp-src:CvGameCoreDLL_Expansion2/Lua/CvLuaSupport.cpp | `a5f07adf4937f0638090d765b61982eafc587bcb366558d2e9b2c2bb6079258f` |
| vp-src:CvGameDatabase/include/LuaExposures.h | `529a5ff7cc2b9da1cb0c5276b5e633c518c00784201b10431398d9d498905f34` |
| game:Assets/DLC/DLC_01/Mongol.Civ5Pkg | `07433c297643f3fcb79a1a169e802c144015db306a7be1ca04b2a467fb352ffd` |
| game:Assets/DLC/DLC_02/SpainInca.Civ5Pkg | `ef28f2793b64f8e66e2af5e45a75891e3bc50db7b47afc193da3e6203f1b4ed1` |
| game:Assets/DLC/DLC_03/Polynesia.Civ5Pkg | `395382e6cf1c04a0af0de4c56975be0d131dc2e766965a6288783c2c539ed5cd` |
| game:Assets/DLC/DLC_04/Denmark.Civ5Pkg | `d42c5bfa5bde84b0a6930e9083ea92712c3c3da36166d806b411ab49b4b8dce4` |
| game:Assets/DLC/DLC_05/Korea.Civ5Pkg | `1a2f4bb66aa88714af5c292c88909c29289fc22a27ad23507d7b7092aa4649bd` |
| game:Assets/DLC/DLC_06/AncientWonders.Civ5Pkg | `e4e091e8ad4b5ff006554595359071e3f53bb3a233dd50651c3d1ee092eda7f9` |
| game:Assets/DLC/DLC_07/CivComplete.Civ5Pkg | `0f4fff7b709179e03190cd997da48e425ac1f2a256da5cadd99027db02c4206c` |
| game:Assets/DLC/DLC_Deluxe/Babylon.Civ5Pkg | `bab83797191c56df18090bb472db5228ce8ce42d54d0189ff9c5b58821b858b4` |
| game:Assets/DLC/DLC_SP_Maps/DLC_SP_Maps.Civ5Pkg | `87a1833548c7032de6cca1346636be61217752ed37660e9b6f94bd80e68ae2a9` |
| game:Assets/DLC/DLC_SP_Maps_2/DLC_SP_Maps_2.Civ5Pkg | `127a2b0752f47747958495864506de8a96305d75ccaa90105455a59c196b5ecc` |
| game:Assets/DLC/DLC_SP_Maps_3/DLC_SP_Maps_3.Civ5Pkg | `174deb5cd49cb588097137a8aa7aa15a5cf93c576bae935ebeb3ab1e3a2bfa8e` |
| game:Assets/DLC/Expansion/Expansion1.Civ5Pkg | `bf3a4ce8985b1b3de8bbb959d3e2695478ffdab238bff4d3a734ec8a2ec4fdff` |
| game:Assets/DLC/Expansion2/Expansion2.Civ5Pkg | `c5886615f8c15f1f78c10f61ee8c708c12834756604c361a4273a1afb86281c7` |
| game:Assets/DLC/Shared/Upgrade1.Civ5Pkg | `1a817a8946eb0226167410562c0dbeb246d2bb193b555cb2d81ce3b767593486` |
| game:Assets/DLC/Tablet/Tablet.Civ5Pkg | `84ace4c5bc0ba77b16206ed01418f8012a0a8444b9dcc7d59ebed210bc7ea910` |
| game:Assets/DLC/UI_4K/UI_4K_0.Civ5Pkg | `94af4c1afee13fa56b8b3e98ccc28473bd43f01b5afeaeb7707751c81ee5513b` |
| game:Assets/DLC/UI_4K/UI_4K_1.Civ5Pkg | `838beab9258b3587af3eb5d7e40d110b2a9b9508d50114ccfdc5adff09f43e79` |
| game:Assets/DLC/UI_4K/UI_4K_2.Civ5Pkg | `c5eab9ceb57b014d2c6e306e91008eb7c4b2465f7c8f44ada8a99183fbe0eb3a` |
| game:Assets/DLC/UI_bc1/EUI_0.Civ5Pkg | `03a5cb2d67fd67848f86c9012b0efa8a87bdea6778e572cdc0370d2732a1b8fd` |
| game:Assets/DLC/UI_bc1/EUI_1.Civ5Pkg | `d69a2fa0e261446261d55acb7b6cad2a74e7760e3665ef648582cc9b2d537176` |
| game:Assets/DLC/UI_bc1/EUI_2.Civ5Pkg | `f168447b85dc3eba9f098c8c34152ba84c42aef313045c6119081d8965f45190` |
| game:Assets/DLC/VPUI/VPUI_0.Civ5Pkg | `9eea11a6204974c85ed15ba8a87bfa57122520a0d5bd3aed1798745fad002cb7` |
| game:Assets/DLC/VPUI/VPUI_1.Civ5Pkg | `3f72e3c74d890fbd8aab42fb13f5baecf86a305c416a95396c9974068ad512bb` |
| game:Assets/DLC/VPUI/VPUI_2.Civ5Pkg | `f3e426b56273f19eca44a0967f139d9229e0b98043ac4a663fd6a050f945a3c8` |

## Verification and limits

The four deliverable groups are separate local commits: contracts, vectors
and validator, M1 handoff, and this unresolved/provenance record. Exact commit
IDs, completion timestamp, per-family counts, areas and every memory gate are
in the requested owner pipeline status. No push or merge was performed.

Checks cover the public vector schema/references and rejection tests, all
new file sizes under 1 MiB, original C2 contract prefixes/vector preservation,
clean-room address/artifact-reference scans, diagnostic totals and source
identities. Self-review followed Ponytail; it was not an independent review.
No original-client execution, own-client behavior run, screenshot/reference
capture, pixel comparison or full compatibility claim is made. Runtime
UNKNOWNs and the newly exposed provider frontier remain explicit.
