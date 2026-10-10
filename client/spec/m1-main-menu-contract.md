# M1 — owner's unchanged main menu

ANALYST handoff under mandate 14a, C2 + C2b + C2c, 10 October 2026. C3c receives `client/spec`
only. The objective is the owner's real menu, real XML/Lua and real assets,
rendered at the owner's scale. No recreated logo, substitute font, host-widget
menu or edited game script satisfies this acceptance contract.

**Current state: C3b reached a visible menu; C2c contracts delivered; not M1 PASS.**
C3b records 45 eager contexts (19 completed, 26 failed), 70 includes (13
completed, 57 failed), and 115 total chunks (32 completed, 83 failed), with
202 diagnostics. Its unchanged MainMenu shown handler stops at
PreGame.LoadPreGameSettings before posting RestoreUI. The visible frame is
an own-client result with declared inputs. C2c did not run any client or
engine and makes no new execution or reference-PASS claim.

The C3b report/evidence and regenerated-input identities are reconciled in
[c2c-provenance.md](c2c-provenance.md). The ordered C3c extension below resolves
the bounded provider frontier; [c2c-unresolved.md](c2c-unresolved.md) identifies
required profile captures and remaining behavior. Earlier C2/C2b source,
activation/reload and pixel-comparison gates remain in force.

## Profile and source-selection gate

| Input | Required M1 profile | Evidence |
|---|---|---|
| Physical client viewport | P2: 3834x2120 measured client pixels; windowed. Default/vector profile remains 3840x2160 | Decision 41; A4b measured client; DATA: `user:GraphicsSettingsDX11.ini`, FullScreen=0, WindowResX=3840, WindowResY=2160 |
| Launcher scale / smoothing | 2 / 1; P2 logical screen 1917x1060; default 1920x1080 | Decision 41; C2-SCALE-02; DATA: `game:civ5_uiscale.ini`; CORPUS: `repo:uiscale/civ5_uiscale.pyw:523-549` |
| Text language | en_US / English | DATA: `user:config.ini`, Language and SteamLanguage; cached Localization-Merged.db |
| Input state | Mouse, no hover over a menu control, no pressed button, no tooltip | Acceptance fixture; touch-enabled branch must be recorded separately |
| Menu state | Ordinary main menu; no invitation, popup, overlay, dedicated-server entry or transient content-switch screen | Acceptance fixture; log actual provider results before comparison |
| Own-client network provider | No Steam user/utilities interface, no lobby/launch/reconnect cache; initialized ordinary network mode | BINARY: C2-NET-menu-01–06; do not equate absent-interface nil with an online session |
| Date | Capture timestamp and UTC date; the 2013 promotions are expired at the C2 date | CORPUS: `game-ui:FrontEnd/MainMenu.lua:165-250` |
| Fonts | Existing UI_4K/Fonts pages matching x2, original ggxml metrics; TwCenMT22 Shadow and TwCenMT16 version text | DATA: C1 active-font hashes and C2 texture metrics |

**P2 (owner decision 41, A4b measurement):** physical client 3834x2120 at Windows DPI 144 (150%), launcher scale 2 / smoothing 1, logical 1917x1060, en_US, displayed version 1.0.3.279. The configured outer window is 3840x2160. C2-SCALE-02 uses `ceil(W/S), ceil(H/S)` for odd dimensions and projects at exactly S; P2 divides evenly. P2 supersedes only the comparison viewport gate, not any source, provider, geometry, stability or pixel tolerance. The default build/vector profile remains 3840x2160.

The installed source candidates below are not interchangeable. Before M1
comparison, a later Astra/owner session must record the selected full path and
SHA256 for each XML/Lua companion and stylesheet, plus active package/skin
order. This is MEASURE-LOAD; preserve results as a new, separately authorized
reference capture, without modifying existing fixtures/pins/reference bundles.

| Role | Candidate source | Selection qualification |
|---|---|---|
| FrontEnd XML | `game/Assets/UI/FrontEnd/FrontEnd.xml` | Unique matching menu XML in the scoped data |
| FrontEnd Lua | `game/Assets/DLC/UI_bc1/FrontEnd/FrontEnd.lua` or `game/Assets/DLC/VPUI/FrontEnd/FrontEnd.lua` | These two have identical SHA256 `55c1d8a4af968383b3bf6323e6c42805e0ccba91911764f4818b826eca99432f`; an eligible overriding DLC hit precedes Assets, but their equal-priority registration tie and actual eligibility require the source gate |
| MainMenu XML | `game/Assets/DLC/Expansion/UI/FrontEnd/MainMenu.xml` | C1-ranked candidate; no Expansion2 MainMenu XML in this inventory |
| MainMenu Lua | `game/Assets/UI/FrontEnd/MainMenu.lua` | Candidate paired independently from XML |
| MainMenu include | `game/Assets/UI/FrontEnd/Multiplayer/GameSetup/MPGameDefaults.lua` | Synchronous include at MainMenu.lua line 4; actual IncludeFileList ordering must be logged |
| Styles/colors | base Styles.xml and ColorAtlas.xml; Expansion1 Styles_Expansion1.xml; Expansion2 stylesheet/color candidates | Expansion1 contributes Grid9Detail162; effective style registration order must be recorded |
| Options child | `game/Assets/DLC/UI_4K/Fonts/OptionsMenu.xml` and `.lua` | Candidate contains the owner's launcher slider extension; its hidden initialization is relevant even though its interior is not a reference screen |

