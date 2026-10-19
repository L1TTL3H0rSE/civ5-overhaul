# C6z: ordered coverage of supplied triangles

This contract turns supplied binary32 XY vertices and ordered index triples
into ordered covered samples with barycentric bit values. It describes one
pre-storage invocation. Geometry generation, coordinate normalization, height
and material writes, actual job order and owner replay remain outside it.
Named owner-height generation remains **0/7**.

The samples can supply the barycentric fields of C6x only when its separate
input limits and all other preconditions hold. The caller must supply the
corresponding heights, weights and controls, preserving vertex and sample order.
No automatic C6z-to-C6x whole-world pipeline is claimed.

## Input and arithmetic profile

`compose(data)` accepts exactly:

```json
{
  "vertices_xy_bits": [["00000000", "00000000"],
                       ["40000000", "00000000"],
                       ["00000000", "40000000"]],
  "triangles": [[0, 1, 2]],
  "row_limit": 8
}
```

This right triangle covers, in order, `(0,0), (1,0), (2,0), (0,1), (1,1),
and (0,2)`. Its complete scan rectangle contains nine candidates.

There are 1..256 vertices, each exactly two lowercase eight-digit hexadecimal
IEEE binary32 words. Inputs are finite normal numbers or either signed zero,
with magnitude at most 32768. There are 0..256 ordered triangles, each exactly
three integer indices into the supplied vertices. Repeated indices and repeated
triangles are allowed. `row_limit` is an integer in 0..32768. Booleans, decimal
floats, unknown fields and malformed shapes are rejected.

Each arithmetic operation shown as R rounds to binary32 nearest, ties to even.
The lower scan bound alone uses a supplied 53-bit-significand, nearest-even
profile before floor. All nonzero exact intermediate results must round to a
normal number at that precision. Nonfinite results, nonzero subnormals and
underflow rounded to zero are outside this bounded profile. An exact zero is
allowed, and a rounding carry into the minimum normal value is allowed.
The 53-bit operation is additionally restricted to normal binary64 exponent
range; all admitted coordinate-plus-half inputs lie safely within that range.
This profile is narrower than C6x's explicit underflow-to-zero profile.

Zero bit fields are canonical `00000000`. This specifies numeric comparisons
and nonzero results, not IEEE zero-sign payloads or exception flags. There is
no division by a zero-area value. FMA, reassociation, flush-to-zero and live
ambient FPU assumptions are not supplied by this contract.

Each scan extent is at most 128; the sum of rectangle areas is at most 65536.
These are checker admission limits, including rectangles later skipped for
small area. They reject the whole invocation instead of clipping geometry.
All shapes, scalars, indices and rectangles are checked before sampling.
Arithmetic uses local state: a later arithmetic rejection returns no prefix
and does not mutate input. Stable inputs, normal completion and the stated
arithmetic environment are explicit prerequisites, not proven native state.

## Scan rectangle and coefficients

For each axis, let `m` and `M` be the minimum and maximum vertex coordinates.
The lower integer bound is `floor(R53(m + 0.5))`; the exclusive upper bound is
`truncate_toward_zero(M) + 1`. This upper bound is not floor for negative M.
Nor may the half-add be rounded to binary32: for `m` bits `3effffff`, the
specified lower bound is zero while that substitution gives one.

Subtract the integer lower bounds from each original vertex with separate R
operations to obtain relative `(x0,y0), (x1,y1), (x2,y2)`. All arithmetic in
the following formulas is R after each individual multiplication/addition or
subtraction; parentheses determine the sum order:

```
A = [y1-y2, y2-y0, y0-y1]
B = [x2-x1, x0-x2, x1-x0]
C = [y2*x1-x2*y1, x2*y0-y2*x0, y1*x0-x1*y0]
D = (B0*y0 + A0*x0) + C0
```

Skip scanning when `abs(D)` is strictly less than the exact binary64 value
with bits `3ee4f8b588e368f1` (ratio `5902958103587057 / 2^69`). Do not first
round the threshold to binary32. Area bits `3727c5ac` are below this threshold;
`3727c5ad` are above it. Both winding directions are admitted.

## Ordered sampling

Set `q=R(1/D)` for an unskipped triangle. Initialize row factor `r=0`. Visit
integer Y from lower to exclusive upper, and for each row initialize column
factor `s=0` and visit integer X in increasing order. Within the row, compute:

```
row0  = R(R(C0*q) + R(B0*r))
row1  = R(B1*r);  row2 = R(B2*r)
base1 = R(C1*q);  base2 = R(C2*q)
b1 = R(R(R(A1*s) + base1) + row1)
b2 = R(R(R(A2*s) + base2) + row2)
b0 = R(R(A0*s) + row0)
```

All three values are computed before coverage tests. A candidate passes the
edges exactly when each of `[b0,b1,b2]` is nonnegative. It is emitted only if
its Y, interpreted as unsigned 32 bits, is below `row_limit`; in this bounded
integer domain that is `0 <= Y < row_limit`. **There is no X clipping here.**
Negative X samples can be emitted, and no wrap or storage lookup is performed.
The rounded barycentric tuple need not sum to exactly one; there is no upper
component clamp or normalization.

After every candidate, including the last, set `s=R(s+q)`. After every row,
including the last, set `r=R(r+q)`. Empty X intervals do not evaluate row
constants or per-candidate arithmetic, but still advance the row factor.
Replacing these cumulative additions with `R(q * integer_offset)` changes
coverage: for `(0,0),(3,0),(0,9)`, the cumulative rule rejects `(0,9)` whereas
that multiplication substitution admits it under this profile.

Triangles retain the supplied order. A shared edge may be emitted once by
each adjacent triangle; duplicate triangles also retain all their samples.
The coefficient cursor for this invocation starts at byte offset zero and
advances by 12 per triangle, including skipped triangles. It is descriptive
metadata here: no control table is dereferenced.

## Complete result

The returned object has exactly `triangles`, `samples`, `visited_candidates`
and `preflight_candidates`. The latter counts all admitted scan rectangles;
visited counts only candidates of unskipped triangles. Each triangle row has:

| Field | Meaning |
|---|---|
| `triangle`, `indices`, `coefficient_byte_offset` | Ordinal, original index triple, 12 times ordinal |
| `scan_bbox` | `[lower_x,lower_y,exclusive_upper_x,exclusive_upper_y]` |
| `bbox_candidate_count` | Product of nonnegative extents |
| `relative_xy_bits`, `edge_a_bits`, `edge_b_bits`, `edge_c_bits`, `area_bits` | Rounded coefficient construction |
| `skipped_small_area`, `reciprocal_bits` | Area decision and q; q is null for a skipped triangle |
| `visited`, `edge_pass`, `row_pass` | Candidate, all-edge-pass and final emitted counts |
| `sample_start`, `sample_count` | Contiguous slice in the complete sample list |

Each sample contains exactly `triangle`, `xy` and `barycentric_bits`, with
the tuple ordered `[b0,b1,b2]` corresponding to the supplied index triple.
An empty triangle list returns empty lists and zero counts.

## Evidence and validation

An independent private review freshly checked a complete 2085-byte paired
source body, its reachable control flow, 16 constant bytes and one 6-byte
floor import thunk. Its independently written rational/register-flow oracle
verified 149 cases, 1219 admitted samples and 16 domain rejects. That review
is distinct from this public checker and does not execute target code.

The public corpus contains **29 complete synthetic results**, including both
windings, signed bounds, cumulative-rounding sensitivity, shared edges,
duplicates, area thresholds, empty input and resource boundaries, plus **40
domain rejects**. Results come from that independently reviewed oracle. The
first 25 prior sealed hashes were rechecked, and four new boundary results
were calculated before revised public-checker import. Hashes pin artifacts;
they do not establish numerical truth. A new public integration review remains
separate from the earlier private source review. The public review found an
uncovered minimum-normal rounding boundary in the earlier private model:
`2^-126 * (1-2^-24)` must round ties-even to bits `00800000`. The public
checker uses IEEE's fixed subnormal quantization step before applying its
normal-only admission rule. Four positive/negative carry or minimum-normal
cases and two below-boundary rejects qualify this correction; the historical
private review's counts do not constitute validation of that earlier defect.

```
python -B client/tools/c6z_coverage_check.py
python -B client/tools/c6z_coverage_check.py --self-test
```

`validate(spec_path, self_test=False)` performs the same checks; text pins
normalize LF/CRLF. Self-test rejects 16 deliberate corpus/contract corruptions.
Source geometry, actual invocation grouping and job order, coordinate remap,
storage/material behavior, ambient arithmetic and full terrain generation
remain unknown. No measured height, H7 class or RNG state is selected to fit
an output.
