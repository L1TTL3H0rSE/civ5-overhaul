# S1-GRANNY — selected GR2/GSD container, decoding and object graph

Scope: the three GR2 and two GSD identities in `../assets.json`. This is a
32-bit little-endian **file** profile, usable by either 64-bit client. A 64-bit
exporting art tool does not make the file's pointers 64-bit. Unknown magic,
compression, member kinds or curve encodings must fail explicitly; do not
silently create an empty model.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| S1-GRANNY-01 | CORPUS-public | PUB-GR2-LAYOUT, header/section/reference definitions | Read the sequential file and section fields described below; all selected integers are little-endian. References are section plus position, not process pointers. |
| S1-GRANNY-02 | DATA | All five manifest GR2/GSD inputs, headers and compressed-file CRC | Selected magic is `29de6cc0baa4532b25f5b7a5f666e2ee`; version 7, eight sections, type tag 2147483697. File length and CRC must match. The CRC is ordinary reflected IEEE CRC32 over everything after the file-info record, including section descriptors. |
| S1-GRANNY-03 | CORPUS-public | PUB-OODLE1, stream/model/token sections | Compression 0 is an exact byte copy; 2 is the adaptive arithmetic/LZ procedure below. It is not zlib, Deflate, Oodle2 or the Windows compression API. Preserve phase boundaries, model resets and overlapping back-references. |
| S1-GRANNY-04 | BINARY | S1-GRANNY-CODEC, high confidence | The native type-2 wrapper consumes three parameter records and decodes to three cumulative stop positions with continuous arithmetic state. Its token path distinguishes literals from length/distance references. This corroborates the bounded public algorithm, without native execution. |
| S1-GRANNY-05 | DATA | Decoded section hashes and relocation counts in S1-GRANNY vectors | Hash decoded section bytes **before** applying relocations. Empty sections are empty byte strings. All nonempty selected sections have a recorded byte length and SHA-256; the vectors include both compressed and stored sections. |
| S1-GRANNY-06 | CORPUS-public | PUB-GR2-LAYOUT, SFixUpData/SMarshallData | Each fixup is source position, destination section, destination position, three u32 values. Resolve the source slot in the containing section to the destination byte. Marshalling is a distinct count/source/type-reference record for endian conversion; do not apply it as relocation. |
| S1-GRANNY-07 | CORPUS-public | PUB-GR2-TYPES; PUB-GR2-READER | Traverse the descriptor system below, including variants and arrays of references. Honor declared fixed-array counts and terminators. File pointers occupy four bytes regardless of the client ABI. |
| S1-GRANNY-08 | DATA | Both GSD object graphs and all strings required by the selected GR2 graphs | Load the matching package GSD first. Its `Strings` array contains ordinary relocated UTF-8 strings. For selected unrelocated nonzero string tokens, use the unsigned bitwise complement of standard CRC32 over UTF-8 bytes, excluding the terminator, as the dictionary key. No normalization or case folding. Every required token resolves; the 3629 unit strings and 245 terrain strings each have unique keys. |
| S1-GRANNY-09 | CORPUS | S1-CONVENTION, this profile's validation boundary | Use the checked reader limits below. A nonzero unresolved reference, hash collision, missing dictionary key, out-of-range index, unsupported format or malformed graph is an error, not a fallback model. |
| S1-GRANNY-10 | BINARY | S1-GRANNY-LINK, high confidence | The installed DX11 EXE contains Granny codec and spline code. No separate Granny DLL was found. Implementers must not depend on an assumed redistributable `granny2.dll` or call the original EXE. |
| S1-GRANNY-11 | UNKNOWN | S1-GRANNY-STRINGS; MEASURE-GRANNY-OTHER | Native collision policy, the meaning of the selected nonzero string-table header marker, other magic/endian/pointer-width variants, compression 1/3, authoring/export and unselected type-tag conversions are not contracted. Inventory further real files and add independent decode vectors before extending support. |

## Sequential records

The magic record is 16 magic bytes, then four u32 fields: total header extent,
header format, and two reserved fields. Its extent is 32 bytes. The following
file-info record consists of 18 u32 fields, in this order:

`version, total file size, CRC, section-table distance from file-info start,
section count, root-type section, root-type position, root-object section,
root-object position, type tag, four extra words, string-table marker,
three reserved words`.

