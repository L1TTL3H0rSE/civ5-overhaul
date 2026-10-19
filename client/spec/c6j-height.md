# C6j — composed terrain height and world-basis continuation

**PARTIAL — ANALYST under mandate 14a; implementers receive `client/spec` only.** Static
continuation of MEASURE-C6H-HEIGHT (C6-WORLD-09) and MEASURE-C6H-BASIS (C6-WORLD-10).
No game, engine, client or native code was run. Hashed inputs, stage table, the seven
owner tuples and the rule manifest are in [c6j-height.json](c6j-height.json); vectors are in
[contract-vectors/c6j-worldz.json](contract-vectors/c6j-worldz.json) (suite `c6j`).

Result in one paragraph: the composed height raster is built at load by a fully static,
unprotected **accumulate → normalize → store → read** chain over pieces from the compiled
piece library, and every arithmetic step of that chain is now exact (binary32 / x87
sequences below). The **choice of pieces, their placement, rotation and order** is made by
the first stage of the height-blend dispatcher, which is entered through a protected stub.
Analysis stopped there. Consequently **no named plot has a derived Z (0/7)**; decision 130's
sentinel stays in force. One owner-present Lua sweep is enough to replace it at every plot
centre (see "Measurement that closes C6-WORLD-09").

## Identities

| Input | SHA-256 |
|---|---|
| `CivilizationV_DX11.exe` | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| T128 save `AutoSave_Post_0128 BC-0800.Civ5Save` | `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff` |
| `Resource/Common/TerrainPiecesLibrary.fxsb` (the only compiled library installed; no mod ships one) | `86faac1e80634b0031a9df98889682fbc17ddc72341fc68fbf5b33e7ce4c1c7a` |
| `SysWOW64/d3dx9_42.dll` (imported matrix library; boundary only, not analysed) | `f8b9cfab7fffbc8f98e41aa439d72921dc180634a1febca2a9d41a0df35d3472` |

## Height pipeline (terrain initialization `0x709b50`, called from `0x60abb0`)

