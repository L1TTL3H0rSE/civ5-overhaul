# C5p — original producers of the turn/event-flow UI callbacks

ANALYST C5p (decision 14a, client track, area turn/event flow). Clean-room: behaviour only, no code. Source: static analysis of CivilizationV_DX11.exe sha256 `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` (Ghidra 11.0.3 headless) cross-checked with vp-src ICvDLLUserInterface.h / ICvDLLUtility.h / CvEnums.h and the committed CORPUS rows. Exe addresses stay in the private analysis directory; rows cite the evidence aliases below plus vtable slot indices and event type ids. Machine-readable twin: `c5p-event-producers.json` (validated by `contract_vectors.py --suite c5p`).

## C6q correction, 19 October 2026

[c6q-event-routing.md](c6q-event-routing.md) supersedes the former blanket
single-gameplay-queue claim. Native AI status and checked Lua AI start/end Call
paths use intermediate; checked native ActivePlayerTurnStart and UI-thread
ScoreDirty use gameplay. The rows and schema-only vector below now describe
per-queue/per-admitted-batch order. Complete frame order, record lifetime and
AI-callback busy values remain open. No payload/multiplicity rule is changed.

## Evidence aliases

| Alias | Meaning |
|---|---|
| EXE-C5P-QUEUE | Queued event templates: records append under a critical section to the writable buffer of the queue selected by that producer. The matching per-type handler table delivers each record. C6q resolves the checked AI-status routes to intermediate and the checked native ActivePlayerTurnStart/UI-thread ScoreDirty routes to gameplay; an event name or type id alone does not identify a queue. Immediate dispatch is a distinct entry. |
| EXE-C5P-REGISTRY | Event registration binds Lua names and methods to record kinds and handler slots within a queue family. C6q joins the checked name, factory, Add/Call bridge, selector and listener table; numeric type ids are not globally unique queue identities. |
| EXE-C5P-UIVT | The exe's internal user-interface vtable: same order as vp-src ICvDLLUserInterface.h CvDLLInterfaceIFaceBase (ICvUserInterface1 minus QueryInterface/Destroy). Cross-checked by the analyst names of slots 22 (ClearSelectionList), 25 (VisuallyDeselectUnit), 62/63 (isDirty/setDirty) and by isDirty/setDirty call shapes in the update routine. The ICvUserInterface2 adapter vtable has 152 slots: slot 150 is the AddPopup(type,int[],bool[]) overload, slot 151 PublishRemotePlayerTurnStart. |
| EXE-C5P-UTILVT | The exe's ICvEngineUtility vtable (vp-src ICvDLLUtility.h order): slot 158 GameplayUnitShouldDimFlag, slot 205 PublishActivePlayer. |
| EXE-C5P-FLUSH | The per-frame interface update routine: runs when the UI-busy flag is clear, returns early while the game is paused, drains deferred popups, runs the auto unit cycle, then tests and clears dirty bits in a fixed order, posting one event per handled bit. |
| EXE-C5P-LOADVIEW | World-view graphics initialization (virtual slot 6 of the world view class): rebuilds plot visuals, posts GameplaySetActivePlayer, calls SetupGraphical for every player, then centers on the active player's capital. |

## Dirty bits → Lua events (complete, 37 bits)

Flush order of the handled bits: 31, 18, 21, 22, 19, 8, 11, 13, 24, 32, 33, 34, 35, 36.

