# C5u open questions (client track, Claude Code, Opus 5.5, 20 Oct 2026)

Engine requests are marked **CL-запрос** (the engine session greps for it; this file's mtime is the signal).

## Q1. C5t Q5 answered: the T134 TechTree stop was the client's (no engine request)

- **Census** (run d01/d02, cl24, `techCensus` in client/src/m3_input.cpp): TechTree's own locals are read through its
  CloseButton handler's upvalue chain (CloseTechTree → InitActivePlayerData → RefreshDisplay → RefreshDisplayOfSpecificTech)
  and compared per tech with the same reads through `Players[Game.GetActivePlayer()]`.
  - `g_activePlayer` is the active player (rawequal, id 0, team 0); `g_scienceEnabled` true; `gk_mode` true;
    `g_stealingTechTargetPlayer` nil; `GetNumFreeTechs` 0; `GetCurrentResearch` −1; popup type 11 (CHOOSETECH).
  - 82 techs: 14 HasTech, 3 CanResearch (Optics 12, Construction 15, Iron Working 20), 65 CanEverResearch only.
    The tree's reads equal the active-player reads for every tech.
  - **68 TechButtons carry the left-click callback** (3 available + 65 shift-clickable unavailable), as the Lua
    branch (TechTree.lua:329/335) prescribes. CL24's probe counted 82 because it counts after load-time registration
    plus its armed full refresh; the client's count matches RefreshDisplayOfSpecificTech exactly.
- **Cause:** `m2Ownership` (client/src/m2_draw.cpp) did not list `techtree.xml` as screen-HUD. The opened TechTree
  was therefore never drawn (`m2DrawIncluded` false; the T134 frame shows no tree) and `find()` rejected its clickable
  buttons as "ownership unresolved". The 12-entry rejection list was filled by the drawn-order researched buttons
  ("no click callback"), which hid the real reason in C5t.
- **Fix:** `techtree.xml` and `eventchoicepopupcity.xml` (the T139 chooser, same omission) are screen-HUD owned.

## Q2. The T134 TechButton click inside the returned choice: the engine's own `Network.SendResearch` (no request)

- With the TechTree drawn (Q1), m4a (cl24) clicked the Optics TechButton (`TechSelected` → `Network.SendResearch`) and
  stopped: "submit is unavailable inside a pending response handler". The client's `Network.SendResearch` provider
  submitted a plain command, which the core refuses inside the response transaction.
- CONTRACT row 55 (CL24) stages the click through the engine's CL9 `Network.SendResearch` (host/core
  lua_bridge_choices.cpp `cl9Network`). The client now hands the call to that function when the returned decision is a
  mandatory choice (client/src/loaded.cpp), as it already does for `SendUpdateCityCitizens` (row 30). Outside a
  returned choice the CL3 legal-command path is unchanged.
- m4b (cl24): `m4-T134-3-research` → TechButton void1 12 (Optics) → one `research_choice`, outcome ok (choice response 6);
  M4 continues: T135 production, T136, T137 production.

## Q3. CL-запрос: `UI.SelectCity` in the returned production choice (CityView.lua:1189) stops M4 at T138

- **Measured** (m4b, cl24, T138): the production notification opens CityView; the client clicks the first original list
  item (Button void 0/132). EUI CityView.lua:1178 `g_SelectionListCallBacks.Button[Mouse.eLClick]` runs
  `handleBuildOrder` and then, because the popup was CHOOSEPRODUCTION (`g_isButtonPopupChooseProduction`) and another
  own city has an empty order queue, calls `UI.SelectCity(cityX)` and `UI.LookAtSelectionPlot()` (1187–1190).
- `UI.SelectCity` has no provider: the client's native-UI entry fails with "CL-C4G-UI-SELECTION: provider unavailable
  for UI.SelectCity (C4-NATIVEUI-10)", the original handler fails, and the C5b click check stops M4 ("C5b original Lua
  handler failed"). C4-NATIVEUI-10 requires forwarding selection to the shared core; neither cl24 nor cl25 installs
  `UI.SelectCity` (the CL9 window admits `DoSelectCityAtPlot`, not `SelectCity`). The client does not invent it.
- **CL-запрос:** admit `UI.SelectCity(city)` for an own, non-puppet city inside the returned production choice
  (the answer transaction, after the staged `production_push`), with the native effect (head-selected city = that city,
  the city screen follows it, as `DoSelectCityAtPlot`), and measure it on this T138 path: the second city's
  CHOOSEPRODUCTION then answers through the same CityView list. Also `UI.LookAtSelectionPlot` in that window (the client
  records camera requests as NOT RUN). Please answer with a contract row.
