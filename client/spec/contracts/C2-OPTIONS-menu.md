# C2-OPTIONS-menu — eager Options providers and declared display profile

The namespace is EXE-provided. The ordinary M1 profile has no game loaded.
INI values below are owner DATA inputs for an explicitly declared options
profile; they do not prove the native in-memory cache at capture time.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-OPTIONS-menu-01 | CORPUS | `game-dlc:UI_4K/Fonts/OptionsMenu.lua:48,450-549,698-855,1422-1664,1677-1695` | GetMaxResolution runs at top level. Hidden construction also reads current tooltip/drag/pinch values, builds mode/capability pulldowns and calls UpdateOptionsDisplay, which reads the cached getters below. Registration and programmatic SetValue/SetCheck/SetText must remain silent under C2-EDIT, so construction does not call CommitGameOptions. |
| C2-OPTIONS-menu-02 | BINARY | UI-OPTIONS-MAX-RESOLUTION | GetMaxResolution() returns two integer-valued Lua numbers: the primary desktop width and height from the system metrics. This is not the largest enumerated fullscreen mode and not the logical UI size. Supply desktop dimensions as profile inputs, separately from physical client bounds and scale. |
| C2-OPTIONS-menu-03 | BINARY | UI-OPTIONS-GETTERS | Every scalar getter in the input table returns one value of the stated Lua type. GetWindowResolution_Cached returns two numbers, width then height. GetResolution_Cached returns a single fullscreen mode index; it does not return a resolution tuple. Empty string and false are valid results, not absent providers. |
| C2-OPTIONS-menu-04 | BINARY | UI-OPTIONS-SMTP-MASK | GetTurnNotifySmtpPassword_Cached returns one empty string when no credential is stored, otherwise the literal five-character string "*****". It never exposes the stored credential. The two Obscure edit boxes then render that returned placeholder. Do not infer an empty credential from an absent plaintext INI key. |
| C2-OPTIONS-menu-05 | BINARY | UI-OPTIONS-CAPABILITIES | IsAALevelSupported(samples) returns one boolean; 0 and 1 are accepted, other queried sample counts depend on the initialized capability mask. IsGPUTextureDecodeSupported returns one boolean from initialized backend capability state. Persisted MSAASamples/UseGPUDecompress choices are not capability evidence. |
| C2-OPTIONS-menu-06 | CORPUS | `game-dlc:UI_4K/Fonts/OptionsMenu.lua:1440-1487,1545-1658`; C2-GAME-menu rules for UIManager:GetResCount/GetResInfo | Fullscreen mode input is an ordered zero-based list of six-value native tuples (width, height, refresh, scaling, display, adapter). Keep its order/index identity. Windowed choices are Lua-filtered from it and the desktop maximum can be inserted at key 0. The menu formats labels itself. Do not replace a missing enumeration with one guessed 3840×2160 mode. |
| C2-OPTIONS-menu-07 | DATA | `user:GraphicsSettingsDX11.ini`, [UserSettings] | Persisted inputs: FullScreen=0, FSResID=146, WindowResX=3840, WindowResY=2160, MSAASamples=8, WaitForVSync=1. Index 146 has meaning only alongside the matching native mode list. Window dimensions do not prove desktop dimensions or current client-area dimensions. |
| C2-OPTIONS-menu-08 | DATA | `user:UserSettings.ini`, [AutoSave], [GameSettings], [InterfaceSettings], [TutorialSettings]; `user:GraphicsSettingsDX11.ini`, [LeaderheadSettings], [GraphicsDetailSettings] | The table below declares the values for the owner-data fixture. Preserve their units: Tooltip1Seconds=150 and Tooltip2Seconds=500 are the raw values consumed by Lua, which divides by 1000 for slider values and by 100 for its label arguments. DragSpeed and PinchSpeed are 1.0 and Lua divides by 2 for sliders. Do not infer units from the API's name. |
| C2-OPTIONS-menu-09 | BINARY | UI-OPTIONS-CACHE-RESOLUTION | SyncResolutionOptionsCache returns zero values and copies committed fullscreen/mode/window-size/MSAA choices into cached choices. The getters read the cache; synchronization is not CommitResolutionOptions and does not itself apply a new display mode. This rule does not generalize every game-option sync side effect. |
| C2-OPTIONS-menu-10 | CORPUS | `game-dlc:UI_4K/Fonts/OptionsMenu.lua:202-209,350-391,1662-1664` | The show/cancel paths synchronize caches, but the hidden top-level UpdateOptionsDisplay does not first execute those paths. The profile must therefore initialize both committed and cached values before context execution. A profile may explicitly declare them equal; that is a fixture choice, not an observation of native startup. |
| C2-OPTIONS-menu-11 | CORPUS | `game-dlc:UI_4K/Fonts/OptionsMenu.lua:153-154,217-218,241-246,325,334,527-546,875-1430,1668-1695` | Cached setters, commits, defaults, ResetTutorial and change tests occur in later callbacks. During hidden initialization none may run merely because a control's value was set. For this frontier C3c needs getter/capability availability and callback registration; unsupported apply/reset operations must not silently write configuration or pretend to succeed. |
| C2-OPTIONS-menu-12 | UNKNOWN | MEASURE-C2C-OPTIONS-PROFILE | Record desktop metrics, actual client bounds, UIManager:GetResCount and every six-result mode tuple, selected index, AA mask and GPU-decode/leader capabilities in a later native session. Config files contain no authoritative ordered mode list. Until that capture, C3c must declare a separate test list/index or report this owner-profile field unavailable. |
| C2-OPTIONS-menu-13 | UNKNOWN | MEASURE-C2C-OPTIONS-CACHE | Record every getter below before hidden Options construction and after explicit cache synchronization, including SMTP empty/nonempty state without disclosing its secret. Cache startup/reload ordering, option validation/clamping and missing-field defaults need observation. Do not silently zero missing configuration fields. |
| C2-OPTIONS-menu-14 | UNKNOWN | MEASURE-C2C-OPTIONS-ADJACENT | The next unexecuted portion also uses GetVolumeKnobID/GetVolumeKnobValue, Locale.ToPercent, current/supported spoken languages and leader capability inputs. Audio INI percentages alone do not define the knob conversion. Reuse an existing contract where available; otherwise preserve a new provider diagnostic and measure it. This pass does not promise hidden Options completion by inventing these adjacent APIs. |

