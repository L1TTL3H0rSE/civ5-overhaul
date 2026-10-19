# C6t — root delta source and conditional argument forwarding

This contract narrows the source-path question in C2-TIME. It establishes local
clock-read order, unsigned difference selection and selected argument forwarding.
It does not establish a delivered UI cadence or a generated floating-point oracle.

The executable definitions are [contract JSON](c6t-delta-source.json),
[literal examples](contract-vectors/c6t-delta-source.json) and the standalone
[checker](../tools/c6t_delta_check.py). The examples supply three separate input
families: initialization observations, uint32 readings, and an already stored finite
binary32 value. They are not combined into a simulated frame.

## Rules and limits

### C6T-INIT-01 — BINARY

After the prelude, a clear initialization guard is set and an initial GetTickCount result is stored as previous. Steam callbacks then run before current/pending admission. No current and no pending returns before the later clock sample. Pending-only admission promotes and clears pending, calls begin and then reaches the later sample. Existing current skips promotion. The admitted path samples current before reading previous for subtraction.

Guard, admission and previous values are supplied at their actual read boundaries. Prelude, Steam callbacks and begin may change state; their effects are not propagated by this projection. Initialization can occur without a delta calculation. First delivered delta is not assumed zero, and no lifetime uniqueness under reentry or other writers is claimed.

### C6T-INTEGER-02 — BINARY

For supplied unsigned 32-bit previous and current, baseline is previous when current >= previous, otherwise zero. delta_u32 is current minus that baseline. The local previous store writes current before the later root busy/state-pair gates. A decreased reading selects zero baseline; it is not modulo elapsed subtraction.

This is a local read/store relation, not complete ownership or monotonicity of the global. No cause is assigned to a decreased reading. Concurrent/nested writers and the separate accumulator are excluded.

### C6T-FLOAT-03 — BINARY

The difference bits are loaded by signed FILD dword. When that difference interpreted as signed is negative, FADD dword adds the exact 2^32 correction. FMUL dword applies the stored scale; FSTP dword writes the resulting binary32 delta. The correction condition is on the difference, not current alone. The pinned binary32 scale is exactly 8589935/8589934592, an approximation of 0.001. No fixed-frame clamp appears in this local conversion sequence.

Operand widths and instruction ordering do not fix intermediate precision or rounding. Live FPU control, precision, rounding and exception environment are UNKNOWN; generated binary32 bits remain UNKNOWN. The checker supplies no per-stage f32 calculation or floating conversion emulator.

### C6T-FORWARD-04 — BINARY

A supplied finite stored binary32 delta is passed unchanged to the reached root current-state tick and post-state helper. Under normal completion of that helper, the selected embedded virtual step is also reached unconditionally and receives the same argument. Only a supplied qualified context-step receiver permits the context gates: update enabled and the outer function predicate must both pass to forward to the numeric helper. That helper requires another reference/function predicate before the reached lua_pushnumber argument, where the supplied finite binary32 value is widened exactly to binary64.

Reached edges assume valid lifetimes, normal ABI and normal completion through those edges. In this root projection, root-pair and selected embedded-call reachability must agree. Receiver identity is supplied at call time, not inferred from root entry or historical idle objects. An opaque receiver has no inferred context path. Passing the outer function gate alone does not prove numeric push. No protected-call success, actual Lua callback execution, child coverage or callback effects are claimed.

### C6T-API-05 — CORPUS

Microsoft documents GetTickCount as a DWORD count of elapsed milliseconds since system start, with wraparound after roughly 49.7 days and system-timer-limited resolution. Combining that documented unit with the checked approximate 0.001 scale gives a nominal seconds interpretation for this source path.

API documentation and the nominal unit inference are separate from application observations. API resolution does not establish application cadence, actual API hook state, callback frequency, or equality of elapsed wall time and callback sums.

### C6T-BOUNDARY-06 — UNKNOWN

Generated floating bits without a qualified FPU environment, first delivered delta, runtime cadence, focus/minimize/pause behavior, native animation phase, complete receiver traversal, actual callback delivery, callback outcomes, reentry and whole-frame scheduling remain unestablished.

