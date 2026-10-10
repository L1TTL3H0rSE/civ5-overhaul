# C1: installed FPK container contract

ANALYST, 14a. Measurement of the owner's data files only, 2026-10-10.
No executable was opened or analyzed. No renderer or production reader is supplied.
The measurement reader and original synthetic tests are in
`../tools/fpk_probe.py` and `../tools/test_fpk_probe.py`.

Evidence covers **147 packages, 30,557 entries, 2,373,988,644 container bytes,
2,372,463,779 payload bytes**. Every package is under the installed `Resource`
tree. No MODS FPK was found. All package SHA256 values, entry counts, extension
counts, opaque-word distributions, table ends and **441 extracted-range digest
vectors** are in `fpk-test-vectors.json`. Extraction stayed in memory.
The manifest records each whole source package, including bytes outside samples.

## Header and entry table: MEASURED

All integer fields below are unsigned little-endian. Offsets are bytes from the
start of the FPK, unless explicitly relative to an entry. There is no external
index required for these packages.

| Absolute offset | Length | Measured field/value |
|---:|---:|---|
| 0 | 4 | 6; semantic meaning UNKNOWN, not asserted to be a version |
| 4 | 4 | `FPK_` identifier |
| 8 | 2 | 0, 0; meaning UNKNOWN |
| 10 | 4 | entry count |
| 14 | variable | entry table in payload order |

At entry start `s`, let `n` be the name byte length and `p = (-n) mod 4`.

| Offset relative to `s` | Length | Field |
|---:|---:|---|
| 0 | 4 | `name_length = n` |
| 4 | n | name bytes, without a zero terminator |
| 4+n | p | if p>0: first byte equals p, remaining p−1 bytes are zero |
| 4+n+p | 4 | `opaque_low` |
| 8+n+p | 4 | `opaque_high` |
| 12+n+p | 4 | payload `size` |
| 16+n+p | 4 | absolute payload `offset` |
| 20+n+p | — | next entry begins |

The encoded name padding is **not all zero**. Counts for p=0/1/2/3 are
7,530 / 7,691 / 7,860 / 7,476. The table starts at offset 14; its fields are not
globally four-byte aligned. Every payload offset is globally four-byte aligned.

`opaque_high` is zero in all 30,557 entries. `opaque_low` is zero in 30,442;
115 have nonzero values. The pre-existing repository probe labels these eight
bytes as a timestamp, but that semantic interpretation was **not independently
established here**. Keep the two words opaque; do not interpret them as a
compression flag from this evidence.

Every measured name is lowercase ASCII, contains neither a path separator nor
a zero byte, and is unique within its package. Cross-package collisions exist.
Length extrema and duplicate-name checks are also recorded per package.
Latin-1 decoding in the probe preserves arbitrary bytes; only ASCII was observed.

## Payload layout and verification: MEASURED

The first payload begins at `align4(table_end)`. For every subsequent entry,
`offset[i+1] = align4(offset[i] + size[i])`. The package length equals
`align4(last_offset + last_size)`. All intervening and final alignment bytes
were checked to be zero. There were no observed gaps, overlaps, out-of-bounds
entries, trailing sections or reordered payloads in this corpus.

Read exactly `size` bytes at `offset`: this produces the bytes whose SHA256 is
recorded in each vector. DDS headers at their ordinary offsets and XML data
are directly present. **No FPK-level decompression was needed** for the measured
entries. There is no additional compressed-size field in this measured layout.
This says nothing about compression *inside* DDS, GR2, audio or FIC payloads.
Unobserved FPK versions/compression modes remain UNKNOWN.

Bounds, exact reads, observed header/name padding, payload ordering, alignment
and final length are enforced by the probe. It is deliberately a corpus
measurement tool. C3 must make its own production reader from the contract
and tests, and decide explicit failure handling for unmeasured layouts.

| Package under `game/Resource/DX9/` | Entries | Table end | First payload | Container bytes |
|---|---:|---:|---:|---:|
| `UITextures.fpk` | 1421 | 63690 | 63692 | 162125240 |
| `Expansion1UITextures.fpk` | 726 | 36190 | 36192 | 86168056 |
| `Expansion2UITextures.fpk` | 1467 | 73518 | 73520 | 128219376 |
| `LeadersTextures.fpk` | 1 | 54 | 56 | 268 |

The base UI package contains 1,410 DDS entries and 11 FIC entries; the two
expansion UI packages contain 726 and 1,467 DDS entries respectively.
For a small independent offset check, `LeadersTextures.fpk` has package SHA256
`a8fee47f86c0eed3431bc3a13814acd3b49465af826bf61ac399d597f0164c38`.
Its sole entry `black_0_0_0_0.dds` has name length 17, offset 56, size 212, and
payload SHA256 `d69a0d3a50871b1a098a7b916f55b6c9e5176ef28e049d6719450bde092de0d7`.
The JSON has the full large-package hashes and further samples, including the
base/expansion variants of `civilzationvatlas.dds`.

## UI virtual names: DERIVED, with load-order UNKNOWN

**UI assets are both packed and loose.** Base controls and original font pages
are in the UI FPKs. EUI art, installed UI_4K pages, VP/mod atlases and some base
art are loose. The physical `Assets/UI/Fonts` directory has metric XML files;
it does not contain the original DDS font pages.

UI XML can refer to a basename or a path under `Assets/UI/Art/...`, even when
the corresponding image is only a lowercase basename entry in an FPK. The
closure scanner records the original reference and matches case-insensitive
basenames. It uses declared Civ5Pkg priorities as an explicitly DERIVED profile
and retains equal-rank candidates. It does not establish the client's VFS
algorithm, path fallback, package mount order, loose-versus-packed precedence
or equal-priority tie rule. These are C2 UNKNOWNs, not permissions to choose
an arbitrary file in C3.

Reproduce table/payload measurements without asset exports:

```powershell
python client/tools/fpk_probe.py "Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V/Resource/DX9/LeadersTextures.fpk"
python -m unittest discover -s client/tools -p 'test_fpk_probe.py'
```

All 147 packages are remeasured by `asset_inventory.py`. These checks establish
the recorded data-container contract; they do not establish renderer, VFS,
shader, whole-client or visual conformance.