## Complete getter input table

All entries in this table are DATA rule 08 plus BINARY rule 03. `G` means
UserSettings.ini [GameSettings], `I` [InterfaceSettings], `A` [AutoSave], `T`
[TutorialSettings]; `D` means GraphicsSettingsDX11.ini [GraphicsDetailSettings],
`L` [LeaderheadSettings], `R` [UserSettings]. Getter names below are exact;
all have no arguments except IsAALevelSupported.

| OptionsManager member(s) | Type / fixture value | DATA field |
|---|---|---|
| IsAutoWorkersDontReplace_Cached | boolean false | G.AutoWorkersDontReplace=0 |
| IsAutoWorkersDontRemoveFeatures_Cached | boolean false | G.AutoWorkersDontRemoveFeatures=0 |
| IsNoCitizenWarning_Cached | boolean false | G.NoCitizenWarning=0 |
| IsNoRewardPopups_Cached | boolean false | G.NoRewardPopups=0 |
| IsNoTileRecommendations_Cached | boolean false | G.NoTileRecommendations=0 |
| IsCivilianYields_Cached | boolean false | G.CivilianYields=0 |
| IsNoBasicHelp_Cached | boolean false | G.NoBasicHelp=0 |
| GetSinglePlayerAutoEndTurnEnabled_Cached | boolean false | G.SinglePlayerAutoEndTurnEnabled=0 |
| GetMultiplayerAutoEndTurnEnabled_Cached | boolean false | G.MultiplayerAutoEndTurnEnabled=0 |
| GetQuickSelectionAdvanceEnabled_Cached | boolean false | G.QuickSelectionAdvance=0 |
| GetSinglePlayerQuickCombatEnabled_Cached | boolean true | G.SinglePlayerQuickCombatEnabled=1 |
| GetSinglePlayerQuickMovementEnabled_Cached | boolean true | G.SinglePlayerQuickMovementEnabled=1 |
| GetMultiplayerQuickCombatEnabled_Cached | boolean true | G.MultiplayerQuickCombatEnabled=1 |
| GetMultiplayerQuickMovementEnabled_Cached | boolean true | G.MultiplayerQuickMovementEnabled=1 |
| GetStraightZoom_Cached | boolean false | G.StraightZoom=0 |
| GetPolicyInfo_Cached | boolean false | G.PolicyInfo=0 |
| GetScoreList_Cached | boolean false | G.ScoreList=0 |
| GetMPScoreList_Cached | boolean true | G.MPScoreList=1 |
| GetEnableMapInertia_Cached | boolean true | G.EnableMapInertia=1 |
| GetSkipIntroVideo_Cached | boolean true | G.SkipIntroVideo=1 |
| GetAutoUIAssets_Cached | boolean true | I.AutoUIAssets=1 |
| GetSmallUIAssets_Cached | boolean false | I.SmallUIAssets=0 |
| GetAutoUnitCycle_Cached | boolean false | I.AutoUnitCycle=0 |
| GetTurnsBetweenAutosave_Cached | number 2 | A.TurnsBetweenAutosave |
| GetNumAutosavesKept_Cached | number 20 | A.NumAutosavesKept |
| GetBindMouseMode_Cached | number 0 | G.BindMouse |
| GetTutorialLevel_Cached | number 0 | T.TutorialLevel |
| GetTooltip1Seconds, GetTooltip1Seconds_Cached | number 150 | G.Tooltip1Seconds |
| GetTooltip2Seconds, GetTooltip2Seconds_Cached | number 500 | G.Tooltip2Seconds |
| GetDragSpeed, GetDragSpeed_Cached | number 1.0 | G.DragSpeed |
| GetPinchSpeed, GetPinchSpeed_Cached | number 1.0 | G.PinchSpeed |
| GetTurnNotifySteamInvite_Cached | boolean false | G.TurnNotifySteamInvite=0 |
| GetTurnNotifyEmail_Cached | boolean false | G.TurnNotifyEmail=0 |
| GetTurnNotifySmtpTLS_Cached | boolean false | G.TurnNotifySmtpTLS=0 |
| GetTurnNotifyEmailAddress_Cached | string "" | G.TurnNotifyEmailAddress |
| GetTurnNotifySmtpEmailAddress_Cached | string "" | G.TurnNotifySmtpEmailAddress |
| GetTurnNotifySmtpHost_Cached | string "" | G.TurnNotifySmtpHost |
| GetTurnNotifySmtpUsername_Cached | string "" | G.TurnNotifySmtpUsername |
| GetTurnNotifySmtpPort_Cached | number 0 | G.TurnNotifySmtpPort |
| GetLANNickName_Cached | string "" | G.LANNickName |
| GetTurnNotifySmtpPassword_Cached | string, rule 04; credential-presence input required | not established by plaintext INI |
| GetFullscreen_Cached | boolean false | R.FullScreen=0 |
| GetResolution_Cached | number 146 | R.FSResID |
| GetWindowResolution_Cached | two numbers 3840,2160 | R.WindowResX,WindowResY |
| GetAASamples_Cached | number 8 | R.MSAASamples |
| GetVSync_Cached | boolean true | R.WaitForVSync=1 |
| GetGPUTextureDecode_Cached | boolean true | L.UseGPUDecompress=1 |
| GetLeaderQuality_Cached | number 3 | L.LeaderQuality |
| GetHDStrategicView_Cached | boolean true | D.HDStrategicView=1 |
| GetMinimizeGrayTiles_Cached | boolean true | D.MinimizeGrayTiles=1 |
| GetFadeShadows_Cached | boolean false | D.FadeShadows=0 |
| GetOverlayLevel_Cached | number 2 | D.OverlayLevel |
| GetShadowLevel_Cached | number 3 | D.ShadowLevel |
| GetFOWLevel_Cached | number 3 | D.FOWLevel |
| GetTerrainDetailLevel_Cached | number 3 | D.TerrainDetailLevel |
| GetTerrainTessLevel_Cached | number 2 | D.TerrainTessLevel |
| GetTerrainShadowQuality_Cached | number 3 | D.TerrainShadowQuality |
| GetWaterQuality_Cached | number 2 | D.TerrainWaterQuality |
| GetTextureQuality_Cached | number 1 | D.TextureQuality |
| GetMaxResolution | two numbers from declared desktop | runtime/profile, rule 02 |
| IsAALevelSupported(samples), IsGPUTextureDecodeSupported | one boolean from capability input | runtime/profile, rule 05 |