| Bit | InterfaceDirtyBits | Lua event | Note |
|---|---|---|---|
| 0 | SelectionCamera_DIRTY_BIT | — (no Lua transport) | consumed by the update: lookAtSelectionPlot(false) when set and the active player's turn is active; lookAtSelectionPlot clears the bit |
| 1 | Fog_DIRTY_BIT | — (no Lua transport) |  |
| 2 | Waypoints_DIRTY_BIT | — (no Lua transport) |  |
| 3 | PercentButtons_DIRTY_BIT | — (no Lua transport) |  |
| 4 | MiscButtons_DIRTY_BIT | — (no Lua transport) |  |
| 5 | PlotListButtons_DIRTY_BIT | — (no Lua transport) |  |
| 6 | SelectionButtons_DIRTY_BIT | — (no Lua transport) |  |
| 7 | CitizenButtons_DIRTY_BIT | — (no Lua transport) |  |
| 8 | ResearchButtons_DIRTY_BIT | SerialEventResearchDirty | type 0x68 |
| 9 | Event_DIRTY_BIT | — (no Lua transport) |  |
| 10 | Center_DIRTY_BIT | — (no Lua transport) |  |
| 11 | GameData_DIRTY_BIT | SerialEventGameDataDirty | type 0x66 |
| 12 | Score_DIRTY_BIT | SerialEventScoreDirty | type 0x6a, posted inside setDirty itself (not in the flush), see C5P-DIRTY-02 |
| 13 | TurnTimer_DIRTY_BIT | SerialEventTurnTimerDirty | type 0x67 |
| 14 | Help_DIRTY_BIT | — (no Lua transport) |  |
| 15 | MinimapSection_DIRTY_BIT | — (no Lua transport) |  |
| 16 | SelectionSound_DIRTY_BIT | — (no Lua transport) |  |
| 17 | Cursor_DIRTY_BIT | — (no Lua transport) |  |
| 18 | CityInfo_DIRTY_BIT | SerialEventCityInfoDirty | type 0x61 dispatched IMMEDIATELY (synchronous) and only while the queue is empty; whenever bit 18 is dirty bit 21 is cleared in the same pass |
| 19 | UnitInfo_DIRTY_BIT | SerialEventUnitInfoDirty | type 0x65 |
| 20 | Popup_DIRTY_BIT | — (no Lua transport) |  |
| 21 | CityScreen_DIRTY_BIT | SerialEventCityScreenDirty | type 0x60; suppressed (bit cleared) when bit 18 was dirty in the same pass |
| 22 | InfoPane_DIRTY_BIT | SerialEventInfoPaneDirty | type 0x64 |
| 23 | HighlightPlot_DIRTY_BIT | — (no Lua transport) |  |
| 24 | ColoredPlots_DIRTY_BIT | SerialEventCityHexHighlightDirty | type 0x62 (name by registry order) |
| 25 | BlockadedPlots_DIRTY_BIT | — (no Lua transport) |  |
| 26 | Financial_Screen_DIRTY_BIT | — (no Lua transport) |  |
| 27 | Foreign_Screen_DIRTY_BIT | — (no Lua transport) |  |
| 28 | Soundtrack_DIRTY_BIT | — (no Lua transport) |  |
| 29 | Domestic_Advisor_DIRTY_BIT | — (no Lua transport) |  |
| 30 | Advanced_Start_DIRTY_BIT | — (no Lua transport) |  |
| 31 | NationalBorders_DIRTY_BIT | — (no Lua transport) | consumed natively: UpdateAllCountryBorders (slot 105); no Lua event |
| 32 | Policies_DIRTY_BIT | EventPoliciesDirty | type 0x63 (name by registry order) |
| 33 | PlotData_DIRTY_BIT | — (no Lua transport) | consumed natively: plot-data object refresh; no Lua event |
| 34 | EspionageScreen_DIRTY_BIT | SerialEventEspionageScreenDirty | type 0x6b |
| 35 | LeagueScreen_DIRTY_BIT | SerialEventLeagueScreenDirty | type 0x6c |
| 36 | GreatWorksScreen_DIRTY_BIT | SerialEventGreatWorksScreenDirty | type 0x6d |

## Turn start / end / status

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-TURN-01 | BINARY | ICvUserInterface1::PublishActivePlayerTurnStart() | Events.ActivePlayerTurnStart | — | exactly 1 per call | none in the exe (the DLL decides who is active) | EXE-C5P-UIVT slot 45; EXE-C5P-REGISTRY type 0x7c; EXE-C5P-QUEUE | The slot body allocates one type-0x7c record with the same template as the Lua Call route and commits it; no other work. Delivery is queued (EXE-C5P-QUEUE). | CL17/C5m resume row PublishActivePlayerTurnStart: deliver as Events.ActivePlayerTurnStart() in stream order (NEW mapping) | — |
| C5P-TURN-02 | BINARY | ICvUserInterface1::PublishActivePlayerTurnEnd() | Events.ActivePlayerTurnEnd | — | exactly 1 per call | none | EXE-C5P-UIVT slot 46; EXE-C5P-REGISTRY type 0x7d; EXE-C5P-QUEUE | One type-0x7d record, committed; queued (EXE-C5P-QUEUE). | — | — |
| C5P-TURN-03 | BINARY | ICvUserInterface2::PublishRemotePlayerTurnStart() | Events.RemotePlayerTurnStart | — | exactly 1 per call | none | EXE-C5P-UIVT adapter slot 151; EXE-C5P-REGISTRY type 0x7e; EXE-C5P-QUEUE | Adapter slot 151 (MSVC places the AddPopup overload at 150) posts one type-0x7e record; queued (EXE-C5P-QUEUE). | — | — |
| C5P-TURN-04 | BINARY | ICvUserInterface1::PublishRemotePlayerTurnEnd() | Events.RemotePlayerTurnEnd | — | exactly 1 per call | none | EXE-C5P-UIVT slot 47; EXE-C5P-REGISTRY type 0x7f; EXE-C5P-QUEUE | One type-0x7f record; queued (EXE-C5P-QUEUE). | — | — |
| C5P-TURN-05 | BINARY | ICvUserInterface1::PublishPlayerTurnStatus(eStatus, ePlayer, pszTag) | Events.AIProcessingStartedForPlayer (status 0) / Events.AIProcessingEndedForPlayer (status 1) | player:integer=ePlayer as passed; tag:string=pszTag truncated to 63 bytes; empty when NULL | 1 per call for status 0/1/2; 0 for any other status | no player filter, no human/AI test in the exe; status 2 (TURN_STEP) posts a third record type 0x25 | EXE-C5P-UIVT slot 48; EXE-C5P-QUEUE types 0x23/0x24 equal to the Lua Call templates of the two AIProcessing events | Switch on eStatus: 0 -> type-0x23 record, 1 -> type-0x24 record, 2 -> type-0x25 record; any other value returns. The player id is stored, then the tag is copied with strncpy(...,63) when non-NULL. These native records use the intermediate queue; the checked Lua start/end Call paths use the same queue (C6Q-ROUTE-01/02). Status 2 Lua name remains unresolved. | — | — |
| C5P-TURN-06 | UNKNOWN | PublishPlayerTurnStatus(TURN_STEP=2, ...) | type 0x25 record (Lua name not bound) | player:integer; tag:string | 1 per call | status == 2 | EXE-C5P-UIVT slot 48 | Same shape as status 0/1. The registry pass did not bind type 0x25 to a name; the Lua list places AIProcessingStepChanged next to the two AIProcessing events. | — | registrar for type 0x25 not decompiled; do not deliver under a guessed name |