Full source/asset hashes are in [m1-main-menu-assets.json](m1-main-menu-assets.json).
The inherited C1 rank is explicitly named `candidate_rank_not_native_precedence`.
Do not choose a package merely because that field is larger. Mounted UI lookup
uses a lowercased basename, so a directory-qualified request is not itself a
physical-source pin (BINARY UI-LOAD-VFS-NAME).

C2b now supplies the conditional native precedence in C2-LOAD-12–19:
eligible UI-skin mounts order by package priority and submount, searched in
reverse; later registration wins equal ranks; the append-last active mod
import path overrides earlier mounts. Import selection requires Activated
and ImportIntoVFS, not Enabled alone. Include enumeration retains reverse
mount traversal and each mount's index order, without a global filename sort
or cross-mount deduplication. This resolves the rule, but does not identify
every actual owner-session mount/flag/hash-chain order. The 37 C3 failed
includes are not evidence that 37 source winners were wrong.

## Provider prerequisites before any eager Lua

The following state must exist before loading FrontEnd. Values marked UNKNOWN
are provider inputs to obtain/measure, not invitations to choose convenient
defaults. Return arity is part of the contract even where Lua assignment
collapses zero results and one nil. Full rules are linked below.

| Prerequisite | Ordinary M1 observation / initialization obligation | Contract |
|---|---|---|
| Version resource | GetVersionInfo returns one string `1.0.3.279 (403694)` for the examined resource; Lua displays its `1.0.3.279` prefix. Cache the initialized provider value. | [C2-GAME-menu](contracts/C2-GAME-menu.md), 02–03 |
| Invitation, network and Steam | Invitation=false, launching=false, dedicated=false; absent Steam-user query returns zero values (nil in assignment). Overlay-position call validates `bottom_left` and returns zero values without a backend call. Internet buttons in both selection contexts are disabled; MainMenu Multiplayer/LAN/hotseat are not disabled by this check. | [C2-NET-menu](contracts/C2-NET-menu.md); C2-GAME-menu-04 |
| Graphics and cursor | DX11 desktop IsDX9=false and touch=false; cursor state initially 0 and supports 0→1→0. Mode count/tuples and medium-leader capability must come from a coherent backend/profile; the owner's precise values are UNKNOWN. | C2-GAME-menu-05–08/13 |
| Persistent user data | Options opens scale and EUI stores; tutorial opens its versioned store. Existing SQLite values retain their types: Scale=number 2, absent Wanted/tutorial-completion keys=nil. Bound store methods use dot calls. Provide an isolated own-client persistence backend; no analyst permission to write My Games is implied. | [C2-MOD-menu](contracts/C2-MOD-menu.md), 01–05/13–14 |
| Content and local mods | Package GUIDs come from descriptors. ContentType is COMMON=0, GAMEPLAY=1, UISKIN=2. Installed scenario query is an iterator; installed mods remain available without Steam. Supply package registry/active flags, local listings, idle-workshop state and map data coherently; eligible list/order, nonempty CanEnableMod statuses and activation reload order retain UNKNOWN portions. | C2-MOD-menu-06–21 |
| EUI environment | MapModData is a Lua table; absent UI_bc1 reads nil. In the cold ordinary FrontEnd, Game/Map/Players/Teams are absent, while PreGame/DB/GameInfo/GameDefines exist. EUI consequently skips gameplay member capture and uses its DB fallback. Its Lua builds EUI and GameInfoCache. Other application states and post-activation source injection require their own profile. | [C2-GAMECORE-exposure](contracts/C2-GAMECORE-exposure.md); [C2-ENV](contracts/C2-ENV.md), 07–10 |
| P1 composites and instances | Construct the CheckBox/EditBox/PullDown/Slider/ScrollPanel composites, local templates and output-table handles before Lua setters. *Data sections are structure, not generic controls. Programmatic check/slider setters do not invoke their registered handlers. | [C2-INSTANCE](contracts/C2-INSTANCE.md), [C2-EDIT](contracts/C2-EDIT.md), [C2-SCROLL](contracts/C2-SCROLL.md) |
| Text and data services | C2c specifies named-key upper expressions, absent positional-argument output, bounded color/icon tokens, LegalScreen copyright wrapping and Obscure stars. It supplies the PreGame state/load policy, Options getter types and immutable SQLite semantics. Runtime mode enumeration/cache state and the active FrontEnd database remain qualified inputs. | [C2-TEXT](contracts/C2-TEXT.md), 17–26; [C2-PREGAME-menu](contracts/C2-PREGAME-menu.md); [C2-OPTIONS-menu](contracts/C2-OPTIONS-menu.md); [C2-DB](contracts/C2-DB.md) |

