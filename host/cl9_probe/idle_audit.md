# Bounded core idle-audit acceptance

`idle_audit.py` is a remote-only native driver. It imports the unchanged accepted
baseline worker SHA256 `455149be49ef58c552d88c186b8a14e3ae6df815b9dd6b87e2162808ae36841c`;
that worker is a separately supplied artifact, not a new dependency installed by
this driver. No historical CL3/5/8/9 runner is imported. Original UI assets and
private binary analysis are not inputs.

Use the existing supervisor and accepted current-main baseline probe plan. Keep
its original `worker` row pointing to that exact baseline worker and all data,
preparation, source, resource and snapshot pins unchanged. Select the new DLL
using the already reviewed `candidate_core` row; supply a new private output root.
Add only:

```json
{
  "driver": {"path": "D:/.../idle_audit.py", "bytes": 0, "sha256": "ACTUAL_SHA256"},
  "scenario": "rejection"
}
```

`bytes: 0` above is a placeholder: fill the actual transferred file size/hash and
pin the completed plan. One fresh supervised process/output per scenario, except
the explicit `generation` scenario which opens two generations in one process.

```
python idle_audit.py --plan PLAN.json --plan-sha256 PLAN_SHA256
```

The driver preserves the baseline input checks, actual T128 resume with France
Back and Venice Refuse, READY full snapshot/legal/observation comparison, real
notification Update and callback drains, retained loaded modules, immutable input
rechecks, and Lua-before-core shutdown. It always performs exactly three Updates,
with PERF=1 from startup and reset=0 observations. No UI/full-client speedup claim
follows. Supervisor admission, deadline, continuous resource monitoring and actual
exit receipt remain mandatory outside the worker. Existing worker resource checks
are unchanged; no physical-RAM floor is introduced.

| Scenario | Required result |
| --- | --- |
| `default` | No valid policy setter call; default notification snapshots and counters retained. Invalid-value/wrong-thread/after-load/stale setters refuse. |
| `deferred` | Preload 0 then 1; same real Update/callback/state recipe, zero idle snapshot calls/artifacts. Nested resume pre-command checkpoints 1/2/3 exist. |
| `rejection` | After three Updates, actual next-ID production/train envelope with existing CL3 invalid-coordinate control: fresh `pre_command_4`, rejected step4, full snapshot projection and observation bytes unchanged, exactly one journal row/ID consumed. |
| `choice` | Real T129 city1174 production choice: opening, no-answer republication, staged-handler abort and caught forbidden mutation, semantic rejection, republication, actual installed `Game.CityPushOrder` Library answer. Fresh choice serials, rollback, exactly two submitted requests, successful continuation without extra command. This is API/lifecycle acceptance, not an original UI-handler or full CL31/T160 acceptance claim. |
| `write-fault`, `read-fault` | Actual offered positive Library request; new pre-command checkpoint fails. No request journal/post-step, NULL reply, terminal core, owned cleanup. Read fault must reach `cannot read core audit artifact`, leave a parseable written snapshot, and match the READY pre-state. |
| `choice-write-fault`, `choice-read-fault` | Same fault controls at `choice_1`, before publication. No incomplete reply and terminal fiber failure/cleanup. |
| `malformed` | NULL request retains existing terminal admission failure; no new pre-command artifact or request. |
| `save` | Deferred idle then existing save route: actual new save and complete `final` audit, immutable inputs and healthy close. |
| `generation` | Deferred run closes; second generation in the same process never sets a valid policy and must produce default idle audits. Separate output/DB copies and receipts retained for both. |

Read-fault setup holds `CreateFileW(GENERIC_WRITE, FILE_SHARE_WRITE|FILE_SHARE_DELETE,
OPEN_ALWAYS)` through the actual ABI call; it performs no racing delete. Its
legacy-CRT compatibility is **not yet qualified**. A write-stage refusal is FAIL,
not an accepted read-failure result. Directory collisions are retained as evidence.
All exception receipts and existing core artifacts remain in the fresh output.

Default parity still requires the root's comparison of the **unchanged accepted
baseline probe** on the policy DLL against the qualified current-main default DLL;
this driver's extra setter controls do not replace that exact baseline run. Use
raw events, callbacks, request journals, all snapshot groups and close receipts.
For deferred runs changed audit inventory is intentional; do not normalize away
request/callback/state differences.

Pure checks (no native library loading):

```
python -m unittest host.cl9_probe.test_idle_audit
python -O -m unittest host.cl9_probe.test_idle_audit
```

Not covered by a native run here: legacy-CRT read sharing, engine Update-induced
`g.status`/`g.errMsg` failure, INT_MAX choice serial exhaustion, and the broader
historical staged multi-command/CL31 matrix. Production preserves both native
failure guards and checks serial overflow; no production fault API/environment or
huge loop was added to manufacture those states. Root chooses any further narrow
qualified fixture. Compiler/native/game/GPU execution is remote-only.
