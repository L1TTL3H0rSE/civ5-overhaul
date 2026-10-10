# C4b implementation handoff — static loaded-game HUD

ANALYST C4a, decision 14a. The implementer receives **client/spec only**.
This handoff starts M2 alongside the M1 tail; it does not supersede C3f or
grant ownership of CL2. No game or engine was executed in this contract pass.

The target is the unchanged owner-profile in-game Lua/XML executing over the
**in-process x64 gamecore supplied by CL2**, with screen-anchored HUD pixels
at P2. The 3D world, rendered minimap terrain, city banners, unit flags,
plot help and world-anchored overlays belong to the later map line.
The minimap frame, fixed city/unit ribbons and fixed statistics belong to M2.

## Read first and keep the distinctions

Read `m2-hud-contract.md`, `m2-contract-families.md`, `m2-event-sequence.md`
and `c4a-unresolved.md`. Read the existing exact C2 rules before changing any
framework behavior. There is no parallel replacement UI framework in C4.

The current source graph is a conditional envelope: 183 instances, 135
effectively XML-hidden and 48 declaration-unhidden, including two deferred
contexts. **Those are not runtime visible/hidden counts.** The 2,653-file
asset union includes hidden windows and cached atlas candidates. It is not
the first-frame resident set or permission to skip files outside a guessed
visible subset. Different-byte override conflicts and actual activation
remain unresolved.

The gamecore ledger has 1,412 symbols (966 registered methods), 5,619 lexical
call sites and 2,523 member-read sites. Exact executed load/first-frame calls
are UNKNOWN. Two receiver-gap files retain 4,464 additional ambiguous sites.
All 340 CL1 client-only C++ entries remain listed; five have identified UI
bridge routes. Twelve bridge entries, including shared interfaces, are
documented separately. Their counts must not be added to 340 or conflated
with Lua calls. CL1's initial interval includes the saved AI remainder.

## Ordered implementation slices

Each slice should produce a reviewable trace or focused test before the next
depends on it. These are implementation checks, not a request to perform
native capture outside the owner-away Astra procedure.

1. **Resolve and freeze the input profile.** Consume the save/source hashes,
   nine-mod profile, selected Expansion2 set and entrypoint declarations.
   Apply C2-LOAD-25 and independent XML/Lua lookup. Retain all ambiguous
   candidates in diagnostics until the activation/import/include trace
   resolves them. Never change Enabled into Activated, rewrite the owner's
   DB or select an alternate file because it makes loading easier.
   Output: an ordered creation/source manifest with hash and parent per
   actual context, including failures, deferred roots and shared contexts.

2. **Establish the CL2 environment boundary before in-game execution.**
   Agree on compatible Lua state/ABI, object ownership, interface lifetimes,
   registration point and core-to-client callback transport. Use the core's
   Game/Map/Players/Teams/City/Unit/Plot/Deal bindings. Preserve nil object
   pushes and wrappers described in C4-CORE/C4-STATE. Keep EXE DB/GameInfo/
   GameDefines, UI and OptionsManager providers on the client side.
   Output: real loaded state can be read through core-owned bindings and
   native-shaped UI selection wrappers; no duplicate gameplay tables/model.

3. **Complete eager context execution using the existing framework.**
   Load hidden contexts and addin children, with only explicit DeferLoad
   delaying construction. Preserve include patterns/order, shared context
   guards, instance templates, context environments, return counts and
   registration lifetime. Preserve the installed missing VPUI_loader
   behavior instead of inventing success. Deferred companion hashes are
   retained without asserting that their chunks ran.
   Output: ordered chunk/handler-registration/error trace covering the
   resolved graph. A caught error with partial side effects is not a
   successful clean initialization.

