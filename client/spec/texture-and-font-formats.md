# C1: textures, fonts, atlases and cursors

ANALYST, 14a; installed-data measurements on 2026-10-10. No engine, launcher,
renderer or executable analysis. Paths use the roots from `asset-manifest.json`.
`texture-font-test-vectors.json` contains source SHA256 values, full parsed
headers, distributions, metric samples, XML schema summaries, cached database
schemas/rows, cursor frame metadata and logical font-page digests. The stdlib
measurement functions and synthetic checks are in `../tools/asset_formats.py`
and `../tools/test_asset_formats.py`.

## DDS storage

**MEASURED:** 12,372 DDS files/FPK entries were inspected: 2,368 loose files and
10,004 packed entries. There are 45 distinct measured header profiles when
pixel flags, masks, bit count, tile tag and header-size variant are retained.
There are no observed DX10 extension headers. Every one parsed with the
measured header exceptions below; this is header coverage, not decoded-image
or rendering coverage.

The narrow UI-location subset is 3,603 entries in the three UI FPKs plus 378
loose files under UI/skin paths (including 22 mod files). It includes auxiliary art and inactive
font source scales; it is **not** the M1/M2 minimum. Mod atlas candidates are
resolved separately by the closure and database rows.

| Format/header interpretation | UI-location subset count |
|---|---:|
| BGRA8, masks 0x00ff0000 / 0x0000ff00 / 0x000000ff / 0xff000000 | 1896 |
| L16, pixel flags 0x20000, bits 16, red/luminance mask 0xffff | 989 |
| L8, pixel flags 0x20000, bits 8, red/luminance mask 0xff | 549 |
| DXT1 | 242 |
| DXT5 | 170 |
| A8, pixel flags 2, bits 8, alpha mask 0xff | 120 |
| Numeric FourCC 114, custom FIC tag | 11 |
| Numeric FourCC 36 | 2 |
| DXT3 | 2 |

The subset's raw mip-count distribution is 0:2043, 1:1662, 2:10, 3:1, 4:12,
5:13, 6:57, 7:86, 8:60, 9:35, 10:2. Stored width reaches 2512 and height 2048;
these are maxima across different files, not a claim that one image is
2512×2048. Exact dimensions/counts for every profile are in the JSON.

All standard numeric header fields are little-endian. Offsets include the
four-byte `DDS ` signature.

| Offset | Field |
|---:|---|
| 4 | header size, usually 124 |
| 8 | flags |
| 12, 16 | height, width |
| 20, 24, 28 | pitch/linear-size, depth, raw mip count |
| 76 | pixel-format size = 32 |
| 80, 84, 88 | pixel flags, FourCC/numeric format, bit count |
| 92, 96, 100, 104 | channel masks |
| 108, 112 | caps, caps2 |
| 116..120 | custom tile/FIC identifier in some files |
| 128 | start of ordinary payload in this corpus |

**Measured exception:** 28 DDS entries in Expansion1 building textures store
24 at offset 4, while their pixel-format structure and payload still begin at
76 and 128. A 1024×512 DXT1 example has total size 262272 = 128 + 262144 and
raw mip count 1. The vectors retain `nonstandard_header_size`, not a silently
normalized header. These are outside the UI subset.

Raw mip count 0 must not make a loader discard the base image: these files
contain pixel payloads. **DERIVED conventional DDS interpretation:** a zero
count supplies one base level; DXT1 uses 8-byte blocks, DXT3/5 16-byte blocks
over ceil(width/4)×ceil(height/4). Flag/mask fields irrelevant to FourCC formats
are sometimes populated; retain the FourCC as the format discriminator.
The probe does not claim to verify every mip payload or color interpretation.

