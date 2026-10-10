# M1 — owner's unchanged main menu

ANALYST handoff under mandate 14a, through C2e, 10 October 2026. C3f receives `client/spec`
only. The objective is the owner's real menu, real XML/Lua and real assets,
rendered at the owner's scale. No recreated logo, substitute font, host-widget
menu or edited game script satisfies this acceptance contract.

**Current state: C2e answers the nine C3d rendering questions below; not M1 PASS.**
Ordinary parent bounds are not child clips. UI-set eligibility changes the
conditional MainMenu source and therefore the stack, Exit, frame and trims.
The native reference's actual post-activation sources and complete GPU pipeline
remain measurement gates. C2e executed no client or engine. See
[c2e-provenance.md](c2e-provenance.md) and [c2e-unresolved.md](c2e-unresolved.md).

Historical C3b/C2c checkpoint, retained for the provider handoffs:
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
| MainMenu XML | `game/Assets/UI/FrontEnd/MainMenu.xml` under selected set Expansion2; `game/Assets/DLC/Expansion/UI/FrontEnd/MainMenu.xml` under Expansion1 | C2-LOAD-25/26: BaseGame plus one selected UI set, then existing priority/override lookup. Expansion2 has no MainMenu XML in the scoped inventory. These conditional winners require no stronger imported hit; the actual reference set remains unrecorded. |
| MainMenu Lua | `game/Assets/UI/FrontEnd/MainMenu.lua` | Candidate paired independently from XML |
| MainMenu include | `game/Assets/UI/FrontEnd/Multiplayer/GameSetup/MPGameDefaults.lua` | Synchronous include at MainMenu.lua line 4; actual IncludeFileList ordering must be logged |
| Styles/colors | base Styles.xml and ColorAtlas.xml plus eligible selected-set styles/colors | BaseGame MainMenu requests Grid9Detail140 from base Styles.xml. The Expansion1 menu requests its distinct Grid9Detail162. Eligibility precedes priority; effective registrations still require the source trace. |
| Options child | `game/Assets/DLC/UI_4K/Fonts/OptionsMenu.xml` and `.lua` | Candidate contains the owner's launcher slider extension; its hidden initialization is relevant even though its interior is not a reference screen |

The frozen 399-candidate source/asset hashes are in [m1-main-menu-assets.json](m1-main-menu-assets.json).
That earlier conditional closure omitted BaseGame MainMenu.xml. C2e records
its additional identity (12,589 bytes, SHA256
`24182a32479ba935563da7fd6afaa0d8fea5f9d46f2407175893cfc4f9d4bbc3`)
in C2-LOAD-26 and provenance, without altering that manifest or a reference
bundle. C3f must regenerate its own closure for the declared selected set.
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
| CivilzationVAtlas.dds | 1920×1200 | Full-screen background, UniformToFill; source crop 1920×1080 at default, 1920×(1060×1920/1917) at P2 |
| CivilzationV_Logo.dds | 630×200 | Civ5Logo |
| Grid9Detail140.dds / Grid9Detail162.dds | 256×256 / 256×256 | BaseGame menu's 70-unit borders / Expansion1 menu's 80-unit borders; distinct named styles |
| Grid9FrameTurnsButton.dds | 32×128 | Menu button nine-slice/state rows |
| topframe.dds / bottomframe.dds | 512×128 / 512×128 | Main grid frame |
| topframe_MainMenu_Detail.dds | 512×32 | Expansion1-only declared detail Image, 464×32 control; absent from BaseGame MainMenu |
| WindowTrimLeft.dds / WindowTrimRight.dds | 98×394 / 98×394 | BaseGame controls 98×394; Expansion1 controls 82×396, omitted-stretch crop |
| bar300x2.dds | 512×2 | Separator; XML control is 300×1, physical quad 600×2 at scale 2 |
| TwCenMT22 Base/Shadow pages | 1024×1024 reconstructed | 512×512 metric coordinate basis; logical advances unchanged |

