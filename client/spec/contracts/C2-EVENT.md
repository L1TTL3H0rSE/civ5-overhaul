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