- **Consequence on cl24:** M4 = 8/10 (T130–T137 answered, T134 TechTree included); T138–T140 (T139 city event, (7,12)
  Back), the T140 save, both reloads and the repeat pair are NOT RUN on the T140 path.

## Q4. cl25 (rows 57/58) on the client's path: map → command YES, no stale world inside decisions (no request)

- **Bundle cl25** (E:\civ5-bundles\cl25, SHA256SUMS 17/17, 0 failures, civ5core64 `ed4fb2a2…`), run w25:
  `--m2 --m2-resume --m3 --sv-camera`, M4 7 turns (T130–T136 answered, T134 TechTree included), idle T137.
- **Map → command (row 57): YES.** At T137 the map click selects fortified warrior 1758 on (67,31) through InGame
  `ClickSelect` → `UI.LocationSelect`. The core now offers 5 path commands for it before any wake (`moves_before_wake`
  true; C5t's Wake route is not taken). The right release over (67,30) submits the one `move` offer → outcome ok; the
  unit is on (67,30) afterwards. Frames `c5t-map-before/selected/moved`.
- **Snapshots inside returned decisions (row 58): `stale_in_decision` removed for cl25+.** The client reads the
  bundle ABI from its prepared profile (`core.abi` "CL25 bundle…"); from CL25 the team-knowledge snapshot is re-read
  once on entering a returned decision (key = 2 × commands + 1). w25: 44 world frames, **0 stale**, 29 drawn from a
  snapshot taken inside the decision, 0 snapshot errors; R129 `b45766e9…` and H130 `a0c26a88…` unchanged (the reads do
  not move state), audit C5b 0. On cl24 and older the old rule stays (stale, named).
- **Save at T137** through GameMenu → SaveMenu: PASS ("C5q T137 32524", c5rt `721c2674…`). Reload: see the status.

## Q5. Stage 3 camera input (item 4): runtime response still NOT RUN

- CP InGame.lua's edge controls `ScrollTop/Bottom/Left/Right` send
  `Events.SerialEventCameraStartMoving{Forward,Back,Left,Right}` / `StopMoving*`.
  The earlier inference that arrows must be EXE-only because InGame has no handler was incomplete:
  installed VP WorldView.lua has arrow handlers. The accepted `owner-nine-active` VFS profile derives this
  WorldView source as its winner; effective original-game loading and delivery still need runtime evidence.
- No calibrated contract gives strategic pan speed per frame or zoom steps in render mode 2. C6n measures
  one 3D camera state only. C5u did not run the input experiment.

### Analytical update, 20 October: producers and static dependency established

- Independent source review connects the eight edge start/stop events to direction state on the main-view
  controller, its frame update, and strategic refresh. These callbacks carry direction state, not a speed.
  Native movement depends on actual camera height, movement gain and frame delta. Target and actual pose
  can differ, so clearing a direction does not prove an immediate visual stop.
- In WorldView's default arrow KeyDown path, each key first stops its opposite direction, then starts its
  own. KeyUp stops its own direction; it does not restore an opposite key still physically held. This is
  conditional on delivery to that handler. Interface-mode handlers have precedence; a false return from
  one does not invoke the default handler inside WorldView.
- WorldView also registers a separate `Events.KeyUpEvent` listener with no local mode/focus guard.
  Its global delivery order, repeat behavior and interaction with consuming UI remain unqualified.
- The identified native wheel path reads the signed high word of the delivered message: negative selects
  CameraOut, zero/positive CameraIn, with event magnitude 1.0. This is a guarded local rule, not a physical
  notch-to-zoom calibration. Its mode-2 branch can also refresh and recenter the strategic camera;
  direct zoom-event injection does not exercise that complete wheel path. Actual branch flags, cached
  cursor coordinates, subscriber execution and visible response still need a qualified trace.
- Actual mode-2 pose, gain, time units, zoom parameters, calibration and refreshed consumer state remain
  unmeasured. Do not use the C6n mode-1 sample for these values.
- **C5w handoff:** retain C5v's explicitly declared constants. This result supplies no replacement numerical
  calibration, client integration or visual acceptance. Next: a qualified mode-2 delivery → controller →
  refreshed strategic consumer → screen-anchor trace, preserving loaded-source identity and UI consumption.
  Successful G0 height-input capture is not a prerequisite; a working owned game session is a separate dependency.