Numeric FourCC 36 is seen in two loose logos; 120×37 has 35520 payload bytes,
exactly eight bytes per texel. The conventional format name would be
A16B16G16R16 (**DERIVED**, channel interpretation not rendered here).
Numeric 114 with a `FIC80` marker has companion `.fic` entries: the base UI
FPK has eleven such pairs. Treat FIC color reconstruction as **UNKNOWN**;
do not interpret those samples as ordinary displayable float images solely
because 114 is a conventional D3D format number. No numeric-FourCC/FIC DDS
was found among the current static-plus-atlas M1/M2 candidates. This does
not establish their absence from every runtime path.

## Tiled DDS pages: measured layout, derived reconstruction

Many UI images and all measured original Tw Cen MT font pages use two files:
`name.dds` is a packed atlas of unique square tiles; `name-index.dds` is an
L8 or L16 index grid. The marker at byte 116 is `BC` followed by three ASCII
hexadecimal digits giving tile edge N. This marker is **not** a DXT/BC GPU
FourCC. Observed N values include 1, 2, 4, 8, 16, 32, 64, 128, 256 and 512.

**DERIVED from the existing font measurement code, now checked on original
and installed enlarged pages:** for an index cell value t, atlas tile column
is `t mod (atlas_width/N)` and row is `floor(t/(atlas_width/N))`. The logical
image dimensions are `index_width*N` and `index_height*N`. Logical rows are
assembled in row-major order; index words are little-endian. Index 0 is
treated as transparent by this measurement reconstruction. Original-client
sampling, edge filtering and sentinel behavior still need the shader contract.

The pair checker verifies dimensions, available bytes and every index bound;
its synthetic fixture checks tile placement against an independently written
expected byte sequence. It emits only a SHA256 of reconstructed A or BGRA
bytes, never an image. The vectors include both 8-bit and 16-bit index cases.

| TwCenMT14 source | Stored atlas | Index | N | Logical page |
|---|---:|---:|---:|---:|
| `Resource/DX9/UITextures.fpk` | 328×120 A8 | 64×64 L16 | 8 | 512×512 |
| `Assets/DLC/UI_4K/Fonts` | 288×280 A8 | 128×128 L16 | 8 | 1024×1024 |
| `Assets/DLC/UI_4K/x3` | 368×368 A8 | 192×192 L16 | 8 | 1536×1536 |

Original atlas SHA256:
`5d1cb4cad38d311c0a74a6ff1d030177a6f6ae6de0683c648725565765ab44c9`;
original index SHA256:
`cb2e87ab3a4c6ce3d31e437496a5d5301b1187de2e5270ea438a53263e372e11`.
The logical original-page digest is
`3ce97713345461098667bc7021b7fdf53b28b878125167a799b77de176b02704`.
The installed enlarged atlas/index digests and all parsed fields are in the JSON.

A plain replacement DDS must not acquire an old packed index file just because
the basename exists. The closure follows a pair only when the selected atlas
has the measured tile marker. Conversely, the VP `Blank.dds` candidate has a
tile marker and no resolvable `Blank-index.dds`: its implicit-blank semantics
are UNKNOWN, not silently repaired.

## Glyph metrics and styles

`Assets/UI/Fonts` contains **seven `.ggxml` files and no DDS/TTF/OTF**: six
TwCenMT sizes 14/16/18/20/22/24, plus FontIcons. Across game/DLC/MODS there
are **12 `.ggxml` files**, and no TTF/OTF was found anywhere in the inventory.
The font-building tool's Windows TTF is an external build-time input, not a
font asset found in this installation census; it was not read by C1.

Measured XML root: `glyphgen`. `textures` declares logical `width`, `height`;
each `texture` has `name`, `src`, `allowcolor`, `alloweffects`, `inuse`.
TwCenMT pages declare 512×512 even with the enlarged installed source pages.
Each size has five texture layers and six named styles. A `style` contains
`layers` and `layer tex` references, allowing base, shadow, stroke and soft
effects to select existing texture pages. No glyph is rasterized here.

