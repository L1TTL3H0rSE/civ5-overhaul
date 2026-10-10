# C2d provenance — fourth M1 contract pass

ANALYST under mandate 14a and the owner's 10 October 2026 decision
“Выбираю свой клиент”. Worktree `civ5-c2d`, branch `codex/C2d`, launch base
`af3df7cf72833a1036e0f8d2ee817efe03d4ca3f`. **C3e receives `client/spec`
only.** The concurrent C3d implementation was neither changed nor executed.
The only tracked change outside spec is the expressly allowed validator
family registry extension (AUDIO-menu and computational TOOLTIP).

**No analysis artifact is referenced from the contracts or vectors.** Named
areas below identify purpose only. No addresses, offsets, disassembly,
decompiled implementation or native pseudocode are delivered. Private
projects, extracts and helper outputs remain in this worktree's ignored
analysis family directories; the implementer does not receive them. Static
derivation supplies contracts, not native runtime validation or M1 acceptance.

## Evidence order and identities

Read first: civ5-plan.md sections 8z, 8w, 8y, 9b, 9a and mandate 36–44, with
the task's decisions 21/22/27; HANDOFF; C3c REPORT/evidence; all existing
contract/vector families; M1 handoff; C2c unresolved/provenance and ui-unknowns.
The 25-family, 390-vector baseline was preserved. Corpus/data resolved call
sites, language/audio inputs, EUI color selection and include causality first.
Remaining native shape/registration/computation used static analysis by area.
Runtime-only questions became the six explicit C2d measurement proposals.

| Prefix | Read-only source |
|---|---|
| game: / game/ | `Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V` |
| game-ui: | game Assets/UI |
| game-dlc: | game Assets/DLC |
| user: | `C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5` |
| repo: | C2d launch base above, except these deliverables |
| C3c diagnostics | `C:\Dev\_Personal\_Mods\civ5-c3c\client\out`, read-only |

CORPUS uses normalized source lines (CRCRLF/CRLF/CR each count as one newline).
DATA cites named fields/tables in original files. BINARY cites area names.
UNKNOWN includes a later measurement proposal, never a passing vector.
SQLite reads used `mode=ro&immutable=1`; hashes before/after those reads
matched. INI reporting was restricted to selected language and volume fields;
no credential value or environment-secret file was read/exported.

The 70 distinct Lua/XML identities in C3c's context/include records were
verified against installed files and the existing M1 source inventory. All
matched. Include records contain source/hash/stage and prove entry into the
selected chunk. They do not prove owner-session source selection or original
client execution. The full 399-candidate inventory remains unchanged.

| Family | Resolved first from CORPUS / DATA | Why native reading was needed |
|---|---|---|
| LOCALE | Sort/capture/Options consumers; one English Languages and SpokenLanguages row; selected INI types; installed English ICU collation/number resources | Return arity/shapes, language registry versus text tables, UTF-8 collation/case path, percent formatter and whitespace predicate |
| AUDIO-menu | Four Options knob names and silent load sites; AudioParams hierarchy; four persisted percentages | Global registration, IDs/lookup, local normalized gain, absent model/ID behavior, settings conversion and explicit save boundary |
| ENV | EUI's InStrategicView feature test and Color branches; SelectMapType Path consumers | Unconditional native global/namespace exposure, function result versus presence, exact path helper behavior |
| TOOLTIP | Six immediate setup setter failures; ToolTips XML/Lua basic-control contract | Retained state/references, registration timing, hidden type construction, table population and active-target refresh notification |
| INSTANCE | Three SelectGameSpeed routes use i−1 and immediately access produced controls | Valid zero-based insertion order, return shape, same receiving context/output ownership as ordinary construction |
| LOAD/runtime | Correct selected entry sources; three nested include failures in eight roots; Locale.ToLower failure and prior Lua side effects | Native UI exports captured by the next lines; gameplay invocation remains a separate boundary |
| GAMECORE-exposure review | Unchanged EUI color construction and existing pinned data expectations | ENV's native function exposure establishes the selected branch; no new gamecore analysis or execution |

### Frozen C3c input records

