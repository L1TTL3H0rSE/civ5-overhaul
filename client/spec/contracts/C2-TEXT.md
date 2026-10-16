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

## C2c addendum — localization expressions, markup and LegalScreen text

Rules 01–16 remain unchanged. C3b reduced the Locale/XML.String set to 24:
22 tagged "localization argument missing", one non-ASCII wrap and one markup
diagnostic. The 22 labels are a diagnostic category, not 22 verified missing
positional arguments. This distinction changes the required implementation.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TEXT-17 | CORPUS | `game-dlc:Expansion/UI/FrontEnd/SinglePlayer.xml:29,59`; `game-ui:FrontEnd/LoadMenu.xml:63,70`; `game-dlc:Expansion/UI/FrontEnd/Multiplayer/MultiplayerSelect.xml:21-76`; corresponding 22 eager String attributes in the source ledger | The 22 reported values are brace expressions such as `{TXT_KEY_LOAD_GAME:upper}`. Their selector is a text key, not positional argument 1. Resolve that key and apply upper; no supplied positional argument is required. Do not suppress the error by inserting a dummy argument. |
| C2-TEXT-18 | BINARY | UI-LOCALE-PARAMETER-PARSE; UI-LOCALE-KEY-EVALUATE; UI-LOCALE-UPPER | A brace selector beginning with a positive decimal argument index denotes a positional argument; the suffix in `{1_Name}` is descriptive. A named selector denotes a dictionary lookup. The `:upper` transform uses the active language's case conversion. For the supplied en_US ASCII menu texts it produces their uppercase text. Lookup of an unknown key falls back to processing the input string itself. |
| C2-TEXT-19 | BINARY | UI-LOCALE-MISSING-ARGUMENT; UI-LOCALE-FORM-OUTPUT | If a positive positional reference such as `{1_Name}` has no supplied argument, native evaluation reports a missing-argument diagnostic and the form's UTF-8 result is the empty string (length 0). The entire evaluated form fails, including any prefix/suffix; it does not render the raw token, substitute the key name, or preserve just the prefix. The Lua localization wrapper returns one string. This rule concerns absent arguments, not arbitrary wrong argument types. |
| C2-TEXT-20 | DATA | `user:cache/Localization-Merged.db`, LocalizedText Language=en_US, Tag=TXT_KEY_LOAD_GAME / TXT_KEY_NO_SAVED_GAMES / TXT_KEY_MODS / TXT_KEY_RESEARCH_HALTED | Values are "Load Game", "No Saved Games", "MODS" and "HALTED: {1_Name}" respectively. Thus the first three named upper expressions become LOAD GAME, NO SAVED GAMES and MODS; the fourth with no argument becomes empty under rule 19. The C3b missing key TXT_KEY_570F793EFC33417FAE187CECCCDD5F85_DESCRIPTION is absent in this snapshot; rule 18 leaves its literal spelling rather than raising UNKNOWN. |
| C2-TEXT-21 | BINARY | UI-TEXT-INLINE-COLOR | In the markup-enabled label path, `[COLOR_name]` resolves the full COLOR_name in database Colors; `[COLOR:r:g:b:a]` supplies ordinary 0–255 channel values. Both change the primary text palette and have zero glyph advance. `[ENDCOLOR]` restores the label's original palette; it is not a nesting-pop operator. `[/COLOR]` is the separate operator that pops the primary color stack, stopping at its base. Preserve this difference. Bounded menu inputs do not exercise malformed/out-of-range channels. |
| C2-TEXT-22 | BINARY | UI-TEXT-INLINE-ICON | `[ICON_name]` resolves the full ICON_name through IconFontMapping and IconFontTextures, then produces one glyph run in that named icon font at IconMapping. It is not a literal bracketed string, a Unicode substitute or an image sized to the surrounding text font. Use that glyph's font metrics for advance/drawing; the token contributes no ordinary letter glyphs. Exact mixed-font vertical alignment and malformed-token behavior remain rule 26. |
| C2-TEXT-23 | CORPUS | `game-dlc:VPUI/FrontEnd/ContentSwitch.lua:16-29,60-61`, ContentSwitch title result `[COLOR:198:136:50:255]Tip[ENDCOLOR]`; `game-dlc:Expansion/UI/FrontEnd/Modding/EULA.xml:21`, TXT_KEY_MODDING_EULA_BODY; `game-dlc:Expansion/UI/FrontEnd/LegalScreen.xml:23`, TXT_KEY_LEGAL_BODY | ContentSwitch's title renders the three letters Tip with primary color 198,136,50,255, then restores the palette; markup is not measured as letters. EULA uses named warning color and NEWLINE tokens. LegalScreen's copyright signs must not cause a blanket non-ASCII wrap rejection. |
| C2-TEXT-24 | BINARY | UI-TEXT-UTF8-LEGAL-WRAP; UI-TEXT-WORD-BOUNDARY | The bitmap path decodes valid UTF-8 for glyph lookup and advance. For the LegalScreen repertoire (ASCII plus ©), © is an ordinary non-space glyph, not a line-break character and not two glyphs because its UTF-8 representation has two bytes. Apply rules 12–13 at ASCII-space boundaries and rule 05 for oversized words. This closes the actual LegalScreen non-ASCII diagnostic, not general Unicode line-breaking or grapheme shaping. |
| C2-TEXT-25 | DATA | `game-ui:Fonts/Tw Cent MT/TwCenMT22.ggxml`, glyph ch=169 and ch=42; `user:cache/Civ5DebugDatabase.db`, Colors and IconFontMapping/IconFontTextures | TwCenMT22 © has advance 16 and originy 16; star has advance 9. With LeadingOffset=0, `© ©` at W=39 measures 38×15; at W=38 or 37 it measures 22×45; `©©` at W=32 measures 32×15 and W=31 measures 16×45. COLOR_WARNING_TEXT is 1.0,0.3,0.3,1.0 in Debug DATA. ICON_GOLD maps to glyph 3 in ICON_FONT_TEXTURE_DEFAULT, whose file name is FontIcons. These are calculations/data identities, not measured screenshots. |
| C2-TEXT-26 | UNKNOWN | MEASURE-C2C-TEXT | Remaining probes: original language-case conversion beyond these ASCII keys; complex/nested formatting errors; missing icon/font data; mixed icon/text baselines and exact markup wrapping/truncation; alternate word-break languages, combining characters and UTF-8 look-behind edge cases; ReduceOnTruncate and IME. Use real EULA/ContentSwitch/LegalScreen strings and record resolved text, glyph runs, line advances, GetText, rects and screenshots around equality boundaries. Do not replace these with passing fixtures. |

