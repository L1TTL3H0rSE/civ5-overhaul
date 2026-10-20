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

## Q3. Map click: InGame ClickSelect reaches `UI.LocationSelect` (exe-native UI, no contract)

- **Route:** posted messages on the own HWND → HUD hit test (`UI::mouse`) → if no control consumes the message, the
  contexts' input handlers (`UI::input`). This is CP InGame.lua:320 `InputHandler`; in SELECTION mode, LButtonUp calls
  `ClickSelect` (InGame.lua:134).
  - `ClickSelect` calls `ProcessStrategicViewMouseClick()` (C6 provider, `click_consumed = false`), then
    `Map.GetPlot(UI.GetMouseOverHex())`, then `UI.LocationSelect(plot, ctrl, alt, shift)`.
- **`UI.LocationSelect` is an exe function. It is not in the DLL Lua (CvLuaGame/CvLuaUnit have none) and has no
  contract.** C5t serves only the C6f map-selection rule, which was accepted in C6f:
  - exactly one visible own unit on the plot → CL4 native selection (`civ5core_ui_select_unit`);
  - a stack, a city plot without a single unit, or a modifier → nothing changes, and the case is recorded as UNKNOWN in
    `c5t_location_select`.
- **Right button:** in SELECTION mode, InGame has no RButtonUp handler, so the Lua returns false. The release then goes
  to the engine's selection-list move: the head unit's one current legal offer to the hovered plot (`move_to`, the
  MISSION_MOVE_TO offer; else a single-step `move`). It is submitted through `LuaHost::coreCommand`, the path every
  HUD command takes. Nothing is submitted without exactly one offer.
- Needed (analyst): the native `UI.LocationSelect` semantics (stack order, city plot, modifiers, cycling), and the
  native right-button move rule (queueing with Shift, attack/embark targets).

## Q4. CL-запрос: move offers for a selected fortified or sleeping unit

- **Measured** (dev04, cl23, T133 idle after M4 T130–T132):
  - The map click selects warriors 1758 and 1002 and worker 1628 through InGame `ClickSelect` → `UI.LocationSelect` →
    CL4 (`up_handler` InGame, `result` selected).
  - With such a head, `civ5core_legal_commands` offers no `move` or `move_to` for it. It offers `wake` (and fortify,
    sleep and so on).
  - At T132 the awake head (worker, selected by End Turn) had 80 `move_to` and 5 `move` offers.
  - So the core offers moves only for the head-selected unit, and only when that unit has no fortify or sleep activity.
- **Client route meanwhile:** the original UnitPanel Wake button (COMMAND_WAKE, HUD path, `wake` command), then the map
  right-click `move_to`.
- **Request to the engine:** does the native selection-list move (right-click, MISSION_MOVE_TO) accept a fortified or
  sleeping head, waking it implicitly? If it does, the legal list should offer `move_to`/`move` for that head as well
  (VP `CvUnit::CanMoveOrAttackInto` / `CvGame::selectionListMove`). Please answer with a contract row.
