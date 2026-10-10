# C2-POPUP — menu context queue

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-POPUP-01 | BINARY | UI-POPUP-PRIORITIES | MainMenu=0, LegalScreen=1, SinglePlayerScreen=2, MultiplayerSelectScreen=3, ModsEULAScreen=4, OtherMenu=5, OptionsMenu=55, Current=9999, Default=10000. Default is converted to priority zero; Current adopts the current head priority, or zero for an empty queue. |
| C2-POPUP-02 | BINARY | UI-POPUP-QUEUE | Sort by descending unsigned priority. Insert a new equal-priority request before the older equal-priority entry. Only the head is the active popup. QueuePopup is synchronous with respect to its visibility transitions. |
| C2-POPUP-03 | BINARY | UI-POPUP-QUEUE | When a new head is inserted, hide the previous active popup first, then show the new head. Calls reach SetHide and hence the show/hide handlers synchronously. A lower-priority insertion leaves the existing active popup unchanged. |
| C2-POPUP-04 | BINARY | UI-POPUP-DUPLICATE | There is at most one final queue entry per context. Requeueing the same context at a lower priority is ignored. At equal/higher priority, insert at its new place and remove the old entry. Requeueing the active context at its equal priority can therefore produce hide then show on the same context; it is not a no-op. |
| C2-POPUP-05 | BINARY | UI-POPUP-DEQUEUE | DequeuePopup hides a found context and removes its entry. If it was active, show the new head afterward. Removing an inactive context still calls its hide handler but leaves the head unchanged. Nil or an absent context is a no-op in a normal queue with a valid active head. |
| C2-POPUP-06 | CORPUS | `game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:21`; `game-ui:FrontEnd/MainMenu.lua:51,59,68,89,98,121,254` | FrontEnd queues MainMenu; its buttons queue child screens at named priorities. MultiplayerGameLaunched dequeues the MainMenu context. A popup is an existing context, not a newly constructed generic dialog. |
| C2-POPUP-07 | UNKNOWN | MEASURE-POPUP | Reentrant queue/dequeue inside show/hide, all focus/modal-blocking interactions, UI.AddPopup request-to-event routing and modal-stack operations beyond this queue remain unresolved. Later log queue calls and callback enter/exit while opening/closing menu options and a nested confirmation, including equal priority and inactive removal in an authorized probe. Record input target and active context each step. |

The ordinary visibility flag and the manager's active-popup participation are
different. A queued context does not become a child in a new layout coordinate
system. Queue tests begin with initialized, hidden contexts to make the
observed transitions unambiguous.
