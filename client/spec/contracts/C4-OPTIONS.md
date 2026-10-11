# C4-OPTIONS — C4e current option reads

Provider family. Each vector supplies explicit native option state. Neither
the persisted INI nor the M1 fixture proves the owner's loaded in-memory
state. The full in-game getter inventory is `../c4e-options-inventory.json`.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-OPTIONS-01 | BINARY | UI-C4E-OPTIONS | Each of GetResourceOn, GetShowTradeOn, GetGridOn, GetYieldOn, GetHideTouchHelp, GetPolicyInfo, GetScoreList, GetMPScoreList, GetSmallUIAssets, GetAutoUnitCycle, IsNoBasicHelp, IsNoCitizenWarning, IsNoTileRecommendations and IsCivilianYields reads its own current native option flag and returns exactly one boolean. False is a present value. These are callable functions before the HUD captures them. They do not synchronize a cache, commit options, emit a game event or query the core. |
| C4-OPTIONS-02 | BINARY | UI-C4E-OPTIONS | GetFullscreen returns one boolean from the current display option. GetTooltip1Seconds and GetTooltip2Seconds each return one numeric integer from their respective stored unsigned option value. GetDragSpeed and GetPinchSpeed each return the stored float32 widened to one Lua number. These five current getters are separate from their _Cached counterparts; reading them performs no conversion to seconds, slider fractions or physical UI dimensions. |
| C4-OPTIONS-03 | CORPUS | mods/(1) Community Patch/Core Files/Overrides/MiniMapPanel.lua:150-163,176-218; game/Assets/UI/InGame/ResourceIconManager.lua:14; mods/(3a) VP - EUI Compatibility Files/ImprovedTopPanel/TopPanel.lua:3109-3134 | Initial map defaults read current options. MiniMap's later ApplyMapOptions compares current values with the per-player Lua values, may write _Cached setters, and calls CommitGameOptions(true) only when changed. Getter availability does not make those later operations no-ops or authorize replacing the current values with false to avoid that branch. |
| C4-OPTIONS-04 | CORPUS | c4e-options-inventory.json; C2-OPTIONS-menu-03–20 | Reuse the existing cached-getter, capability, desktop-resolution and SMTP-mask contracts for every inventoried covered member. Preserve GetWindowResolution_Cached's two results and credential masking. The new current flags do not replace the menu cache. HasUserChangedGraphicsOptions/HasUserChangedResolution and remaining setters/sync/commit operations retain their separately recorded callback boundary. |
| C4-OPTIONS-05 | UNKNOWN | MEASURE-C4E-OPTIONS; C2-OPTIONS-menu-12/13 | Capture current and cached nonsecret values before in-game construction, after option synchronization and at the accepted frame. Record option events and whether the source invokes CommitGameOptions(true). Do not infer missing defaults or cache equality from a persisted file; do not log SMTP credentials. Later option application/validation and capability changes are not resolved by current-getter vectors. |

Vectors include at least three supplied-state cases per newly examined
getter, including false/true or distinct numeric values. They validate the
mapping and result shape, not the live owner profile or writes to settings.