An own-client backend may supply a declared test profile while its
owner-specific capture is pending. Such a run must retain its supplied values
and UNKNOWN differences; it cannot be labelled owner-profile conformance.

## Conditional context/XML/Lua sequence

Precondition: UI manager, active skin registries and localization are available;
the source gate selects the candidates above; the root FrontEnd is initialized
visible; the provider prerequisites above are ready. No additional native boot
sequence is invented here.

1. Resolve FrontEnd.xml; create its Controls and ordinary background controls.
   Register each child LuaContext in declaration order: LegalScreen, MainMenu,
   FrontEndPopup, ExitConfirm, ContentSwitch. All five are initially Hidden.
2. Initialize LegalScreen, including its paired Lua and its initialization
   show/hide callback. Hidden alone does not defer this work.
3. Initialize MainMenu's XML and descendants before its own Lua. The table
   below gives its direct child initialization order. Each eager subtree is
   visited depth first; deferred child handles exist but their XML/Lua is not
   initialized by this pass. Hidden OptionsMenu opens both option stores,
   builds entries and queries graphics/options/content state. LoadTutorial
   creates its five LoadButton instances before its hidden show/hide handler
   reads completion values. SinglePlayer's hidden notification still queries
   scenarios. MultiplayerSelect and ModsMultiplayer still query Steam;
   DedicatedServer still queries launch state. PremiumContentMenu's top-level
   RefreshDLC builds package rows. InstalledPanel's top-level RefreshMods calls
   local listings/download/install queries and batched CanEnableMod for a
   nonempty list. SelectMapType's top-level Refresh calls GetMapFiles and
   GetMapPreview for unfiltered records. Hiding these contexts does not skip
   any of this initialization.
4. Run MainMenu.lua. At line 4 execute MPGameDefaults in the same environment,
   then return to MainMenu.lua. Set VersionNumber to the prefix of the actual
   UI.GetVersionInfo string before its first space (lines 14–16). Install
   show/hide, button and event handlers; set Steam overlay notification
   position; evaluate the expired promotion buttons; evaluate the touch branch.
5. After MainMenu.lua returns, deliver MainMenu's initialization notification
   `(true,true)`. Its hidden path requests UnloadTexture on Civ5Logo.
6. Finish FrontEndPopup, ExitConfirm and ContentSwitch subtrees in that order,
   executing each paired Lua after its own children.
7. Run the selected FrontEnd.lua; after it returns, deliver FrontEnd's
   initialization notification `(false,true)`. In the EUI/VPUI candidate it
   checks the invitation, assigns CivilzationVAtlas.dds, sets cursor 0 and
   queues MainMenu at priority 0. The base LegalScreen queue is absent from
   these two Lua variants. If the base file wins, this sequence is different
   and the selection gate has failed for this candidate profile.
8. QueuePopup synchronously shows MainMenu, invoking its handler with `(false)`.
   It assigns CivilzationV_Logo.dds. On the cold path (`IsHotLoad=false`), it
   requests cursor 1, Modding.ActivateDLC, PreGame.LoadPreGameSettings, cursor 0,
   and posts SystemUpdateUI(6,"MainMenu") in that source order.
9. The system event is queued; when the UI driver later dispatches it, the
   MainMenu handler checks invitations and the dedicated-server branch.
   The relative position of this dispatch versus update/draw is UNKNOWN.
   ActivateDLC can replace UI contexts (the game's own comment at lines 34–35
   explicitly anticipates this). Capture every resulting reload; do not assume
   the first construction pass is the final displayed tree. Its requested
   active-mod set is empty (C2-MOD-menu-12). A no-change activation needs an
   already equivalent provider state, not an unconditional no-op.
10. After the resulting queue/activation work, record the first frame whose
    live MainMenu is shown and whose unchanged Lua completed. Its logo,
    version and menu buttons must come from the real controls/assets below.
    This is a C3b execution checkpoint, not evidence that the unresolved
    reference/source/reload/pixel gates have passed.

Evidence: CORPUS `game-ui:FrontEnd/FrontEnd.xml:9-14`,
`game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:193-206`,
`game-ui:FrontEnd/MainMenu.lua:4-41,49-124,165-309`,
`game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:6-26`; BINARY UI-LOAD-CONTEXT,
UI-LIFETIME-INIT, UI-LIFETIME-SHOWHIDE, UI-POPUP-QUEUE, UI-EVENT-SYSTEM-CALL.
The added eager-provider obligations are CORPUS at the sites cited in
C2-GAME-menu-09, C2-NET-menu-07 and C2-MOD-menu-01/08/15; their returned
values/types/effects use those families' individual provenance-labelled rules.

| MainMenu order | Declared FileName suffix | ID | Initial handling |
|---|---|---|---|
| 1 | OptionsMenu | OptionsMenu_FrontEnd | Hidden, eager |
| 2 | SinglePlayer | SinglePlayerScreen | Hidden, eager, recurse |
| 3 | Multiplayer/MultiplayerSelect | MultiplayerSelectScreen | Hidden, eager |
| 4 | Modding/EULA | ModsEULAScreen | Hidden, eager, recurse |
| 5 | OtherMenu | Other | Hidden, eager |
| 6 | Multiplayer/JoiningRoom | JoinScreen | Hidden, eager |
| 7 | Multiplayer/StagingRoom | StagingRoomScreen | Hidden, DeferLoad=1 |
| 8 | PremiumContentMenu | PremiumContentScreen | Hidden, eager |
| 9 | Multiplayer/DedicatedServer | DedicatedServerScreen | Hidden, eager |
| 10 | TouchControlsMenu | TouchControlsMenu | Hidden, DeferLoad=1 |

