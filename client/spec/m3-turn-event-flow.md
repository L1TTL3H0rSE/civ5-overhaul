# M3 turn event flow — established edges and missing bridges

ANALYST C5a. Additive to `m2-event-sequence.md`, C2-EVENT/TIME/LIFETIME,
C4-EVENT and the new C5 families. The diagram is a pipeline of responsibilities,
not a measured total order of native events.

```mermaid
flowchart LR
  I[Input and original Lua handlers] --> B[player_v1 command boundary]
  B --> C[x64 core]
  C --> R[CL3 ordered raw callback records]
  R --> M[Qualified callback to UI event mapping]
  M --> L[Original Lua contexts and listeners]
  L --> U[Scheduled updates and screen animations]
  U --> P[Presented 2D frame]
  L --> I
```

GameEvents with synchronous return values form an additional direct core/script
boundary; queued replay is insufficient. Popup shown/processed, UnitPanel's
selection events and CityView's specific dirty events can originate in Lua.
They must retain their origin to prevent duplicate delivery.

## Transport versus producer mapping

`kind=ui/engine` records use the public native interface parameter order.
The pinned CL3 serializes names, native types and values; `seq` is capture order,
not original executable Lua delivery order. C5-EVENT resolves these named
delivery shapes by static area analysis. The table deliberately does not claim
that similarly named callbacks prove the original producer mapping.

| Raw CL3/native input | UI consumer/transport to qualify | Established portion | Remaining gate |
|---|---|---|---|
| ui.PublishActivePlayerTurnStart / End | Events.ActivePlayerTurnStart / End | CORPUS native calls; BINARY zero-argument transports; Lua waiting/start handlers. | Q06: producer link, flush time, order relative to dirty/popup/show/update. |
| ui.PublishRemotePlayerTurnStart / End | Events.RemotePlayerTurnStart / End | CORPUS native declarations; BINARY zero-argument transports. | Q06: local/remote routing and occurrence in owner SP profile. |
| ui.PublishPlayerTurnStatus(status,player,tag) | Events.AIProcessingStartedForPlayer / EndedForPlayer | CORPUS status enum START=0, END=1; BINARY delivery number,string; TurnProcessing and EUI consume ID/tag. | Q06: player filtering, exact tag and pairing; not a blind START→AIStart mapping for every human. |
| ui.SetEndTurnBlockingChanged(prev,current) | Events.EndTurnBlockingChanged | CORPUS producer source order; BINARY two-number transport; source auto-cycle handler ignores passed types. | Q05/Q06: native producer values/delivery timing and selected-unit interaction. |
| ui.UpdateEndTurn; ui.setDirty(e,value) | SerialEventEndTurnDirty and named dirty transports | CORPUS callback parameters; six examined dirty transports have zero payload. | Q08: complete dirty-bit/name map, true/false handling, batching and flush window. |
| ui.AddNotification(id,type,tooltip,summary,gameData,extra,player,x,y) | Events.NotificationAdded | C4-EVENT-13 BINARY seven Lua arguments, without x/y; corpus source consumers and native parameters. | Q10: native producer population, message truncation, duplicates, bundle order; cannot forward all nine arguments. |
| ui.RemoveNotification(id,player) | Events.NotificationRemoved | CORPUS two native parameters; BINARY two Lua numbers; consumer uses first. | Q10: original producer route/order; preserve second argument. |
| ui.AddPopup(CvPopupInfo) or ui.AddPopup(type,int-array,bool-array) | Events.SerialEventGameMessagePopup | CORPUS distinct overload captures; BINARY one 13-field table. | Q09: populate Choice1..3, Priority, Data4/5 and defaults from the correct producer; no assumed Priority=iFlags. |
| Original popup Lua handler | PopupShown / PopupProcessed | BINARY Shown table and Processed two integers; CORPUS source-specific emission points. | Q09: queue/nesting/show ordering, exact counts in the real turn. |
| ui.selectUnit, selection clear/remove/cycle and camera-dirty callbacks | UI selection state; UnitSelectionChanged | CORPUS core UI dependency; BINARY seven-argument transport; Lua UnitPanel can emit its own pair. | Q02/Q05: inbound UI state bridge, exact native-origin emissions, coordinate transform and duplicate prevention. |
| Active player transition callbacks/initialization | GameplaySetActivePlayer(new,old), init/load/show contexts | BINARY two-integer transport, CORPUS consumers resetting per-player state; inherited C4 load transport. | Q01/Q06: actual producer values and load/resume sequence; do not reorder SequenceGameInitComplete/LoadScreenClose. |
| kind=GameEvents with dispatch Call/TestAll/TestAny/Accumulate | Core script listeners; UI listeners such as SetPopulation/CityBoughtPlot | CORPUS CL3 records and synchronously executes internal script listeners; primitive payloads captured. | Q07: caller-attached Lua versus internal state ownership, synchronous results and mutation reentrancy. |
| kind=LuaEvents | Custom script event listeners | CORPUS primitive capture, opaque nonprimitive markers. | Q07: origin/context and object lifetime; no replay into the originating listeners twice. |
| CL3 progress callback JSON | Client progress diagnostics | CORPUS same-thread status/start_turn/turn/frames/elapsed_ms/active_players. | It is not an original Lua Events packet. Native display must preserve TurnProcessing's met-civ privacy. |
| engine.AutoSave(false,true) requested by CvPlayer | Original game's autosave trigger/files | CORPUS source call; **not captured by pinned CL3's engine event predicate**. | Q11: expose trigger in engine ABI, original file timing; do not emulate by writing to the owner's autosave path. |
| engine Gameplay combat/movement/FX callbacks | World simulation/animation consumers | CORPUS CL3 capture, some opaque fields; map line owns pixels. | Q12: completion acknowledgements required by the core and their ordering. Hidden world contexts cannot simply be no-ops. |

