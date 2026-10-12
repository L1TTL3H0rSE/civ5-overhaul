# C5c — turn-flow UI contract for M3 and M4

**ANALYST under decision 22 / 14a. C5b/C7b receive `client/spec` only.**
Target: the hash-bound DX11 executable identified in [c5c-turnflow.json](c5c-turnflow.json),
the installed corpus candidates and the owner's nine mod descriptors. Launch HEAD is
`223dfa146edb0a1f1167193ac6635af2307394ad`. No game or engine was run.

This addendum supplies 56 resolved rule groups, seven UNKNOWN groups and 200 synthetic
vectors. It qualifies static behavior and source-local order. It does not qualify
original-client execution, frame timing, source precedence or M3/M4 visual acceptance.
One of five areas is settled within its stated static scope: the positive-duration,
one-human timer contract. The other four retain material questions. Timer-enabled
original execution is also NOT RUN.

The machine-readable manifest contains every rule's provenance, source SHA-256,
area ID, enum inventory, popup bypass set and blocker-notification mapping. The
family tables and vectors are the implementer-facing examples. `CORPUS` means a
named installed Lua/XML candidate; `CORPUS-public` means the inspected public
engine source; `DATA` means recorded settings or the existing project/engine
contract; `BINARY` means a bounded static area. None implies a live VFS winner.
UNKNOWN proposals are in the manifest and [c5c-unresolved.md](c5c-unresolved.md).

## 1. Popup requests, visible contexts and mandatory decisions

Keep three independent states: native request bookkeeping by popup Type, the
UIManager queue by context/priority, and the core's outstanding gameplay choice.
Acknowledging one does not automatically settle the others. [C5-POPUPQ](contracts/c5c-popupq.md)
rules 01–12 provide the exact boundaries.

| Native request operation | Static result | Provenance |
|---|---|---|
| CvPopupInfo conversion | Type/Text; Data1–3, Flags becomes Data4; Data5 defaults to zero; Option1/2 | BINARY UI-C5C-POPUP/RequestPayload |
| Explicit suppression or paused game | Append request to the suppressed list | BINARY UI-C5C-POPUP/SuppressionDrain |
| Unsuppressed ordinary Type already open | Append to duplicate list; no new request event yet | BINARY UI-C5C-POPUP/Admission |
| Unsuppressed new Type, or bypass Type | Mark Type open and post the popup request event | BINARY UI-C5C-POPUP/Admission |
| Drain suppressed list | At most one ordinary request, plus eligible bypass Types; skipped ordinary entries remain | BINARY UI-C5C-POPUP/SuppressionDrain |
| Processed(Type,result) | Replay first duplicate of that Type, retaining membership; otherwise erase membership. Result does not select the queue action | BINARY UI-C5C-POPUP/Acknowledge |

`Flags` is payload, not UIManager priority. The request event does not itself emit
Shown/Processed. `Processed.CallImmediate` runs its consumers synchronously, but
a replacement popup request remains queued. A Type can be considered open before
Lua displays any context. Extended request text and Choice fields are not assigned
invented defaults. [Rules 01–05](contracts/c5c-popupq.md)

The context queue sorts unsigned priorities descending, inserts a new equal before
old equals, resolves Default to zero and Current to the head's priority. A lower
priority requeue is ignored. A replacement is inserted before head hide/show and
old-entry removal; the contract does not assume reentrant queue mutations are safe.
This queue and the native Type set are different mechanisms. [Rules 06–08](contracts/c5c-popupq.md)

The corpus prevents a universal request→visible→Shown rule: the CP pantheon handler
increments then emits Shown inside its noninitial show callback; the EUI tech tree
emits Shown before QueuePopup. Pantheon Escape/Return dismisses the nested confirmation
first and does not accept the belief. Only its Yes handler sends the choice.
[Rules 09–11](contracts/c5c-popupq.md)

