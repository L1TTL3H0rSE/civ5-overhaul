# C6-VIEW — provider family

ANALYST C6a. Entry, exit and the strategic-view provider surface. Reuse C4-STATE-05 and C4-MINIMAP lists; this does not replace the event framework.

Sources and area identities: `../c6a-provenance.md`, `../sv-source-profile.json`.
UNKNOWN proposals: `../c6a-unresolved.md`. Vectors are explicit stimuli and
expected bounded observations, not recorded native outcomes. File hashes in
vector expectations are DATA identities even when a neighboring rule is BINARY.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-VIEW-01 | BINARY | UI-C6-VIEW | ToggleStrategicView accepts zero arguments and returns zero results. Without a game view it is a no-op. With one, current mode 2 requests mode 1; every other current mode requests mode 2. Wrong arity diagnoses and returns zero results without toggling. No initial mode is asserted. |
| C6-VIEW-02 | CORPUS | CP MiniMapPanel.lua:103-106,647-655; CvGame.cpp CONTROL_TOGGLE_STRATEGIC_VIEW; DATA Controls row | The left-click button invokes global ToggleStrategicView. The hotkey tooltip derives from Controls.CONTROL_TOGGLE_STRATEGIC_VIEW; the pinned row is KB_F10 without Ctrl/Alt/Shift. The core control forwards to engine UI ToggleStrategicView. Do not hardcode a different binding or execute a gameplay command. |
| C6-VIEW-03 | BINARY | UI-C6-EVENT | The native StrategicViewStateChanged bridge pushes exactly two Lua booleans. Preserve both, including false; the second is consumed by EUI as showCityBanners. Lua-origin event argument conversion uses Lua truthiness (0 is true). This establishes payload shape, not load/transition ordering or multiplicity. |
| C6-VIEW-04 | CORPUS | CP MiniMapPanel.lua:110-129 | On strategic=true, disable ShowResources, alpha 0.5, use MainWorldButton/MainWorldButtonHL. On false, refresh ShowGrid from OptionsManager, enable ShowResources, alpha 1, use MainStrategicButton/MainStrategicButtonHL. Both branches update legend then options panel; inherited texture lookup rules apply. |
| C6-VIEW-05 | CORPUS | CP MiniMapPanel.lua:150-247,310-325,663-679 | Absent per-player map options lazily copy default options: SVIconMode=1, SVOverlayMode=1, SVShowFeatures=true, SVShowFOW=true; ordinary grid/yield/resources/trade/recommendations come from OptionsManager. Apply stored player values when present. The strategic stack hides outside strategic view. These tables are Lua lifetime state, not demonstrated save serialization. |
| C6-VIEW-06 | CORPUS | CP WorldView.lua:854-874; VP WorldView.lua:1202-1217 | On active-player change store the previous valid player strategic boolean, then restore the new valid player boolean through a toggle only if different; an absent entry is false. A player ID -1 is not stored/restored. CP uses player+1 keys, VP uses player keys; do not merge their internal tables. The visible result for valid boolean entries agrees. |
| C6-VIEW-07 | CORPUS | CP InGame.lua:1305-1313 | GameViewTypeChanged queries GetGameViewRenderType (rather than trusting its event argument): GAMEVIEW_NONE hides Controls.WorldViewControls and shows StagingRoom; other render types reverse those hides. Strategic rendering does not authorize skipping the unchanged WorldView Lua or its registered input handlers. |
| C6-VIEW-08 | UNKNOWN | MEASURE-C6-ENTRY | Record loaded default view, camera and option persistence across independent primary loads, view exits and active-player changes. INI StrategicView=0 is a disable-system flag, not a measured current view. |
| C6-VIEW-09 | UNKNOWN | MEASURE-C6-EVENTS | Record emitted/delivered mode-change and StrategicViewStateChanged sequence, second-flag producer meaning, reentrancy and initial event count. The GPU capture cannot establish this sequence. |