The table covers every OptionsManager getter/capability read in the scanned
Options source, including conditional display reads. SyncGameOptionsCache,
SyncGraphicsOptionsCache, SyncResolutionOptionsCache, HasUserChangedResolution,
HasUserChangedGraphicsOptions and all Set*/Commit*/Reset* references belong
to the callback boundary in rule 11. No installed file is modified to supply
or validate this profile.

## C2f addendum — C3e-02 eager cache setter, 10 October 2026

C2-OPTIONS-menu-15 supersedes the all-setters-are-callback-only clause of rule
11 and the corresponding final paragraph above. Rule 16 narrows rule 04's
ambiguous "stored" wording to the **in-memory cached string**. No credential
value was inspected or recorded; this contract needs only absent/present state.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-OPTIONS-menu-15 | CORPUS | `game-dlc:UI_4K/Fonts/OptionsMenu.lua:841-866,1390-1404,1662-1664` | OptionsMenu_FrontEnd eagerly calls UpdateOptionsDisplay, then UpdateMultiplayerOptionsDisplay, then ValidateSmtpPassword. Equal truthy edit-box strings call SetTurnNotifySmtpPassword_Cached at 1394, including two empty strings because Lua treats empty string as true. Then label SetText, SetToolTipString and SetColorByName("Green_Chat") run at 1395-1397. Unequal strings skip the setter and use the mismatch text/tooltip and "Magenta_Chat" at 1400-1402. This is ordinary top-level Lua execution, not an edit callback caused by SetText. |
| C2-OPTIONS-menu-16 | BINARY | UI-C2F-OPTIONS-CACHE | SetTurnNotifySmtpPassword_Cached(string) replaces the in-memory cached option and returns zero Lua values. It does not persist, synchronize committed options, open a credential store, apply settings or emit a Lua event. GetTurnNotifySmtpPassword_Cached returns one empty string when that same cached string is empty, otherwise the public mask "*****". The setter is not a mask-aware no-op: the literal public mask is a nonempty input too. Keep this cache isolated; never inspect or log an owner's secret to initialize/test it. |
| C2-OPTIONS-menu-17 | BINARY | UI-C2F-TEXT-NAMED-COLOR | SetColorByName(name) is an EXE text-control method and returns zero Lua values. On the initialized label used here it resolves a named font-style palette, with global ColorAtlas lookup, applies the text palette and rebuilds text. It is not SetText, a numeric color parser or a provider notification. The two valid global names in rule 18 must work with the existing text/shadow rendering contract. This method was not explicitly covered by the prior C2 text contracts. |
| C2-OPTIONS-menu-18 | DATA | `game:Assets/UI/ColorAtlas.xml:39-40`, ColorSet.Name/Color0/Color1 | Green_Chat has Color0 RGBA bytes [80,200,80,255]; Magenta_Chat has [200,80,200,255]. Both have Color1 "Black,200", i.e. [0,0,0,200]. These are named palette layers, not the Colors database's floating components. |
| C2-OPTIONS-menu-19 | CORPUS | `game-dlc:UI_4K/Fonts/OptionsMenu.lua:698-855,1394`; inventory below | The eager cold-menu path reaches 59 distinct cached getter names across its conditional branches and exactly one cached setter name. GetSmallUIAssets_Cached is reached only when GetAutoUIAssets_Cached is false; the declared C3e profile reaches 58 getter names plus the setter. GetWindowResolution_Cached retains two results. Every other getter returns one value. No other cached setter is made eager by programmatic control updates. |
| C2-OPTIONS-menu-20 | UNKNOWN | MEASURE-C2F-OPTIONS | Later Astra: record getter arities/types and only empty/nonempty SMTP-mask state before/after hidden initialization; verify no commit/event occurs. Never capture setter arguments or any credential value. Owner cache initialization, mask round-trip effects on later explicit commits, unknown palette names/style overrides and uninitialized text controls remain outside this bounded contract. Do not execute commits to complete the hidden context. |

