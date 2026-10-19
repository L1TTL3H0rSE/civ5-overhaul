# C6x: supplied covered-sample height updates

This contract composes an initial raw16 height and an explicitly ordered list
of already-covered sample updates. It preserves every event and feeds its
stored low16 result into the next event. It supplies neither triangle coverage
nor the event sequence of an original load. Named owner-height generation
remains **0/7**.

The later height-processing path can read and replace a height previously
written by H9. Therefore a correct conditional H8/H9 result is not automatically
the later captured idle-raster value. C6x specifies one numerical component of
that later path; it does not establish a complete generator or explain an
observed mismatch by selecting inputs.

## Input and supplied conditions

`compose(data)` accepts exactly:

```json
{
  "initial_raw16": 257,
  "updates": [
    {
      "barycentric_bits": ["3f800000", "00000000", "00000000"],
      "height_bits": ["3f000000", "00000000", "00000000"],
      "diagonal_bits": ["00000000", "00000000", "00000000"],
      "edge_bits": ["00000000", "00000000", "00000000"]
    }
  ]
}
```

This example returns raw16 **256**, with one ledger row. A zero blend weight
still performs normalization, multiplication, truncation and storage.

`initial_raw16` is an integer in 0..65535. `updates` is a list of 0..256 objects
with exactly the four fields shown. Each field contains three lowercase,
eight-digit hexadecimal IEEE binary32 encodings. Every input is normal or
either signed zero, with magnitude at most 32768. Barycentric values must be
nonnegative. There is no exact sum-one requirement: the source consumes rounded
edge results, and supplying a tuple does not prove its geometric reachability.

Each operation rounds to binary32 using nearest, ties to even. Nonfinite or
nonzero subnormal rounded intermediates are rejected. Genuine IEEE rounding
of a sufficiently small exact result to zero is allowed; a representable
subnormal result is never silently flushed to zero. The final truncated
integer must fit signed 32 bits, or the entire composition is rejected.
Exceptional conversion sentinel behavior is outside this profile.

Calling this contract asserts valid, stable storage and metadata, normal
completion, no concurrent writes, the supplied RN32 arithmetic profile, and
that each update has already passed coverage. Coverage, barycentric
construction, vertices, event order, and the original execution environment
remain external prerequisites. Limits bound this checker, not native input
validation. Booleans, decimal floats, unknown fields, malformed encodings and
incorrect list shapes are rejected. All record shapes and input scalars are
validated before arithmetic. The function does not mutate its input and
returns only a complete result; an invalid later event returns no prefix.

## Numerical rules

Let `R` round one scalar result to binary32. The inputs are barycentric values
`b0,b1,b2`, vertex heights `h0,h1,h2`, diagonal weights `d0,d1,d2`, and controls
`c0,c1,c2`. All products and additions below are separate operations. There is
no FMA or reassociation.

The six quadratic terms are:

```
t0 = R(R(d0*b0)*b0)
t1 = R(R(d1*b1)*b1)
t2 = R(R(d2*b2)*b2)
t3 = R(R(R(c0*b1)*b0)*2)
t4 = R(R(R(c1*b2)*b1)*2)
t5 = R(R(R(c2*b2)*b0)*2)
```

Start `q=t0`, then add `t1,t2,t3,t4,t5` in that order, applying `R` after each
addition. Set `alpha=max(0,q)`; there is **no upper clamp**.

```
height   = R(R(R(h2*b2) + R(h1*b1)) + R(h0*b0))
weighted = R(height*alpha)
retained = R(R(float32(old_raw16)*K) * R(1-alpha))
scaled   = R(R(weighted+retained)*65535)
integer  = truncate_toward_zero(scaled)
raw16    = integer mod 65536
```

`K` is exactly the binary32 encoding `37800080`; 1, 2 and 65535 are exactly
representable binary32 constants. Converting an old uint16 to binary32 is exact.
The modulo is the nonnegative residue 0..65535, also for negative integers.
There is no saturation and no zero-alpha shortcut.

Under this profile, exhaustive evaluation of the zero-alpha roundtrip changes
512 of the 65536 possible old words, always decreasing by one; the first is
257 to 256. That numerical result does not prove that any owner pixel received
a zero-alpha update.

Both zero signs are represented as `00000000` in the public numeric ledger.
This does not claim exact IEEE zero-sign or exception-flag equivalence. For
the admitted finite operations, replacing either signed zero with numeric
zero preserves every nonzero result and the final truncated integer: there
is no reciprocal/division by zero or sign-bit-dependent branch, and the
lower clamp treats both as equal. A nonzero subnormal is still rejected.

## Output and order

The result has exactly `raw16` and `ledger`. An empty update list preserves
the initial word and returns an empty ledger. Every event, including an
identical duplicate, produces one row with:

| Field | Meaning |
|---|---|
| `index`, `before_raw16` | Zero-based event index and the word consumed by this event |
| `quadratic_bits`, `alpha_bits` | Ordered sum and lower-clamped weight |
| `triangle_height_bits`, `weighted_bits` | Reverse-order height sum and its weighted result |
| `retained_bits`, `scaled_bits` | Retained prior height and final scaled binary32 value |
| `cvtt_i32`, `raw16` | Valid truncating conversion and stored low16 |

Each bit field is eight lowercase hex digits, with canonical positive zero.
The next event consumes the preceding row's `raw16`, not its untruncated float
or signed integer. The supplied order and duplicates are never sorted, merged
or removed. The ledger includes no material state; the source can update
material separately.

## Evidence and checks

The source-qualified scalar span contains 281 code bytes plus 16 constant
bytes. A separate receiver/storage audit covers 10686 bytes and establishes
the later height-write path. Private addresses, disassembly, assets and
captured data remain outside the public contract. Provenance hashes and the
exact boundary are recorded in the companion JSON.

The corpus contains **36** literal complete results and **42** domain rejects.
It covers all six terms, endpoint/interior values, lower clamp, alpha above
one, zero-weight loss, sum order, truncation, low16 wrapping, both sequence
orders, duplicates, the 256-event bound and normal/underflow boundaries. The
independent private reference and its review are separate from the public
checker. Hashes detect artifact changes; they are not a numerical oracle.

```
python -B client/tools/c6x_height_check.py
python -B client/tools/c6x_height_check.py --self-test
```

`validate(spec_path, self_test=False)` uses the same checks. Text pins normalize
LF/CRLF. Self-test rejects 12 deliberate contract/corpus corruptions. Parent
integration owns the shared suite hook and full regression checks.

Original geometry, covered sample sequence, triangle inputs, material updates,
scheduler completion, phase lifetime, and ambient arithmetic remain unknown.
This contract does not select H7 classes, change RNG state, shift measured
pixels, or promote membership in a conditional H9 result set into successful
owner generation.
