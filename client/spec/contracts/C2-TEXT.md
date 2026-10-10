# C2-TEXT — bitmap-font measurement

The resolved M1 path is English text using the owner's ggxml bitmap fonts,
ordinary labels, Shadow style, and enlarged DDS pages. System-font/IME fallback
is a separate unresolved path. Measurement is logical, before scale projection.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TEXT-01 | DATA | `game-ui:Fonts/Tw Cent MT/TwCenMT22.ggxml`, glyphs ascent=19, descent=6, ascadj=4, spacing=6; glyph A a=0,b=13,c=0,width=13,height=15,originy=15; space b=6 | Use the actual ggxml metrics. A and V each advance 13, space advances 6, period advances 5. The menu's TwCenMT22 single-line baseline/label height is 15 under rule 02. The font texture coordinate extent is 512×512, independently of the active x2 DDS dimensions. |
| C2-TEXT-02 | BINARY | UI-TEXT-METRICS | Baseline is ascent−ascadj; absent ascadj defaults to 2. Line step is truncation toward zero of `(ascent+descent)×1.2`. Advance is a+b+c. Bitmap measurement sums per-glyph integer advances; no pair kerning is applied in this path. Label height is baseline plus one line step and LeadingOffset for each additional line. Width is the largest line advance. |
| C2-TEXT-03 | BINARY | UI-TEXT-GLYPH | Decode UTF-8; a code point missing from this font maps to its space glyph. Glyph ink geometry starts at `(a, baseline−originy)` relative to the pen. With font spacing p, draw bounds expand by p on all sides; UVs expand by the same p before division by metric texture width/height. The spacing expands sampling/draw geometry, not advance. The space glyph has no ink. |
| C2-TEXT-04 | BINARY | UI-TEXT-LABEL | After initialization, SetText synchronously rebuilds measurement and anchoring. Before initialization it stores text for later measurement. SetText is literal; XML String and LocalizeAndSetText use the localization lookup/argument path. GetText returns the stored text, not a string reconstructed from glyphs. After explicit SetText("") an initialized label has zero width and the font baseline height; a label with no text assignment need not have a text buffer or that height. |
| C2-TEXT-05 | BINARY | UI-TEXT-WRAP | WrapWidth defaults to −1. With a positive wrap width, a glyph that would make current advance exceed the limit starts a new line. The path also looks ahead at word boundaries; it is not simply fixed character count. M1 labels have no wrap width and do not wrap to their parent's width automatically. Full Unicode word classification and exact-fit word boundaries remain under rule 09. |
| C2-TEXT-06 | BINARY | UI-TEXT-TRUNCATE | TruncateWidth defaults to −1. Supplying it disables WrapWidth. Truncation is only activated when the untruncated measured width exceeds a positive limit. The marker is three period glyphs (`...`), measured in the same font. Do not replace it with the single Unicode ellipsis glyph. For the plain bitmap-font measurement path, rule 11 resolves the retained-prefix boundary; ReduceOnTruncate remains unresolved. |
| C2-TEXT-07 | BINARY | UI-TEXT-INHERITANCE | If no label font is specified, use the context's font, then TwCenMT14 if none. An omitted label font style inherits the context style. The context palette is inherited when no label color/color-set override is supplied. Font inheritance is from the owning context, not arbitrary intervening Grid nodes. |
| C2-TEXT-08 | DATA | `user:cache/Localization-Merged.db`, LocalizedText rows for the seven menu keys; TwCenMT22.ggxml glyph advances | At the supplied English snapshot, the displayed texts and measured sizes are: SINGLE PLAYER 135×15; MULTIPLAYER 117×15; MODS 57×15; OPTIONS 84×15; OTHER 60×15; DLC 34×15; EXIT 35×15. These are data plus rule-02 calculations, not measured screenshot boxes. |
| C2-TEXT-09 | UNKNOWN | MEASURE-TEXT | Exact wrap word-boundary/equality rules beyond an unbroken ASCII word, mixed-markup truncation, ReduceOnTruncate, inline icon/color markup, IME/Unicode fallback and DoAutoSize variants are not fully resolved. Later render and log sizes for `AV`, `A A`, empty text, missing glyph, newline, a colored token and icon; vary WrapWidth/TruncateWidth one unit around each measured boundary. Capture baseline guides and x1/x2 pages at scale 2. |
| C2-TEXT-10 | BINARY | UI-TEXT-MARKUP | In the default markup-enabled label path, the exact token `[NEWLINE]` starts a new line without glyph advance. A doubled opening bracket escapes one opening bracket. The newline vectors use this token, not a host text widget's interpretation of LF or HTML. Remaining color/icon tokens are rule 09. |
| C2-TEXT-11 | BINARY | UI-TEXT-TRUNCATE | Once truncation is active, ordinary single-line bitmap text retains the longest initial sequence whose advances plus the three-period marker fit within the limit; equality fits. Measurement includes the marker. If no glyph fits beside it, the measured result is the marker alone, even when its own width exceeds the limit. GetText still returns the full assigned string. For TwCenMT22, `AAA` with limit 28 measures 28×15 (`A...` geometry); limit 27 measures 15×15; limit 39 measures the unchanged 39×15. These cases use integer ggxml advances and default ReduceOnTruncate=false. |

