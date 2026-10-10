# C2c provenance — third M1 contract pass

ANALYST under mandate 14a and the owner's 10 October 2026 decision
“Выбираю свой клиент”. Worktree `civ5-c2c`, branch `codex/C2c`, based on
main at launch: `82ce36136a818a0bfd3c358b4c1d72dbcf3d9f1c`. The implementer
**C3c receives `client/spec` only**. No client implementation is delivered.

**No analysis artifact is referenced from the contracts or vectors.** Area
IDs below identify purpose, not addresses, offsets, layouts or private files.
There is no decompiled code, disassembly or transcribed native implementation
in this handoff. Rules are bounded observable behavior in prose/tables;
no native pseudocode is included. Static derivation is not runtime validation.

## Evidence order and input boundary

The requested plan sections (8v, 8u, 8r, 9b, 9a and mandate 21–36), HANDOFF,
C3b REPORT/evidence, existing contracts/vectors, ordered M1 contract,
C2/C2b unresolved/provenance and UI API/unknown catalogs guided the pass.
C3b's six regenerable diagnostics were read from its worktree without
regeneration or mutation. Open Lua/XML/VP source and My Games data were used
first; remaining native behavior was examined statically by family. Runtime
questions became explicit proposals in [c2c-unresolved.md](c2c-unresolved.md).

| Prefix | Read-only source |
|---|---|
| game: | `Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V` |
| game-ui: | `game:Assets/UI` |
| game-dlc: | `game:Assets/DLC` |
| user: | `C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5` |
| vp-src: | `C:\Dev\_Personal\_Mods\civ5\vp-src`, HEAD `dcb33a654cd9e8efb038a0733b4025e19cbcd8ba` |
| repo: | C2c launch base above, except these new deliverables |

CORPUS line numbers normalize CRCRLF/CRLF/CR to one newline before counting.
DATA cites file plus field/table; a configuration value is not an in-memory
observation. BINARY cites the named area only. UNKNOWN cites a concrete later
measurement. The 36 distinct executed/attempted Lua source identities in
C3b's chunk list were rechecked against the existing 399-candidate M1 manifest;
all match. XML diagnostics were mapped back through all 45 context source
records. No fixture, pin, source-selection manifest or reference bundle changed.

| Family | Resolved first from CORPUS/DATA | What needed native reading / remains limited |
|---|---|---|
| PREGAME-menu | Exact eager and callback call sites; open state model, reset/slot transitions, typed IDs versus names; owner INI and SQLite history schema/rows | EXE registration/bootstrap, load policy/order, getter arity/key accessors. The open VP model is not installed-DLL parity; actual cold profile and indirect events remain unmeasured. |
| OPTIONS-menu | Every Options getter used at load, current/cached consumers, raw tooltip/speed units, owner INI choices and silent-control consequences | Desktop versus mode maximum, getter types/arity, credential mask and capability boundary. No native mode list or live cache was inferred from INI. |
| GAMECORE-exposure | EUI's guarded member capture, DB fallback, inclusive slot loop and Lua-owned cache; open DLL registration ownership | EXE state gate and unconditional data/PreGame exposure. Cold menu absence is resolved statically; other entry routes and replacement-script effects remain separate. |
| DB | Actual immutable SQLite schema/rows and SQL consumers | Native query/binder/iterator behavior, userdata/table caches, row type/metatable behavior. Active FrontEnd database identity and unusual error/rebuild cases remain open. |
| EVENT | InstalledPanel is the Lua producer; MainMenu explicitly posts RestoreUI after load return | Synchronous LuaEvents, no replay, local subscriber order and separate system enqueue records. No frame/drain schedule or complete indirect producer order is claimed. |
| TEXT | 22 real named-key upper expressions, missing-key identity, EULA/ContentSwitch/Legal strings, ©/star metrics and icon/color data | Named versus positional formatting, absent-argument empty form, color reset/pop distinction, icon run and bounded UTF-8 wrapping. Mixed-font/complex Unicode cases remain open. |
| EDIT | Eight actual Obscure attributes with TwCenMT14/16 fonts; no interactive payload during silent eager assignment | Obscure propagation and per-decoded-character star in measurement/render geometry. Real user actions/IME/long strings remain separate. |

SQLite was inspected using `mode=ro&immutable=1`, without loading a game or
executing its DLL. Source hashes before/after the query/fixture-authoring
sets matched. The localization file has 147362 rows in total, of which 33629
are en_US. It must not be described as 147362 English strings.

