# C6h — vector coverage and verification

ANALYST 14a. The new suite is isolated as `--suite c6h`; filenames start with
`c6h-` so the existing `C6-*` strategic suite inventory cannot expand accidentally.

| Family | Resolved rules | UNKNOWN rules | Vectors |
|---|---:|---:|---:|
| [C6-WORLD](contracts/c6h-world.md) | 8 | 2 | 66 |
| [C6-CAMERA3D](contracts/c6h-camera3d.md) | 7 | 2 | 44 |
| [C6-PICK3D](contracts/c6h-pick3d.md) | 5 | 1 | 31 |
| Total | 20 | 5 | 141 |

Every resolved rule has at least three vectors; each computational family has
more than ten. Every vector names a rule, one provenance class, evidence area
and manifest-qualified input identity. UNKNOWN rules cannot be passing vectors.
The legacy schema's viewport/scale fields are explicit synthetic test inputs;
their presence in a world-coordinate test does not make it an owner viewport
observation. Supplied source samples are not loaded terrain samples.

Run these offline checks, which do not open the game or an engine:

```text
python client/tools/contract_vectors.py --suite c6h
python client/tools/contract_vectors.py --suite c6h --self-test
```

The suite verifies JSON/schema, rule references, file inventory, input identities,
provenance consistency and minimum per-rule coverage. Self-test covers three
synthetic family sets and 34 rejection cases. It is not a native behavior runner.

Numerical reproduction was checked separately: a binary32 matrix model and an
independent scalar 2×2 solve agree over all 19,588 owner centres with maximum XY
difference 0.0009699555030238116; an installed NumPy inverse gives the same stored
inverse coefficients. Declared 90-degree projection cases agree with independent
closed-form screen/depth equations; supplied unproject/plane hits project back to
the cursor; explicit cube ties exercise q/r/s priority and negative halves.
These checks establish consistency of the analytical results. They do not measure
D3DX/x87 last bits, run any native API or qualify a restored owner camera.

The inherited suites and all their self-tests pass with unchanged inventories:
default 1840, 3D 303, SV 1068, M4 191, C5c 200, C4l 222. Every inherited vector file
retains its pre-task SHA-256. No vector was removed, rewritten or promoted from
UNKNOWN to PASS. See [provenance and limits](c6h-provenance.md) for evidence scope.

World XY tolerance is 0.003; finite height/flow and normalized projection arithmetic
uses 0.00001 unless a vector states a world/screen tolerance. Integer conversions,
tuple shapes, cube tie choices and event ordering are exact bounded expectations.
All seven named plot Z fields and the complete loaded owner camera remain UNKNOWN.
