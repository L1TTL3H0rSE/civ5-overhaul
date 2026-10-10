# S1-SKELETON — hierarchy, local transforms and skinning

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| S1-SKELETON-01 | DATA | warrior.gr2, Skeletons[0] and Models[0] | Skeleton `Point_WORLD` has 23 named bones. Each parent is either −1 or an earlier bone. The model references this skeleton and one mesh; model InitialPlacement is identity. |
| S1-SKELETON-02 | CORPUS-public | PUB-GR2-TYPES, transform representation | Transform fields are flags, translation XYZ, quaternion XYZW and a 3×3 scale/shear array. Translation, orientation and scale/shear presence bits are respectively 1, 2 and 4. Absent components mean zero, identity quaternion or identity matrix. |
| S1-SKELETON-03 | DATA | Bind local transforms and all 23 InverseWorldTransform matrices | The mathematical column-vector interpretation below produces world-bind times inverse-bind identity within 0.00005 per component. Its skinning reconstructs every bind vertex within 0.00002 source units in the analyst calculation. This is a DATA consistency result, not native runtime sampling. |
| S1-SKELETON-04 | DATA | Meshes[0].BoneBindings and Skeletons[0].Bones | Resolve each binding by exact bone name. The binding-to-skeleton index sequence is `3,11,14,22,12,13,21,4,5,15,16,17,18,7,8,9,10,19,20,1`. Every binding resolves uniquely. |
| S1-SKELETON-05 | CORPUS | S1-CONVENTION, baseline skinning equation | At time t, palette matrix for binding j is worldPose[matchedBone] times that bone's inverse-bind. Blend positions by all four UNORM8 weights divided by 255. Blend normals using the same matrices' upper 3×3 blocks and normalize once afterward. Then apply the common scene transform. GPU vertex skinning is mandatory for the measured baseline. |
| S1-SKELETON-06 | CORPUS | S1-CONVENTION, validation | Reject missing/duplicate bone names, cycles, invalid parents, non-finite transforms, zero quaternion norm and active influences outside the binding array. Zero-weight lanes still retain their recorded indices in decode vectors. Do not substitute identity bones to hide an error. |
| S1-SKELETON-07 | UNKNOWN | MEASURE-SKELETON-NATIVE | Native retargeting, LOD bone reduction, dual-quaternion paths, blend masks and nonuniform-scale normal handling are not established. Add a real file exercising each case and compare a future authorized pose capture before claiming support. |

## Matrix convention

This specification writes matrices acting on column vectors; an implementation
may store them differently if it produces the same values. Normalize a present
quaternion before constructing R. For q=(x,y,z,w), R's rows are:

```text
[1−2(y²+z²), 2(xy−zw), 2(xz+yw)]
[2(xy+zw), 1−2(x²+z²), 2(yz−xw)]
[2(xz−yw), 2(yz+xw), 1−2(x²+y²)]
```

The serialized scale/shear values and inverse-bind values are read with their
first dimension contiguous: mathematical `S[row,col] = values[3*col+row]` and
`B[row,col] = values[4*col+row]`. Local transform is translation times R times S,
with homogeneous last row `[0,0,0,1]`. For a root, world=local; otherwise
world=parentWorld*local. Do not apply inverse-bind twice, put model scaling into
each bone, or interpret the mesh binding ordinal as a skeleton ordinal.

The root's flags are zero even though its stored translation includes a tiny
nonzero residual. Respect the flags. The specified consistency tolerances cover
that residual and the source float32 authoring precision.

All bone names/parents are available through the real descriptor graph; the
vectors test every bone's parent, local transform and world translation, and
several inverse-bind/palette results. Use numeric tolerances for computed
matrices. Hashes apply only to exact serialized input streams, not platform
floating-point arithmetic.