These resource measurements use C1-ranked candidate backing files. The source
gate must confirm their selection. All other visible trims/glows, version-font
pages, their index DDS companions, styles, colors and source files are listed
in the manifest. Promotion/touch/hover resources can be candidates without
being visible in the steady reference.

Calculated landmarks for **C2-LOAD-26's conditional BaseGame MainMenu**
(selected UI set Expansion2, no overriding MainMenu import). Rectangles are
logical `[x,y,w,h]`; multiply each component by 2 for physical quads. They
are DATA XML attributes plus BINARY layout/stack rules, not reference-pixel
measurements or a record of native final rectangles.

| Control | Default logical 1920×1080 | P2 logical 1917×1060 |
|---|---|---|
| Main Grid | 720,332,480,480 | 719,322,480,480 |
| Civ5Logo | 1290,0,630,200 | 1287,0,630,200 |
| MainStack | 800,386,320,270 | 799,376,320,270 |
| SinglePlayerButton | 800,386,320,45 | 799,376,320,45 |
| MultiplayerButton | 800,431,320,45 | 799,421,320,45 |
| ModsButton | 800,476,320,45 | 799,466,320,45 |
| OptionsButton | 800,521,320,45 | 799,511,320,45 |
| OtherButton | 800,566,320,45 | 799,556,320,45 |
| ExpansionRulesSwitch | 800,611,320,45 | 799,601,320,45 |
| ExitButton | 800,723,320,45 | 799,713,320,45 |
| Top ornament | 704,237,512,128 | 703,227,512,128 |
| Bottom ornament | 704,703,512,128 | 703,693,512,128 |
| Left side trim | 727,376,98,394 | 726,366,98,394 |
| Right side trim | 1095,376,98,394 | 1094,366,98,394 |
| Six separators (x; y list; w,h) | 810; 430,475,520,565,610,722; 300,1 | 809; 420,465,510,555,600,712; 300,1 |

Caption origin is each button origin plus its measured-label center and
TextOffset (C2-TEXT-27–29); TwCenMT22's local y is 15 and baseline is another
15 below that origin. Padded glyph ink is a separate measurement. The table
does not add a font, stack or per-label correction to compensate for pixels.

**Landmark changelog, 2026-10-10 C2e:** the former default table used
Expansion1 XML without the UI-set eligibility qualification. Its arithmetic
was correct for that explicit source: default Grid `[718,320,484,504]`,
MainStack `[800,374,320,270]`, Exit `[800,719,320,45]`; at P2 the corresponding
rectangles are `[717,310,484,504]`, `[799,364,320,270]`, `[799,709,320,45]`.
C2-LOAD-25/26 and BaseGame XML's Size/Style/Offset fields establish the
conditional replacement table above. Original Expansion1 vector inputs and
expected objects remain valid and unchanged. Separate BaseGame vectors carry
the new source/hash and changelog. The separator's former 300×2 control claim
is corrected to 300×1 by both XMLs' Size field (C2-TEXTURE-11); its resource
extent stays 512×2. No A4b region, tolerance or reference input changed.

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

## C2e dispositions — the nine C3d rendering questions

These dispositions answer [c3d-open-questions.md](c3d-open-questions.md),
using its measurements as investigation pointers. They do not claim that a
contract edit has fixed an implementation pixel. RULE means a stated behavior
is established; LANDMARK CORRECTED names a source-qualified calculation;
UNKNOWN requires the linked measurement. Multiple dispositions in a row
separate the resolved rule from remaining reference-session evidence.

