# C2-TIME — update delivery and menu time inputs

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TIME-01 | BINARY | UI-TIME-REGISTRATION | SetUpdate stores/replaces one callback and enables its update participation. It does not invoke the callback during registration. ClearUpdate releases the callback and disables future update calls; it does not invoke it one final time. |
| C2-TIME-02 | BINARY | UI-TIME-TRAVERSAL | When the UI driver steps a visible context with delta d, its registered update callback receives d, then child update traversal occurs in child order. The examined path forwards the float delta; it does not synthesize a fixed 1/60 value. Hidden and mouse-over-suppressed child branches are skipped. |
| C2-TIME-03 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:165-250`; `game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:6-26` | These two menu Lua files do not install an update callback. MainMenu calls os.date("!*t") at initialization for promotion visibility. Its three promotion intervals end in November 2013; for 10 October 2026 all three buttons are hidden. Preserve the supplied date input and unchanged Lua comparison. |
| C2-TIME-04 | CORPUS | `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:27-36,40-50,55-64,69-78,84-93,98-107,115-124` | Hover branches contain AlphaAnim controls, including Bounce speed 1 with AlphaStart 1.5/AlphaEnd 1 and Once speed 1 with AlphaStart .2/AlphaEnd 0. A steady reference must keep the pointer off those buttons. Timing their visible transitions is a separate measurement, not proof from their declared Speed. |
| C2-TIME-05 | UNKNOWN | MEASURE-TIME | Delta units at the application source, monotonicity, first/large delta, pause/focus/minimize cadence, native animation phase, os.clock semantics and turn-timer semaphore nesting/underflow are not resolved by this static pass. Later log timestamp, delta, callback index, focus/minimize state and alpha during idle/hover/resize; compare elapsed wall time and callback sum. Turn-timer measurements belong to a later loaded-game milestone, not M1's idle menu. |
| C2-TIME-06 | CORPUS | `game-ui:FrontEnd/Modding/CustomMod.lua:59-63`; `game-ui:FrontEnd/Modding/InstalledPanel.lua:475-490`; `game-dlc:UI_4K/Fonts/OptionsMenu.lua:277-302` | Eager hidden children can install update handlers at top level: CustomMod and InstalledPanel do so. This registration is not permission to execute their updates through a hidden ancestor; apply rule 02. The two OptionsMenu countdown registrations occur inside countdown-start functions. The absence of an update handler in MainMenu itself does not imply that its entire constructed subtree has none. |

The update vectors supply an explicit driver delta and test forwarding/order.
They do not assert that 0.016 means seconds in the original application, that
updates occur while minimized, or that every displayed frame produces one
callback. No timing was measured by launching anything in C2.

The [PostInit delivery continuation](../camera-postinit-delivery.md) specifies
the pending callback delivered before update on an eligible context step,
including post-call cleanup, replacement and caught-error behavior. It does
not qualify the driver's timing or bypass existing traversal gates.


## C4c addendum

C4-WIDGETS-01/02 specifies FlipAnim initialization rate and explicit SetFrame crop for C4b's two reached definitions. It does not supply the UI driver's wall-time units, first phase, pause/loop ordering or focus cadence; rule 05 remains open and MEASURE-C4C-FLIP names the original controls.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4e addendum

C4-ANIMATION contracts callback registration, explicit state operations and bounded supplied-delta AlphaAnim steps. It does not establish the native frame phase, delta cadence or reentrant behavior. Existing A6/Astra timing proposals remain required.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.


## C6t source-path continuation

[C6t](../c6t-delta-source.md) narrows the application-source part of rule 05
for the selected enclosing root path: a documented millisecond clock source,
an exact stored scale operand, the local unsigned reset-baseline branch and
conditional forwarding of a supplied finite stored delta. This source path
supports nominal seconds; it does not establish a bit-exact generated float
without the live floating environment. Initialization can precede a no-state
return, so the first delivered delta is not specified as zero.

The root pair and embedded virtual call have consistent reachability under
the scoped normal-completion assumptions. Concrete receiver identity and the
repeated function-reference gates remain explicit inputs. This does not prove
delivery to any particular SetUpdate handler, callback effects or complete
context traversal. Rule 05's cadence, focus/minimize, animation phase,
monotonicity/lifetime and turn-timer boundaries remain open. Existing C2
supplied-delta examples and their evidence class are unchanged.
