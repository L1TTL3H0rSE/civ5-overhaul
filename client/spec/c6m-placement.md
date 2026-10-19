# C6m — H6 placement contract from the prepared research input

**PARTIAL, ANALYST 14a.** H6 selection, visit order, random-call structure and
candidate acceptance are now specified for supplied map masks, matrices, pattern
records and random draws. This supersedes C6k's unavailable-body boundary.
It does **not** close C6-WORLDZ-09: the seven requested raw16 values have not been
generated from the save (0/7), and the complete 19,588-plot generator remains
unverified. The measured C6k table remains separate evidence.

## Evidence and scope

The owner-prepared EXE has SHA256
`a4d263e29809c1ec3d59ab2dab842d6a011e63b3c6886f0d8aea5571899c44d3`.
The original EXE has SHA256
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
C6l identified the prepared H6 target. C6m exported the target and its relevant
helpers from a private copy of the existing original-image analysis database,
then compared every exported instruction span with the prepared EXE. All spans
matched. This justifies reusing those function bodies; it is not an assertion
that the entire prepared image has identical behavior.

Private scripts, function addresses, disassembly, decompiler output, hashes and
logs remain under `E:\civ5-c6m-20261019\analysis`. No binary code is reproduced in
this contract. The executable, game, engine, client and NoCEG were not run.
The checks used independent Python calculations of the public literal vectors
and read-only parsing of the installed piece library, executable bytes and
preserved dumps.
The Ghidra runs used an isolated copy of the database and discarded changes.

[Vector file](contract-vectors/c6m-placement.json) describes supplied inputs.
Its examples are manually specified semantic checks, not captured executions of
the original function. The initial private runner checked 57 examples. The public
`--suite c6m` adds the covered-range boundary and padded-grid draw count, giving
59 examples. Vector hashes cover UTF-8 bytes with CRLF normalized to LF.
The checker also pins canonical contract JSON, including source identities,
evidence classes and unresolved boundaries; ten corruption checks must fail.
The padded-grid chain was separately checked against both named dump hashes
in the JSON inputs and all 19,588 coordinate pairs in each snapshot. Its
constructor and linking call spans match the original/prepared images. The
additional private 14-span verification overlaps the initial 27-span inventory;
these counts are not summed as unique functions.

## Input model

A map supplies width W, height H, an integer cube-to-grid transform G and its
inverse F, and cells with a 32-bit terrain mask, an 8-bit tag and an occupied
byte. Tags are treated as opaque values here: mapping gameplay fields to the
mask/tag input is a separate unresolved requirement.

A pattern supplies a source-piece identifier, integer priority, orientation
choices, and active cells. Each active cell has local grid coordinates, a
32-bit mask, an 8-bit tag and a claim byte. A nonzero claim means that a successful
placement reserves that cell. The placement output is an ordered sequence of
(pattern index, orientation index, cube anchor).

## Measurable rules