The record itself is 72 bytes. The selected total header extent is 456 bytes;
root object is the beginning of section zero, root type is in section six.
Still use the stored references, not these observations as hard-coded rules.
The three GR2 files have string-table marker 2; the GSD file headers have zero.
Both GSD root objects expose `DatabaseCRC` equal to 2, matching the associated
GR2 marker. Require this pairing in the profile, but do not invent an algorithm
that recomputes that identifier as a CRC over the string table.

Each section descriptor is 11 u32 fields:

`compression, stored-data position in file, stored byte count, decoded byte
count, alignment, first cumulative stop, second cumulative stop,
fixup-list position in file, fixup count, marshalling-list position in file,
marshalling count`.

Fixup lists and marshalling lists are outside decoded section payloads.
Marshalling records contain four u32 fields: object count, source position,
type section, type position. In the supported little-endian file/host path no
byte swapping occurs. Check list extents and referenced type/source bounds.

Never overwrite a four-byte file slot with an eight-byte client pointer. A
checked reference map or equivalent views are sufficient. A relocated string
is NUL-terminated UTF-8. A zero unrelocated string is null. A nonzero
unrelocated string in these selected GR2 files uses rule 08. GSD strings use
ordinary relocated references. Zero-length arrays may have null references.

## Type-2 arithmetic stream

This section is a behavioral description, not reader source code. All integer
division truncates; arithmetic needs enough width to avoid accidental overflow.

There are three 12-byte parameter records before the entropy bytes. For each
record, word A contains a 9-bit literal alphabet size and a 23-bit maximum
back-reference distance. Word B contains a 9-bit literal model capacity,
10 unused bits and a 13-bit high-distance capacity. Word C contains four byte
capacities for length models, least-significant byte first. The phase targets
are the two section stops followed by decoded length. Require their
nondecreasing order. At each phase start reset all adaptive models and the
phase's decoded-history count; do not restart the entropy reader.

Consume entropy bits most-significant bit first. Initialize numerator N with
the first seven bits and denominator D with 128. Before an arithmetic choice,
while D is at most 8388608, append the next eight bits to N and multiply D by
256. A choice with total T uses q=floor(D/T), and selects the bucket containing
min(floor(N/q),T−1). For bucket boundaries [a,b), replace N by N−q*a and D by
q*(b−a), except that the final bucket uses old D−q*a. Uniform choices use unit
buckets. Locally zero-pad stored compressed data only to its next multiple of
four bytes; never read the next file object as entropy padding.

Each adaptive model has an escape entry initially weighted 4, total weight 4,
capacity equal to its supplied capacity plus one, current range [0,16384],
next rebuild threshold 8 and growth step 4. With model maximum M, the rescale
threshold is clamp(32*M,256,15160); maximum growth is 128 when M≤64, otherwise
min(2*M,rescale/2−32).

Before choosing a symbol, rebuild if total weight has reached the next
threshold. If that threshold has reached the rescale threshold, halve all
weights; remove zero-weight non-escape entries by swapping the last entry
into the removed slot. Move the first greatest-weight non-escape entry to
the last slot. Revive a zero escape weight to one when there is capacity.
Recompute total weight. For the range rebuild use factor=floor(131072/total),
and cumulative increments floor(weight*factor/8), forcing the last boundary
to 16384. Double the growth step when it is at most half the maximum growth;
otherwise use maximum growth. Next threshold is total plus this step.

Choosing a bucket increments its weight and total by one. A non-escape bucket
returns its value. On escape, entries created since the last range rebuild
are pending: if any exist, a uniform binary choice of one selects uniformly
among them and adds two to its weight and total. Otherwise create a new entry
of weight two, disable the escape weight if capacity is now full, and read its
new value by the caller's uniform range. Model entry ordering is observable;
sorting entries instead changes the stream.

Phase model configuration:

| Model | Model maximum M | Supplied capacity / new-value range |
|---|---|---|
| Four literal models | literal alphabet size minus one | word B's low nine bits / literal alphabet size |
| 65 length models | 64 | C byte `max(0,3−floor(previous length token/16))` / 65 |
| Low distance | min(max distance+1,4) minus one | min(max distance+1,4) / same |
| High distance | floor(max distance/1024) | B's high thirteen bits plus one / floor(available/1024)+1 |
| One middle-distance model per high-distance value | min(floor(max distance/4)+1,256) minus one | min(floor(max distance/4)+1,256) / min(floor(available/4)+1,256) |

