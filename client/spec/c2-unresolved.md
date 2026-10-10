# C2 unresolved behavior and later measurements

ANALYST / mandate 14a. All fifteen P0 families have a bounded contract and
vectors. Their remaining UNKNOWN groups are listed below. No runtime
measurement was performed in C2, and none of these proposals authorizes a
game launch, asset edit, probe installation or live instrumentation now.

The highest-priority M1 gates are **actual source selection and reload order**,
**actual viewport/font profile**, and **reference pixels with the renderer's
sampling, clipping and blending**. Other unknowns are conditional: they must
be resolved if the captured scene or its unchanged startup code reaches them.
Hidden options/mods/setup interiors and loaded-game behavior are not extra M1
screens, but their eager initialization cannot be replaced with invented
successful provider responses.

## Measurement protocol

A later Astra/owner session needs separate runtime authorization. First use
the owner's ordinary install without altering its assets. Use passive file
selection logging where available and an already authorized observation
channel for Lua/control values. If that channel cannot observe a value, record
the instrumentation gap; do not report a guessed result. Synthetic cases below
require a separately authorized isolated probe context, not edits to the
owner's menu, launcher, mods or existing reference bundle.

Every observation should include the source and executable SHA256, active
packages/skins/language, physical client viewport, logical screen size, scale,
smoothing, DPI, input state and a monotonic record number. Preserve callback
entry/exit nesting, original output types, and full error text. Capture lossless
client pixels without resizing. Repeat each deterministic case three times;
record all differences instead of selecting the most convenient run. A source
change or different viewport creates a different measurement profile.

## Remaining groups

