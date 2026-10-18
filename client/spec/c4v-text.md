# C4v — text layout, font pages and the top-panel clock

ANALYST under mandate 14a (Claude Code, Opus 5.5), client track, area "text layout and fonts", 19 October 2026.
Contract and vectors only; nothing in `client/src` or `host/**` was changed. Rules: [C4-TEXT](contracts/C4-TEXT.md).
Numbers, hashes, aliases and 25 vectors: [c4v-text.json](c4v-text.json) (`contract_vectors.py --suite c4v`).
Open items: [c4v-open-questions.md](c4v-open-questions.md).

## Sources

- CivilizationV_DX11.exe sha256 `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`, read-only. Ghidra 11.0.3
  headless on a copy of C5p's fully analysed project (addresses match: same exe hash), 8 script batches. Sites are named by
  anchor strings in the JSON `aliases`; addresses and decompilation stay outside git.
- lua51_Win32.dll sha256 `f58ceffeb317e42b7691d823b0db4da63da0b988d2b381ccec9c3c18a58c0e35`, imported read-only into a
  separate private project for `os.date` only.
- DATA through `client/tools/asset_inventory.Corpus` (hash-recorded, unchanged-checked): six TwCenMT ggxml, 60 1x pages in
  `Resource/DX9/UITextures.fpk` (via `fpk_probe`), 60 x2 and 60 x3 pages; EUI TopPanel.xml/lua through `c5j_source`
  (hashes equal to the frozen M2 profile); the owner's EUI option DB read immutable. No asset bytes enter git.
- A5 `r6-load2-early-1.png` (1914×1051, scale 1) as the pixel check only.

## What the original does (summary)

1. **Loader.** `<name>.ggxml`; spacing, ascent, descent and texture width/height are required; ascadj defaults to 2.
   `fudgeadv`, `count`, `glyphs@height`, `originx`, `alloweffects`, `inuse` are never read (C4-TEXT-01).
2. **Glyph.** Float advance a+b+c; padded quad/UV exactly as C2-TEXT-03; the space glyph alone loses its padding
   (C4-TEXT-02). No kerning: the `.kern` string is unreferenced and no `.kern` file exists (C4-TEXT-04).
3. **Line step.** `trunc((ascent+descent)×1.2f)` with the x87 rounding field forced to chop. The client's double formula
   gives the same integers for every base 0..199 (C4-TEXT-03).
4. **Styles.** ≤3 layer pages per style, same quad for every layer; shadow/stroke are baked into the pages (C4-TEXT-05).
5. **Pages per scale.** Tier = ceil(scale). At scale 1 the owner's `UI_4K/Fonts` is empty, so the 1x pages are the
   packed `UITextures.fpk` ones; P2 uses x2. Metrics are tier-independent (C4-TEXT-07).
6. **Repertoire.** ASCII + Latin-1 only; Cyrillic draws as spaces. TwCenMT16 digits are proportional (C4-TEXT-06).
7. **Top panel at 1x FHD.** The C4q rules reproduce A5's text positions to the pixel (C4-TEXT-11); the right cluster
   moves with the clock's width (C4-TEXT-12).
8. **Clock.** EUI option Clock=1, no ClockMode → `%H:%M`, set every update tick through Lua `os.date`, which is
   `_localtime64` + C-locale `strftime` (C4-TEXT-14..17). A5's 23:46/23:54 at 20:46/20:54 UTC confirm local time (UTC+3).

## Handoff to the implementer (H08), per settled row

- **C4-TEXT-01/02/04/05.** Already matched by `assets.cpp` Font and `ui.cpp` measure/draw. Keep: missing code point → space
  glyph; spaces skipped at draw. One divergence: `ui.cpp` skips every zero-size glyph, whereas the original keeps a padded
  12×12 quad for U+00A0 (row 09 decides whether it is visible). Do not add kerning, `fudgeadv` or `originx` handling.
- **C4-TEXT-03.** No change: `int((ascent+descent)*1.2)` in double is exact for all real bases. Vector `c4v.font.*`.
- **C4-TEXT-06.** Inputs: the six ggxml hashes in `fonts`. A localized Russian string is not a font defect here; the
  game itself renders spaces with these fonts.
- **C4-TEXT-07.** For any FHD (scale-1) comparison against A5, mount the 1x pages from `UITextures.fpk` (hashes in
  `pages.entries`, tier `1x UITextures.fpk`) instead of the C7d x2 remap. P2 keeps x2. Never rescale a page or a frame.
- **C4-TEXT-08.** The label extent is the composition of existing rules; vector `c4v.label.date` (800 BC → 48×12).
- **C4-TEXT-10/11/12.** Compute the top-panel rects with C4-QSTACK-03..05 from measured children; at 1914×1051 with clock
  `23:54` expect `c4v.top.info` / `c4v.top.diplo`. Before comparing the right cluster to a native frame, compare the two
  clock widths (`c4v.clock.widths`); with different widths every child from CurrentDate leftwards is offset by the
  difference and that is correct behavior, not a layout bug.
- **C4-TEXT-14..17.** Keep `os.date` local time with the owner's zone; format `%H:%M` from the owner DB. Record per frame:
  the clock string, its width, the frame UTC and the zone. SYNCHRONIZED only when the local minutes are equal; else
  NOT SYNCHRONIZED. No fixed string, mask or hidden option.

## P2 impact (M1 baseline `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`)

**Rows that move P2: 0.** Rows 01–05/08 restate behavior the client already has (no code change implied); row 07 changes
only scale-1 runs; rows 10–17 concern the in-game HUD, not the main menu. The U+00A0 quad (row 02/09) could touch P2 only
if a P2 menu string contains U+00A0 and the padded texels are non-transparent; if an implementer changes that draw path,
re-hash P2 and record a new baseline only with that measured reason.

## Limits

Static analysis plus hashed DATA; the game was not launched, nothing was patched, no protected stub was reached. The A5
check covers eight text controls of one transient R1 frame; icons/images and GPU sampling are not accepted here (row 13).
