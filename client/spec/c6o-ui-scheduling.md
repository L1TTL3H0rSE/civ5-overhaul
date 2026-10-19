# C6o: selection capabilities, core busy and UI scheduling

Analyst-only contract, decision 14a. Machine-readable twin: `c6o-ui-scheduling.json`. Independent supplied-input vectors: `contract-vectors/c6o-ui-scheduling.json`. No client/engine implementation changes or original-game execution.

C5o Q11 is resolved by the any-selected-unit capability rules below. C5p pending dirty merge is now identified. Native busy and the local queue pump order are established, while phase coverage and the complete frame schedule remain open.

Evidence is static original EXE plus existing idle snapshots. Fourteen complete function spans used for selection, busy, scheduling, pending merge and queue delivery are byte-identical between original and prepared EXEs. Full binary hashes are in the JSON. Raw addresses, instructions, decompilation and analysis scripts remain private on E:.

## Evidence aliases

- **EXE-C6O-SELECTION**: Lua registration and Work/Found bridges, selection-list scans, ID resolution, public ICvUnit1 CanWork/CanFound slots. Static original executable; selected function bytes matched the prepared executable.
- **PUBLIC-C6O-UNIT**: vp-src CvDllInterfaces.h ICvUnit1; CvDllUnit.cpp CanWork/CanFound; CvUnit.cpp IsWork/isFound. Public source checked read-only; VP-specific leaf rules are distinguished from exe rules.
- **EXE-C6O-BUSY**: Lua no-argument/thread/provider bridge; actual provider vtable identified in both existing idle dumps; native predicate and the two scheduler/worker counter paths read statically.
- **EXE-C6O-MERGE**: Pending/live dirty-bit sets, merge helper, core-update scheduling calls, and the ordinary setDirty ScoreDirty side effect.
- **EXE-C6O-QUEUE**: Normal gameplay-queue consumer, pending-to-delivery transfer, per-type dispatcher, all-queue pump, and queue selector for InterfaceModeChanged/LoadScreenClose.
- **DUMP-C6O-IDLE**: Two existing r5c-T128-idle snapshots from one load. Provider flags and counters read in this task; source SHA256 identities reused from C6l dump-verification manifest and file lengths rechecked. Not an AI phase capture.

## Rules

### C6O-SELECT-01 — BINARY

UI.CanSelectionListWork returns one Lua boolean: true iff at least one resolvable entry in the entire current unit selection list answers ICvUnit1::CanWork true. The scan follows list order, stops at the first true, skips unresolved entries, and returns false for an empty or entirely unresolved list. It is not restricted to the head unit.

Evidence: EXE-C6O-SELECTION.

### C6O-SELECT-02 — BINARY

UI.CanSelectionListFound follows the same any-entry rule using ICvUnit1::CanFound. Resolve each stored owner/unit-id pair; owners outside 0..63 resolve to no unit. A valid owner uses that player GetUnitByID. There is no extra active-owner, movement, busy, current-plot, or founding-legality check in either selection predicate.

Evidence: EXE-C6O-SELECTION.

**Limit:** A false capability remains false regardless of plot legality; engine caller admission and pointer lifetime still follow engine contracts.

### C6O-SELECT-03 — BINARY

Both selection bridges ignore supplied Lua arguments and return exactly one boolean; they do not perform an arity check. The normal public call has zero arguments. Temporary resolved unit interfaces are released before continuing/returning.

Evidence: EXE-C6O-SELECTION.

### C6O-SELECT-04 — CORPUS-public

In the checked VP source, CanWork forwards IsWork, which tests unit-info WorkRate > 0; CanFound forwards isFound, which reads unit-info IsFound. Thus these are unit capabilities, not canBuild/canFoundCity on the current plot. Keep the engine interface as the authority for its selected VP version.

Evidence: PUBLIC-C6O-UNIT.

**Limit:** Source-level interpretation for this VP tree, not a measurement of every loaded DLL build.

### C6O-BUSY-01 — BINARY

IsGameCoreBusy with nonzero Lua arity diagnoses and returns zero Lua results. With zero arity it returns one boolean. On a thread other than the designated UI thread, or with no provider, it returns false without calling the native predicate. Otherwise it forwards that predicate.

Evidence: EXE-C6O-BUSY.

### C6O-BUSY-02 — BINARY

The native predicate is false when asynchronous core execution is disabled. When enabled, one backend-mode flag selects either a shared signed outstanding-job counter or a worker-object signed counter. Shared mode returns counter > 0. Worker mode returns worker-present AND worker-counter > 0. Zero and negative counts are false. The other backend counter is irrelevant.

Evidence: EXE-C6O-BUSY.

**Limit:** Abstract field names describe this predicate, not new public API names. A phase label alone does not supply these inputs.

### C6O-BUSY-03 — BINARY

The asynchronous scheduler refuses a second update while the selected signed counter is positive. On admission it calls compare-exchange(counter, 1, 0) before dispatching/waking the worker: only an observed zero becomes 1; other values remain unchanged. The compare-exchange return value does not gate dispatch. Both worker paths execute ICvGame1::Update unless a separate skip guard is active, then decrement their counter. The zero-counter path therefore marks queued/running native update work before Update begins; this is not an AI-round flag. No nonnegative-counter invariant is established. The synchronous branch executes Update without this asynchronous busy counter.

Evidence: EXE-C6O-BUSY.

**Limit:** No claim that every ai_progress callback in the replacement engine has the same native thread/window. Negative-counter admission is a static supplied-state case, not a measured runtime state. Scheduling vectors assume no counter change between the admission read and compare-exchange; concurrent interleavings are not modeled.

