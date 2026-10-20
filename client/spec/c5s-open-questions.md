# C5s open questions (IMPLEMENTER 14a, Claude Code, 20 October 2026)

Client track on cl22 (`E:\civ5-bundles\cl22`, SHA256SUMS 17/17, civ5core64 `cbdb95e9…`): wiring of CONTRACT rows
48–50, M4 from T130 through the original UI, and the start of stage 3 (world-anchored controls). Measurements are in
`stand/evidence/c5s-m4.json`; previews (1917×1060) in `host/work/astra/20261020-c5s` (E:). Earlier questions stay in
`client/spec/c5r-open-questions.md`.

## Q1. Row 48: the reply window in the client — wired, measured

- After an answer the client drains both engine streams once (the drain the continuation already used, now shared).
  A `CL22.LeaderReplyOpened(player, count)` row in `civ5core_ui_drain_callbacks` opens the window.
- Delivery: `civ5core_lua_dispatch_pending` with the client's `Events.AILeaderMessage` dispatcher, one entry per call,
  until it returns 0. The original VP DiscussionDialog `LeaderMessageHandler` shows the reply.
- Close: the original DiscussionDialog `BackButton` is clicked (posted input). Its `OnBack` runs as a plain Lua call,
  not inside `civ5core_lua_pending_response`, and its `UI.RequestLeaveLeader` closes the window in the engine. The
  click carries no command stamp, because the window's legal phase is `initial` with 0 commands. Then the turn continues
  through `civ5core_end_turn_interactive`.
- Measured (dev02–dev06, five runs): T131 Venice state 28 → DiscussionDialog Button1 → `diplomacy_choice 16 1` →
  `LeaderReplyOpened(16, 1)` → dispatch `[1, 0]` → the dialog shows LeaderSpeech "Fantastic.", with BackButton visible
  and Button1 hidden (preview `m3-preview-m4-T131-1-reply`) → Back → `LeaderReplyClosed(16, "RequestLeaveLeader")`
  and `CL8.LeavingLeaderViewMode` → continuation → T132.
- T133 Button1 (player 14, state 13) and TradeLogic Cancel (player 18, state 4) opened no reply window. Both are answered
  through the ordinary CL8 path.

## Q2. Row 50 (GetSelectedUnits) and row 49 (InfoAddict)

- **Exit 78 at T132 is closed.** T132's End Turn selects worker 1628, and InGame.lua:997 calls
  `GetRecommendedWorkerPlots`, which returns a table. InGame then highlights (66,38) through `ToHexFromGrid` and
  `Events.GenericWorldAnchor` (1003/1005), the same plot CL22 measured. The worker gets the original Sleep, and the
  turn ends.
- **C5b audit on cl22: 0** in every run (dev01–dev06: `path_failures` 0, status PASS). UnitPanel 1988 (CL21 row 45)
  is gone.
- InfoAddict in the returned choice causes no audit entry. Its next read is outside row 49: HistoricalPanel
  `ActivePlayerTurnStart` → InfoAddictLib.lua:350 `Game.GetTurnYear`, which is refused (CL request 3 below).

## Q3. Client fixes on the way to T134

1. **A continuation's blocking type routes the chooser.** In dev02, T134's research choice came back from the T133
   continuation. `m3ContinueTurn` did not carry the `blocking_type` (only the End Turn command reply did), so the
   production chooser was picked. Fixed: one line in `m3ContinueTurn`.
2. **A mandatory choice returned by a continuation gets the copied callbacks first.** This is the C5j R129 rule:
   `pumpCoreCallbacks(false)`, then a drawn frame (`-returned`).
   - In dev03, the T134 Tech notification 333 had not been built yet.
   - In dev04, it was built but not drawn yet.
3. **`PopupPriority.InGameUtmost = 62`** (from `client/spec/c7c-popup-data.json`). In dev05, EUI TechTree.lua:702
   `UIManager:QueuePopup(ContextPtr, PopupPriority_InGameUtmost)` got nil.
   - The client loads only 5 values of that table (InGameMenu, SaveMenu, LoadMenu, SaveMapMenu, InGameUtmost). The
     rest (SocialPolicy, GenericPopup, …) are still nil, so later choosers may stop the same way. Loading the whole
     table is the next client step.