## End-turn blocking and dirty

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-ENDTURN-01 | BINARY | ICvUserInterface1::SetEndTurnBlockingChanged(ePrev, eNew) | Events.EndTurnBlockingChanged | previous:integer=ePrevBlockingType as passed; current:integer=eNewBlockingType as passed | exactly 1 per call, no deduplication (prev == new still posts) | none in the exe | EXE-C5P-UIVT slot 81; EXE-C5P-REGISTRY type 0x6e; EXE-C5P-QUEUE | The slot allocates a type-0x6e record, stores (prev, new) in argument order, commits. queued (EXE-C5P-QUEUE). | C5m resume rows SetEndTurnBlockingChanged x2: deliver each as EndTurnBlockingChanged(prev, cur) (NEW mapping; Q05) | — |
| C5P-ENDTURN-02 | BINARY | ICvUserInterface1::UpdateEndTurn() and PublishEndTurnDirty() | Events.SerialEventEndTurnDirty | — | exactly 1 per call | none; both slots share one body | EXE-C5P-UIVT slots 80 and 130 point at the same body; EXE-C5P-REGISTRY type 0x69; EXE-C5P-QUEUE | Posts one type-0x69 record. setCanEndTurn (slot 89) also calls this body. | C5m resume rows UpdateEndTurn x2: deliver each as SerialEventEndTurnDirty() (NEW mapping) | — |

## setDirty semantics

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-DIRTY-01 | BINARY | ICvUserInterface1::setDirty(eBit, bValue) -> per-frame flush | see dirty_table | — | at most 1 event per handled bit per flush (coalescing: any number of setDirty(bit,true) before the flush give one event) | flush runs once per interface update while the UI-busy flag is clear and the game is not paused | EXE-C5P-UIVT slots 62/63; EXE-C5P-FLUSH; EXE-C5P-REGISTRY; EXE-C5P-QUEUE | setDirty on the core-owning (UI) thread sets/clears bit eBit in the live set. The flush tests each handled bit in FLUSH order, posts its event, then calls setDirty(bit,false). setDirty(bit,false) before the flush cancels the event. Bits with no handler stay set until the game-turn change pass (C5P-DIRTY-03). All posts are queued except CityInfo (immediate). | C5m resume rows: 22 ui.setDirty -> map each through dirty_table at the next flush (replaces CL17 'deliver SerialEventGameDataDirty' probe guess) | — |
| C5P-DIRTY-02 | BINARY | setDirty(Score_DIRTY_BIT=12, any) | Events.SerialEventScoreDirty | — | exactly 1 per setDirty(12, *) call on the UI thread, for true AND false | only when the calling thread is the UI thread | EXE-C5P-UIVT slot 63; EXE-C5P-REGISTRY type 0x6a | Before touching the bit set, setDirty compares eBit with 12 and, if equal, posts a type-0x6a record. Bit 12 is never consumed by the flush. | — | — |
| C5P-DIRTY-03 | BINARY | flush: game-turn change pass | — | — | 0 events | when the game turn differs from the turn stored at the previous flush | EXE-C5P-FLUSH; vp-src ICvGame1 GetGameTurn slot used for the comparison | After the handled bits the flush compares CvGame::GetGameTurn with its stored value; on change it clears every still-set bit 0..36 (setDirty(b,false)) without posting, then stores the new turn. | — | — |
| C5P-DIRTY-04 | UNKNOWN | setDirty from a non-UI thread (e.g. during the AI round on the core thread) | — | — | unknown | calling thread != UI thread | EXE-C5P-UIVT slot 63 | The call writes a second (pending) bit set instead of the live set and never posts ScoreDirty. | — | the merge point of the pending set into the live set was not located (no static reference outside setDirty) |
| C5P-DIRTY-05 | BINARY | makeInterfaceDirty() | — | — | 0 direct events | none | EXE-C5P-UIVT slot 64; vp-src CvEnums.h InterfaceDirtyBits numbering | Sets bits 3,4,5,6,7,8,9,10,11,12,13,14,21,22,19,15 to true in that order (bit 12 therefore posts ScoreDirty immediately); the rest arrive at the next flush. | — | — |
| C5P-DIRTY-06 | UNKNOWN | SetSpecificCityInfoDirty(pCity, eUpdateType) | Events.SpecificCityInfoDirty | player:integer=pCity owner; city:integer=pCity id; updateType:integer=not resolved | 1 per call with non-NULL city | pCity != NULL | EXE-C5P-UIVT slot 108; EXE-C5P-REGISTRY type 0x6f | Posts one type-0x6f record with owner and id. | — | the decompiled body does not show where eUpdateType lands; third field UNKNOWN |