The exact persisted map value, shared by config.ini LastMapScript and
AdvancedSettings.MapType, is
`C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS\Gedemon's YnAEMP v25\EuroGiant.Civ5Map`.
It exists, SHA256 `cef5c38ba72832794fc33b38c45a10e9d6cedbd336e81066f49eb0a0f5c6a033`.
This is a data-file identity, not evidence that this map was selected or
loaded in the menu. No map/save/engine execution was performed.

Three installed `FontIcons.ggxml` candidates were also read: base UI,
Expansion2 UI and Shared UI/Art. All describe ICON_GOLD's glyph 3 with advance
22, size 22×22, originy 22, a 256×256 metric texture and FontIcons.dds. They
have different file hashes and remain source-selection candidates, not a new
pin. These data resolve lookup inputs; mixed-font baseline/render acceptance
is still a later observation. No font/image payload is distributed.

## Static tools, areas and memory gate

- Ghidra **11.0.3 PUBLIC**, reused from the read-only C2 tools installation.
  The existing UI project was copied into this worktree's ignored analysis
  area. Native database/localization library projects and all new outputs
  remained in the corresponding local family areas. No original project was
  edited. Earlier C2/C2b helpers/observations were read or copied as local
  analysis inputs; contracts depend only on the resulting named rules.
- Microsoft OpenJDK **17.0.19+10 LTS**, Python **3.13.2**, pefile **2024.8.26**,
  LLVM **19.1.7**, Python SQLite **3.45.3**. PE files were read as data;
  target code was never loaded for execution or obtained from live memory.
- **19 headless starts**, each preceded by the required free-system-commit
  check. All passed ≥6144 MiB; range **13054.32–13664.57 MiB**. **Zero waits,
  zero processes killed.** Java heap was capped at **3G**; headless used
  targeted `-noanalysis` processing and two CPUs. Exact gates are preserved
  in the requested pipeline status. Other helpers were bounded below 1 GiB.
- **No downloads.** No game, engine, own client, launcher, C++ build or native
  DLL execution. No patching, CEG handling or live-process memory reads.
  No environment-secret file was read. The only outside-worktree write is
  the explicitly requested C2c pipeline status.

The area table counts named behavioral areas, not functions, native coverage
or runtime PASSes. The selected registration wrappers included 192 PreGame/
Options source-referenced bindings; callback-only bodies were used to mark
the phase boundary, not to claim their complete behavior. Provisional or
misidentified candidates were checked/discarded; decompiler variable/type
guesses were not accepted as an ABI specification.

