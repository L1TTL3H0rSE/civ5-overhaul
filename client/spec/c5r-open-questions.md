# C5r open questions (IMPLEMENTER 14a, Claude Code, 19 October 2026)

Client track on cl20: wiring of CL20 rows 29/30, the dev06 exit 78, the C5q results on cl20, and a dry run of the
M4 controls for the states the engine passed in CL20. Measurements are in `stand/evidence/c5r-m4.json`. C5q's
questions stay in `client/spec/c5q-open-questions.md`.

## Q1. Exit 78 at T132 on cl20 (C5q dev06, reproduced in C5r dev01): engine, `ICvUserInterface::GetSelectedUnits`

- **Cause:** the core's own `r1_unsupported` (host/r1_journal.cpp:157) calls `TerminateProcess(…, 78)` on the
  unimplemented exe UI method `ui.GetSelectedUnits` (run/calls.jsonl, last line:
  `{"event":"unsupported","symbol":"ui.GetSelectedUnits","args":[]}`).
- **Path:**
  - T132 idle, `ENDTURN_BLOCKING_UNITS`, so the original End Turn button (step `m4-T132-0-select`) selects the next unit.
  - That is worker 1628, and CP InGame's selection listener runs.
  - `UI.CanSelectionListWork()` (InGame.lua:995) now returns **true** (CL20 row 32).
  - So InGame calls `player:GetRecommendedWorkerPlots()` (InGame.lua:997).
  - The DLL (`CvLuaPlayer::lGetRecommendedWorkerPlots`) enumerates `GC.GetEngineUserInterface()->GetSelectedUnits()`,
    and the process ends.
  - Last client trace: m2-core-calls.jsonl `core enter GetRecommendedWorkerPlots`, InGame line 997, no return.
- **Why only on cl20:** on cl19 `CanSelectionListWork` refused, so line 997 was never reached. CL20's probe drove M4
  without the InGame context, so it never selected a worker through the HUD. `GetRecommendedFoundCityPlots`
  (InGame.lua:1014, a settler, `CanSelectionListFound`) uses the same enumerator. CL20's T136 settler 3531 would hit
  it next.
- **Request (engine, CL21/CL22):** implement `ICvUserInterface::GetSelectedUnits` over the engine selection list,
  under the same rule as row 32 (at most the head unit). Otherwise the client cannot select a worker or settler
  through the original HUD. The client has no legitimate workaround: it cannot skip InGame's listener or answer
  the read itself.
- **Effect on C5r:** M4 on cl20 stops at T132, the first worker selection: T130 and T131 are complete. Save and
  reload were run at T132, the last reached state.

## Q2. Rows 29 and 30: why C5q's row-29 install did not take effect, and the fix

- **Row 29:** C5q installed `civ5core_lua_install_core_busy` on the root before any context. The copied core
  globals then held the engine's `IsGameCoreBusy`. But `LuaHost::nativeEnvironment` (m2_surface.cpp) runs after
  that copy and re-registers every native-surface `Globals` function, `Globals.IsGameCoreBusy` included, as the
  client's constant closure. That closure won.
  - Fix (b00ee00): a native-surface global that the core installed on the root is not re-registered.
  - dev01: NotificationPanel 1403 no longer appears in the C5b audit.
- **Row 30:** the client's `Network` provider table resolved `SendUpdateCityCitizens` through its `__index` and
  ended in "provider unavailable". The engine's binding lives on the root `Network` table (installed with the CL9
  choices).
  - Fix (b00ee00): when the client builds its `Network` table with a core attached, it copies the root's
    `SendUpdateCityCitizens` into it. The engine function is called directly, with no client stand-in.
  - dev01: the R129 CityView enter submits `1 6 129 human_active 0 1174 city_update_citizens -1 -1 -` → ok, then
    `production_push 1 4 BUILDING_LIBRARY` at sequence 7. Both match CL20's probe.
- **C5b audit on cl20: 4 → 1.** What remains is the UnitPanel update (handler 1988) refused in the T130 returned
  choice ("CL8 operation refused during a mandatory human choice"). That is engine work (CL21).

## Q3. Dry run of the M4 controls for the states CL20's engine passed (T133–T139); not reachable on cl20 (Q1)

