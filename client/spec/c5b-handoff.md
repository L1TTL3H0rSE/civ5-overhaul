# C5b implementation handoff — M3 human turn

ANALYST C5a under decision 14a. The implementer receives **client/spec only**.
Build on C4b's M2 client and the merged CL3 turn ABI. Do not use private binary
analysis as implementation material or replace the existing UI framework.
This contract pass did not launch a game, engine or client.

Read `m3-turn-contract.md`, `m3-turn-actions.json`, `m3-command-map.json`,
`m3-turn-event-flow.md`, C5 families/vectors and `c5a-unresolved.md`. The original
M2 contracts and unresolved gates still apply. The pinned ABI is provisional
CL3 `b58199391329cc92c443bfeb6a0b5bdc1f7ae136`; re-read the merged header and
command definitions before coding. An ABI addition is not resolved merely
because a new function name exists: validate its offered choices, side effects,
refusals and standalone replay equivalence.

## Ordered slices

1. **Keep the M2 baseline reproducible.** Preserve its source selection,
   context/load graph, nine-mod profile, loaded database, asset hashes, P2
   geometry and original Lua. Record the exact client/core commits. Run C4b's
   existing acceptance before adding turn input. Do not silently select the
   other WorldView override to make a hotkey work. Output: M2 baseline and an
   explicit list of inherited unresolved gates.

2. **Close the minimum engine integration needed by the canonical script.**
   Send G01/G02/G03/G05/G07/G12 to the engine track as concrete dependencies:
   fortify and its legal offers; inbound selection/city/mode/focus/modifier
   state; notification activation/dismissal; exact production queue flags;
   ready-unit helper semantics; L128→R129 resume plus callback/script lifecycle.
   A UI shadow object cannot satisfy DLL Game.CanHandleAction, which reads
   the host's own UI adapter. Establish where direct DLL Lua mutations become
   one player_v1 command. Output: agreed, committed ABI extensions and refusal
   examples. Do not enable a raw DLL mutation fallback while waiting.

3. **Implement one command adapter and preserve ownership.** Reuse native
   Game/Player/City read bindings. Supply executable-owned Network/UI providers
   from the contract, translating only qualified variants in the map. Resolve
   runtime action IDs through GameInfoActions and loaded symbols. Store no
   borrowed JSON pointer across another ABI call. Enforce current generation,
   phase/player/turn/entity, sequence, legal choice and one-submit behavior;
   distinguish rejected, error and NULL. Output: command/reply trace and focused
   valid/stale/wrong-owner/duplicate/refusal checks, without a duplicate engine
   command hidden behind Game.HandleAction.

4. **Connect selection and original action controls.** Implement the inbound
   state bridge before using Game.CanHandleAction. Preserve CycleLeft/Right,
   ribbon selection, standby/auto-cycle predicates, the two visibility versus
   execution checks, confirmation popups, source hotkey/modifier/focus routing
   and modal consumption. Track Lua-origin versus native-origin selection
   events. Keep world-target modes explicitly on the map line. Output: C5-INPUT
   and SELECT behavior vectors, including no selection and selected-unit death.

5. **Connect raw callbacks and qualified Lua delivery.** Copy and drain native
   records in order; record unresolved mappings instead of dropping them. Keep
   raw capture sequence distinct from context delivery/update/frame order. Reuse
   C2/C4 event registration and teardown. Resolve synchronous GameEvents
   ownership with CL3; replaying TestAll after the core decision is incorrect.
   Do not double-run internal script listeners or reconstruct opaque payloads.
   Output: Q06/Q07-qualified mapping and event trace with origin and nesting.

6. **Finish notifications, popup choices and scheduled refresh.** Preserve native
   notification IDs and MayUserDismiss; activate the correct native action.
   Convert each AddPopup overload only after Q09 resolves the 13-field producer
   mapping. Let original Lua own its shown/processed emissions, including
   TechTree's early shown. Keep queue priority, focus and semaphore balance;
   handle cancel/player change without choosing gameplay. Preserve TopPanel,
   UnitPanel and civ-list Lua coalescing; qualify native setDirty mapping
   separately. Output: notification/popup/dirty behavior vectors plus reference
   trace. Do not globally debounce all events.

