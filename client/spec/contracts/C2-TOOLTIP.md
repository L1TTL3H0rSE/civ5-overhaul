# C2-TOOLTIP — menu setters and registered control types

C2d ANALYST, 10 October 2026. Control setters, TTManager and XML tooltip-type
registration belong to the executable UI. Cold construction can be contracted
without displaying a tooltip. Hover timing and final tooltip pixels remain P1.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-TOOLTIP-01 | CORPUS | `game-ui:FrontEnd/GameSetup/SelectDifficulty.lua:52-61`; `game-ui:FrontEnd/GameSetup/SelectMapSize.lua:144-162`; `game-ui:FrontEnd/GameSetup/SelectGameSpeed.lua:68-74`; `game-ui:FrontEnd/ToolTips.lua:6-16` | Setup rows assign tooltip text immediately after instance creation. The basic tooltip context registers existing root, container, label and grid controls in that order. A setter cannot be a missing-provider error merely because the row is hidden. |
| C2-TOOLTIP-02 | BINARY | UI-C2D-TOOLTIP-STRING | Control:SetToolTipString(text) copies nonempty text into that control's tooltip state, enables its tooltip eligibility and returns zero Lua results. It does not localize a key or replace the control's visible text. Empty, nil or omitted text clears the stored string and eligibility. GetToolTipString() returns one string when set, or one nil when unset/cleared. States of different controls are independent. |
| C2-TOOLTIP-03 | BINARY | UI-C2D-TOOLTIP-TYPE | Control:SetToolTipType(name) stores the exact type-name selection and enables tooltip eligibility; it returns zero results. It neither defines a type nor allocates its controls. Nil/omitted name clears the selection and eligibility without erasing separately stored tooltip text. Type selection, text and callback references are distinct state, not one generic property. |
| C2-TOOLTIP-04 | BINARY | UI-C2D-TOOLTIP-CALLBACK | SetToolTipCallback(function) retains a Lua reference associated with the control, replacing its previous callback, enables tooltip eligibility and returns zero results. Merely registering a valid callback on a cold, non-hovered control does not invoke it or fabricate mouse input. Callback upvalues must remain alive as with other control registrations. |
| C2-TOOLTIP-05 | BINARY | UI-C2D-TOOLTIP-LOCALIZE | LocalizeAndSetToolTip(keyOrFormat,args...) applies the existing localization/typed-argument path and stores the resulting string through the same tooltip state. It returns zero results. Thus SetToolTipString("TXT_KEY_...") stores literal key text, whereas LocalizeAndSetToolTip resolves it. Use C2-LOCALE for the established formatting subset. |
| C2-TOOLTIP-06 | BINARY | UI-C2D-TOOLTIP-BOOTSTRAP | TTManager initialization loads the ToolTips context through the UI context loader before normal consumer type registration. RegisterBasicControls(root,container,label,grid) retains those supplied control identities and registers the grid as the default basic tooltip. It returns zero results; it does not manufacture replacement controls or a new caller output table. The bootstrap's XML/Lua still resolve through the active UI source rules. |
| C2-TOOLTIP-07 | DATA | `game:Assets/UI/FrontEnd/ToolTips.xml`, Context/AlphaAnim/SlideAnim/Grid/Label IDs and Hidden; `game:Assets/UI/FrontEnd/ToolTips.lua`, RegisterBasicControls arguments | The base candidate supplies ToolTipRoot (initially Hidden=1), ToolTipStore, ToolTipGrid and ToolTipText. The grid and label already exist when its Lua registers them. The XML comment explicitly excludes defining new tooltip types inside this bootstrap because type storage is not ready then. Presence of this candidate is not proof of the owner's active replacement source. |
| C2-TOOLTIP-08 | BINARY | UI-C2D-TOOLTIP-XML-TYPE | After basic manager initialization, parsing a named ToolTipType declaration constructs its first-child subtree, initializes it, attaches its root under the registered tooltip container and starts it hidden. The declaring context supplies its ownership/environment. Register the name against these controls at declaration time. It is not an ordinary visible child of the declaration site, a deferred Instance, or a tree created on the first setter/GetTypeControlTable call. |
| C2-TOOLTIP-09 | BINARY | UI-C2D-TOOLTIP-TABLE | TTManager:GetTypeControlTable(name,out) looks up an already registered exact-name type, populates the caller's existing table with its nonempty ID-to-control-handle bindings and returns zero results. Preserve unrelated fields. A missing type leaves the table unchanged and creates nothing. Repeated lookup yields handles to the same native controls; Lua wrapper rawequal is not asserted. Selecting a type on a consumer is not required for lookup. |
| C2-TOOLTIP-10 | BINARY | UI-C2D-TOOLTIP-REFRESH | Tooltip string/type setters also notify the tooltip manager when the modified control is its current target. Therefore permanent passive key/value storage is insufficient. For cold non-hovered construction, retain independent text/type/callback state, eligibility, actual basic controls and the registered hidden type trees, with no display/input callback. If the control is already the active target, refresh/display behavior must use the later measured path rather than silently discard the notification. |
| C2-TOOLTIP-11 | UNKNOWN | MEASURE-C2D-TOOLTIP | Delay, hit target transitions, callback arguments/order, refresh while hovered, position/clamping, wrapping, animation and final display are P1. Later Astra should log a plain-text and a declared-type tooltip before/after actual hover, setter replacement while hovered and pointer exit, alongside configured delay, control identities and frame timestamps. Duplicate type names, malformed/cleared callback arguments, multiple type roots and type-owner destruction also need a separate authorized disposable-context observation. Do not execute those probes or assign guessed display timings here. |

