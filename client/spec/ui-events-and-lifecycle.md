# C0 — UI events and lifecycle from the open corpus

ANALYST under mandate 14a. **DERIVED** below means a constraint visible in the
hashed text, not a measured client behavior. **UNKNOWN** means C2 must establish
the behavior before a 1:1 implementation relies on it. No game, engine, shader,
or binary was executed or analyzed in C0.

Evidence uses `root-id:relative/path:line`; root locations and original byte
hashes are in [corpus-manifest.json](corpus-manifest.json). Lines count physical
LFs; the builder normalizes CRCRLF/CRLF to one LF. The API index links every
event's callers, handler registrations, argument patterns and source files:
[ui-api-catalog.json](ui-api-catalog.json). XML links and possible overlay
collisions are in [ui-xml-catalog.json](ui-xml-catalog.json).

## Ownership comes before ordering

**DERIVED.** `CvLuaSupport.cpp` registers the Game/Map interfaces, Players/Teams,
enums and game object types; it also installs an embedded VP Lua environment
bridge. These remain **provided by gamecore**, even when UI Lua calls them.
Evidence: `vp-src:CvGameCoreDLL_Expansion2/Lua/CvLuaSupport.cpp:52`, `:63`, `:76`,
`:158`, `:243`, `:338`. The 591 additional CL1 bindings are the client-session
subset of that DLL workload, not 591 exe UI APIs. The source-registration union
and CL1 comparison are reference sections in the API JSON, not implementation
specifications for those bindings.

**DERIVED.** `InstanceManager`, `GenerationalInstanceManager`, `IconSupport`,
`CommonBehaviors`, EUI libraries and mod scripts supply Lua helpers themselves.
Their bodies must run unchanged; a client needs their underlying host services,
not native rewrites of those helpers. Evidence: `game-ui:InstanceManager.lua:4`,
`game-ui:CommonBehaviors.lua:45`, `game-dlc:UI_bc1/Core/EUI_core_library.lua:1`,
`game-dlc:UI_bc1/Core/EUI_context.lua:6`.

**UNKNOWN.** Absence from the scanned DLL registrations does not prove exe
ownership. An observed name can belong to a Lua include outside these roots, an
inactive compatibility branch, an older gamecore version, or a dynamically
constructed object. In particular, EUI contains compatibility paths for other
game variants. `provider_confidence`, unresolved receiver references, include
resolution gaps and the C2 list preserve this distinction.

## Context trees and the front end

**DERIVED.** The base FrontEnd XML declares child LuaContexts for LegalScreen,
MainMenu, FrontEndPopup, ExitConfirm and ContentSwitch. It contains the atlas
background control used by its Lua. Evidence:
`game-ui:FrontEnd/FrontEnd.xml:9`, `:10`, `:12`, `:13`, `:14`.

**DERIVED.** The base FrontEnd show/hide handler checks the command-line
invitation when called, conditionally queues LegalScreen, then
on the shown path sets the atlas texture/cursor and queues MainMenu. On the
hidden path it unloads that texture. These are source-local dependencies, not
proof of the duration or dispatch order of native popup operations. Evidence:
`game-ui:FrontEnd/FrontEnd.lua:5`, `:9`, `:12`, `:16`, `:18`, `:20`, `:23`.

**DERIVED.** The installed EUI and VPUI FrontEnd variants retain the show/hide
registration and MainMenu queue request. The EUI variant does not issue the
base LegalScreen queue request in executable Lua. Evidence:
`game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:6`, `:21`, `:26`;
`game-dlc:VPUI/FrontEnd/FrontEnd.lua:6`, `:21`, `:26`.

**UNKNOWN.** The source trees do not determine which same-named FrontEnd Lua/XML
wins, whether XML children load eagerly while hidden, when the paired Lua runs
relative to child construction, or when the first show/hide notification occurs.
Same-stem attachments and filename matches in the catalog are candidates.
The native VFS, DLC activation and mod precedence are not executed here.

