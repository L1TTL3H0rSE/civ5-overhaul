# C6-ART — computational family

ANALYST C6a. Texture choices supported by the pinned DATA and bounded native areas. Candidate resolution is distinct from live VFS winner selection; an empty candidate set is not a native fallback decision.

Sources and area identities: `../c6a-provenance.md`, `../sv-source-profile.json`.
UNKNOWN proposals: `../c6a-unresolved.md`. Vectors are explicit stimuli and
expected bounded observations, not recorded native outcomes. File hashes in
vector expectations are DATA identities even when a neighboring rule is BINARY.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-ART-01 | DATA | sv-assets.json database ArtDefine_StrategicView; Civ5DebugDatabase.db | The pinned modded ArtDefine_StrategicView rows use StrategicViewType, TileType and Asset. Counts are Terrain 7, Feature 26, Resource 43, Improvement 34, Unit 164. There are no Route/City/Border/Fog TileType rows. Empty category matches do not justify inventing such tables or textures. |
| C6-ART-02 | BINARY | UI-C6-ART-TABLE; DATA sv-assets.json bindings | The examined native strategic table loader selects StrategicViewType and Asset filtered by TileType for Terrain/Feature/Resource/Improvement; type tags form category dictionaries. Join the pinned Terrains/Features/Resources/Improvements.ArtDefineTag to StrategicViewType within the same category for candidate lookup. Do not match by display name, ID equality across tables or basename suffix. |
| C6-ART-03 | DATA | sv-assets.json Terrains and ArtDefine_StrategicView | The seven normal terrain candidates are SV_TerrainHexGrasslands, Plains, Desert, Tundra, Snow, Coast and Ocean, each with .dds. TERRAIN_HILL and TERRAIN_MOUNTAIN have no Terrain row in this profile. Relief is separate; no fabricated terrain texture fallback is established. |
| C6-ART-04 | BINARY | UI-C6-RELIEF; CORPUS CvDllPlot.cpp GetPlotType; DATA Terrains | For the hill relief branch, snow selects SV_Hills_on_snow.dds, tundra SV_Hills_on_tundra.dds, all other normal terrains SV_Hills.dds. Mountain relief selects SV_Mountains_on_snow.dds only on snow, otherwise SV_Mountains.dds (including tundra). This is texture choice when relief is eligible, not proof of visibility under a natural wonder or feature suppression. |
| C6-ART-05 | BINARY | UI-C6-ART-STARTUP | The examined strategic startup requests SV_Rivers.dds, SV_SelectedHex.dds, SV_Culture.dds, the five relief textures in rule 04, SV_RiverWidget.dds, SV_Ancient_Africa_Large_City.dds and SV_Yellow_GLOW.dds. Native city-base drawing uses that fixed loaded city texture in the examined branch. Names do not establish era/culture substitution or GPU blending. |
| C6-ART-06 | BINARY | UI-C6-MOVEMENT-TEXTURES | The movement texture list is ordered: SV_MovementNodeOneTurn.dds, SV_MovementNodeTwoTurns.dds, SV_MovementNodeThreeTurns.dds, SV_MovementNodeInaccessible.dds, SV_MovementNodeEmbark.dds, SV_MovementNodeAttack.dds, SV_swappingNode.dds, SV_MovementNodeAttack_GLOW.dds, SV_MovementNodeEmbark_GLOW.dds, SV_swappingGLOW.dds. This establishes resources and order only; core path turn values are not an automatic array index. |
| C6-ART-07 | BINARY | UI-C6-TEXTURE-MIPS | Given a decoded DDS with N>=1 mips, HD=true keeps all levels; HD=false and N>1 skips exactly original level 0, halves base dimensions with floor and minimum 1, and retains N-1 levels. A one-mip texture is kept in either mode. No alternate filename is selected. Allocation/upload failure is not a successful visible texture or a guessed fallback. |
| C6-ART-08 | DATA | sv-assets.json files/requests/containers; C1 texture-and-font-formats.md; C2-TEXTURE | Use the exact candidate identities, DDS dimensions/formats/mips and owning FPK hashes. This envelope has DXT1, DXT5 and BGRA8 only. Existing decoder/FPK contracts apply; no art payload, dynamic texture handle, shader or guessed decoded-pixel hash is distributed. |
| C6-ART-09 | CORPUS | CvDllUnitInfo.cpp:99-111; DATA Units.UnitArtInfo/CulturalVariation/EraVariation; C4-STATE-09 | The core unit info exposes UnitArtInfo and culture/era variation flags. Unit strategic art and UnitFlagAtlas/UnitFlagIconOffset are separate inputs. Reuse C4 flag/portrait providers where EUI asks for them; exact native unit tag override and stacked icon choice are not supplied by this data-only join. |
| C6-ART-10 | UNKNOWN | MEASURE-C6-ASSETS | Confirm mount winners, unit art-tag overrides, feature/wonder variants, missing-type fallbacks, texture residency, generated minimap/route/border/fog resources and dynamic art. Fallback names observed in separate export helpers do not prove renderer fallback behavior. |


## C6c addendum — assets joined to bounded primitives

C6-TERRAIN-01..08 and C6-PIPELINE-01..04 connect the existing Terrain DDS
join to its four-triangle hex, continuous map-space UV and opaque sampled
RGB. Feature/wonder/relief use ordinary quads and sampled RGBA; relief's
valid-wonder suppression is now conditional rule C6-TERRAIN-07. River atlas
UV is known for a supplied cell; edge selection is still UNKNOWN. These
are BINARY UI-C6C-MESH/TERRAIN-LOADER/MAPSHADER/SPRITES/RIVER observations,
not conclusions drawn from DDS dimensions alone.

DATA: the copied StrategicViewTextures container and all 201 entries were
rechecked against the inherited candidates; identities are in
../c6c-source-profile.json. No new texture bytes are distributed. Preserve
C6b's own-profile Type/ArtDefineTag qualification: its 380-row CL3 DATA and
the 274-row cached C6a DATA are distinct. Native mount winners and loaded
wonder-list/variant/fallback state remain C6-ART-10 / A6-C6C-BASE/LAYERS.
Route and procedural border/occlusion observations do not create new DDS
ArtDefine rows. SV_RiverWidget belongs to the inspected MapEditor UI path,
not a demonstrated fog texture.

## C6e addendum

[C6-UNITS](C6-UNITS.md) separates exact Unit strategic-row lookup
from culture/era/embark art selection. Two database profiles and exact
double-underscore tags are recorded in
[c6e-data-observations.json](../c6e-data-observations.json). A selected
Units/UnitInfos model row is not a strategic DDS selection algorithm.
[C6-CITIES](C6-CITIES.md) qualifies the fixed native base-city texture;
EUI capital/population controls remain separate WorldAnchor UI.
