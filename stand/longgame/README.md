# LG1 — long-game window map (CONTRACT rows 70–84)

When each of CL28's 80 long-game windows first appears in the owner's game, which end-turn block raises it, and which
existing save or lab setup reaches its state. Static: nothing native runs.

    python -B -m stand.longgame.windows          # writes stand/evidence/lg1-window-map.json
    python -B -m unittest stand.longgame.test_windows

Inputs (read only): `modded.db` from the client inputs (`E:\civ5-cl11-20261016\client-runtime\client\out\core`), VP/CP
Lua and DB columns named in each rule (`RULES` in windows.py), the CL28 window map
(`stand/evidence/cl28-lua-api-audit.json`: popup types, blocking types from `CvNotifications::GetEndTurnBlockingType`,
native raise sites), the owner state below. Where a rule depends on a raise site, the site is CL28's map plus a grep of
VP's public source for the popup enum (no exe, no dumps, no decompile).

## Owner state at T140 (the projection's base)

Rome, Immortal, Epic, EuroGiant huge, 20 majors + 20 city-states. Sources: `E:\civ5-cl26-20261020\work\state26-01`
(`core\obs_initial_p0.json` T128, `core\obs_final_p0.json` T140, `m4.json`, `core\*.jsonl`, InfoAddict history in
`core\Civ5SavedGameDatabase.db`).

- Era Classical; 14 techs (all 12 Ancient + Writing, Mathematics; Archery T134), researching Construction (143/204).
  Science 16.3/turn at T128, 21.4 at T140; a tech every ~9–10 turns. Measured cost scale 1.57 (Archery 100 → 157).
- 4 policies (Liberty), 5th at ~T145 (842.6/903, 12 culture/turn). Faith 16/turn, ~917 stored; pantheon ~T66
  (inferred), no religion. 3 cities (+1 settler), only war: Barbarians. Met 13/19 majors, 9/20 city-states. No League.
- Blocks on the path: research T134, production T129/T130/T136/T138, units, event choice T139 (CITY_EVENT_NOMADS).
  AI deal/leader messages T128, T131, T133, T139.
- Leading AI at T128: 18 techs, 37 science/turn (no AI era recorded).
- R12's organic continuation from the T139 owner save (`stand/evidence/r12-owner-game.json`, T139–T189): policy T143,
  events T178, coop-war request T162, **no Congress up to T189**.

## Projection

Turn of a tech/era = T140 + turns until accumulated science (21.4/turn, +2 %/turn) covers the prerequisite closure
(costs × 1.57). Era = the cheapest tech of that era. The League is founded by the first civ that has met every civ and
has `AllowsWorldCongress` (`TECH_PRINTING_PRESS`), so it takes min(owner, leading AI). Knobs: `OWNER.growth`,
`OWNER.beakers`, `OWNER.cost_scale`, `LEAD_AI`.

| growth/turn | Medieval owner (AI) | Renaissance owner (AI) | Printing Press owner (AI) | Archaeology owner |
|---|---|---|---|---|
| 1 % | T203 (T157) | T288 (T228) | T312 (T249) | T437 |
| **2 % (used)** | **T191 (T154)** | **T243 (T203)** | **T257 (T216)** | **T323** |
| 3 % | T184 (T152) | T222 (T190) | T231 (T199) | T276 |