| Area ID(s) | Purpose |
|---|---|
| UI-PREGAME-REGISTRATION; UI-PREGAME-BINDINGS; UI-PREGAME-STRING-BINDINGS | EXE namespace and forwarding boundary, typed getter/setter arity, raw naming keys versus localized defaults |
| UI-PREGAME-BOOTSTRAP; UI-PREGAME-LOAD | Initial ordinary FrontEnd load before context creation, explicit Lua reload, direct event boundary |
| UI-PREGAME-LOAD-INI; UI-PREGAME-LOAD-ADVANCED | Last-settings defaults/validation/order and five-table SQLite history overlay |
| UI-OPTIONS-MAX-RESOLUTION; UI-OPTIONS-GETTERS | Primary desktop metrics, scalar/window tuple arity and cached getter types |
| UI-OPTIONS-SMTP-MASK; UI-OPTIONS-CAPABILITIES; UI-OPTIONS-CACHE-RESOLUTION | Credential placeholder, initialized capability inputs, committed-to-cached resolution synchronization |
| UI-EXPOSURE-CONTEXT-GATE; UI-EXPOSURE-FRONTEND-STATE | Conditional gamecore-environment merge and identity of the ordinary FrontEnd state |
| UI-EXPOSURE-DATABASE; UI-EXPOSURE-PREGAME | Unconditional menu data namespaces versus EXE-to-DLL pre-game bridge |
| UI-DB-QUERY; UI-DB-BIND; UI-DB-ITERATOR; UI-DB-CREATEQUERY | SQL binding types, one-row/nil arity, retained statements and reusable binders |
| UI-DB-ROW-TYPES; UI-DB-ROW-METATABLE | Declared boolean conversion, NULL fields, unknown-column diagnostics and row-only assignment |
| UI-DB-GAMEINFO-TABLE; UI-DB-GAMEINFO-INDEX; UI-DB-GAMEINFO-CALL | Lazy userdata proxies, ID/Type lookup, string/table WHERE filters |
| UI-DB-GAMEINFO-ITERATOR; UI-DB-GAMEINFO-LENGTH; UI-DB-DEFINES | Shared row cache during iteration, row counts and lazy Defines values |
| UI-LUAEVENT-REGISTRY; UI-LUAEVENT-CALL; UI-LUAEVENT-SUBSCRIPTIONS; UI-LUAEVENT-METHODS | Named context lists, synchronous calls, argument forwarding, append/count and method surface |
| UI-SYSTEMEVENT-ENQUEUE | Distinct queue records without enqueue-time duplicate coalescing |
| UI-LOCALE-PARAMETER-PARSE; UI-LOCALE-KEY-EVALUATE; UI-LOCALE-UPPER | Named-key expressions versus indexed arguments, missing-key literal path and case transform |
| UI-LOCALE-MISSING-ARGUMENT; UI-LOCALE-FORM-OUTPUT | Failure propagation to an empty UTF-8 form returned through the existing Lua wrapper |
| UI-TEXT-INLINE-COLOR; UI-TEXT-INLINE-ICON | Colors table/literal palette, ENDCOLOR versus /COLOR, named icon/font/glyph lookup |
| UI-TEXT-UTF8-LEGAL-WRAP; UI-TEXT-WORD-BOUNDARY | Valid UTF-8 glyph progression and the bounded LegalScreen © plus ASCII-space wrapping path; latter area extends the prior C2b finding |
| UI-EDIT-OBSCURE-XML; UI-EDIT-OBSCURE-GLYPH | Edit flag propagation, per-code-point mask in measurement and render geometry |
| UI-EDIT-EDITBOX-TEXT | Earlier C2b raw-text/getter/silent-setter finding retained for the new mask cases |

## Gamecore versus EXE boundary

| Surface | Owner of binding/behavior | Cold ordinary FrontEnd |
|---|---|---|
| Game, Map, Players, Teams | DLL script libraries; x64 host at M3 | Not merged into these contexts; globals nil. No game-map method needs a success stub. |
| PreGame | EXE Lua binding and persisted-settings policy; DLL ICvPreGame state | Available before game creation; M1 adapter follows the declared bounded model, M3 supplies the actual state interface. |
| DB, GameInfo, GameDefines | EXE bindings using CvGameDatabase | Available without game; row contents/constants depend on the selected data view. |
| EUI, EUI.GameInfoCache, cached color/yield tables | Unchanged Lua library | Constructed by Lua using the above primitives; not native placeholder providers. |

The CORPUS state model is from the identified open VP checkout. The installed
selected gamecore was not run or audited for full binary parity in this task.
The cached Debug database's 43-major/64-total-player constants are DATA from
that snapshot; they are not silently promoted to unmodded native-menu facts.

## New rule/vector accounting

Counts are **new C2c rule groups only**, using each group's primary class.
There are **84 groups: 26 CORPUS, 9 DATA, 35 BINARY, 14 UNKNOWN**. The 70
resolved groups are bounded specifications, not execution PASSes. Existing
rules and vectors remain intact.

| Family | CORPUS | DATA | BINARY | UNKNOWN | New vectors | Family total |
|---|---:|---:|---:|---:|---:|---:|
| C2-PREGAME-menu | 7 | 2 | 7 | 3 | 18 | 18 |
| C2-OPTIONS-menu | 4 | 2 | 5 | 3 | 12 | 12 |
| C2-GAMECORE-exposure | 7 | 1 | 3 | 2 | 12 | 12 |
| C2-DB | 2 | 1 | 9 | 2 | 16 | 16 |
| C2-EVENT addendum | 2 | 0 | 4 | 2 | 7 | 14 |
| C2-TEXT addendum | 2 | 2 | 5 | 1 | 28 | 66 |
| C2-EDIT addendum | 2 | 1 | 2 | 1 | 6 | 23 |
| **Total new** | **26** | **9** | **35** | **14** | **99** | — |

The complete suite is now **390 vectors / 25 families** (291 / 21 previously).
The existing schema remains version 1. Validator changes only register the
four families, require ten cases for the new computational families, and
recognize the exposure rule suffix with its rejection test. There is no new
dependency or runtime/client change.

