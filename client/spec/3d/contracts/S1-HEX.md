# S1-HEX — common geometry and camera convention

Every rule in this family describes the benchmark, not a recovered native
coordinate system. The source map supplies plot content; this document fixes
how both stacks place it in the same 3D scene.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| S1-HEX-01 | CORPUS | S1-CONVENTION, pointy hex basis | World axes are right-handed, +Y up. Hex circumradius is 1. A plot at global map (x,y) has center `(sqrt(3)*(x+(y mod 2)/2),0,−1.5*y)` before recentering. |
| S1-HEX-02 | CORPUS | S1-CONVENTION, corner order | Relative XZ corners in order are `(0,−1), (−sqrt(3)/2,−1/2), (−sqrt(3)/2,1/2), (0,1), (sqrt(3)/2,1/2), (sqrt(3)/2,−1/2)`. A center-to-corner-to-next-corner triangle has a +Y normal. |
| S1-HEX-03 | CORPUS | S1-CONVENTION, origin | Recenter by the midpoint of the minimum and maximum plot-center X and Z of the workload. Keep source/global row parity in the small scene; the heavy grid uses virtual global (44+x,55+y). Heights are not recentered. |
| S1-HEX-04 | CORPUS | S1-CONVENTION, subdivision | Each of six triangular sectors is subdivided with N=16 by the barycentric construction below. Retain duplicates at sector boundaries. Each plot has 918 vertex slots and 1536 triangles. Both workloads use the same tessellation, with no LOD or subdivision change. |
| S1-HEX-05 | CORPUS | S1-CONVENTION, height attachment | Add the prescribed terrain height to each local sample's Y. Normals are calculated from the prescribed height function, not each backend's default mesh-normal generator. Adjacent boundary positions coincide at height zero; lighting seams of the stand-in are accepted equally. |
| S1-HEX-06 | CORPUS | S1-CONVENTION, fixed camera | Perspective, vertical FOV 50 degrees, near 0.1, far 250, up (0,1,0), target (0,0.2,0). Small eye (9,12,14); heavy eye (52,70,82). Aspect ratio is the actual physical viewport ratio. No camera controls, zoom, camera shake or strategic-view mode. |
| S1-HEX-07 | CORPUS | S1-CONVENTION, projection and clipping | Use the right-handed look-at and canonical depth-zero-to-one projection below. Render the whole requested viewport, without letterboxing or dynamic resolution. An internal reversed-depth implementation is allowed only if it preserves this camera, visible geometry and depth ordering. |
| S1-HEX-08 | CORPUS | S1-CONVENTION, reproducible topology digest | Generate sector order, i-major then j-minor vertex order, and triangle order exactly as below. Serialize indices as little-endian u32 for the digest. CPU geometry values compare by numeric tolerance, not float hash. |
| S1-HEX-09 | CORPUS | S1-CONVENTION, scene workload population | Count the repeated crop and place units by the scene's ordered eligibility rule. Placement digest is the selected local plot pairs in instance order, each pair two little-endian u32 values. |

## Subdivision

For sector corners a and b, iterate i=0…N and j=0…N−i. Create one vertex with
local XZ `(i*a+j*b)/N`. Remember its index V(i,j); vertex indices are global
within the plot and sectors are appended in corner order. Iterate i=0…N−1,
j=0…N−i−1 and emit:

```text
(V(i,j), V(i+1,j), V(i,j+1))
if i+j < N−1: (V(i+1,j), V(i+1,j+1), V(i,j+1))
```

There are 153 vertices and 256 triangles per sector. Texture coordinates for
height lookup are `u=x/sqrt(3)+0.5`, `v=z/2+0.5`; their origin is the first DDS
row. UVs for terrain color are twice those values with repeat addressing.
No grid lines, hex borders or decorative outlines are drawn.

## Camera calculation

Let f=normalize(target−eye), r=normalize(cross(f,up)), u=cross(r,f). A world
position p maps to view coordinates `(dot(r,p−eye),dot(u,p−eye),dot(−f,p−eye))`.
Let c=cot(FOV/2), a=viewportWidth/viewportHeight, n=near and zf=far. For view
coordinates (x,y,z), homogeneous clip coordinates are
`(x*c/a, y*c, z*zf/(n−zf)+n*zf/(n−zf), −z)`.
Divide XYZ by W. NDC +Y points up; physical screen +Y points down. Screen
coordinates are `(width*(ndcX+1)/2, height*(1−ndcY)/2)` before raster sampling.

The heavy grid repeats crop content using local `(x mod 7,y mod 7)` but uses
its own continuous 40×40 geometric coordinates. Its center must not be computed
by repeating already-recentered seven-plot chunks. Geometry vectors include
odd/even parity, corner radii, shared boundaries, subdivision counts/indices,
height samples and camera projection points.