For TwCenMT22, two explicit `[NEWLINE]`-separated lines have height 45 and three have height 75.
The padded glyph drawing can extend outside the measured label rectangle:
measurement is not an alpha-bounds crop. This distinction is required for
centering text and for fair AA tolerance in M1 comparison.

## C2b addendum to C2-TEXT-09 — plain word wrapping

Rules 01–11 remain unchanged. This extension concerns ordinary bitmap text
and the native initialized ASCII-space break set, after localization. It
does not claim a general Unicode line-breaking or rich-text implementation.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TEXT-12 | BINARY | UI-TEXT-WORD-BOUNDARY | In the examined initialized path the word-break set contains ASCII space. Start of text and the position following a space are word starts. Punctuation inside a word is not itself a break. For positive WrapWidth W, look ahead at such a start to measure the next word; if its width is strictly less than W but current advance plus that width is at least W, break before the word. Equality in this lookahead test wraps. A word whose own width is at least W instead follows the per-glyph rule 05, where equality fits. |
| C2-TEXT-13 | BINARY | UI-TEXT-WORD-SPACES | An automatic wrap suppresses spaces at the start of the new line until its first non-space glyph. Spaces already advanced on the previous line remain in that line's measured width; wrapping does not trim that trailing width. An explicit [NEWLINE] is a separate operation and does not itself enable this automatic leading-space suppression. Stored GetText remains the assigned full string. |
| C2-TEXT-14 | DATA | `game-ui:Fonts/Tw Cent MT/TwCenMT22.ggxml`, A/V/space/period advances and ascent/descent/ascadj fields | Applying rules 12–13: `A A` with W=33 is 32×15; W=32,26,19 is 19×45; W=18 or 13 is 13×45. `A AA` with W=45 is 26×45, whereas W=46 is 45×15. These are calculated expectations with LeadingOffset=0 and no truncation. The equality difference between glyph and word tests is intentional. |
| C2-TEXT-15 | CORPUS | `game-dlc:UI_4K/Fonts/OptionsMenu.xml:92-105`; `game-ui:FrontEnd/LoadTutorial.lua:186-207` | Localized XML String values and subsequent SetText calls reach the same label measurement after text resolution. Wrapping follows explicit WrapWidth; the source key's spelling is not measured in place of resolved text. Hidden eager contexts can trigger measurement before MainMenu becomes visible. |
| C2-TEXT-16 | UNKNOWN | MEASURE-C2B-TEXT | Non-ASCII break-set changes, rich-text color/icon wrapping, ReduceOnTruncate and missing localization-argument behavior are not established here. Later record resolved text, GetText, line advances and rectangle around exact wrap boundaries using real Options/LoadTutorial strings; separately probe an unresolved format argument and ContentSwitch's color/icon string. Capture glyph layers at scale 2. Keep missing-argument results separate from wrap results. |

The C3 label `Locale/XML.String` contains 52 diagnostics: 30 explicitly reject
word wrapping and 22 reject missing localization arguments. C2b resolves a
plain-space wrap subset, not all 52 diagnoses. ContentSwitch's inline markup
and the missing-argument path remain measurement items, with no passing
vector manufactured for an UNKNOWN rule.