## Loading and in-game initialization

**DERIVED.** The base LoadScreen registers ShowHide and InputHandler, subscribes
to `Events.SequenceGameInitComplete`, and has a user-activation path that fires
`Events.LoadScreenClose`. Its show/hide path can emit the DawnOfMan show/hide
events. Evidence: `game-ui:FrontEnd/LoadScreen.lua:7`, `:14`, `:20`, `:29`,
`:99`, `:114`, `:125`, `:132`, `:168`.

**DERIVED.** Expansion2 InGame XML declares managers for yields, plot help,
resource icons, world anchors, unit flags and city banners, then the world/city
views and many initially hidden screens. It also declares TopPanel, GameMenu,
PlayerChange and ContentSwitch. Declaration order and Hidden attributes are
recorded, with no claim that they equal native execution order. Evidence:
`game-dlc:Expansion2/UI/InGame/InGame.xml:4`, `:7`, `:11`, `:17`, `:18`, `:22`,
`:59`, `:72`, `:74`, `:75`, `:76`.

**DERIVED.** The selected mods declare InGameUIAddin entry points, including VP
corporations/vassalage/antiquities screens, Squads, YnAEMP in-game scripts,
InfoAddictInit and IGE_Loader. The `.modinfo` entries, VFS import flags and
candidate targets are catalogued separately from XML child contexts. Evidence:
`mod-1:(2) Vox Populi (v 17).modinfo:1667`, `:1683`;
`mod-4:(4a) Squads for VP (v 1).modinfo:54`;
`mod-6:Gedemon's YnAEMP (v 25).modinfo:171`;
`mod-7:InfoAddict (v 22).modinfo:74`;
`mod-8:Ingame Editor (v 39).modinfo:148`.

**UNKNOWN.** `SequenceGameInitComplete` is a consumed milestone, not evidence
of a total sequence among DLL initialization, context creation, addin loading,
active-player assignment, the first dirty notification and LoadScreenClose.
Save loading, starting a new game, hotseat and network joining may differ.

## Handler shapes, input and updates

| API / callback | DERIVED usage constraint | UNKNOWN for C2 |
|---|---|---|
| `ContextPtr:SetShowHideHandler` | Handlers commonly accept two parameters, named hide and initialization flags; the scripts branch on them. Example: `game-ui:InGame/Popups/TechAwardPopup.lua:127`, `:139`. | Initial flag values, synchronous/reentrant delivery, hidden-parent propagation and repeated SetHide behavior. |
| `ContextPtr:SetInputHandler` | Common shape `(uiMsg, wParam, lParam)`; scripts compare the message with KeyEvents/MouseEvents and the key with Keys. Example: `game-ui:FrontEnd/LoadScreen.lua:114`, `:125`. | Numeric constants, key repeat, focus, capture, propagation and the native meaning of the handler's return value. |
| `Controls.*:RegisterCallback` | Mouse event constant plus function reference/closure; callbacks can read values set through SetVoid1/SetVoid2/SetVoids. Per-site signatures are in the callback shards. | Exact argument order/type for every control/event combination; callback retention, clearing and mutation while dispatching. |
| `ContextPtr:SetUpdate`, `ClearUpdate` | A callback is installed/removed; update functions use a delta in arithmetic. `game-ui:InGame/PlotHelpManager.lua:109`; the arithmetic use in CommonBehaviors is also catalogued. | Clock units/rate, pause/focus effects, first delta, update order and teardown behavior. Names suggesting seconds do not calibrate a clock. |
| `ContextPtr:SetShutdown` | EUI installs a shutdown callback. `game-dlc:UI_bc1/Core/EUI_context.lua:21`. | Callback order relative to controls, handlers, userdata and gamecore destruction; whether it runs on every failure path. |

**DERIVED.** Expansion2 InGame routes messages through interface-mode handler
tables and registers one context input handler; it also binds keyboard and
pointer event constants. Evidence:
`game-dlc:Expansion2/UI/InGame/InGame.lua:62`, `:130`, `:132`, `:306`.
**UNKNOWN:** the framework's hit testing and message traversal are not specified
by those routing tables.