| Stage | Status | Evidence (address + control flow in words) |
|---|---|---|
| H1 seed | SETTLED (DATA+BINARY) | `0x60abb0` obtains the game context, calls slot 7 (`+0x1c`, `GetPreGame`) in `0x4455d0`, then slot 70 (`+0x118`, `mapRandomSeed`) and passes the result as the third argument of `0x709b50`, whose first call is CRT `srand` (`0x709b6c`, MSVCR90). The owner save stores **mapRandomSeed = 386486090 (0x17094F4A)** at byte 8387, inside the pregame archive (anchored by the 103-byte EuroGiant script name, maxTurns 750, 20 minors, 64 minor slots). MSVCR90 `srand` seeds only the calling thread. |
| H2 library winner | SETTLED (BINARY) | `0x709b50` → `0x6a00a0` with "use compiled" = 1 → `0x404170`: open `Resource\Common\TerrainPiecesLibrary.fxsb`; if open fails or its first u32 ≠ 20 the loose descriptors under `assets\terrain\pieces` are built instead (`0x6a9b40`); else the compiled reader `0x5fca30` loads lookup, byte pool, word pool and 1388-byte piece records. Installed header is 20 → **compiled library wins**. |
| H3 library decode | SETTLED (BINARY, DATA-checked) | Piece record: row bases u32 at +0x3d4 height, +0x3d8 material, +0x3dc blend weight, +0x3e0 dominance; class u16 +0x3e4, category u16 +0x3e6, art continent u16 +0x3e8, name at +0x3ea. Row *r* of a channel starts at `lookup[base+r]` (word pool ×2 for height, byte pool for the 8-bit channels); rows are run-length pairs (count, value) — u16 pairs in `0x757810`, u8 pairs in `0x7940a0` — each run writing `min(count, remaining)` samples until the row width is reached; width 128 when the record flag bit 0 is set, else 512 (installed: 148 records at 128, 151 at 512 — the 512×512 sources; the remaining flag bits in the file are fill, bit 2 is tested at load). Compiled row *r* equals source DDS row 127−*r*: 283/299 height channels equal the loose `_H.dds` red channel exactly; 16 wonder pieces (Potosi, Mesa, Sri Pada, Gibraltar ×4 continents) differ, and the compiled values are the ones loaded. Weight/dominance/material channels are compiled transformations of the loose BLEND/T1 images, not byte copies. |
| H4 plot classes | LOCATED | `0x489cc0` dispatches row jobs (`0x445b50`, `0x451080`, `0x680610`) over the core plot bitfield; `0x5a8640` builds a 0/1/2 class grid from the same bits. The mapping from core terrain/feature to those bits is not qualified here. |
| H5 coast polylines | LOCATED | `0x59bbc0` → `0x491050` on the initialization thread; CRT `rand` is called below it (`0x5674c0`) — the first `rand` reachable by direct calls after `srand` in `0x709b50` (indirect/job calls not covered). Not reproduced. |
| H6 placement / selection / rotation / order | **BOUNDARY (protected)** | The height-blend dispatcher `0x6ba6f0` first calls `0x574c00`, a protected stub of the form *push ecx; call computed-target provider; jump to returned address* (one of 39 such thiscall stubs in the image). Analysis stopped at the stub; its target was not computed or followed. Every later stage reads a placement table (cube position, rotation slot, pattern index → piece record); the only unprotected users of the pattern records are the library builder and the blend consumers, so no unprotected writer of that table was found. |
| H7 tile class masks | LOCATED | `0x425060` splits the raster into 64×64-sample tiles and runs, per tile, clear `0x512b20`, mask rasterization `0x6414d0`, accumulation `0x463b10`, store `0x70b490` (job `0x608270`). Clear sets S=0, W=f32(1e-6) (0x358637BD), class 4, material 3, dominance 0; `0x6414d0` overwrites classes from coast polylines and the class grid and finally maps remaining class 4 to 2. |
| H8 accumulation | SETTLED (BINARY) | `0x463b10`, SSE binary32, for each placed piece in tile order and each covered sample whose class byte equals the piece class: if piece dominance > stored dominance (unsigned, strict) store dominance and material; `t = f32(f32(f32(H)·K1) − c)`, `w' = f32(f32(w)·f32(1/255))`, `S = f32(f32(t·w') + S)`, `W = f32(W + w')`. K1 = f32 bits 0x37800080, c = f32 bits 0x3E70FCF1 (0.23533989…). |
| H9 normalize / store | SETTLED (BINARY) | `0x70b490`, x87 with the control word forced to truncate: `raw16 = trunc((S/W + c) · 65535.0) mod 65536`, S and W loaded as binary32, 65535.0 a double. The vectors assume the default 53-bit precision control and also record the 24-bit result (identical in every vector). An uncovered sample stores trunc(c·65535) = **15423**, not 0. |
| H10 raster storage and read | SETTLED (BINARY) | `0x5bce00`: 16×16-sample blocks; block entry (8 bytes) at `(y>>4)·blocksPerRow + (x>>4)`; a non-zero first u16 means a uniform block whose value is the u16 at +4; otherwise the u32 at +4 indexes 256-sample tables, value `table[(index·16 + (y&15))·16 + (x&15)]`. `0x6d8b60` then applies C6-WORLD-05. |
| H11 water parameter | FORMULA SETTLED; VALUE UNKNOWN | `0x709d72`–`0x709d8c`: height-object field +4 = `f32(f32(P·sz)·255)` with P the renderer field +0x277f4. No static writer of P and no consumer of field +4 was established. Water surface, seabed (the composed raster, e.g. Coast 21 pieces at 9766 → 7.6596) and the Z=12 hover plane remain three distinct quantities. |

Composite consequence (BINARY, supplied state): a sample covered only by flat Grass/Plains
texels (H=15300) stores raw 15300 and reads z = 12.000000954 for any weights; a Coast 21 texel
stores 9766 → 7.659608; mixed coverage is a weighted mean of decoded texels. None of these is
a named plot's height until H6 is known.

## The seven owner tuples

XY are C6h's analytical values (C6-WORLD-04, tolerance 0.003). `z` is **null** for all seven:
the boundary stage is H6. The raster indices are those the exe-native tail derives from the
analytical XY (rule C6-WORLDZ-13); they are model indices, not captured ones.

| Plot | Grid | World x | World y | z | w | Height index | Gameplay |
|---|---|---|---|---|---|---|---|
| Rome | 65,33 | −1120.0708 | −1440.9264 | UNKNOWN (H6) | 1 | 4319,2240 | plains, flat |
| east | 66,33 | −1056.0718 | −1440.9257 | UNKNOWN (H6) | 1 | 4383,2240 | plains, flat |
| northeast forest | 66,34 | −1088.0708 | −1385.5009 | UNKNOWN (H6) | 1 | 4351,2304 | grass, forest |
| northwest hill | 65,34 | −1152.0693 | −1385.5017 | UNKNOWN (H6) | 1 | 4287,2304 | grass, hill |
| west | 64,33 | −1184.0693 | −1440.9272 | UNKNOWN (H6) | 1 | 4255,2240 | grass, flat |
| southwest coast | 65,32 | −1152.0708 | −1496.3521 | UNKNOWN (H6) | 1 | 4287,2176 | coast |
| southeast coast | 66,32 | −1088.0718 | −1496.3514 | UNKNOWN (H6) | 1 | 4351,2176 | coast |