`startup_postorder_conditional` in the manifest enumerates **45 context
instances**, with unambiguous instance paths, XML candidates and paired Lua
candidates, in the conditional paired-Lua execution order. Repeated files at
different instance paths mean different contexts. An array of paired Lua
candidates means choose the resolved winner, not execute all candidates.
The `edges` include conservative include dependencies, not an additional
execution-order trace. An include executes at its source call site each time.

The EUI GameSetupScreen XML has duplicate Offset attributes at line 173. The
native parser accepts them and selects the first, as C2-DEFAULTS-08 specifies;
the manifest's strict-parser failure is an inventory limitation, not evidence
that the original client rejects the file. Its dependencies were also scanned
lexically without changing the file. Rootless/malformed cases beyond that
rule retain their unresolved loader status.

EUI_utilities does **not** load EUI_context on the declared M1 parent paths:
that branch requires parent ID InGame. It includes EUI_core_library when EUI
is absent instead (CORPUS `game-dlc:UI_bc1/Core/EUI_utilities.lua:7-15`). The
manifest marks this inactive context request explicitly. GameInfo/DB/Modding
and other external services called during eager initialization retain their
actual provider boundary; C2 does not authorize arbitrary no-op replacements.
CustomMod and InstalledPanel register update handlers during this eager
construction. Their hidden ancestors prevent update traversal in the steady
menu; registration itself is not execution (C2-TIME-02/06).

## Previous C3b implementation handoff (historical)

1. Prepare read-only install/data inputs and the own-client provider state.
   Implement C2-LOAD precedence with explicit eligible mounts, activation
   state and include order. Record every selected companion/hash and every
   assumption still awaiting MEASURE-C2B-LOAD. Preserve original asset bytes.
2. Establish the Lua environment and table ownership. Make missing UI_bc1 a
   nil field read and run the real EUI fallback includes. Preserve per-context
   environments, shared services and the Game/PreGame exposure boundary.
3. Implement GAME/NET/MOD menu providers with correct arity/types and effects,
   including the eager local mod/scenario/tutorial/map queries. Expose the
   version and invitation providers before MainMenu/FrontEnd Lua starts.
   Supply declared values for external profile inputs; report unresolved
   dependencies instead of returning empty arrays or false indiscriminately.
4. Implement local Instance/InstanceData factories and ownership, then
   CheckBox/EditBox/Slider/PullDown and their scroll chrome/geometry. Run the
   real InstanceManager pooling code. Verify that initialization and SetCheck/
   SetValue do not trigger persistence or input handlers. EditBox's
   RegisterCallback(fn) overload must not require Button's numeric event ID;
   this is the separate SetCivNames failure inside C3's Lua.execute label.
5. Implement the plain-space wrap addendum and retain explicit diagnostics for
   unresolved argument/markup cases. Run all 291 public vectors, preserving
   expected values separately from implementation inputs. The validator's
   schema PASS is not a behavioral result. Re-run the old failing promotions
   vector after MainMenu.lua can complete.
6. Run unchanged FrontEnd/MainMenu through the sequence above in the own
   client. Retain tree, provider calls/results, include/source/exception trace,
   show/hide/events and the first visible frame. Compare all 27 original labels
   individually; also report newly reached providers and errors. Do not hide
   failed eager contexts because their screens are initially hidden.
7. Resolve the applicable UNKNOWN measurements in a separately authorized
   Astra session, then perform the reference comparison below. A visible own
   menu with declared synthetic provider inputs is an implementation result;
   it does not replace this reference acceptance.

The implementer receives these specifications and vectors only. Private
analysis material is neither an implementation input nor a required build
dependency. C2b made no client runtime/renderer/loader implementation changes.

## Ordered C3c provider implementation and execution handoff

This extends the previous handoff at C3b's measured boundary. Implement the
providers from `client/spec` only, without access to analyst work products or
changes to the original XML/Lua. The target is shown-handler completion
through RestoreUI **and** completion of every hidden eager context, with any
new unsupported provider preserved as a blocker. C2c has not executed that
target and cannot certify that no deeper provider will be reached.

1. **Freeze a coherent cold-menu profile.** Retain the existing source/mount
   trace and declare the SQLite file/hash, language snapshot, DLL/profile slot
   bounds, initial pre-game state and INI/history inputs. Declare committed
   and cached options separately. Supply desktop metrics, the full ordered
   UIManager:GetResInfo list and a valid selected index, AA/leader/GPU-decode
   capabilities, and SMTP credential-presence state. Owner FSResID=146 must
   not be paired with an invented one-entry list. If measurements are absent,
   use a separately named fixture profile and keep owner parity NOT VERIFIED.
