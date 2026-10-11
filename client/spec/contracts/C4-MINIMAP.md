# C4-MINIMAP — frame metadata and the map-rendering boundary

ANALYST C4a; provider family. The rendered minimap image is the map line;
its surrounding screen controls are M2. Existing texture/control geometry
contracts apply where already established.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-MINIMAP-01 | CORPUS | CP MiniMapPanel.lua:86-92 | The context subscribes to MinimapTextureBroadcastEvent before requesting UI:RequestMinimapBroadcast. Its handler takes uiHandle,width,height,paddingX, assigns the handle and sets Minimap size to width,height. This consumer ignores paddingX; that does not remove the native argument. |
| C4-MINIMAP-02 | BINARY | UI-C4A-MINIMAP-REQUEST | UI.RequestMinimapBroadcast invokes the native broadcast-request path and returns zero Lua results. The examined path packages existing minimap metadata. This does not establish immediate delivery, a valid handle before map creation or its ownership lifetime. |
| C4-MINIMAP-03 | BINARY | UI-C4A-STRATEGIC-LISTS | GetStrategicViewOverlays returns a new 1-based table of nine localization keys, in order: NONE, CULTURE, PASSABLE_TERRAIN, UNIT_CULTURE, UNIT_TYPE, UNIT_DOMAIN, UNIT_COMBAT_TYPE, TRADE_ROUTES, RESOURCES, each prefixed TXT_KEY_SV_OVERLAY_. GetStrategicViewIconSettings returns five keys prefixed TXT_KEY_SV_ICONS_: ALL, NONE, UNITS, RESOURCES, IMPROVEMENTS. These functions return keys, not localized display strings. |
| C4-MINIMAP-04 | CORPUS | CP MiniMapPanel.lua:7-9,62-79,95-129,676-679 | The lists populate pulldowns; strategic-view change updates toggle art/tooltip, legend and options. LuaEvents.MiniMapOverlayAddin can replace/add Lua callbacks. A populated pulldown is a screen UI dependency even when strategic terrain rendering is outside M2. |
| C4-MINIMAP-05 | CORPUS | CP MiniMapPanel.xml; m2-hud-controls.json | The Minimap drawing content is map-owned. MiniMapGrid, ImageBottom, trim/buttons and their adornments are screen HUD. A full rectangular minimap exclusion must not remove frame pixels that overlap content bounds. Use the predeclared draw-control ownership. |
| C4-MINIMAP-06 | CORPUS | CP MiniMapPanel.lua:695-706; nine mod descriptors | MiniMapOverlayAddin has its own entrypoint enumeration route, separate from the LuaEvents addon notification. The declared nine-mod descriptors have no such entrypoint, while VP's OverlayAntiquities hook is an InGameUIAddin and can emit LuaEvents. Do not equate the two registries. |
| C4-MINIMAP-07 | UNKNOWN | MEASURE-C4A-MINIMAP | Capture actual handle token, dimensions/padding, emission/delivery order, updates and lifetime across context destruction. Do not use the XML's 320x190 as a measured T128 event payload or fabricate a successful texture handle. |
| C4-MINIMAP-08 | UNKNOWN | MEASURE-C4A-COMPOSITE; MEASURE-C4A-REGIONS | Verify frame draw support and compositing against independent world pixels. Terrain content is outside the region set, but translucent frame treatment still needs a valid compositing reference. |
| C4-MINIMAP-09 | BINARY | UI-C4A-MINIMAP-PAYLOAD | The native MinimapTextureBroadcastEvent delivery pushes exactly four Lua numbers in consumer order: handle token, width, height, paddingX. The first three are unsigned 32-bit values converted through the number push route; paddingX uses the signed integer push route (Lua 5.1 still reports type number). Values with the unsigned high bit set remain nonnegative. The handle is an opaque numeric resource token, not a client pointer or a fabricated Lua table. Actual T128 values and lifetime remain rule 07. |


## C4c addendum

C4-PROVIDERS-08 resolves the reached colon form UI:RequestMinimapBroadcast(): zero Lua results, request from cached EXE metadata, no direct core query or new texture allocation in this wrapper. It does not close resource production/lifetime, cold-cache contents or event delivery timing. CL4-MINIMAP and MEASURE-C4C-PHASE retain those gates.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).
