"""LG1: when each long-game window of the CL28 map (host/CONTRACT.md rows 70-84) first appears in the owner's game,
which end-turn block raises it, and which existing save/lab setup measures it. Static only: modded.db (read only), the
VP Lua/XML rules and DB columns named in RULES, the CL28 window map (stand/evidence/cl28-lua-api-audit.json) and the
owner state T128-T140 from the CL26 state26-01 run and the R12 organic continuation. Nothing native runs.

    python -B -m stand.longgame.windows [--db modded.db] [--out stand/evidence/lg1-window-map.json]
"""
import argparse
import json
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CL28 = ROOT/'stand/evidence/cl28-lua-api-audit.json'
DB = Path(r'E:\civ5-cl11-20261016\client-runtime\client\out\core\modded.db')
OUT = ROOT/'stand/evidence/lg1-window-map.json'
GOAL = 189  # stage 3 target turn

# Owner game (Rome, Immortal, Epic, EuroGiant huge, 20 majors + 20 city-states) at T140; sources in README "Owner state".
OWNER = dict(
    turn=140, start_turn=0, era='ERA_CLASSICAL',
    classical_known=('TECH_WRITING', 'TECH_MATHEMATICS'),  # + all 12 Ancient (Archery T134)
    beakers=21.4,     # T140 science/turn (obs_final_p0 18.38 + 1 + 2); T128 16.3
    growth=0.02,      # calibration knob: per-turn science growth (T128 -> T140 measured ~2.3 %)
    cost_scale=1.57,  # measured: Archery 100 -> 157, Construction 130 -> 204 (Epic 150 % + city-count modifier)
)
# Leading AI at T128 (InfoAddict history in the T140 save database): 18 techs, 37 science/turn. The League is founded by
# the first civ that met every civ and knows TECH_PRINTING_PRESS, so the AI bounds it. Tech list unknown: all Ancient +
# the 6 cheapest Classical.
LEAD_AI = dict(OWNER, turn=128, beakers=37.0, classical_known=(
    'TECH_WRITING', 'TECH_MATHEMATICS', 'TECH_CONSTRUCTION', 'TECH_IRON_WORKING', 'TECH_OPTICS', 'TECH_PHILOSOPHY'))

LEAGUE_INTERVAL = 18  # LEAGUE_SESSION_INTERVAL_BASE_TURNS 12 x Epic LeaguePercent 150 / 100
WHOS_WINNING = 37     # PROGRESS_POPUP_TURN_FREQUENCY 25 x Epic TrainPercent 150 / 100