| Question | Disposition and resolved-by class | Rules / correction | Remaining gate |
|---|---|---|---|
| A4c-01 top ornament | RULE — BINARY; LANDMARK CORRECTED — DATA | C2-LAYOUT-10–14 and C2-STYLE-12: an ordinary Grid does not clip its children to its rectangle; outside anchoring is geometry. BaseGame's top ornament follows its own Grid size and XML offset, as tabulated above. | MEASURE-C2E-SOURCES for actual XML/texture/index winners; MEASURE-C2E-PIPELINE for precise raster/output states. |
| A4c-02 upper detail | RULE — BINARY + DATA + CORPUS | C2-LOAD-25–27, C2-TEXTURE-09–11: eligible UI set precedes priority. The scoped detail DDS/index pair exists in Expansion1UITextures, with hashes in LOAD-27, and has no Expansion2 same-name candidate. Omitted stretch remains a crop. Under LOAD-26's BaseGame XML there is no detail Image to draw. | UNKNOWN actual post-activation set/winners (LOAD-28); absence in a PNG alone does not establish source selection. Do not replace crop by Fill. |
| A4c-03 bottom trim | RULE — BINARY; LANDMARK CORRECTED — DATA | C2-LAYOUT-10–14, C2-STYLE-12 and BaseGame XML: ordinary Grid clipping does not truncate the outside-bottom Image. Use selected XML geometry and creation order, including later overlapping controls. | SOURCES and PIPELINE; a large comparison rectangle also contains other draws. |
| A4c-04 sides and frame | LANDMARK CORRECTED — DATA; RULE — BINARY + CORPUS | C2-STYLE-13, C2-TEXTURE-09–12, C2-LOAD-25/26: BaseGame requests Grid9Detail140 and full-size side Images. Expansion1's Grid9Detail162 borders and over-height side crops remain valid for that source. Supported smooth lookup clamps at logical texture edges. | UNKNOWN native reference source identities and unsupported sampler paths; no nine-slice reinterpretation of Images. |
| A4c-05 separators | RULE — BINARY; LANDMARK CORRECTED — DATA | C2-LAYOUT-10–14, C2-STYLE-12, C2-TEXTURE-11 and C2-LAYOUT-15: GridButton/Stack do not establish parent-bounds clips. NoClip is caller-dependent; Stack/ScrollPanel have specialized dispatch. Control size corrected to 300×1; selected-source geometry supplies separator positions. | Source trace; exact scissor/sample edges if still material. No measured region was changed. |
| A4c-06 six captions | LANDMARK CORRECTED — DATA; RULE — BINARY + CORPUS | C2-LOAD-25/26, C2-LAYOUT-15, C2-TEXT-27–29, C2-SCALE-10/11. P2 stack is conditionally `[799,376,320,270]`; default is `[800,386,320,270]`. Caption belongs to its GridButton, centered on measured label size; P2 logical viewport remains 1917×1060. | UNKNOWN actual native final source/rectangles. No baseline, font or scale adjustment inferred from ink displacement. |
| A4c-07 Exit caption | LANDMARK CORRECTED — DATA; RULE — BINARY | C2-LAYOUT-15 and C2-TEXT-27–29: Exit is directly bottom-anchored to the selected Grid, outside the six-button stack. BaseGame's distinct Grid size/Exit offset gives the tabulated rects with the same caption rule. | SOURCES; the conditional calculation is not a native rectangle capture. |
| A4c-08 logo | UNKNOWN — measurement proposal; partial RULE — CORPUS / CORPUS-public | C2-SCALE-11/12 establish supported smooth lookup and API sample centers; C2-STYLE-14 and C2-SCALE-14 retain blend, bound sampler/shader, target/sRGB and final output questions. Straight RGB from the lookup does not identify the bound blend state. | MEASURE-C2E-SOURCES and MEASURE-C2E-PIPELINE; capture the actual logo draw and its texture/index hashes. |
| A4c-09 background | UNKNOWN — native precision; partial RULE — CORPUS-public + CORPUS | C2-TEXTURE-13/14 give independent BC1 reference decoding; C2-SCALE-11–13 distinguish sample centers, lookup arithmetic and API UNORM reference conversion. P2 UniformToFill crop remains correct. | MEASURE-C2E-BC1 / PIPELINE: compressed upload versus CPU expansion, GPU decode/filter precision, resource/view formats and final rounding. No decoder convention is selected from the two failing pixels. |