## C3b diagnostic reconciliation

The immutable input has **202 records under 12 nonempty API labels**. These
are observations of C3b's own client with declared inputs, not native traces.
No diagnostic is erased from the input or treated as a runtime PASS by C2c.

| Label | Records | C2c disposition |
|---|---:|---|
| Locale/XML.String | 24 | 22 named-key upper expressions, one LegalScreen © wrap and one EULA markup case; see source ledger below and TEXT addendum. Complex rich-text acceptance remains qualified. |
| EditBox.Obscure | 8 | Two Options and six SetCivNames masks; EDIT-18–23. |
| OptionsManager.GetMaxResolution | 1 | Two desktop numbers; other eager getter/capability/profile inputs enumerated. |
| PreGame.GetCivilization | 3 | Member-lookup failures in the three SetCivNames contexts; state must predate eager construction. |
| PreGame.LoadPreGameSettings | 1 | Shown-handler frontier; loader returns zero, then unchanged Lua posts RestoreUI. |
| Map.GetPlot | 20 | Repeated guarded EUI member lookups under C3b's truthy gameplay exposure; not plot calls. Cold native menu gate excludes the gameplay namespace. |
| LuaEvents.ModBrowserSetDeleteButtonState.__call | 1 | Explicit Lua producer through synchronous native bus; no replay or synthetic check event. |
| Locale.Lookup | 1 | Actual missing key TXT_KEY_570F793EFC33417FAE187CECCCDD5F85_DESCRIPTION; literal-key fallback. |
| Control.SetText | 1 | ContentSwitch's color-marked Tip title; token parsing/palette semantics. |
| Lua.callback | 2 | MainMenu load stop and ContentSwitch initialization failure; downstream effects must be regenerated after providers/text work. |
| Lua.execute | 83 | Cascaded failed chunks, not 83 independent native APIs. Retain the per-context/source trace on rerun. |
| include | 57 | Cascaded failed includes; no source-order or success conclusion follows from this count alone. |

The recorded execution totals are 45 eager contexts: 19 completed/26 failed;
70 includes: 13 completed/57 failed; 115 total chunks: 32 completed/83 failed.
C3b reported all 291 old vectors passing and a visible frame. C2c neither
reran nor upgraded those execution claims. Its own verification is schema,
cross-reference, source/hash and clean-room-boundary verification only.

## Verification and deliverable commits

- `python client/tools/contract_vectors.py --self-test`: PASS, 25 synthetic
  family sets and 29 rejection cases, including computational minimums,
  UNKNOWN rejection and rule-suffix parsing.
- `python client/tools/contract_vectors.py`: PASS, 25 families, 390 vectors;
  schema/references only, **UI behavior NOT RUN**.
- Earlier contract text is preserved as a prefix for EVENT/TEXT/EDIT; earlier
  vectors are unchanged objects and all other vector files are untouched.
  New files satisfy the 1 MiB limit; public material contains no native
  address/disassembly/private artifact references. `git diff --check` passes.
- The ordered C3c handoff explicitly separates RestoreUI completion, all
  eager contexts, vector execution and native/reference acceptance.

| Local commit | Deliverable |
|---|---|
| `eb3103e` | New provider/DB contracts and appended EVENT/TEXT/EDIT rules; contract index |
| `fa8d72d` | 99 new vectors, four-family validator extension/self-tests and vector conventions |
| `eedd9dc` | Current C3b checkpoint and ordered C3c handoff through RestoreUI |
| This provenance/unresolved commit | Source/area ledger, residual measurement proposals and analyst limits; exact hash recorded in the external status |

All commits are local to codex/C2c; no push, merge or rebase onto a later main
was performed. Other worktrees were read-only inputs. The requested external
status distinguishes DONE analyst delivery from NOT VERIFIED runtime/M1.

## Input identities (SHA256)

These are original-byte hashes, not hashes of normalized text. Database files
are external read-only DATA inputs and are not added to Git.

