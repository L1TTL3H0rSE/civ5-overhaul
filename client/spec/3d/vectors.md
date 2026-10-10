# Vector execution contract

`contract-vectors/S1-*.json` uses the existing schema 1 with the eight S1
families registered by `contract_vectors.py --suite 3d`. Every family is
computational and requires at least ten cases. The files contain **303** cases:
GRANNY 66, MESH 31, SKELETON 33, ANIMATION 39, PLOT 30, HEX 28, TERRAIN 46,
MATERIAL 30. This is a bounded scene corpus, not all 12412 GR2 entries.

Schema validation is mandatory but separate from execution. An implementation
must read the manifested installed inputs and calculate the expected fields.
Returning the vector's expected object, matching by vector ID, substituting
predecoded analyst data, disabling a failing assertion or calling the original
runtime is not execution. Unknown rules do not appear in passing vectors.

## Common semantics

All indices are zero-based. `assets` enumerates the inputs; when `input.asset`
is absent, the scene's corresponding model, dictionary, map or material from
that list is implied. Resolve names by exact container/member, not global
search order. Verify their SHA-256 against `assets.json` before decoding.

Required `viewport` is physical P2 and `scale=2` is schema metadata; none of
the file-format calculations depends on display DPI. An `operation` selects
the calculation, not a call into the original API. Matrix arrays list
mathematical rows and act on column vectors. Floating-point source storage is
IEEE 754; raw-byte hashes do not include host padding.

Expected integers, strings, booleans, nulls, lengths, ordering and SHA-256 are
exact. Compare the named expected fields; diagnostic supersets are allowed.
An absolute-tolerance field applies to computed numeric components in that
expectation, not to IDs, counts or byte values. Use distinct channel/matrix/skin
tolerances where provided. Reject non-finite actual values. Do not quantize
computed values to make them pass a digest.

The GRANNY cases include **14 nonempty section decodes** and **10 nonempty
fixup lists**, in addition to header, dictionary and semantic object-path
checks. No ten-case minimum is met by ten copies of an empty section.
The ANIMATION cases compare all 23 world matrices at fifteen times, not just
a visible vertex or the duration metadata.

## Operations

| Family / operation | Calculation and output meaning |
|---|---|
| GRANNY / header | Read version, declared/actual size, section count, type tag and stored CRC after validating the file. |
| GRANNY / decode_section | Decode the numbered section, report mode, cumulative stops, byte length and SHA-256 before fixups. |
| GRANNY / fixup_digest | Validate every tuple of that section's fixup list; report count, stored-order tuple digest, in-bounds result and duplicate-source count. |
| GRANNY / dictionary_digest | Decode GSD strings; report count, unique complemented-CRC keys and length-prefixed UTF-8 string digest. |
| GRANNY / object_path | Follow descriptor fields and references from root. Dot-separated decimal segments are array indices. For an array report count; for an object report sorted field names; for a scalar/string report value. |
| GRANNY / reject_mutation | Read and verify the real Warrior seed, mutate an in-memory copy as below, then run the format validator. Expected REJECT refers to that mutated copy. Never write it back to the game or fixtures. |
| MESH / mesh_digest | Resolve the named Warrior mesh or forest model ordinal; compute stream hashes, counts and any specified group/weight/index observables. |
| MESH / vertex | Decode the selected vertex's fields, including raw weight/binding bytes and all three stored UV components. |
| MESH / triangle | Return the three selected stored indices in order. |
| SKELETON / binding_map | Match mesh binding names to skeleton names and return the complete ordinal mapping. |
| SKELETON / bind_bone | Compute the selected bind-world matrix. Report name, parent, translation column and upper 3×3 basis. |
| SKELETON / bind_skin_position | Apply bind-world times inverse-bind and all four influences to the selected vertex. |
| ANIMATION / animation_metadata | Report the clip/group counts and histogram of all 69 curve formats. |
| ANIMATION / curve_controls | Decode the selected curve's knots and first/middle/last controls; middle index is floor(N/2). No time interpolation yet. |
| ANIMATION / sample_pose | Use explicit unwrapped time and the common clamp policy; report the specified channels, two skinned positions and all world matrices in skeleton order. |
| ANIMATION / instance_time | Calculate the heavy-instance phase and modulo time from integer frame; no real-time clock. |
| PLOT / plot | Decode one base plot; resolve names and retain raw fields. Report absent fields as null. Absent river edges have null flow even if a flow bit is stored. |
| PLOT / crop | Copy selected records in local row order into a logical digest stream, resolve census values and count river-presence plots. |
| PLOT / base_array | Decode all base records after version-specific header data and hash their original eight-byte storage in row order. Do not include scenario data. |
| HEX / hex_center, corner | Apply the explicit coordinate/recentering or corner formula. |
| HEX / hex_topology | Generate the complete N=16 index stream and report the specified samples/counts/digest. |
| HEX / workload_population | Repeat crop content, count geometry/instances and apply the scene eligibility rule; hash selected unit plot pairs as u32 values. |
| HEX / project | Apply the common camera to the supplied point, report NDC and pre-raster screen coordinates. Target/up/FOV/near/far come from the scene. |
| TERRAIN / piece_descriptor | Parse the selected CSV and H input, preserving all sixteen masks and dependency names; calculate H red extrema. |
| TERRAIN / height_normal | Evaluate the common height and centered-difference normal at the supplied local XZ point using real H bytes. |
| TERRAIN / layer_weight | Evaluate the prescribed secondary layer smoothstep weight from the supplied relief. |
| TERRAIN / select_piece | Select one of the five fixed Europe kinds from terrain name/elevation. |
| MATERIAL / unit_texture_binding | Follow the named sampler's actual GR2 material relation to its manifest-qualified texture. |
| MATERIAL / unit_material_metadata | Read shader/state/parameter metadata; do not reinterpret numeric native state enums. |
| MATERIAL / dds_header | Read named color resource extent, compression, mip count and caps2. |
| MATERIAL / lambert | Apply the common normal/light/albedo equation before framebuffer quantization. |
| MATERIAL / forest_alpha_test | Apply the common cutout predicate, including threshold equality. |

Mutation selectors are symbolic, not file addresses: `magic` XORs the first
magic byte with 1; `file_size` increases the declared file size by 1; `crc`
XORs the last stored file byte with 1; `version` replaces the version with 99.
The original seed identity is verified first. Do not let a second whole-file
SHA check replace the intended format-boundary check after the deliberate
mutation. No native error message or error-number fidelity is required.

## Reports and disagreement

For every case record ID, implementation revision, input hash verification,
execution status, actual named values, expected values, largest numeric error
and comparison result. Report separate totals for PASS, FAIL, ERROR and SKIP.
All cases must execute; SKIP is never included in the pass count. Keep raw
logs and asset-derived debug outputs ignored. Committed result summaries may
contain only names, hashes, counts and limited numeric differences.

A disagreement with a vector is an analytical issue to report with its ID and
smallest reproducible input, not permission to change that expected value.
If the analyst corrects the contract, version the profile and rerun **both**
implementations. The shared schema checker must continue passing its unchanged
C2 default suite. No renderer conformance is inferred from that checker alone.
