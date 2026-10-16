# C4q handoff — five M2 causes

**ANALYST 14a. Implementers receive `client/spec` only.** Five rows have bounded
contracts; 103 overlap cause is **FOUND**. This is not five newly passing M2
rows: the accepted ledger remains **115/125**. Whole-HUD pixels, IGE interaction
and the current CL8 localization guard remain open, so the operational status
is PARTIAL despite delivery of all five bounded contracts.

Start with [contract](c4q-contract.md), [data/scenarios](c4q-data.json),
[family inventory](c4q-families.json), [provenance](c4q-provenance.md) and
[remaining measurements](c4q-unresolved.md). Preserve original Lua/XML/DDS/DB.

| M2 row | Implementable change and expected outcome | Remaining acceptance boundary |
|---|---|---|
| 103 TopPanel | Use C4-QSTACK attachment, signed advance, extent union and right-hand flow origin. Text sizes already match all 20 supplied samples. Preserve Y offsets. In the frozen logical viewport Menu is x=1879,y=0; date x=1734; turn x=1664. Compute both stack widths 611 and bar widths 626 from the supplied scenario, not constants. Draw the ten Bar foreground pieces and separate alpha-128 siblings in source order. | Verify actual selected font/style and original/client rectangles/pixels. IGE's separate fixed placement still intersects resource-image rectangles in both raw-key and translated-caption calculations. No claim of an overlap-free whole HUD; no source repositioning is authorized. |
| 16 NotificationPanel | At V=0,C=0 store ratio 0, hide automatic chrome, clamp finite value and preserve it across recalculation. Translation is zero. Original Lua then sets X offset 18 and continues. Positive recovery must recompute ratio/translation. | Wheel/arrow-step behavior at zero is separate. Do not remove that diagnostic merely because GetRatio now has a contract. |
| 19 UnitPanel | Resolve Blank-index.dds independently through the same selected VFS. With the observed absent companion, accept the existing 1×1 CP base DDS, retain marker, set paired=false and logical size 1×1; the native companion handle aliases the base. | Validate actual renderer selection/transparent output later. Do not strip marker, invent index, substitute another blank or generalize manager fallback pixels. |
| 20 MPList | Implement the session-member read and the bounded ordinary-SP session state. After successful mode-0 SP startup: connected(0)=true, absent members=false; ping=-1; hot-join=false with empty joining collections. Preserve pre-session absence=false. Original MPList hides its ping label for -1 and retains its separate human/non-observer visibility branch. | Record the actual owner save-load phase and reads before claiming runtime M2 completion. Do not equate connected with alive/human/active, or generalize to hotseat/network transitions. |
| 71 RelationsPanel | Exact source call has key plus one enemy-list string; loaded template requires arguments 1 and 2. Native return is one empty UTF-8 string and a missing-argument diagnostic. The entire form fails; do not invent warscore or replacement text. | The known CL8 exit-78 boundary remains guarded. A later host implementation must supply a safe receipt for this argument contract before the client guard is removed. C4q does not run that path. |

The highest-value client implementation slice is Stack placement plus ordinary
Bar pieces. It targets the visible defect without changing already matching
font advances. Treat IGE database assembly/placement as a separate finding;
restoring its translation alone does not prove that the resource collision is
gone. Distinguish intentional overlap between icon/number control rectangles
from overlap of their actual ink.

The new suite has **7 computational families, 37 rules (30 resolved, 7 UNKNOWN),
152 vectors**. Every resolved rule has at least three vectors, each family at
least ten. UNKNOWN rules have proposals and no passing vectors. The validator
enforces the separate inventory, provenance agreement and coverage. Commands:

```text
python client/tools/contract_vectors.py --suite c4q
python client/tools/contract_vectors.py --suite c4q --self-test
```

All 11 suites and all 11 self-tests pass document checks. The 140 inherited
vector files, containing 4701 vectors, are byte-identical to the launch
baseline. This task adds 152 expectations, not 152 measured UI passes.
Future implementers should validate native/client control geometry and actual
visible behavior before raising M2's count or removing unrelated diagnostics.

No engine, game, native DLL harness or replacement renderer was executed.
CL9 engine work, pins, reference bundles, fixtures and original data are outside
this change. Delivery uses three local commits on `codex/C4q`; no push/merge.