| Source | Bytes | SHA256 |
|---|---:|---|
| `game:CivilizationV_DX11.exe` | 16982584 | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| `game:CvGameDatabaseWin32Final Release.dll` | 579584 | `f95637398ce10012c785b0dc952686db82613f702a8511bbc7ac822896949563` |
| `game:CvLocalizationWin32Final Release.dll` | 822784 | `9b783bc3828f3e56b9a117cd59fb4e8957b485da24569deb01a988db4c50eac4` |
| `user:config.ini` | 8476 | `22de2b1e0f3f4693eb68907b2b38dcd3d04ea9db821b5239578eda10a80ecb4d` |
| `user:UserSettings.ini` | 1582 | `251e8ba822d061f2e3f8b97d3a4ef47ec784d859b73f45c10e4b3082cf2cb40f` |
| `user:GraphicsSettingsDX11.ini` | 3845 | `fa4b10732dc318152b15c43f8a47362897d04b22a96147d4cc836c41dd53d7f9` |
| `user:cache/Civ5CoreDatabase.db` | 2304000 | `8ccd10bbd095806692079e00c4ef60f67b4afe30ce3abdbba53f5ed9c3620117` |
| `user:cache/Civ5DebugDatabase.db` | 7582720 | `d8a50c5a386b3c650791d15fb336af2aaa657e704ec8ca3076d54df77dea49bd` |
| `user:cache/Civ5UserHistoryDatabase.db` | 12288 | `d9391c435f128cd8f8906822ebfa71ae4653614c14cee0e809fd837639c03f8f` |
| `user:cache/Localization-Merged.db` | 53531648 | `cda6013aa7f1441870360819a90ae8cf9c2434c4f870fe3d6e447e78b5702b01` |
| `vp-src:CvGameCoreDLL_Expansion2/CvPreGame.cpp` | 104020 | `995f94ec9f7c374563515443f526917af5194a4f7a88b6fc2962ac63f65a8d33` |
| `vp-src:CvGameCoreDLL_Expansion2/CvDllPreGame.cpp` | 42209 | `4ef7164c565276f818518b85412fddd997f53b4a03ed23d074df1e841fe55311` |
| `vp-src:CvGameCoreDLL_Expansion2/CvDllPreGame.h` | 12155 | `6962eceeec4cdd09b25f89d40573a82a8dcb16eb77c2b9a424934eb88ca01f41` |
| `vp-src:CvGameCoreDLLUtil/include/CvDllInterfaces.h` | 90250 | `a105eac271c461f0093e2755b58a9091280d4b67703ce88bbdc5311028672afd` |
| `vp-src:CvGameCoreDLLUtil/include/CvEnums.h` | 108480 | `3dbc2fd222fd7f3f8435058305774ab0eef23cfc1deb617f231f9f24bc1cf239` |
| `vp-src:CvGameCoreDLL_Expansion2/Lua/CvLuaSupport.cpp` | 15867 | `a5f07adf4937f0638090d765b61982eafc587bcb366558d2e9b2c2bb6079258f` |
| `vp-src:CvGameCoreDLL_Expansion2/Lua/CvLuaMap.cpp` | 14244 | `5aff81f45a4d1cdac2046f3b5f9580c8fcb6b76fee98de97e330cec9baa3d7f8` |
| `vp-src:CvGameCoreDLL_Expansion2/Lua/CvLuaGameInfo.cpp` | 4103 | `c2e06b37a3a42d505488c95657f4746d5505c23625cfc4eadf24f8c3a70cd698` |
| `vp-src:CvGameCoreDLL_Expansion2/CvDllScriptSystemUtility.cpp` | 11379 | `bd8340f0923393f8967ef33e28c62eab1a3b1a68c9c3feb27132fbcdeae5e003` |

C3b diagnostic inputs from its read-only `client/out` directory:

| File | Bytes | SHA256 |
|---|---:|---|
| `m1-providers.json` | 122158 | `79d4390f908034e83e3eef260f0e9fcd798af48615bd0f4394e4ff6d866bec6f` |
| `m1-missing.json` | 50894 | `ba86129d046e9c29e58fc2767eb846acbc72595c199924c3eb1bf88d26297aeb` |
| `m1-tree.json` | 1292510 | `e9447336ce850804f63d944247e3b1aeab55427011121a8e6bb3986264865979` |
| `m1-lua.json` | 29336 | `a2a1923fef7268be82b26e25e9f78aa691252558cbfd6c679d5ccebeccb64d03` |
| `m1-mounts.json` | 697915 | `89527bdef0ad098fea69152411fc7219528a33790dd930c1fbb1c1417ce6be99` |
| `m1-comparison.json` | 24083 | `1fe7a95e2b96dbaf132e0fbf128208adc027f08594e073272247a31b68767591` |

