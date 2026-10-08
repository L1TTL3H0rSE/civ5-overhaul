# U1 UI inventory - 2026-10-09

Fix 2: **NEEDS_SCREENSHOT**. No UI file or UI preference was changed.

Installed manifests and the last activation database were read without starting the game. Enabled/Activated describes this cached last session, not a new live observation.

- MODS root: `C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS`
- DLC root: `Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V\Assets\DLC`
- Activation database: `C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\cache\Civ5ModsDatabase.db`
- Database SHA-256: `6854b65ea61807e724121591bbea605b172cf5cdaaf3f6e8d01898443d2b8dbd`

## Every installed InGameUIAddin

Paths below are relative to the MODS root. No addins are inferred from a mod name.

### (1) Community Patch

Version 151; Enabled/Activated: `(1, 1)`.

- `(1) Community Patch/Core Files/New Lua/Destination.lua`
- `(1) Community Patch/Core Files/New Lua/GlobalCityBombardRange.lua`
- `(1) Community Patch/Core Files/New UI/EventChoicePopup.lua`
- `(1) Community Patch/Core Files/New UI/EventPopup.lua`
- `(1) Community Patch/Core Files/New UI/EventChoicePopupCity.lua`
- `(1) Community Patch/Core Files/New UI/CityEventPopup.lua`
- `(1) Community Patch/Core Files/New UI/EventOverview.xml`
- `(1) Community Patch/Core Files/New UI/EspionageChoicePopup.lua`
- `(1) Community Patch/Core Files/New UI/CameraView.xml`

### (2) Vox Populi

Version 17; Enabled/Activated: `(1, 1)`.

- `(2) Vox Populi/Core Files/New Lua/CBP_IncaFunctions.lua`
- `(2) Vox Populi/Core Files/New Lua/GlobalArchaeologistDigSites.lua`
- `(2) Vox Populi/Core Files/New UI/CorporationsOverview.xml`
- `(2) Vox Populi/Core Files/New UI/OverlayAntiquities.xml`
- `(2) Vox Populi/Core Files/New UI/OverlayAntiquities_MiniMapOverlayHook.lua`
- `(2) Vox Populi/Core Files/New UI/RandomVCPopup.xml`
- `(2) Vox Populi/Core Files/New UI/VassalageOverview.xml`

### (3a) VP - EUI Compatibility Files

Version 1; Enabled/Activated: `(1, 1)`.

No InGameUIAddin.

### (3b) 43 Civs Community Patch

Version 1; Enabled/Activated: `(1, 1)`.

No InGameUIAddin.

### (4a) Squads for VP

Version 1; Enabled/Activated: `(1, 1)`.

- `(4a) Squads for VP/UI/Squads.xml`

### (5) Modpack Maker for VP

Version 1; Enabled/Activated: `(1, 1)`.

- `(5) Modpack Maker for VP/ModpackMaker.lua`

### Gedemon's YnAEMP v25

Version 25; Enabled/Activated: `(1, 1)`.

- `Gedemon's YnAEMP v25/LUA/YnaemInGame.lua`
- `Gedemon's YnAEMP v25/LUA/ShareData.lua`

### InfoAddict (v 22)

Version 22; Enabled/Activated: `(1, 1)`.

- `InfoAddict (v 22)/Lua/InfoAddictInit.lua`

### Ingame Editor (v 39)

Version 39; Enabled/Activated: `(0, 0)`.

- `Ingame Editor (v 39)/IGE_Loader.lua`

### Yet not another map pack

Version 22; Enabled/Activated: `(0, 0)`.

- `Yet not another map pack/LUA/YnaemInGame.lua`
- `Yet not another map pack/LUA/ShareData.lua`

## Ranking contexts and load paths

