# C6u: supplied coast topology primitives

**PARTIAL; analyst 14a.** This contract accepts five small operations on supplied
values. It does not generate a coast from an owner map or establish the grid,
descriptor, scheduler state or random stream at H6 entry. Generated raw16 remains
**0/7**. The JSON contract pins the source identities, constants and boundaries;
the literal corpus and standalone checker exercise only the declared domains.

The evidence covers eleven complete original/prepared bodies with equal bytes,
plus the separately pinned local helper and constructor/scheduler reviews. Source
bytes, addresses, decompilation and owner-sized data remain private. Equality of
source bytes is not a runtime replay. The private aggregate is not a public oracle.

## Operations and exact domain

Every input has exactly `scope: "SUPPLIED_COAST_PRIMITIVES"` and `arguments`.
Integers exclude booleans and floats. Unknown keys, operations and scopes fail.

| Operation | Supplied arguments | Result |
| --- | --- | --- |
| `classify` | uint32 `mask` | Type 0, 1 or 2 |
| `directed_edge` | `source`, `target` in 0..2; `direction` in 0..5 | Selected direction code or null |
| `select_adjacent` | Primary `direction`, `side` 0/1, secondary list, three primary lists `a`, `b`, `ab` | Target label and list slot, or null |
| `scan` | `nodes`, each with unique `[x,y,slot]`, `next`, `previous` | Ordered closed lines, visited source ordinals, discarded list |
| `jitter` | `points` in 4..390152 | Reduction depth, padded/restored counts and explicit call count |

Primary codes have base directions 0..2; secondary codes have bases 3..5. Codes
are the base plus 0, 6, 12 or 18. Each supplied list has at most three entries,
in strictly increasing base order. This represents the row writer's direction
loop; duplicate base directions, arbitrary bytes and unsorted lists are rejected.
It does not prove that all supplied local lists are jointly realizable on a map.

`scan` admits at most 195075 nodes, coordinates 0..254 and slots 0..2. Link values
are null or **ordinals in the supplied node array**, with reciprocal next/previous
links. Both links must be valid, or both null. Thus admitted components are closed
cycles or isolated nodes. Initial visited flags are false and cannot be supplied.
Graph examples test the traversal primitive; they do not assert hex-grid
realizability. Self-cycles are valid abstract graph inputs for that reason.

## Classification and local link selection

Classification tests `mask & 0xf3ef9fff` first: nonzero gives type 0. Otherwise
`mask & 0x0c102000` nonzero gives type 1; otherwise type 2. The first gate wins
when both masks match. These numerical classes are not a replacement for the
engine's terrain enum.

The directed transitions are `(0,1): d`, `(1,0): d+6`, `(1,2): d+12` and
`(2,1): d+18`; every other pair gives no edge. Base directions 0..2 own primary
slots; 3..5 enter secondary slots. Slots are appended in increasing base order.

Selection takes pair `(A,B)` from `[(4,5),(5,3),(3,4)]`, indexed by the selected
primary code modulo 3. Add 12 to both pair codes when the selected code is at
least 12. A match requires equal base modulo 6 and the same below-12/at-least-12
class. Opposite base is `(base+3)%6`.

- Side 0: if the current secondary list contains A, find opposite A in neighbor
  `a`'s primary list. If either match is absent, find opposite B in diagonal `ab`.
- Side 1: use B with neighbor `b`; fallback is opposite A in diagonal `ab`.
- Return the first matching list ordinal, or null when neither path matches.

The supplied labels denote the already selected neighboring records. Coordinate
projection, off-map lookup and sentinel contents are not part of this operation.
The caller uses forward side 0/reverse side 1 when `direction%12>=6`; otherwise
it uses forward side 1/reverse side 0.

## Closed-cycle order and the terminal boundary

The native caller first scans open-start predicates, then remaining unvisited
outgoing links. Both scans order nodes by **y, then x, then slot**. The open-start
predicate is a valid outgoing target, invalid previous target and unvisited
source. This caller fact does **not** qualify the subsequent open-chain join.

Independent source review found that join zero-extends the target-slot byte and
compares the result with signed -1. Invalid byte 255 therefore does not satisfy
that comparison. A clean stop at an invalid outgoing target, and an open-chain
point-count formula based on such a stop, are not supported. C6u rejects open or
terminal graphs instead of substituting intended behavior for the observed code.

Every admitted allocated traversal is consequently reached in the remaining
scan. It appends the initial pair, then each target pair **before marking the
source visited**, and stops when the current source is already visited. A cycle
with L nodes produces `2*(L+1)` points: the first pair appears again at closure.
Isolated nodes allocate no line. After gathering, the native caller resets
visited fields and invokes jitter in retained insertion order.

The caller's short-line guard discards a joined result below four points. For
the admitted cycle domain L is at least one, so every allocated result already
has at least four. The checker preserves this guard without inventing an
unreachable short-result fixture. Empty/isolated graphs and a jitter input below
four cover the corresponding domain edges.

## Explicit jitter sites

Start with `m=points`, `d=0`. While `m>=6` and `d<4`, replace m with
`ceil(m/2)+1` and increment d. The padded count is `2^d*(m-2)+2`. Each of d restore
rounds replaces the current count c with `2*c-2`; a round contributes one leading
call, `c-2` interior calls and one final call whose random result is discarded.
The total of these three explicit sites is:

`2*(2^d-1)*(m-2)+2*d`

For example, 36 supplied points reduce to 5 at depth 4 and restore through
8, 14, 26, 50, giving 98 calls. At 66 points the depth cap stops reduction at 6;
restore counts 10, 18, 34, 66 give 128 calls. Odd supplied counts exercise this
local rounding rule; they are not claimed to arise from two-point cycle appends.

This count assumes normal temporary-buffer helper returns and the inspected
count assignments governing the loop. It covers only the three explicit `rand`
sites, not helper/allocator/import effects, job-system activity, post-coast
selection or any other RNG consumer. It is neither total coast consumption nor
the pre-H6 stream offset or state.

## Conditions for composition

Classification rows run synchronously on the inspected caller path. Direction
rows and link rows are submitted, each followed by a wait call. Ten geometry
passes follow, with modes `1,2,3,2,1,2,3,2,1,2` and a wait after each. The virtual
scheduler's completion/visibility semantics remain UNKNOWN. Correct row/object
dispatch, exactly-once execution, valid job/scratch lifetimes and completion
before each dependent phase are supplied conditions. Phase globals and objects
must remain stable, with no concurrent or reentrant replacement.

Field effects are finite. Classification establishes type/material and zero
direction counts in separate coast storage. The direction phase fills active
directions/counts and positions; the link phase reads directions and writes links
and visited flags. Inspected geometry stores and local helper outputs affect
positions/scratch, not direction counts or links. Excluding float geometry from
this topology contract relies on those output aliases and normal helper/import
returns. It is not whole-GameInit alias closure.

Constructor records and the sentinel are partly initialized. Unwritten bytes
are not deterministic zero. A future grid integration must qualify every accessed
sentinel field or reject off-map accesses. Any fixed-orientation integration
separately supplies orientation 0, mirror 0 and coast-wrap 0; captured map fields
or later idle zeros do not prove their values at coast construction.

## Validation

Run `python -B client/tools/c6u_coast_check.py --self-test`, or import
`validate(spec_path, self_test=True)`. The stdlib checker verifies 47 literal
outcomes and 32 malformed/scope rejections, including valid open graphs rejected
by the terminal boundary. Fourteen corruption checks pin the source, status,
limits and expected outcomes. LF/CRLF corpus normalization is supported.
Native replay, geometry, owner-entry state and generated heights are not tested.