Vector additions: LAYOUT **57 clip + 16 menu geometry**, TEXT **18 caption**,
TEXTURE **15 extent + 1 source-qualified grid + 16 BC1**, LOAD **14**,
STYLE **10 draw order**, SCALE **10 viewport/sample-center + 12 smooth lookup**.
All **481** earlier input/expected objects remain unchanged; total **650**.
Changelogs in the six touched vector documents record the source assumption
and separator corrections. Native GPU UNKNOWNs have no invented expected
pixel or passing vector. Schema/self-test results are in C2e provenance.

## Ordered C3f pixel handoff — C2e

The C3e provider/context work continues separately. C3f receives contracts,
vectors and source identities only; no native analysis material is required.
Apply fixes in this order so later pixel tests have meaningful inputs:

1. **Resolve the selected UI set before selecting files.** Implement
   C2-LOAD-25 with the existing priority, submount, import and activation/reload
   rules. Log the declared set/platform and eligible roots. For the conditional
   Expansion2 profile, regenerate the own-client XML/Lua/style/asset closure
   with BaseGame MainMenu. Keep the actual-reference source gate open until
   Astra supplies its trace. Expected effect: the frame, trims and upper-detail
   presence follow one coherent source instead of mixed expansion candidates.
2. **Implement clip ownership and draw dispatch.** Follow LAYOUT-10–14 and
   STYLE-12; distinguish ordinary traversal, generic NoClip, Stack and
   ScrollPanel. Preserve hidden/mouse-over suppression and creation order.
   Expected effect: complete top/bottom ornaments and outside separators,
   with overlapping regions still respecting their normal draw order.
3. **Recalculate geometry from that source, then place captions.** Keep the
   existing screen transform and anchor rounding. Use each GridButton's
   measured label rectangle and TextOffset; Exit retains its direct Grid
   anchor. Expected effect: the six captions move together with their stack,
   while Exit follows its own bottom anchor. No per-label compensation.
4. **Apply the selected styles and Image extent rules.** Retain distinct
   named grid borders, omitted versus explicit stretch, ignored TextureSize,
   and matching texture/index identities. Use logical texture edge clamping
   only on established smooth paths. Expected effect: correct frame interior,
   side width/height and edge sampling; a source-absent detail stays absent.
5. **Check pipeline stages separately.** Run the named BC1 reference decoder
   and smooth lookup vectors as isolated arithmetic tests. Do not label their
   output an exact native GPU prediction. Obtain the PIPELINE/BC1 measurements
   before claiming resolution of logo color/edges or residual background
   precision. Expected effect: remaining differences have a measured stage
   attribution, without tuning alpha, gamma or rounding to the reference.
6. **Run implementation and acceptance checks.** Execute all contract vectors
   in the own client, including the unchanged provider families after C3e;
   report PASS/FAIL/NOT RUN separately. Regenerate own draw observations and
   stable P2 frames, then reuse the fixed A4c regions and M1 tolerances.
   Record each region's before/after result. A source or GPU UNKNOWN affecting
   the scene prevents M1 PASS; neither schema success nor fewer bad pixels
   closes that gate. Preserve the A4b reference bundle unchanged.

The expected effects above are qualitative consequences of rules. Reference
pixel coordinates or error minima are not implementation targets.


## Ordered C3g provider handoff — C2f

C2f is the **ANALYST under 14a**. C3g receives `client/spec` contracts,
vectors and provenance only. The concurrently developed C3f renderer is a
separate implementation stream. This addendum answers all five questions in
[c3e-open-questions.md](c3e-open-questions.md); it does not claim an executed
45/45 result or native M1 acceptance.