The mapping column is a qualification target. A row with a Q gate must not be
implemented as established executable producer behavior merely from matching
names. Exact raw argument names are in committed CL3 and public interface
headers; reconstructing native interface pointers from JSON is prohibited by
the contract. Resolve IDs through the live core generation where supported.

## Source-order edges that are already contractable

**CORPUS — CvPlayer.cpp:33713–33730,33986–34059,34116–34157.** On the relevant
SP deactivation, the first-alive player's autosave request occurs early in
`setTurnActive`. Deactivation cleanup of notifications/diplomacy precedes active
turn-end publication; turn-status END occurs later. Activation's status START
precedes turn work, then unit-cycle preparation and selection-camera dirty,
then active-turn-start publication. These are conditional source edges, not a
promise that every player takes the active-human branch or that native Lua
delivery occurs immediately at each source call.

**CORPUS — CvPlayer.cpp:34370–34410.** Changing blocker type or notification
index updates stored state, then for the active player calls blocking-changed
before UpdateEndTurn. Same type plus changed index is not deduplicated by this
source path. The later native dirty-to-Lua coalescing remains Q08.

**CORPUS — ActionInfoPanel.lua:536–575.** A VP end-button click performs the
ready-unit helper call(s), re-reads the blocker, then selects, activates a
notification or attempts CONTROL_ENDTURN. Therefore the post-helper blocker is
the relevant state; the label drawn before the click is not authorization.

**CORPUS — TechTree.lua:649–706; ChoosePantheonPopup.lua:182–209.** TechTree
announces shown before queueing. Pantheon announces shown from its non-init
show handler; its hide handler produces processed immediately. A provider that
adds shown/processed unconditionally will duplicate these source events.

**CORPUS — UnitPanel.lua:1988–2018,2116–2141; TopPanel.lua:3105–3208.** Unit
refresh and top-panel refresh are scheduled/coalesced by their own Lua state.
TopPanel has a persistent update callback for clock/tooltip/popup state too;
do not remove it after one dirty refresh. UnitPanel clears its callback before
work and can schedule another request. No global debounce is established.

**CORPUS — TurnProcessing.lua:25–129.** In SP, AI-start display checks whether
the player is valid, nonhuman and active, handles unmet/minor/barbarian labels,
and may group minors. Active/remote human start reverses/plays the screen
animation. The context hides when its animation callback observes stopped and
alpha zero. Receipt of ActivePlayerTurnStart alone does not instantly hide it.

## Lifecycle and error checkpoints