`glyphs` fields are `fudgeadv`, `ascadj`, `spacing`, `count`, `height`, `ascent`,
`descent`. `glyph` numeric fields are `ch`, `u`, `v`, `width`, `height`, `a`,
`b`, `c`, `originx`, `originy`. Six text fonts contain 195 actual records each.
For TwCenMT14, code 65 has u=411, v=33, width=9, height=10, a=0, b=8, c=0,
originx=0, originy=10. Global height/ascent/descent are 14/12/4, spacing=6,
ascadj=2. Rectangles are in declared logical page units; normalization by
512 is the existing font-tool convention (**DERIVED**, not new engine proof).
Exact glyph advance, baseline, kerning, color/effect composition and fallback
semantics remain C2 responsibilities.

**Do not assume `glyphs count` equals the number of elements.** Expansion2
FontIcons and FontIcons_Expansion2 each declare 79 but contain 121 records.
The CommunityFontIconAtlas declares 79 but contains 76. This is a measured
data discrepancy; original engine treatment is UNKNOWN. Full parsing must
retain actual records and the declared number separately.

## Colors, icon atlas tables and UI styles

`Assets/UI/ColorAtlas.xml` is a color palette, **not a texture-sheet index**.
Measured root `ColorAtlas`: 17 `Color` elements with `Name` and `Color` fields;
15 `ColorSet` elements with `Name`, `Color0`, `Color1` (one also `Color2`).
Four-channel integer color values and named color sets feed UI XML/styles.
Expansion2 has an additional color palette. The separate database `Colors`
table uses component fields; `PlayerColors` refers to named database colors.
Color-space/blending equivalence has not been measured.

`StyleSheet` definitions in `Assets/UI/Styles.xml` and expansion style files
provide `Texture`, `TextureOffset`, state increments and nine-slice fields
such as `ULSize`, `ULTexStart`, `CSize`, `CTexStart`. The JSON inventories
element/attribute schemas; C0 owns the widget/style API catalog, C2 the
rendering semantics. The closure includes texture/font references in these
shared style definitions, which intentionally over-approximates one visible
frame's style use.

The read-only cached `Civ5DebugDatabase.db` has:

| Table | Rows | Binding fields |
|---|---:|---|
| `IconTextureAtlases` | 636 | `Atlas`, `IconSize`, `Filename`, `IconsPerRow`, `IconsPerColumn` |
| `IconFontTextures` | 4 | `IconFontTexture`, `IconFontTextureFile` |
| `IconFontMapping` | 224 | `IconName`, `IconMapping`, `IconFontTexture` |
| `Colors` | 244 | `ID`, `Type`, `Red`, `Green`, `Blue`, `Alpha` |
| `PlayerColors` | 150 | `ID`, `Type`, `PrimaryColor`, `SecondaryColor`, `TextColor` |

These are the cached installed-session rows, not a freshly executed mod SQL
database. The database path/hash/schema is part of the vectors and manifest.
`IconsPerRow` and `IconsPerColumn` are declared TEXT in this database, although
the measured row values represent integers. No database was modified.

Gameplay rows in `Units`, `Buildings`, `Technologies` and `Civilizations` bind
`PortraitIndex` to `IconAtlas`; civilizations also expose `AlphaIconAtlas`,
units `UnitFlagAtlas`. The `GameData/IconTextureAtlases/Row` XML schema binds
atlas name and requested cell size to the sheet filename and grid dimensions.
The JSON lists the installed XML source paths and actual row field names.
Mods can also update these tables via SQL; the cached database supplies the
post-update snapshot without C1 executing those scripts.

**MEASURED source-level rule in base `IconSupport.lua`:** look up the row by
atlas name and requested `IconSize`; for zero-based portrait index i, source
x=`(i mod IconsPerRow)*IconSize`, y=`floor(i/IconsPerRow)*IconSize`. Negative
or out-of-grid indices do not return a valid icon. This rule is described,
not copied as game code. EUI's same-named file delegates to its EUI helpers;
equivalence of all fallback/error behavior is not asserted.