## Turn and dirty events

**DERIVED.** InGame subscribes to `ActivePlayerTurnEnd`,
`ActivePlayerTurnStart`, `GameplaySetActivePlayer`, `UnitSelectionChanged` and
`InterfaceModeChanged`. ProductionPopup independently subscribes to city,
game-data and unit dirty events. Evidence:
`game-dlc:Expansion2/UI/InGame/InGame.lua:855`, `:863`, `:874`, `:887`, `:901`;
`game-dlc:Expansion2/UI/InGame/Popups/ProductionPopup.lua:1098`, `:1099`,
`:1100`, `:1101`, `:1102`.

**UNKNOWN.** This proves subscriptions, not an order of turn-start, selection,
dirty and popup notifications. It does not prove coalescing, exactly-once
delivery, event queue draining, thread affinity or that a handler sees the
pre-change versus post-change game state. C2 needs separate new-game, loaded
game, popup-open, active-player-change and teardown traces.

## Popup requests and acknowledgements

The following graph separates the source-local requests from the unknown
native transitions. It is not a measured event trace.

```mermaid
flowchart TD
    A[Lua UI.AddPopup or another producer] -->|UNKNOWN dispatch timing| B[Events.SerialEventGameMessagePopup]
    B -->|DERIVED handler registration| C[OnPopup receives popupInfo]
    C -->|DERIVED in TechAwardPopup| D[UIManager.QueuePopup context and priority]
    D -->|UNKNOWN visibility scheduling| E[ShowHideHandler]
    E -->|DERIVED shown branch| F[Turn timer semaphore increment and PopupShown]
    G[Close or input path] -->|DERIVED request| H[UIManager.DequeuePopup]
    H -->|UNKNOWN visibility scheduling| E
    E -->|DERIVED hidden branch| I[Semaphore decrement and PopupProcessed.CallImmediate]
```

**DERIVED.** TechAwardPopup receives a popupInfo object, filters it, requests a
queue slot with `PopupPriority.TechAward`, and has a dequeue path. Its non-init
show/hide branches issue the turn-timer and popup acknowledgement calls shown
above. Evidence: `game-ui:InGame/Popups/TechAwardPopup.lua:27`, `:48`, `:50`,
`:107`, `:127`, `:131`, `:132`, `:134`, `:135`.

**DERIVED.** This is not a universal implementation pattern. Expansion2
ProductionPopup has its own OnPopup/show-hide paths and emits
`LuaEvents.ProductionPopup`; its handler is a separate consumer of
SerialEventGameMessagePopup. Evidence:
`game-dlc:Expansion2/UI/InGame/Popups/ProductionPopup.lua:1042`, `:1085`,
`:1483`, `:1487`, `:1489`, `:1492`.

**UNKNOWN.** Queue priority comparison, ties, duplicate queue requests, nested
popups, input blocking, queue cancellation, and the actual synchrony of
CallImmediate all require C2. The semaphore calls imply paired caller intent;
they do not establish the native semaphore's overflow/underflow or pause rules.

## Event channels and sound

**DERIVED.** Each `Events.X` entry separates Add/Remove, direct Lua fire,
Call/CallImmediate and ordinary references. Each Add records the registering
file and named/anonymous handler. An event with handlers and no Lua fire has
an **UNKNOWN external producer**: native code or Lua outside this corpus.
An observed Lua fire does not exclude a native producer of the same event.

**DERIVED.** `LuaEvents` is a separate Lua-to-Lua usage surface, including
production and EUI/mod communication. `GameEvents` has its own bridge category;
the catalog does not relabel gameplay hooks as UI-rendering operations.
**UNKNOWN:** cross-context isolation, payload identity/lifetime, handler order,
mutation during dispatch, exceptions and teardown cleanup for all channels.