| Rule | Classification | Behavior and private evidence key |
|---|---|---|
| C6M-H6-01 | BINARY | Process priorities maximum, maximum−1, …, 0, inclusively. A negative maximum causes no passes. An empty priority is still a pass. Occupancy is not reset between passes. `H6Placement`, `H6Layer`. |
| C6M-H6-02 | BINARY | Before each priority pass, enumerate grid anchors with X outermost and Y innermost: −2 ≤ X < W+2, −2 ≤ Y < H+2. Convert to cube (X−floor(Y/2), Y, −X+floor(Y/2)−Y), apply F, and reconstruct the third cube coordinate as minus the first two. Shuffle the resulting (W+4)(H+4) anchors once. `H6Layer`. |
| C6M-H6-03 | BINARY | At each pass start, pattern and orientation index arrays start in ascending order. At every shuffled anchor, shuffle the current pattern array, then the current orientation array, in place. Neither array is reset between anchors. Visit patterns outermost and orientations innermost, with a priority equality filter. No early stop follows a successful placement. `H6Layer`, `ShuffleCubes`, `ShuffleIndices`. |
| C6M-H6-04 | BINARY + DATA | Register pieces whose compiled flags satisfy (flags & 4) != 0, retaining library order. Active pattern cells are enumerated X outermost, Y innermost; include a cell iff its mask is not 0xffffffff OR its claim byte is nonzero. Build that list before trimming pattern dimensions. The installed library enables all 299 records. `PatternBuild`, `PatternRegister`, `LibraryOpen`, private library parse. |
| C6M-H6-05 | BINARY | For an in-bounds active cell, if both masks are nonzero, require a nonzero bitwise intersection and tag compatibility (either tag zero, or equal tags). If either mask is zero, bypass both mask and tag requirements. Independently reject when claim and occupied are both nonzero. A nonclaiming constraint may match an occupied map cell. `H6Layer`. |
| C6M-H6-06 | BINARY | Ignore out-of-bounds cells, including their constraints and claims. Accumulate provisional in-bounds claimed coordinates; reject the entire candidate on any failing in-bounds cell. Accept only if at least one in-bounds claim remains. Append the placement, then mark all its claimed cells occupied. Failed candidates reserve nothing. Continue trying later orientations/patterns. `H6Layer`, `PlacementAppend`, `PlacementCopy`. |
| C6M-H6-07 | BINARY | Coarse map class from a supplied mask m is 0 when (m & 0xf3ef9fff)≠0; otherwise 1 when (m & 0x0c102000)≠0; otherwise 2. This class rule does not establish the gameplay-to-mask writer or the final per-pixel coast mask. `MapMaskJob`, C6j `PlotTypeGrid`. |

| C6M-H6-08 | BINARY + DATA | The standard initializer appends exactly four orientations in the index order below. Its capacity is six, but count is four. The default descriptor is zero in both owner idle dumps. `PatternSetInitialize`, `OrientationBuild`, `OrientationMiddle`, static transform table and private read-only dump check. |
| C6M-H6-09 | BINARY + DATA | For anchor count N, pattern count P and orientation count R, each at most 32767, L passes cause exactly L·[(N−1)+N·((P−1)+(R−1))] explicit shuffle draws when counts are positive. Zero/one-length arrays contribute zero draws. The owner H6 input is padded to 170×122; its further expanded anchors give N=21924, P=299, R=4, L=5, hence 33,105,235 shuffle draws. This count is independent of candidate successes and does not establish the incoming RNG state. |

The point of the occupied flag is exact nonoverlap of **claimed cells**, not
nonoverlap of whole piece rasters. Rasters can overlap and blend as in C6j.
Likewise, 0xffffffff is omitted when constructing an unclaimed active-cell list;
a zero mask that is present in that list has different, wildcard behavior.

## Random draws

Both shuffle helpers call the same imported CRT `rand` used by the previously
identified terrain initialization. H6 does not reseed it. C6j's mapRandomSeed
386486090 seeds an earlier initialization stage; coast generation consumes draws
before H6. Consequently starting H6 from a freshly seeded generator is not
established and would not be a faithful replay.

For a sequence of length n, the shuffle advances k from 1 to n−1. At each k,
let bound=k+1. Obtain a draw d masked to its low 15 bits. Start covered-range at
32767. While covered-range < bound and is not 0xffffffff, obtain another draw,
set d = ((d << 15) | (draw & 32767)) and covered-range =
((covered-range << 15) | 32767), truncating both to uint32. Only d incorporates
the draw bits; covered-range appends fifteen one bits.
Swap elements k and (d modulo bound), including the possibility of a self-swap.
There is no rejection sampling. Empty and one-item sequences consume no draws.

This detail matters for maps with more than 32,767 expanded anchors. The owner's
logical map is 166×118, but the initializer creates the grid passed to H6 with
width 170 and height 122, including a two-cell border. Both idle dumps retain
these dimensions, and the inspected constructor/caller chain carries that grid
into H6. Its transform places logical plot (x,y) at padded (x+2,y+2), checked for
all 19,588 plot coordinates. H6 further expands this grid to (170+4)(122+4)=21,924
anchors, so the anchor shuffle consumes 21,923 draws per priority.
The older 31,317,395 figure is only the supplied 166×118 H6-grid example, not the
owner's actual H6 count. Pattern reshuffling consumes 298 draws per anchor
for the installed 299 patterns, even when that priority has no eligible pattern.
The four-orientation reshuffle consumes three draws per anchor. No draw count
is a claim about the unknown generator state on entry.

