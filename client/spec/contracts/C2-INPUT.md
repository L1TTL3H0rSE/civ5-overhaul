# C2-INPUT — menu input routing

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-INPUT-01 | BINARY | UI-INPUT-CONSTANTS | Export the exact menu constants in the table below. Mouse callback slots are not Windows message numbers; never interchange them. |
| C2-INPUT-02 | BINARY | UI-INPUT-ROUTE | Traverse children in reverse creation order for input, skipping hidden and mouse-over-suppressed branches. Stop at the first consumed result. A context's own input callback runs after child routing and its own consume handling, only if those did not consume the message. A true result consumes; false/nil permits further routing. |
| C2-INPUT-03 | BINARY | UI-INPUT-HANDLERS | SetInputHandler stores/replaces one callback without immediately invoking it. Its message arguments are message,wParam,lParam. RegisterCallback stores/replaces one function per mouse callback slot; it is not an event list. The Lua button callback receives Void1,Void2,control,lastLocalX,lastLocalY. The first two default to zero. A function declaring fewer parameters may ignore the rest. |
| C2-INPUT-04 | BINARY | UI-INPUT-HIT | For integer coordinates and positive integer width/height, hit bounds are x…x+w−1 and y…y+h−1, further restricted by the current clip. Thus the integer point at x+w or y+h is outside. Screen-space position includes ancestor offsets. Physical mouse input first undergoes C2-SCALE conversion. |
| C2-INPUT-05 | BINARY | UI-INPUT-BUTTON | On the ordinary enabled, hovered left-button path, button-down arms the button and sets its pressed state; button-up while inside clears the pressed flag and invokes eLClick. A release without an armed press does not invoke it. Releasing outside cancels the click. The release records local coordinates used by the callback. Disabled buttons reject the ordinary button-click path. |
| C2-INPUT-06 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:49-109,252-256` | Main menu left-click callbacks request SinglePlayer, MultiplayerSelect, ModsEULA, OptionsMenu_FrontEnd, OtherMenu or PremiumContent popup; Exit calls Events.UserRequestClose. Do not attach an independent host click action in addition to the unchanged Lua callback. |
| C2-INPUT-07 | UNKNOWN | MEASURE-INPUT | Focus/capture ordering, hover enter/exit relative to state changes, double click, keyboard navigation/repeat, disabled-parent propagation, modifier timing, touch mapping and CheckBox/Slider/selection callback contracts need later observation. Log raw and logical coordinates, target, state and callback enter/exit for overlap, drag-out/re-enter, Tab/Enter/Escape and repeated keys; capture hover/pressed/disabled states. No clicks or messages were sent to the game during C2. |

| Table | Names and decimal values |
|---|---|
| Mouse | eLClick=0, eLDblClick=1, eRClick=2, eMClick=3, eWheel=4, eMouseEnter=5, eMouseExit=6 |
| MouseEvents | MouseMove=512, LButtonDown=513, LButtonUp=514, LButtonDoubleClick=515, RButtonDown=516, RButtonUp=517, RButtonDoubleClick=518, MButtonDown=519, MButtonUp=520, MButtonDoubleClick=521, MouseWheel=522 |
| KeyEvents | KeyDown=256, KeyUp=257 |
| Keys | VK_ESCAPE=27, VK_RETURN=13, VK_TAB=9, VK_SPACE=32, VK_UP=38, VK_DOWN=40 |

The constant table above names the exported spellings checked in the binary;
the vector set is the authoritative spelling check. Non-menu input APIs are
not resolved merely by their presence in C0's catalog.


## C4e addendum

C4-CONTROL-16 contracts Button:RegisterCallback with an explicit nil slot and a function: Lua numeric conversion selects slot zero, registration is silent. This closes CommonBehaviors without adding Mouse.eLclick. Other malformed inputs remain outside the rule. C4-EXPORTS extends message constants without changing callback-slot indices.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.
