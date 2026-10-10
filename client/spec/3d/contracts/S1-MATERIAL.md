# S1-MATERIAL — dependency names, bindings and common shader

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| S1-MATERIAL-01 | DATA | warrior.fxsxml, Mesh/Animation/Texture nodes | Mesh is Warrior.gr2; IdleA is Warrior_IdleA.gr2 with event code 1000. FXSXML lists unit environment dull/sharp, irradiance, Warrior SREF and DIFF textures. It declares dependencies; it does not itself establish texture sampler semantics or exact shader math. |
| S1-MATERIAL-02 | DATA | Warrior material ExtendedData and Maps | ShaderSet is UnitShader_Skinned. BaseTextureMap binds warrior_diff.dds; SREFMap warrior_sref.dds; IrradianceCubeMap unit_irradiance.dds; DullEnvironmentCubeMap unit_environment_dull.dds; EnvironmentCubeMap unit_environment_sharp.dds. Match these logical names to exact manifest candidates. |
| S1-MATERIAL-03 | DATA | UnitShaderSkinnedDynamicData / UnitShaderTextures | Dynamic inputs are BoneMatrices, TeamColorS, AlphaValuesS; declared byte sizes 1536,16,16. Texture parameter names agree with rule 02. SkinBoneCount is 32 in material metadata; it does not replace the actual 23-bone skeleton or 20 mesh bindings. |
| S1-MATERIAL-04 | DATA | Warrior and forest materials | Warrior metadata has AlphaMode 8, ZMode 4, AlphaRef 128, Reflections 0, Shadows 0, AlphaSort 0. Forest uses SimpleShader / BaseSampler -> forest_europe.dds, AlphaMode 7, ZMode 4, AlphaRef 128 and SkinBoneCount 0. Numeric state IDs are recorded, not translated into guessed API enums. |
| S1-MATERIAL-05 | DATA | Manifest DDS headers | The six color textures uploaded by the spike are ordinary BC3/DXT5 DDS resources with full mip chains; no C1 tiled UI reconstruction is involved. Warrior DIFF is 128×128/8 mips; forest 256×256/9; grass/plains 1024×1024/11; both mountain textures 512×512/10. |
| S1-MATERIAL-06 | CORPUS | S1-CONVENTION, common texture and output state | Upload native BC3 UNORM, all supplied mips, sample explicit level zero with bilinear repeat. Treat RGB as normalized values without sRGB conversion. Use RGBA8 UNORM output, one sample per pixel, depth testing/writes, no blending except the explicit terrain layer arithmetic. No HDR, tone mapping, exposure, SSAO, antialiasing or automatic postprocess. |
| S1-MATERIAL-07 | CORPUS | S1-CONVENTION, common lighting | Normalize interpolated world normal N. Light points toward normalized (−0.5,1,0.3). RGB output is albedo*(0.3+0.7*max(dot(N,L),0)); alpha is 1. No environment/specular/team-color input affects this stand-in. Unit and forest are double-sided; flip N on a back face before lighting. |
| S1-MATERIAL-08 | CORPUS | S1-CONVENTION, forest alpha | Forest fragments with sampled alpha below 128/255 are discarded; equality survives. Unit is opaque. Ground is opaque. Ground culls back faces according to the +Y triangle convention; unit/forest cull none. All surviving fragments write depth, with no alpha-to-coverage. |
| S1-MATERIAL-09 | CORPUS | S1-CONVENTION, dependency accounting | Hash all scene=true inputs at process startup. Audit-only SREF/environment/blend/cache inputs are required for their offline vectors and source audit, but are not uploaded or read during the timed renderer startup. No fallback texture, missing asset substitution or package-priority search is permitted. |
| S1-MATERIAL-10 | UNKNOWN | MEASURE-MATERIAL-NATIVE | Native state enum meanings, SREF channels, skin palette packing, shader arithmetic, texture view/sampler formats and output transfer function remain unresolved. Capture shader resources/states and controlled inputs in a future authorized run. The common shader replaces those unknowns only for the stack experiment. |

Resolve FXSXML names case-insensitively against the explicitly selected FPK
member basenames. Never follow embedded developer-machine authoring paths.
The manifest intentionally selects the base UnitsTextures package: an
Expansion2 irradiance texture with the same basename has different contents.
This is a benchmark choice, not a native precedence finding.

Texture v=0 addresses the first DDS row, and u=0 the first column. Coordinate
conversion between shader APIs must preserve that convention; no import-time
vertical image or UV flip is permitted. Hardware BC3 decode/filter precision
is subject to the established API tolerance; the CPU vector oracle is not a
bit-exact prediction of owner-GPU output. Screenshots assess content, camera,
pose and gross material consistency, not a native 1:1 pixel target.

For CPU lighting vectors, albedo is the explicit normalized RGB stimulus,
normal normalization and lighting use real arithmetic, and expected RGB has
absolute tolerance 0.00001. Quantizing the output to UNORM8 is a separate GPU
operation. For terrain, obtain albedo and layer weight from S1-TERRAIN first.

Only one unit and one idle clip are part of the small scene. FXSXML's other
animations, trigger graphs, effects, sound and attack state machines are not
instantiated. Their absence must not be described as engine-provided animation
blending or gameplay logic in the assessment.