## Selection, auto cycle, interface mode, dim flag

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-SELECT-01 | BINARY | ICvUserInterface1::setCycleSelectionCounter(n) / getCycleSelectionCounter() | — | — | 0 events | stores n only when the active player's IsTurnActive() is true or a second game predicate is true | EXE-C5P-UIVT slots 52/53/54; vp-src ICvPlayer1 IsTurnActive slot read by the setter | getCycleSelectionCounter returns the stored int; changeCycleSelectionCounter(d) = set(get()+d). | C5m resume row setCycleSelectionCounter: no Lua event; it arms the auto cycle (C5P-SELECT-02) | — |
| C5P-SELECT-02 | BINARY | auto unit cycle in the per-frame interface update | — | — | at most one CvGame::UpdateSelectionList call per arming | runs only when: not isFocused, not isCityScreenUp, not isDiploOrPopupWaiting, interface mode != PLACE_UNIT(15), not isCitySelection, and an event-queue predicate is false | EXE-C5P-FLUSH; EXE-C5P-UIVT slots 52..56,70,76,9,83,33; vp-src ICvGame1 slots UpdateSelectionList/UpdateTestEndTurn | Each update: if counter <= 0 -> CvGame::UpdateTestEndTurn(). Else, unless setNoSelectionListCycle(true) is in force: counter -= 1; when it reaches 0 -> SetSelectedUnitRevealingNewPlots(false), CvGame::UpdateSelectionList() (DLL; the head unit is chosen by the DLL: ReadyToSelect head kept, else original plot, selection plot, then cycleUnits(true)), and if still no head unit while the active player HasBusyUnit -> counter = 1 (retry next frame). Then if SelectionCamera dirty and the active player's turn is active -> lookAtSelectionPlot(false). With counter = 1 (CvPlayer turn activation) the DLL call happens on the FIRST qualifying update after arming. | — | — |
| C5P-SELECT-03 | BINARY | UI.SelectUnit(unit[,bClear[,bToggle[,bSound]]]) -> ICvUserInterface1::selectUnit | — | — | 0 Lua events from the exe | none | EXE-C5P-UIVT slot 12; UI-C5-SELECTION (C5-SELECT-02) | The Lua bridge calls internal slot 12 with (unit, toboolean(arg2), optint(arg3,0)!=0, optint(arg4,0)!=0); omitted flags are false/false/false. Slot 12 calls setNoSelectionListCycle(false) then forwards all four values unchanged to CvGame::SelectUnit (DLL). Neither slot 12 nor InsertIntoSelectionList posts UnitSelectionChanged; InsertIntoSelectionList resets the cycle counter to 0 and may set CityInfo dirty. | C5m Q8: UI.SelectUnit with omitted flags == selectUnit(unit,false,false,false) (CONFIRMS C5-SELECT-02, adds the DLL forwarding) | — |
| C5P-SELECT-04 | BINARY | ICvUserInterface1::VisuallyDeselectUnit(pUnit) | Events.UnitSelectionChanged | player:integer=pUnit->GetOwner(); unit:integer=pUnit->GetID(); hexX:integer=grid->hex transform of (GetX,GetY); hexY:integer; hexZ:integer; selected:boolean=False; editable:boolean=False | 1 per call | pUnit != NULL and pUnit->IsSelected() | EXE-C5P-UIVT slot 25; EXE-C5P-REGISTRY type 0x5c; EXE-C5P-QUEUE | Builds the 5-int/2-bool payload in Lua order and posts it queued. | — | — |
| C5P-SELECT-05 | BINARY | ICvUserInterface1::ClearSelectionList() | Events.UnitSelectionCleared | — | 1 per call when the list was non-empty, else 0 | selection list non-empty | EXE-C5P-UIVT slot 22; EXE-C5P-REGISTRY type 0x5d | Calls the game's per-player cleanup, then if non-empty posts type 0x5d (queued) plus a second-queue record type 0x61 (name not bound); empties the list; makeSelectionListDirty(); setCycleSelectionCounter(1). | — | — |
| C5P-SELECT-06 | BINARY | ICvUserInterface1::setInterfaceMode(eNew) | Events.InterfaceModeChanged | old:integer=previous mode; new:integer=eNew | 1 per call that changes the mode; 0 otherwise | eNew != current. If eNew == current and current != INTERFACEMODE_SELECTION(1), the call re-enters setInterfaceMode(1) instead | EXE-C5P-UIVT slot 82; second event queue type 0x9f equal to the Lua InterfaceModeChanged template | On change: store, post (old,new) to the SECOND queue (not the gameplay queue), then setDirty true for bits 10,14,6,17,23,24,18 and reset an internal mode value to -1. Cross-queue order relative to gameplay-queue events is UNKNOWN (C5P-QUEUE-02). | C5m resume row setInterfaceMode: InterfaceModeChanged(old,new) only if the mode changes (NEW mapping) | — |
| C5P-SELECT-07 | BINARY | ICvEngineUtility::GameplayUnitShouldDimFlag(pUnit, bDim) | Events.UnitShouldDimFlag | player:integer=pUnit->GetOwner(); unit:integer=pUnit->GetID(); dimmed:boolean=bDim | 1 per call | pUnit != NULL and CvGame::IsFinalInitialized() | EXE-C5P-UTILVT slot 158; EXE-C5P-REGISTRY type 0x53; EXE-C5P-QUEUE | Posts one type-0x53 record through the Lua template; queued (EXE-C5P-QUEUE). Argument order follows the installed listener (playerID, unitID, isDimmed); the push routine itself was not re-decompiled. | C5m resume row engine.GameplayUnitShouldDimFlag: deliver as UnitShouldDimFlag(owner, unit, dim) (NEW mapping) | — |
| C5P-SELECT-08 | BINARY | world-view mouse handler (internal modes) | Events.UnitSelectionChanged | player:integer=-1; unit:integer=-1; hexX:integer; hexY:integer; hexZ:integer; selected:boolean=True; editable:boolean=False | 1 per qualifying button-down | WM_LBUTTONDOWN/WM_RBUTTONDOWN in internal world-view modes with a non-empty editor list | EXE-C5P-REGISTRY type 0x5c; EXE-C5P-QUEUE template equal to the Lua UnitSelectionChanged Call (size 0x70) | Not part of the SP turn flow; listed so the implementer does not treat (-1,-1,...,true) records as a bug. | — | — |

