# C0 — explicit unknowns for C2

ANALYST handoff under 14a. Every question below is **UNKNOWN — needs C2**.
The corpus proves uses and source-local dependencies; it does not specify the
complete native contract. C0's unit tests verify the catalog builder only.
They are not UI compatibility or pixel-parity tests.

The generated `ui-unknown-api-*.md` appendix, linked from
[ui-api-catalog.json](ui-api-catalog.json), assigns **every catalog entry** an
exact API name, evidence location, issue ID and reason it affects 1:1 behavior.
This includes DERIVED names whose semantics are still UNKNOWN. Unknown argument
positions and return constraints remain explicit inside each API entry.
`ui-lua-gaps-*.json` additionally preserves unresolved local/dynamic call sites;
gamecore references are excluded from the host implementation surface.

Resolve missing open-source definitions and inactive compatibility branches
first. Only the remaining native questions justify C2 analysis by area, with
analysis artifacts under `host/work/analysis/ui/`, outside git. C3 receives
contracts and tests, not those artifacts. No binary artifacts exist in C0.

## P0 — required for an unchanged main menu

| ID | API / schema | What the corpus cannot establish | Why it matters for 1:1; C2 observation to obtain |
|---|---|---|---|
| C2-LOAD | `include`, `ContextPtr:LoadNewContext`, `LookUpControl`, XML `Include`, `LuaContext` | Search paths, case sensitivity, extension insertion, include caching, recursion, duplicate basenames, Lua/XML pairing, DLC/mod priority and missing-file failures. | A correct screen can silently load the wrong variant. Record resolved paths and callback order for FrontEnd, EUI_context and VP overrides. |
| C2-ENV | `ContextPtr`, `Controls`, `_G`, `MapModData`, `LuaTypes`, context-owned functions | Environment identity, shared globals, userdata/metatable identity, references across contexts, garbage collection and isolation. VP's DLL adds another environment bridge. | Unchanged helpers share caches and callbacks; incorrect lifetimes cause stale handles or cross-screen interference. Establish creation/lookup/destruction ownership separately from the DLL exports. |
| C2-LIFETIME | `ContextPtr:SetShowHideHandler`, `SetHide`, `SetShutdown`, `SetUpdate`, `ClearUpdate`, `DestroyChild`, `Controls.*:DestroyAllChildren` | First invocation, initialization flags, eager versus lazy loading, reentrancy, hidden-parent propagation, shutdown order, invalid-handle behavior. | Controls and event closures must survive exactly the intended lifetime. Capture startup, hide/show, nested context unload and failed-load behavior. |
| C2-LAYOUT | `Controls.*:SetSize*`, `GetSize*`, `SetOffset*`, `GetOffset*`, `SetAnchor`, `ReprocessAnchoring`; XML `Size`, `Offset`, `Anchor`, `AnchorSide`, `Padding`, `Full`, percentages | Coordinate origin, parent reference rectangle, percent basis, auto/full sizing, margins versus padding, negative/fractional values, min/max constraints, rounding and layout invalidation. | A one-pixel difference propagates through the HUD. Obtain bounds for nested controls across viewport sizes and fractional scales; do not infer accepted ranges from examples. |
| C2-DEFAULTS | Every control type and its omitted XML attributes | Defaults, style inheritance, inherited fonts/colors, unknown attributes, value coercion, XML name/value case sensitivity and duplicate attributes. | Most screens omit defaults. Explicit values alone cannot reproduce them. Probe omission versus explicit defaults; preserve all seven non-strict EUI XML documents, including four rootless overlays, recorded in the XML index. |
| C2-STACK | `CalculateSize`, `ReprocessAnchoring`, `SortChildren`, `ChangeParent`, `Reverse`; XML `Stack`, `StackGrowth`, `StackPadding` | Hidden-child participation, traversal/sort stability, growth direction, size feedback, reorder effects on alternating styles, timing of recalculation. | Lists and instance pools depend on stable layout and order. Measure mixed-size/hidden children and sorting/reparenting without replacing the Lua manager. |
| C2-TEXT | `SetText`, `LocalizeAndSetText`, `SetFontByName`, `GetText`, `GetTextControl`, `GetSize*`, `DoAutoSize`; XML `Label`, font and wrap attributes | Font metrics, baselines, kerning, glyph fallback, wrapping/truncation, line spacing, markup tokens, alignment, measurement before/after layout and control autosizing. | Text drives most panel dimensions. Compare bounds and pixels for translated strings, icons, empty text and multiline text at the owner's scale. |
| C2-LOCALE | `Locale.ConvertTextKey`, `Lookup`, `ToNumber`, `Compare`, `ToUpper`, `ToLower`, `HasTextKey` and other observed Locale members | Plural/gender forms, positional substitution, nesting, markup, missing keys, formatting rules, Unicode/collation and return types. | Wrong formatting changes both meaning and text extent. Use the existing localization database and literal caller patterns to select test vectors. |
| C2-STYLE | `SetColor*`, `SetAlpha`, texture/style/font attributes, ColorAtlas/StyleSheet | Color units, named color plus alpha grammar, color-set inheritance, disabled/hover/selected overrides, alpha multiplication, draw order and clipping interaction. | Nominally equal RGB values need not produce equal pixels. Establish state precedence and compositing with small overlapping controls. |
| C2-TEXTURE | `SetTexture`, `SetTextureOffset*`, `UnloadTexture`, image/grid styles and atlas references | VFS lookup, atlas slicing, nine-slice borders, tiling/stretching, sampler defaults, UV rounding, alpha convention and missing-resource fallback. | Original asset names are insufficient without sampling and geometry rules. C1 supplies asset/container facts; C2 supplies UI consumption semantics. |
| C2-SCALE | `UIManager:GetScreenSizeVal`, control bounds, XML layout units; launcher's documented projection/clip/input changes | Logical-to-physical transforms, rounding for fractional scales, pixel centers, scissor edges, font page selection and the order of resize updates. | The accepted target is the owner's scaled UI. Compare layout, text, clipping and mouse positions in the same viewport; the launcher's comments are not shader/rendering verification. |
| C2-INPUT | `ContextPtr:SetInputHandler`, `RegisterCallback`, `RegisterCheckHandler`, `RegisterSliderCallback`, `RegisterSelectionCallback`, `Mouse`, `MouseEvents`, `Keys`, `KeyEvents`, UIManager modifiers | Numeric constants, key repeat, hit testing, hover/pressed/disabled state precedence, focus, capture, input bubbling, consumed-return semantics, touch mapping and callback payloads. | The screen must behave unchanged, including keyboard access. Test overlapping controls, hidden/disabled parents and capture during dragging. |
| C2-POPUP | `UI.AddPopup`, `UIManager:QueuePopup`, `DequeuePopup`, modal-stack operations, `PopupPriority.*` | Request-to-event routing, priority values/comparison, ties, duplicates, focus/input blocking, nested queue operations, dequeue of inactive contexts. | Correct individual dialogs can still block turns or appear in the wrong order. Trace actual queue, visibility and acknowledgement transitions. |
| C2-EVENT | `Events.*.Add/Remove`, direct event calls, `CallImmediate`, `LuaEvents.*`, `GameEvents.*` | Synchronous versus queued dispatch, order, coalescing, payload identity, errors, reentrancy, removal during iteration, handler ownership and native producers. | UI refreshes and popup acknowledgements are order-sensitive. Separately measure Lua-to-Lua, gamecore-to-UI and exe-originated events. An Add-only entry does not identify its producer. |
| C2-TIME | `ContextPtr:SetUpdate`, `ClearUpdate`, `UI.incTurnTimerSemaphore`, `decTurnTimerSemaphore`, `os.clock`, timer fields/functions actually observed | Time units, monotonicity, pause/focus/minimize behavior, callback cadence, first/large delta, semaphore nesting/underflow and interaction with turn processing. | Tooltip delays, animations and turn timers must not drift or stall. Capture the same time sources during idle, popup, AI work and resize. |