Register the real contexts and listeners at their M2-defined points; drain/copy
raw CL3 records without fabricating first-frame events. Bind L128/R129 before
human input. Preserve active-player resets (TopPanel, UnitPanel, notifications,
popups and InfoCorner) and clear stale selection/controls according to source.
Keep original context SetUpdate/SetShowHideHandler/SetInputHandler and screen
animation callbacks alive through the AI round. Raw capture before attachment
is not itself a valid replay schedule after attachment.

The end-turn callback stays on the opening thread. A generic message pump must
not allow arbitrary controls to reenter the busy core. During an explicit
pending-diplomacy callback, permit only its recorded choices and documented
reentrant reads; cancel/timeout is an incomplete turn that closes the core.
Return values and borrowed buffers must survive copying, not a later pointer
reuse. Close caller Lua before core close, as CL2 already requires.

Required reference trace fields: monotonic time and frame/update boundary,
phase/turn/active player, context identity and source hash, event origin,
event name, argument count/types/values, dispatch kind, callback nesting,
selection/mode/focus, dirty source and resulting refresh, popup type/queue
position/semaphore delta, explicit human command/reply and autosave filename
hash. Redact hidden AI state from player-visible diagnostics. A screenshot-only
run leaves event fields UNKNOWN.

## C5p closure of Q05 / Q06 / Q08 (BINARY, static analysis of the exe)

ANALYST C5p. Full rows, evidence aliases and vectors: `c5p-event-producers.md` / `.json`
(`contract_vectors.py --suite c5p`). Addresses stay private; the rows cite vtable slots and event type ids.

| Gate | Closure | Status |
|---|---|---|
| Q06 turn start/end | PublishActivePlayerTurnStart/End, PublishRemotePlayerTurnStart/End each post exactly one zero-argument event of the same name to the gameplay queue at call time, with no exe-side filtering. | BINARY (C5P-TURN-01..04) |
| Q06 player status | PublishPlayerTurnStatus status 0 → AIProcessingStartedForPlayer(player, tag≤63), 1 → AIProcessingEndedForPlayer(player, tag); 2 posts an unbound type; others nothing. No human/AI filter in the exe — any privacy filtering is TurnProcessing.lua's. | BINARY; status 2 name UNKNOWN (C5P-TURN-05/06) |
| Q05 blocker | SetEndTurnBlockingChanged(prev,new) → EndTurnBlockingChanged(prev,new) once per call, no dedupe; UpdateEndTurn and PublishEndTurnDirty share one body → SerialEventEndTurnDirty() once per call. | BINARY (C5P-ENDTURN-01/02) |
| Q08 dirty | Complete 37-bit table: 12 bits post a Lua event at the next interface flush (fixed bit order), Score posts inside setDirty, CityInfo is synchronous only while the queue is empty and suppresses CityScreen in the same pass, 21 bits have no Lua transport; false cancels, repeats coalesce, turn change drops. | BINARY (C5P-DIRTY-01..03,05); non-UI-thread merge UNKNOWN (C5P-DIRTY-04) |
| Q06 flush order | All rows share one FIFO gameplay queue: call-time posts keep CL3 stream order; flush-posted dirties follow every callback made before that frame's flush. InterfaceModeChanged uses a second queue. | BINARY (C5P-QUEUE-01); drain point and cross-queue order UNKNOWN (C5P-QUEUE-02) |
| Q02/Q05 selection | setCycleSelectionCounter arms the auto cycle; the first unblocked interface update calls CvGame::UpdateSelectionList (DLL rule picks the head). The exe emits no UnitSelectionChanged(true) for selectUnit; UI.SelectUnit omitted flags are false. | BINARY (C5P-SELECT-01..07); gating predicate UNKNOWN (C5-SELECT-08) |

T129 resume rows (C5m impl-status) map as: PublishActivePlayerTurnStart → ActivePlayerTurnStart();
SetEndTurnBlockingChanged ×2 → EndTurnBlockingChanged(prev,cur) ×2; UpdateEndTurn ×2 → SerialEventEndTurnDirty() ×2;
setCycleSelectionCounter → no event, arms UpdateSelectionList on the next unblocked update; setInterfaceMode →
InterfaceModeChanged(old,new) iff changed; GameplayUnitShouldDimFlag → UnitShouldDimFlag(owner,unit,dim);
22 setDirty → the dirty table at the next flush (one event per distinct handled bit).