| Measurement / family | What remains UNKNOWN | Display or stimulus | Screenshot/log and variables | M1 consequence |
|---|---|---|---|---|
| MEASURE-LOAD / C2-LOAD-09 | Actual package/loose/skin registration order and collisions; include enumeration; non-ASCII case handling; XML Include; missing/invalid file recovery; contexts replaced by ActivateDLC | Ordinary cold start to MainMenu, then separately the already supported hotload path. Do not rename duplicate files to force a result. For failure/Include cases use an isolated probe. | Ordered full resolved XML/Lua/stylesheet/texture paths and SHA256; mount/skin list; IncludeFileList order; initialization/show/hide/shutdown events; IsHotLoad and provider inputs before/after ActivateDLC. Screenshot the final steady menu and any preceding legal/content-switch screen. | **Required source gate.** The 45-instance startup sequence and 399-file inventory are conditional candidates, not a recorded owner startup. |
| MEASURE-ENV / C2-ENV-06 | `_G`, MapModData and LuaTypes identities; VP's added bridge; userdata/metatable equality; shared-cache mutation and garbage-collection timing | Two isolated contexts with one include, a sentinel assignment, a cross-context control reference, hide/show, destruction and two explicit collections. Observe VP additions separately. | type/rawequal results, readback of sentinels, weak-reference survival, callback ownership, stale-handle errors; context identity labels without depending on native addresses. | Required if unchanged selected startup uses that identity/bridge. The scoped M1 Lua candidates contain no `_G`/LuaTypes access found in the bounded scan; this is not proof against dynamic code. EUI_utilities' MapModData fallback remains an explicit source branch. |
| MEASURE-LIFETIME / C2-LIFETIME-07 | Reentrant show/hide/shutdown behavior; failed/deferred load recovery; DestroyChild/DestroyAllChildren edge cases; invalid handles after teardown | Parent and two child contexts, one deferred; destroy/hide from a handler; retain a Lua reference to a removed child. | Ordered handler entry/exit, arguments including argument count/nil, each own Hidden value, effective visibility, lookup results, update participation and errors. Screenshot before/after the tree transition. | Relevant to startup reload/teardown. Ordinary initialization, repeated SetHide and parent-first cleanup already have bounded rules; do not generalize them to reentrancy. |
| MEASURE-LAYOUT / C2-LAYOUT-08 | Missing-pair recovery; negative-size rendering; min/max constraints; nonzero Grid padding; other type-specific size replacement | Nested 101×81 and 200×100 parents, centered odd-sized controls, omitted pair components, negative sizes and fractional API offsets at scales 1/1.25/2. | GetSize/GetOffset before/after anchoring; parent/absolute rect and clip; unscaled border screenshots. Vary one attribute at a time. | Ordinary M1 integer geometry is resolved. Percent-like tokens are literal numeric prefixes, and Auto becomes zero before type measurement; these are no longer proposed percentage/auto semantics. |
| MEASURE-DEFAULTS / C2-DEFAULTS-07 | Rootless/malformed loader recovery beyond duplicate attributes; unknown tags; omitted attributes of types outside the visible M1 defaults table | Observe the unchanged seven C0 non-strict documents only when naturally reached; compare omitted/explicit attributes in an isolated probe. | Selected variant, parse/load result, diagnostics, existence/visibility and measured control properties. Preserve the original file hashes and screenshot any visible fallback. | The main-menu closure's EUI duplicate Offset is resolved: first attribute wins. Other C0 rootless/malformed files mostly belong to later HUD screens and do not automatically block M1. |
| MEASURE-STACK / C2-STACK-07 | Nonzero child offsets; Top/Left with nonzero padding; wrap boundary; SortChildren tie stability; Reverse/ChangeParent recalculation | Three unequal buttons plus one hidden child; padding 0/3; wrap width 99/100/101; sort equal keys, reverse and move a child between two stacks. | Stored child order, own offsets, absolute rects and measured stack size before/after CalculateSize/ReprocessAnchoring; per-step screenshots. | M1's Bottom, zero-offset, zero-padding stack is covered. These extensions become gates only if the chosen startup/visible state uses them. |
| MEASURE-TEXT / C2-TEXT-09 | Word-boundary lookahead beyond an unbroken ASCII word; mixed-markup truncation; ReduceOnTruncate; remaining inline color/icon tokens; IME fallback; DoAutoSize variants | TwCenMT22 Shadow labels with AV, A A, empty text, missing glyph, `[NEWLINE]`, color/icon tokens; vary wrap/truncate limits one unit around a boundary; compare x1/x2 font pages. | Stored text, measured size/baseline, glyph/page identities, wrap line positions and button autosize; screenshots with baseline guides. | Plain English metrics and ordinary truncation are specified. M1 must still verify actual glyph/shadow pixels and version text. Do not substitute system fonts for the owner's bitmap pages. |
| MEASURE-LOCALE / C2-LOCALE-06 | Missing-key text/fallback; nested substitution; gender and remaining plural forms; Unicode case/collation; ToNumber; HasTextKey content semantics; markup interaction | Active-language lookup of known/missing keys, literal braces, nested keyed arguments, numeric 0/1/2/−1/fractions and accented/Cyrillic case pairs. | Exact returned UTF-8 strings/types/errors, active language/database identity and measured rendered size. Screenshot returned labels where they affect layout. | Seven English menu strings and bounded first-form substitution are covered. A different active localization snapshot/language fails the M1 profile gate until explicitly captured. |
| MEASURE-STYLE / C2-STYLE-09 | Style aliases/cycles; full selected/disabled/hover precedence; final alpha blending and gamma | Overlapping half-alpha boxes, Shadow label and ZoomButton normal/hover/pressed/disabled; fixed background and smooth=1. | Style winner, palette, state, branch alpha and draw order; pixel samples through transparent overlaps; capture glyph layers separately from their union. | **Required pixel gate** for blending/font layers in the final reference. Named-color byte grammar and branch multiplication do not establish framebuffer values. |
| MEASURE-TEXTURE / C2-TEXTURE-08 | Backing-file winner, missing texture fallback, default sampler, final UV/raster rounding, tile bleed and undersized nine-slice | Ordinary menu plus isolated crop/enlarged grid/transparent-edge samples at scale 2/smooth=1. Undersized grid only in a separate probe. | Resolved path/hash, stored versus logical texture dimensions, source/destination regions, sampler state if observable; lossless edge crops compared against nearest/linear candidates. | **Required asset/pixel gate.** C1 ranks do not prove a winner. No missing candidate may be replaced with invented artwork. |
| MEASURE-SCALE / C2-SCALE-08 | Actual client dimensions/DPI, independent scissor rounding, raster sample centers, AA and resize notification order | First normal 3840×2160 owner window; separately 3839×2159 and scales 1/1.25/1.5/2, with one-unit borders, odd centers and clipped glyphs. | Physical client bounds, logical screen, control and clip rectangles, mouse positions and ordered resize/event/update records; native-resolution PNGs. | **Required viewport/pixel gate.** Launcher source proves the transform and shader clip predicate, not the actual current window or rendered edge coverage. Restore any temporary observation settings in that later session. |
| MEASURE-INPUT / C2-INPUT-07 | Focus/capture, hover transitions, double-click, repeat/navigation, disabled-parent behavior, modifiers, touch and non-button callbacks | Overlap and drag-out/re-enter; Tab/Enter/Escape and held keys; compare enabled/disabled parent; touch only under a separately labelled profile. | Raw message, transformed coordinates, target, hit/clip rect, armed/hover/disabled state and ordered callback arguments/return; state screenshots. | Ordinary main-menu left clicks have rules. Keyboard/focus correctness needs observation before claiming those interactions conform; static render alone does not prove it. |
| MEASURE-POPUP / C2-POPUP-07 | Reentrant queue operations; focus and modal blocking; UI.AddPopup and other modal-stack routes | Open/close options and nested confirmation; isolated equal-priority, duplicate and inactive-removal cases, including a queue call inside a show/hide callback. | Queue request/return and callback nesting, active context, own Hidden values and input recipient; screenshot each visible transition. | MainMenu's ordinary QueuePopup priority/visibility sequence is resolved. Startup reentrancy or additional modal screens must not be guessed. |
| MEASURE-EVENT / C2-EVENT-06 | Cross-context order, coalescing, queue pump versus update/draw, table identity, errors/reentrancy/removal during iteration; LuaEvents/GameEvents/native-producer differences | Two contexts; ordinary SystemUpdateUI versus CallImmediate; duplicate, appended, removed and throwing callbacks; other event families tested separately. | Global sequence number at call, return, handler enter/exit, update and draw; payload identity/types and errors. Screenshot the first state affected by RestoreUI. | **Required startup ordering gate** where the queued restore/reload affects the final tree. Known within-context ordering is not a universal event-bus guarantee. |
| MEASURE-TIME / C2-TIME-05 | Delta units/source, first/large delta, focus/minimize cadence, os.clock, animation phase; turn-timer semaphore nesting/underflow | Idle and button hover, then separate focus/minimize/resize observations; loaded-game/turn semaphore cases deferred beyond M1. | Wall timestamp, supplied delta, callback count/order, accumulated delta, focus and alpha; sampled hover screenshots. | The steady M1 reference avoids hover animation. Update forwarding/hidden traversal is covered; no fixed frame rate or seconds-per-delta has been invented. |

## Source-selection limits already checked

Package declarations, C0 source variants, C1 FPK entries, the original font
metrics, active enlarged font hashes and the launcher's source were used before
native rules were inferred. Existing owner logs were also inspected read-only:
they contain an earlier UI_4K options initialization and later mod activation,
but no complete selected-path/hash startup trace for this acceptance profile.
They cannot close MEASURE-LOAD or serve as a reference screenshot.

The native input/event/popup routines and the Lua/library bridges were not
executed. Static confidence is not repeatability evidence. Unknown behavior
is absent from passing vector expectations rather than represented by a
wildcard, SKIP-as-PASS, guessed default or implementation-specific result.

## Handoff gate

C3 can implement every resolved rule and all 190 vectors using these specs
and the named owner assets. It must report each unsupported rule and remaining
measurement separately. Until source selection, actual profile and reference
pixels are captured, [M1](m1-main-menu-contract.md) is **NOT VERIFIED**. This
does not prevent implementing or testing the known contract now.
