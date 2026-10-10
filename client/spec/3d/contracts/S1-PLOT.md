# S1-PLOT — Civ5Map base plot records

This extends C2-GAME-menu-15–24 after their header/metadata parsing. It does not
load a game, initialize GameCore, interpret a save, or consume scenario units.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| S1-PLOT-01 | CORPUS | VP snapshot in public-sources.md; PlotMapData and GetPlotIndex | Base plot records are eight consecutive bytes in row order, x varying fastest, record index x+y*width. Their field order is terrain, resource, feature, flags, elevation, continent, natural wonder, resource amount. |
| S1-PLOT-02 | CORPUS | VP PlotMapData / CvWorldBuilderMapLoader plot conversion | Terrain/resource/feature/wonder IDs select names in their corresponding map-header tables. Resource, feature and natural-wonder byte 255 means absent. Elevation 0 is flat, 1 hills, 2 mountains. Preserve continent as its raw byte; it is not a TerrainDef material-row index. |
| S1-PLOT-03 | CORPUS | VP PlotFlags and loader river conversion | Flag masks 1,2,4 mean W_OF_RIVER, NW_OF_RIVER, NE_OF_RIVER. Masks 8,16,32 select south rather than north, northeast rather than southwest, northwest rather than southeast flow for those respective flags. Masks 64/128 mark major/minor starting positions. See the edge-name warning below. |
| S1-PLOT-04 | DATA | Mediterranean.Civ5Map header and base plot data | Version 7; 104×64 plots. The fixed crop is x=44…50, y=55…61 inclusive. Its 49 raw records in row order hash to `82dabfa65ef74c91f4d7d9be9db3d6c3d1e5e7fd14c6d3bbda99c2bcee3c8cc4`. |
| S1-PLOT-05 | DATA | Crop census | The crop contains only grass/plains, 22 flat plots, 16 hills, 11 mountains and 14 forest features. All 49 continent bytes are 2; all river-presence bits are zero. Local (3,3) is flat grass without a feature. This permits the river-free land baseline without inventing map data. |
| S1-PLOT-06 | DATA | Mediterranean, M_AncientLake and Earth_Duel file identities and vectors | The same base-record interpretation gives bounded records after version 7/11/12 metadata. Version 11/12's additional world-size string is consumed before plot data. Later scenario data is not part of the base plot array. |
| S1-PLOT-07 | CORPUS | S1-CONVENTION, checked data boundary | Validate the entire base array extent, not only the crop. Reject a missing table ID, invalid elevation, truncated metadata/plot array or out-of-bounds crop. Preserve unknown uninterpreted metadata and stop before scenario parsing; never scan for plausible plot bytes. |
| S1-PLOT-08 | UNKNOWN | MEASURE-MAP-ART | Native continent-to-art selection, plot neighbor seam rules, river curve geometry and scenario overlay precedence require further contracts. The spike explicitly selects Europe art and has no river geometry; it makes no claim that continent byte 2 means TerrainDef continent 4. |

## Locating the records

Read the version byte (low seven bits), width, height and existing header fields
according to C2. The seven length-delimited metadata payloads follow the fixed
header: terrain names, ordinary feature names, natural-wonder names, resource
names, mod data, map name and description. Names inside the first four are
NUL-separated UTF-8. For versions 11/12 consume the additional u32 length and
world-size string. The next width*height records are the base plot data.

For this profile limit width*height to 32768 and aggregate initial metadata to
1 MiB; use checked arithmetic before multiplication/allocation. A table is not
an array of global database IDs: resolve its text names. The terrain/elevation
combination controls the chosen piece family; mountains do not become a new
terrain-name table entry.

Retain raw flags as well as decoded river/flow fields. A flow bit without its
presence bit does not create a river. `W_OF_RIVER` means the source's **plot
relation to a river**, and must not casually be renamed “west edge.” The
contracted observable is the corresponding named loader property and flow
direction. Its world-space rendering is deliberately outside the river-free
scene. The vectors include real river flags from elsewhere in Mediterranean,
so all three presence/flow pairs are exercised without drawing them.

The crop digest serializes the eight original bytes of each selected record,
not resolved strings or a JSON dump. Its local coordinates are (x−44,y−55).
Do not reset odd/even row parity when converting this odd-origin crop to
geometry. Resource and natural-wonder absence do not imply those features are
unsupported by the file format; they are simply not rendered in this scene.
