# C4-RICHTEXT — C4l bitmap markup and mixed runs

Computational family. ANALYST 14a; see [contract](../c4l-contract.md).
The domain is a loaded bitmap font, markup enabled, valid short UTF-8,
complete bracket tokens, finite representable advances, and positive supplied
wrap/truncate widths. Numerical vectors use ASCII and the hashed TwCenMT22
and FontIcons candidates. This is geometry before parent placement, UI scale,
clipping and GPU sampling. `nil` in a vector's return list is JSON null.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-RICHTEXT-01 | BINARY | UI-C4L-TEXT-PARSE | Recognize exact NEWLINE], COLOR prefix, ENDCOLOR], /COLOR] and ICON_ within bracket syntax. `[NEWLINE]` starts a new line. `[[` emits one literal `[`, and ordinary `]` stays literal. Consume a complete unknown bracket token without a glyph or advance. Thus TAB, STYLE, STYLE=..., LINK=... and ENDLINK do not independently add spacing, font changes or hit targets on this label path. Matching is case-sensitive. A missing ICON_ lookup is also consumed without a glyph. With markup disabled, brackets are ordinary text. |
| C4-RICHTEXT-02 | BINARY | UI-C4L-TEXT-PARSE; UI-C4L-COLOR-LOOKUP | A recognized `[COLOR_name]` or bounded `[COLOR:r:g:b:a]` pushes/replaces the next primary-color stack entry and selects it. Missing named color consumes the token and preserves palette/depth. `[/COLOR]` decreases depth if positive and restores primary from that stack entry. `[ENDCOLOR]` restores all three initial palette colors but does not reset stack depth. `[COLOR0:r:g:b:a]` through COLOR2 replace that palette slot directly without pushing. Numeric vectors use decimal channels 0..255 and all four colon-separated fields. Color-only runs add no width. |
| C4-RICHTEXT-03 | DATA | c4l-font-icons.json; loaded IconFontMapping/IconFontTextures/Colors; hashed GGXML | Resolve a loaded IconName to IconMapping and IconFontTexture, then that texture key to IconFontTextureFile and the corresponding GGXML glyph. The owner join has 224 unique names, four texture keys and zero absent glyphs. Metric extents come from each GGXML, including DLC_07 at 44x22 and CP at 256x192. Keep selected file identity separate from the mapping row. ICON_RES_ALUMINNUM is absent; ICON_RES_ALUMINUM maps to default glyph 14. A missing mapping is not a source typo repair. |
| C4-RICHTEXT-04 | BINARY | UI-C4L-TEXT-LAYOUT; UI-C4C-INLINE-GLYPHS; C4-GLYPHS-02/03/04 | Use the icon font's glyph advance a+b+c and its UV/quad, not an IconTextureAtlases portrait cell. With main baseline B, icon baseline I, pen (x,y), icon a/originy=o/width=w/height=h/spacing=s, bounds are (x+a-s,y+B+I-o-s,w+2s,h+2s). UV padding uses that icon font's metric extent. Main font supplies line step and label-height basis; an icon need not fit inside that height. FontStyle remains the text style, not an icon-font style lookup. |
| C4-RICHTEXT-05 | BINARY | UI-C4L-TEXT-WRAP; UI-C4L-TEXT-LAYOUT | Wrapping is active only when a wrap width is supplied and positive truncation is not active. At each text glyph or atomic icon, first wrap if current integer pen plus its floating advance is strictly greater than W; equality fits this immediate check. Advance the pen by truncation toward zero of each glyph advance. Explicit NEWLINE resets the pen and adds main line step plus LeadingOffset. Color/run boundaries do not reset it. An automatic wrap suppresses subsequent leading break characters until a non-break glyph; the default break list contains only ASCII space. An explicit NEWLINE alone does not enable that suppression. |
| C4-RICHTEXT-06 | BINARY | UI-C4L-TEXT-WRAP; UI-C4L-TEXT-BREAK-DATA | If the current glyph is not a break and starts a word, look ahead across color/text/icon runs until a break or explicit newline. Sum each encountered glyph's own advance. Wrap before the word when trunc(wordWidth)<W and trunc(pen+wordWidth)>=W. Words at least W wide use per-glyph overflow instead. At a run boundary the prior nonempty text run's trailing character determines word start; a prior icon is not a space. For an icon, the initial current-character break check uses the first source character, so a leading source space suppresses this word-lookahead branch for icons; immediate overflow still applies. Vectors bind this native quirk explicitly. |
| C4-RICHTEXT-07 | BINARY | UI-C4L-TEXT-TRUNCATE; UI-C4L-TEXT-LAYOUT | With positive truncate width T, wrapping is disabled. First measure untruncated content; only if its width exceeds T enable the truncation pass. In that pass accept the next text glyph/icon iff trunc(pen+advance+E)<=T, where E is the measured width of three main-font periods. At the first rejected glyph stop and append the marker. Icons are atomic. The marker may itself exceed T if nothing fits. Preserve the original stored text. ReduceOnTruncate, malformed input and alternate-font raster paths are outside this rule. |
| C4-RICHTEXT-08 | BINARY | UI-C4L-TEXT-SET; UI-C4L-TEXT-PARSE | SetText stores the supplied literal text and rebuilds its runs; GetText returns that stored text including markup, even when tokens are skipped or display is truncated. LocalizeAndSetText resolves its localization input before using this same text path. SetText itself does not implicitly resolve TXT_KEY names. Existing checked receiver/string conversion rules still apply. |
| C4-RICHTEXT-09 | UNKNOWN | MEASURE-C4C-INLINE; MEASURE-C4C-TEXTBUTTON; MEASURE-C4L-TEXT-EDGE | Capture selected font/texture identities, exact final text and logical run/line geometry for the five C4i sites, then native pixels/tint/state. Separately qualify ReduceOnTruncate, non-bitmap fonts, Unicode word-boundary lookbehind, unclosed brackets, numeric COLOR index 3, invalid/overlong channels and embedded NUL/oversized text. Do not infer these from the bounded ASCII cases or reproduce unsafe reads. |

The default TwCenMT22 sample has baseline 15, line step 30, A/V advance 13,
space advance 6 and period advance 5. A 22-square FontIcons glyph with
baseline 6/originy 22 consequently starts at y=-1. These are supplied DATA
inputs, not a claim that every control selects TwCenMT22. Font candidates and
244 color rows are in the companion JSON; no texture pixels are republished.

The wrap word test deliberately differs from the immediate glyph test at
equality. The vectors expose this difference. They qualify the diagnostic
`UNKNOWN MEASURE-C4C-INLINE: mixed-token wrapping/truncation` only in the
specified domain. The 256 historical C4b diagnostics are not reclassified.


## C4o addendum — ordinary Button boolean text

[C4o Button values](c4o-button.md), UI-C4O-BUTTON-TEXT, qualifies the concrete ordinary Button:SetText receiver reached by NotificationPanel. One explicit false/true/nil argument clears its internal text via unchecked Lua string conversion. This exception does not replace C4-RICHTEXT-08's other receiver paths, qualify TextButton geometry, or alter Locale.Lookup's string return. The boolean originates in the source expression `not t and v.text:sub(1,3)`.