## Q4. M4 stop at T134: engine (TechTree display in the returned research choice)

- dev06 (exe `ac8b5f7d…`): T134's returned research choice → the original NotificationPanel Tech button (333) →
  `notification_activate 333` ok → the popup `BUTTONPOPUP_CHOOSETECH` reaches EUI TechTree. TechTree is queued
  (popups `["InGame/TechTree"]`).
- Its `SerialEventGameMessagePopup` handler (TechTree.lua 668) stops at TechButtonInclude.lua:154:
  `pPlayer:GetCivilizationBuilding(eCheckBuildingClass)` → "CL8 operation refused during a mandatory human choice".
- As a result, no TechButton gets its click callback (12 candidates, "no click callback"), and no research choice can
  be made through the original UI. The client has no legitimate way around it.
- M4 therefore reaches T134. T130–T133 are answered through the original controls: the evidence counter
  `turns_completed` is 3, because the T133 entry holds the T134 return.
- CL22's probe passed T134 through the installed button bodies, not through TechTree's display listener. That is why
  the probe did not meet this read.

## Q5. CL requests (engine refusals the client meets; none is a client defect)

All refusals happen in the returned mandatory choice (T130/T134 windows) and read "CL8 operation refused during a
mandatory human choice". None of them is in the C5b audit except the T134 one, which stops M4.

| # | Where (installed source) | Refused call | Turn / event | Effect |
|---|---|---|---|---|
| 1 | TechButtonInclude.lua:154 (TechTree display) | `Player.GetCivilizationBuilding` (next reads of the chain unmeasured) | T134 `SerialEventGameMessagePopup` CHOOSETECH | **blocks M4** (Q4) |
| 2 | TechButtonInclude.lua:381 (TechPanel) | `Player.GetSpecificUnitType` | T130 `SerialEventGameDataDirty` | listener fails |
| 3 | InfoAddictLib.lua:350 (HistoricalPanel) | `Game.GetTurnYear` (CL22 §2) | `ActivePlayerTurnStart` | listener fails |
| 4 | CityBannerManager.lua:1833 and :981 | `Map.GetPlotByIndex` | `ActivePlayerTurnStart`; T130 banner refresh | 1 failure each |
| 5 | CultureOverview.lua:1796 | inside `SelectOthersWork` (not attributed further) | `SerialEventGreatWorksScreenDirty` | listener fails |
| 6 | PlotHelpManager.lua:1225 | `Map.GetPlot(UI.GetMouseOverHex())` | T130 | 2 failures |
| 7 | YieldIconManager.lua:523 / :552 | `Map.GetPlot` / `Map.PlotXYWithRangeCheck` | T130 | listener fails |
| 8 | CityView.lua:1865 | `Plot.IsVisibleEnemyUnit` | T130 | listener fails |
| 9 | Destination.lua:59 (CP) | `Unit.LastMissionPlot` | T130 | listener fails |
| 10 | Squads.lua:438 (Squads for VP) | `Unit.GetSquadNumber` | T130 | listener fails |

Pre-existing listener limits outside this list are unchanged since C5o:
- StagingRoom `CL-C4G-SESSION` (session presence provider), 15–25 per turn.
- TurnProcessing's initial animation state.
- CivRelationsPanel `SetColor` receiver `Line`.

## Q6. Stage 3: projection for world-anchored controls (C6n camera fixture)

- **M3/M4 path** (dev01, dev02, dev06): the original CityBannerManager creates the banners. There are 3 TeamCityBanner,
  44 OtherCityBanner and 3 SVRangeStrikeButton, all with `SetWorldPositionVal` ok at 1041/1009.
  - Their GridToWorld Z is UNRESOLVED (decision 130; 47 calls at 998, outside the qualified C6k snapshot), so the
    anchors are stored unresolved and nothing is drawn.
  - Line 1833 runs there: 96 / 284 / 285 core calls.
  - The branch after 1597 also runs: `UpdateRangeIcons` core reads right after a 1597 row, 7 / 13 / 13 times.