No engine delivery. For each state: the installed context and control, its Lua handler, and the command it stages.
Controls are wired in the client as of 5ff4f3b.

| CL20 turn / state | Context, control | Installed handler (source line) | Command |
|---|---|---|---|
| T133 player 14 state 13 / T131 state 28 | DiscussionDialog `Button1` | VP DiscussionDialog.lua:1050 → `OnButton1` (897) | `diplomacy_choice P 1` (R11 Sorry / R6) |
| T139 player 7 state 12 | DiscussionDialog `BackButton` | VP DiscussionDialog.lua:794 → `OnBack` (783) | `diplomacy_choice 7 0` |
| T133 player 18 state 4 | DiploTrade `CancelButton` (TXT_KEY_DIPLO_REFUSE) | EUI TradeLogic.lua:614 → `OnBack` (517) | `diplomacy_choice 18 0` (CL14 Refuse) |
| T134 research, blocking 1 | EUI TechTree `TechButton` (first researchable) | TechTree.lua:397/584 → `TechSelected` (202) → `Network_SendResearch` captured at 54 | `research_choice 0 -1 TECH_…` |
| T136 / T138 production, blocking 2 | EUI CityView production list item | CityView.lua:1132 `doCityPushOrder` (1088) → `Game.CityPushOrder` | `production_push 1 4 …` |
| T139 city event, blocking 26 | CP EventChoicePopupCity (BUTTONPOPUP_MODDER_8) `Button`, then `ConfirmButton` | EventChoicePopupCity.lua:126 (select, no command), 218 → `CommitItems` (174) → `city:DoCityEventChoice` (184) | `city_event_choice CITY …` |

- **Returned vs idle choice:** a returned mandatory choice now routes by the reply's `blocking_type`.
  - 1 and 26 activate the player's blocking notification in the original NotificationPanel, then the chooser opens.
  - 2 keeps the production path.
  - An idle blocking 26 is activated through End Turn, the same as production and research.
- **Not exercised:** the research chooser (C5q) and the city-event chooser (C5r) still have not met a real
  `research_choice` or `city_event_choice`. Both lie beyond the T132 stop.
- **Also blocked:** T132's worker Sleep (C5q's original UnitPanel Sleep → `sleep`) is never reached, because the
  selection itself ends the process (Q1).

## Q4. Save, reload and repeat at T132 on cl20: notes

- **Save point:** dev02's T132 save point drew TopPanel T131. The last answer had returned the turn, and no idle
  frame was drawn before SaveMenu; the engine HUD was already T132.
  - Fix (97747cf): one idle frame before the save, as every M4 step starts.
  - dev03: TopPanel shows "Turn: 132 700 BC".
  - Save point = fresh load = same-process reload. observation, ui, hud and 15/15 hash-bound journals are equal;
    hud_controls differ only in `CurrentTime`.
- **Save name:** the name typed into SaveMenu keeps C5q's label ("C5q T132 …"). It is cosmetic and the hashes are
  in the evidence.
- **Autosave banner:** during the save, the M3 process shows the client banner "Save/load failed: native autosave
  request delivery was not enabled before load". The turn-start autosave request is refused because the M3 profile
  is not a private generation (C7d rule, host/core/private_services.cpp:202). The manual save is unaffected.
  This is unchanged since C7d. Whether M3 runs should enable autosave requests is a policy question, not a cl20 one.
- **Repeat dev03 = dev04:**
  - R129 `b45766e9…` and H130 `a0c26a88…` are equal, and equal to C5q's and C5o's.
  - All 18 checkpoints and the commands are equal. Live refusals 4/4 PASS.
  - The T132 save checkpoints are equal (`CurrentTime` only).
  - Frame PNGs are not byte-equal; the TopPanel clock differs.

## Q5. cl21 (landed in E:\civ5-bundles at 19:44; SHA256SUMS 17/17)

- **Not used.** Its README (CL21, rows 35–47) has no fix for the leader FIFO (C5q Q1, planned for CL22) and does
  not implement `GetSelectedUnits` (Q1 here). M4 to T140 is NOT RUN.
- **Next client run on cl21:** row 45 admits UnitPanel 1988, so the audit should reach 0. That is not measured
  here.
- **Row 35 replaces row 32.** It is still true for worker 1628, so the T132 exit 78 is expected on cl21 too.