## Basis rows (C6-WORLD-10)

| Row | Status | Evidence |
|---|---|---|
| B1 mode, translation, cube origin, extents | SETTLED (BINARY) | `0x591200` calls `0x535bf0(GetGridWidth, GetGridHeight, IsWrapX ? 1 : 0)` (ICvMap1 slots `+0x28/+0x2c/+0x30`). Mode 0: translation (−1,−2,3), cube origin GridToHex(−2,−2), X extent 64·(W+4)−1; mode 1: (0.5,−2,1.5), origin (0,−2). Owner IsWrapX=false → mode 0. Confirms C6h's no-wrap translation from the exe's own construction; a third mode in `0x535bf0` is not reachable from this caller. |
| B2 exe-native tail | SETTLED (BINARY) | `0x6851c0`: after the matrix transform, `x' = f32(f32(t.x·sx) − ox)`, `y' = f32(f32(sy·t.y) − oy)`, `ix = trunc(f32(f32(ox + x')/sx))`, `iy = trunc(f32(f32(oy + y')/sy))`, `z = height(ix, iy)`, `w = 1.0`. |
| B3 matrix bits | BOUNDARY (external) | The cube→raster matrix is built with `D3DXMatrixScaling`, `D3DXMatrixRotationZ`, `D3DXMatrixMultiply`, an x87 `fcos`, and `D3DXMatrixInverse`; each call applies it with `D3DXVec4Transform` — all imported from d3dx9_42.dll (hash above). Their binary32 last bits are not determined by the game image; the 0.003 analytical tolerance stays. |
| B4 (0,0), (1,0), (0,1) native bits | UNKNOWN | depends on B3. |
| B5 negative-row / boundary native bits | UNKNOWN | integer floor-division path is C6h's; float bits depend on B3. |
| B6 strategic calibration pairs, load/toggle phase | UNKNOWN | not reached statically in this pass. |

Camera (C6-CAMERA3D-08): the final FOV and far getters remain C6h's protected stubs; both are
members of a five-stub float-getter family. Nothing new was established.

