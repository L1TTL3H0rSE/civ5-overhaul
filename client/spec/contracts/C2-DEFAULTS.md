# C2-DEFAULTS — omitted attributes in the visible menu

Scope is every visible M1 type and its common attributes. The hidden interiors
of options/mods/setup introduce additional types whose defaults remain in P1.
This is not a promise that every attribute name in C0 is accepted by every type.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-DEFAULTS-01 | BINARY | UI-DEFAULTS-COMMON | The common defaults table below applies before style and instance XML. Defaults belong to the control type, not to a CSS-like global stylesheet. |
| C2-DEFAULTS-02 | BINARY | UI-DEFAULTS-TYPES | Apply the per-type defaults below. Initialization can replace size for Context, Label and Stack. Do not confuse constructor zero size with the size after initialization. |
| C2-DEFAULTS-03 | BINARY | UI-DEFAULTS-PARSER | Attribute names are exact, case-sensitive bytes. Positive boolean parsing recognizes first character T/t or `1`; `false`, `0`, omitted attributes and other first characters do not set the flag. Positive flags accumulate through style/instance processing; false does not clear a previously set flag. XML attribute order does not change the native per-type processing order. |
| C2-DEFAULTS-04 | BINARY | UI-DEFAULTS-MOUSEOVER | ShowOnMouseOver is a structural group: create its children and initially suppress them until the parent's hover path enables them. Suppression is separate from the children's own Hidden values. It makes the parent participate in mouse-over processing. Do not add an extra layout rectangle for the group. |
| C2-DEFAULTS-05 | BINARY | UI-DEFAULTS-PARSER | Image's attribute path reads Texture, TextureOffset, StretchMode and Sampler, but not TextureSize. MainMenu's separator Image `TextureSize="300.1"` is therefore not a source-size override on this path; its Size controls the omitted-stretch source extent. Unknown attributes are not globally promoted to generic layout properties. |
| C2-DEFAULTS-06 | CORPUS | `game-dlc:Expansion/UI/FrontEnd/MainMenu.xml:2,6,24-125,188-190` | M1 supplies Context Font=TwCenMT22, FontStyle=Shadow, ColorSet=Beige_Black_Alpha; explicit Grid/Stack/button sizes; TwCenMT16 for VersionNumber; and NoStateChange=1 for TouchHelp. Preserve these overrides instead of substituting host-widget defaults. |
| C2-DEFAULTS-07 | UNKNOWN | MEASURE-DEFAULTS | Malformed/rootless EUI loader behavior beyond duplicate attributes, unknown control tags and unused per-type attributes remain unresolved. Later use the already identified original C0 malformed/rootless files without editing them, and log whether each loads, suppresses its base variant, or errors. For synthetic omitted/explicit comparisons, use a separately authorized probe context; never repair the installed XML to make it parse. |
| C2-DEFAULTS-08 | BINARY | UI-DEFAULTS-XML-DUPLICATES | The native XML parser accepts duplicate attributes, preserves their input order, and attribute lookup returns the first exact-name match. Thus the two Offset attributes on the EUI GameSetupScreen BackButton select (38,54), not (14,0). A strict XML parser's rejection is not the client's behavior. This does not establish arbitrary malformed-XML recovery. |

Common defaults, provenance **BINARY UI-DEFAULTS-COMMON** (rule 01):

| Attribute | Omitted value/behavior |
|---|---|
| ID, Style | No ID binding, no named style application |
| Offset | (0,0) |
| Size | (0,0) before type-specific initialization/measurement |
| Anchor / AnchorSide | L,T / I,I |
| Hidden / Disabled | false / false |
| NoClip | false |
| NeedsMouseOver | false for ordinary controls; true for buttons |
| ConsumeMouse / ConsumeMouseButton / ConsumeMouseOver / ConsumeMouseWheel | false; ConsumeMouse=true enables the three categories together |
| BranchAlpha | 1 |
| ToolTip / ToolTipType | No explicit tooltip text/type; tooltip-manager defaults are not resolved here |
| Color | Per-type white unless a type/context palette replaces it |

Per-type defaults, provenance **BINARY UI-DEFAULTS-TYPES** (rule 02):

| Type | Attribute | Omitted value/behavior |
|---|---|---|
| Context / LuaContext | DeferLoad | false; Hidden alone does not defer initialization |
| Context / LuaContext | Size | logical screen size when initialized |
| Context | Font / FontStyle / Color0…Color3 | no font selected / no explicit style / white entries; labels fall back as C2-TEXT specifies |
| LuaContext | FileName | no companion file requested until supplied; missing-file error policy is UNKNOWN |
| Box | Color / HideBox | white / false |
| Image | Texture / TextureOffset | none / (0,0) |
| Image | Color / StretchMode | white / control-sized source crop (distinct from explicit None) |
| Image | Sampler | default UI sampler; exact point/filter state remains MEASURE-TEXTURE; explicit Linear selects the linear path |
| Grid | Padding / AutoSize / NoStateChange | (0,0) / false / false |
| Grid | Texture / TextureOffset / StateOffsetIncrement | none / (0,0) / (0,0) |
| Grid | all nine Size and TexStart fields / HKerning / VKerning | (0,0) / 0 / 0 before style application |
| Grid | Color | white |
| Stack | StackGrowth / WrapGrowth / Padding / WrapPadding / WrapWidth | Bottom / Left / 0 / 0 / 0 |
| Button | NeedsMouseOver / Void1 / Void2 | true / 0 / 0 |
| Button | String / Texture / TextureOffset / StateOffsetIncrement | no built-in label until requested / none / (0,0) / (0,0) |
| Button | NoStateChange / callback slots | false / empty |
| GridButton | Size / GridData | (256,38) before explicit Size / embedded Grid with its defaults |
| GridButton | String / TextOffset / callbacks / Void1 / Void2 | no built-in label until requested / (0,0) / empty / 0 / 0 |
| Label | Font / FontStyle / colors | inherit owning Context; fallback font TwCenMT14 |
| Label | String | no text buffer assigned; explicit empty SetText measurement follows C2-TEXT |
| Label | WrapWidth / TruncateWidth / LeadingOffset | −1 / −1 / 0 |
| Label | ReduceOnTruncate / ForceIME / ForceNonIME | false / false / false |
| AlphaAnim | AlphaStart / AlphaEnd | 0 / 1 |
| AlphaAnim | Speed / Pause / EndPause / Stopped | 1 / 0 / 0 / false |
| AlphaAnim | Cycle / Function / FunctionPower | loop / linear / 2 |
| ShowOnMouseOver | own attributes | structural group, not a control with independent size/anchor defaults |

For Label processing, Font precedes ColorSet, then Color/Color0/Color1/Color2,
FontStyle, WrapWidth, TruncateWidth, IME flags, LeadingOffset and String.
Consequently TruncateWidth disables WrapWidth even if WrapWidth appears later
in the XML text. **BINARY UI-DEFAULTS-TYPES**, part of rule 02. Color3's label
override behavior is not established here; Context Color3 is supported.


## C4c addendum

C4-SOURCES-04/05 resolves only the four exact declaration-only EUI inputs from C4b: successful empty context definitions with independent paired Lua. C4-SOURCES-07 resolves its two incomplete Size tokens before type-specific initialization. C4-WIDGETS-07 supplies HideOnMouseOver construction, while its input transitions remain UNKNOWN. The earlier rules and vectors are retained; arbitrary malformed XML is still outside the resolved subset.

Provenance and new rule/vector links: [C4c contract](../c4c-contract.md).
