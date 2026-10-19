# C6r: selected root-entry call order

The checked enclosing root entry calls an earlier, distinct queue before reading native core busy. It invokes gameplay only when that read is false, then invokes intermediate and serial regardless of that result. A later single gate read controls the current-state tick followed by a post-state helper.

This is an ordered projection of selected root-entry actions and direct calls, not a complete trace of the entry or its callees. Promotion, pending clear and early return are action markers. A consumer call does not prove lock admission, eligibility or delivery. The projection ends before rendering and state-transition continuation. It does not define a complete UI frame or how often the application invokes this entry.

The canonical JSON contains five **BINARY** rules and two **UNKNOWN** boundaries. Selected original/prepared source spans and full executable hashes were rechecked. Two preserved idle snapshots from one load corroborate the root/current/view object link only; their full hashes are inherited from the independent C6p review, while this task rechecks lengths, module identity and selected pointers. No game, engine, client, NoCEG or JVM was executed.

| Rule | Bounded behavior |
| --- | --- |
| C6R-ENTRY-01 | After the prelude, no current and no pending state returns zero before the selected queue/state portion. Pending-only admission promotes pending, clears it and calls the promoted state's begin method. An existing current state is not replaced at this entry check. |
| C6R-MODE-01 | A reached route uses its normal consumer when the mode controller is absent or `flags & 2 == 0`. Otherwise it uses an alternate body. The earlier queue stays unnamed; its controller is distinct from its normal receiver. |
| C6R-ORDER-01 | Earlier consumer, root busy read, gameplay if false, intermediate, serial, then the guarded state/helper pair. |
| C6R-GATE-01 | One later state-disable gate read controls the state tick and post-state helper together, in that order. There is no second root gate test between them. |
| C6R-IDENTITY-01 | The checked GameViewState constructor/vtable identifies its tick target. Only a supplied matching current identity at the call site yields the GameViewState marker; otherwise the marker is opaque. |

Entry observations are taken after the prelude, which can run callbacks. `current_state_at_tick` is a separate call-site observation: neither an earlier current pointer nor pending promotion supplies that identity. Examples assume valid object lifetimes and returning callbacks. Other current/pending mutations and nested calls are not simulated.

`state_disable_gate` is sampled after the consumers. When clear, the state tick and helper both occur. `gate_after_state_tick` optionally supplies a hypothetical gate change made by the returning state callback; it has no effect on this pair because the root does not re-read the gate there. A later render helper has its own gate reads, which are outside this projection. The marker `post_state_helper` does not claim a generic Lua ContextPtr:SetUpdate invocation.

The checker supports only reached normal routes. For a reached alternate route, `scope: unsupported_alternate_route` identifies the first unsupported route and supplies no accepted marker trace. This is a **checker scope result**, not a native refusal or early return. A gameplay alternate mode does not reject an example when root busy is true and skips that route. Mode fields on unvisited routes, and flags behind absent controllers, are not observations the native path must make. Mask 1 by itself does not select an alternate consumer.

The root busy result is observed after the earlier consumer. It is distinct from a later native busy read inside gameplay synchronization and from later reads in a state tick. No value is assigned to busy inside AI callbacks. This enclosing entry also differs from C6q's separate local gameplay/intermediate/serial pump, whose specified order has no equivalent root busy gate.

C6R-BOUNDARY-01/02 preserve whole-frame frequency, lifecycle continuation, alternate consumer behavior, callback effects, AI-phase busy, wait completion and runtime compatibility as unresolved here. Existing private SetUpdate/context/embedded-receiver work is only a follow-up source pointer. It does not establish actual Lua callback execution, complete context traversal, wrapper/error semantics or a generic UI tick rule in this contract. GameViewState internal scheduling and dirty-flush gates are also excluded.

The 14 literal examples cover empty entry, pending-only admission, existing current plus pending, root busy skip, closed state gate, three reached alternate modes, skipped gameplay alternate mode, absent controllers with irrelevant flags, normal flag masks, opaque identity and a gate change during the state callback. Expected projections are authored independently of the checker evaluator.

`client/tools/c6r_order_check.py` exposes `validate(spec, self_test=False)`, where `spec` is a pathlib Path to the public spec directory. It uses only stdlib and the two public JSON files, pins canonical contract provenance/status/limits and the vector corpus after CRLF-to-LF normalization, and rejects intentional semantic/scope corruptions. Passing these fixed examples establishes their consistency, not runtime acceptance. Shared suite hooks are integrated separately.


## C6t delta continuation

[C6t](c6t-delta-source.md) separately qualifies the selected clock source,
local integer reset rule and reached argument forwarding through the root
state/helper pair. The checker supplies an already stored finite binary32
delta; it does not invent the x87 environment or a generated delta value.
Root/helper reachability, concrete receiver identity and function-reference
gates are explicit. This narrows the earlier source pointer while retaining
the limits on actual callbacks, full traversal, frame frequency and lifecycle.
