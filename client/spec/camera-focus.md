# Ordinary 3D focus request

Static qualification of the existing mode-zero focus path, through the normal gameplay queue to the ordinary main camera. This closes the missing request-to-controller link. It does not establish a first-load request, listener ordering, a measured motion trajectory or visual acceptance.

## Reused inputs and scope

Reuse C5p's admitted plot/selection producer and its mode choice, C6o's normal gameplay queue, C6r's enclosing call order, C6h's main camera pose and position acceptance, and the separately reviewed CameraView matrix/bounds producer. C6n's linked idle pose is a snapshot, not a focus request or evidence of a future emission.

This contract covers the producer's mode zero, which supplies a finite world point Q and an immediate flag of false. Use C6-WORLDZ-13's plot-to-oriented-cube/world XY path and C6-WORLDZ-15's terrain-height result. **Q.z is terrain height.** The conversion transforms `(q,r,s,1)` with the accepted world basis, scales and centres XY, converts XY back to integer raster indices, samples terrain and overwrites output Z with that height. It does not retain the intermediate transform's Z or use hover plane 12, zero or water height.

For an in-bounds integer plot centre in the qualified C6k snapshot, reuse the actual C6y world provider's measured X/Y and `z=f32(f32(raw16*f32(1/255))*f32(0.2))`, as specified in `c6k-height-handoff.md` and `c6k-height-table.json`. Their matrix and arithmetic already qualify all centres. Keep the provider's state admission; another state or unresolved height must not silently become a valid focus point. The pending XYZ values are copied into their own queue record.

## Lua entry to mode zero

The accepted C4 native surface identifies `UI.LookAt` as a namespace function taking a real core Plot wrapper in slot 1 and `lua_tointeger` conversion in slot 2. The checked entry requests that Plot with provider error-on-failure enabled, forwards it and the converted second argument to the internal look-at service, releases its temporary references and returns zero Lua values. It does not enforce an exact argument count or interpret extra arguments as a camera position.

Thus the real `UI.LookAt(plot)` call reaches mode zero: a missing or nil second argument converts to zero. Explicit numeric zero also qualifies. This is integer conversion, not a boolean instant/smooth option. Nonzero converted modes are outside this result and must not be silently routed to mode zero. Lua's documented nonnumeric-to-zero conversion is applicable; nonintegral and out-of-range numeric corner cases are not newly qualified here. [Lua 5.1 conversion reference](https://www.lua.org/manual/5.1/manual.html#lua_tointeger).

The internal producer requires a non-null admitted Plot and graphics initialization. When graphics are not initialized, it posts no focus record. Invalid/missing slot-1 Plot is a provider error boundary, not a default target. For integration, reuse the existing real Plot provider rather than accepting a fabricated coordinate table. `UI.LookAtSelectionPlot` has a separate selection/mode producer and is excluded from this minimal Lua bridge; this result must not turn it into an alias unconditionally.

The callback is attached to the same main-view controller whose pose supplies rendering and CameraView. Registration is performed by that view's activation/connect path. The consumer must already be connected and alive. Merely constructing Lua CameraView or adding its listener is not this native registration operation.

## Delivery and target update

The normal gameplay drain dispatches eligible records through the registered callback list. Keep C6o's existing reentry, retained-record and pending-suffix rules. In C6r's selected root entry, the gameplay call is skipped while its sampled core-busy result is true; a reached gameplay call precedes the guarded state/helper portion. This is not a claim that every focus request is delivered in the same rendered frame. Record order is meaningful; do not introduce target coalescing.

On callback entry, clear all directional-motion flags and clear only the active inertia bit. Other controller state, including an already pending force flag, remains intact.

Let B be the camera-to-world pose's backward axis, T the prior target eye and Q the requested world point. Require finite values, B.z != 0 and valid existing world/configured camera bounds. The candidate eye target preserves **T.z**, not necessarily the current eye's height:

```
k  = f32(-1 / B.z)
dz = f32(T.z - Q.z)
C.x = f32(Q.x - f32(f32(k * B.x) * dz))
C.y = f32(Q.y - f32(f32(k * B.y) * dz))
C.z = T.z
```

Apply C6-CAMERA3D-04 position acceptance to C. It uses ground-focus correction and inclusive configured limits; it is a test, not a clamp. On success, replace T with C. On failure, retain the old target. In both cases, the inverse height parameter is recovered from the resulting target height using the existing C6h logarithmic rule. Do not clamp this inverse result to user wheel limits.

For the selected false flag, the callback does not write the current eye, change orientation/projection, set force, or emit CameraViewChanged. Clearing motion flags occurs even when the candidate is rejected. The adjacent true-flag branch can copy an accepted target immediately to the eye; this does not authorize substituting true for this producer's false flag.

## Subsequent ordinary step, bounded to no-wrap focus motion

Use the actual main-view camera-step delta and state, with the distinct clock rule below. The following part applies when no intervening drag, inertia or directional operation overwrites the supplied eye/target before the ordinary target-following stage. World X wrapping is outside this motion qualification.

At that stage let D = f32(E - T), componentwise, for current eye E. The native path computes the Euclidean length with extended intermediate arithmetic, tests it against 1, then stores the recomputed length d in binary32 and tests d > 1 again. If either test fails, this stage leaves the eye alone: there is no mandatory final snap and no focus-derived emission.

For admitted d > 1 the mathematical motion rule is:

```
a = 0.9756097793579102       // exact stored binary32 constant
b = 1.024999976158142       // exact stored binary32 constant
r = max(0, a * pow(a * d, 0.25) - delta)
s = f32(f32(f32(f32(r) * f32(r)) * f32(r)) * f32(r))
s = f32(s * b)
invD = f32(1 / d)
E'.x = f32(T.x + f32(f32(invD * D.x) * s))
E'.y = f32(T.y + f32(s * f32(invD * D.y)))
E'.z = f32(T.z + f32(s * f32(invD * D.z)))
```

The power and its surrounding multiplications/subtraction use native extended intermediates. The sign comparison uses the unrounded extended value; its nonnegative branch uses the already stored binary32 value. The formula is not a claim of bit-identical portable pow behavior. Preserve explicit binary32 stages and distinguish mathematical equivalence from native numeric reproduction. No native zero-delta early return is present in this selected branch; do not add one solely because a generic interpolation routine normally has it.

The resulting eye is stored in the existing pose. This reached motion branch marks the step active even if the stored result happens to compare equal. The already qualified producer then emits its current real view matrix through CameraViewChanged; its predicate is activity/force, not a comparison with a retained V. Subsequent bounds calculation and conditional VisibilityUpdated follow the separately qualified order. Other qualified activity and force causes still apply when this focus branch is inactive.

## Camera clock, distinct from root/UI timer delta

The constructed main-view clock obtains elapsed time from `(QueryPerformanceCounter - originCounter) / QueryPerformanceFrequency`. Counter units divided by counts per second qualify seconds at this source. [Counter documentation](https://learn.microsoft.com/en-us/windows/win32/api/profileapi/nf-profileapi-queryperformancecounter), [frequency documentation](https://learn.microsoft.com/en-us/windows/win32/api/profileapi/nf-profileapi-queryperformancefrequency).

For a reached update of that clock, let `previous`, `count`, `scale`, `fixedStep`, `positiveCap` and `accumulated` be its actual current state. It samples the source even when fixed stepping is enabled. Select `now = previous + fixedStep` when fixedStep > 0; otherwise use sampled elapsed seconds. Select rawDelta = 0 when count == 0, otherwise now - previous. Store `delta64 = rawDelta * scale`, then replace it with positiveCap only if positiveCap > 0 and delta64 > positiveCap. Add delta64 to accumulated, store now as previous and increment the count. The camera caller rounds the stored binary64 delta to binary32; it does not use the separate enclosing-root GetTickCount delta.

Constructor values are scale=1, fixedStep=-1, positiveCap=0.2, count=0 and zero previous/accumulated/delta. These are constructor facts, not a measurement of the saved idle clock. Scale and fixed step are mutable. First update of a newly constructed clock produces zero; a resumed idle fixture is not a fresh native constructor. A negative rawDelta is not lower-clamped in this body. Actual update cadence, pause/focus behavior, modified clock parameters and live floating environment remain distinct qualifications. Do not assign a constant 1/60 delta or infer that each rendering call advances this clock.

On the selected ordinary GameViewState step, clock update is called before the later reached main-camera update in that same state step. The latter reads the then-current stored delta; there are intervening calls, so reentry/mutation must not be silently excluded. Other callers of the camera update exist. This establishes the selected update-before-camera order, not one tick per rendered frame or all-path cadence.

## Measured idle inputs for this integration

Bounded reads of the same two C6n idle dumps confirm the concrete clock class, updater and source, and agree on these parameters. Their full hashes are inherited from the retained qualified receipts; this is not two independent loads.

| Input | Measured value in both snapshots |
| --- | --- |
| Clock multiplier / fixed step / positive cap | 1 / -1 / 0.2 seconds |
| Clock already updated | Yes, nonzero update count |
| Main-view camera update enabled | true |
| Early drag/history branch enable mask | clear; that branch is skipped in this observed state |
| Configured acceptance X interval | [-5311.99169921875, 863.87890625] |
| Configured acceptance ground-focus Y interval | [-2715.708740234375, 1773.7132568359375] |
| World X interval | [-5439.5, 5439.5] |
| World Y interval | [-3380.430908203125, 3380.430908203125] |
| World minimum Z / X wrap | 0 / false |
| Inverse-height base | 50 |

Use a new own-client time origin with these admitted clock parameters. Historical counter origins, accumulated times and measured ~5.5 ms deltas are not portable inputs or a fixed cadence. Establish the new local clock baseline separately from restoration of camera/retained visibility state. The observed inactive/force-zero state remains such until a qualified cause changes it.

## Acceptance and remaining boundary

A resumed C6n idle-fixture integration starts with the qualified eye and an equal target, inactive and force flags zero, and the already retained visibility bounds (57,27)..(73,41). Retain the complete accepted bounds state, not only the exposed eight integers. A new controller with zero retained bounds or force=true is not a restoration of this idle state. The first subsequent real focus is a distinct transition that can be tested without claiming constructor/load-order reproduction.

A concrete client integration should establish that an admitted real plot request reaches this connected ordinary controller, updates/rejects the target correctly, advances the pose on a reached admitted step, renders from that same pose and delivers that pose's V to an already registered CameraView consumer. Exercise rejection, exact one-unit distance, a repeated request, and no request; do not emit merely to make the test pass. A scoped supplied-input scalar check is not an independent native trajectory reference.

The current client load scenario has no observed UI.LookAt/LookAtSelectionPlot call to feed a new bridge. Native C5p includes an internal capital-focus producer, which is a separate lifecycle source. A future user focus request can use the qualified path above, but adding its bridge alone cannot establish initial CameraView delivery. The missing load-source transition and its order relative to controller connection and Lua listener attachment remain separate UNKNOWNs. No generic initial replay or force=true is authorized by this result.