| Question | Disposition | Rules | New vectors |
|---|---|---|---:|
| C3e-01 | RULE; expected colors and comparator unchanged. Remove float32 narrowing from shared DB delivery. | C2-DB-15–17; C2-GAMECORE-exposure-15–16 | 3 DB; existing 3 EUI color cases retained |
| C3e-02 | RULE; one eager cached setter plus named text palette. | C2-OPTIONS-menu-15–20 | 5 |
| C3e-03 | RULE for read-only versions 7/11/12 and declared initialized data; active owner profile/cache remains UNKNOWN. | C2-GAME-menu-15–24 | 24: 14 real files, 8 further computations, 2 arity/failure cases |
| C3e-04 | RULE; actual v22 batch returns 2 because v25 is enabled; complete bounded status decision. | C2-MOD-menu-22–29 | 18 |
| C3e-05 | RULE; five-member EXE GameTypes, adjacent enum inventory and following parent-ID read. | C2-ENV-19–24 | 7 |

1. **Preserve the declared source/data profile and start fresh contexts.** Use
   the C3e context/include ledger and actual mounted files; retain all 45
   original eager contexts, not a smaller closure. Keep the 29 map-file rows
   on each S/M/X route and the 10 InstalledPanel rows. Use the recorded
   immutable database identities, initialized info slots and explicit display
   and content eligibility inputs. Missing inputs remain diagnostics. Re-run
   complete Lua chunks/includes; never resume a partially published EUI table.
2. **Correct the DB numeric path once.** C2-DB-15 supersedes the earlier
   float-conversion clause. SQLite real values reach Lua as doubles in the
   examined bridge; this includes Query, GameInfo index/iterator and the Lua
   EUI cache. Keep all old color expectations and both `math.isclose`
   tolerances at 1e-9. Do not move numeric correction into EUI, individual
   colors or the renderer. No tolerance field/schema change is needed.
3. **Complete OptionsMenu_FrontEnd.** Implement the isolated cached SMTP
   setter, masked getter and initialized-label SetColorByName using rules
   15–18. Execute the unchanged validation call from UpdateOptionsDisplay.
   Empty strings enter its matching branch. No persistence, credential-store
   query, synchronization or commit belongs to this completion. Redact any
   diagnostic argument for the password setter; tests use only absent/present
   state, empty strings and the public mask. Preserve silent SetText/SetCheck/
   SetValue behavior. Follow the remaining committed getters below.
4. **Complete all three SelectMapType contexts.** Implement a bounded DATA
   reader for the installed versions, deriving all nine preview fields from
   parsed metadata plus supplied initialized database/localization state.
   Check map identity before a real-file vector; do not hard-code one preview
   per filename. A .lua short circuit is zero results; unreadable map is one
   nil; missing implementation/data is an explicit error. Preserve the Lua's
   own filtering, invalid-entry presentation, localization, sorting and icon/
   tooltip construction. The EXE entry point's DLL-origin data service does
   not authorize loading a DLL or exposing Game/Map/Players/Teams in M1.
5. **Complete InstalledPanel.** Compute CanEnableMod against Enabled=1 rows
   and declared relationships/content inputs in the specified precedence.
   Evaluate each batch pair independently. On the retained and current DATA
   snapshots, v22 returns 2 because v25 of that ID is already enabled; the
   third button handle is ignored. Preserve the disabled button and localized
   version-already-enabled tooltip. This query must not mutate enabled state,
   activate a mod or begin a workshop operation.
6. **Complete L1/L2 LoadGameScreen.** Install all five GameTypes members before
   executing LoadMenu:21, with numeric single-player value 0. Supply the other
   EXE enum tables under C2-ENV-21. Preserve parent lookup/ID so line 691 reads
   SinglePlayerScreen for L1 and ModdingSinglePlayer for L2. Finish the two
   sort pulldown entries and initial caption. Hidden show handlers skip cloud
   enumeration and saved-game setup; do not synthesize a show event to cross
   an unrelated provider frontier.