Evidence for the P0 source constraints is catalogued per entry and in
[ui-events-and-lifecycle.md](ui-events-and-lifecycle.md). For XML parsing in
particular: `game-dlc:UI_bc1/CityBanners/CityBannerManager.xml:126` repeats
Anchor; `game-dlc:UI_bc1/GameSetup/GameSetupScreen.xml:173` repeats Offset with
different values; `game-dlc:UI_bc1/NotificationPanel/NotificationPanel.xml:1583`
contains a strict-XML error. C0 reports lexical observations and does not repair
the owner's files or assert an engine recovery rule. Four additional EUI
overlays contain only an XML declaration (ProductionPopup, DiploList,
PlotHelpText and TechPopup); their loader/suppression semantics are UNKNOWN.
They are listed under `rootless_documents` in the XML index, separately from
the three malformed EUI documents with elements.

## P1 — required for the loaded HUD and one turn

| ID | API / schema | What remains UNKNOWN | Why it matters for 1:1; C2 observation to obtain |
|---|---|---|---|
| C2-SCROLL | `ScrollPanel`, `CalculateInternalSize`, `CalculateInternals`, `SetScrollValue`, `GetScrollValue`, scroll bars and wheel attributes | Content bounds, normalized versus pixel positions, clamping, scrollbar visibility/size, wheel increments and resize anchoring. | Long lists must retain the correct viewport and selected item after refresh. |
| C2-INSTANCE | `BuildInstance`, `BuildInstanceForControl`, `BuildEntry`, `GetButton`, `GetTextControl`, `DestroyAllChildren`; XML `Instance`, `PullDown` | Template lookup scope, duplicate IDs, output-table mutation, returned control types, ownership, ID lookup lifetime, stable child order and deletion behavior. | Existing InstanceManager/EUI pools reuse and reparent controls; the native factory must fit their expectations. |
| C2-TOOLTIP | `TTManager:GetTypeControlTable`, `RegisterBasicControls`, `SetToolTipString`, `SetToolTipType`, `SetToolTipCallback`, observed tooltip getters | Delay, cancellation, refresh while hovering, hit targets, tooltip ownership, anchoring/clamping, callback arguments and pool lifetime. | Tooltips combine text measurement, timing and context lookup; a generic tooltip widget is not sufficient. |
| C2-ANIM | Observed `Play`, `Stop`, `Reverse`, `SetToBeginning`, `SetToEnd`, animation controls and interpolator attributes | Time base, interpolation curves, repeat/reverse behavior, phase on hide/show, callback completion, compounded transforms and alpha. | HUD highlights and transitions must retain their exact geometry and timing. |
| C2-EDIT | `EditBox`, `Slider`, `CheckBox`, `PullDown` and observed value/check/selection methods | Validation, IME/Unicode, caret/selection, length limits, text-to-number coercion, slider bounds/step/clamp, callback firing after programmatic setters. | Existing option/setup screens depend on whether setters themselves trigger callbacks. |
| C2-WORLD | `SetWorldPosition*`, `WorldAnchor`, `ToHexFromGrid`, `ToGridFromHex`, `HexToWorld`, `Vec*`, observed UI world/camera/selection calls | Coordinate systems, depth, visibility/occlusion, viewport transforms, type and lifetime of returned vectors, world-to-screen updates. | Banners, flags and world tooltips must line up with the map; UI fidelity and later 3D fidelity are separate claims. |
| C2-GAME | `UI.*` game-facing calls, `Game.*` / `Map.*` / `Player:*` / `Team:*` absent from source registrations | True provider, active version/branch, argument conversion, state preconditions, return object lifetime, error behavior and command/event ordering. | Missing DLL registration is not a license to invent an exe implementation. Resolve legacy/foreign-game branches and gamecore adapters first. |
| C2-DB | `GameInfo.*`, `DB.Query`, `DB.CreateQuery`, save/user-data handles, `GameDefines.*`, dynamic row fields | Iterator semantics, call/index metamethods, SQL parameter binding, missing rows, nullable values, row identity/caching, database lifetime and mutation behavior. | EUI and screens use callable/indexable database views. A plain table snapshot can change iteration and cache behavior. Row fields accessed only through unresolved iterator variables are not a complete schema catalog. |
| C2-PREGAME | `PreGame.*`, `GameOptionTypes` not registered by the DLL, `SlotStatus`, `SlotClaim` | Defaults, validation, persistence, random-choice sentinel values, slot transitions and when changes become visible to game creation. | Reusing the setup UI requires its current state machine and value conventions. |
| C2-MOD | `Modding.*`, include resolution, mod EntryPoints/import flags, `ContentManager` and installed content queries | Discovery/activation, dependency order, data handle isolation, reload boundaries, error recovery and VFS overlays. | VP/EUI must resolve the same contexts and data, and inactive mods must not leak into the active environment. |
| C2-NET | `Network.*`, `Matchmaking.*`, `Steam.*`, lobby/cloud/content services | Asynchrony, identity, payload schemas, failure/timeout callbacks, host/client authority, persistence and callback ordering. | Existing multiplayer/Steam menu code must not hang or misrepresent state. C0 performs no network service calls and establishes no backend compatibility. |
| C2-AUDIO | `Events.AudioPlay2DSound`, other observed sound events, `GetVolumeKnobValue`, `SetVolumeKnobValue`, `GetVolumeKnobIDFromName`, audio options | Sound identifier resolution, value ranges, return handles, overlap/mixing, cancellation and settings lifetime. | Click/popup feedback and volume controls need the same visible/audible behavior. |
| C2-CONSTANT | `Keys.*`, `Mouse.*`, `KeyEvents.*`, `MouseEvents.*`, `PopupPriority.*` and other non-DLL constants | Numeric values, aliases, case variants, bit fields and unknown-value handling. | Names alone cannot drive dispatch or priority queues; preserve the exact ABI observed by Lua. |
| C2-RUNTIME | `print`, `require`, `loadstring`, standard Lua services actually observed; `Include` and `dofile` as explicit unobserved questions | Lua version/extensions, sandbox/library availability, logging destination/prefix, error propagation, compilation environment and module caching. | UI debugging, includes and closures can depend on host-specific behavior. The corpus uses lowercase `include`; the absence of a direct `Include`/`dofile` call does not prove those exports exist or do not exist. |
| C2-OWNERSHIP | Every entry with UNKNOWN ownership, unresolved receiver or unresolved include | Whether the symbol is native, Lua-provided, gamecore-provided, conditional, dead, or missing from the authorized corpus. | Implementing these blindly duplicates Lua helpers or invents unsupported APIs. For example, CPK uses do not bring the unrequested `(1) Community Patch` Lua source into scope. Obtain source/provider evidence before native analysis. |