# Rules: context suffix -> (row, kind, arg, condition). kinds:
#   seen     arg=turn          occurred on the owner path T128-T140 (CL26 state26-01, M4 ledger)
#   organic  arg=turn          first seen on R12's organic owner continuation T139-T189 (stand/evidence/r12-owner-game.json)
#   now      arg=None          player-initiated, available from T140 on demand (one action)
#   tech     arg=TECH          the owner researches TECH (prerequisite closure / science projection)
#   anytech  arg=TECH          first of owner / leading AI to research TECH
#   era      arg=ERA           the owner enters ERA (cheapest tech of the era)
#   after    arg=(name, n)     n turns after another window
#   every    arg=n             elapsed turns multiple of n
#   faith    arg=turn          projected faith threshold turn (computed in README)
#   never    arg=None          NOT REACHABLE in the owner game (reason in condition)
RULES = {
    # row 70 World Congress
    'LeagueSplash': (83, 'anytech', 'TECH_PRINTING_PRESS',
        'League founded: first civ that met every civ and has the AllowsWorldCongress tech (TECH_PRINTING_PRESS, '
        'Renaissance; LeagueOverview.lua TXT_KEY_LEAGUE_NOT_FOUNDED); founding special session splash'),
    'LeagueOverviewPopup': (70, 'after', ('LeagueSplash', 0),
        'NOTIFICATION_LEAGUE_CALL_FOR_PROPOSALS/_VOTES -> ENDTURN_BLOCKING_LEAGUE_CALL_FOR_PROPOSALS/VOTES; first at '
        'the founding session, then every %d turns; special sessions at ERA_INDUSTRIAL / ERA_MODERN '
        '(LeagueSpecialSessions.EraTrigger)' % LEAGUE_INTERVAL),
    'LeagueProjectPopup': (84, 'after', ('LeagueSplash', 2*LEAGUE_INTERVAL),
        'League project completed (an enacted project, >= 2 sessions after founding)'),
    'VoteResultsPopup': (84, 'never', None, 'BUTTONPOPUP_VOTE_RESULTS has no raise site in VP (CL28 map: none; only its '
        'own Lua receives it): vanilla UN results; BNW/VP results come through LeagueOverview'),
    # row 71 city fate
    'PuppetCityPopup.lua': (71, 'now', None, 'human captures a city: needs a war (only Barbarians at T140) and a won '
        'city attack; NOTIFICATION -> ENDTURN_BLOCKING_CHOOSE_CITY_FATE'),
    # row 72 archaeology
    'ChooseArchaeology': (72, 'tech', 'TECH_ARCHAEOLOGY', 'Archaeologist (Units.PrereqTech TECH_ARCHAEOLOGY, Industrial, '
        'cost 5150) finishes a dig on RESOURCE_ARTIFACTS (Resources.TechReveal TECH_ARCHAEOLOGY; '
        'Technologies.TriggersArchaeologicalSites) -> ENDTURN_BLOCKING_CHOOSE_ARCHAEOLOGY'),
    # row 74 events
    'EventChoicePopupCity.lua': (74, 'seen', 139, 'VP city event (37 CityEvents, CITY_EVENT_MIN_DURATION_BETWEEN 25): '
        'CITY_EVENT_NOMADS in Cumae at T139 -> ENDTURN_BLOCKING_EVENT_CHOICE'),
    'EventChoicePopup.lua': (74, 'organic', 178, 'VP player event (24 Events, 20 without RequiredEra; Eras.'
        'EventChancePerTurn 2 Classical / 4 Medieval; EVENT_MIN_DURATION_BETWEEN 10); random'),
    'EspionageChoicePopup.lua': (74, 'era', 'ERA_MEDIEVAL', 'espionage city event (CityEvents.EspionageSetup, 1 row): '
        'an own spy (Buildings.ExtraSpies: Scrivener/Great Wall/Parthenon 0.5, White Tower TECH_CIVIL_SERVICE 2) '
        'placed in a city; owner bound: first Medieval spy building'),
    'EventPopup.lua': (83, 'organic', 178, 'player event without a choice (CvPlayer::DoStartEvent)'),
    'CityEventPopup.lua': (83, 'seen', 139, 'city event notice (CvCity::DoStartEvent)'),
    # row 75/76
    'ChooseMayaBonus': (75, 'never', None, 'TRAIT_LONG_COUNT (MayaCalendarBonuses) belongs only to CIVILIZATION_MAYA; '
        'the owner plays Rome'),
    'DiploVotePopup': (76, 'never', None, 'NOTIFICATION_DIPLO_VOTE is never added in VP (handled only in CvNotifications); '
        'no building has DiplomaticVoting=1 and Buildings has no DiploVoteType, so VoteSources stay inactive; VP '
        'diplomatic victory is a League resolution (row 70)'),
    # row 77 / 73 / 79 blocking choosers
    'CityView': (77, 'seen', 129, 'production chooser, ENDTURN_BLOCKING_PRODUCTION at T129/T130/T136/T138; city screen '
        'controls (purchase, buy plot, sell, focus) on demand'),
    'TechPanel': (73, 'seen', 134, 'research choice, ENDTURN_BLOCKING_RESEARCH at T134 (row 59/73 census point T130)'),
    'TechTree': (79, 'seen', 134, 'research choice / free tech / steal tech'),
    'SocialPolicyPopup': (79, 'organic', 143, 'ENDTURN_BLOCKING_POLICY: 5th policy (culture 842.6/903 at T140, 12/turn)'),
    'ChooseIdeology': (79, 'era', 'ERA_INDUSTRIAL', 'IDEOLOGY_PREREQ_ERA 4 (Industrial) or 18 policies in 3 branches '
        '(owner has 4)'),
    'ChoosePantheon': (79, 'era', 'ERA_MEDIEVAL', 'pantheon already founded ~T66 (faith 75 -> 5); the remaining '
        'trigger is the reformation belief: an own religion + the Piety finisher (PolicyBranchTypes.EraPrereq '
        'ERA_MEDIEVAL)'),
    'ChooseReligion': (79, 'faith', 158, 'found religion: a Great Prophet (RELIGION_MIN_FAITH_FIRST_PROPHET 800 x Epic '
        '150 % = 1200; ~917 faith at T140, 16/turn) and a free slot (huge: 7 religions; unknown how many are left)'),
    'ChooseFreeItem': (79, 'now', None, 'free great person (policy finisher, wonder, belief); none scheduled'),
    'ChooseFaithGreatPerson': (79, 'era', 'ERA_INDUSTRIAL', 'faith great person purchase (Industrial; earlier only via a '
        'belief/policy grant)'),
    'EUI.DiploTrade': (79, 'seen', 128, 'AI deal offers T128 (Venice), T131 (renew DoF), T133 (open borders)'),
    # row 78 leader screen
    'EUI.Root': (78, 'seen', 128, 'AI leader messages T128/T131/T133/T139; unseen branches (demand, denounce warning, '
        'stop converting/digging/spying) have no producer; coop war request organic T162'),
    'VP.Discussion': (78, 'seen', 128, 'as EUI.Root; stop-digging needs archaeology, stop-converting needs a religion'),
    # row 80 / 81 / 82
    'NotificationPanel': (80, 'seen', 128, 'every turn; 9 city-states met (quests already possible)'),
    'CityStateDiploPopup': (81, 'now', None, 'greeting on first contact with one of 11 unmet city-states; diplo screen '
        'on demand'),
    'DeclareWarPopup': (82, 'now', None, 'move/range strike/plunder against a neutral major (CheckDOWNeededForMove)'),
    'DeclareWarMovePopup.lua': (82, 'now', None, 'as DeclareWarPopup (GenericPopup layout)'),
    'DeclareWarRangeStrikePopup.lua': (82, 'now', None, 'range strike on a neutral (WorldView.lua)'),
    'DeclareWarPlunderTradeRoutePopup.lua': (82, 'now', None, 'plunder a neutral trade route'),
    'ConfirmCommandPopup.lua': (82, 'now', None, 'confirmable unit command (CvGame::handleAction), e.g. disband'),
    'ConfirmImprovementRebuildPopup.lua': (82, 'now', None, 'build over an existing improvement'),
    'ConfirmGiftPopup.lua': (82, 'now', None, 'gift a unit to a city-state (InGame.lua)'),
    'ReturnCivilianPopup.lua': (82, 'now', None, 'recapture a civilian (CvUnit::getCaptureDefinition); needs a war'),
    'AnnexCityPopup.lua': (82, 'after', ('PuppetCityPopup.lua', 1), 'click a puppet banner (CityBannerManager.lua)'),
    'ConfirmCityTaskPopup.lua': (82, 'now', None, 'city screen task confirmation (CityView.lua)'),
    'ConfirmPolicyBranchPopup.lua': (82, 'after', ('SocialPolicyPopup', 0), 'switch policy branch (SocialPolicyPopup)'),
    'BarbarianRansomPopup.lua': (82, 'never', None, 'no raise site of BUTTONPOPUP_BARBARIAN_RANSOM in VP or Lua'),
    'LiberateMinorPopup.lua': (82, 'never', None, 'no raise site in VP or Lua (liberation goes through PuppetCityPopup)'),
    'MinorCivEnterTerritoryPopup.lua': (82, 'never', None, 'no raise site in VP or Lua'),
    'MinorCivGoldPopup.lua': (82, 'never', None, 'no raise site in VP or Lua'),
    'CityPlotManagementPopup.lua': (82, 'never', None, 'no raise site in VP or Lua'),
    'NetworkKickedPopup.lua': (84, 'never', None, 'multiplayer kick only (InGame.lua/WorldView.lua)'),
    # row 83 splashes
    'WonderPopup': (83, 'now', None, 'own wonder completed (Rome owns 2; none completed on the path)'),
    'NewEraPopup': (83, 'era', 'ERA_MEDIEVAL', 'team enters a new era (CvTeam::SetCurrentEra)'),
    'GoldenAgePopup': (83, 'now', None, 'golden age starts (none on the path)'),
    'NaturalWonderPopup': (83, 'now', None, 'first sight of a natural wonder (exploration)'),
    'GreatPersonRewardPopup': (83, 'now', None, 'a great person is born in an own city'),
    'TechAwardPopup': (83, 'seen', 134, 'tech acquired (CvTeam::setHasTech): Archery T134'),
    'GoodyHutPopup': (83, 'now', None, 'an ancient ruin entered (only if one remains unexplored)'),
    'BarbarianCampPopup': (83, 'now', None, 'barbarian camp cleared (at war with Barbarians)'),
    'TextPopup': (83, 'after', ('ReturnCivilianPopup.lua', 0), 'civilian return (CvPlayer::DoCivilianReturnLogic)'),
    'GreatWorkSplash': (83, 'now', None, 'great work created by a great writer/artist/musician'),
    'ChooseGoodyHutRewardPopup': (83, 'now', None, 'choose-goody ruin (CvPlayer::doGoody), only if a ruin remains'),
    'RandomVCPopup.xml': (83, 'never', None, 'CvGame::doVictoryRandomization: the random-victory game option only'),
    # row 84 overviews (player-opened)
    'EspionageOverview': (84, 'after', ('EspionageChoicePopup.lua', 0), 'opened by the player once spies exist'),
    'VictoryProgress': (84, 'now', None, 'opened by the player'),
    'VassalageOverview.xml': (84, 'era', 'ERA_MEDIEVAL', 'Eras.VassalageEnabled (ERA_MEDIEVAL); opened by the player'),
    'ReligionOverview': (84, 'now', None, 'opened by the player'),
    'CultureOverview': (84, 'now', None, 'opened by the player / great work notification'),
    'CorporationsOverview.xml': (84, 'tech', 'TECH_CORPORATIONS', 'Technologies.CorporationsEnabled'),
    'ChooseInternationalTradeRoute': (84, 'now', None, 'trade unit chooses a route'),
    'ChooseTradeRouteNewHome': (84, 'now', None, 'trade unit changes home city'),
    'TradeRouteOverview': (84, 'now', None, 'opened by the player'),
    'MilitaryOverview': (84, 'now', None, 'opened by the player'),
    'NotificationLogPopup': (84, 'now', None, 'opened by the player'),
    'WhosWinningPopup': (84, 'every', WHOS_WINNING, 'CvGame::doTurn: elapsed turns %% %d == 0 (single player, no '
        'static tutorial)' % WHOS_WINNING),
    'AdvisorModal': (84, 'now', None, 'city attack / bad combat prediction with the tutorial on (CvUnitMission)'),
    'AdvisorCounselPopup': (84, 'now', None, 'opened by the player'),
    'AdvisorInfoPopup': (84, 'now', None, 'advisor link (Advisors.lua)'),
    'Demographics': (84, 'now', None, 'opened by the player'),
    'DiploOverview': (84, 'now', None, 'opened by the player'),
    'EconomicOverview': (84, 'now', None, 'opened by the player'),
    'EndGameDemographics': (84, 'never', None, 'end-game screen only'),
    'EventOverview.xml': (84, 'now', None, 'opened by the player'),
    'ChooseAdmiralNewPort': (84, 'now', None, 'Great Admiral changes port (needs an admiral)'),
    'SetCityName': (84, 'now', None, 'rename a city'),
    'SetUnitName': (84, 'now', None, 'rename a unit'),
    'ProductionPopup': (77, 'never', None, 'IGE editor add-in panel; only if the owner opens the editor'),
}