Previous length token starts at zero. Read from that length model and retain
the new token. Token zero emits one literal from the model selected by total
decoded byte count modulo four. Tokens 1…60 copy token+1 bytes; tokens 61…64
copy 128, 192, 256 or 512 bytes. Available history is min(max distance, bytes
written in this phase). Read low, high, middle distance symbols in that order;
distance is high*1024 + middle*4 + low + 1. Copy sequentially so overlap works.
Reject references before phase history or output beyond the phase target.

## Descriptor traversal

A selected disk descriptor member is eight u32 words: kind, name token/reference,
child-type reference, fixed-array count, three extra words, reserved reference.
Kind zero terminates a descriptor. A fixed-array count of zero means one scalar;
otherwise it is the number of repeated values. There is no automatic host-ABI
padding between members. Inline size is the sum of member sizes times counts.

| Kind | Value representation in this file profile |
|---|---|
| 1 | Inline child object |
| 2 | Four-byte reference to child object |
| 3 | u32 count, reference to contiguous child objects |
| 4 | u32 count, reference to an array of four-byte object references |
| 5 | Type reference, object reference; use the referenced descriptor |
| 7 | Type reference, u32 count, reference to contiguous objects |
| 8 | String as described above |
| 9 | u32 transform flags, float32 translation[3], quaternion[4], scale/shear[9] |
| 10 | float32 |
| 11/12 | signed/unsigned 8-bit integer |
| 13/14 | signed/unsigned normalized 8-bit storage; retain raw bytes, interpret at the consuming field |
| 15/16 | signed/unsigned 16-bit integer |
| 17/18 | signed/unsigned normalized 16-bit storage |
| 19/20 | signed/unsigned 32-bit integer |
| 21 | IEEE binary16 storage |
| 22 | Empty reference occupying four bytes |

The scene actually exercises kinds 1,2,3,4,5,7,8,9,10,12,14,15,16,19,20; support
for the remaining listed primitive widths is not a claim of real-file coverage.
Mesh and animation layouts are discovered through descriptors, not guessed
from model names. `ExtendedData` is a variant and contains necessary material
information. Source authoring paths inside strings are informational: resolve
the explicitly manifested basename, never attempt those authoring paths.

## Bounds and measured observables

Profile limits: 32 MiB per decoded section, 64 sections, 100000 array elements,
128 members per descriptor, 64 KiB per string and 64 levels of object traversal.
All additions/multiplications used for bounds checks are checked. Require
stored/list extents inside the file, fixup source slots fully inside their
section, destination references inside the target section, no duplicate source
fixups, finite floating-point values for consumed fields and no cyclic type-size
recursion or bone hierarchy. Memoize object identity for repeated references;
a repeated reference is not itself an error. Do not allocate using unchecked
file lengths.

| Input | Decoded section byte counts, section order 0…7 | Fixup counts in nonempty fixup lists |
|---|---|---|
| warrior.gr2 | 6040, 0, 0, 58684, 4044, 0, 7392, 0 | section 0: 116; section 6: 70 |
| warrior_idlea.gr2 | 2156, 0, 0, 0, 0, 0, 6848, 0 | section 0: 160; section 6: 64 |
| forest_europe.gr2 | 6820, 7260, 624, 0, 0, 0, 7040, 0 | section 0: 255; section 6: 68 |
| unitmodels_stringdatabase.gsd | 115736, 0, 0, 0, 0, 0, 192, 0 | section 0: 3630; section 6: 5 |
| terrainmodels_stringdatabase.gsd | 5100, 0, 0, 0, 0, 0, 192, 0 | section 0: 246; section 6: 5 |

Vectors include 14 nonempty section hashes, relocation-list hashes and semantic
dereference results. A relocation-list hash serializes its tuples in stored
order as three little-endian u32 values each; no process pointer is serialized.
This does not expose a native executable address. A dictionary digest uses
each GSD string in array order as u32 UTF-8 byte count followed by those bytes.
