# C6v supplied placement-to-pixel composition

`c6v_sample_check.compose(input)` resolves ordered supplied placement records,
builds directed descriptors and tile candidate **occurrences**, selects decoded
source texels and accumulates a requested pixel ledger using the qualified
C6j H8/H9 arithmetic. The public corpus contains synthetic decoded pieces;
it is a composable candidate-replay component. Generated named raw16 stays **0/7**.

The input explicitly supplies pattern-to-piece identity, orientation rectangles,
transformed anchor binary32 results, decoded pieces and the class byte after H7.
`anchor_cube` records the supplied record's provenance; this checker does not
verify the D3DX transformation against that cube coordinate. A caller must
establish that link independently before treating a result as an owner replay.
The assertion strings in `assumptions` express the caller's conditions; they
are not evidence that the conditions held in the original process.

## Domain and composition

Only the main builder is modeled. Raster extents are positive multiples of 64,
at most 16384 each. The supplied tile size is 64. This does not claim the
original provider's default return value or main/low-memory path equivalence.
The low-memory path rebuilds descriptors per tile row; its allocation,
scheduling and input-stability equivalence remain outside this contract.

Each piece is 128 or 512 square. Supplied rectangles have the corresponding
absolute axis extents, with either direction on each axis. IDs are explicit
and unique. A compact decoded fixture gives a uniform full-piece value and
unique overrides; channels are `[height_u16, weight_u8, dominance_u8, material_u8]`.
There is no asset lookup, missing-channel default or implicit transform.

The ordered `records` list is the supplied traversal order. A record's two
transformed components are rounded by the qualified x87 sequence: add 0.5 for
nonnegative values or subtract 0.5 for negative values, store a double argument,
call floor or ceil respectively, store a binary32 result and truncate to int32.
The input requires PC53 and round-to-nearest-even. This is **not** a binary32
addition of 0.5; the adjacent float below positive 0.5 still rounds to zero.
Orientation rectangles already contain their integer endpoints and are not
reconstructed here.

Translate each rectangle by that rounded anchor. Divide its min/max endpoints
by 64 with signed truncation toward zero, and visit both quotient endpoints
inclusively, X outer and Y inner. Rebase the candidate tile index using the
signed remainder of `100*tiles_x + tx`; accepted inputs require a nonnegative
int32 dividend. Admit only in-range Y tiles. Multiple occurrences of the same
record remain multiple contributions. No sorting or deduplication occurs.
The native ordinal storage admits at most 256 occurrences per tile in this
domain; exceeding that bound is rejected before composition.

For each occurrence, subtract one raster width from both X endpoints only when
their minimum is strictly above the tile's exclusive high edge. Then add one
width only when their maximum is strictly below its low edge. Y does not rebase.
These tests are sequential and strict, including equality cases. A forward
axis takes `first=max(start,low)`, `stop=min(end,high)`, `source0=first-start`.
A reverse axis takes `right=min(start,high)`, `left=max(end,low)`,
`first=right-1`, `stop=left-1`, `source0=start-right`.
In either case `source1=source0+abs(stop-first)`.

Every candidate crop must terminate in its declared direction, fit the decoded
piece and fit the 64 by 64 scratch tile. This includes tiles with no requested
pixels and class-rejected pieces. An inverted native crop is rejected, not
treated as an empty intersection. Equal endpoints are genuinely empty. In the
accepted crop domain, each iterated destination X lies in the tile, so its
native signed remainder after adding ten raster widths maps X back to itself.
Source indices advance positively even when destination axes reverse.

Each requested pixel reports every occurrence on its tile, including empty
coverage and class rejection. A covered occurrence identifies rebased bounds,
directed crop, source XY and packed crop index. All four channels use that same
source coordinate. The ledger includes intermediate S/W bit patterns,
dominance and material, followed by final raw16 and material.

## Arithmetic profile and evidence

S starts at positive zero, W at binary32 `358637bd`, material at 3 and dominance
at 0. The supplied H7 class byte must equal the piece's full class word. Strictly
greater dominance replaces material, including a zero-weight texel. Binary32
rounding occurs after each source multiply, subtract and add, in the exact
order specified by `C6V-06`. H9 divides S/W, adds C and multiplies by 65535 using
the declared PC53/RN profile; only the subsequent integer conversion changes
to truncation before taking the low 16 bits.

The explicit supplied blend offset is binary32 **`3e70fcf1`**, exactly
0.23533989489078522. The old C6j bit annotation `3e70f4f1` was a metadata typo;
its numeric evaluator already used the former value. Fresh paired-image
constructor/data evidence independently corroborates the corrected bits.
The constructor write does not prove later lifetime state; C6v still requires
this profile explicitly. An uncovered sample stores raw16 **15423**.

The JSON records original/prepared image identities, bounded source span hashes,
a fresh source manifest and the inherited C6j/C6m snapshot hashes. Source spans
cover builder projection, sampling, clear/store arithmetic and the offset
constructor. They establish a static slice, not actual scheduling or execution.
The earlier intake's uniform binary32 anchor-add description is superseded by
the x87 sequence above. H7 implementation, live matrices/FPU state, upstream
placement/coast/RNG state and owner asset identity remain UNKNOWN.

## Validation and use

`validate(spec_path, self_test=False)` takes the public spec directory and reads
only its C6v contract and corpus. The standalone CLI accepts `--spec` and
`--self-test`. No private scripts, client implementation or native code are
imported. Contract identity hashes canonical JSON; text-file hashes normalize
CRLF to LF before hashing UTF-8 bytes, including inherited snapshot pins.
Pins verify consistency, not source truth.

The 24 composed fixtures use manually specified geometric ledgers and an
independent exact-rational binary24/binary53 arithmetic oracle. They cover four
axis directions, clipping, exact boundaries, signed negative quotients, both
one-width rebases, repeated occurrences, 128/512 pieces, channel alignment,
class rejection, weighted overlap and order-dependent material ties.
Thirty malformed or out-of-scope inputs are rejected. Corpus and contract
corruptions are checked separately from numeric and projection expectations.
Actual isolated LF/CRLF verification and private source/oracle scripts accompany
the review entry; none of these synthetic checks counts as an owner raw16 replay.