Source `stand/evidence/c3c-m1.json` records 22/45 completed contexts (21
diagnostic-free), 96 includes (72 completed/24 failed), 18,817 provider
records, 123 diagnostics and vector outcomes 387 PASS/3 FAIL. MainMenu shown
and RestoreUI completed. C2d did not regenerate these inputs.

| File | Bytes | SHA256 |
|---|---:|---|
| `m1-providers.json` | 36176852 | `6fc72835c8332bb9184786432bf55f05ea89c9c25dc8fefe40953001c449fb03` |
| `m1-missing.json` | 33674 | `c53956adf1a384fe7e4ef0d073a5d04a045b89df4138d7d6270d92bb86d616c1` |
| `m1-contexts.json` | 82343 | `61a7ecde2ca26956fbc8ccbc35f4af7c75a94c770eb668606db4dc30929a3327` |
| `m1-tree.json` | 1322182 | `bfb80f043c6e314ec5f82e1c778bc716c282664947f449ed41d50e6b806b33c2` |

### Additional DATA and native input identities

Files are inspected in place as data; no payload is included in spec. The
two ToolTips candidates are native bootstrap dependencies absent from the
frozen 399-candidate inventory. Their source gate is explicitly handed to
C3e without changing fixtures, pins or that inventory.

| File | Bytes | SHA256 |
|---|---:|---|
| `game/CivilizationV_DX11.exe` | 16982584 | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| `game/CvLocalizationWin32Final Release.dll` | 822784 | `9b783bc3828f3e56b9a117cd59fb4e8957b485da24569deb01a988db4c50eac4` |
| `game/Assets/UI/FrontEnd/ToolTips.lua` | 989 | `e379a0b937591a73247ee90991d0cc8b6ec780073f69fa2a3707dec077f78130` |
| `game/Assets/UI/FrontEnd/ToolTips.xml` | 839 | `e24bf2148732436f42a0bb1b9227c4c842205fc7e556181a944643c7f03e0451` |
| `game/Assets/Sounds/XML/AudioParams.xml` | 9655 | `ffe4f55e9bedac9f0ed922a4e7c759a9726824810272d80191544b201997ec57` |
| `game/Assets/Gameplay/XML/NewText/English.xml` | 529 | `1f0e5d1817613460e4cabe2653719edfb466b58aacc8d7c568c32aece2591f9b` |
| `game/Locale/icudt44l.dat` | 10107824 | `2bdb5ffec94cfa7d36cb9bd063ca4aec867d6431ab44aae04616a5962e646fda` |
| `user/config.ini` | 8476 | `22de2b1e0f3f4693eb68907b2b38dcd3d04ea9db821b5239578eda10a80ecb4d` |
| `user/UserSettings.ini` | 1582 | `251e8ba822d061f2e3f8b97d3a4ef47ec784d859b73f45c10e4b3082cf2cb40f` |

| Refreshed read-only cache | SHA256 | Use / limit |
|---|---|---|
| `user:cache/Localization-Merged.db` | `1d9a25c639a5a643e13162a069b6142d9f684ebc353a415621753f6afdcec549` | Languages, SpokenLanguages, LanguagePriorities rows; not active registry proof |
| `user:cache/Civ5CoreDatabase.db` | `df9bfb353796c678e6287eb0858420732cebec1f9a991900f2cc9426a31fd01e` | Identity/schema check only; not a replacement for existing C2c vector snapshots |
| `user:cache/Civ5DebugDatabase.db` | `0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c` | Identity/schema check only; not a replacement for existing C2c vector snapshots |

C3c preserved localization SHA256
`cda6013aa7f1441870360819a90ae8cf9c2434c4f870fe3d6e447e78b5702b01`
and Debug SHA256
`d8a50c5a386b3c650791d15fb336af2aaa657e704ec8ca3076d54df77dea49bd`.
The refreshed hashes above differ. C2d labels its new language fixture
separately and leaves every older input/expected object unchanged. English
language rows or matching colors do not establish whole-database equivalence.
Both current selected language types are en_US; the two lists contain only
English. Other Language_* tables are not additional supported list entries.
Persisted Music/Effects/Speech are 44 and Ambience is 45, in integer percent.

