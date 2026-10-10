# S1-MESH — real vertex streams, topology and material groups

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| S1-MESH-01 | DATA | warrior.gr2, Meshes[0], VertexDatas[0], TriTopologies[0] | One mesh named `Warrior`: 863 vertices, 2022 unsigned 16-bit indices, 674 triangles. One material binding and one group: material 0, first triangle 0, triangle count 674. |
| S1-MESH-02 | DATA | Warrior vertex descriptor and decoded vertex section | Vertex field order is Position float32[3], BoneWeights UNORM8[4], BoneIndices uint8[4], Normal float32[3], Tangent float32[3], Binormal float32[3], TextureCoordinates0 float32[3]. Stride is 68 bytes. Preserve all fields in the CPU decode result even when the shader consumes fewer. |
| S1-MESH-03 | DATA | All Warrior topology entries and 863 weight/index tuples | Triangle indices are zero-based into the vertex array. Every index is in range. Four weights sum to 255 for every vertex. BoneIndices index the mesh's 20 BoneBindings, not the skeleton's 23-bone array. |
| S1-MESH-04 | DATA | forest_europe.gr2, all twelve mesh descriptors | Forest meshes are static streams: Position, Normal, Tangent, Binormal and TextureCoordinates0, all float32[3], stride 60 bytes. In model-array order the mesh vertex counts are 9,9,9,9,10,9,9,10,11,9,9,18; triangle counts are 8 for the first eleven and 16 for the last. |
| S1-MESH-05 | DATA | Forest Models[0].MeshBindings[0].Mesh | The scene uses only model `Object11` / mesh `Object11`, nine vertices and eight triangles, with `forest_europe.dds`. The other eleven variants are decoded for vectors but are not added to the scene. |
| S1-MESH-06 | CORPUS | S1-CONVENTION, scene conversion | Apply the common source-to-world conversion, scale and placement in the scene contract. Consume the first two texture-coordinate components without a V flip; DDS rows and UV origin are defined in S1-MATERIAL. Do not weld, reorder or simplify imported geometry for the baseline. |
| S1-MESH-07 | CORPUS | S1-CONVENTION, canonical digests | Vertex digests concatenate each declared field's little-endian storage bytes in vertex order, with no padding. Triangle digests concatenate indices in stored order as u16; group digests use three u32 values per group: material, first triangle, triangle count. No host pointers or JSON formatting enter hashes. |
| S1-MESH-08 | UNKNOWN | MEASURE-MESH-REST | Other vertex declarations, topology adjacency, morph targets, LOD meshes, tangent-space handedness and native culling rules are outside the selected scene. Inventory new descriptors and capture their consuming pipeline before expanding coverage. |

The root's `Meshes`, `VertexDatas`, `TriTopologies` and `Models` are related
objects, not four copies of the geometry. Follow `Models[].MeshBindings[].Mesh`,
then `PrimaryVertexData` and `PrimaryTopology`. Follow material bindings by group
index. Keep identity while following references so shared buffers remain shared.

`Indices16` is the selected index source. A generic importer must not silently
choose an empty `Indices` array instead. Preserve signedness in the descriptor
but interpret the selected u16 storage as unsigned. Validate that group triangle
ranges stay inside the topology and do not require an absent material.

The first Warrior vertex is measured in the vectors, along with ten further
spread-out vertices, topology samples and whole-stream hashes. Its bind-space
bounding box is minimum `[-95.27348327636719,-12.504790306091309,-0.037816017866134644]`,
maximum `[53.27140808105469,13.375921249389648,117.9019546508789]`.
The unusually wide bind pose is not a reason to crop the model: the idle pose
changes it. Scale the full source model by the fixed scene rule.

For static forest placement the spike uses the selected mesh's raw bind-space
positions, recentered/scaled as specified in the scene. It does not infer a
native forest placement from the one-bone authoring skeleton or from its units.
