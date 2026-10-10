# C1 M1/M2 asset closure

**PARTIAL: static dependency candidates, not proof of a complete minimum or pixel identity.**

DERIVED static graph, measured file sizes/hashes; priority interpretation is not a measured engine lookup contract

M1 starts at FrontEnd and MainMenu. M2 starts at InGame plus enabled InGameUIAddin entry points. Shared styles/colors and cached cursor candidates are included. XML contexts marked Hidden are listed but not traversed; Lua literal loads are conservative candidates. Textures, companion XML/Lua, includes, font metrics/layers and tile-index pairs are followed.

M2 has a separate candidate extension containing all cached IconTextureAtlases rows and icon fonts. Those bytes are not a required-at-once minimum. Main-menu base/DLC context candidates are scanned with mods excluded by the M1 asset view.

| Milestone | Static files | Static bytes | With dynamic atlas candidates | Candidate bytes | Complete minimum |
|---|---:|---:|---:|---:|---|
| M2 | 1015 | 46824554 | 2075 | 253448846 | UNKNOWN |
| M1 | 237 | 13915247 | 237 | 13915247 | UNKNOWN |

Bytes are unique source payload bytes, including each unresolved equal-priority candidate; packed entries use entry sizes, not whole FPK sizes. They exclude texture expansion on GPU and unknown shaders. Files and per-edge provenance are in the JSON.

Load priority is DERIVED from Civ5Pkg numbers: base 0, expansions 100/200, EUI/VPUI 250 and UI_4K 251; imported mod candidates use analysis-only 300. This is not an executable-derived VFS implementation. Equal-rank candidates are retained, never silently chosen.

M2: 1517 resolved edges; 3 unresolved references; 2 equal-priority names; 84 hidden context edges; 1 parse failures.

M1: 224 resolved edges; 0 unresolved references; 1 equal-priority names; 15 hidden context edges; 0 parse failures.

UNKNOWN / follow-up:

- C2: virtual filesystem lookup/order and equal-priority ties, loose versus packed collisions
- C2: UI shader identity/bytecode/input/sampler/blending contracts; no exe analyzed
- Runtime-selected Lua textures, atlas indices, conditionally visible contexts and mod loading order; lua_asset_call_sites inventories calls, not evaluated arguments
- Exact minimum for a rendered frame, GPU/decompressed/resident bytes, font fallback/localization
- Visual 1:1 acceptance NOT RUN; no renderer or engine execution
