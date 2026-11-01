# CameraView producer bridge — static mapping qualified, cadence partial

Continuation: `camera-view-bounds.md` now resolves the bounds/retained-state dependency described below and adds an independent measured native reference. The first-delivery timing limitation remains. Read both contracts together; the "What is still required" bounds frontier is historical.

This narrows the native payload and local cadence left open in C4-SIGNALS-15 for the inspected ordinary main-view route. The C6-LAYERS-12 consumer rules remain valid. No game/debugger/client execution, C++ implementation or event injection was performed.

## Qualified native mapping

On the inspected ordinary main-view controller update path, **CameraViewChanged delivers the current working view matrix V**, computed as inverse(camera-to-world pose), from the same embedded base camera used by the accepted C6n rendering matrix provider. The native method computes V and P into separate outputs; the event receives V. The Lua adapter walks all sixteen binary32 values consecutively into one-based rows/columns. No transpose, view-projection multiplication, viewport scaling or UI scaling occurs on this route.

Reuse C6n's row-vector world-to-camera convention and native world units: world Z up, forward negative camera Z. The event has no named position/FOV/viewport fields. Projection remains a separate matrix; CameraView.lua does not subscribe to CameraProjectionChanged, so adding that event cannot repair this consumer. This proof identifies a producer route; it does not turn the historical T129 matrix into a live event or establish every camera mode.

## Qualified local cadence

The main-view update first runs its embedded controller. During that controller call, a local activity/force predicate may emit CameraViewChanged synchronously through its native event slot. It is not a sixteen-float matrix inequality test and it is not unconditional per frame. The route includes movement/activity branches, a force flag which is consumed, and a renderer-mode condition. After the controller returns, the main view updates its rendering matrices and publishes its view state.

The publisher compares **two blocks of eight 32-bit values each** against retained copies. If either block differs, it updates the copies and emits VisibilityUpdated. If both are equal, this publisher emits no VisibilityUpdated. The Lua delivery is eight integers, matching accepted C4-SIGNALS metadata; CameraView ignores these arguments and only sets its dirty flag. A change in the compared state can occur outside the eight exposed values. Do not substitute an empty argument list merely because this listener ignores arguments. VisibilityUpdated is native-only: its Lua Call/CallImmediate reader explicitly errors.

For this non-reentrant main-view call path, when both emissions occur, the **camera emission precedes the visibility emission**. This is a local call-order fact, not a universal frame-order or cross-context guarantee. There are also separate calls to matrix publication outside that controller call, so a visibility notification is not evidence that a camera notification accompanied it.

## What is still required

The selected CameraView consumer initially has dirty=true, then requires a camera payload before it can compute. Its later updates require the relevant dirty notification. A newly attached listener is registered without replay in the inspected Add adapter; neither first delivery after UI setup nor delivery before its first eligible timer tick was observed.

The own client has a real, named C6n rendering input, but **no qualified producer of the compared visibility-bound state and its retained previous state**. The exact derivation/units of those native bounds and initial/force conditions remain outside this mapping result. Emitting VisibilityUpdated every tick, or only when V changes, is not established behavior. A camera-only bridge could exercise the first dirty computation but would not qualify continuing viewport updates.

Next bounded analytic dependency: qualify the native main-view bounds producer immediately feeding the inspected publication comparison, including initial retained state. This enables a faithful native-origin dirty producer using actual client camera/bounds inputs. Then connect the same rendering-camera instance to the existing native event delivery path; do not use Lua Call to manufacture the visibility event.

Next admitted runtime observation: selected CameraView registration → first real V delivery → bounds/dirty delivery → eligible timer → PlotEnter/Leave/full-set response, followed by one real camera movement and one unchanged interval. Record matrix and bounds generation together. Test projection-only and late-registration behavior as separate unresolved cases. This validates actual consumer delivery and freshness; visual viewport acceptance remains separate.