### Eager cached-member inventory

All line numbers below refer to the installed OptionsMenu.lua named in rule 19.
The table is CORPUS evidence for that rule; repeated calls are listed once.

| Exact member | Source line(s) |
|---|---|
| IsNoCitizenWarning_Cached | 705 |
| IsAutoWorkersDontReplace_Cached | 706 |
| IsAutoWorkersDontRemoveFeatures_Cached | 707 |
| IsNoRewardPopups_Cached | 708 |
| IsNoBasicHelp_Cached | 709 |
| IsNoTileRecommendations_Cached | 710 |
| IsCivilianYields_Cached | 711 |
| GetSinglePlayerAutoEndTurnEnabled_Cached | 712 |
| GetMultiplayerAutoEndTurnEnabled_Cached | 713 |
| GetQuickSelectionAdvanceEnabled_Cached | 714 |
| GetSinglePlayerQuickCombatEnabled_Cached | 718,729 |
| GetSinglePlayerQuickMovementEnabled_Cached | 719,730 |
| GetMultiplayerQuickCombatEnabled_Cached | 725,731 |
| GetMultiplayerQuickMovementEnabled_Cached | 726,732 |
| GetTooltip1Seconds_Cached | 735,787 |
| GetTooltip2Seconds_Cached | 736,788 |
| GetStraightZoom_Cached | 738 |
| GetPolicyInfo_Cached | 739 |
| GetAutoUnitCycle_Cached | 740 |
| GetScoreList_Cached | 741 |
| GetMPScoreList_Cached | 742 |
| GetTurnsBetweenAutosave_Cached | 744 |
| GetNumAutosavesKept_Cached | 745 |
| GetBindMouseMode_Cached | 746 |
| GetTutorialLevel_Cached | 748 |
| GetDragSpeed_Cached | 767,768 |
| GetPinchSpeed_Cached | 769,770 |
| GetAutoUIAssets_Cached | 772 |
| GetSmallUIAssets_Cached | 781 |
| GetEnableMapInertia_Cached | 784 |
| GetSkipIntroVideo_Cached | 785 |
| GetFullscreen_Cached | 800 |
| GetResolution_Cached | 805 |
| GetWindowResolution_Cached | 810 |
| GetAASamples_Cached | 812 |
| GetVSync_Cached | 815 |
| GetHDStrategicView_Cached | 816 |
| GetGPUTextureDecode_Cached | 817 |
| GetMinimizeGrayTiles_Cached | 823 |
| GetFadeShadows_Cached | 824 |
| GetLeaderQuality_Cached | 826 |
| GetOverlayLevel_Cached | 827 |
| GetShadowLevel_Cached | 828 |
| GetFOWLevel_Cached | 829 |
| GetTerrainDetailLevel_Cached | 830 |
| GetTerrainTessLevel_Cached | 831 |
| GetTerrainShadowQuality_Cached | 832 |
| GetWaterQuality_Cached | 833 |
| GetTextureQuality_Cached | 834 |
| GetTurnNotifySteamInvite_Cached | 842 |
| GetTurnNotifyEmail_Cached | 843 |
| GetTurnNotifyEmailAddress_Cached | 844 |
| GetTurnNotifySmtpEmailAddress_Cached | 845 |
| GetTurnNotifySmtpHost_Cached | 846 |
| GetTurnNotifySmtpPort_Cached | 847 |
| GetTurnNotifySmtpUsername_Cached | 848 |
| GetTurnNotifySmtpPassword_Cached | 849,850 |
| GetTurnNotifySmtpTLS_Cached | 851 |
| GetLANNickName_Cached | 853 |
| SetTurnNotifySmtpPassword_Cached | 1394 |


## C4e addendum

C4-OPTIONS adds 19 current getters with independent current-state inputs. The 83-read-member M2 inventory links every callsite to a bounded inherited rule or an explicit proposal. Cached resolution arity and SMTP masking remain unchanged; no live option state or cache equality is inferred.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.


## C4o addendum — named font palettes and MPList misses

[C4o named palettes](c4o-palette.md), UI-C4O-PALETTE, specifies context/skin/global palette priority and context-default fallback. An initialized text control's SetColorByName selects a complete ColorSet palette, not a single XML color or gameplay Colors row. Under the bounded unchanged owner registrations, MPList's White and COLOR_NEGATIVE_TEXT requests both select its default Beige_Black_Alpha. Existing Green_Chat/Magenta_Chat vectors are preserved. Dynamic registrations and pixels remain unmeasured.