## Rules

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-WORLDZ-01 | DATA | T128 save pregame archive; CvPreGame writeArchive order | The owner save's mapRandomSeed is 386486090 (u32 at byte 8387), uniquely anchored by mapNoPlayers=1 before it and loadWBScenario=0, overrideScenarioHandicap=0, the EuroGiant script name, maxTurns 750, 20 minors and 64 minor slots after it. |
| C6-WORLDZ-02 | BINARY | UI-C6J-SEED; public interface order | Terrain initialization seeds the CRT generator of its own thread with GameContext slot 7 (GetPreGame) → PreGame slot 70 (mapRandomSeed); basis setup reads ICvMap1 slots 10/11/12 (GetGridWidth/GetGridHeight/IsWrapX). Worker threads are not seeded by this call. |
| C6-WORLDZ-03 | BINARY | UI-C6J-LIBRARY | With the compiled request set, the compiled library is used iff it opens and its first u32 is 20; otherwise the loose descriptors are built. The installed owner library has version 20. |
| C6-WORLDZ-04 | BINARY | UI-C6J-LIBRARY-DECODE | Decode channel rows from lookup-indexed run-length pairs (u16 for height, u8 for material/weight/dominance), each run writing min(count, remaining) samples; zero-count runs write nothing. Compiled row r corresponds to source image row (rows−1−r). |
| C6-WORLDZ-05 | DATA | installed compiled library | Framing: version 20, lookup 385024, byte pool 15050900, word pool 5294778, 299 records of 1388 bytes; 148 records use 128-sample rows and 151 use 512-sample rows. Decoded heights equal the vertically flipped loose height images for 283 of 299 pieces; the 16 listed wonder pieces differ and the compiled values govern. |
| C6-WORLDZ-06 | BINARY | UI-C6J-BLEND-ACCUMULATE | For each placed texel in order with matching class: strict-greater dominance replaces dominance and material; S and W accumulate with the binary32 sequence of stage H8, starting from S=0, W=f32(1e-6). Non-matching class leaves the sample unchanged. |
| C6-WORLDZ-07 | BINARY | UI-C6J-BLEND-STORE; C6-WORLD-05 | Stored raw16 = trunc((S/W + c)·65535.0) mod 65536 with S, W, c binary32 and 65535.0 double; z then follows C6-WORLD-05. An uncovered sample stores 15423. |
| C6-WORLDZ-08 | BINARY | UI-C6J-RASTER-READ | Read a raster sample from 16×16 blocks: uniform blocks return their stored value; table blocks return entry ((index·16 + y mod 16)·16 + x mod 16). |
| C6-WORLDZ-09 | UNKNOWN | MEASURE-C6J-HEIGHT; protected stage H6 | Piece choice, placement rectangle, rotation/flip and order per tile, and therefore every named plot's composed raw16/z, are not established. No vector may assign a piece value, 12, 15423, 0 or any constant to a loaded plot. |
| C6-WORLDZ-10 | BINARY | UI-C6J-WATER-PARAM | For a supplied renderer parameter P, the height object's field +4 becomes f32(f32(P·sz)·255). |
| C6-WORLDZ-11 | UNKNOWN | MEASURE-C6J-HEIGHT | The loaded value of P, the consumer of field +4 and the rendered water surface Z are not established; they are not the hover plane (12) nor a raster sample. |
| C6-WORLDZ-12 | BINARY | UI-C6J-BASIS-MODE; UI-C6H-BASIS | Basis mode is IsWrapX ? 1 : 0. Mode 0 uses translation (−1,−2,3), cube origin grid (−2,−2), X extent 64·(W+4)−1 and Y extent f32((64·(H+4)−1)·sy); mode 1 uses (0.5,−2,1.5) and origin (0,−2). Owner: mode 0. |
| C6-WORLDZ-13 | BINARY | UI-C6J-WORLD-TAIL | From a supplied transform output t, world XY and the height index follow the binary32 sequence of row B2, with w=1.0. |
| C6-WORLDZ-14 | UNKNOWN | MEASURE-C6J-BASIS | The binary32 last bits of the basis matrices and of each transform are produced by the imported d3dx9_42.dll and are not determined statically; keep the 0.003 analytical tolerance. |
| C6-WORLDZ-15 | BINARY | UI-C6J-Z-INVERSE; C6-WORLD-05 | The map raw16 → z = f32(f32(raw16·f32(1/255))·f32(0.2)) is strictly increasing and injective on 0…65535; a measured binary32 z identifies its raw16 exactly. |

Every resolved rule has at least three vectors; the 49 vectors use supplied states or hashed
owner inputs. UNKNOWN rules have no passing vectors.

## Measurement that closes C6-WORLD-09 (MEASURE-C6J-HEIGHT)

Owner-present, T128 loaded, no input before capture, map mode recorded:

1. Call `GridToWorld(x, y)` for **all 19,588 plots** (and `HexToWorld(ToHexFromGrid{x,y})` for
   the seven named plots), recording the four returned numbers per plot with full binary32
   precision. By C6-WORLDZ-15 each z identifies the stored raw16 at that plot's height index.
2. Repeat after a second load of the same save. Equal hashes establish that placement is
   repeatable for a fixed save; a difference means H6 depends on non-seeded state (for example
   worker-thread generators) and the measured table is then per-session evidence only.
3. Record the T128 save hash, exe hash, library hash, frame identity and timestamps.

The client may then answer `HexToWorld`/`GridToWorld` z from that table for exactly those
plot centres; any other XY (off-centre anchors, picking against terrain) still needs the full
raster and stays unresolved. Basis (C6-WORLD-10): the same sweep gives native binary32 x/y for
every plot; (0,0), (1,0), (0,1) and the negative-row/edge cases fall out of it, and three
non-collinear samples fix the affine transform's native bits for this machine's d3dx9_42.dll.

## A6 r5 measurement addendum

19 October 2026, **run 5c PARTIAL**, ANALYST 14a: [report](r5-a6-world-measurements.md),
[C5o / C6k handoff](r5-a6-handoff.md). Both approved RenderDoc routes crashed
with ref-all OFF; their dialogs were closed through OK and exit codes recorded.
The intervening unhooked load completed Back/REFUSE, two D1 dumps, one idle PNG,
the strategic-view round trip and normal exit without saving. Its idle state
was T129 / 775 BC, not T128. Dumps remain private and unanalysed beyond module
listing. No GPU captures, raster, seven-plot Z (0/7), loaded basis, camera,
projection or repeatability measurement resulted. All preceding rules and
classifications stay unchanged; decision 130 / UNRESOLVED-Z remains in force.
Neither 12, 15423 nor a decoded piece value substitutes for a named plot.
EnableTuner=0 and INIs are unchanged. This replaces only the prior run-5 addendum.