CL5/CL6 already provide native mandatory state, notification commands and healthy
checkpoint rules. Acknowledging or closing the view leaves an unanswered native
choice blocking. v2 reload reconstructs required UI from fresh native readback and
notifications; it does not restore client popup handles, focus, selection or camera.
Original context-queue cleanup is statically established, but original native
request-queue serialization/reconstruction remains UNKNOWN. [Rule 12](contracts/c5c-popupq.md),
[C7-LOADFLOW-06](contracts/c5c-loadflow.md), Q-C5C-POPUP.

## 2. End Turn and return to the human

The core arbitrates blockers; the exe stores `canEndTurn` and transports the UI
callbacks. Do not add an exe priority sort over numeric EndTurnBlockingTypes.
The order is first eligible undismissed notification in its native ring, then
required promotion, then the first ready unit's hold/stacking condition. The manifest
lists every inspected notification mapping and its eligibility gate. The complete
enum inventory is identity data, not a promise that each value is emitted by this
particular core call site. [C5-ENDTURN-01/02](contracts/c5c-endturn.md)

For the active player, changing the blocker Type **or notification ID** stores both,
then publishes `EndTurnBlockingChanged(oldType,newType)` and UpdateEndTurn. An ID-only
change can therefore publish equal Type arguments. SetCanEndTurn emits dirty only
on a boolean transition; explicit UpdateEndTurn emits dirty every time. The stored
boolean must not be derived simply as blocker==NONE. [Rules 03/04/12](contracts/c5c-endturn.md)

| Human-visible phase/action | Required ownership and behavior | Rules |
|---|---|---|
| Needs orders | Original ActionInfoPanel selects the first ready unit for UNITS, STACKED_UNITS or UNIT_NEEDS_ORDERS | 05 |
| Promotion or mandatory notification | Use the first promotable unit or actual native notification lookup ID | 05 |
| VP End Turn click | Process ready linked units; with Shift also process all eligible ready units; reread the blocker before dispatch | 05/06 |
| Please Wait / remote wait | Run the source display logic and click guards; SP text alone does not prove disabled state | 07 |
| Explicit end turn | Native canEndTurn and AI completion gates; optional synchronous hook before completion send | 08 |
| Automatic end turn | Additional selection, remote wait, semaphore and move-slice gates | 13 |
| AI processing display | Source animation/privacy logic; animation completion does not own the human checkpoint | 11 |
| Human start publication | Core turn work and unit-cycle/selection work precede its native publication | 09 |

The rule numbers in this table refer to [C5-ENDTURN](contracts/c5c-endturn.md).
ActivePlayerTurnStart/End are queued serial events; mode/timer events use a different
update buffer. A core call-site order is not a total delivered-Lua order across those
channels. Preserve synchronous return-bearing script hooks and CL5's owner-thread
suspended native stack. No recursive or cross-thread Update is introduced by this
contract. Global flush/coalescing/frame order remains Q-C5C-DISPATCH.

## 3. M3 input and interface modes

Native SetInterfaceMode changes reset mode-value to -1; selecting the current
nonselection mode toggles back to SELECTION, while SELECTION→SELECTION is a no-op.
CanDoInterfaceMode rejects NO_INTERFACEMODE and delegates mission-bearing modes to
the actual selected unit. CanHandleAction first permits legal control actions,
then applies city-selection, unit ownership/turn and mission/command/mode gates.
Use real action metadata and existing core predicates. [C5-MODE-01–04](contracts/c5c-mode.md)

Modifier semantics are route-specific: HandleAction's button mission path uses
Shift=false, while WorldView sends UIManager Shift. Research forwards its Shift
queue flag; ordinary city production sends alt, shift, !control. UIManager and UI
native key queries are separate providers with unqualified update synchronization.
Do not silently substitute one for the other or discard a production/research flag.
[C5-MODE-05–08](contracts/c5c-mode.md)

CL4/CL6 already expose mode/input state, native selection and relevant commands.
Synchronize the provider inputs before asking the core for legality; do not treat
the host's documented initial selection/mode defaults as proven original-load
behavior. Stale selection, OS focus/modifier timing and actual include winners
remain Q-C5C-INPUT.