ICU resource inspection established the en_US → en/root fallback, English
standard collation tailoring/default options, percent pattern #,##0% and
number symbols from the installed `icudt44l` data package. The resource reader
checked the package/resource signatures, English tailoring, US measurement/
paper fields (pooled-key decoding), percent pattern and default numbering
system. It did not invoke ICU or the game's localization DLL. This supports
bounded data-derived vectors, not all Unicode/ICU behavior.

### Principal corpus sources

All of these are also in the existing candidate inventory; no payload or
private extract is required to identify them.

| Source | SHA256 |
|---|---|
| `game/Assets/DLC/UI_4K/Fonts/OptionsMenu.lua` | `62f6b84f0caba160fb28bfc9a07cc9fd4b7762469250deb35e97fd3a8e163f23` |
| `game/Assets/UI/FrontEnd/GameSetup/SelectGameSpeed.lua` | `724a9bd17a55a70731d1c760159b42dc4789002aac2924bf5e0990bc3bd2bc6e` |
| `game/Assets/UI/FrontEnd/GameSetup/SelectDifficulty.lua` | `c657f6b89e2d0aefe1b845944c590db195df1b4f5704ff6e57fcca14a2c76a15` |
| `game/Assets/UI/FrontEnd/GameSetup/SelectMapType.lua` | `c85f57bbd78c56e1a077996c1302a95c06a4e03a22f3f417885dd80f038e8eb6` |
| `game/Assets/UI/FrontEnd/GameSetup/SelectMapSize.lua` | `6d87e77d35f7b8dbc8dcb904912538cd47290c3a7872fd93dc60357a63aaa3dc` |
| `game/Assets/UI/FrontEnd/Modding/InstalledPanel.lua` | `6eed4610fe9a270f65007af814299f46d1c2f0f910b7f3c42cebc21c40f7b81e` |
| `game/Assets/UI/FrontEnd/PremiumContentMenu.lua` | `0c576f9b7f9af57cdeac898afe9d996eef40890bc15c218c8feb7b9a291498bb` |
| `game/Assets/DLC/UI_bc1/Core/EUI_core_library.lua` | `67b5244d54d387858b67fb4cfcdd9e495b6c2f674b6873bbec787f69916f2563` |
| `game/Assets/DLC/UI_bc1/Core/EUI_tooltip_library.lua` | `37c21c84603d3589a642c4ffe12b38641d5e7ac70aa648d01e11b488fb5e9733` |
| `game/Assets/DLC/UI_bc1/Core/EUI_tooltips.lua` | `1f01ef58f7db8be9d7c8c29d71cd2c880dcbc8746e225c3b0283b32f200140c9` |
| `game/Assets/DLC/UI_bc1/ToolTips/UniqueBonuses.lua` | `b6293dad86fb9ff0311256d86ecaf9169bf722b03eee3fad6eafc8e2200ffbd9` |
| `game/Assets/DLC/UI_bc1/GameSetup/PopulateUniques.lua` | `2fd31481d1612302bace5043e65d7a07a17e1ca46b0bcd07de2e39b59f650603` |

## Static tools, areas and memory gate

- Ghidra **11.0.3 PUBLIC**, Microsoft OpenJDK **17.0.19+10 LTS**, Python
  **3.13.2**, pefile **2024.8.26**, LLVM **19.1.7**, Python SQLite **3.45.3**.
  Existing Ghidra/tools installations were used read-only. The C2 UI project
  and C2c localization project were copied into this worktree's own ignored
  family areas before analysis. PE reads/disassembly were static file reads.
- **11 headless starts**, every one gated on free system commit ≥6144 MiB.
  Observed range **8457.50–9552.41 MiB**. **Zero waits; zero processes killed.**
  Every run used `-Xmx3G`, targeted `-noanalysis` processing and two CPUs.
  All selected jobs completed; exact gate timestamps/values are in the
  requested pipeline status. Other helpers stayed below the 1 GiB threshold.
- **No downloads.** No game/engine/own-client/launcher execution, original
  DLL loading, CEG handling, patching or live-process memory reading. No
  installed game/mod/save/fixture/pin/reference/vp-src/main/other-worktree
  mutation. The only outside-worktree write is the explicitly requested
  C2d pipeline status. Analysis artifacts remain local and ignored.

