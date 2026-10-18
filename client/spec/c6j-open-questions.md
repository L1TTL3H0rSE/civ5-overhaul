# C6j — open questions

ANALYST 14a, static only. Each question names the exact boundary and what would close it.

## Q1. Piece placement (stage H6, C6-WORLDZ-09) — protected

The height-blend dispatcher's first call is a protected stub; selection, placement rectangle,
rotation/flip and per-tile order are produced behind it. Analysis stopped at the stub. Close
with the owner-present GridToWorld sweep (c6j-height.md, MEASURE-C6J-HEIGHT). Two sub-questions
the sweep answers by itself: (a) is the result repeatable across two loads of the same save?
MSVCR90 `srand` seeds only the calling thread, the blend stages run as tile jobs, and the
protected stage's use of random state is unknown, so a fixed seed does not by itself imply a
fixed placement; (b) do the seven named plots differ from
the flat/coast composites (15300 → 12.000000954, 9766 → 7.659608) — i.e. do hill, forest and
coast pieces overlap Rome's centre sample.

## Q2. Unprotected upstream stages (H4, H5, H7) — located, not reproduced

Plot classification jobs, coast polyline generation (the first direct `rand` user after
`srand`, on the initialization thread) and tile class masks are deterministic code outside the
protected stage. Reproducing them does not produce a Z without H6. Commission them only if
off-centre heights or terrain picking become necessary after the plot-centre sweep exists.

## Q3. x87 precision control in the store stage (C6-WORLDZ-07)

The store divides and scales on the x87 stack with truncation forced in the control word; the
precision-control field is inherited. Vectors assume the MSVC default (53-bit) and record the
24-bit result; they are identical in every vector. Near a truncation boundary the two settings
could differ by one raw unit; the sweep's raw16 values settle the owner machine.

## Q4. Water surface (C6-WORLDZ-11)

The formula storing `f32(f32(P·sz)·255)` into the height object's field +4 is settled; no static
writer of the renderer parameter P and no consumer of field +4 were found. The rendered water Z
therefore remains unknown and is not the hover plane (12), the shoreline XML level or a raster
sample. Close with a renderer-level capture (outside the Lua surface) or a later static pass
dedicated to the water renderer.

## Q5. Basis last bits (C6-WORLDZ-14) — external library

All basis matrix operations are imports from d3dx9_42.dll (SHA-256 recorded). This task did not
analyse that Microsoft library. Owner decision needed only if a static answer is preferred to
the measurement; the sweep gives native x/y for every plot on the owner machine.

## Q6. Stale historical pin in C6i

`client/spec/3d/c6i-assets-01.json` records the previous SHA-256 of
`client/spec/c6h-world-basis.json` (cb8923…) as the corpus input C6i read. This brief extended
that JSON (`c6j_continuation`, rows 09/10 text), so the pin now names the earlier revision.
The c6i suite does not verify it and still passes. C6i's owner may re-pin or keep it as a
historical identity; C6j did not edit C6i files.

## Q7. Loose-library path

Compiled weight, dominance and material channels are transformations of the loose BLEND/T1
images, not byte copies. The owner profile uses the compiled library, so this does not affect
it; a profile that falls back to loose files (missing or wrong-version compiled library) would
need the loose builder qualified first.

## Q8. Camera (C6-CAMERA3D-08)

Unchanged: the final FOV and far getters are protected float-getter stubs (C6h). No new
static evidence; the C6h three-phase camera measurement still applies.
