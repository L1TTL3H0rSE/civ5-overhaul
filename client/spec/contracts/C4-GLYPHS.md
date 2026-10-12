# C4-GLYPHS — C4c font fallback and inline geometry

Computational family. Geometry is before parent placement, scale, clipping
and GPU sampling. BINARY UI-C4C-INLINE-GLYPHS follows the glyph loader and
the separate icon draw branch together; neither alone establishes alignment.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-GLYPHS-01 | BINARY | UI-C4C-FONT-STYLE | Given a loaded font with at least one style, named style lookup returns the first exact byte-case match; if none matches, it returns style index zero. Missing `Base` is not itself a native missing-style exception. Empty style arrays, missing font files and bad explicit numeric style indices are outside this rule. |
| C4-GLYPHS-02 | BINARY | UI-C4C-INLINE-GLYPHS; C2-TEXT-22 | An inline icon run obtains its glyph from the resolved IconFontMapping/IconFontTextures font. The draw branch uses that glyph's own stored UVs and quad. It does not look up the surrounding text's named FontStyle in the icon font or apply that font's ordinary text-style layer loop. Preserve the surrounding text's own style selection. |
| C4-GLYPHS-03 | BINARY | UI-C4C-INLINE-GLYPHS | Let B be the main text font's ascent minus ascadj, and I the icon font's ascent minus ascadj, with omitted ascadj=2. At line pen (x,y), icon metrics a, originy=o, ink size (w,h), spacing=s give padded draw bounds `(x+a-s, y+B+I-o-s, w+2s, h+2s)`. Its advance is a+b+c, independently of padding and draw width. Use the icon's ggxml UV rectangle expanded by its spacing and divided by that font's metric texture extent. Do not center the image in the label rectangle or scale it to the main font height. |
| C4-GLYPHS-04 | BINARY | UI-C4C-INLINE-GLYPHS; C2-TEXT-02 | Inline icons do not replace the main font's line step or label-height basis. For already laid-out explicit lines use the main font's line step plus LeadingOffset. An icon's padded quad may extend above/below the measured label. This rule accepts a supplied line/pen layout; it does not close mixed-token wrapping/truncation or ReduceOnTruncate. |
| C4-GLYPHS-05 | DATA | TopPanel.xml:2,84; game/Assets/UI/Fonts/Tw Cent MT/TwCenMT16.ggxml:16,47; Expansion2 FontIcons.ggxml:6-13; C4-GLYPHS-03 arithmetic; c4c-source-index.json | GoldenAgeString inherits TwCenMT16 and Base from TopPanel. TwCenMT16 has Base and B=12. The retained Expansion2 FontIcons candidate has only the empty style, I=6, spacing=0 and 22x22 glyphs. For a selected 22x22 icon with a=0 and originy=22, its quad at the first pen is (0,-4,22,22), advance 22, while the main single-line label height remains 12. This is conditional on those selected font/mapping inputs, not proof of native font winner or final screen pixels. |
| C4-GLYPHS-06 | UNKNOWN | MEASURE-C4C-INLINE; MEASURE-C4C-TEXTBUTTON | The 256 C4b alignment diagnostics span 85 context/ID keys, including anonymous and hidden controls. c4c-frontier.json preserves every occurrence and candidate text/font/rectangle. Verify source mapping, final Lua text and line layout per occurrence; do not mark all 256 clean from a single icon vector. Mixed markup wrapping/truncation, selected native font resources, tint/state precedence and final GPU pixels remain the named probes in c4c-unresolved.md. |

Rule 03 intentionally adds **both** baseline contributions: the icon's
loaded quad already contains I, and the icon draw branch adds B. Applying
only the surrounding baseline would shift the FontIcons case upward by six
logical units. Ordinary text glyphs continue to use C2-TEXT-03.

## C4l addendum — bounded mixed-run closure

[C4-RICHTEXT](c4l-richtext.md) closes bitmap markup parsing, missing-token
behavior and mixed wrapping/truncation with supplied metrics. Its DATA joins
all 224 loaded icon names through four texture keys. This narrows
MEASURE-C4C-INLINE in rule 06, without changing old vectors or qualifying
selected native font resources, ReduceOnTruncate, tint/state, final pixels or
all 256 historical diagnostics. Rule 03's two-baseline icon placement remains.
