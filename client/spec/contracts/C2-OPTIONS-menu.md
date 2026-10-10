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
