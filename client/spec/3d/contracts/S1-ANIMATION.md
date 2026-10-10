# S1-ANIMATION — Warrior IdleA curves and deterministic sampling

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| S1-ANIMATION-01 | DATA | warrior_idlea.gr2, Animations[0] | Duration is 6.000000476837158 seconds; TimeStep is 0.01666666753590107, Oversampling 2. One track group `Point_WORLD` contains 23 transform tracks. Track order differs from skeleton order: match exact names. |
| S1-ANIMATION-02 | DATA | All 69 selected transform curves | Encodings/counts are identity format 2: 25; D3 constant format 4: 20; D4 constant format 5: 11; packed quaternion format 9: 9; packed quaternion format 8: 2; shared-scalar position format 18: 2. Every nonconstant selected curve has degree 2. |
| S1-ANIMATION-03 | CORPUS-public | PUB-CURVE-8 and PUB-CURVE-9, GetKnots/QuatFromControl | Decode quaternion formats 8/9 with the knot/control packing, selector table, sign and missing-component rule below. Controls are spline control points, not ordinary interpolation keyframes. |
| S1-ANIMATION-04 | CORPUS-public | PUB-CURVE-18, GetKnots/GetPoints and truncated scale | Decode format 18 using one scalar control code for all three independently scaled/translated channels. Reconstruct its knot scale from the high half of a float32 bit representation. |
| S1-ANIMATION-05 | DATA | Identity and constant descriptors, track group metadata | Identity position is zero, orientation is `[0,0,0,1]`, scale/shear is 3×3 identity. Constants expose their float32 Controls directly. The selected group has identity placement, zero accumulation/loop translation and no root-motion object, vector tracks or text tracks. |
| S1-ANIMATION-06 | BINARY | S1-GRANNY-SPLINE, high confidence | Native degree-2 evaluators combine three adjacent controls by quadratic component weights. A separate normalized variant divides the result by its Euclidean norm. This establishes the interior evaluator shape, not which runtime path selected this idle curve. |
| S1-ANIMATION-07 | CORPUS | S1-CONVENTION; PUB-SPLINE supplies the clamped indexing reference | The baseline uses the clamped quadratic sampling rule below and normalizes sampled quaternions. Do not replace it with linear keyframe interpolation or per-segment SLERP. Sampling endpoints and loop policy are fixed benchmark conventions. |
| S1-ANIMATION-08 | CORPUS | S1-CONVENTION, absolute local animation channels | Sampled channels replace corresponding local transform components; they are not deltas added to the bind pose. A wholly missing bone track uses its bind transform. An identity curve in a present track means identity, not bind fallback. |
| S1-ANIMATION-09 | CORPUS | S1-CONVENTION, deterministic clock | Frame n uses t=(n/60 + phase) modulo the recorded duration, with n an integer, not elapsed wall time. Small scene phase is zero. Heavy instance j uses phase=j*duration/50. Advance all 50 distinct poses each frame. Raw-curve vectors use their explicit unwrapped time, including the exact endpoint. |
| S1-ANIMATION-10 | UNKNOWN | MEASURE-ANIMATION-NATIVE | Native endpoint extrapolation/wrapping, crossfades, normalization-path selection, exact floating-point instruction behavior and unselected curve formats are not runtime-verified. Add boundary/transition captures and new real curve families before extending the native claim. |

## Curve records

Access `PositionCurve.CurveData`, `OrientationCurve.CurveData` and
`ScaleShearCurve.CurveData` through their variant descriptors. The concrete
header field is named `CurveDataHeader_<encoding>` and contains Format and
Degree. Do not require a field literally named `CurveDataHeader`.

Format 2 has a Dimension and no control array. Formats 4/5 have three/four
float32 Controls. For formats 8 and 9 the `KnotsControls` array contains
respectively unsigned 16-bit or unsigned 8-bit values. With array length 4N,
the first N values are knot codes; the rest are N triples of control codes.
Knot seconds equal code divided by `OneOverKnotScale`.

Let b be 15 for format 8 and 7 for format 9; Q=2^b−1. Each triple (a,c,d)
stores three low-b-bit values. The high bits of c and d select the omitted
quaternion component: 2*high(c)+high(d), with components ordered X,Y,Z,W.
The stored components occupy the next three cyclic component indices. The
high bit of a is the sign of the omitted component.

`ScaleOffsetTableEntries` has four low-to-high nibbles, one per quaternion
component. Each nibble chooses an affine scale/translation pair from this
format table (values are rounded to float32 before use):

| Selector | Scale divided by sqrt(2) | Translation divided by sqrt(2) |
|---|---:|---:|
| 0 | 1 | −1/2 |
| 1 | 1/2 | −1/4 |
| 2 | 1/4 | −3/8 |
| 3 | 1/4 | −1/8 |
| 4 | 1/4 | 1/8 |
| 5 | 1/8 | −1/8 |
| 6 | 1/8 | −1/16 |
| 7 | 1/8 | 0 |

Selectors 8…15 negate both entries of selectors 0…7. A stored component is
low(code)*scale/Q + translation. The omitted component is the signed square
root of one minus the sum of the other three squared components. Reject a
residual below −0.000001; clamp a smaller negative rounding residue to zero.
This representation already carries signs: do not independently flip control
quaternions to another hemisphere before the specified spline evaluation.

For format 18, the array length is 2N: N byte knot codes followed by N byte
scalar controls. Form a float32 by placing `OneOverKnotScaleTrunc` in its high
16 bits and zeroing the low 16 bits. Knot seconds are code divided by that
positive scale. A scalar control c expands to the three values
`c*ControlScales[k]+ControlOffsets[k]`. Validate finite values, valid array
divisibility, positive scale and nondecreasing knots.

## Clamped quadratic curve sampling

For constants/identity, return the one specified value. Otherwise let K be the
N knots and C the N controls. Extend both arrays at either end by repetition
of their first/last item. If t is before the first knot, return C[0]; if t is
at or beyond the last, return C[N−1]. Else choose the rightmost interval i with
K[i]≤t<K[i+1], including repeated knots.

Define the usual B-spline basis: B(j,0)=1 in [K[j],K[j+1]), zero elsewhere.
For degree d, use the sum of `(t−K[j])/(K[j+d]−K[j])*B(j,d−1)` and
`(K[j+d+1]−t)/(K[j+d+1]−K[j+1])*B(j+1,d−1)`; a zero denominator contributes zero.
The sampled vector is the sum over j=i−2…i of **B(j,2)*C[j+1]**. The +1 control
index is intentional. Normalize a resulting quaternion and reject zero norm.
Position/scale channels are not normalized. Build the pose with S1-SKELETON.

Vector comparisons use absolute component tolerances: decoded knots and
controls 0.000002; sampled position/quaternion 0.00002; composed matrices
0.0002; skinned source positions 0.002. Do not compare floating-point pose
hashes across implementations. Input/decoded-byte hashes remain exact.
The analyst used double arithmetic on decoded float32 inputs to calculate
reference values; a conforming float32 implementation has the stated budget.

Quantized knot endpoints are not necessarily the clip duration. In particular,
the format-18 position curves end at approximately 6.01183432 seconds, beyond
the recorded duration. Under the explicit raw clamp/modulo convention, the
pose at raw t=duration differs slightly from t=0: maximum world-matrix component
difference measured here is 0.01944838 source units. Do not silently add a
crossfade or force the final knot to duration in one stack. This tiny loop
discontinuity is shared by the benchmark; native loop boundary behavior remains
UNKNOWN. Raw endpoint and beyond-end vectors preserve the distinction.
