# C2-LIFETIME — initialization, visibility and cleanup

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-LIFETIME-01 | BINARY | UI-LIFETIME-INIT | Hidden and deferred are independent. Hidden child contexts without DeferLoad initialize eagerly in declaration order, before the parent's paired Lua. DeferLoad=true suppresses their context initialization until a show request; the first SetHide(false) clears deferral and initializes them. |
| C2-LIFETIME-02 | BINARY | UI-LIFETIME-SHOWHIDE | SetShowHideHandler stores/replaces the callback; registration itself does not call it. After paired Lua finishes, an installed handler receives `(currentHidden, true)`. The initialization flag is a second boolean argument, not a separate event. |
| C2-LIFETIME-03 | BINARY | UI-LIFETIME-SHOWHIDE | On an initialized context, SetHide changes its Hidden state and invokes the registered handler synchronously with the one argument `hidden`; a Lua second parameter is therefore nil. Repeating SetHide with the same value still calls the handler. Do not suppress it as an idempotent state change. |
| C2-LIFETIME-04 | BINARY | UI-LIFETIME-VISIBILITY | Hiding a parent suppresses rendering, input traversal and update traversal into that branch; it does not overwrite all descendant Hidden flags or deliver synthetic child show/hide callbacks. Hidden branches still exist and can be looked up. |
| C2-LIFETIME-05 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:19-41`; `game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:6-26` | MainMenu's shown handler loads the logo, performs the cold-load DLC/pre-game sequence when IsHotLoad is false, and posts SystemUpdateUI(RestoreUI,"MainMenu"); its hidden handler unloads the logo. FrontEnd's shown handler sets the atlas and queues MainMenu. Initialization callbacks must therefore use the real initial hidden flag. |
| C2-LIFETIME-06 | BINARY | UI-LIFETIME-CLEANUP | Context cleanup calls an installed shutdown handler before recursively releasing owned child controls and before releasing the context's Lua thread. Children are visited in their stored order. This ordering is for normal cleanup, not a promise about reentrant destruction from a callback. |
| C2-LIFETIME-07 | UNKNOWN | MEASURE-LIFETIME | Shutdown requested during update/dispatch, DestroyChild/DestroyAllChildren reentrancy, load failures, duplicate IDs, stale references and callbacks that destroy their own parent require measurement. Later use a small authorized nested context tree with trace-only handlers; log enter/exit, visibility flags, destruction and references at every boundary, including repeated hide/show and deferred first show. |

The menu's StagingRoom and TouchControlsMenu declare DeferLoad; the remaining
hidden children cannot be pruned from a **startup** dependency closure merely
because they are hidden. Their interiors need not be rendered for the M1
reference, but their initialization side effects must not be silently omitted.
