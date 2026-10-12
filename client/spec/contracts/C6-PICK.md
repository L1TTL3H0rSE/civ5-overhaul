# C6-PICK — C6e screen to strategic plot

ANALYST under 14a. Sources: [provenance](../c6e-provenance.md).
This is a geometric hit, not selection, movement, a legal command or a
disclosure of plot contents. C5 dispatch/legality and UI input ownership still
apply. Screen coordinates are pixels relative to the renderer viewport's
top-left; first subtract its actual window origin. Do not use desktop pixels
or the height of an assumed unobstructed map panel.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-PICK-01 | BINARY | UI-C6E-PICK; UI-C6E-PICK-CALLER; UI-C6E-PICK-WRAP | Use the same actual renderer viewport V, artwork pan P and zoom z as rendering. If WrapX, first normalize the local pan as C6-CAMERA-03's closed interval [0,222*W]; do not mutate the stored camera. Artwork point A=P+(screen-V/2)/z. For native candidate selection let nx=-trunc(float32(A.x*float32(-1/222))) and ny=-trunc(float32(A.y*float32(-1/192))). Candidate columns are nx-2..nx, candidate rows H-ny..H-ny+1. This is six candidates, not a polygon-alpha test or a generic axial rounding prescription. |
| C6-PICK-02 | BINARY | UI-C6E-PICK | Iterate rows ascending, then columns ascending. Compare squared Euclidean distance in screen pixels to centers `(222*x+128+111*(y odd),192*(H-y)+128)`. Update only for strictly smaller distance; exact equal computed distances retain the first candidate, hence smaller y then smaller x. The actual operation order and float32 rounding matter at ties; no epsilon tie band is observed. Terrain's drawn hex is not used as the hit polygon. |
| C6-PICK-03 | BINARY | UI-C6E-PICK-WRAP | After choosing a winner, wrap its X by repeatedly adding W while negative and subtracting W while >=W. This yields 0..W-1, including negative exact multiples mapping to 0. Do not reuse an unrelated Map.GetPlot negative-multiple quirk. Y never wraps. Distinct repeated map images identify the same canonical plot. Only then accept if both coordinates are in map bounds; no clamping to the nearest map-edge plot. |
| C6-PICK-04 | BINARY | UI-C6E-PICK; UI-C6C-TERRAIN-PLACEMENT | Grid, texture alpha, owner, visibility and sprite coverage do not enter this helper. A gap can still hit a plot. An off-map candidate participates in the competition and can cause rejection; it must not be discarded early to force a valid result. Ignore output coordinates when the native boolean result is false. |
| C6-PICK-05 | CORPUS | C6-CAMERA explicit-state boundary; C6-INPUT ownership; C5-INPUT/C5-COMMAND | Require finite renderer-local screen/pan, finite positive z, positive integral W/H/V dimensions, and a qualified camera/viewport. If a HUD/popup owns the input, do not dispatch a map action from the geometric hit. A valid geometric hit on unexplored space does not provide its hidden contents or authorize a command. C6f can implement geometric clicks with a declared diagnostic camera, but cannot label them restored-native-camera conformance. |
| C6-PICK-06 | UNKNOWN | A6-C6E-PICK | Confirm native mouse-coordinate rounding and engine/UI delivery with existing plots: exact shared midpoint, midpoint +/- one representable input step, a three-center junction, grid gap, both X seam images and top/bottom outside bounds. Record actual renderer-local input, V/P/z, geometric result and separately the final input owner/action. The mathematical tie convention is resolved; window-message quantization and native capture confirmation remain open. |

Reference arithmetic contract (not native code; nine lines):

```text
P0 = closed_X_wrap(P) if WrapX else P
A = float32(P0 + float32((screen - float32(V/2)) * float32(1/z)))
nx,ny = -trunc(f32(A.x*f32(-1/222))), -trunc(f32(A.y*f32(-1/192)))
rowY = f32(f32(uint32(ny))*192 - P0.y)
colX = f32(f32(nx-2)*222 - P0.x)
visit two rows then three columns, adding f32(-192) per row and f32(222) per column
center = f32(V/2 + f32(z*f32((colX + oddRow*111 + 128,rowY + 128))))
retain first strictly smallest f32(f32(dx*dx)+f32(dy*dy))
canonicalize X if wrapped; return accepted bounds check and only an accepted plot
```

The uint32 in the initial row coordinate records the native conversion for
off-map candidate rows; it is not permission to accept an out-of-map result.
The supported vector domain keeps finite intermediate distances. Candidate
centers advance by float32 additions, matching the bounded loop. There is no
MSAA or polygon sample-coverage dependency. Computational groups `centers`,
`ties`, `seams`, `outside` have ten or more vectors each; provider group
`input-boundary` has at least three. Float inputs are rounded to binary32
before evaluation; accepted plot identity and tie ordering are exact.

## C4l addendum — hover observes the raw winner

Rule 04's instruction to ignore coordinates on rejection remains the map
action/accepted-hit contract. The native **hover** caller is a separate
consumer: it reads the picker-written winning coordinates even on rejection,
stores the narrowed grid pair and posts mouse-over-hex when changed. See
[C4-WORLDHUD-03](c4l-world.md). Do not force a valid edge plot or authorize a
map command from that rejected hover. The six-candidate order, tie handling
and existing C6 vector expectations are unchanged. Physical input rounding
and native event timing remain A6-C6E-PICK.