Additional icon-font DATA candidates:

| Source | SHA256 |
|---|---|
| `game:Assets/UI/Fonts/Font Icons/FontIcons.ggxml` | `9bbd8ec193e1c126a0dbce62792450df6497aeac11135bb02a9d603628311bcf` |
| `game:Assets/DLC/Expansion2/UI/Fonts/Font Icons/FontIcons.ggxml` | `a887e2ffbf90acafb7d7d70634843d57e3ac911ea0965005b75cf6b5dd87924e` |
| `game:Assets/DLC/Shared/UI/Art/Fonts/Font Icons/FontIcons.ggxml` | `82dcb191b8acc76305912eb4239fabdf6f81cc35ef0355a0efb3a13ac491567c` |

## The 22 upper-expression diagnostics

CORPUS sites below are grouped only when the same source attribute appears
in multiple eager context instances. Their multiplicities total 22. Every
selector is a real named text key; these are not absent `{1_Name}` arguments.

| Source and normalized line | String expression | Eager occurrences |
|---|---|---:|
| `game/Assets/DLC/Expansion/UI/FrontEnd/SinglePlayer.xml:29` | `{TXT_KEY_MODDING_SINGLE_PLAYER:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/SinglePlayer.xml:59` | `{TXT_KEY_LOAD_GAME:upper}` | 1 |
| `game/Assets/UI/FrontEnd/LoadMenu.xml:63` | `{TXT_KEY_LOAD_GAME:upper}` | 2 |
| `game/Assets/UI/FrontEnd/LoadMenu.xml:70` | `{TXT_KEY_NO_SAVED_GAMES:upper}` | 2 |
| `game/Assets/UI/FrontEnd/LoadTutorial.xml:37` | `{TXT_KEY_TUTORIAL_TITLE_BAR:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Multiplayer/MultiplayerSelect.xml:21` | `{TXT_KEY_MULTIPLAYER_SELECT_MULTIPLAYER_TYPE:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Multiplayer/MultiplayerSelect.xml:23` | `{TXT_KEY_MULTIPLAYER_STANDARD_GAME:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Multiplayer/MultiplayerSelect.xml:35` | `{TXT_KEY_MULTIPLAYER_INTERNET_GAME:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Multiplayer/MultiplayerSelect.xml:48` | `{TXT_KEY_MULTIPLAYER_LAN_GAME:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Multiplayer/MultiplayerSelect.xml:62` | `{TXT_KEY_MULTIPLAYER_HOTSEAT_GAME:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Multiplayer/MultiplayerSelect.xml:76` | `{TXT_KEY_MULTIPLAYER_PITBOSS_GAME:upper}` | 1 |
| `game/Assets/UI/FrontEnd/Modding/ModsBrowser.xml:10` | `{TXT_KEY_MODDING_BROWSER_TITLE:upper}` | 1 |
| `game/Assets/UI/FrontEnd/Modding/InstalledPanel.xml:72` | `{TXT_KEY_MODDING_NOMODSINSTALLED:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Modding/ModsMenu.xml:22` | `{TXT_KEY_MODS:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Modding/ModsSinglePlayer.xml:23` | `{TXT_KEY_MODDING_SINGLE_PLAYER:upper}` | 1 |
| `game/Assets/UI/FrontEnd/Modding/CustomMod.xml:38` | `{TXT_KEY_MODDING_CUSTOMGAME:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Modding/ModsMultiplayer.xml:24` | `{TXT_KEY_MODS_SELECT_MULTIPLAYER_TYPE:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Modding/ModsMultiplayer.xml:27` | `{TXT_KEY_MULTIPLAYER_INTERNET_GAME:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Modding/ModsMultiplayer.xml:40` | `{TXT_KEY_MULTIPLAYER_LAN_GAME:upper}` | 1 |
| `game/Assets/DLC/Expansion/UI/FrontEnd/Modding/ModsMultiplayer.xml:54` | `{TXT_KEY_MULTIPLAYER_HOTSEAT_GAME:upper}` | 1 |

The other two Locale/XML.String records are LegalScreen.xml:23,
TXT_KEY_LEGAL_BODY (©), and Expansion/UI/FrontEnd/Modding/EULA.xml:21,
TXT_KEY_MODDING_EULA_BODY (named color/newline markup). Both text values were
read from the same en_US localization snapshot; their full licensed prose
is not copied into this handoff.