## 4. Gameplay timer

The exe's popup increment/decrement bridge and interrupt are now tied to the public
game clock. Popup count and game semaphore are separate; interrupt increments only
the latter. Decrement to zero restarts the semaphore's end-turn tick. That tick is
not the current-turn/game-turn-start clock used to compute countdown progress.
Opening a popup alone therefore does not prove the visible countdown freezes.
[C7-TURNCLOCK-01/02](contracts/c5c-turnclock.md)

The positive-duration one-human clock is enabled only for the option, unpaused game
and GAMESTATE_ON. First turn and local unfinished AI hold display at zero. Expiry
uses elapsed **strictly greater** than maximum and the strict ten-slice movement
grace boundary. Duration comes from a manual value or independent maximum living
city/unit counts. Display rounds remaining seconds upward, floors at zero and passes
the unclamped fraction to the meter. [Rules 03–06](contracts/c5c-turnclock.md)

The CL5 report says the owner save has the timer option disabled. C5c did not rerun
that save or an enabled timer. The core processing deadline, held human decision,
gameplay countdown and popup semaphore must remain distinct. Positive-duration
static rules are settled; original enabled display timing and invalid timer
configurations remain Q-C5C-TIMER-REF.

## 5. Autosave, save wrappers and load

Original SP autosave uses absolute game-turn modulo, not rounds since a checkpoint.
Normal disabled/zero-interval/PBEM gates do not guard the Initial branch. Names are
`AutoSave_Initial_`, `AutoSave_Post_` or `AutoSave_`, followed by the DLL's save-formatted
calendar string and `.Civ5Save`. Retention attempts the same-phase file at
currentTurn−interval×kept only when that old turn is positive. It does not sort by
mtime to enforce a global count. Initial rotation uses `0ld` with a digit zero and
has no established atomic failure guarantee. [C7-AUTOSAVE-01–04](contracts/c5c-autosave.md)

The SP first-alive-player deactivation site requests Post before later turn-state
checks; the inspected regular Pre site is multiplayer-only. Existing M4-P1 remains
the approved private v2 policy: rounds 2/4/6/8/10 from H130 at healthy human return,
at most 20 private autos after successful publication. Record native request phase
and private publication phase separately. [Rules 05/06](contracts/c5c-autosave.md)

UI.SaveGame appends its suffix unconditionally and returns no Lua values; empty name
does nothing. QuickSave uses the loaded QUICKSAVE define in the quick directory class
and also has no success result. The source SaveMenu closes/rebuilds after a new local
save without checking persistence. Keep the existing safe private v2 publication
and visible failure contract. Native IO/error presentation remains unqualified.
[C7-SAVEWRAP](contracts/c5c-savewrap.md)

LoadMenu's selected-path event is an intent followed by disable/dequeue. It is not
equivalent to directly calling UI.LoadSaveFile. The native event consumer stops an
existing game before cleanup/loading; the loader resets players then slots. Its
UIManager stop cleanup empties the context queue before game-view context cleanup.
The base LoadScreen handler consumes Escape/Return, activates only after completion,
then calls LoadScreenClose, unpauses SP and lifts popup suppression. Complete native
context creation/event delivery/failure rollback remains Q-C5C-LOAD-BOOT.
[C7-LOADFLOW](contracts/c5c-loadflow.md)

## Verification and handoff boundary

Run `python client/tools/contract_vectors.py --suite c5c` and `--suite c5c --self-test`.
Existing default/3d/sv/m4 vectors stay in their original suites at 1765/303/1068/191;
C5c is additive. These checks validate documents, references and rule coverage,
not engine or UI behavior. No UNKNOWN group is a passing vector.

The C5b and C7b handoff addenda identify which old questions are narrowed and which
CL5/CL6 providers already exist. Raw analysis remains private to the analyst.
No decompiled implementation, private location or binary patch belongs in the
implementer contract. The provenance report records tool choice, elapsed estimates,
measured startup/export costs, gates and retained evidence identities.