## Completeness and acceptance boundaries

**DERIVED:** the builder assigns every lexer-recognized Lua call a disposition:
catalog entry, gamecore/Lua-helper reference, or unresolved call-site gap. The
totals are checked in `ui-api-catalog.json#coverage`. It retains all selected
file variants and hashes every file it reads. The manifest intentionally scans
all Lua/XML/SQL in the requested mod roots to avoid deciding UI relevance from
filenames alone; some map-generation/gameplay-only uses are therefore present.

**UNKNOWN:** this is not a full Lua parser, lexical-scope proof, execution trace,
dynamic dispatch closure or proof that every active native API has been found.
File-level aliases are used only when syntactically unambiguous; parameter/loop
shadows and conflicts remain unresolved. Cross-file exported aliases,
metatable-generated members, computed strings and callback-produced functions
can require further open-source analysis. A candidate entry's presence does
not prove the original client accepts that call.

**UNKNOWN:** literal resource names are not the complete runtime asset closure.
Database-selected filenames, dynamically assembled names, active language,
styles and font fallbacks need C1/C2 resolution. C0 does not open image/font
binaries, enumerate FPK contents, or claim a missing literal target is absent
from the installation. Quote/backslash escapes in Lua literals are normalized;
other escape forms retain their source spelling. XML entity normalization and
native lookup conventions still require resolution. Empty resource assignments
are kept as sentinels separately from resource names.

For each C2 result, record the exact API, selected corpus variant and viewport,
input/state, observed output/order, source/probe provenance, repeatability and
remaining boundaries. Turn accepted behavior into small contract tests. Do not
promote these source-inference catalogs or their builder tests to proof of
native API, lifecycle, visual or original-client equivalence.
