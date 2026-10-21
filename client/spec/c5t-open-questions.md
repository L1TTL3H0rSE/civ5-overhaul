# C5t open questions (client track, Claude Code, Opus 5.5, 20 Oct 2026)

Engine requests are marked **CL-запрос** (the engine session greps for it; this file's mtime is the signal).

## Q1. Stage 3: the strategic view is the world of the live M3/M4 session

- **Switch:** `client.exe --m2 --m2-resume --m3 --sv-camera <camera>` (dev runner token `world`). Without `--sv-camera`
  the M3 path is unchanged.
- **Camera:** the declared C6c test camera `C6c-declared-C6b-camera-v1` (pan 14669/16448, zoom 1, 3834×2120), copied
  with `show_city_banners = true`. The second strategic flag has no known native producer (C6f), so it stays an explicit,
  declared input. No restored native camera is claimed.
- **View entry:** after the InGame contexts are initialised and before the M3 resume, the client makes the player's
  strategic-view toggle (`ToggleStrategicView`, the `--sv` entry). Render mode 2 is delivered to the original listeners
  through `GameViewTypeChanged` and `StrategicViewStateChanged`.
- **Frames:** every M3/M4 frame (`m3-frame-*`, `m4-frame-*`, `c5t-map-*`) draws the C6f scene first, then the original
  HUD on top.
  - The scene comes from a fresh team-knowledge snapshot (`sv_snapshot.lua`, no fog leak) after every submitted
    command.
  - Inside a returned decision (diplomacy, mandatory choice), the CL8 core refuses Map reads (C5s Q5 rows 4/6/7). There
    the last snapshot is drawn and the frame row says `stale_in_decision: true`.
- **Projection of world anchors:** the C4l strategic branch ignores world Z. So in render mode 2 every WorldAnchor with
  numeric world X/Y is projected every frame, and its unresolved Z (decision 130) is kept and marked
  `z_unresolved_ignored_in_strategic`.
  - The formula is C6-CAMERA-04: scale = (world0−world1)/(art0−art1), offset = world0−scale·art0. The paired samples
    are the C6 artwork centres and C6h world X/Y of plots (0,0) and (1,1). These are the artwork samples of the
    C6-CAMERA calibration vectors.
  - The current pan, zoom and viewport are applied, with no wrap (owner map) and extents 0.
  - Anchors still in render mode 1 (3D) are untouched: their Z stays unresolved and they are not drawn.

## Q2. Banner placement in the strategic view: the native calibration pairing (analyst question, not an engine request)

- The CAMERA-04 formula is BINARY. **The world values the native strategic start-up pairs with its two artwork samples
  (B6 in c6j-height.md) are UNKNOWN.** C5t pairs them with the C6h world X/Y of the same two plots.
- Consequences:
  - A banner whose world position is GridToWorld of its city plot lands exactly on that plot's artwork centre, which is
    where the city base is drawn.
  - Any X/Y offset the original Lua adds to the world position is carried through the same affine map.
  - Pixel-exact placement against the original strategic view is NOT claimed.
- Needed (analyst, §9b): the native pairing (which world samples the strategic start-up calibrates with) and a measured
  strategic frame with banners at a known camera.

## Q3. Map click: InGame ClickSelect reaches `UI.LocationSelect` (bounded source answer below)

- **Route:** posted messages on the own HWND → HUD hit test (`UI::mouse`) → if no control consumes the message, the
  contexts' input handlers (`UI::input`). This is CP InGame.lua:320 `InputHandler`; in SELECTION mode, LButtonUp calls
  `ClickSelect` (InGame.lua:134).
  - `ClickSelect` calls `ProcessStrategicViewMouseClick()` (C6 provider, `click_consumed = false`), then
    `Map.GetPlot(UI.GetMouseOverHex())`, then `UI.LocationSelect(plot, ctrl, alt, shift)`.
- **`UI.LocationSelect` is an exe function. It is not in the DLL Lua (CvLuaGame/CvLuaUnit have none) and has no
  complete runtime contract.** C5t serves only the C6f map-selection rule, which was accepted in C6f:
  - exactly one visible own unit on the plot → CL4 native selection (`civ5core_ui_select_unit`);
  - a stack, a city plot without a single unit, or a modifier → nothing changes, and the case is recorded as UNKNOWN in
    `c5t_location_select`.
- **Right button:** the current client has a bounded `coreCommand` fallback for an unhandled release: one legal
  `move_to` offer for the head/target, else one `move`. This is not established as the original engine rule. VP WorldView
  already owns a right-release handler (C6-INPUT-07); its current reachability and provider boundary are corrected below.
- The bounded source answers below distinguish left selection, the existing right-release producer and its consumer.
  Stack/modifier selection, actual plain/Shift right-click integration and visual acceptance remain open.

### Analyst answer, 20 October: source mechanism and concrete provider boundary

Current implementation is still the accepted C6f fallback: one visible own unit can be selected through CL4; ambiguous stacks, modifiers and unsupported paths retain an explicit UNKNOWN/refusal. That fallback is not the original stack-selection rule.

New bounded source evidence establishes the ordinary native sequence. With the city screen down and the special mode/hover override inactive, the handler first calls `CyclePlotUnits(plot,true,false,-1)`, then `UpdateCenterUnit()`, then reads `GetCenterUnit()`. Outside the minor-city popup branch, only an own center unit becomes the candidate. A current head with a different two-field ID causes a list clear; a null or equal head causes another cycle and a transient no-cycle flag. Both paths then call `SelectGroup(candidate,false,ctrl,alt)` using the retained candidate. The group adapter clears that transient flag before forwarding to the core. Shift is read by the Lua wrapper but not used by this handler. The wrapper returns one Boolean; false does not guarantee absence of earlier cycling, popup or camera effects.

Public SDK source supplies the downstream meaning: cycle uses native plot linked-list order and starts from an already selected node; without one it returns false. Ctrl selects eligible own units of the candidate's type; Alt selects eligible own units across types and takes precedence over Ctrl. Movement and simultaneous-turn eligibility still apply to group selection. Center-unit refresh depends on real selection, visibility and graphics-initialized state; a sorted client snapshot cannot substitute for it. These SDK bodies are pinned source, not a fresh installed-DLL/runtime qualification.

City clicks remain layered. An already-open native city screen plus a clicked own city takes the city-helper route; its handled Boolean does not prove a new screen opened. Separately, CP `InGame.ClickSelect` already applies its own-city `GetBestDefender`/`UI.SelectUnit` fallback after `LocationSelect` when no selected unit is on that plot. That fallback has no modifier guard and must not be duplicated or replaced with automatic open-city behavior.

**Next CL boundary:** implement the required UI callback modes and ordered selection-list state together with the shared-core click operation. A new forwarding export alone is insufficient: current `host/host.cpp` stores one selected owner/unit pair and rejects the exact downstream no-modifier tuple `selectUnit(candidate,true,false,true)` because `sound=true`; Ctrl/Alt reaches `InsertIntoSelectionList(unit,true,false,true,false,true)`, rejected for `group=true`/`minimal=true`. `host/stubs.h` also leaves UI `selectGroup` unsupported, while `host/core/lua_bridge_adapters.h` enumerates at most one selected unit and delegates `selectUnit` to that rejecting callback. The implementation must retain the real candidate, selected identities, native node order and eligibility, and provide consistent list readback. Keep unsupported modes guarded until those concrete callbacks and state are implemented; the current C6f fallback remains unchanged.

**Still open:** active special mode/hover override; current provider/center/graphics state; city-helper eligibility and popup delivery; synchronization of Lua/native city-screen state; actual effective Lua/input delivery; repeated-stack/modifier/city runtime behavior through real mouse clicks. Keep unsupported guards explicit. The evidence does not close all A04, does not address right-click orders, and does not turn source-level parity into original-client runtime acceptance.

### Analyst correction, 21 October: right-release producer and actual C5z reachability

The absence of SELECTION RButtonUp in CP InGame does not establish an EXE fallback. Reuse accepted [C6-INPUT-07](contracts/C6-INPUT.md): VP WorldView registers MovementRButtonUp for SELECTION and MOVE_TO. In the qualified ordinary single-head branch, plain input calls Game.SelectionListMove(plot,alt,shift,ctrl); Shift without Ctrl sends SelectionListGameNetMessage(PUSH_MISSION,MOVE_TO,x,y,0,false,true). Earlier branches include own-plot cancellation, camera/eat-next-up guards, air/combat targets and war confirmation. A nil return can follow intentional suppression or side effects; it is not permission to submit another move. [C6-INPUT-10](contracts/C6-INPUT.md) still limits original-client effective input priority.

**Captured consumer loading/delivery, not right-click acceptance:** own-client C5z run game-20261021-141111 selects the pinned VP WorldView, completes its Lua, shows its context and ancestors visible, and registers its input handler. The captured trace contains 18 left-down and 18 left-up calls to that handler. It contains no WorldView right-release call and no call named SelectionListMove/SelectionListGameNetMessage. The readback retained matched records and stable whole-file hashes; the original run directory was no longer available during independent review, so a second whole-trace replay was not possible. Those observations qualify only the captured run and journal coverage; they do not establish a broken or absent right-click binding. No new client or original-game run was performed for this analysis.

**Current provider routes already differ.** Both Game.SelectionList functions remain registered native functions in C5z. The inspected idle bridge permits them and the host forwards Shift to ResponsePushMission. Therefore a missing binding or missing append transport is not established. Registration and forwarding do not qualify command admission: C6-INPUT-07's accepted command map and guards for unsupported branches remain required. The existing coreCommand fallback instead chooses one legal move_to/move and replaces the queue; its admission/effect checks require an ordinary move. Do not apply those fallback constraints to the native route or add a second append binding before measuring the existing path. The inspected SDK route uses the current head, so a complete ordered selection list is not a prerequisite for this bounded single-head result. Swap and script-hook branches still need their own qualification.

**Consumer admission and effects remain unqualified.** The direct native route bypasses coreCommand's legal-offer, sequence and effect receipt, leaving an explicit admission/accounting gap. A nonfatal Lua callback error currently becomes a null result, which the map dispatcher can treat as unhandled and follow with its fallback; the source also contains intentional nil guards. Separately, the live loop refreshes core UI and callbacks after input, but the world snapshot cache key depends on recorded command count and pending state; a direct native SelectionList mutation need not change either. This can leave the scene using the previous snapshot until another key change. These are source-derived risks, not observed failed clicks or stale frames.

**Next client/CL acceptance:** use the existing WorldView path on an idle, single own non-busy, non-automated, non-air head and a distinct visible noncombat, non-swap target, excluding the trade-home alternative and earlier suppression branches. Retain the exact modifier tuple, handler completion/diagnostic, native call/return, native queue before/after and refreshed world snapshot/frame. Compare plain replacement with Shift append for both an empty and a nonempty queue; preserve entry order/target/flags and account for command sequence/events. Append need not move immediately, even with an initially empty queue. Use the existing CL5 queue readback; do not infer success from a Boolean return, an immediate move or a checker alone. Verify no second fallback after a handled operation, intentional suppression or failed handler. Keep wrong-owner/busy/invalid target and returned-decision refusal boundaries; attack/war confirmation and embark remain separately qualified. Real right-click integration and visual waypoints are **NOT RUN** in this packet. The next result is this end-to-end probe, not another general input contract.

## Q4. CL-запрос: move offers for a selected fortified or sleeping unit

- **Measured** (dev04, cl23, T133 idle after M4 T130–T132):
  - The map click selects warriors 1758 and 1002 and worker 1628 through InGame `ClickSelect` → `UI.LocationSelect` →
    CL4 (`up_handler` InGame, `result` selected).
  - With such a head, `civ5core_legal_commands` offers no `move` or `move_to` for it. It offers `wake` (and fortify,
    sleep and so on).
  - At T132 the awake head (worker, selected by End Turn) had 80 `move_to` and 5 `move` offers.
  - So the core offers moves only for the head-selected unit, and only when that unit has no fortify or sleep activity.
- **Client route tried:** the original UnitPanel Wake button (COMMAND_WAKE = action 433), then the map right-click
  `move_to`. **It does not exist.**
  - m4b (cl24, T133): for each map-selected head, the VP/EUI UnitPanel draws its UnitActionButtons, but none has void1 433.
    The warriors show 243, 267, 278, 285, 307, 331, 465, 527 and 629; the worker shows 283, 481, 526, 544, 278, 285,
    333 and 629.
  - So there is no original UI path that wakes such a head before a move. The map move waits for the engine rule.
- **Answered by CL24 (CONTRACT row 57, design, NOT RUN):** `civ5core_legal_commands` offers path commands only when
  `ReadyToSelect`, which requires an awake unit. Natively, `MISSION_MOVE_TO` wakes the unit implicitly. The proposed rule
  offers `move_to`/`move` for an own unit that is awake, sleeping, fortified or on alert. **CL-запрос: implement and
  measure row 57.** The client then needs no change: its right-click takes the `move_to` offer.
- **Request to the engine:** does the native selection-list move (right-click, MISSION_MOVE_TO) accept a fortified or
  sleeping head, waking it implicitly? If it does, the legal list should offer `move_to`/`move` for that head as well
  (VP `CvUnit::CanMoveOrAttackInto` / `CvGame::selectionListMove`). Please answer with a contract row.

## Q5. cl24: M4 still stops at T134, now on the client side (TechTree clickability)

- **Bundle cl24** (E:\civ5-bundles\cl24, SHA256SUMS 0 failures, civ5core64 `3348ee8d…`; CONTRACT row 55 admits the EUI
  TechTree chain in the T134 window). Run m4a (`CIV5_C5O_M4_TURNS=10`):
  - T130–T133 pass as on cl23, and R129/H130 are equal to C5s.
  - At T134 the Tech notification 333 → `notification_activate 333` ok → TechTree is queued (`InGame/TechTree`).
  - Its `SerialEventGameMessagePopup` handler (TechTree.lua:668) **completes with no refusal and no listener error**.
    This was the C5s stop, and it is gone.
- **New stop:** `find("techtree.xml", "TechButton")` returns 0 rendered, enabled buttons with a left-click callback.
  Every candidate in the bounded diagnostic is "no click callback", so `chooseResearch` is UNANSWERABLE.
- **Measured (m4b, init):** `GameOptionTypes.GAMEOPTION_NO_SCIENCE = 17` and `Game.IsOption(17) = false`.
  - So `g_scienceEnabled` (TechTree.lua:63) is true, and AddTechButton registers `Mouse.eLClick` at load (TechTree.lua:584).
  - The callbacks are therefore removed later: `RefreshDisplayOfSpecificTech` (TechTree.lua:401–405) calls
    `ClearCallback(Mouse.eLClick)` whenever `isClickable` is false.
  - In the T134 refresh even the available techs evaluate as not clickable. Their branch needs `g_activePlayer:CanResearch`
    (TechTree.lua:239/329) or `CanEverResearch` (335) to be true.
  - CL24's probe counted 82 clickable buttons on the same path, so the difference is on the client side. Candidates:
    the `g_activePlayer` captured by the client's TechTree environment, or the order of the refresh relative to the
    popup in the returned window.
- **Next (client, not yet an engine request):** record, inside the T134 window, per TechButton:
  - `HasTech`, `GetNumFreeTechs`, `GetCurrentResearch`, `CanResearch` and `CanEverResearch`, as seen from the TechTree
    context's own environment;
  - the order of RefreshDisplay calls (popup 668, ResearchDirty 737).
  Then fix the client, or file a CL-запрос if a core read differs from CL24's probe.
- **Consequence:** on cl24, M4 = 4/10 (T130–T133 answered, T134 stops). T135–T140 (T136/T138 production, T139 city
  event, (7,12) Back), the T140 save, both reloads and the repeat pair are NOT RUN.