## Load: GameplaySetActivePlayer

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-LOAD-01 | BINARY | world-view graphics initialization (load) | Events.GameplaySetActivePlayer | active:integer=CvGame::GetActivePlayer(); previous:integer=-1 | exactly 1 per world-view graphics initialization | none | EXE-C5P-LOADVIEW; EXE-C5P-REGISTRY type 0x83; EXE-C5P-QUEUE | Order inside the routine: plot-by-plot world visual events -> interface refresh -> GameplaySetActivePlayer(active,-1) -> a selection-list refresh -> a world FOW-state record -> SetupGraphical for players 0..63 (the DLL's unit/city creation callbacks follow from here) -> plot rebuild -> camera to the active player's capital. So the event is queued BEFORE every SetupGraphical-produced unit/city event of the load. | CL16 interim [0,-1]: CONFIRMED (payload active,-1; owner save active=0) | — |
| C5P-LOAD-02 | UNKNOWN | relation of C5P-LOAD-01 to SequenceGameInitComplete / LoadScreenClose / context shows | — | — | unknown | — | EXE-C5P-LOADVIEW | The routine is reached only through a virtual call of the world view; its static caller and the state step that invokes it were not resolved. No native queued producer of LoadScreenClose exists (its queue template and immediate slot are referenced only by its own Lua Call/CallImmediate and registration); no native producer of SequenceGameInitComplete was found by template search. | — | virtual dispatch of the world-view init; keep CL16's client order (after context creation, before the rebroadcast) as interim |
| C5P-LOAD-03 | BINARY | ICvEngineUtility::PublishActivePlayer(eNew, eOld) | Events.GameplaySetActivePlayer | active:integer=eNew; previous:integer=eOld | exactly 1 per call | none in the exe (the DLL only calls it when the player changes and graphics are initialized) | EXE-C5P-UTILVT slot 205; EXE-C5P-REGISTRY type 0x83 | Fills {eNew, eOld} and posts through the Lua template. | — | — |

## City screen

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-CITY-01 | BINARY | ICvUserInterface1::updateCityScreen(pOldCity) | no direct event; SerialEventCityScreenDirty via bit 21 at the next flush | — | 0 direct events; ScoreDirty 1 (immediate, bit 12); at the next flush CityScreenDirty/GameDataDirty/UnitInfoDirty/ResearchDirty/CityHexHighlightDirty once each (unless coalesced) | none | EXE-C5P-UIVT slot 37; EXE-C5P-FLUSH | Reads getHeadSelectedCity, then setDirty(true) for bits 2,1,3,4,7,8,11,14,12,19,21,24, refreshes the plot-data object, calls setInterfaceMode(1) when a head city exists, then a city-screen helper. The Lua refresh therefore arrives at the next flush, together with the other dirties, never as a same-call event. | CL17 interim (SerialEventCityScreenDirty right after the Enter mapping): CORRECTED in timing — deliver at the next flush via bit 21, with the companion dirties; name and zero arity CONFIRMED | — |

## Popups

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-POPUP-01 | BINARY | ICvUserInterface1::AddPopup(const CvPopupInfo&) | Events.SerialEventGameMessagePopup | Type:integer=eButtonPopupType; Data1:integer=iData1; Data2:integer=iData2; Data3:integer=iData3; Data4:integer=iFlags; Data5:integer=0; Option1:boolean=bOption1; Option2:boolean=bOption2; Text:string=szText (<= 511 bytes); Priority:integer=10000; Choice1:string=not written by this path; Choice2:string=not written by this path; Choice3:string=not written by this path | 1 per call (deferred while IsDontShowPopups) | if IsDontShowPopups() the converted popup is held in a deferred list and posted at the start of a later flush | EXE-C5P-UIVT slot 43; EXE-C5P-REGISTRY type 0x9b; UI-C5-POPUP (C5-POPUP-01 table shape) | The CvPopupInfo is converted to {type, int[4]={iData1,iData2,iData3,iFlags}, bool[2]={bOption1,bOption2}, text}. The record allocator initializes Priority to 10000 and both array counts to 0; the post copies the arrays (capped at 20). The Lua table reads Data5 from int[4] only when count >= 5, else 0. | CL17 popup type 16 fields: Data1..3 CONFIRMED; Data4 = iFlags (CORRECTS 'leave nil'); Data5 = 0; Priority = 10000; Choice1..3 UNKNOWN content | — |
| C5P-POPUP-02 | BINARY | ICvUserInterface2::AddPopup(iType, nInts, pInts, nBools, pBools) | Events.SerialEventGameMessagePopup | Data1..Data5:integer=pInts[0..4], 0 where nInts is shorter; Option1/2:boolean=pBools[0..1], false where shorter; Priority:integer=10000 | 1 per call (deferred as above) | as C5P-POPUP-01 | EXE-C5P-UIVT adapter slot 150; EXE-C5P-REGISTRY type 0x9b | Same post routine as C5P-POPUP-01 after converting the arrays (each capped at 20). | — | — |
| C5P-POPUP-03 | UNKNOWN | AddPopup Choice1..3 content | — | — | — | — | EXE-C5P-QUEUE | Neither AddPopup path writes the three choice strings and the allocator does not initialize them. | — | buffer reuse state of the queue memory; expected empty, not proven |

## Notifications

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-NOTIFY-01 | BINARY | ICvUserInterface1::RemoveNotification(iID, ePlayer) | Events.NotificationRemoved | id:integer=iID; player:integer=ePlayer | exactly 1 per call | none | EXE-C5P-UIVT slot 50; EXE-C5P-REGISTRY type 0x7a | Stores (iID, ePlayer) in order and posts. | C5m Q6 client fix (iID, ePlayer) -> NotificationRemoved(id, player): CONFIRMED | — |

## Queue semantics

| Row | Status | Callback | Lua event | Args | Multiplicity | Conditions | Evidence | Control flow (words) | CL16/CL17/C5m interim | Boundary |
|---|---|---|---|---|---|---|---|---|---|---|
| C5P-QUEUE-01 | BINARY | per-queue append order and normal admitted-batch order | — | — | — | — | EXE-C5P-QUEUE; EXE-C5P-FLUSH | Records append under the selected queue lock in posting order. A normal consumer walks its admitted batch in stored order; gameplay dispatch uses only the new suffix after preparation. This is not a total order across queues or across eligibility/lifetime changes. C6q resolves the checked AI-status paths to intermediate, while checked native ActivePlayerTurnStart and UI-thread ScoreDirty use gameplay. Other dirty posts occur at their flush handlers. Earlier blanket single-queue and total-delivery-order claims are withdrawn; use C6q for route and normal-drain boundaries. | — | — |
| C5P-QUEUE-02 | UNKNOWN | queue drain point and cross-queue order | — | — | — | — | EXE-C5P-QUEUE | C6o/C6q identify normal gameplay/intermediate consumers and a local pump that calls gameplay, intermediate, then serial. C6q also qualifies buffer swap/reentry, the gameplay synchronization call boundary and supplied cross-queue examples. C6r further identifies selected root-entry actions and direct calls: an earlier distinct queue precedes a busy read that gates gameplay, then intermediate and serial are invoked before a separately gated state/helper pair. Complete application-frame frequency, callback traversal, record/replay, gameplay eligibility/retention/cancellation and native AI-phase busy values remain unresolved. | — | Local entry-point order is known; a complete frame policy and arbitrary cross-queue total order are not established. Follow c6q-event-routing.md and c6o-open-questions.md. |

## Vectors (implementer checks)

| Vector | Rows | Event | Arity | Payload constraints | Order relation |
|---|---|---|---|---|---|
| c5p.turn.start | C5P-TURN-01 | Events.ActivePlayerTurnStart | 0 | `{}` | one event per ui.PublishActivePlayerTurnStart record, at its stream position |
| c5p.turn.end | C5P-TURN-02 | Events.ActivePlayerTurnEnd | 0 | `{}` | one per ui.PublishActivePlayerTurnEnd record |
| c5p.turn.remote-start | C5P-TURN-03 | Events.RemotePlayerTurnStart | 0 | `{}` | one per record |
| c5p.turn.remote-end | C5P-TURN-04 | Events.RemotePlayerTurnEnd | 0 | `{}` | one per record |
| c5p.turn.status-start | C5P-TURN-05 | Events.AIProcessingStartedForPlayer | 2 | `{"arg1": "== ePlayer", "arg2": "string, len <= 63, == pszTag prefix or ''"}` | one per PublishPlayerTurnStatus(0,...) |
| c5p.turn.status-end | C5P-TURN-05 | Events.AIProcessingEndedForPlayer | 2 | `{"arg1": "== ePlayer", "arg2": "string, len <= 63"}` | one per PublishPlayerTurnStatus(1,...) |
| c5p.turn.status-other | C5P-TURN-05 | — (no event) | 0 | `{"status": "not in {0,1,2}"}` | no event |
| c5p.endturn.blocking | C5P-ENDTURN-01 | Events.EndTurnBlockingChanged | 2 | `{"arg1": "== ePrevBlockingType", "arg2": "== eNewBlockingType", "dedupe": "none: (2,2) still delivered"}` | one per record, in order |
| c5p.endturn.dirty | C5P-ENDTURN-02 | Events.SerialEventEndTurnDirty | 0 | `{}` | one per ui.UpdateEndTurn record; T129 resume: 2 records -> 2 events |
| c5p.dirty.gamedata | C5P-DIRTY-01 | Events.SerialEventGameDataDirty | 0 | `{"bit": 11}` | n>=1 setDirty(11,true) before a flush -> exactly 1 event at that flush |
| c5p.dirty.cancel | C5P-DIRTY-01 | — (no event) | 0 | `{"sequence": "setDirty(11,true); setDirty(11,false); flush"}` | no event |
| c5p.dirty.cityscreen-suppressed | C5P-DIRTY-01 | Events.SerialEventCityInfoDirty | 0 | `{"bits": [18, 21]}` | both dirty in one flush -> CityInfoDirty only (synchronous), no CityScreenDirty |
| c5p.dirty.order | C5P-DIRTY-01 | dirty events | 0 | `{"flush_order_bits": [31, 18, 21, 22, 19, 8, 11, 13, 24, 32, 33, 34, 35, 36]}` | events of one flush appear in this bit order |
| c5p.dirty.nolua | C5P-DIRTY-01 | — (no event) | 0 | `{"bits_without_lua_event": [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 14, 15, 16, 17, 20, 23, 25, 26, 27, 28, 29, 30, 31, 33]}` | never produce a Lua event |
| c5p.dirty.score | C5P-DIRTY-02 | Events.SerialEventScoreDirty | 0 | `{"bit": 12, "value": "true or false"}` | at the setDirty call (UI thread), not at the flush |
| c5p.dirty.turnchange | C5P-DIRTY-03 | — (no event) | 0 | `{}` | unflushed bits are dropped silently when the game turn changes |
| c5p.dirty.makeall | C5P-DIRTY-05 | Events.SerialEventScoreDirty | 0 | `{"bits_set": [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 21, 22, 19, 15]}` | ScoreDirty immediately; others at next flush |
| c5p.select.counter | C5P-SELECT-01 | — (no event) | 0 | `{}` | setCycleSelectionCounter never produces a Lua event |
| c5p.select.autocycle | C5P-SELECT-02 | CvGame::UpdateSelectionList (core call, not a Lua event) | 0 | `{"counter_before": 1, "blocked_by": ["isFocused", "isCityScreenUp", "isDiploOrPopupWaiting", "mode==15", "isCitySelection"]}` | first unblocked update after arming -> exactly one UpdateSelectionList; a still-empty head with a busy unit re-arms 1 |
| c5p.select.selectunit | C5P-SELECT-03 | CvGame::SelectUnit (core call) | 4 | `{"UI.SelectUnit(u)": "(u,false,false,false)", "UI.SelectUnit(u,true,1,0)": "(u,true,true,false)"}` | no exe-origin UnitSelectionChanged |
| c5p.select.deselect | C5P-SELECT-04 | Events.UnitSelectionChanged | 7 | `{"arg1": "owner", "arg2": "unit id", "arg6": false, "arg7": false}` | one per VisuallyDeselectUnit of a selected unit |
| c5p.select.clear | C5P-SELECT-05 | Events.UnitSelectionCleared | 0 | `{"list": "non-empty"}` | then the cycle counter is 1 |
| c5p.select.mode | C5P-SELECT-06 | Events.InterfaceModeChanged | 2 | `{"arg1": "old", "arg2": "new", "old != new": true}` | no event when unchanged |
| c5p.select.dim | C5P-SELECT-07 | Events.UnitShouldDimFlag | 3 | `{"arg1": "owner", "arg2": "unit id", "arg3": "boolean bDim"}` | one per call after final initialization |
| c5p.select.worldclick | C5P-SELECT-08 | Events.UnitSelectionChanged | 7 | `{"arg1": -1, "arg2": -1, "arg6": true, "arg7": false}` | never produced by the SP turn flow; accept and deliver if present |
| c5p.load.active | C5P-LOAD-01 | Events.GameplaySetActivePlayer | 2 | `{"arg1": "Game.GetActivePlayer() (owner save: 0)", "arg2": -1}` | exactly once per load; before any SetupGraphical unit/city event |
| c5p.load.publish | C5P-LOAD-03 | Events.GameplaySetActivePlayer | 2 | `{"arg1": "eNew", "arg2": "eOld"}` | one per PublishActivePlayer |
| c5p.city.update | C5P-CITY-01 | Events.SerialEventCityScreenDirty | 0 | `{"companions": ["SerialEventScoreDirty (immediate)", "SerialEventGameDataDirty", "SerialEventUnitInfoDirty", "SerialEventResearchDirty", "SerialEventCityHexHighlightDirty"]}` | CityScreenDirty at the flush after ui.updateCityScreen, not inside the same callback |
| c5p.popup.cvpopupinfo | C5P-POPUP-01 | Events.SerialEventGameMessagePopup | 1 | `{"Type": 16, "Data1": 1174, "Data2": 1, "Data3": 62, "Data4": 0, "Data5": 0, "Option1": false, "Option2": false, "Text": "", "Priority": 10000}` | R129 CHOOSEPRODUCTION record (iFlags 0) -> this table |
| c5p.popup.arrays | C5P-POPUP-02 | Events.SerialEventGameMessagePopup | 1 | `{"input": {"ints": [7, 8], "bools": [true]}, "Data1": 7, "Data2": 8, "Data3": 0, "Data4": 0, "Data5": 0, "Option1": true, "Option2": false, "Priority": 10000}` | one table |
| c5p.notify.remove | C5P-NOTIFY-01 | Events.NotificationRemoved | 2 | `{"arg1": "iID", "arg2": "ePlayer"}` | one per record |
| c5p.queue.order | C5P-QUEUE-01 | records selected for one normal admitted batch of one queue | 0 | `{}` | stored order within that admitted batch; gameplay delivers its new suffix only; no total order across queues or eligibility changes |

Rows: 32 (BINARY 26, UNKNOWN 6); vectors: 32. Protected (CEG/DRM) stubs hit: 0. Open questions: `c5p-open-questions.md`.
