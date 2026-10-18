# M2 engine events — partial order, never a guessed replay

ANALYST C4a. **The engine-fired total sequence is UNKNOWN.** Static analysis
resolves bounded transport and several source ordering requirements. CL0's
Lua log and CL1 counters are not an emission/delivery trace. The 1,614 source
sites in `m2-event-callsites.json` include subscriptions, Lua-origin calls and
later handlers; their source-line order must not become a synthetic native
event schedule.

## Known ordering constraints

| Step/edge | Provenance | Meaning |
|---|---|---|
| World-view graphics init → GameplaySetActivePlayer(active,-1) → SetupGraphical(players 0..63) unit/city events → camera to capital | BINARY: C5P-LOAD-01 (c5p-event-producers.md) | One load emission, queued; its place relative to SequenceGameInitComplete is UNKNOWN |
| Core environment ready before in-game Lua reads Game/Players/Map | CORPUS: CvLuaSupport.cpp:50-83; BINARY: existing C2-GAMECORE-exposure | Registration/exposure prerequisite; no fabricated menu Game table |
| Child controls and eager contexts → paired Lua → init show/hide | BINARY: existing C2-LOAD-02, C2-LIFETIME | Hidden does not defer; explicit DeferLoad does |
| Each EUI panel chunk subscribes → its SequenceGameInitComplete callback | CORPUS: TopPanel.lua:12; NotificationPanel.lua:11; UnitPanel.lua:10 | All three large initialization bodies wait for delivery; their cross-context delivery order is UNKNOWN |
| NotificationAdded/Removed subscriptions → explicit OnSetActivePlayer → UI.RebroadcastNotifications | CORPUS: EUI NotificationPanel.lua:613,712,1666-1678,1846 | Local order within that panel's init callback |
| Rebroadcast → eligible notification marked pending → later core Notifications.Update checks | CORPUS: CvDllPlayer.cpp:436-438; CvNotifications.cpp:151-197,454-471 | Rebroadcast itself does not call AddNotification immediately |
| Core AddNotification callback → EXE event delivery → EUI button/stack updates | CORPUS: CvNotifications.cpp:177; EUI NotificationPanel.lua:613 onward; native translation/order UNKNOWN | Do not omit core→client callbacks because the Lua queries work |
| Notification UpdateCivList request → ContextPtr:SetUpdate → UpdateCivListNow | CORPUS: EUI NotificationPanel.lua:1652-1661 | Scheduling a callback is not completing layout at registration |
| TopPanel SetActivePlayer → options/dirty state → SetUpdate callback → UpdateTopPanelNow | CORPUS: EUI TopPanel.lua:3109-3167 | Frame callback reads core and fills labels/bars; clock also advances |
| UnitPanel initialization/options → scheduled display update; context SetHide(false) | CORPUS: EUI UnitPanel.lua:2119,2334-2346,2436 | XML Hidden=1 is not the final HUD visibility |
| MinimapTextureBroadcastEvent.Add → UI:RequestMinimapBroadcast | CORPUS: CP MiniMapPanel.lua:86-92 | Native request returns zero Lua results; actual emission/delivery timing remains UNKNOWN |
| ActionInfoPanel event subscriptions → explicit OnEndTurnDirty | CORPUS: CP ActionInfoPanel.lua:656-666 | Initial label computation need not wait for an engine dirty event |
| InfoCorner active-player handler → Lua-origin OpenInfoCorner(None or saved per-player choice) | CORPUS: base InfoCorner.lua:72-95 | This emission is produced by Lua; not a separate assumed engine load event |
| LoadScreenClose delivery → InfoAddict button placement / Squads name initialization | CORPUS: InfoAddictHooks.lua:61; SquadNames.lua:53 | A load-screen event can change HUD decorations after the main init callback |

SequenceGameInitComplete also initializes hidden TechTree/CityView and
world-line CityBannerManager/PlotHelpManager, tutorial support and YnAEMP.
Their handlers must execute under the same source profile. Excluding their
pixels does not permit withholding the event from those contexts.

## Event and payload frontier

The consumer signature is evidence of what the Lua reads, **not proof of the
native event's complete arity**. Only the specifically resolved native arity
below is normative. Extra arguments may be ignored by a Lua function.