2. **Implement C2-DB.** Use a read-only data view; implement Query and reusable
   CreateQuery binders, scalar row types, iterator arity/exhaustion, row
   metatables, callable GameInfo userdata with shared ID/Type row caching,
   table filters and GameDefines. Run the existing EUI GameInfoCache Lua on
   these primitives. A missing required table/constant is a profile error,
   never an empty iterator or zero default. Debug DATA is explicitly a
   last-game snapshot; the active FrontEnd connection still needs capture.
3. **Implement and seed C2-PREGAME-menu before eager Lua.** Keep global and
   per-slot state, overrides and named option sets. Perform the bounded
   native-bootstrap-equivalent load from declared config/history data before
   FrontEnd construction. Preserve -1/random, empty overrides, slot limits,
   data validation and the order of INI versus advanced overrides. The EXE
   binding is available at the menu; the real state interface belongs to the
   DLL at M3. Do not load an engine to initialize the M1 adapter.
4. **Set the menu exposure and Options providers.** In this cold profile do
   not install Game, Map, Players or Teams. Install PreGame and the database
   namespaces, then execute the unchanged EUI guard/fallback. Its 20 former
   Map.GetPlot failures should disappear because that capture block is not
   entered, not because a fake plot method succeeds. Implement every eager
   Options getter in its input table and GetMaxResolution's desktop tuple;
   retain current-versus-cached distinction and SMTP masking. Keep callback
   setters/apply paths separate from hidden construction.
5. **Complete the bounded text/edit paths before constructing XML labels.**
   Resolve `{TXT_KEY_...:upper}` without a dummy positional argument. Handle
   a genuinely absent `{1_Name}` as an empty evaluated form with a diagnostic.
   Implement the documented named/literal colors, ENDCOLOR versus /COLOR,
   icon-data lookup, NEWLINE, and the LegalScreen © repertoire. Apply each
   EditBox's actual font to Obscure `*` glyphs while retaining raw GetText.
   Unknown rich-text alignment/Unicode/IME cases remain explicitly named.
6. **Implement the distinct event paths.** LuaEvents dispatches synchronously;
   the first InstalledPanel false,false call may have no subscribers and is
   not replayed after ModsBrowser registers. The ordinary SystemUpdateUI
   path queues distinct records. Do not add its CallImmediate method to
   LuaEvents. Programmatic edit/check/slider assignments and pulldown
   construction must not synthesize interaction callbacks or persist options.
7. **Re-run all 390 vectors in 25 families and unchanged eager construction.**
   Preserve all 291 earlier expectations. Schema/self-tests alone are not
   behavior PASS. Record each of the 45 attempted contexts and every include
   with source/hash, result and failure stage. SetCivNames must resolve its
   civilization/default-name flow; EUI must finish ResetCache using data.
   Audit the next Options audio/language calls and any other newly reached
   provider against existing contracts. An uncontracted call remains UNKNOWN;
   do not claim hidden completion by suppressing its exception.
8. **Complete the shown handler and observe RestoreUI.** Execute the real
   ActivateDLC request with the existing activation contract. After it returns,
   execute the real PreGame.LoadPreGameSettings call against the shared state,
   return zero values, restore the cursor, and let MainMenu itself post
   SystemUpdateUI(6,"MainMenu"). Record shown-handler exit before an explicit
   test queue dispatch, then handler entry/exit with that exact payload. Never
   emit RestoreUI from the settings provider or swallow a settings exception.
   If activation rebuilds contexts, retain all generations and repeat their
   prerequisites. Native rebuild/queue timing remains Astra-only.
9. **Report execution, coverage and conformance separately.** Regenerate
   m1-providers/missing/tree/lua/mounts/comparison records and the visible
   frame. Compare the 202 C3b records by cause, not merely by total: distinguish
   direct calls, member lookups, include/Lua cascades and XML diagnostics.
   Record all new providers, exact arguments/results/arity, callbacks and
   state transitions. Require 45 eager completions and no hidden failures for
   that declared run; a visible menu or delivered RestoreUI alone is partial.
10. **Keep original-client acceptance gated.** A later separately authorized
    Astra session supplies live FrontEnd database/exposure, mode/capability
    and cache inputs, indirect activation/load events, native queue timing,
    unresolved text/input behavior and the fresh reference capture below.
    No rule here authorizes running the original client in the analyst task,
    changing fixtures/pins, or accepting synthetic-profile pixels as reference.

Evidence for steps 2–6/8 is the individual provenance-labelled rule groups
in the seven C2c families/addenda. The ordered execution/reporting requirements
in steps 1/7/9/10 are implementer acceptance criteria, not observations of a
native run. New asset dependencies such as an icon-font descriptor must use
real installed names and a source/hash record; do not substitute glyph bytes.

**C3c checkpoint:** MainMenu shown handler and RestoreUI handler complete;
every eager context/include is accounted for; all 390 vectors have actual
outcomes; no success stubs, modified original script or hidden exception.
Applicable UNKNOWNs and missing owner-profile/reference evidence still block
M1 acceptance even if that checkpoint passes.

## Asset set and visible landmarks