**DERIVED.** Audio is also requested through Events, for example
`Events.AudioPlay2DSound` after a purchase. Evidence:
`game-dlc:Expansion2/UI/InGame/Popups/ProductionPopup.lua:151`, `:153`.
**UNKNOWN:** sound lookup, concurrency, cancellation, returned handle/value and
whether event delivery is immediate. Literal sound identifiers are evidence of
requests, not audio assets or playback tests.

## EUI and VP replacement surface

**DERIVED.** `UI_bc1` supplies UI families for CityBanners, CityStatePopup,
CityView/production, GameSetup, LeaderHead, MiniMap, NotificationPanel, Options,
PlotHelp, TechTree, TopPanel, UnitFlagManager and UnitPanel, plus shared Core and
ToolTips. These are installed text variants, not proof of active selection.

**DERIVED.** VP's `(3a)` compatibility package contains matching Lua/XML
overrides for CityBannerManager, CityStateDiploPopup, CityView (including the
small XML), DiploCorner, LeaderHeadRoot, LoadScreen, NotificationPanel,
SocialPolicyPopup, UnitFlagManager and UnitPanel (including the small XML).
It also supplies ImprovedTechTree, ImprovedTopPanel, HappinessInfo,
MonopoliesInfo and shared EUI/tooltip/icon helpers. Exact file names and VFS
declarations are in the manifest and load-structure shards; no script bodies
are copied. Example evidence: `mod-2:LUA/CityView.lua:1`,
`mod-2:LUA/EUI_core_library.lua:1`, `mod-2:ImprovedTechTree/TechTree.xml:2`.

**DERIVED.** EUI_utilities can load the shared EUI_context through a context
lookup; that context includes the core and tooltip libraries and installs a
shutdown callback. Evidence: `game-dlc:UI_bc1/Core/EUI_utilities.lua:11`, `:14`;
`game-dlc:UI_bc1/Core/EUI_context.lua:6`, `:7`, `:21`.

**UNKNOWN.** A basename collision is a replacement candidate, not a proven
overlay order or a statement that every base file is replaced. Mod activation,
VFS flags, DLC packaging, inherited XML and includes can choose different
variants. C0 deliberately inventories all selected copies, including dormant
branches. Missing include targets must be resolved from authorized open sources
before concluding that a missing helper belongs in the native framework.

**DERIVED.** Four installed EUI XML files have an XML declaration and no root
element: `game-dlc:UI_bc1/CityView/ProductionPopup.xml:1`,
`game-dlc:UI_bc1/NotificationPanel/DiploList.xml:1`,
`game-dlc:UI_bc1/PlotHelp/PlotHelpText.xml:1`,
`game-dlc:UI_bc1/TechTree/TechPopup.xml:1`. Their complete files are 38 bytes
each in this manifest. **UNKNOWN:** whether resolving such an overlay suppresses
a base context, falls back, or still attaches a Lua file. A strict XML parser
rejects them, so rejection cannot be assumed compatible with the original
loader. The XML catalog keeps these cases explicitly.

## Owner's scaling launcher as a textual source

**DERIVED from launcher documentation, not independently measured.** The
launcher describes clip rectangles in layout units, shader pixel coordinates
divided by scale, a screen-size/projection adjustment, client mouse-coordinate
scaling, and higher-resolution glyph pages under UI_4K. It also describes the
OptionsMenu overlay used for the scale slider. Evidence:
`launcher:civ5_uiscale.pyw:15`, `:18`, `:21`, `:23`, `:27`, `:338`, `:357`,
`:365`, `:524`.

**UNKNOWN.** These descriptions do not establish original shader blending,
sampling, text metrics, glyph placement, pixel-center conventions or all
rounding boundaries. They identify constraints for the owner's current visual
target. C2 must distinguish logical UI units, real pixels and glyph-atlas
resolution; C0 did not inspect shader bytecode, run the launcher or alter it.

The ordered C2 questions are in [ui-unknowns.md](ui-unknowns.md). Static source
dependencies are not acceptance evidence for visual or lifecycle parity.