- **Qualified static T129 resume** (ban05, `--m2 --m2-resume`, the C6k MEASURED-SNAPSHOT binding with 144 visible
  plots):
  - C5s serves the C6n measured main camera (`client/spec/c6n-camera.json`, snapshot `A6-r5c-idle-1`, semantic
    `f6fed3ad…`) as an explicitly named fixture. It is served only beside that binding (same save, same T129 idle
    phase); it is not a default.
  - 4 GridToWorld calls are measured (43 unresolved). The SVRangeStrikeButton anchors at 1009 now project, so C6y's
    `CL-C4G-WORLD-C6` stop is gone.
  - The ordinary TeamCityBanner is created (1019) and placed (1041). **The Rome banner is drawn**: CityBannerButtonBase
    at logical (891.5, 407), "ROME", 34 drawn CityBanner rows. See preview `ban05/m2-preview-3.png`, where the banner
    sits at the screen centre, as C6N-CAMERA-07 predicts.
  - The world itself is still black: there is no 3D world renderer yet.
  - In the static resume, line 1597 runs (642 core calls). Neither the `UpdateRangeIcons` branch after it nor 1833 runs,
    because no ActivePlayerTurnStart or enemy-in-range update fires there.
- **Viewport.** The measured viewport is 1914×1051 (the original renderer at UI scale 1). This client renders 3834×2120
  physical at scale 2.
  - The stored view and projection matrices are kept, and NDC is mapped to the client's physical size, so the aspect
    differs (1.8211 measured vs 1.8085 here).
  - Pixel-exact placement needs either the measured viewport size in the client or a camera measured at this size.
- The static resume needs the recorded T128 answers (`sv_resume_choices`), which the CL11 runtime profiles do not carry.
  `c5s_banners.py profile client/spec/c5s-venice-offer.txt` writes `m2-profile-resume.json` with France Back and Venice
  Refuse. The comparison needs the dialogue messages; Venice's offer text includes the offered items. `m2-profile.json`
  itself is unchanged.

## Q7. Save and reload at the last reached idle turn (T133); T140 was not reached

- **Save (dev07, exe `ac8b5f7d…`, `CIV5_C5O_M4_TURNS=3`).** T130–T132 are answered as in Q1/Q2, and T133 is idle.
  - The save goes through the original TopPanel Menu → GameMenu Save → SaveMenu NameBox + Return.
  - Private c5rt `6fa3349b…`, client metadata `94277268…`, TopPanel "Turn: 133 675 BC".
  - The name keeps C5q's label ("C5q T133 …"); this is cosmetic.
  - The C7d autosave banner (C5r Q4) is unchanged.
- **Reload (reload01, `fresh-reload`).**
  - A fresh process loads the checkpoint through the original LoadMenu (generation 0), then reloads it through LoadMenu
    in the same process (generation 1).
  - Both generations PASS and close cleanly. The owner Saves/ModdedSaves listing is equal before and after.
- **Equality.** The save point, the fresh load and the same-process reload were compared pairwise with the c7d_compare
  rules (`c5s_reload_compare.py`).
  - observation, ui and hud are equal, and 15/15 hash-bound journals are equal.
  - hud_controls differs only in `CurrentTime`.
  - The save point's journals are dev07's `run/*.jsonl` after close, as in C5q/C5r.
- **Repeat: YES.** dev07 and dev08 ran the same exe through the same M3 + M4 path and saved at T133.
  - All 23 checkpoints are equal, R129 `b45766e9…` and H130 `a0c26a88…` included (equal to C5r's).
  - The commands are equal, and the live refusals stale / wrong_speaker / duplicate / escape PASS 4/4 in both runs.
  - The audit is 0 in both. The T133 save checkpoints are equal except `CurrentTime`.