For the installed library, priorities are 1:70, 2:69, 3:104 and 4:56.
The pass sequence is therefore 4,3,2,1,0. The last pass places no piece but still
shuffles all anchors, patterns and orientations. Removing it would change the
random state observed by later terrain initialization.

## Placement transform and blend handoff

For a candidate, convert a local active cell (x,y) to cube coordinates using
floor(y/2). With row-vector convention, apply the orientation O, translation by
the shuffled cube anchor T, then map transform G: localCube × O × T × G.
Convert the resulting cube pair back to grid (q+floor(r/2), r). These are integer
operations; negative right shifts implement floor division by two. The supplied
integer matrix composition helper updates the working matrix on each multiply.
For valid cube coordinates q+r+s=0, the four initialized orientation slots act
as follows, including their built-in translation:

| Slot | Resulting cube coordinate |
|---|---|
| 0 | (q, r, s) |
| 1 | (−s−2, −r+3, −q−1) |
| 2 | (s+4, r, q−4) |
| 3 | (−q+2, −r+3, −s−5) |

The table describes the actual four transformations, without assigning
unverified screen-angle or mirror names. It is qualified for the observed zero
default descriptor used by slot 0. The other three descriptors are explicit
initializer values. Twelve examples (three per slot) are checked both against
the algebra above and against privately reconstructed integer matrices from the
binary's transform table.

Successful placement records retain their insertion order. The blend dispatcher
uses the pattern's source-piece identifier to select the compiled piece record,
and uses the retained orientation and anchor when creating raster bounds and
sample transforms. The piece's height, weight, dominance, material and class
feed C6j H8–H10. Candidate mask compatibility and C6j's per-pixel class match are
distinct checks; accepting a placement does not prove its contribution at a
particular pixel.

This establishes how H6's output connects to the known accumulation chain.
It does not yet prove the final per-tile piece order, sample-coordinate
transforms, coast rasterization or the seven resulting sums.

## What remains to close C6-WORLDZ-09

1. [C6p](c6p-h6-inputs.md) establishes the scalar map-cell writer, initial
   occupancy and (+2,+2) padded coordinates, with qualified T129 idle inputs.
   [C6s](c6s-save-scalar.md) qualifies an equal scalar candidate from the pinned
   T128 save despite one ordinary-feature difference. Establish the exact
   generation-entry grid and exclude indirect mutations before treating either
   derived candidate as H6 inputs.
2. Establish the CRT generator state on H6 entry by accounting for all earlier
   draws, including coast processing and any indirect or worker-thread paths.
3. Reproduce the H6 ordered placement sequence, then the tile assignment,
   sample-coordinate transforms and H7 class masks consumed by C6j H8–H10.
4. Compare generated raw16 for Rome, east, northeast forest, northwest hill,
   west, southwest coast and southeast coast with respectively
   **15245, 15254, 15351, 23763, 15340, 9766, 9793**, then all 19,588 measured
   centres. The C6k dumps are two moments of one load, not independent reloads.

Until those checks pass, do not replace a missing generated height with a piece
texel, flat height, uncovered value, a random choice, or a passing synthetic
example. The C6k measured-table contract remains valid only in its own scope.


## C6u coast continuation

[C6u](c6u-coast-topology.md) specifies bounded coast classification, directed
edges, adjacency selection and ordered closed-cycle traversal for supplied
valid reciprocal records, plus
the count at selected explicit jitter-rand sites for a supplied line length.
The fixed-orientation integration is conditional on supplied orientation,
mirror, wrap and completed stages. It is not an observed initialization grid.
Its explicit-site count excludes subordinate helpers, job-system effects and
other pre-H6 consumers; it does not supply H6's incoming RNG state or generate
the seven raw16 values. The four remaining steps above still apply.
Open/terminal chains remain outside the accepted traversal domain; the checker
does not substitute an intended termination rule for the inspected byte tests.
