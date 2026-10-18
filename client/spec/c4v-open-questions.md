# C4v — open questions (text layout and fonts)

Rows: [C4-TEXT](contracts/C4-TEXT.md). Each item names the static boundary and the measurement that would close it.

## Q1 — ReduceOnTruncate, system-font/IME glyph provider, U+00A0 quad (C4-TEXT-09, UNKNOWN)

The text attribute parser reads `ReduceOnTruncate`, but its consumer in the layout rebuild was not followed. The literal
width routine switches to a second (non-bitmap) glyph provider through a control field; that branch was not followed.
The glyph builder keeps a padded 2s×2s quad for U+00A0 (only U+0020 is zeroed); whether it samples visible texels is a
page-content question. Close by: (a) a further static pass over the layout rebuild and the second provider, or (b) a
scale-1 render of TwCenMT16 `A<U+00A0>A` and a TruncateWidth label with ReduceOnTruncate=1, logging control size and pixels.

## Q2 — native bounds of top-panel images and inline icons at FHD (C4-TEXT-13, UNKNOWN)

The text controls of A5 early-1 match the rule-derived rects. FaithIcon, resource images, GpIcon, InstantYieldsIcon and the
inline icon quads were not pixel-checked; A5 early-1 is a transient R1 frame and no native control-bound log exists.
Close by an authorized native receipt (control offset/size log or a settled idle capture at scale 1).

## Q3 — clock comparison state (not a defect; C4-TEXT-12/17)

The clock is local wall time. A client frame and a native frame are SYNCHRONIZED only at equal local minutes; when the
two strings differ in width (37..40 units), the whole right cluster left of the clock shifts by the difference. Implementers
record both strings, widths, frame UTC and zone; no fixed clock.

## Q4 — fonts for other UI scales

Only scale 1 (A5) and scale 2 (P2) are in scope. Fractional launcher scales use tier ceil(S) (C2-SCALE-05); x3 page hashes
are recorded but no x3 run exists.