| Event | Consumer demand / payload frontier | Native status |
|---|---|---|
| SequenceGameInitComplete | EUI callbacks consume no arguments | BINARY UI-C4A-INIT-EVENT: zero-payload bridge; ordinary Call queues, CallImmediate dispatches synchronously; producer timing/cross-context order UNKNOWN |
| LoadScreenClose | Native delivery consumes no payload | BINARY UI-C4A-LOADSCREEN-EVENT: zero arguments, Call queued / CallImmediate synchronous; order relative to first HUD frame and init event UNKNOWN |
| GameplaySetActivePlayer | Active and previous player IDs consumed by InfoCorner/MiniMap; EUI may query Game.GetActivePlayer instead | BINARY C5P-LOAD-01: first load posts exactly one (Game.GetActivePlayer(), -1) from the world-view graphics initialization, queued before every player's SetupGraphical unit/city events (CL16 interim [0,-1] CONFIRMED). Later changes: PublishActivePlayer(new,old) → (new,old) (C5P-LOAD-03). Order relative to SequenceGameInitComplete/LoadScreenClose/context shows UNKNOWN (C5P-LOAD-02, virtual dispatch); LoadScreenClose has no native queued producer |
| SerialEventGameDataDirty / SerialEventTurnTimerDirty / SerialEventCityInfoDirty / SerialEventScoreDirty | Used as refresh triggers; several consumers ignore arguments | UNKNOWN first-load emissions and arities; do not assume zero because callback has no parameters |
| SerialEventEndTurnDirty / EndTurnBlockingChanged / ActivePlayerTurnEnd / RemotePlayerTurnEnd | Refresh/blocking state consumers in ActionInfoPanel | UNKNOWN loaded-save timing and payloads |
| NotificationAdded | Seven arguments consumed as ID/type/tooltip/summary/game value/extra data/player ID | BINARY UI-C4A-NOTIFICATION-EVENT: number, number, string, string, number, number, number; signed numeric fields; no X/Y Lua arguments. Actual producer field population/string truncation and loaded values/order UNKNOWN. Lua-origin Call/CallImmediate raise an error directing to UI.AddNotification |
| NotificationRemoved | Notification ID consumed | UNKNOWN load/rebroadcast interleaving |
| MinimapTextureBroadcastEvent | `uiHandle, width, height, paddingX` | BINARY UI-C4A-MINIMAP-PAYLOAD: exactly four numbers; first three unsigned native fields, last signed. Actual values, handle lifetime and scheduling UNKNOWN; last argument is unused by this MiniMapPanel handler |
| StrategicViewStateChanged | Current strategic-view state consumed; frame tooltip/texture updated | UNKNOWN initial emission; query semantics in C4-STATE are resolved separately |
| GameViewTypeChanged | InGame chooses staging/world-view visibility via GetGameViewRenderType | UNKNOWN first emission and render-mode transition order |
| SerialEventUnitInfoDirty / UnitSelectionChanged / SerialEventUnitCreated etc. | UnitPanel and world managers refresh selection/ribbons/instances | UNKNOWN initial replay, full payloads and ordering; no-selection must be real state |
| GameOptionsChanged | EUI/other panels reread options | UNKNOWN whether fired at native load; explicit Lua initializers still run |
| AIProcessingStartedForPlayer / AIProcessingEndedForPlayer / active/remote turn start/end | Player IDs/state update ribbon and observer views | CL0 automatic remainder proves this phase matters, but does not provide its complete event trace |
| LuaEvents.MiniMapOverlayAddin / LuaEvents.ChatShow / LuaEvents.EnemyPanelHide and other LuaEvents | Lua-origin, existing C2-EVENT synchronous semantics | Not engine load events; preserve producer call sites and no-replay behavior |

## Required Astra measurement: MEASURE-C4A-EVENTS

Only during an authorized owner-away real-game session, after an approved
read-only trace mechanism is identified. Ordinary screenshots cannot satisfy
this proposal. Do not edit installed Lua, inject hooks, patch the binary,
read live process memory or extend the current analyst authorization.

Record from before in-game environment registration to the first accepted
static HUD and its next two frame boundaries:

- Monotonic emission number, producer category (EXE/core callback/Lua), event
  name, thread category and emit versus queue-drain/deliver stage.
- Exact payload count and typed values, retaining nil positions, booleans,
  integer versus number and table keys. Use opaque session IDs for objects
  and texture handles; never addresses. Link IDs to core player/unit/city IDs
  through public interfaces where available.
- Subscription generation/context/source hash and callback declaration;
  delivery ordinal across and within contexts; exceptions and partial side
  effects; SetUpdate and show/hide callbacks; first presentation boundary.
- Input-save hash, active UI set/mod imports/include list, core build/data
  identity, turn/date before and after automatic remainder, active player,
  selected city/unit, interface/view mode and notification lookup IDs.

Acceptance requires two repeat loads agreeing on non-temporal order/state,
or explicit evidence that an order is nondeterministic with the corresponding
invariant specified. Record differences; do not sort event logs into
agreement. A minimal captured replay is a **test fixture** only until native
producer rules are established. Never make hardcoded T128 events the general
client implementation. Without this measurement, report EVENTS PARTIAL and
first-frame behavioral acceptance NOT VERIFIED.