7. **Extend the own runner's stimuli, not its comparison semantics.** There
   are **707 vectors in 27 families**, all 650 earlier input/expected objects
   unchanged. Execute each existing and new vector with an actual outcome.
   New stimuli include real map identity/read plus `decoded_header`, synthetic
   decoded headers, initialized map info slots, isolated relationship tables,
   the SMTP cache-presence model/validation branch and enum/parent-ID reads.
   `map_file` vectors must read the named original file read-only, verify its
   SHA256/length, compare parsed fields and then compute the preview; they
   must not use `expected` as a provider. Synthetic `map_header` vectors test
   the same mapping without pretending to be real files. Era strings prefixed
   `fixture:` are declared initialized text, not native localized captures.
   Mod `relationship_tables` are complete for the proposed IDs/versions;
   supplied projections/synthetic rows never change installed databases.
   `call_results` preserves per-call result arity; an empty inner array means
   zero returns, `[null]` means one nil. Keep exact bool/string/table shape
   checks and numeric tolerance 1e-9. No skipped/unsupported vector is PASS.
8. **Report closure and acceptance separately.** Run the own client's fresh
   eager closure, include traces, shown MainMenu and contracted RestoreUI.
   Report every vector PASS/FAIL/NOT RUN, context top-level completion,
   callback completion and diagnostic-free count separately. Baseline C3e was
   38/45 complete, 37/45 diagnostic-free, 96/96 includes and 40/40 invoked
   callbacks complete; its 481 executed vectors were 479 PASS / 2 FAIL.
   C2e's 169 additional rendering vectors are part of the inherited 650 and
   remain required. This pass supplies 57 more. Success target is 45/45 eager
   completion with no concealed provider failure; retain the separate tooltip
   support-context ledger. EULA Unicode/layout and source/GPU/reference gates
   remain distinct, so even completed providers do not establish M1 PASS.

### The following eager frontier, in source order

These are CORPUS continuations from the recorded stopping lines, not a claimed
new execution trace. Source hashes and full route identities are retained in
[c2f-provenance.md](c2f-provenance.md). Existing coverage names identify which
contracts C3g must reuse; any actual new failure still needs a diagnostic.

| Context(s) | Ordered continuation after its C3e stop | Coverage / boundary |
|---|---|---|
| OptionsMenu_FrontEnd | OptionsMenu:1395 SetText → 1396 SetToolTipString → 1397 SetColorByName(Green_Chat); return through :855/:864/:1664; :1677 register slider → :1678/1679 GetDragSpeed, SetValue, Locale.ConvertTextKey, SetText; :1693 register slider → :1694/1695 same sequence with GetPinchSpeed; end. Mismatch validation instead reaches :1400–1402 and Magenta_Chat. | Named color is newly bounded by OPTIONS-17/18. TEXT/TOOLTIP/EDIT/LOCALE and OPTIONS getter contracts cover the rest. Setter/CommitGameOptions inside :1668–1676 and :1684–1692 stay deferred. |
| S SelectMapType | :217/219 Locale.IsNilOrWhitespace → :220 Locale.Lookup or :222 Path.GetFileNameWithoutExtension → :225 check description → :228 Locale.Lookup; continue :198–262 for all supplied rows. Then :274 GameInfo.MapScripts filter → :278 Path.GetFileName → :289 Locale.Lookup/:290 ConvertTextKey → :309/310,318–328 Locale.Compare sorts → :334 View(rootFolder). View: :339 ResetInstances → :355 GetInstance → :359/361 SetText → :366 IconHookup → :367–371 SetHide/SetOffsetVal → :374 SetToolTipString → :377 RegisterCallback → :391 ReprocessAnchoring → :392 CalculateSize → :394 CalculateInternalSize → :395 SetScrollValue(0). | Existing DB/ENV/LOCALE/INSTANCE/TEXT/TEXTURE/TOOLTIP/STACK/SCROLL/INPUT. Failed reads use :233 basename/:235 and :242 ConvertTextKey and no selection callback. Preserve .lua zero-results/invalid-entry behavior of this corpus; do not remove rows to avoid it. |
| M SelectMapType | Same source order as S, in the ModdingGameSetupScreen route. | Separate context and input profile; do not count S execution for M. |
| X SelectMapType | Same source order as S, in the ModdingScenarioSetupScreen route. | Separate context and input profile; do not count S execution for X. |
| InstalledPanel | InstalledPanel:320 iterate statuses → :323 SetDisabled(v>0) → :327 Locale.ConvertTextKey → :330 SetToolTipString → :335 CalculateSize → :336 ReprocessAnchoring → :338 CalculateInternalSize; return from RefreshMods called at :910; end. | Existing EDIT/LOCALE/TOOLTIP/STACK/SCROLL after MOD-22–28. Initialize and update registration already preceded the stopping call. No mod state change follows at top level. |
| L1 LoadGameScreen | LoadMenu:21 GameTypes.GAME_SINGLE_PLAYER → callback registrations :87–205 → :665 SetInputHandler → :689 SetShowHideHandler → :691 LookUpControl(".."):GetID() → :695 same GameTypes value → :710 ClearEntries → :713 BuildEntry("InstanceOne") → :714 LocalizeAndSetText, twice → :716 RegisterCallback → :724 CalculateInternals → :726 GetButton():LocalizeAndSetText → :727 Lua sort selection → :729 g_IsModVersion=false; end. | ENV-19–24 plus LOAD-05/INPUT/INSTANCE/LOCALE/TEXT/LIFETIME. Parent SinglePlayerScreen. The hidden handler does not execute :683–686. |
| L2 LoadGameScreen | Same top-level order as L1; parent ModdingSinglePlayer; :729 g_IsModVersion=true. | Same coverage; separate context. Alternative-parent :697 PreGame.IsHotSeatGame is not reached by L1/L2. |