Area IDs group related observations by purpose, not by address or exported
source. They are bounded coverage, not a claim to have analyzed every UI or
library path. EXE below means the installed DX11 executable; localization
means its CvLocalization companion library, not the gamecore DLL.

| Area | Purpose / ownership |
|---|---|
| UI-C2D-AUDIO-LOOKUP | Global name-to-knob query, ASCII name normalization and unavailable lookup; EXE |
| UI-C2D-AUDIO-MODEL | MASTER/tree registration, preorder IDs and own gain getter; EXE plus AudioParams DATA |
| UI-C2D-AUDIO-PERSISTENCE | Four User Settings bindings, defaults, percent clamp/normalization; EXE |
| UI-C2D-AUDIO-SET-SAVE | Setter submission and explicit volume-save conversion; EXE, no playback claim |
| UI-C2D-ENV-NATIVE-GLOBALS | Bootstrap registration before gamecore gate and cold InStrategicView result; EXE |
| UI-C2D-ENV-PATH-EXTENSION | Last-dot scan and UsesExtension comparison; EXE |
| UI-C2D-ENV-PATH-NAME | Filename/directory/basename extraction and extension removal; EXE |
| UI-C2D-ENV-PATH-NORMALIZE | Separator conversion and empty-result boundary; EXE |
| UI-C2D-ENV-PATH-REGISTRATION | Path namespace and complete eleven-member registration; EXE |
| UI-C2D-ENV-PATH-SEPARATORS | Five separator-character queries; EXE |
| UI-C2D-INSTANCE-INDEX-CALL | Lua signature and successful root result; EXE |
| UI-C2D-INSTANCE-INDEX-ORDER | Valid direct-child insertion positions/order; EXE |
| UI-C2D-INSTANCE-INDEX-OWNERSHIP | Receiving registry, parent attachment, table population and initialization; EXE |
| UI-C2D-LOAD-UI-CAPTURE | UI function registration and selected city/current-deal wrappers; EXE exports, gameplay calls outside cold scope |
| UI-C2D-LOCALE-CASE | Lua ToLower/ToUpper wrappers and Unicode locale case path; EXE/localization |
| UI-C2D-LOCALE-COLLATION | Compare wrapper, active language collator creation and ICU route; EXE/localization plus installed DATA |
| UI-C2D-LOCALE-LANGUAGES | Initialized language registry enumeration and current Type/DisplayName; EXE/localization |
| UI-C2D-LOCALE-PERCENT | Numeric argument and locale percent formatter; EXE/localization plus pattern DATA |
| UI-C2D-LOCALE-SPOKEN | Spoken table queries and selected AudioLanguage result arity; EXE |
| UI-C2D-LOCALE-WHITESPACE | Nil/empty checks and installed valid-Unicode whitespace predicate; EXE |
| UI-C2D-TOOLTIP-BOOTSTRAP | Native support-context load and basic-control registration; EXE |
| UI-C2D-TOOLTIP-CALLBACK | Retained Lua callback replacement; EXE |
| UI-C2D-TOOLTIP-LOCALIZE | Localized argument formatting into stored tooltip text; EXE/localization |
| UI-C2D-TOOLTIP-REFRESH | Current-target notification versus cold setter behavior; EXE, display remains UNKNOWN |
| UI-C2D-TOOLTIP-STRING | Set/get/clear string and per-control eligibility; EXE |
| UI-C2D-TOOLTIP-TABLE | Registered type lookup and caller-table population; EXE |
| UI-C2D-TOOLTIP-TYPE | Type selection/clear without type allocation; EXE |
| UI-C2D-TOOLTIP-XML-TYPE | Type declaration, eager subtree creation, owner/parent and hidden state; EXE |

No gamecore DLL area was newly analyzed. The retained C2-GAME-menu contracts
identify scratch-deal Lua bridging and non-Lua map preview as DLL/state
boundaries; they are not implemented or invoked here. Merely exposing an EXE
function value for EUI capture does not instantiate Game/Players/Teams.

## Rule, vector and review accounting

Counts below are **new C2d rules only**, with each rule counted once under
its labelled class. UNKNOWN is an open proposal, not a resolution. Older
rules are appended to, not rewritten. Final citation checking also verified
the lowercase AudioParams `SoundType.name` field, all new explicit source
line bounds and the explicit declaring-context ID in the new tooltip fixtures.