The corrected conditional inventory contains **399 candidates, 23,101,632
payload bytes**, retaining all 237 C1 M1 candidates and adding 162. This is
not a minimum residency, GPU-memory figure, or proof of a complete dynamic
closure. The corrections include Expansion1's stylesheet and
`Expansion1UITextures.fpk::grid9detail162.dds`, plus dependencies of eager
hidden contexts. No active MODS directory is promoted into a front-end VFS
merely because the cached last game enabled that mod.

For every candidate the manifest supplies path, kind, byte length and SHA256.
FPK entries are named `package::entry`; no asset payload or binary-analysis
location is included. `visible_texture_metrics` distinguishes stored atlas
dimensions from reconstructed logical texture dimensions. In particular:

| Requested resource | Logical texture size | Use |
|---|---|---|
| CivilzationVAtlas.dds | 1920×1200 | Full-screen background, UniformToFill; source crop 1920×1080 in the target viewport |
| CivilzationV_Logo.dds | 630×200 | Civ5Logo |
| Grid9Detail162.dds | 256×256 | 80-pixel-border main grid |
| Grid9FrameTurnsButton.dds | 32×128 | Menu button nine-slice/state rows |
| topframe.dds / bottomframe.dds | 512×128 / 512×128 | Main grid frame |
| topframe_MainMenu_Detail.dds | 512×32 | Detail image; the XML control width is 464 |
| bar300x2.dds | 512×2 | Separator; XML control is 300×2 |
| TwCenMT22 Base/Shadow pages | 1024×1024 reconstructed | 512×512 metric coordinate basis; logical advances unchanged |

These resource measurements use C1-ranked candidate backing files. The source
gate must confirm their selection. All other visible trims/glows, version-font
pages, their index DDS companions, styles, colors and source files are listed
in the manifest. Promotion/touch/hover resources can be candidates without
being visible in the steady reference.

Calculated landmarks (DATA XML attributes plus BINARY C2-LAYOUT/C2-STACK;
not measured screenshot bounds):

| Control | Logical rect | Physical rect at scale 2 |
|---|---|---|
| Main Grid | 718,320,484,504 | 1436,640,968,1008 |
| Civ5Logo | 1290,0,630,200 | 2580,0,1260,400 |
| MainStack | 800,374,320,270 | 1600,748,640,540 |
| SinglePlayerButton | 800,374,320,45 | 1600,748,640,90 |
| MultiplayerButton | 800,419,320,45 | 1600,838,640,90 |
| ModsButton | 800,464,320,45 | 1600,928,640,90 |
| OptionsButton | 800,509,320,45 | 1600,1018,640,90 |
| OtherButton | 800,554,320,45 | 1600,1108,640,90 |
| ExpansionRulesSwitch | 800,599,320,45 | 1600,1198,640,90 |
| ExitButton | 800,719,320,45 | 1600,1438,640,90 |

## Later reference capture and PASS

This is a **measurement proposal**, not authorization or a record of a game
launch in C2. A later Astra/owner session must have its own runtime permission.

1. Use the owner's ordinary DX11 window and existing launcher configuration.
   Record exe/assets/font hashes, configuration, GPU/driver, Windows DPI,
   physical client bounds and screen language. If the actual client area is
   neither the default 3840x2160 nor the explicitly selected P2 3834x2120,
   stop comparison and establish a separately labelled profile;
   do not resize either screenshot to conceal the mismatch.
2. Reach the steady MainMenu after DLC/UI replacement and queued restore work.
   Record selected sources, context/reload sequence, visibility, active popup,
   UI.GetVersionInfo return and displayed prefix, IsHotLoad, touch and
   dedicated-server results, invitation/overlay state, and UTC date.
   Record every visible control's logical rect, font/style/text and texture
   identity. Use already authorized logging/instrumentation in that session;
   C2 does not prescribe patching the original client or installed Lua files.
3. Move the pointer to a known noninteractive background position, outside
   text/buttons. Capture the exact client-area pixels as lossless PNG, without
   cursor, title bar, taskbar, overlays, scaling or JPEG. Capture three frames
   at least 500 ms apart after settling. If they differ outside the explicitly
   excluded pointer, identify the animation/state and repeat after settling;
   do not erase differences with a broad mask.
4. Capture the C3 client with the same viewport, profile, source winners,
   fonts and recorded external-service inputs. Keep the original XML/Lua and
   assets unchanged. Capture its rect/event log and three equally stable PNGs.
5. Compare without registration shifts, cropping beyond the common client
   rectangle, resampling or blur. Produce an absolute-difference image and
   per-region metrics for background, logo, frame, seven buttons, labels and
   version text. Preserve PNG/log SHA256 and the exact comparison parameters.

Acceptance tolerances below are **C2 test criteria**, not claims about native
behavior or previously approved visual differences:

- Geometry, text content, visibility, control order and hit rectangles must
  match exactly. A displaced baseline, wrong crop, missing shadow, wrong style
  or one-logical-unit layout error fails even if an aggregate image score is low.
- For non-text pixels, each RGB channel may differ by at most 2/255. No global
  "percentage of bad pixels" allowance can hide a missing small control.
