# M1 — owner's unchanged main menu

ANALYST handoff under mandate 14a, 10 October 2026. C3 receives `client/spec`
only. The objective is the owner's real menu, real XML/Lua and real assets,
rendered at the owner's scale. No recreated logo, substitute font, host-widget
menu or edited game script satisfies this acceptance contract.

**Current state: conditional contract, not M1 PASS.** Static rules and vectors
are available. A reference screenshot and actual startup/source-selection
trace were not captured because C2 prohibits running the game. The exact
unconditional load sequence on this install remains UNKNOWN until the
selection/reload gate below is measured. The conditional sequence is explicit;
it must not be presented as an observed trace.

## Profile and source-selection gate

| Input | Required M1 profile | Evidence |
|---|---|---|
| Physical client viewport | 3840×2160; windowed; verify client pixels, not outer window bounds | DATA: `user:GraphicsSettingsDX11.ini`, FullScreen=0, WindowResX=3840, WindowResY=2160 |
| Launcher scale / smoothing | 2 / 1; logical screen 1920×1080 | DATA: `game:civ5_uiscale.ini`; CORPUS: `repo:uiscale/civ5_uiscale.pyw:523-549` |
| Text language | en_US / English | DATA: `user:config.ini`, Language and SteamLanguage; cached Localization-Merged.db |
| Input state | Mouse, no hover over a menu control, no pressed button, no tooltip | Acceptance fixture; touch-enabled branch must be recorded separately |
| Menu state | Ordinary main menu; no invitation, popup, overlay, dedicated-server entry or transient content-switch screen | Acceptance fixture; log actual provider results before comparison |
| Date | Capture timestamp and UTC date; the 2013 promotions are expired at the C2 date | CORPUS: `game-ui:FrontEnd/MainMenu.lua:165-250` |
| Fonts | Existing UI_4K/Fonts pages matching x2, original ggxml metrics; TwCenMT22 Shadow and TwCenMT16 version text | DATA: C1 active-font hashes and C2 texture metrics |

The installed source candidates below are not interchangeable. Before M1
comparison, a later Astra/owner session must record the selected full path and
SHA256 for each XML/Lua companion and stylesheet, plus active package/skin
order. This is MEASURE-LOAD; preserve results as a new, separately authorized
reference capture, without modifying existing fixtures/pins/reference bundles.

| Role | Candidate source | Selection qualification |
|---|---|---|
| FrontEnd XML | `game/Assets/UI/FrontEnd/FrontEnd.xml` | Unique matching menu XML in the scoped data |
| FrontEnd Lua | `game/Assets/DLC/UI_bc1/FrontEnd/FrontEnd.lua` or `game/Assets/DLC/VPUI/FrontEnd/FrontEnd.lua` | These two have identical SHA256 `55c1d8a4af968383b3bf6323e6c42805e0ccba91911764f4818b826eca99432f`; native victory over base FrontEnd.lua remains unmeasured |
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

## Conditional context/XML/Lua sequence

Precondition: UI manager, active skin registries and localization are available;
the source gate selects the candidates above; the root FrontEnd is initialized
visible. No additional native boot sequence is invented here.

1. Resolve FrontEnd.xml; create its Controls and ordinary background controls.
   Register each child LuaContext in declaration order: LegalScreen, MainMenu,
   FrontEndPopup, ExitConfirm, ContentSwitch. All five are initially Hidden.
2. Initialize LegalScreen, including its paired Lua and its initialization
   show/hide callback. Hidden alone does not defer this work.
3. Initialize MainMenu's XML and descendants before its own Lua. The table
   below gives its direct child initialization order. Each eager subtree is
   visited depth first; deferred child handles exist but their XML/Lua is not
   initialized by this pass.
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
   the first construction pass is the final displayed tree.

Evidence: CORPUS `game-ui:FrontEnd/FrontEnd.xml:9-14`,
`game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:193-206`,
`game-ui:FrontEnd/MainMenu.lua:4-41,49-124,165-309`,
`game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:6-26`; BINARY UI-LOAD-CONTEXT,
UI-LIFETIME-INIT, UI-LIFETIME-SHOWHIDE, UI-POPUP-QUEUE, UI-EVENT-SYSTEM-CALL.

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
   not 3840×2160, stop comparison and establish a separately labelled profile;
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