`[NEWLINE]` and `[[` retain rule 10. SetText retains its literal-versus-localized
distinction in rule 04; markup parsing follows whichever resolved string is
stored. Font/texture data must be source-selected; no icon or font asset bytes
are included in the contract. Unsupported markup/profile inputs remain named
diagnostics instead of being silently stripped.

## C2e addendum — GridButton's built-in caption

Rules 01–26 are retained. The measured label rectangle and its padded glyph
draw bounds are distinct; centering uses the former. This closes caption
placement, not the owner-session source or GPU output gates.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TEXT-27 | BINARY | UI-C2E-CAPTION-INIT | GridButton's String creates its built-in Label. During button initialization, its embedded grid takes the button's size; the caption's parent is the GridButton, its context is the button's owning context, and its anchor is forced to C,C before label initialization. Label initialization measures the resolved text with the selected font and reprocesses anchoring. The caption is not centered in MainStack, the root context, a nine-slice center region, the glyph alpha bounds or a full ascent+descent line box. |
| C2-TEXT-28 | BINARY | UI-C2E-CAPTION-OFFSET; UI-C2E-CAPTION-DRAW | TextOffset supplies the caption offset; each component is floored by the setter, then anchoring is recomputed. For a button W×H and measured caption w×h, the local origin is `(round((W−w)/2)+floor(TextOffsetX), round((H−h)/2)+floor(TextOffsetY))`, with rule LAYOUT-04's ties away from zero. Drawing adds the button's absolute origin. Baseline is origin.y plus the font baseline under rule 02; no extra caption baseline adjustment is applied. |
| C2-TEXT-29 | DATA | `game-ui:Fonts/Tw Cent MT/TwCenMT22.ggxml`, ascent/descent/ascadj; `game-ui:FrontEnd/MainMenu.xml`, Context Font/FontStyle and GridButton Size/String/TextOffset fields; C2-TEXT-08 | With TwCenMT22 Shadow, h=baseline=19−4=15; descent 6 affects the multiline step, not single-line centering. A 320×45 menu button therefore places the caption 15 units below its top. Local x origins for SINGLE PLAYER, MULTIPLAYER, MODS, OPTIONS, OTHER, DLC and EXIT are respectively 93,102,132,118,130,143,143. MainStack/Exit absolute origins must come from the selected XML, including the BaseGame case in C2-LAYOUT-15; there is no per-label compensating offset. |


## C4c addendum

C4-AUTOSIZE-01–03 resolves the Grid.DoAutoSize slice of rule 09 at TaskList.lua:44/50. C4-GLYPHS-01–05 resolves missing named-style lookup and the common inline-icon baseline/quad slice of rules 09/22/26. The icon draw adds the main baseline to an icon quad that already includes its own baseline adjustment. Mixed markup wrap/truncate, ReduceOnTruncate and native pixel/state acceptance remain explicit UNKNOWN probes.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).


## C4e addendum

C4-CONTROL-06 specifies Label SetWrapWidth storage, truncation disabling and text rebuild. C4-CONTROL-08 specifies explicit palette-index SetColor. These do not replace font metrics, shaping or measured raster boundaries.

The referenced new rules retain their own evidence class and area/source provenance in [C4e contract](../c4e-contract.md). New vectors are in their C4e families; existing vectors and historical rule text are unchanged.


## C4q addendum

[C4q text](c4q-text.md) binds the existing bitmap measurement and glyph-padding rules to the selected TopPanel fonts and 20 retained text samples. [C4q locale](c4q-locale.md) applies rule 19 to the exact RelationsPanel one-argument call. Neither adds a fallback caption or native pixel acceptance.