4. **Provide the new loaded-state queries and metadata.** Implement the
   bounded C4-LOAD, C4-STATE and C4-MINIMAP providers on actual host/core state.
   Reuse exact C2 options/database/network/time rules where applicable.
   Instrument unresolved member access/calls in the replacement client to
   expose gaps without installing blanket no-op/nil/zero defaults. An
   instrumented candidate trace cannot itself establish native expectations.
   Output: focused rule/vector execution with expected return arities and
   no unsupported call silently represented as success.

5. **Connect engine producers and the two-way core boundary.** Use the
   measured sequence when available; obey the known local order now.
   SequenceGameInitComplete runs EUI and hidden-context initialization.
   Notification listeners exist before Lua requests rebroadcast; the core
   marks and later updates its notifications. Deliver core AddNotification/
   RemoveNotification through the real EXE event translation. Execute
   scheduled TopPanel/ribbon updates and the explicit initial EndTurn dirty
   handler. Preserve queued versus immediate transport and lifecycle cleanup.
   Output: emissions, deliveries, context identity, payload arity, update
   boundaries and errors. A hardcoded T128 event replay is only a test
   fixture; it cannot replace native producer rules or pass event acceptance.

6. **Render the screen-owned controls from unchanged source.** Reuse C2
   geometry, text, texture, instance, scaling and clipping. Add bounded
   Bar/TextureBar/Meter arithmetic and TextButton XML state setup. Verify
   remaining draw/state behavior through its proposals. Populate top panel,
   end turn, notifications/civ ribbon, unit/city ribbons, info/diplo corners,
   minimap frame and conditional IGE button from source/core/options.
   No-selection hides the selected unit/action area, not automatically its
   whole parent context or ribbons. Keep numeric calculations in Lua/core.
   Output: exact visible control/instance tree and draw ownership manifest,
   with unresolved formats/controls explicitly blocking their affected checks.

7. **Keep the map boundary explicit while satisfying execution dependencies.**
   World-owned contexts can query providers and register callbacks even when
   their pixels are outside M2. Agree with the map line on camera/plot hooks
   and opaque minimap texture metadata. A missing map provider is a documented
   dependency; a fake successful handle or skipping its Lua is not coverage.
   Treat the `Minimap` texture separately from overlapping frame draws.
   Output: no world-owned draw enters the M2 comparison membership; no
   screen-owned frame/ribbon draw is omitted merely because it refers to a city.

8. **Prepare P2 acceptance before examining any difference image.** Resolve
   T128 versus automatic T129 phase, final no-selection/modal/hover state,
   clock/animation phase, active options and all provider gates. Obtain the
   owner-away Astra reference by the specified normal-client procedure.
   Seal physical region geometry from the expected control tree and the
   predeclared membership. Resolve independent world compositing for
   translucent HUD pixels. Capture three cursorless frames at least 500 ms
   apart and compare with unchanged M1 tolerances. No post-hoc masks, world
   screenshot containing the target HUD as a backplate, shifts or substitutes.
   Output: hashes, expected/candidate states, region manifest, stability
   result, exact per-region differences and reasons for any blocked check.

## Stop conditions and reporting

Source identity, core ABI/coherence, engine sequence, target phase, missing
providers, unsealed regions and compositing have separate gates. Independent
implementation can advance while a measurement is pending; passing the final
M2 contract cannot. In particular, M1 framework success does not supply the
engine-fired in-game sequence, and CL2 successfully loading T128 does not
by itself establish the original EXE's HUD state.

Report four independent results:

- **Execution:** which actual contexts, callbacks, provider paths and draw
  controls ran; record failures and conditional/deferred exclusions.
- **Repeatability:** repeated loads/frames and their differences, retaining
  temporal state instead of sorting or masking it away.
- **Conformance:** behavioral checks and predeclared-region pixel comparison
  against independent native evidence; schema validation is a separate result.
- **Coverage:** resolved/unknown source winners, runtime call frontier,
  provider rules, hidden contexts and remaining map dependencies.

There is no approval here to edit installed assets, saves, launchers or the
reference bundle. Native measurements remain Astra work when the owner is
away, under the exact mechanism and limits in the acceptance procedure.
