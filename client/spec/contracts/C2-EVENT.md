# C2-EVENT — menu system-event dispatch

Resolved native family: Events.SystemUpdateUI and the generic system-event
binding it uses. Do not apply its queue semantics indiscriminately to LuaEvents,
GameEvents or every API named Add in the corpus.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-EVENT-01 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:35,259-298` | MainMenu posts SystemUpdateUI(RestoreUI,"MainMenu") from its shown handler and registers OnSystemUpdateUI at top level. The matching handler checks the type and tag before its invitation/dedicated-server branch. |
| C2-EVENT-02 | BINARY | UI-EVENT-SYSTEM-CALL | Calling the ordinary system-event object marshals a native event request into the queue. Its registered Lua handlers are not called before this invocation returns. CallImmediate uses the immediate dispatch path within the call. A test-driver queue pump is a separate stimulus; the original frame at which it occurs is not established. |
| C2-EVENT-03 | BINARY | UI-EVENT-SUBSCRIPTIONS | Within one context's event subscriber list, Add appends a function and permits duplicates. Dispatch calls in that list's registration order with the event arguments. The list length is captured once at dispatch entry, so a handler appended during dispatch is not included in that dispatch. No order between different context subscriber lists is asserted. |
| C2-EVENT-04 | BINARY | UI-EVENT-SUBSCRIPTIONS | Remove of one uniquely registered callback removes it from subsequent dispatch; removing an absent callback does not add anything or invoke it. Mutation during dispatch and adjacent duplicate removals are not generalized by this rule. |
| C2-EVENT-05 | BINARY | UI-EVENT-CONSTANTS | SystemUpdateUIType values used around the menu are ScreenResize=0, ReloadUI=1, ReprocessAnchoring=2, BulkHideUI=3, BulkShowUI=4, UnloadUI=5, RestoreUI=6. Preserve numeric payload values and the case-sensitive string tag. |
| C2-EVENT-06 | UNKNOWN | MEASURE-EVENT | Cross-context order, coalescing, queue drain versus update/draw, payload table identity, errors, nested dispatch/removal during iteration, LuaEvents/GameEvents and exe/gamecore producer order remain unresolved. Later log monotonic sequence numbers at post-return, each handler enter/exit, update and draw; test CallImmediate separately and include two contexts, duplicate handlers, an appended handler and a controlled error. |

The vectors use string/number payloads and explicit dispatch boundaries.
They establish an implementable event contract without assuming a frame rate
or silently swallowing handler errors. The later measurement must preserve
both callback nesting and the order in which records were produced.

## C2c addendum — LuaEvents and the RestoreUI producer boundary

Rules 01–06 remain unchanged. The following resolves a bounded subset of
rule 06; it does not give LuaEvents the system-event queue implementation.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-EVENT-07 | CORPUS | `game-ui:FrontEnd/Modding/InstalledPanel.lua:88,865-871,907`; `game-ui:FrontEnd/Modding/ModsBrowser.lua:65-79` | ModBrowserSetDeleteButtonState has a Lua producer: InstalledPanel calls it during RefreshMods, after check-handler registration, with false,false. ModsBrowser subscribes its display handler. The native contribution is the LuaEvents bus, not an independent engine producer that must fabricate this notification. Child-before-parent construction can call it before the parent's subscription exists. |
| C2-EVENT-08 | BINARY | UI-LUAEVENT-REGISTRY; UI-LUAEVENT-CALL | Looking up a LuaEvents name lazily produces the event object backed by context subscriber lists. event(args...) and event.Call(args...) dispatch synchronously to the currently registered callbacks and return zero values. The event object used for __call is not forwarded as a payload argument. A call with no subscribers is a successful no-op; it is not queued for later replay. |
| C2-EVENT-09 | BINARY | UI-LUAEVENT-SUBSCRIPTIONS | Add(fn) appends to the current context's list, permits duplicates and returns the same callback value. It does not invoke it. Count() returns one numeric count for that local list. During Call, callbacks within each visited list run in registration order with the original argument count; that list's length is captured before traversing it. Cross-context traversal uses the registry and has no promised context order. A callback's return values are discarded. |
| C2-EVENT-10 | BINARY | UI-LUAEVENT-METHODS | The examined LuaEvents event object installs Add, Call, Count, Remove and RemoveAll and a __call adapter. It does not install the system-event CallImmediate method. Do not infer its API from C3b's generic event adapter. Uncaught Lua callback errors are not converted into a successful bus result by this dispatcher. Mutation/removal during a dispatch remains outside the bounded rule. |
| C2-EVENT-11 | BINARY | UI-SYSTEMEVENT-ENQUEUE | Ordinary SystemUpdateUI posting appends a separate event record to the active native queue buffer. The examined enqueue operation does not search for or coalesce equal type/tag pairs. Two identical posts produce two records. This establishes enqueue behavior, not the eventual frame/drain schedule or global order across different producer threads. |
| C2-EVENT-12 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:19-41,259-298`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:571-573` | The cold MainMenu ordering is shown-handler entry → ActivateDLC returns → LoadPreGameSettings returns → cursor restore → ordinary SystemUpdateUI(RestoreUI,"MainMenu") post → shown-handler return. Its registered RestoreUI handler runs through the later queue dispatch, not as a LoadPreGameSettings side effect. EUI subscribes ResetCache to AfterModsDeactivate/AfterModsActivate; those event producers' ordering must be kept separate from this explicit Lua sequence. |
| C2-EVENT-13 | UNKNOWN | MEASURE-C2C-EVENT-QUEUE | Native buffer swap/drain timing versus update/draw, FIFO delivery across frames/threads, reentrant posts during a drain, cross-context ordering and error/removal interactions still require a sequence trace. Later post distinct and duplicate SystemUpdateUI tags, put markers before/after post and inside handlers, and capture update/draw boundaries. An explicit C3c test pump is allowed as a fixture boundary; calling it a native frame schedule is not. |
| C2-EVENT-14 | UNKNOWN | MEASURE-C2C-PREGAME-EVENTS | Observe all indirect events around initial pre-game load, ActivateDLC rebuild and shown-handler reload before asserting the complete original producer sequence. The direct EXE load path has no RestoreUI dispatch; no unobserved event is to be synthesized to bridge an UNKNOWN provider. |

For the first InstalledPanel refresh with no subscribers, the observable
result is simply no callback. A subsequent Add does not retroactively receive
that false,false pair. Later refresh/selection notifications carry the exact
two or three arguments supplied by Lua, including its optional text label.


## C4e addendum

C4-CALLBACKS-09 narrows GameplaySetActivePlayer.Add for one explicit nil and a dense subscriber list: return one nil, append no subscriber and invoke nothing. It is not a universal nonfunction acceptance rule for every event. Other established event-family dispatch rules remain separate.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