### C6O-BUSY-04 — MEASURED

Both existing idle snapshots select asynchronous worker mode, have a present worker and worker counter 0, and evaluate the native predicate to false. Both resolve the same provider implementation.

Evidence: DUMP-C6O-IDLE.

**Limit:** Two snapshots from one load; no AI callback, returned choice, diplomacy wait, reentry or thread transition was measured.

### C6O-DIRTY-01 — BINARY

The pending merge does nothing while its suppression argument is true. Otherwise it scans all allocated dirty-bit indices in increasing order. For each pending true bit it invokes ordinary setDirty(bit,true); it clears each pending bit after visiting it. Pending false never clears a live bit. Pending updates therefore coalesce before the merge, and a pending true followed by false produces no merge call.

Evidence: EXE-C6O-MERGE.

**Limit:** The boolean guard is exposed here as supplied input; its full gameplay meaning is not established.

### C6O-DIRTY-02 — BINARY

When the merge runs on the designated UI thread, its setDirty calls take the live path. A pending Score bit then posts exactly one SerialEventScoreDirty during the merge. A pending Score bit canceled before merge posts none. Other pending bits merely become live until the established C5p flush. An existing live Score bit does not suppress the new ScoreDirty post.

Evidence: EXE-C6O-MERGE.

**Limit:** Preserves C5P-DIRTY-02: UI-thread direct setDirty(Score, true OR false) posts each time; this rule concerns merge-generated true calls only.

### C6O-DIRTY-03 — BINARY

In either asynchronous scheduling branch, the positive-counter refusal occurs before pending merge; an admitted update calls merge before the counter compare-exchange and dispatch/wakeup of that next update. The synchronous branch calls merge after its Update call; when the separate skip guard bypasses Update it also bypasses merge. The merge suppression argument is forwarded by the scheduling caller.

Evidence: EXE-C6O-MERGE, EXE-C6O-BUSY.

**Limit:** Does not establish when the replacement engine should end a mandatory choice or allow reentry.

### C6O-QUEUE-01 — BINARY

The identified all-queue pump invokes the gameplay queue first, an intermediate queue second, then the queue used by InterfaceModeChanged and LoadScreenClose third. There is no global timestamp merge in that pump. This establishes a local queue-priority order at that entry point even when serial-queue posts happened earlier.

Evidence: EXE-C6O-QUEUE.

**Limit:** Not proof that this is the only drain entry or that one replacement-engine pump equals one original UI frame. Other direct gameplay drains exist.

### C6O-QUEUE-02 — BINARY

The normal gameplay consumer has a reentry lock: an already-held lock skips that invocation. It first removes retained records according to their record state and transfers eligible pending messages into the delivery batch, then dispatches only the newly appended delivery suffix in record order through the type handler. A callback posting another gameplay event appends it to pending; that post is not part of this invocation suffix and needs a later drain invocation. The consumer performs one preparation/dispatch pass, not a loop until every queue becomes empty.

Evidence: EXE-C6O-QUEUE.

**Limit:** Message eligibility has additional barriers/flags; this row does not declare all pending messages eligible, or fully specify retention/cancellation. Multiple drain invocations can occur within a larger operation.

### C6O-UNKNOWN-01 — UNKNOWN

The exact busy value in each replacement-engine AI callback/returned-choice window is unmeasured. C5o Q4 assertion that the original makes no reads in all AI frames is not established by its Lua busy check alone.

Evidence: EXE-C6O-BUSY, DUMP-C6O-IDLE.

### C6O-UNKNOWN-02 — UNKNOWN

The exact gameplay-drain frame position relative to every UI context tick, interface dirty flush, and core update remains open. The native local pump priority and consumer have been found, narrowing C5P-QUEUE-02, but do not fully close it.

Evidence: EXE-C6O-QUEUE.

### C6O-UNKNOWN-03 — UNKNOWN

The full meaning and producer coverage of queue eligibility/barrier flags, their relation to the sixth auto-cycle gate, and exceptional cross-queue drain paths remain open. Do not replace the existing stream/CL policy wholesale based only on the local pump rule.

Evidence: EXE-C6O-QUEUE.

## Handoff to CL20 / client

Implement selection queries against the engine selection list using the capability methods, including non-head selected entries. Empty selection is false; do not infer current-plot legality. Preserve the real engine read-admission boundary.

Use the busy contract to distinguish native scheduling state from an interim phase boolean. The two idle reads validate only idle. No blanket AI-frame value is asserted.

Pending dirty merge is an OR-like replay of pending true bits through setDirty in increasing bit order, followed by pending clear. In particular, ScoreDirty is deferred until that replay. Preserve the established C5p flush order separately.

The queue findings constrain reentry, within-pump priority and callback-produced events. They do not yet justify replacing the complete CL event schedule. Existing synchronous Lua-fired CityView exit remains an explicitly interim rule until its enclosing drain/frame path is resolved.

## Verification limits

Vectors exercise supplied predicates, lists, bit sets and queue batches. They are independent contract examples, not original-process captures, engine acceptance, M3/M4 validation, or proof of all runtime phases. No game, replacement client, engine or NoCEG tool was launched. Existing dump full-file hashes were reused from the named C6l manifest; this task rechecked lengths and read the provider fields.

The scheduling examples use the signed selected counter, not a positive/nonpositive flag. For admitted asynchronous calls, `counter_after_admission` records the compare-exchange result before the worker runs; refusal leaves the supplied counter unchanged. The examples assume the counter is stable between the admission read and compare-exchange. A supplied negative counter remains negative while dispatch proceeds. This edge is not a captured runtime occurrence.
