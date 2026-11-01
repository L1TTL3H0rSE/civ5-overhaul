# C6 surface preview — review candidate

A standalone diagnostic surface for the historical T129 `A6-r5c-idle-1` snapshot.
It does not implement the native mesh, visibility, materials, water, gamecore, or S1d.
No game files or mod assets are used.

The payload is `surface-u16le.bin`, 10880×7808, 169902080 bytes, SHA-256
`a43f1f6e086b98a438cbf097c1e5e985fc281dfbbfa32323ec589146879c8709`.
The source manifest and camera JSON must match the hashes in `preview.json`.
The sample is little-endian at offset `2*(y*10880+x)`.

Engineering geometry, not native mesh: bounded inclusive rectangle x=4063..4575,
y=1984..2496, step=8; row-major vertices; each cell uses `(a,b,c),(b,d,c)`
where a=(x,y), b=(x+8,y), c=(x,y+8), d=(x+8,y+8). Raster XY converts to
world as `x-5440`, `f32(f32(y*0.866f)-3380.864013671875f)`; Z is
`f32(f32(raw*f32(1/255))*f32(0.2))`. These use C6h/S2 world basis and
C6-WORLDZ-15. Near the named plot (65,33), raster sample (4319,2240) is the patch anchor; no vertical exaggeration.
The camera is the exact C6n `A6-r5c-idle-1` view/projection, 1914×1051.
Diagnostic grayscale by interpolated world height: `0.2 + 0.7 * saturate(z / 45.0)`; depth test, no culling, dark background. Geometry heights are unchanged. Offscreen
RGBA8 readback is an engineering frame, not original-client parity.

## Build and review

Build with `python client/s2/preview/build.py --toolchain <portable-toolchain> --out <new-D-dir>`.
Compilation and linking are sequential; each checks direct free commit >= 6144 MiB,
C: >= 30 GiB, D: >= 100 GiB and waits instead of reducing thresholds. Source,
compiler and executable hashes, commands and logs stay in the output directory.
No code runs during build. Compiler is pinned to 19.1.7, SDK 7.0 and VC9 x64.

After root review only, run `preview.exe <surface-directory> <new-output.rgba>`
from the source root via a resource supervisor: direct free commit >= 6144 MiB,
C: >= 30 GiB, D: >= 100 GiB, client commit cap 8192 MiB, sampled process and
system memory, module identity and terminal exit. Stop on resource threshold;
never run concurrently with another native core. This wrapper is intentionally
not included: root must review/authorize the actual execution and supervisor.

The program checks all three input identities, endian and dimensions, rectangle,
index/vertex bounds, exact readback bytes, device feature level, depth attachment,
viewport and camera projection, and fails closed. It saves exactly
1914*1051*4 bytes RGBA8. Readback must show a non-background pixel; inspect the
image and compare repeated captures only after permission. Geometry validity is
not proof of native rendering or snapshot visibility.

Before any native frame, the CPU-only check is `python client/s2/preview/check_inputs.py <surface-directory>`.
It verifies all payload/manifest/camera hashes, fifteen endian/boundary samples,
rectangle and mesh arithmetic and Rome centre against the measured camera clip.
It does not run a renderer. GPU shader compilation also requires the reviewed
supervisor to maintain the resource gates throughout execution.

The preview sample vertex (4319,2240) is not the exact plot-centre XYZ: use
published plot XYZ for any future markers. The chosen patch refers to named
plot (65,33) in this historical snapshot; it makes no claim about capital
identity. Raster sample step is 8; adjacent vertex-grid index step is 1. The
65×65 vertex grid contains 8192 triangles; these are engineering choices. Native partition, steps, LOD and stitch remain unknown.
