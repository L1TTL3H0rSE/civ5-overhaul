# C6o follow-up for the engine and client tracks

**ANALYST 14a, PARTIAL.** Source contract: [c6o-ui-scheduling.md](c6o-ui-scheduling.md),
fixed examples: [contract-vectors/c6o-ui-scheduling.json](contract-vectors/c6o-ui-scheduling.json).
`python -B client/tools/contract_vectors.py --suite c6o --self-test` checks
16 rules, 41 supplied examples and 16 corruptions. No engine/runtime acceptance
is implied. These questions refine C5o Q4/Q11 and C5p Q1/Q2/Q7.

## Q1. Selection-list capability — CL-запрос

Implement or verify `UI.CanSelectionListWork/Found` against the entire current
engine selection list, using the engine unit capability methods. Include a
false head followed by a capable non-head entry, empty selection, invalid owners
and stale IDs. Preserve the engine read-admission/lifetime boundary. The EXE
adds no movement, busy or current-plot legality test. Public VP leaf semantics
are version-qualified; use the selected engine interface as authority.

This request supplies the missing native selection contract for C5o Q11. If
CL20 already implements it, report the matching contract row and checks instead
of adding a duplicate export. Client acceptance still requires the actual
InGame selection callback path to complete.

## Q2. Busy provider and callback phases — CL-запрос

Identify which engine scheduler state backs the busy result in each AI-progress,
returned-choice and idle window, and name any INTERIM mapping explicitly.
C6o closes the native predicate: asynchronous mode plus a positive signed
counter of the selected backend, with worker existence required for that backend.
Two same-load idle observations yield false; they do not establish AI-window
values. An admission read followed by compare-exchange is not an unconditional
counter assignment, and the supplied negative-counter example is not a runtime
occurrence claim.

The installed Lua returns early when busy, but that guard alone cannot prove
that the original makes no reads throughout all AI frames. Do not turn all
AI callbacks busy or widen read admission solely to remove an audit count.
If a correct phase mapping is not available, retain an explicit interim row
and record the missing evidence. Native phase measurement remains analyst work.

## Q3. Pending dirty merge and event pump — CL-запрос

Compare the engine's pending/live dirty contract with C6O-DIRTY-01/02/03:
ascending replay of pending true bits through ordinary setDirty, pending clear,
merge suppression, ScoreDirty at replay, and merge position relative to the
admitted asynchronous dispatch or synchronous Update. Record which existing
engine rows already cover these boundaries and which remain interim.

The identified local all-queue pump runs gameplay, intermediate, then serial;
its normal gameplay pass dispatches only its prepared suffix. Callback posts
need a later drain. These are local entry-point rules, not a complete frame
schedule. Keep the existing CL policy and synchronous Lua-fired CityView exit
explicitly interim where their enclosing path is unresolved. Queue eligibility,
retention/cancellation, the sixth auto-cycle gate and exceptional drain entries
are the next analyst gaps; no wholesale reorder is requested here.

C6q continuation: [c6q-event-routing.md](c6q-event-routing.md) identifies
checked AI-status producers as intermediate and native ActivePlayerTurnStart /
UI-thread ScoreDirty as gameplay. Its normal intermediate drain swaps and
clears buffers under a reentry lock. Gameplay calls the synchronization helper
when its entire resulting delivery buffer is nonempty, including a retained-only
buffer, then invokes callbacks only for the new suffix. A selected helper path
does not prove completion or a later busy value. The fixed cross-queue examples
supply normal modes, eligibility, stable context and no concurrent producers.

**CL-запрос:** replace any reliance on C5p's former blanket single-queue claim
with these qualified routes when preparing the next scheduler brief. Report
current interim differences; no unqualified whole-frame reorder is requested.

C6r continuation: [c6r-root-order.md](c6r-root-order.md) links selected actions
and direct calls in an enclosing entry. An earlier distinct queue precedes the
root busy read; false invokes gameplay, while intermediate and serial follow
independently of that read. A later single gate controls state tick then its
post-state helper. Consumer invocation does not prove admission or delivery,
and later busy reads are distinct. This narrows the enclosing-path gap while
leaving complete frame frequency, callback traversal and lifecycle open.

**CL-запрос:** when comparing the current scheduler with C6q, distinguish its
local all-queue pump from this busy-gated root entry. Report which existing
engineering path each models. Neither result assigns busy inside every AI
callback or requires a new measured-height export.

## Measured heights: engine requirement

The current [c6k-height-handoff.md](c6k-height-handoff.md) needs **no new engine
export**. Its implementer starts only from accepted main after C5q, in the
world-provider/context-7 scope agreed with Fable. If current metadata cannot
qualify the reference scenario, leave the request unresolved and name the
specific missing fact before requesting another export. C6n camera values are
an idle fixture, not generic camera defaults or an expansion of this brief.