Numeric atlas test: `TECH_ATLAS_1`, IconSize=256, Filename=`TechnologyAtlas.dds`,
grid 8×8. i=0 gives (0,0), i=9 gives (256,256), i=63 gives (1792,1792);
i=64 is outside that row's declared grid. The sheet may itself require the
tiled-DDS reconstruction above before applying these logical coordinates.

Text icon lookup uses `IconName` → `IconMapping`/`IconFontTexture` →
`IconFontTextureFile` → `.ggxml` and its textures. For example the cached
default mapping contains `ICON_GOLD` with IconMapping=3, and FontIcons has a
glyph with ch=3. The precise text parser and fallback policy remain C2 UNKNOWNs.
Gameplay data is consumed by gamecore, but the UI still needs these presentation
tables and localized strings; excluding *all* gameplay XML would lose icons.

## Cursors

All 42 installed `.ani` files parsed as RIFF/ACON with chunk lengths and
two-byte chunk alignment. Chunk identifiers include `anih`, `LIST`, `icon`,
`seq ` and `rate`; `LIST fram` contains icon payloads. `anih` is nine
little-endian 32-bit fields: `cbSizeof`, `cFrames`, `cSteps`, `cx`, `cy`,
`cBitCount`, `cPlanes`, `JifRate`, `flags`. The vectors record sequences,
rates when present, frame counts, embedded CUR directory dimensions/hotspots,
and DIB header fields. No cursor pixels are copied to git.

**Measured RIFF exception:** 38 files put the whole file length in the RIFF
size word, eight bytes larger than the conventional RIFF value. Four files
use the conventional file-length-minus-eight value. The probe records this
distinction and bounds chunk reads by the actual file. Frame counts include
1, 2, 6, 16 and 30; flags are 1 or 3. Animated sequences and hotspots must be
retained, not replaced with a static pointer. Conventional ANI rate units
are 1/60 second (**DERIVED**, timing not run here).

Example: Expansion2 `UI/Art/Cursors/Airlift.ani` is 4468 bytes; RIFF size 4460,
cFrames=1, cSteps=2, JifRate=10, flags=3. Its embedded cursor is type 2,
32×32, hotspot (4,3), image offset 22 and size 4264. SHA256:
`81127960f1bd6dbee8e5f047d15fc34d35206b48f0f973f1d34072e34118684b`.
`Cursors.CursorPath` provides installed asset references; the closure includes
cached cursor candidates as a conditional set, not an assertion that they
are all simultaneously visible.

## Existing launcher knowledge, without executing it

Provenance: read-only `launcher_source/civ5_uiscale.pyw`, repository
`fonts/fontpages.py`, `fonts/build_fonts.py` and `tools/re/fpk.py`, all SHA256
covered. The source is existing project knowledge, not a fresh C1 live test.

The launcher locates UI pixel-shader **DXBC data containers in the original
client's in-memory shader section**. Its constants describe 33 clip shaders,
11 variants × 3 feature levels. It rewrites clipping in layout units; smooth
mode supplies texture-filtering replacements. It also scales UI size,
projection and mouse coordinates. C1 imported/executed none of that code and
did not inspect an executable, process or shader bytecode.

Font handling uses `Assets/DLC/UI_4K/x2` or `x3` according to ceil(scale),
copied by the launcher into the skin's `Fonts` directory. Only `Fonts` is a
declared skin directory; x2/x3 are source stores. C1 performed no copies or
font generation. The installed ini reports scale=2 and smooth=1; current
font-page hashes match x2 for all 60 active DDS files and x3 for none, as
recorded in `launcher_font_snapshot`. Logical `.ggxml` rectangles remain
unchanged under larger pages.

Standalone installed `Resource/TerrainPiecesLibrary.fxsb` was inventoried
and hashed; its name/header do not establish a UI shader source. **UNKNOWN
for C2:** shader extraction/identity, vertex shader inputs, constant buffers,
samplers, blending, sRGB/premultiplication, clipping and smoothing equivalence.
No executable peek was made to resolve them. Cursor timing, font fallback,
VFS precedence and visual 1:1 acceptance were NOT RUN.