A39 = 'astra-cl0-20261010.Civ5Save T139 (host/work/r12/inputs)'
T140 = r'E:\civ5-cl26-20261020\work\state26-01\saves\T140.c5rt'
M4 = 'owner path T128->T140 (AutoSave_Post_0128 BC-0800 + M4 ledger, state26-01; deterministic: T140 a9ef66f3)'
# Row -> existing save/lab that reaches the window state (have), and the cheapest way to get what is missing (need).
SAVES = {
    70: dict(have=['lab cl9-choice-league_{proposal,proposal_repeal,vote,repeal,abstain,sequence} / cl5-case-league_* on '
                   + A39 + ': CIV5_CL9_LAB_CASE -> Civ5CL5Lab meets all, FoundLeague(0), human host, proposes, session '
                   'on + NOTIFICATION_LEAGUE_CALL_FOR_VOTES/PROPOSALS',
                   'R6 congress: new tiny_map game started in ERA_INDUSTRIAL (host/check_r6_congress.py), blocking 20 '
                   'within 30 turns'],
             need='none for the census (lab). Natural: not before the Renaissance (see first_turn); T371 Casimir save '
                  'does not import (R6 limit)', from_t140=None),
    71: dict(have=['lab cl7-case-city_{annex,puppet,liberate} on ' + A39 + ' (acquireCity conquest, no war/combat; '
                   'city_fate_popup still unqualified, CL10)'],
             need='a combat capture: extend host/fixtures/r12_unit_cases.lua (player 1 declares war, unit next to its '
                  'capital) with the city at 1 HP (City:SetDamage) and one attack_city -> BUTTONPOPUP_CITY_CAPTURED; '
                  'natural from T140: a war + siege (>= 10-20 turns), no declare_war command today',
             from_t140='1 turn with the Lua lab'),
    72: dict(have=[], need='lab on ' + A39 + ': grant TECH_ARCHAEOLOGY (Team:SetHasTech), place RESOURCE_ARTIFACTS on '
                  'an own plot, init UNIT_ARCHAEOLOGIST there, dig (build) until it completes; natural: Industrial era',
             from_t140='dig turns (~6-9 Epic) with the lab'),
    73: dict(have=[M4 + ' (T130 returned choice, TechPanel/TechTree refresh; CL24/CL26 census method)'], need='none',
             from_t140=0),
    74: dict(have=[M4 + ': CITY_EVENT_NOMADS at T139 (natural)',
                   'lab cl9-choice-event_choice / city_event_choice on ' + A39,
                   'R6 events: B1 AutoSave_Initial_0000 (T0) player event at T5 (host/check_r6_events.py)',
                   'lab cl7-case-espionage on ' + A39 + ' (spy created, majors met)'],
             need='espionage choice: extend cl7-case-espionage to move the spy into a foreign city and start the '
                  'EspionageSetup city event (CvCity::DoStartEvent lab)', from_t140='1 turn with the lab'),
    75: dict(have=[], need='NOT REACHABLE for Rome; only a Maya test game (new game, Maya, TECH_MATHEMATICS, a baktun)',
             from_t140=None),
    76: dict(have=[], need='NOT REACHABLE (no vote source in VP)', from_t140=None),
    77: dict(have=[M4 + ': production blocks T129/T130/T136/T138', 'lab cl9-choice-production on ' + A39],
             need='none', from_t140=0),
    78: dict(have=['cl22 leader reply: E:\\civ5-cl22-20261019\\work\\state22-0x\\saves\\T140.c5rt',
                   'cl6-diplomacy (two introductions) on AutoSave_Post_0128 T128',
                   'R12 organic continuation from ' + A39 + ': coop-war request state 30 at T162 (D:\\civ5-r12, '
                   'not rechecked)', 'R6 diplomacy: tiny_map new game, state 28 at T52'],
             need='demand / denounce warning / stop converting/digging/spying: no producer; a CL5-style native lab '
                  'per AI message', from_t140=None),
    79: dict(have=[M4 + ': research T134, deal offers T128-T133',
                   'labs cl9-choice-{research,research_free,research_steal,policy,policy_branch,ideology,tenet,'
                   'ideology_switch,pantheon,religion_found,religion_enhance,reformation,great_person,'
                   'faith_great_person} on ' + A39], need='none (each blocking chooser has a lab); natural policy ~T143',
             from_t140=0),
    80: dict(have=[M4 + ' (CL12/CL16 method)', T140], need='none (a new city-state quest arrives naturally after T140)',
             from_t140=0),
    81: dict(have=['lab cl7-case-minor_{gift_gold,gift_unit,bully_gold,bully_unit} on ' + A39 + ' (meets the first '
                   'peaceful city-state -> greeting)'], need='none', from_t140=0),
    82: dict(have=['unit-attack_city Lua lab (host/fixtures/r12_unit_cases.lua, AI declares war)', T140],
             need='none for the popup: a human move into a closed-border major from T140 (DeclareWarMove); the '
                  'answer needs a declare_war command, absent from host/core/commands.h', from_t140=0),
    83: dict(have=['lab cl7-case-golden_age (artist), cl7-case-great_work (writer) on ' + A39,
                   M4 + ': TechAward T134, city event T139'],
             need='new era: Medieval projection or a lab Team:SetHasTech(a Medieval tech); wonder: own wonder build '
                  '(Lua SetNumRealBuilding lab); natural wonder: reveal plot lab', from_t140='1 turn with labs'),
    84: dict(have=[T140, 'any T128/T139 load'], need='none (player-opened); Corporations/Vassalage/Espionage only after '
                  'their tech/era', from_t140=0),
}


