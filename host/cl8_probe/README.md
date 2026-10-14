# CL8 attached-client qualification

These probes play the attached client's role using the private x64 core and its
same `r1_lua.dll`. They do not launch the original game, change client sources,
claim rendered-context acceptance, or terminate a timed-out native process.

Use the private `host/out -> D:\civ5-cl8-20261012\out` and
`host/work/{cl2,cl3,cl4,cl5,cl6,cl7,cl8,r12}` junctions. They must already exist
and resolve inside this task's D root. Never replace another task's junction.
`prepare.py` is a one-time operation on a fresh `host/out/cl8`: it copies the
CL7 bundle, CL0 owner saves, rules/text DBs, CL2 reference caller, CL4 inventory
and CL6 task/audit records. Sources are read-only and hashed before/after each
copy. The existing run's preparation receipts are retained; rerunning preparation
over existing copies is intentionally refused.

| Probe | Qualification |
|---|---|
| `build.py --name NAME --jobs 2 COMMAND...` | Rebuild selected recipe commands only inside the private CL8 output; disk/memory gate before each compiler/link. It preserves receipts and compiler output. |
| `pending.py --out NEW --ai-progress --full-handlers` | Two actual T128 decisions, ordered native leader tuples, explicit reads, exhaustive native-operation refusals, atomic original OnClose/OnBack, 43 successful AI callbacks and one budget error; exact R129 standalone replay. |
| `canonical.py --attached COMPLETED_PENDING --out NEW.json` | Byte comparison with the retained CL5 first-R129 observation and dated journal slice. Undated mod_queries is explicitly a prefix-only historical comparison; fresh standalone compares it in full. |
| `hooks.py --out NEW` | Typed Call/TestAll/TestAny/int/float aggregation, untouched seeds when unhandled, foreign-root refusal, shared context removal, real NotificationPanel handlers, actual native PlayerCanConstruct veto/accept, disconnect/reopen. |
| `providers.py --out NEW` | Loaded victory vector, original PreGame.IsVictory, native Lua number grouping/text, malformed arguments and old idle-only guard preservation. |
| `city.py --out NEW` | Original CityView call site on T128, strict standalone selection replay, actual R129 empty production, native blocked/foreign refusals, repeated selection, unit clearing and unchanged CL4 legacy selection. |
| `snapshot.py --out NEW [--squads / --notifications / --military]` | Isolate attached-Lua startup effects before T128 pending. The GetMilitaryMight variant reproduces C5b's exact player hash; raw serialized dumps remain on D. |
| `refusals.py --out NEW` | All installed UI/PreGame operations outside the explicit pending list, plus native namespace and ABI refusals on the actual first decision. Requires its own free native slot. |
| `regressions.py --out NEW --workers 1 --deadline-utc ISO_TIME` | 123 inherited rows, required order, input admission before any native launch and again per row, before/after hashes, exact historical validators. Missing required inputs are NOT RUN with the path. |
| `ledger.py --batch SUMMARY [--batch SUMMARY...] --out NEW.json` | Verify final native source/binary identities, row/input/report hashes and historical validators, then combine sequential batches. A stopped parent's unfinished row is NOT RUN; completed rows need their matching final receipts. |

Each NEW directory is below `host/work/cl8`; every attempt is retained, including
failed harness attempts. Core/host loads and large writes use the task's admission
gates. Human wait is not an execution timeout. Native code is never killed to
enforce the outer runner's admission deadline.

For a relaunch, verify `final-source-manifest.json` before deciding whether a
rebuild is needed. Select unfinished rows with `regressions.py --only NAME...`
and use a fresh output directory. Preserve the stopped batch and pass batches
to `ledger.py` in execution order. Its combined ledger retains every attempted
row, including an interruption followed by a successful fresh run; it never
promotes an unfinished worker or an input-preparation error to PASS.
The relaunch runner also propagates its admission deadline into memory/disk
waits. Expiry records NOT RUN before the next native step; existing callers
without the opt-in environment retain their gate behavior. Thresholds and
60-second retries are unchanged, and running native code is never interrupted.

From the prepared bundle, a complete changed-object rebuild is:

```powershell
python host/cl8_probe/build.py --name new-build --jobs 2 host civ5core64 cl4_native r1_closed_data civ5host64-link-final civ5core64-link-final CvGameCore_Expansion2-link-final
```

The original preserved object bundle supplies unchanged open-engine objects and
toolchain inputs; no downloads or VP edits are needed. The final native bundle
must stay unchanged while any regression runs.

Nondestructive Python checks reuse the inspected CL7 safe list and add CL8's
input-admission tests. The run's `host/work/cl7/pure-tests.json` names every
excluded inherited cleanup/termination test individually. No generic unittest
discovery is used. New native branches are checked by the probes above, rather
than tests that merely mirror their implementation.

The public [CL8 contract](../core/README.md#cl8) defines installation/lifetime,
the exact pending operations, stage/commit semantics and remaining limits.
[Tracked evidence](../../stand/evidence/cl8-attached-client.json) stays below
1 MiB and points to full immutable per-attempt receipts on D. Byte-identical
replay is a bounded open-engine qualification, not original-executable causality
or full client M3 acceptance.