- A font-AA allowance applies only to a predeclared one-physical-pixel rim
  around the actual glyph/layer coverage edges, generated from the same
  ggxml/page geometry before looking at the difference image. Within that rim,
  maximum channel difference is 16/255 and RGB RMSE is at most 4/255 per label.
  Font interiors and pixels beyond that rim use the non-text limit. Glyph
  placement, advance, line breaks and shadow-layer geometry have no tolerance.
- The actual rendered version string must match; it is not masked as "dynamic
  text". No masks over menu areas, trims, background or load errors are allowed.
  Cursor exclusion is allowed only when capture cannot omit it, with a fixed
  recorded mask at the same noninteractive position in both images.
- All known contract vectors must pass in C3's implementation. Schema checks
  alone do not satisfy this. No unresolved source-selection/reload/font/clip
  issue affecting the captured scene may be reported as PASS.

**PASS** requires a complete source-selection trace, stable reference and C3
captures, exact logical/behavioral assertions, and every regional pixel test
within the fixed tolerances. Missing reference, unavailable provider state,
unresolved visible behavior or unexecuted vectors yields **NOT VERIFIED**;
a measured mismatch yields **FAIL**. Do not loosen tolerances after seeing a
failure without an explicit owner decision and a new acceptance version.


## Ordered C3e implementation and execution handoff — C2d

C2d is the fourth ANALYST contract pass under mandate 14a. C3e receives
`client/spec` only. It adds contracts and test expectations; it does not
provide implementation code or permission to use private analysis material.
Reconcile concurrent C3d changes against this handoff before applying work.
C2d used the fixed C3c checkpoint below and did not inspect or change C3d's
implementation. Earlier ordered handoffs and unresolved acceptance gates
remain in force where not narrowed by these appended rules.

**Measured C3c input, not C2d execution:** shown MainMenu and RestoreUI both
completed; 22/45 eager contexts completed, 21 were diagnostic-free, 96 includes
were attempted (72 completed, 24 failed), 18,817 provider records and 123
diagnostics were preserved. Vector outcomes were 387 PASS / 3 FAIL out of
390. The three failures are the GAMECORE color cases reviewed below. Source:
`stand/evidence/c3c-m1.json` and the read-only C3c diagnostics identified in
[c2d-provenance.md](c2d-provenance.md). No original-client reference was run.

Use these exact route abbreviations to account for the remaining contexts:

- S = `FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen`
- M = `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModdingGameSetupScreen`
- X = `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/ModsCustom/ModdingScenarioSetupScreen`
- L1 = `FrontEnd/MainMenu/SinglePlayerScreen/LoadGameScreen`
- L2 = `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/LoadGameScreen`

| C3c incomplete contexts | Count | Immediate blocker | C2d rules / next dependency |
|---|---:|---|---|
| `FrontEnd/MainMenu/OptionsMenu_FrontEnd` | 1 | GetSupportedLanguages | LOCALE-14–16, then AUDIO-menu, LOCALE-12–13, existing OPTIONS-menu / GAME-menu capability providers |
| S, M, X themselves and each `/SelectCivilization`; L1, L2 | 8 | Nested EUI tooltip-library include fails at ToLower | LOCALE-11, LOAD-20–24; next native UI captures and GetScratchDeal |
| S, M, X each `/SelectGameSpeed` | 3 | BuildInstanceForControlAtIndex | INSTANCE-12–16, then TOOLTIP setters and existing stack/scroll geometry |
| S, M, X each `/SelectDifficulty` and `/SelectMapSize` | 6 | SetToolTipString | TOOLTIP-01–11, then remaining row creation/layout |
| S, M, X each `/SelectMapType` | 3 | Path.GetFileName | ENV-13–18, then map listing/preview, LOCALE-17/09, TOOLTIP |
| `FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/InstalledPanel` | 1 | Locale.Compare | LOCALE-09–10; existing MOD-menu installed-mod/capability inputs |
| `FrontEnd/MainMenu/PremiumContentScreen` | 1 | Locale.Compare | LOCALE-09–10; existing DLC rows, instance/layout rules |
| **Total** | **23** | | All must be re-executed, including hidden contexts |

The include cascade is eight context roots and 24 nested include records,
not nine roots. The separate 28 InStrategicView diagnostics need fixing
across their recorded environments even where they did not abort a context.
ModsEULAScreen's Unicode diagnostic is in an already completed context; it
must remain visible in acceptance accounting and is not a 24th failed context.

Implement and verify in this order (implementation criteria, not a claimed
native scheduling trace):

1. **Preserve the declared source/profile boundary.** Start from the selected
   C3d/C3e base and preserve original scripts, earlier contracts, source hashes,
   fixture pins and reference gates. Explicitly choose the profile for each
   run. C2d's current localization cache hash differs from C3c's preserved
   snapshot; equivalent observed language rows do not authorize silently
   replacing that snapshot. Expose capability/mode/audio readiness as declared
   state, never fabricate a successful owner profile.