def covered(save):
    """True: an existing save/lab reaches every window state of the row; False: a new save/lab is needed; None: the
    row is NOT REACHABLE in the owner game."""
    return None if save['need'].startswith('NOT REACHABLE') else save['need'].startswith('none')


def suffix(context):
    return context.rsplit('/', 1)[1]


def tech_graph(con):
    graph = {t: (era, cost, []) for t, era, cost in con.execute('select Type, Era, Cost from Technologies')}
    for tech, pre in con.execute('select TechType, PrereqTech from Technology_PrereqTechs'):
        graph[tech][2].append(pre)
    return graph


def known_techs(graph, owner):
    return {t for t, v in graph.items() if v[0] == 'ERA_ANCIENT'} | set(owner['classical_known'])


def closure(target, graph, known):
    need, stack = set(), [target]
    while stack:
        tech = stack.pop()
        if tech in known or tech in need:
            continue
        need.add(tech)
        stack += graph[tech][2]
    return need


def cost(techs, graph, scale):
    return sum(graph[t][1] for t in techs) * scale


def era_target(era, graph, owner):
    """(beakers, tech): the cheapest tech of ERA by prerequisite-closure cost."""
    known = known_techs(graph, owner)
    return min((cost(closure(t, graph, known), graph, owner['cost_scale']), t) for t, v in graph.items() if v[0] == era)