Medieval is the only boundary case: owner T184–T203, so NewEraPopup / Vassalage / Espionage may fall just before T189.
The Congress is after T189 in every case (and R12's organic run confirms none by T189).

## Order for CL29 / CL30 and C5w (rows by first appearance)

| # | Row | First | Windows (first turn) | Save for the measurement |
|---|---|---|---|---|
| 1 | 78 leader screen | T128 seen | Root, Discussion | cl22 `E:\civ5-cl22-20261019\work\state22-0x\saves\T140.c5rt`; cl6-diplomacy (T128); unseen branches (demand, denounce warning, stop converting/digging/spying): **new** native lab per AI message |
| 2 | 79 blocking choosers | T128 seen | DiploTrade T128, TechTree T134, policy ~T143, religion ~T158, free GP on demand; ideology / faith GP Industrial; reformation ≥ Medieval | owner path (M4) + labs cl9-choice-* on astra-cl0 T139 (all choosers) |
| 3 | 80 NotificationPanel | T128 seen | every turn | owner path / state26-01 T140.c5rt |
| 4 | 77 CityView | T129 seen | production T129/T130/T136/T138 | owner path (row 60's city, T138); cl9-choice-production |
| 5 | 73 tooltips include | T134 seen | TechPanel | owner path T130 returned choice (CL24/CL26 census) |
| 6 | 83 splashes | T134 seen | TechAward T134, city event T139, player event ~T178; wonder/golden age/GP/great work on demand; NewEra ~T191; League splash ≥ T216 | owner path; labs cl7-case-golden_age, great_work; NewEra/wonder/natural wonder: small Lua labs (SetHasTech, SetNumRealBuilding, reveal plot) |
| 7 | 74 events | T139 seen | city event T139, player event ~T178, espionage ~T191 | owner path T139 (natural CITY_EVENT_NOMADS); labs cl9-choice-event_choice/city_event_choice; espionage: **new** (extend cl7-case-espionage: spy into a foreign city + EspionageSetup event) |
| 8 | 71 city fate | T140 on demand | PuppetCity (needs a war and a capture) | cl7-case-city_* lab (acquireCity, no combat); combat capture: **new** — r12_unit_cases.lua with the city at 1 HP + one attack_city (1 turn) |
| 9 | 81 city-states | T140 on demand | greeting (11 unmet city-states), gifts/pledge | labs cl7-case-minor_* on astra-cl0 T139 |
| 10 | 82 confirmations | T140 on demand | DeclareWarMove/RangeStrike/Plunder, ConfirmCommand/Gift/Rebuild/CityTask, ReturnCivilian, Annex (after a puppet), policy-branch switch (~T143) | T140.c5rt: move into a closed-border major; the answer needs a `declare_war` command (absent) |
| 11 | 84 overviews | T140 on demand | all player-opened; WhosWinning T148 (every 37 turns); Espionage/Vassalage ~T191; League project ≥ T252; Corporations ~T372 | any T128/T139/T140 load |
| 12 | 70 World Congress | ~T216 (AI) / T257 (owner) | LeagueOverview | labs cl9-choice-league_* / cl5-case-league_* on astra-cl0 T139 (FoundLeague + session + call for proposals/votes); R6 congress (Industrial-start tiny map) |
| 13 | 72 archaeology | ~T323 | ChooseArchaeology | **new** lab on astra-cl0 T139: SetHasTech(TECH_ARCHAEOLOGY), RESOURCE_ARTIFACTS on an own plot, UNIT_ARCHAEOLOGIST digs (~6–9 Epic turns) |
| — | 75 Maya | NOT REACHABLE | ChooseMayaBonus | Rome ≠ Maya; only a Maya test game |
| — | 76 UN vote | NOT REACHABLE | DiploVotePopup | no vote source in VP (below) |

### Not before T189 on this map (measure only on special saves/labs) — 12

ChooseArchaeology (T323), ChooseIdeology and ChooseFaithGreatPerson (Industrial, T312), ChoosePantheon (reformation,
≥ Medieval T191), CorporationsOverview (T372), EspionageChoicePopup and EspionageOverview (T191), LeagueSplash (T216),
LeagueOverviewPopup (T216), LeagueProjectPopup (T252), NewEraPopup and VassalageOverview (Medieval T191, boundary).

### NOT REACHABLE — 12

- **DiploVotePopup (row 76)**: `NOTIFICATION_DIPLO_VOTE` is only handled in CvNotifications, never added (VP source,
  Lua); no building has `DiplomaticVoting=1`; `Buildings` has no `DiploVoteType`, so `VoteSources` (DIPLOVOTE_UN/POPE)
  are never active. VP's diplomatic victory is a League resolution (LeagueOverview, row 70) after the UN special
  session (`LeagueSpecialSessions` START_UNITED_NATIONS, ERA_MODERN, BUILDING_UNITED_NATIONS).
- **ChooseMayaBonus (row 75)**: `TRAIT_LONG_COUNT` (MayaCalendarBonuses, PrereqTech TECH_MATHEMATICS) only for
  CIVILIZATION_MAYA; the human plays Rome.
- VoteResultsPopup, BarbarianRansom, LiberateMinor, MinorCivEnterTerritory, MinorCivGold, CityPlotManagement: no raise
  site for the popup in VP or Lua (only their own handlers). NetworkKicked: multiplayer only. EndGameDemographics:
  end of game. RandomVCPopup: random-victory game option only. IGE ProductionPopup: only if the owner opens the editor.

## Saves summary

Existing save/lab reaches every state of the row: 70, 73, 77, 79, 80, 81, 82, 84 (8). New lab needed: 71 (combat
capture), 72 (archaeology), 74 (espionage event), 78 (unseen AI messages), 83 (new era / own wonder / natural wonder)
(5). Not reachable: 75, 76 (2). All DLL labs run on `astra-cl0-20261010.Civ5Save` T139 (they refuse other turns);
the T371 Casimir save does not import (R6 limit), so no natural late-game save exists.

## Limits

- Turn estimates are a science projection from one 12-turn sample; city growth, wonders, trades and AI tech
  exchange are not modelled. The leading AI's tech list is assumed (all Ancient + 6 Classical).
- "On demand" means the state is one player action away at T140 (it does not happen by itself).
- Player-event turn (T178) and coop-war (T162) come from R12's organic continuation (a B1 agent, not the owner).
- The row per window follows CONTRACT rows 70–84; windows not named there go to the nearest row
  (CityEventPopup/EventPopup 83, overviews 84, generic confirmations 82, IGE 77).

## Full table (generated from the evidence)

| Row | Window | Blocking | Condition (rule source) | First turn | ≤ T189 | Save |
|---|---|---|---|---|---|---|
| 78 | EUI.Root | PENDING_DEAL / R6 mandatory diplomacy (AILeaderMessage) | AI leader messages T128/T131/T133/T139; unseen branches (demand, denounce warning, stop converting/digging/spying) have no producer; coop war request organic T162 | T128 (SEEN T128 on the owner path) | yes | new needed |
| 78 | VP.Discussion | PENDING_DEAL / R6 mandatory diplomacy (AILeaderMessage) | as EUI.Root; stop-digging needs archaeology, stop-converting needs a religion | T128 (SEEN T128 on the owner path) | yes | new needed |
| 79 | EUI.DiploTrade | PENDING_DEAL / R6 mandatory diplomacy (AILeaderMessage) | AI deal offers T128 (Venice), T131 (renew DoF), T133 (open borders) | T128 (SEEN T128 on the owner path) | yes | existing |
| 79 | TechTree | FREE_TECH, RESEARCH, STEAL_TECH | research choice / free tech / steal tech | T134 (SEEN T134 on the owner path) | yes | existing |
| 79 | ChooseFreeItem | FREE_ITEMS | free great person (policy finisher, wonder, belief); none scheduled | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 79 | SocialPolicyPopup | FREE_POLICY, POLICY | ENDTURN_BLOCKING_POLICY: 5th policy (culture 842.6/903 at T140, 12/turn) | T143 (OBSERVED T143 on the R12 organic continuation) | yes | existing |
| 79 | ChooseReligion | ENHANCE_RELIGION, FOUND_RELIGION | found religion: a Great Prophet (RELIGION_MIN_FAITH_FIRST_PROPHET 800 x Epic 150 % = 1200; ~917 faith at T140, 16/turn) and a free slot (huge: 7 religions; unknown how many are left) | T158 (faith projection T158) | yes | existing |
| 79 | ChoosePantheon | ADD_REFORMATION_BELIEF, FOUND_PANTHEON | pantheon already founded ~T66 (faith 75 -> 5); the remaining trigger is the reformation belief: an own religion + the Piety finisher (PolicyBranchTypes.EraPrereq ERA_MEDIEVAL) | T191 (ERA_MEDIEVAL via TECH_EDUCATION) | no | existing |
| 79 | ChooseFaithGreatPerson | FAITH_GREAT_PERSON | faith great person purchase (Industrial; earlier only via a belief/policy grant) | T312 (ERA_INDUSTRIAL via TECH_RIFLING) | no | existing |
| 79 | ChooseIdeology | CHOOSE_IDEOLOGY | IDEOLOGY_PREREQ_ERA 4 (Industrial) or 18 policies in 3 branches (owner has 4) | T312 (ERA_INDUSTRIAL via TECH_RIFLING) | no | existing |
| 80 | NotificationPanel | — | every turn; 9 city-states met (quests already possible) | T128 (SEEN T128 on the owner path) | yes | existing |
| 77 | CityView | PRODUCTION | production chooser, ENDTURN_BLOCKING_PRODUCTION at T129/T130/T136/T138; city screen controls (purchase, buy plot, sell, focus) on demand | T129 (SEEN T129 on the owner path) | yes | existing |
| 77 | ProductionPopup | PRODUCTION | IGE editor add-in panel; only if the owner opens the editor | NOT REACHABLE | no | existing |
| 73 | TechPanel | FREE_TECH, RESEARCH, STEAL_TECH | research choice, ENDTURN_BLOCKING_RESEARCH at T134 (row 59/73 census point T130) | T134 (SEEN T134 on the owner path) | yes | existing |
| 83 | TechAwardPopup | — | tech acquired (CvTeam::setHasTech): Archery T134 | T134 (SEEN T134 on the owner path) | yes | new needed |
| 83 | CityEventPopup.lua | — | city event notice (CvCity::DoStartEvent) | T139 (SEEN T139 on the owner path) | yes | new needed |
| 83 | BarbarianCampPopup | — | barbarian camp cleared (at war with Barbarians) | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 83 | ChooseGoodyHutRewardPopup | — | choose-goody ruin (CvPlayer::doGoody), only if a ruin remains | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 83 | GoldenAgePopup | — | golden age starts (none on the path) | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 83 | GoodyHutPopup | — | an ancient ruin entered (only if one remains unexplored) | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 83 | GreatPersonRewardPopup | — | a great person is born in an own city | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 83 | GreatWorkSplash | — | great work created by a great writer/artist/musician | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 83 | NaturalWonderPopup | — | first sight of a natural wonder (exploration) | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 83 | TextPopup | — | civilian return (CvPlayer::DoCivilianReturnLogic) | T140 (ReturnCivilianPopup.lua + 0) | yes | new needed |
| 83 | WonderPopup | — | own wonder completed (Rome owns 2; none completed on the path) | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 83 | EventPopup.lua | — | player event without a choice (CvPlayer::DoStartEvent) | T178 (OBSERVED T178 on the R12 organic continuation) | yes | new needed |
| 83 | NewEraPopup | — | team enters a new era (CvTeam::SetCurrentEra) | T191 (ERA_MEDIEVAL via TECH_EDUCATION) | no | new needed |
| 83 | LeagueSplash | — | League founded: first civ that met every civ and has the AllowsWorldCongress tech (TECH_PRINTING_PRESS, Renaissance; LeagueOverview.lua TXT_KEY_LEAGUE_NOT_FOUNDED); founding special session splash | T216 (TECH_PRINTING_PRESS: owner T257 (13 techs), leading AI T216) | no | new needed |
| 83 | RandomVCPopup.xml | — | CvGame::doVictoryRandomization: the random-victory game option only | NOT REACHABLE | no | new needed |
| 74 | EventChoicePopupCity.lua | EVENT_CHOICE | VP city event (37 CityEvents, CITY_EVENT_MIN_DURATION_BETWEEN 25): CITY_EVENT_NOMADS in Cumae at T139 -> ENDTURN_BLOCKING_EVENT_CHOICE | T139 (SEEN T139 on the owner path) | yes | new needed |
| 74 | EventChoicePopup.lua | EVENT_CHOICE | VP player event (24 Events, 20 without RequiredEra; Eras.EventChancePerTurn 2 Classical / 4 Medieval; EVENT_MIN_DURATION_BETWEEN 10); random | T178 (OBSERVED T178 on the R12 organic continuation) | yes | new needed |
| 74 | EspionageChoicePopup.lua | EVENT_CHOICE | espionage city event (CityEvents.EspionageSetup, 1 row): an own spy (Buildings.ExtraSpies: Scrivener/Great Wall/Parthenon 0.5, White Tower TECH_CIVIL_SERVICE 2) placed in a city; owner bound: first Medieval spy building | T191 (ERA_MEDIEVAL via TECH_EDUCATION) | no | new needed |
| 71 | PuppetCityPopup.lua | CHOOSE_CITY_FATE | human captures a city: needs a war (only Barbarians at T140) and a won city attack; NOTIFICATION -> ENDTURN_BLOCKING_CHOOSE_CITY_FATE | T140 (ON DEMAND from T140 (player action)) | yes | new needed |
| 81 | CityStateDiploPopup | — | greeting on first contact with one of 11 unmet city-states; diplo screen on demand | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | ConfirmCityTaskPopup.lua | — | city screen task confirmation (CityView.lua) | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | ConfirmCommandPopup.lua | — | confirmable unit command (CvGame::handleAction), e.g. disband | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | ConfirmGiftPopup.lua | — | gift a unit to a city-state (InGame.lua) | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | ConfirmImprovementRebuildPopup.lua | — | build over an existing improvement | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | DeclareWarMovePopup.lua | — | as DeclareWarPopup (GenericPopup layout) | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | DeclareWarPlunderTradeRoutePopup.lua | — | plunder a neutral trade route | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | DeclareWarPopup | — | move/range strike/plunder against a neutral major (CheckDOWNeededForMove) | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | DeclareWarRangeStrikePopup.lua | — | range strike on a neutral (WorldView.lua) | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | ReturnCivilianPopup.lua | — | recapture a civilian (CvUnit::getCaptureDefinition); needs a war | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 82 | AnnexCityPopup.lua | — | click a puppet banner (CityBannerManager.lua) | T141 (PuppetCityPopup.lua + 1) | yes | existing |
| 82 | ConfirmPolicyBranchPopup.lua | — | switch policy branch (SocialPolicyPopup) | T143 (SocialPolicyPopup + 0) | yes | existing |
| 82 | BarbarianRansomPopup.lua | — | no raise site of BUTTONPOPUP_BARBARIAN_RANSOM in VP or Lua | NOT REACHABLE | no | existing |
| 82 | CityPlotManagementPopup.lua | — | no raise site in VP or Lua | NOT REACHABLE | no | existing |
| 82 | LiberateMinorPopup.lua | — | no raise site in VP or Lua (liberation goes through PuppetCityPopup) | NOT REACHABLE | no | existing |
| 82 | MinorCivEnterTerritoryPopup.lua | — | no raise site in VP or Lua | NOT REACHABLE | no | existing |
| 82 | MinorCivGoldPopup.lua | — | no raise site in VP or Lua | NOT REACHABLE | no | existing |
| 84 | AdvisorCounselPopup | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | AdvisorInfoPopup | — | advisor link (Advisors.lua) | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | AdvisorModal | — | city attack / bad combat prediction with the tutorial on (CvUnitMission) | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | ChooseAdmiralNewPort | — | Great Admiral changes port (needs an admiral) | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | ChooseInternationalTradeRoute | — | trade unit chooses a route | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | ChooseTradeRouteNewHome | — | trade unit changes home city | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | CultureOverview | — | opened by the player / great work notification | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | Demographics | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | DiploOverview | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | EconomicOverview | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | EventOverview.xml | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | MilitaryOverview | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | NotificationLogPopup | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | ReligionOverview | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | SetCityName | — | rename a city | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | SetUnitName | — | rename a unit | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | TradeRouteOverview | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | VictoryProgress | — | opened by the player | T140 (ON DEMAND from T140 (player action)) | yes | existing |
| 84 | WhosWinningPopup | — | CvGame::doTurn: elapsed turns % 37 == 0 (single player, no static tutorial) | T148 (every 37 elapsed turns) | yes | existing |
| 84 | EspionageOverview | — | opened by the player once spies exist | T191 (EspionageChoicePopup.lua + 0) | no | existing |
| 84 | VassalageOverview.xml | — | Eras.VassalageEnabled (ERA_MEDIEVAL); opened by the player | T191 (ERA_MEDIEVAL via TECH_EDUCATION) | no | existing |
| 84 | LeagueProjectPopup | — | League project completed (an enacted project, >= 2 sessions after founding) | T252 (LeagueSplash + 36) | no | existing |
| 84 | CorporationsOverview.xml | — | Technologies.CorporationsEnabled | T372 (TECH_CORPORATIONS: 35 techs to research) | no | existing |
| 84 | EndGameDemographics | — | end-game screen only | NOT REACHABLE | no | existing |
| 84 | NetworkKickedPopup.lua | — | multiplayer kick only (InGame.lua/WorldView.lua) | NOT REACHABLE | no | existing |
| 84 | VoteResultsPopup | — | BUTTONPOPUP_VOTE_RESULTS has no raise site in VP (CL28 map: none; only its own Lua receives it): vanilla UN results; BNW/VP results come through LeagueOverview | NOT REACHABLE | no | existing |
| 70 | LeagueOverviewPopup | LEAGUE_CALL_FOR_PROPOSALS, LEAGUE_CALL_FOR_VOTES | NOTIFICATION_LEAGUE_CALL_FOR_PROPOSALS/_VOTES -> ENDTURN_BLOCKING_LEAGUE_CALL_FOR_PROPOSALS/VOTES; first at the founding session, then every 18 turns; special sessions at ERA_INDUSTRIAL / ERA_MODERN (LeagueSpecialSessions.EraTrigger) | T216 (LeagueSplash + 0) | no | existing |
| 72 | ChooseArchaeology | CHOOSE_ARCHAEOLOGY | Archaeologist (Units.PrereqTech TECH_ARCHAEOLOGY, Industrial, cost 5150) finishes a dig on RESOURCE_ARTIFACTS (Resources.TechReveal TECH_ARCHAEOLOGY; Technologies.TriggersArchaeologicalSites) -> ENDTURN_BLOCKING_CHOOSE_ARCHAEOLOGY | T323 (TECH_ARCHAEOLOGY: 22 techs to research) | no | new needed |
| 75 | ChooseMayaBonus | MAYA_LONG_COUNT | TRAIT_LONG_COUNT (MayaCalendarBonuses) belongs only to CIVILIZATION_MAYA; the owner plays Rome | NOT REACHABLE | no | n/a |
| 76 | DiploVotePopup | DIPLO_VOTE | NOTIFICATION_DIPLO_VOTE is never added in VP (handled only in CvNotifications); no building has DiplomaticVoting=1 and Buildings has no DiploVoteType, so VoteSources stay inactive; VP diplomatic victory is a League resolution (row 70) | NOT REACHABLE | no | n/a |