The six C3c setter diagnostics are three SelectDifficulty and three
SelectMapSize contexts. Fixing those setters also permits later
SelectGameSpeed and map-row setters to run; it does not prove the subsequent
callback, layout or dynamic provider branches complete. The bootstrap is a
new dependency to trace explicitly, not a reason to silently change the 45
eager-context denominator or the frozen 399-candidate source inventory.

## Play presentation (DECLARED, 2026-11-03)

The client-owned playable renderer needs working original UI tooltips. These
rules apply to `profile.play`; C2-TOOLTIP-11 native timing, animation and pixel
parity remain unmeasured. Cold setters and non-play qualification retain their
existing contracts. This is presentation work, not a game/provider replacement.

- Select the frontmost eligible original control at the pointer, including
  non-button resource images. Respect popup/modal scope, clipping, draw ownership,
  hidden/dead controls and WorldAnchor visibility. A covering interactive control
  blocks tooltips behind it. Tooltip display never consumes a gameplay click.
- Honor the existing current/committed `GetTooltip1Seconds` value divided by100
  (the corpus conversion in C6-INPUT-04). Missing/invalid backing uses a declared
  0.5-second client default. Movement or target change restarts the delay.
- Invoke the registered callback with its original control handle. Reuse the
  registered type subtree or basic grid/label and original text/localization;
  never substitute fixture text. Current-target setters schedule refresh without
  recursive callback entry. Recheck lifetime and visibility after the callback.
- Render tooltip support above the normal UI through the shared draw path.
  Retain XML text wrapping; size the basic grid to its text. Position16 logical
  pixels from the pointer and clamp to the viewport. Bootstrap animation is held
  at its completed state; native animation equivalence is not claimed.
- Hide on pointer leave, focus loss, target destruction/hiding, modal replacement
  or lost world-anchor visibility. Recheck stationary targets after camera/layout
  changes before drawing; never leave stale text over a different map position.
- Focused selftests must cover text/type/callback display, active refresh,
  non-button targeting, overlay/clipping/cull exclusions, lifecycle cancellation
  and unchanged non-play behavior. Compilation and full required regression
  gates precede a fresh live original-UI tooltip acceptance.
