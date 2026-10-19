# C6w: supplied H7 class-map composition

C6w composes integer line writes and flood fills into a supplied 4096-byte class buffer. It returns the entire buffer and the complete ordered write/push/pop ledger. The rules have bounded binary evidence; this contract does not establish the owner's H7 entry state or reproduce any of the seven required raw16 heights (0/7).

Run `python -B client/tools/c6w_class_check.py --self-test`. The stdlib checker exports `compose(data)` and `validate(spec_path, self_test=False)`. It has no private-data imports or native execution. The JSON contract and literal corpus are pinned separately; expected maps and ledgers provide the behavioral checks.

## Supplied inputs

`compose` accepts exactly `initial_hex`, `periods`, `bounds`, `write_polylines`, `fill_polylines`, `seeds`, `final_sweep_side` and `stack_capacity`.

| Field | Finite domain |
| --- | --- |
| `initial_hex` | 8192 lowercase hex characters representing all 4096 initial bytes. There is no implicit clear. |
| `periods` | `[width,height]`, each integer 1..16384. |
| `bounds` | `[xmin,ymin,xmax,ymax]`, nonnegative half-open bounds inside the periods, each extent at most 64. Empty rectangles are valid. |
| `write_polylines`, `fill_polylines` | Lists of `{label,points}` objects. Each list has at most 32 groups; each group has 1..4096 points. Adjacent pairs define segments. Total inclusive visits across both lists must be at most 131072. |
| Point | `[x,y]`, each integer in [-32768,32768]. |
| `seeds` | At most 16 `{label,point}` objects. |
| Label | Integer byte 0..255. Fill groups and explicit seeds reject 4; direct writes admit it. |
| `final_sweep_side` | Supplied integer 0..64. |
| `stack_capacity` | Integer 4096..1048576, asserting valid preallocated storage. |

Booleans, floating-point values, unknown fields and malformed shapes are rejected. Group, vertex, visit and capacity ceilings are finite checker scope, not a claim about native input validation. Periods include raster-scale values such as 10880 by 7808; this example does not qualify owner entry data.

The contract assumes normal sequential completion, stable disjoint metadata, valid buffers and no concurrent writes or allocation failures. The fill stack starts empty. Geometry, labels, initial bytes and the final sweep side remain explicit caller inputs.

## Exact composition

All direct polylines execute first. Each fill polyline collects its segment seeds and then drains the stack completely before the next group. Each explicit seed is then pushed and drained separately. The final physical sweep follows.

Each adjacent vertex pair produces an inclusive integer line. A one-vertex polyline has no segment; a repeated two-vertex point produces one visit. Swap axes only when the absolute y delta exceeds the absolute x delta, then order endpoints by increasing major coordinate. Set error to `floor(dx/2)`. After every visit subtract the absolute minor delta; step the minor coordinate and add `dx` only when the error becomes strictly negative. Segment junctions may be visited repeatedly.

Map each axis using the signed remainder of `100*period + coordinate` divided by `period`, with division truncated toward zero. This differs from unbounded Euclidean modulo when the biased numerator is negative. Only mapped coordinates inside the half-open bounds access storage. The physical byte index is `(mapped_y % 64)*64 + mapped_x % 64`.

A direct visit always writes its label, including a redundant write or label 4. A fill admits only a current class-4 cell. It writes the label before pushing. A line fill queues the mapped coordinates; an explicit seed queues its original coordinates. Neighbor attempts also retain the attempted coordinates. Drain by LIFO pop, attempting neighbors in the order +x, -x, +y, -y.

The coordinate distinction can affect the result. With period 8, only cells 0 and 7 open and cell 1 blocked, an explicit seed at (-800,0) fills cell 0 but its negative neighbor has a negative biased remainder. A line seed at the same point first normalizes to (0,0), so it can reach cell 7 through (-1,0). The literal corpus includes both complete outcomes.

Finally scan physical x outer and y inner from zero to the supplied side, with row stride 64. Change only 4 to 2. This sweep does not consult logical bounds or periods. A partial side can leave class-4 bytes outside the physical square.

`classes_hex` contains every final byte. `ledger` contains every event in order: `["write", index, label]`, `["push", x, y]`, `["pop", x, y]`. Direct repeated writes and final-sweep writes are included. The ledger is a logical record of the specified operations, not a native execution trace.

## Finite storage and arithmetic

Within each admitted coordinate interval, distinct coordinates differ by less than 64. Their residues modulo 64 are therefore distinct, including a rectangle crossing a physical storage boundary. The pair of residues gives an injective mapping into the 4096 bytes.

After the direct stage, no operation restores class 4. Each successful push first marks a distinct physical byte with a different label, so all fill groups and seeds together admit at most 4096 cells. Capacity at least 4096 excludes stack growth. Rejecting fill label 4 is necessary for this argument; direct label 4 remains valid because direct writes finish before filling starts.

Supplied coordinates have magnitude at most 32768 and normalized seeds are nonnegative and below 16384. A path reaching its 4096th admitted cell has traversed at most 4095 edges; probing one further neighbor adds at most one. The conservative biased-coordinate bound `100*16384+32768+4096` fits signed 32-bit arithmetic. Line deltas and error updates are also bounded by the supplied endpoint range; physical indices are 0..4095. Python's arbitrary precision does not silently extend the accepted native arithmetic domain.

## Evidence and limits

The private source review compared 12 original/prepared regions totaling 2629 bytes. Eight scalar single-precision truncating conversions identify the integer endpoint boundary; upstream floating-point values and their environment are not reconstructed. Original and prepared side-provider code differs, so a prepared constant does not qualify the original return. The final sweep side must remain supplied.

An earlier independent review checked 83521 closed-form line cases, 512 final maps using an independent flood-fill model, and three trace/bias cases in a narrower private domain. Those are prior evidence, not expanded-domain C6w test counts. The public corpus has 30 independently specified complete compositions and 32 domain rejects, including raster-scale periods, maximum periods, coordinate limits, offset bounds, raw/normalized seeds, competing labels, group drains, barriers and partial sweeps. The checker self-test rejects 12 contract/corpus corruptions. Artifact hashes fix the corpus; they do not replace comparisons with its literal expectations.

C6w does not qualify original provider returns, owner initial classes or geometry, scheduler completion, allocation growth, upstream floating-point state, pre-H6 random-state closure or generated heights. A later composition may feed this output into C6v only after separately qualifying the supplied upstream data. The measured heights and conditional private H6 replay remain separate evidence.