7. **Execute the turn through the documented callback boundary.** Reproduce the
   ActionInfoPanel preliminary helpers and final blocker branch. Call end_turn
   once only when the source and core allow it. Keep the same opening thread;
   a nested message loop must not admit arbitrary gameplay while the core is
   busy. Only documented pending diplomacy reads and its explicit offered answer
   may reenter; bound the wait, preserve modal state and close on an incomplete
   turn. Show native AI progress through the original privacy rules and screen
   animation lifecycle. Handle required world-animation acknowledgements and
   autosave trigger observation according to the engine agreement, without
   writing to owner files. Output: one R129→H130 round with no guessed response.

8. **Compare the same script in three places.** Bind the reference entities,
   choices/modifiers and phase checkpoints first. Run the standalone CL3 replay,
   then embedded-core client, then compare both to the authorized Astra real-game
   reference. Compare per-command outcomes/projections and the post-turn UI,
   events and HUD, not merely an ending turn number. Keep timing/raster mismatch
   separate from state/command mismatch. Repeat from the same preserved input
   to establish repeatability; count untouched conditional actions separately.
   Output: M3 acceptance report with execution, repeatability, conformance and
   coverage, plus unresolved fields. C5a's schema validation is not this report.

## Blockers and priorities

The canonical turn is Rome Library plus two Warriors and Pathfinder fortified,
then one manual End Turn from T129 to T130. These are CL0's recorded actions,
not a license to replace them with skip. A no-orders unit panel, successful
production push, or a T128→T129 host run alone does not meet that script.

The command map has 204 entry-point/variant rows: 15 bounded mappings,
175 ABI gaps, 6 client provider rows and 8 map provider rows. These are coverage
rows, not 175 independent engine features. Twelve gap groups collapse shared
causes. In particular UI selection, notification and lifecycle gaps can block
many rows at once. The lexical Network.Send frontier has 46 names: 42 gameplay
names classified, four outside the owner SP turn (chat, unready, options sync,
extended game). No lexical frontier is a runtime offer census.

Conditional belief/free-tech/city-event/congress/deal choices remain mandatory
when actually offered. They may be implemented after the minimum canonical
dependencies, but cannot be claimed covered from the one Rome turn. If an
unexpected required choice appears during the reference or client run, stop and
record it rather than choosing a default or rerouting to an unrelated command.

## Contract verification and consumer conventions

Use `python client/tools/contract_vectors.py --self-test` and the default suite;
also preserve `--suite 3d` and its self-test. This pass adds 152 C5 vectors to the
unchanged 791 default vectors, total 943; 3D remains 303. Provider families each
have at least three vectors, computational families at least ten. The current
validator checks schema, provenance and references only.

C5 vectors use `input.stimulus` to describe isolated source/provider state and
input. Native-event vectors describe already constructed event payload fields,
not a recipe for converting CL3 raw callbacks whose mapping is UNKNOWN. A source
handler vector starts after the indicated callback is delivered and uses the
specified core read results; it does not assume the real frame schedule. Values
such as IDs 87/19 are synthetic. Expected call order is source order within that
handler, not an original cross-context delivery trace. Viewport/scale identify
the inherited profile even for non-geometric behavior.

Implement only the focused checks needed for the changed behavior, using the
existing client test/runner infrastructure. Keep a clear NOT RUN for a family
without a behavior driver. Preserve unknown rules as measurement requirements;
none is a passing vector. Re-read current relevant coding skills and do one
final scope/complexity review when implementing; this analyst handoff contains
no new dependency or renderer choice.

Strategic view remains the owner's pending decision. The scope delta is listed
separately in `m3-turn-contract.md`; no map framework or strategic-map acceptance
is selected by C5a.
