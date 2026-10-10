# C2-TEXTURE — UI texture consumption

Container decoding and DDS/font data facts remain in C1's
`fpk-container.md` and `texture-and-font-formats.md`. This contract describes
the visible menu's consumption of those named assets.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TEXTURE-01 | CORPUS | `game-ui:FrontEnd/FrontEnd.xml:5`; `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:4,17-22,29-35` | Preserve the exact requested names, including the original spelling `CivilzationVAtlas.dds`, the menu logo/frames and button/separator textures. Asset identifiers are not asset bytes. Resolve them through the qualified candidate set in the M1 manifest, subject to the LOAD selection gate. |
| C2-TEXTURE-02 | BINARY | UI-TEXTURE-IMAGE | TextureOffset is a source origin in logical texture pixels. UV origin is TextureOffset divided by the texture's logical dimensions; UV extent is source extent divided by those dimensions. Do not reinterpret offsets as normalized UVs or multiply them by launcher scale. No additional half-texel adjustment was found in this image UV construction; final raster convention remains UNKNOWN. |
| C2-TEXTURE-03 | BINARY | UI-TEXTURE-STRETCH | Omitted StretchMode uses a source crop equal to control size and a destination equal to control size. Explicit None limits both source and destination per axis to min(control extent, texture extent). Fill uses the full texture and full control. Uniform uses the full texture and scales uniformly by the smaller control/texture ratio. UniformToFill fills the control and crops source extent according to the larger ratio, retaining TextureOffset as the crop origin. |
| C2-TEXTURE-04 | BINARY | UI-TEXTURE-NINESLICE | Grid's nine regions have independent source Size/TexStart. With zero HKerning/VKerning, retain corner extents, stretch edge centers between the adjacent corners, and stretch the center to the remaining rectangle. StateOffsetIncrement shifts source origins by the state index; it does not enlarge destination borders. Undersized/negative center extents remain outside the resolved menu case. |
| C2-TEXTURE-05 | DATA | `game-dlc:Expansion/UI/Styles_Expansion1.xml:80-89`, Grid9Detail162; `game-ui:Styles.xml:180-190`, Grid9FrameTurnsButton | Grid9Detail162 has 80×80 corners, 1×80 horizontal-edge source strips, 80×1 vertical-edge strips and a 1×1 center; center TexStart=(80,80). At 484×504 its center destination is `[80,80,324,344]`. Grid9FrameTurnsButton has 4-pixel corners and a 19×19 source center starting (4,4); at 320×45 its center is `[4,4,312,37]`. Preserve even overlapping source border coordinates exactly as declared. |
| C2-TEXTURE-06 | CORPUS | `repo:uiscale/civ5_uismooth.py:1-17,86-135`; `game-ui:FrontEnd/FrontEnd.xml:5` | AtlasLogo explicitly requests Linear and UniformToFill. Smooth=1 uses the launcher's tile-aware sampling for its supported UI shader paths, described completely for the lookup in C2-SCALE-07. A tiled DDS requires its matching index DDS; a regular DDS does not acquire an index merely because another asset has one. |
| C2-TEXTURE-07 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:21,38`; `game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:18,23` | Show/hide handlers request SetTexture and UnloadTexture on the existing controls. Preserve their geometry and control identity across those requests; resource lifetime/caching must not require reconstructing the Lua control tree. |
| C2-TEXTURE-08 | UNKNOWN | MEASURE-TEXTURE | Exact package-versus-loose-versus-skin precedence, missing-resource fallback pixels, default sampler filter, final UV/pixel-center rounding, atlas edge bleed, blend convention and undersized nine-slice behavior require later observation. Log the resolved backing path/hash and logical texture extent for every visible menu texture; capture a cropped atlas, an enlarged grid and transparent edges at scale 2/smooth=1, then compare nearest/linear candidates against the same reference. |

Rule 05's destination sizes are calculations from data plus rule 04, not
captured dimensions. Neither C1's package catalog nor a higher declared package
priority proves the winner of a texture-name collision. In particular,
Grid9Detail162's Expansion1 source must not be lost by considering only
Expansion2's stylesheet declarations.