| Context / source path | What it renders and how it is loaded | Disposition |
|---|---|---|
| MODS `(3a) VP - EUI Compatibility Files/LUA/NotificationPanel.lua` + `.xml` | `UpdateCivListNow` writes scores and sorts the CivPanel ribbon by team/player score; imported VFS replacement of the NotificationPanel context. `CivRibbon` in EUI user data controls it. | Keep the VP/EUI implementation. |
| DLC `UI_bc1/NotificationPanel/NotificationPanel.lua` + `.xml` | Same CivPanel ribbon in the EUI base skin. VP compatibility supplies the replacement under the same virtual name. | Two files alone do not establish two live contexts. |
| MODS `(1) Community Patch/Core Files/Overrides/MPList.lua` | `MPListSort` compares scores. `UpdateOptions` (lines 548-553) reads `OptionsManager.GetScoreList()` / `GetMPScoreList()`. `LuaEvents.ShowScoreList` also changes visibility. | Strong second HUD candidate; itself a CP override, not InfoAddict. Requires screenshot. |
| DLC `UI_bc1/NotificationPanel/WorldView.xml` and MODS `(1) Community Patch/Core Files/Overrides/WorldView.xml` | Both define the single logical `WorldView/MPList` context, initially hidden; inherited base/Expansion2 MPList XML supplies right-side rows. | VFS precedence is not evidence of duplicate instances. |
| DLC `UI_bc1/NotificationPanel/DiploList.lua` + `.xml`, reached from `DiploCorner.xml` (also overridden by `(3a)/LUA/DiploCorner.xml`) | EUI Lua is a short redirect to `BUTTONPOPUP_DIPLOMATIC_OVERVIEW`; it immediately hides itself. | Not a persistent score ribbon in this installed implementation. |
| MODS `InfoAddict (v 22)/Lua/InfoAddictInit.lua` -> `InfoAddictScreen`; `XML/InfoAddictScreen.xml` -> `Lua/InfoAddictFactBook.lua` + `XML/InfoAddictFactBook.xml` | FactBook has sortable metric rankings, including military power/score. Parent is a centered 990x653 modal, explicitly hidden at init; FactBook child also starts hidden. | Candidate only if screenshot is inside InfoAddict. No evidence of an always-on right HUD. |
| MODS `InfoAddict (v 22)/Lua/InfoAddictHistoricalData.lua`, `InfoAddictCivRelations.lua`, `InfoAddictOptions.lua` | Other children of the same hidden centered screen: historical graphs, relations, options. `InfoAddictDataManager.lua` collects score/power data; it is not a second HUD. `InfoAddictHooks.lua` adds dropdown/diplomacy buttons that open the modal. | Do not disable InfoAddict speculatively. |
| MODS `(2) Vox Populi/Core Files/Overrides/DiploRelationships.lua`, `VictoryProgress.lua`, `WhosWinningPopup.lua` | Score/ranking rows in diplomatic overview, victory progress and a ranked-civilizations popup. Replacements of their built-in contexts, not addins. | Secondary candidates if the screenshot shows an open overview/popup. |
| MODS `(1) Community Patch/Core Files/Overrides/Demographics.lua` and `(2) Vox Populi/Core Files/Overrides/Demographics.lua` | Demographic metrics/ranks in their overview, not an always-on civ ribbon. | Not identified as the duplicate. |
| MODS `(4a) Squads for VP/UI/Squads.xml` + `.lua` | Centered unit/squad management panel and unit lists. No civ score/power ranking renderer found. | Excluded by code. |
| MODS `(5) Modpack Maker for VP/ModpackMaker.lua` | Database/mod export code; no ranking HUD or child ranking context. | Excluded by code. |
| MODS `Ingame Editor (v 39)/IGE_Loader.lua` -> `IGE_Window.xml` -> `BulkUI/IGE_NotificationPanel.xml`, `Panels/IGE_PlayersPanel.lua` | Editor panels; no score-ranking HUD found. Cached Enabled/Activated is 0/0. | Inactive; not evidence for this pair. |
| DLC `VPUI/VPUI_0.Civ5Pkg`, `_1.Civ5Pkg`, `_2.Civ5Pkg` | Skin directories Core, FrontEnd, GameSetup; files are Highlights, ContentSwitch, EULA, FrontEnd and LoadScreen. No in-game ranking context exists here. | Excluded by contents. |

CP/VP manifests also name `LUA/DiploList.lua`, `LUA/NotificationPanel.lua` and `LUA/NotificationPanel.xml`, but those paths are absent in their installed directories (the EUI installation layout). They are not extra on-disk renderers. Neither YnAEMP version has a score-list context. `(3b)` is a DLL package and was not changed. `UI_4K` was not edited.

## Why there is no speculative patch

The strongest candidate pair is VP/EUI CivPanel + MPList. The code does not prove these are the two panels the owner saw, and both present implementations belong to the VP/CP installation. The two NotificationPanel files are overrides of the same context, not two independent InGameUIAddins. InfoAddict is not established as a second persistent HUD.

Owner evidence needed: one full in-game screenshot with both lists visible, including their titles, icons, buttons and the surrounding right edge; state whether this is single-player/hotseat/network multiplayer and whether an overview is open. Show the current Civ Ribbon / score-list options if possible. Then match the visual controls before selecting which option or guard to change.