def project(beakers_needed, owner):
    """First turn at which research accumulated from owner['turn'] reaches beakers_needed (geometric growth)."""
    if beakers_needed <= 0:
        return owner['turn']
    g, b = owner['growth'], owner['beakers']
    if g == 0:
        return owner['turn'] + math.ceil(beakers_needed / b)
    return owner['turn'] + math.ceil(math.log(1 + beakers_needed * g / b) / math.log(1 + g))


def tech_turn(tech, graph, owner):
    need = closure(tech, graph, known_techs(graph, owner))
    return project(cost(need, graph, owner['cost_scale']), owner), len(need)


def first_turn(name, rules, graph, owner, lead=None, memo=None):
    memo = {} if memo is None else memo
    if name in memo:
        return memo[name]
    row, kind, arg, _ = rules[name]
    if kind == 'seen':
        turn, how = arg, 'SEEN T%d on the owner path' % arg
    elif kind == 'organic':
        turn, how = arg, 'OBSERVED T%d on the R12 organic continuation' % arg
    elif kind == 'faith':
        turn, how = arg, 'faith projection T%d' % arg
    elif kind == 'now':
        turn, how = owner['turn'], 'ON DEMAND from T%d (player action)' % owner['turn']
    elif kind == 'tech':
        turn, n = tech_turn(arg, graph, owner)
        how = '%s: %d techs to research' % (arg, n)
    elif kind == 'anytech':
        turn, n = tech_turn(arg, graph, owner)
        how = '%s: owner T%d (%d techs)' % (arg, turn, n)
        if lead:
            ai, _ = tech_turn(arg, graph, lead)
            how += ', leading AI T%d' % ai
            turn = min(turn, ai)
    elif kind == 'era':
        if owner['era'] == arg:
            turn, how = owner['turn'], 'current era'
        else:
            beakers, tech = era_target(arg, graph, owner)
            turn, how = project(beakers, owner), '%s via %s' % (arg, tech)
    elif kind == 'after':
        base = first_turn(arg[0], rules, graph, owner, lead, memo)[0]
        turn, how = (None, 'after ' + arg[0]) if base is None else (base + arg[1], '%s + %d' % arg)
    elif kind == 'every':
        elapsed = owner['turn'] - owner['start_turn'] + 1
        turn, how = owner['start_turn'] + -(-elapsed // arg) * arg, 'every %d elapsed turns' % arg
    elif kind == 'never':
        turn, how = None, 'NOT REACHABLE'
    else:
        raise ValueError(kind)
    memo[name] = (turn, how)
    return turn, how


def build(windows, rules, graph, owner, saves, lead=None, goal=GOAL):
    out, unmapped, memo = [], [], {}
    for w in windows:
        name = suffix(w['context'])
        if name not in rules:
            unmapped.append(name)
            continue
        row, kind, arg, condition = rules[name]
        turn, how = first_turn(name, rules, graph, owner, lead, memo)
        out.append(dict(window=name, context=w['context'], row=row, priority=w['priority'], blocking=w['blocking'],
            popups=w['popup_types'], raised_by={p: sorted({s['function'] for s in v}) for p, v in w['native_raise'].items()},
            kind=kind, condition=condition, first_turn=turn, estimate=how,
            reachable=turn is not None, before_goal=turn is not None and turn <= goal))
    rows = {}
    for w in out:
        rows.setdefault(w['row'], []).append(w)
    order = []
    for row, ws in rows.items():
        turns = [w['first_turn'] for w in ws if w['first_turn'] is not None]
        order.append(dict(row=row, first_turn=min(turns) if turns else None,
            windows={w['window']: w['first_turn'] for w in ws}, save=saves.get(row)))
    order.sort(key=lambda r: (r['first_turn'] is None, r['first_turn'] or 0, r['row']))
    return dict(windows=out, rows=order, unmapped=unmapped,
        after_goal=sorted(w['window'] for w in out if w['reachable'] and not w['before_goal']),
        not_reachable=sorted(w['window'] for w in out if not w['reachable']))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--db', type=Path, default=DB)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args(argv)
    con = sqlite3.connect('file:%s?mode=ro' % args.db.as_posix(), uri=True)
    graph = tech_graph(con)
    con.close()
    windows = json.loads(CL28.read_text(encoding='utf-8'))['windows']
    result = build(windows, RULES, graph, OWNER, SAVES, LEAD_AI)
    eras = {}
    for era in ('ERA_MEDIEVAL', 'ERA_RENAISSANCE', 'ERA_INDUSTRIAL', 'ERA_MODERN'):
        beakers, tech = era_target(era, graph, OWNER)
        eras[era] = dict(via=tech, beakers=round(beakers), owner_turn=project(beakers, OWNER),
                         lead_ai_turn=project(era_target(era, graph, LEAD_AI)[0], LEAD_AI))
    techs = {t: dict(owner_turn=tech_turn(t, graph, OWNER)[0], lead_ai_turn=tech_turn(t, graph, LEAD_AI)[0])
             for t in ('TECH_PRINTING_PRESS', 'TECH_CIVIL_SERVICE', 'TECH_ARCHAEOLOGY', 'TECH_CORPORATIONS')}
    ws = result['windows']
    summary = dict(windows=len(ws), with_condition=sum(bool(w['condition']) for w in ws),
        with_turn=sum(w['first_turn'] is not None for w in ws), not_reachable=len(result['not_reachable']),
        after_goal=len(result['after_goal']), rows=len(result['rows']),
        rows_covered=sum(covered(r['save']) is True for r in result['rows']),
        rows_needing_save=sum(covered(r['save']) is False for r in result['rows']),
        rows_not_reachable=sum(covered(r['save']) is None for r in result['rows']))
    doc = dict(schema='lg1-window-map/1', goal_turn=GOAL, db=str(args.db), cl28=str(CL28.relative_to(ROOT)),
        owner=dict(OWNER, known=sorted(known_techs(graph, OWNER))), lead_ai=LEAD_AI, era_projection=eras,
        tech_projection=techs, summary=summary, **result)
    args.out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(summary))
    print(json.dumps(eras), json.dumps(techs))
    print([(r['row'], r['first_turn']) for r in result['rows']])
    return doc


if __name__ == '__main__':
    main()
