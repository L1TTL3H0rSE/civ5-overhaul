# C6q: bounded event routing and normal drains

The checked native AI status and queued Lua AI progress paths use the **intermediate** queue (the middle queue in C6o). The checked native ActivePlayerTurnStart and UI-thread ScoreDirty paths use **gameplay**. Event names and numeric record kinds alone are insufficient to select a queue.

This is a static contract for the original executable identified in the JSON. Selected code, registration and string spans were compared byte for byte with the prepared research image. No game, engine, client, NoCEG or JVM was executed for this slice. The evidence classes are eight **BINARY** rules and two **UNKNOWN** boundaries. The 24 examples contain supplied inputs, not observations of an AI phase.

| Producer path | Event identity | Queue | Rule |
| --- | --- | --- | --- |
| Native PublishPlayerTurnStatus, status 0 | AIProcessingStartedForPlayer | intermediate | C6Q-ROUTE-01 |
| Native PublishPlayerTurnStatus, status 1 | AIProcessingEndedForPlayer | intermediate | C6Q-ROUTE-01 |
| Native PublishPlayerTurnStatus, status 2 | Distinct record; Lua name unresolved here | intermediate | C6Q-ROUTE-01 |
| Native PublishPlayerTurnStatus, any other signed status | No record from this entrypoint | none | C6Q-ROUTE-01 |
| Lua AIProcessingStartedForPlayer.Call | AIProcessingStartedForPlayer | intermediate | C6Q-ROUTE-02 |
| Lua AIProcessingEndedForPlayer.Call | AIProcessingEndedForPlayer | intermediate | C6Q-ROUTE-02 |
| Native PublishActivePlayerTurnStart | ActivePlayerTurnStart | gameplay | C6Q-ROUTE-03 |
| Score dirty setter, posting branch on designated UI thread | SerialEventScoreDirty | gameplay | C6Q-ROUTE-03 |

The named routes join the actual name registration, factory and Add/Call bridges to the queue selector, record builder, matching listener-table slot and normal dispatcher. Status 2 has only a native route here. This table does not classify CallImmediate, arbitrary event producers, or every method of a named event. The public vector label `native_status_2_name_unknown` is an analyst label, not a Lua API name. Payload conversion is outside the contract.

For C6Q-MIDDLE-01/02, a normal intermediate drain first tries its reentry lock. A held lock returns without changing buffer roles or invoking callbacks. On admission it swaps its two buffers, clears the newly writable half, and walks the old half once in stored order through the type-handler table. Callback posts append to the new writable half. Recursive drains deliver nothing while the outer drain holds the lock. At the next admitted drain, those posts become the delivery batch, and the previous delivery half becomes writable and is cleared. The previous batch is not replayed.

For C6Q-SYNC-01, a normal gameplay drain first acquires its lock, retires records and transfers eligible pending records. If the **entire resulting delivery buffer** is nonempty, it calls the core synchronization helper. It then invokes callbacks only for the new suffix after the stored consumed offset. A retained-only delivery buffer therefore calls the helper but delivers no new callbacks; an empty buffer produces neither helper call nor callbacks. The dispatcher may still be called with an empty range. Gameplay callback posts miss the selected suffix. These examples supply the retained prefix and eligible new suffix; they do not implement their selection or future lifetime.

C6Q-SYNC-02 specifies a call boundary:

| Supplied observations at the helper | Selected path |
| --- | --- |
| Native busy predicate returns false | none |
| Busy true, shared backend, same executor identity | none |
| Busy true, shared backend, different executor identity | shared synchronization path |
| Busy true, worker backend, missing worker | none |
| Busy true, worker backend, same thread | none |
| Busy true, worker backend, different thread | worker synchronization path |

The missing-worker row models the helper's branch inputs, including a busy result obtained earlier. It does not assert a stable native state in which the C6o worker busy predicate is true without a worker. No simultaneous snapshot or concurrent transition is inferred. Selecting a synchronization path does not establish a completion guarantee or the value of a later busy read.

For C6Q-ORDER-01, the identified local pump calls gameplay, intermediate, then serial consumers. Under normal modes, available locks, stable context, no concurrent producers and a supplied eligible gameplay batch, a gameplay callback's intermediate post can join the later intermediate drain in that pump. An intermediate callback's gameplay post misses the earlier gameplay invocation. Same-queue posts miss their current batch. The examples model only gameplay and intermediate callbacks and record the final serial call without simulating its batch.

The intermediate consumer has no direct gameplay eligibility, retention or core synchronization call before its type handler. That fact cannot supply a busy value inside an AI callback: earlier pump work and arbitrary callback code may affect the core. C6Q-BOUNDARY-01/02 preserve the missing AI-phase observations, synchronization completion semantics, gameplay retention/eligibility/cancellation writers, record/replay modes and outer-frame relationship. This slice does not establish either a blanket AI-busy rule or one pump per UI frame.

The JSON is the canonical rule/status/provenance/limits artifact. `contract-vectors/c6q-event-routing.json` holds 24 literal examples: eight routes, four intermediate drains, six synchronization branches, four gameplay drains and two local-pump cases. `client/tools/c6q_routing_check.py` exposes `validate(spec, self_test=False)`, where `spec` is a pathlib Path to the public spec directory. It uses only stdlib and these public JSON files, pins a canonical contract hash and a vector hash after CRLF-to-LF normalization, and rejects intentional semantic and scope corruptions. The checks establish consistency of these fixed examples, not original runtime compatibility. No shared suite hook is changed in this slice.

## C6r continuation

[c6r-root-order.md](c6r-root-order.md) qualifies selected enclosing-root actions
and direct calls. That entry has an earlier distinct queue and a native busy
read gating gameplay before intermediate/serial and a later state/helper pair.
It is a different entry from the local pump specified above. Consumer calls,
delivery, nested callbacks and complete UI-frame scheduling remain distinct.