| Family | CORPUS | DATA | BINARY | UNKNOWN | New vectors | Total family vectors |
|---|---:|---:|---:|---:|---:|---:|
| C2-AUDIO-menu | 2 | 2 | 4 | 1 | 9 | 9 |
| C2-ENV | 1 | 0 | 6 | 1 | 20 | 27 |
| C2-GAMECORE-exposure | 1 | 0 | 0 | 0 | 0 | 12 |
| C2-INSTANCE | 1 | 0 | 3 | 1 | 12 | 24 |
| C2-LOAD | 3 | 0 | 1 | 1 | 2 | 30 |
| C2-LOCALE | 1 | 3 | 6 | 1 | 32 | 50 |
| C2-TOOLTIP | 1 | 1 | 8 | 1 | 16 | 16 |
| **C2d total** | **10** | **6** | **28** | **6** | **91** | **481 across all 27 families** |

LOCALE adds 17 collation/case computational cases, five percentages, four
language-list/current-record cases and six whitespace cases. TOOLTIP adds
16 and INSTANCE index adds 12 computational cases. AUDIO adds nine and ENV
adds 20 provider/path cases, exceeding each required family minimum. LOAD
adds two exposure/partial-execution cases. None of these is reported as an
executed native or own-client behavioral PASS.

### GAMECORE-exposure review outcome

Expected values for all three reviewed vectors remain unchanged. C2d added
rule/evidence references in their vector records; their inputs also remain
unchanged. No expected-value changelog is needed because no expectation was
corrected. This recorded review is not a waiver of C3c's three FAIL outcomes.

| Vector suffix | Retained expected components (primary / background) | SHA256 of canonical expected object |
|---|---|---|
| `missing-civilization-color-fallback` | [1, 1, 1, 1] / [0, 0, 0, 1] | `8066b94f06bd09d3e06fda13d3a136764be57a32a8eb57175502b14e210527d7` |
| `rome-default-colors` | [0.941, 0.78, 0.0, 1.0] / [0.275, 0.0, 0.463, 1.0] | `ac020ffdbdf4cd9e67261a9f7b6019fba195077f7eea2bc031355f46d5988a01` |
| `minor-colors-swap` | [0.9, 0.9, 0.9, 1.0] / [0.0, 0.0, 0.0, 1.0] | `0c8b7ffd1d8166d074dfc5e04fbf9b221ff8b8ae2db597ba70d5b0497cbfc604` |

Canonical expected hashing uses UTF-8 JSON, sorted keys, no spaces and no
trailing newline. The fallback remains white/black; Rome remains its pinned
data colors; minor colors remain swapped. The native global's presence,
rather than its false call result, selects EUI's component-table branch.

## Validation and limits

- `python client/tools/contract_vectors.py --self-test`: PASS, 27 synthetic
  family sets, 30 rejection cases and rule-name parsing. The only validator
  change registers the two new families and TOOLTIP's computational minimum.
- `python client/tools/contract_vectors.py`: PASS, 27 families / 481 vectors;
  schema and references only. No own client, Lua UI runner, renderer, game or
  original DLL was executed.
- All 390 earlier vector inputs and expected objects are preserved. All
  pre-C2d contract text and the previous M1 handoff remain intact. New rules
  are appended; no original fixture, pin or reference payload changed.
- Corpus citation existence/line bounds, original source/diagnostic hashes,
  rule/area coverage, spec address/private-reference scan, allowed tracked
  paths, whitespace and the 1 MiB per-file limit were checked. No analysis
  artifact is staged. Local commits only; no push or merge.
- One final combined scope/Ponytail self-review checked the native provider
  versus data/state distinction, conditional reachability and unchanged
  expectations. This was self-review, not independent review. No new runtime
  dependency, implementation layer or generic exception-swallowing policy
  was introduced.

The six C2d UNKNOWN rows and earlier applicable Astra gates remain open in
[c2d-unresolved.md](c2d-unresolved.md). Static analysis and 481 valid vector
documents are not execution coverage, full ICU/gamecore compatibility, an
owner-profile observation or M1 visual acceptance. The pipeline status lists
the four local deliverable commits, exact memory gates and completion time.
