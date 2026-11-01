# SetPostInit delivery — bounded consumer contract

2026-11-01. Evidence: accepted C2 context-load/time artifacts plus fresh bounded native producer verification. This document contains behavior only and is suitable for the separate client implementer. No client implementation or runtime conformance is claimed here.

**The delivery point is the next eligible context step, before that context's ordinary update and before stepping its children. It is not the end of the context's Lua file or the return from loading a context.** This closes the missing producer dependency for CameraView's CPK timer.

| Rule | Evidence class | Required behavior |
|---|---|---|
| POSTINIT-01 | BINARY; existing C4-SURFACE-03 | `ContextPtr:SetPostInit(function)` registers/replaces one callback on that context and returns zero Lua values. Registration invokes nothing. Preserve existing exact-stack/receiver/function validation; do not newly accept nil as a clearing operation. |
| POSTINIT-02 | BINARY; accepted C2-TIME producer | On an eligible context step, check its pending callable postinit independently of whether an update callback is registered. Invoke postinit with **zero Lua arguments**: no implicit self, delta, or initialization flag. |
| POSTINIT-03 | BINARY | On the ordinary returning path, release/clear the stored postinit callback **after** its invocation. A subsequent step does not invoke the consumed callback again. The callback's return values have no consumer-visible effect. Do not clear before the invocation or schedule it as an unqualified repeated update. |
| POSTINIT-04 | BINARY | After postinit returns and its slot is cleared, read the current update registration and invoke it using the supplied step delta under the existing C2-TIME rules. An update registered by postinit is eligible **in that same step**. Then traverse children in existing order and under existing visibility/suppression gates. |
| POSTINIT-05 | BINARY | Replacing postinit before delivery leaves only the latest callback. Registering a new callback later, after the earlier delivery has returned, makes it eligible on a subsequent step. On the normal non-reentrant path, a replacement registered from inside the running postinit is removed by the native post-call clear of the same slot; it is not retained for the next step. |
| POSTINIT-06 | BINARY; existing protected-call wrapper | A normal Lua error caught by the native protected-call boundary is reported by that boundary and still reaches postinit cleanup, then the remaining update/child-step path. Do not automatically retry the failed callback each frame. This excludes fatal native failure, allocation failure that escapes the examined path, coroutine/yield policy and nested UI-step reentrancy. |
| POSTINIT-07 | BINARY + existing C2-LOAD/C2-TIME | Preserve the synchronous context-loading order: constructed controls/children, then own paired Lua and initialization show/hide behavior. Postinit is a later step event, not an additional synchronous load-completion hook. Hidden/suppressed child branches that the existing step traversal skips receive neither this postinit delivery nor their update during that traversal. Do not bypass a hidden ancestor just to deliver postinit. |

“Once” means consumed per pending registration on the normal returning step, not once forever per context lifetime. The native dispatcher retains no checked 'only first initialization ever' condition in this registration/delivery path. Reentrant stepping, replacement during reentrant stepping, context destruction/reload inside a callback and iterator mutation remain outside this bounded contract.

For an ordinary completed CameraView load, this produces the necessary chain:

1. CameraView top-level code constructs its timer; the timer registers shutdown and postinit, then top-level execution returns.
2. The first eligible step delivers the timer's postinit closure. That closure calls its supplied `onReady(timer)` itself; the engine did not supply the timer argument.
3. CameraView's `onReady` calls `CreateTask`, which attaches `SetUpdate`. The same context step can now call this update.
4. The CPK timer uses its own `os.clock` interval accounting. Delivering update does not imply its 0.1-second viewport task fires immediately; report the actual next timer/math/provider frontier without supplying invented time or visible plots.

Suggested focused acceptance uses real lifecycle behavior rather than direct invocation of the stored callback: (a) an eligible context with pending postinit and no update reaches postinit -> newly installed update -> child step in one supplied-delta step; the following step omits consumed postinit; (b) a hidden ancestor suppresses the child until eligible; (c) before-delivery replacement, later re-registration, self-replacement and caught-error cases follow the rules above; (d) actual CameraView/CPK reaches `onReady -> CreateTask -> SetUpdate`, then either real viewport publication or the next precise missing dependency.

No claim is made about native first-frame wall time, paused/minimized cadence, os.clock equivalence, full scene visibility or visual acceptance. Existing C2-TIME/C6t boundaries and required project acceptance stay in force.

## Accepted client integration (2026-11-01)

`c77181f` (merge `c5a88ee`) passed full native build/cold lifecycle checks and one
qualified M2 run. Original CameraView/CPK Timer delivers PostInit -> nested
SetUpdate -> three actual updates; its interval task flushes three pending
requests and all three original YieldIconManager receivers complete. Independent
source and runtime/visual review PASS; terrain/HUD/Rome and read-only state are
preserved. Existing four Lua chunk failures and global diagnostics are unchanged.
No qualified camera event or PlotEnter/Leave publication occurs: dynamic viewport
remains NOT RUN. Sparse-table JSON does not prove an empty response set.
Evidence: `E:/civ5-terrain-ui-20261101/camera-postinit-acceptance/`, full raw run
`E:/civ5-remote-transfer-20261101/camera-postinit-m2-c77181f/`.