These independent supplied examples are neither a native execution trace nor a scheduler/animation emulator. C6r ordering, C6q queue behavior and C2-TIME history retain their own scope. No game, engine, client, JVM or new capture was run.

The API paragraph is attributed to [Microsoft GetTickCount documentation](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-gettickcount),
read 19 October 2026 (page dated 11 July 2024). The nominal-seconds interpretation
combines that documented millisecond unit with a statically checked factor; it is
an inference from those two sources, not a runtime measurement.

## Exact inputs and numeric boundary

Initialization supplies `guard_set_after_prelude`, `current_at_admission` and
`pending_at_admission` as booleans at the named reads, plus explicit
`normal_completion` and `valid_lifetimes` assumptions. The selected action list
ends at the later previous read, or the no-state return. It does not infer that
an initial timestamp survives intervening callbacks unchanged.

The integer family accepts `previous` and `current` in [0, 4294967295], excluding
booleans. For `current < previous`, the baseline is zero. Thus the supplied wrap
sentinel `4294967280 -> 16` yields 16, not 32. `2147483647 -> 2147483648` yields 1
and requires no unsigned correction at the floating load; the difference determines
that branch. Previous replacement is a local store, not a global lifetime invariant.

The binary32 scale bits are `3a83126f` (8589935/8589934592); correction bits
`4f800000` represent exactly 4294967296. The integer examples report signed-load
operands and ordered conversion-stage names, while `generated_binary32` is always
`UNKNOWN`. They never evaluate intermediate floating arithmetic. In particular,
no per-stage binary32 rounding or live x87 control word is assumed.

Forwarding supplies `stored_binary32_bits` as exactly eight lowercase hex digits.
It must encode a finite value; NaN and infinity are outside this contract. Inputs
also supply `root_pair_reached`, `embedded_call_reached`, `receiver_identity`
(`context_step` or `opaque`), `context_update_enabled`, `outer_function_valid`
and `numeric_function_valid`, with normal completion and valid lifetimes true.
Here normal completion includes normal ABI and completion through each reached
edge, including calls before the repeated function gate and numeric push.
Root-pair and selected embedded-call reachability must agree: a normally completing
post-state helper reaches that embedded call unconditionally, and this projection
does not introduce an independent entry into the helper.
Boolean gate inputs on unreached paths remain inert; no native read is inferred.

Outputs list only selected forwarded arguments and an optional numeric-push
binary64 argument. Exact widening of a supplied finite binary32 is separate from
the UNKNOWN generation of the original float. A successful push is not a claim
that the registered Lua callback ran or returned successfully. Qualified embedded
identity is supplied at the call site: the constructor link and two old same-load
idle objects do not establish identity on every entry, and neither observed
embedded object's own update flag was enabled. No child traversal is modeled.

## Provenance and checks

Four BINARY rules, one CORPUS API attribution and one UNKNOWN boundary are pinned
with their sources and limits. The private intake independently checked ten
original/prepared code spans, both EXE identities, imports and constants. Its
manifest hashes are in the JSON; it is reused evidence, not rerun by this public
checker. No raw addresses, disassembly or dump data are part of these files.

The corpus contains 16 literal examples: three initialization paths, seven
unsigned integer cases and six forwarding gate cases. Expected results are
specified independently of the public evaluator. Run
`python -B client/tools/c6t_delta_check.py --self-test`; an explicit fixture can
be selected with `--spec`. `validate(spec, self_test=False)` is available to the
parent suite. Dependencies are Python's standard library only.

Contract canonical SHA256: `5cb4e44d9a01f99e47f195959c221f59351838d95e726a815f0f4cca567a7f78`.
Corpus normalized-LF SHA256: `1894195750a28e6a8aa4e1e1f0ec2218a0c29e4a42d931e527bc718be879b8e1`.
LF and CRLF file fixtures are accepted; non-newline corpus changes are rejected.
Malformed input, changed assumptions, missing gates, changed limits and false
generated-float or callback claims must not turn into acceptance.

C6r root order, C6q queues and C2-TIME history retain their separate boundaries.
This slice adds no scheduler, accumulator model, game implementation or runtime
acceptance. No game, client, engine, JVM or new capture was executed.