For the recorded 29-row map input, six Earth-size basenames are filtered by
GameInfo.Map_Sizes before :211. The remaining preview calls consist of five
non-Lua files (Americas, Asia, M_AncientLake, Mediterranean, Mesopotamia) and
18 .lua names on each route. This is derived from the declared C3e DATA and
source filter, not a replacement native mount enumeration. Vectors also cover
the six filtered Earth maps and three installed scenarios as independent
header-computation tests; no scenario is activated.

### What follows eager completion

The first **deferred** boundaries are also known from source:

- Options interaction can reach synchronization/commit/defaults, language and
  audio mutations. Its one eager cache setter does not authorize these.
- SelectMapType show calls Refresh again (:118–126); selection callbacks
  (:72–115) call PreGame.SetMapScript, SetRandomWorldSize, SetWorldSize and
  SetNumMinorCivs. No selection was made in this pass.
- InstalledPanel's registered OnUpdate (:452–490) begins with
  Modding.UpdateModdingSystem (:454), then listing-state/workshop/install
  queries and potentially InstallMods. Enable/Disable/Delete/Unsubscribe
  callbacks are separate. Do not tick these merely to declare eager completion;
  the authorized callback/event-loop scope must contract their behavior first.
- Showing either load screen reaches Steam.GetCloudSaves (:683),
  UpdateControlStates (:685, UI.GetCurrentGameState at :578) and
  SetupFileButtonList (:686, UI.SaveFileList at :545 and modification time at
  :557). Sort callbacks can reach UI.CompareFileTime (:645); selecting a save
  reaches header/read/delete/load providers. These are the next load/navigation
  contract slice, not additional eager work. No save file was inspected here.

**Astra-only:** original-client observation of active database/mount/DLL and
eligible DLC state, initialized option/display/audio inputs, map cache and
localized preview outputs, enum exposure confirmation, owner mod status
confirmation, plus inherited EULA/source/GPU/reference acceptance. Precise
proposals and remaining malformed-input limits are in
[c2f-unresolved.md](c2f-unresolved.md). They require a later authorized runtime
session. C3g must retain those limits and must not execute an original engine
or infer success from a rendered MainMenu.