2. **Complete environment bootstrap before loading consumers.** Provide the
   native InStrategicView function, Path's full bounded namespace and the
   already established UI function exports. Keep Game/Map/Players/Teams absent
   in the cold menu. Re-run the three existing GAMECORE color vectors without
   changing their expected components. C2-ENV-11/12 and
   C2-GAMECORE-exposure-14 explain why the Civ5 branch is correct.
3. **Complete locale and read-only Options audio.** Implement locale-aware
   Compare/case, language arrays/current records, percent formatting and
   IsNilOrWhitespace according to LOCALE's addendum. Supply the four knobs
   through the initialized model/data contract; preserve normalized values
   and integer IDs. Check Options' eager calls through BuildPulldowns and
   UpdateOptionsDisplay, including the existing OPTIONS-menu and GAME-menu
   getters. Do not invoke registered sliders, language selectors, setters or
   SaveAudioOptions merely to finish construction.
4. **Bootstrap tooltip support and indexed instances.** Resolve and record
   the ToolTips support context before consumer type declarations, retain its
   actual basic controls, populate registered type tables and store each
   control's tooltip state. A passive string map alone omits registration,
   hidden trees, callback lifetime and active-target refresh notification.
   Implement indexed insertion using the receiving context's templates and
   zero-based direct-child positions; re-run all three SelectGameSpeed routes.
   Hover display timing can remain explicitly UNKNOWN/P1.
5. **Rebuild affected context generations and run the real include chains.**
   Do not resume from EUI.InfoTooltipInclude's partially assigned table or add
   a require-style success cache. Re-run PopulateUniques / UniqueBonuses →
   EUI_tooltips → EUI_tooltip_library with source/hash/stage records.
   Distinguish member capture from invocation for UI.GetHeadSelectedCity,
   UI.GetNumCurrentDeals and UI.LoadCurrentDeal. Then satisfy the actual
   UI.GetScratchDeal call under C2-GAME-menu-12; absent-object nil is an
   established result, an invented independent deal is not. Preserve guarded
   gameplay branches and let unchanged Lua publish its completed functions.
6. **Traverse the following frontier with real inputs.** SelectMapType next
   calls Modding.GetMapFiles and conditionally UI.GetMapPreview, then text
   checks/sorting and tooltip setters. Use C2-MOD-menu and C2-GAME-menu-10–14;
   a .lua short circuit and a successfully read map are different results.
   InstalledPanel/PremiumContent need their supplied mod/DLC rows, not empty
   lists to avoid sorting. Setup/load/civilization callbacks may reach further
   GameInfo, PreGame and unique-bonus tooltip formatting after include success.
   Record those actual calls and preserve any new unsupported branch as such.
7. **Run and report every known vector and the whole closure.** This handoff
   contains 481 vectors in 27 families: all previous 390 plus 91 C2d cases.
   Check schema/references with contract_vectors.py and then execute all of
   them in the own client with actual outcomes. Schema PASS is not behavior
   PASS. Re-execute all original 45 eager contexts, their includes, the shown
   MainMenu and RestoreUI; count completed, diagnostic-free, top-level and
   callback completion separately. Keep the native tooltip support context in
   an additional explicit ledger rather than changing 45 into 46 invisibly.
   Retain source identities, generations, exception stages and provider traces.
8. **Evaluate completion and remaining native acceptance separately.** The
   declared-profile checkpoint is 45/45 completed with all includes accounted
   for, actual outcomes for every vector and no hidden unknown provider/error.
   Any unsupported newly reached call makes it partial. Owner M1 still needs
   the applicable Astra source/profile/text/reference gates below; matching
   old screenshots or showing MainMenu does not bypass them.

New native tooltip dependency candidates (not a mutation of the frozen
399-candidate inventory; no asset bytes supplied):

| Candidate | Bytes | SHA256 |
|---|---:|---|
| `game/Assets/UI/FrontEnd/ToolTips.lua` | 989 | `e379a0b937591a73247ee90991d0cc8b6ec780073f69fa2a3707dec077f78130` |
| `game/Assets/UI/FrontEnd/ToolTips.xml` | 839 | `e24bf2148732436f42a0bb1b9227c4c842205fc7e556181a944643c7f03e0451` |

Resolve these companions through the contracted active UI loader and record
any replacement source/hash. Their referenced styles/fonts keep existing
resolution rules. Do not hard-code the base files as an observed owner winner.
AudioParams.xml, English.xml and icudt44l.dat are additional DATA dependencies
identified in C2d provenance, not files to distribute with the handoff.

**Following frontier and Astra-only boundary:** eager adjacent audio/language
providers named by C2c are now bounded by C2d. Actual language switching
(`LookupLanguage`, `SetCurrentLanguage`, `SetCurrentSpokenLanguage`), audio
interaction/persistence and tooltip hover/display remain later navigation/P1.
Original runtime observations of active language/database/mounts, audio model
readiness, real display modes/capabilities, scratch-deal/map-preview state,
queue timing, EULA Unicode/layout and reference pixels remain Astra-only under
a separate authorization. The exact call sites and proposals are in
[c2d-unresolved.md](c2d-unresolved.md). C2d did not launch either client or an
engine and makes no new M1 acceptance claim.
