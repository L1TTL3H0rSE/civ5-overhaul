# CameraView bounds and dirty producer — qualified ordinary 3D route

This completes the bounds dependency left open in `camera-event-producer.md`. It qualifies the mathematical bounds producer and retained comparison for the accepted normal, no-wrap main view. It does not qualify a first callback after listener registration, a general camera controller, strategic mode, or visual viewport acceptance.

## Inputs and calculation

Use the **same current camera instance** as rendering and CameraViewChanged: its current inverse-pose V, current perspective P, accepted C6-WORLD extents/scales/forward cube basis, inverse cube orientation, and core map W/H. Neither terrain heights nor revealed/visible-plot counts enter this calculation. No H6/G0 completion or fitted viewport count is required.

With row-vector matrices, let c0..c3 be columns of P. The camera-space planes are c3-c2, c2, c3-c0, c3+c0, c3+c1, c3-c1. Normalize each by the length of its XYZ normal, then transform the row plane by transpose(V). Use current P, not the older frustum-like fields retained in the camera snapshot.

For each active camera image, intersect side-plane pairs (2,4), (2,5), (3,4), (3,5), using zero-based indices, with each horizontal plane Z=0 and Z=127.5 in native world units. Take componentwise minimum and maximum XY of these eight points. Near/far planes are not used in these intersections. The two heights are fixed constants here; they are not sampled terrain elevations or CameraView.lua's ground-plane intersection.

Convert each XY endpoint as follows, preserving binary32 stages where specified:

1. Let `rx = f32(f32(x + f32(extentX * .5)) * f32(1/sx))`, and similarly for Y. This uses **half the world extent**, not the raster origin used by hover conversion. Keep the reciprocal-then-multiply sequence.
2. Multiply `(rx, ry, 0, 1)` by the accepted forward cube matrix. Apply accepted C6-PICK3D-03 half-away rounding and sum correction, then inverse orientation. Convert to grid `(q + floor(r/2), r)`.
3. Raw lower is rounded lower minus `(1,1)`; raw upper is rounded upper plus `(1,1)`. Final lower is componentwise clamp(raw lower minus `(1,1)`, `(0,0)`, `(W,H)`); final upper is clamp(raw upper plus `(1,1)`, `(0,0)`, `(W,H)`). Thus the final expansion is two cells. The upper clamp is W/H, not W-1/H-1.

The native helper also stores a clamped world rectangle, but its grid conversion uses the **unclamped XY extrema**. Do not clamp the world endpoints before cube conversion. Bounds are a conservative camera region, not an exact set of visible or revealed plots.

This algorithm is qualified for finite, valid current camera/basis inputs, nonsingular intersections and representable integer arithmetic. The native intersection helper rejects `abs(det) < f32(.0001)` without changing its output; its caller prezeros points and ignores success. Do not introduce a terrain/zero/last-view fallback as qualified behavior for invalid inputs. General singular/nonfinite and rounding-boundary parity remain outside this measured owner result. Imported matrix-operation precision is not proven bitwise by the scalar validation model.

## State, notification and initialization

Keep lower and upper arrays of four XY pairs: two blocks of eight signed 32-bit words, **64 compared bytes in total**. The helper overwrites active-image pairs only. The publisher compares every word against its retained copies; if any differs, it copies both full blocks and emits VisibilityUpdated. Unchanged blocks emit nothing on this route. Do not clear inactive pairs on every update or compare only the exposed event fields.

The eight Lua arguments are `(min0.x, min0.y, max0.x, max0.y, min1.x, min1.y, max1.x, max1.y)`. Images 2/3 still participate in the native comparison even though absent from these arguments. CameraView.lua ignores the arguments and marks itself dirty. Use native event delivery, not the rejected Lua Call producer.

Main-view construction zeroes both retained blocks. Controller reset initializes force to **0**; startup explicitly writes 0 before subsequent camera operations. This is not evidence that later startup cannot set it. Add does not replay the current matrix or bounds. Do not set force=true merely because a subscriber appeared.

The ordinary non-reentrant update emits CameraViewChanged when its activity/force predicate admits it, then updates matrices/bounds and publishes changed bounds. When both events occur on this route, V arrives before the dirty notification. Other publication routes and callback reentrancy prevent a universal one-to-one/frame-order claim. CameraView's initial dirty=true alone does not supply its missing matrix.

## Independent measured reference and its limits

Both retained, hash-qualified C6n idle snapshots from **one load** contain the same camera V/P, current planes, world basis, current bounds and retained copies. They independently record:

| State | Lower XY | Upper XY |
|---|---|---|
| Raw bounds | (58,28) | (72,40) |
| Final bounds | (57,27) | (73,41) |
| Retained bounds | (57,27) | (73,41) |

There is one active image; all other compared pairs are zero. Scalar calculation from measured native planes and, separately, from accepted C6n V/P matches these integers exactly. The actual bound bytes are the reference; the formula's output is not an independent reference. This is no new load and no recorded event tuple.

Both snapshots separately contain renderer-condition=0, force=0 and previous-activity=0. The renderer trigger requires value 2; it is not the main-view mode (which is 1 here). Current local activity of a future controller call was not captured. Therefore this idle fixture does **not** establish a pending camera emission or first delivery after attachment. With unchanged measured bounds, its publisher comparison is equal and emits no dirty event. With newly zeroed retained blocks and these nonzero final bounds, a subsequent publication would detect a difference; whether the listener exists then remains unobserved.

## Next integration and acceptance

The missing bounds input is now resolved using accepted camera/world components. One coherent implementation can connect the actual rendering camera, native matrix delivery, this bounds calculation and the complete retained comparison. Preserve the established activity/force conditions; a stationary fixture plus listener registration does not authorize a synthetic first event.

Next runtime evidence must show selected listener registration, actual camera emission eligibility, V delivery, changed-bounds delivery, an eligible timer step, and actual PlotEnter/Leave/full-set responses. Include one unchanged interval and one genuine camera update. If cold delivery is absent, report that specific initialization/producer-lifecycle blocker rather than setting force or injecting events. Client integration and visual viewport acceptance remain separate results.
