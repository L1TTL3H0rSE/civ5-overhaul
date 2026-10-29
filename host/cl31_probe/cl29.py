"""CL29 (decision 163): the long-game windows on the client path after T140. Each new blocking window is delivered as the
client meets it (NotificationPanel GenericLeftClick -> notification_activate -> the queued BUTTONPOPUP record ->
Events.SerialEventGameMessagePopup to the installed popup contexts) and its natives are counted (the CL21 chain census);
rows 70-78's admitted reads in the client form and their refused forms (the CL24 method, state hash unchanged); the
staged answers' routes (refused when their blocker is absent: nothing applied, state equal); row 77's CityView controls
inside the returned production choice (one command each); row 78's leader reads in the leader window."""
import ctypes as c
import json
import sqlite3
from m4 import TRACE_SINCE, mark, state_hash, drain_all
from common import WORK, cl3

# Blocking types (CvEnums.h EndTurnBlockingTypes) without a CL5 policy row -> the answer command (lowest symbol/x first).
EXTRA = {4: ('diplo_vote',), 12: ('great_person_choice',), 17: ('maya_bonus_choice',), 18: ('faith_great_person_choice',),
         21: ('archaeology_choice',), 27: ('city_puppet', 'city_annex', 'city_raze', 'city_liberate')}

# Installed popup handlers, not callers that merely queue the same popup type. GenericPopup
# owns the PuppetCityPopup layout; its absent framework must not produce a successful census.
POPUP_CONTEXTS = {
    'CITY_CAPTURED': 'GenericPopup', 'CHOOSE_ARCHAEOLOGY': 'ChooseArchaeology',
    'CHOOSE_FAITH_GREAT_PERSON': 'ChooseFaithGreatPerson', 'CHOOSE_FREE_GREAT_PERSON': 'ChooseFreeItem',
    'CHOOSE_IDEOLOGY': 'ChooseIdeology', 'DIPLO_VOTE': 'DiploVotePopup', 'CHOOSE_MAYA_BONUS': 'ChooseMayaBonus',
    'LEAGUE_OVERVIEW': 'LeagueOverview', 'FOUND_PANTHEON': 'ChoosePantheon', 'FOUND_RELIGION': 'ChooseReligion',
    'MODDER_10': 'EventChoicePopup', 'MODDER_8': 'EventChoicePopupCity', 'MODDER_12': 'EspionageChoicePopup',
    'CHOOSEPOLICY': 'SocialPolicyPopup', 'TECH_AWARD': 'TechAwardPopup', 'WHOS_WINNING': 'WhosWinningPopup',
    'WONDER_COMPLETED_ACTIVE_PLAYER': 'WonderPopup', 'GOLDEN_AGE_REWARD': 'GoldenAgePopup', 'NEW_ERA': 'NewEraPopup',
    'NATURAL_WONDER_REWARD': 'NaturalWonderPopup', 'GREAT_PERSON_REWARD': 'GreatPersonRewardPopup',
    'CITY_STATE_DIPLO': 'CityStateDiploPopup', 'CITY_STATE_GREETING': 'CityStateDiploPopup', 'CITY_STATE_MESSAGE': 'CityStateDiploPopup',
    'MODDER_9': 'EventPopup', 'MODDER_7': 'CityEventPopup', 'BARBARIAN_CAMP_REWARD': 'BarbarianCampPopup',
    'GOODY_HUT_REWARD': 'GoodyHutPopup', 'TEXT': 'TextPopup', 'NOTIFICATION_LOG': 'NotificationLogPopup',
}


def delivery_problem(shown, target, loaded):
    if not target: return 'popup consumer has not been qualified'
    if not loaded or not loaded.get('ok'): return 'popup consumer did not load successfully'
    if not shown.get('ok') or shown.get('listener_errors'): return 'popup dispatch or listener failed'
    if shown.get('refused'): return 'popup native refused'
    contexts = shown.get('contexts') or {}
    if any(r.get('error_count', 0) or r.get('errors') or r.get('refused') for r in contexts.values()):
        return 'popup census handler failed'
    reached = contexts.get(target) or {}
    if not reached.get('calls') or not reached.get('natives'): return 'popup consumer native chain was not reached'
    return None


def choose(legal, observation):
    """The CL5 policy's missing rows: one offered answer of the window's command type (city fate: puppet first)."""
    types = EXTRA.get(observation['mandatory']['blocking_type'], ())
    rows = [a for a in legal['commands'] if a['type'] in types]
    return min(rows, key=lambda a: (types.index(a['type']), a['symbol'], a['unit'], a['x'], a['y'])) if rows else None


def chains(core):
    return core.execute('return CL21Chains', 1)[0] or {}


def chain_delta(old, new):
    rows = {}
    for n, r in new.items():
        o = old.get(n) or {}
        if r['calls'] == o.get('calls', 0): continue
        refused = {k: v - (o.get('refused') or {}).get(k, 0) for k, v in (r.get('refused') or {}).items() if v - (o.get('refused') or {}).get(k, 0)}
        names = {k: v - (o.get('names') or {}).get(k, 0) for k, v in (r.get('names') or {}).items() if v - (o.get('names') or {}).get(k, 0)}
        rows[n] = dict(calls=r['calls'] - o.get('calls', 0), natives=r['natives'] - o.get('natives', 0), refused=refused,
                       names=names,
                       error_count=r.get('error_count', 0) - o.get('error_count', 0),
                       errors=(r.get('errors') or [])[len(o.get('errors') or []):])
    return rows


def popup_census(core, out, reply):
    """The client's delivery of a returned blocking choice: the blocking notification's GenericLeftClick inside
    civ5core_lua_pending_response (notification_activate), the BUTTONPOPUP record it queues, then
    Events.SerialEventGameMessagePopup(popupInfo) to every installed context; per-context natives and refusals."""
    from r129 import body, NOTIFICATION
    value = dict(turn=reply.get('turn'), blocking=reply.get('blocking_type'))
    lookup = int(core.execute('return Players[0]:GetEndTurnBlockingNotificationIndex()', 1)[0]); value['notification'] = lookup
    if lookup < 0: return dict(value, status='NOT RUN', reason='no blocking notification index')
    cl3.signature(core.dll, 'civ5core_lua_push_notification', c.c_int, [c.c_uint64, c.c_void_p, c.c_int])
    top = core.lua.lua_gettop(core.state); count = core.dll.civ5core_lua_push_notification(core.handle, core.state, lookup)
    core.checked(count > 0); data = [core.value(top + i + 1) for i in range(count)]; core.lua.lua_settop(core.state, top)
    click = body(NOTIFICATION, 'local function GenericLeftClick( Id )', 'local function GenericRightClick')
    core.execute('Map_GetPlot=Map.GetPlot;g_mouseExit=true;g_ActiveNotifications={[%d]=1}\n'
                 'g_NotificationButtons={[1]={Sequence=1,{%s}}}\n' % (lookup, ','.join(json.dumps(v) for v in data))
                 + click.replace('local function GenericLeftClick( Id )', 'function CL29GenericLeftClick()\nlocal Id=%d' % lookup, 1))
    drain_all(core)
    log = out / 'core/core_requests.jsonl'
    lines = len(log.read_text().splitlines()) if log.is_file() else 0
    # CL30: the click itself (notification_activate) is hashed too (state30-04: T140 differed from the policy path's).
    clicked_before = state_hash(core, out, 'cl29_popup_%s_click_before' % value['turn'])
    m = mark(core); ok, error = core.respond('CL29GenericLeftClick')
    value['click'] = dict(returned=ok, error=error or None, **core.execute(TRACE_SINCE % m, 1)[0],
                          submitted=[json.loads(l)['request'] for l in log.read_text().splitlines()[lines:]] if log.is_file() else [])
    records = drain_all(core); popup = next((r for r in records if str(r.get('name', '')).endswith('AddPopup')), None)  # CL31: not ui.AddPopupText
    value = deliver(core, out, value, popup, clicked_before)
    if value['status'] in ('STOPPED', 'NOT RUN'): return value
    value['status'] = 'PASS' if value['status'] == 'PASS' and value['click']['returned'] == 1 else 'FAIL'
    print('CL29 popup', value['turn'], value['blocking'], value['popup_name'], value['status'], 'refusals', value['window_refusals'],
          {n: r['refused'] for n, r in value['delivery']['contexts'].items() if r['refused']}, flush=True)
    return value


def popup_args(popup):
    info = {f['name']: f['value'] for f in (popup or {}).get('payload', [])}.get('kPopup', {})
    return dict(Type=info.get('eButtonPopupType'), Data1=info.get('iData1'), Data2=info.get('iData2'), Data3=info.get('iData3'),
                Option1=info.get('bOption1'), Option2=info.get('bOption2'), Text=info.get('szText'), Data4=info.get('iFlags'), Data5=0, Priority=10000)


def deliver(core, out, value, popup, clicked_before=None):
    """Events.SerialEventGameMessagePopup(popupInfo) of a queued BUTTONPOPUP record to every installed context: natives,
    refusals per context, state hash around the delivery. CL31: also the non-blocking popups (splashes, overviews) the
    engine queues during a turn, delivered at the start of the human turn as the client's popup queue shows them."""
    args = popup_args(popup)
    value.update(popup_record=popup and popup.get('name'), popup_info=args)
    if args['Type'] is None: return dict(value, status='STOPPED', reason='activation queued no popup record')
    value['popup_name'] = core.execute('for k,v in pairs(ButtonPopupTypes) do if v==%d then return k end end return "?"' % int(args['Type']), 1)[0]
    popupinfo = '{' + ','.join(f'{k}={str(v).lower() if isinstance(v, bool) else json.dumps(v)}' for k, v in args.items() if v is not None) + '}'
    before = state_hash(core, out, 'cl29_popup_%s_before' % value['turn'])
    value.update(click_state_before=clicked_before, click_state_equal=clicked_before == before)
    old = chains(core); m = mark(core)
    shown = core.execute('local ok,err=pcall(Events.SerialEventGameMessagePopup,%s);local e=CL16ListenerErrors;CL16ListenerErrors={};'
                         'return {ok=ok,err=tostring(err),listener_errors=e}' % popupinfo, 1)[0]
    shown.update(core.execute(TRACE_SINCE % m, 1)[0]); shown['contexts'] = chain_delta(old, chains(core))
    after = state_hash(core, out, 'cl29_popup_%s_after' % value['turn'])
    value.update(delivery=shown, state_equal=before == after, state_before=before, state_after=after)
    refusals = sum(shown['refused'].values()) + sum(sum(r['refused'].values()) for r in shown['contexts'].values())
    value['window_refusals'] = refusals
    target = POPUP_CONTEXTS.get(value['popup_name'].removeprefix('BUTTONPOPUP_'))
    loaded = getattr(core, 'cl31_context_load', {}).get(target)
    problem = delivery_problem(shown, target, loaded)
    value.update(consumer=target, consumer_load=loaded, delivery_ok=problem is None, reason=problem)
    value['status'] = ('NOT RUN' if not target or not loaded else 'FAIL') if problem else ('PASS' if value['state_equal'] else 'FAIL')
    return value


MUTATIONS = ('Player.AddNotification',)


def splash_census(core, out, turn, popup):
    """CL31 (rows 83/84): the first record of each non-blocking popup type met in a turn's callback stream."""
    value = deliver(core, out, dict(turn=turn, blocking=None, kind='queued'), popup)
    # Q-100 qualifies only MODDER_7's CityEventPopup.lua:140 owner:AddNotification.
    # Use this delivery's consumer chain, never another listener's or an earlier call.
    # The trace still does not independently attribute every changed state byte.
    context = ((value.get('delivery') or {}).get('contexts') or {}).get(value.get('consumer')) or {}
    names = context.get('names') or {}
    value['own_mutations'] = sorted(n for n in names if n in MUTATIONS)
    if (value.get('popup_name') == 'BUTTONPOPUP_MODDER_7' and value.get('consumer') == 'CityEventPopup'
            and value.get('delivery_ok') and not value.get('state_equal') and names.get('Player.AddNotification', 0) > 0):
        value['status'] = 'PASS'; value['state_change'] = 'original popup called ' + ', '.join(value['own_mutations']) + '; exact byte attribution not established'
    print('CL31 queued popup', turn, value.get('popup_name'), value['status'], 'refusals', value.get('window_refusals'),
          {n: r['refused'] for n, r in (value.get('delivery') or {}).get('contexts', {}).items() if r['refused']}, flush=True)
    return value


# Rows 70-77: the blocking popups' reads in the client's form (source line) and the refused forms. cp/c = the capital's plot/city,
# t = the active team, o = the lowest other living major.
READS = [
    ('70 LeagueOverview.lua:1039 IsProcessingMessages', 'Game.IsProcessingMessages()', True),
    ('70 refused argument', 'Game.IsProcessingMessages(1)', False),
    ('79 CP TechPanel GetObserverUIOverridePlayer', 'Game.GetObserverUIOverridePlayer()', True),
    ('71 PuppetCityPopup.lua:23 GetPreviousOwner', 'c:GetPreviousOwner()', True),
    ('71 PuppetCityPopup.lua:56 GetLiberationPreviewString', 'Players[0]:GetLiberationPreviewString(o,c,c:IsCapital(),0)', True),
    ('71 PuppetCityPopup.lua:72 GetWarmongerPreviewString', 'Players[0]:GetWarmongerPreviewString(o,c,0)', True),
    ('71 refused owner -1', 'Players[0]:GetWarmongerPreviewString(-1,c,0)', False),
    ('71 refused owner 64', 'Players[0]:GetLiberationPreviewString(64,c,false,0)', False),
    ('71 refused city nil', 'Players[0]:GetWarmongerPreviewString(o,nil,0)', False),
    ('71 refused to-player 64', 'Players[0]:GetWarmongerPreviewString(o,c,0,64)', False),
    ('72 ChooseArchaeologyPopup.lua:97 HasAvailableGreatWorkSlot', 'Players[0]:HasAvailableGreatWorkSlot(GameInfo.GreatWorkSlots.GREAT_WORK_SLOT_ART_ARTIFACT.ID)', True),
    ('72 refused slot -1', 'Players[0]:HasAvailableGreatWorkSlot(-1)', False),
    ('72 refused slot past the table', 'Players[0]:HasAvailableGreatWorkSlot(100000)', False),
    ('72 GetNextDigCompletePlot', 'Players[0]:GetNextDigCompletePlot()', True),
    ('72 GetWrittenArtifactCulture', 'Players[0]:GetWrittenArtifactCulture()', True),
    ('72 Plot GetArchaeologyArtifactType', 'cp:GetArchaeologyArtifactType()', True),
    ('72 Plot GetArchaeologyArtifactEra', 'cp:GetArchaeologyArtifactEra()', True),
    ('72 Plot GetArchaeologyArtifactPlayer1', 'cp:GetArchaeologyArtifactPlayer1()', True),
    ('72 Plot GetArchaeologyArtifactPlayer2', 'cp:GetArchaeologyArtifactPlayer2()', True),
    ('72 Plot GetArchaeologyArtifactWork', 'cp:GetArchaeologyArtifactWork()', True),
    ('72 Plot HasWrittenArtifact', 'cp:HasWrittenArtifact()', True),
    ('72 refused GetArtifactName on a plot without a record (it would write one)', 'Game.GetArtifactName(cp)', False),
    ('75 ChooseMayaBonus GetNumMayaBoosts', 'Players[0]:GetNumMayaBoosts()', True),
    ('75 IsFreeMayaGreatPersonChoice', 'Players[0]:IsFreeMayaGreatPersonChoice()', True),
    ('75 IsProphetValid', 'Players[0]:IsProphetValid()', True),
    ('75 ChooseMayaBonus.lua:42 GetUnitBaktun', 'Players[0]:GetUnitBaktun(GameInfoTypes.UNIT_GREAT_GENERAL)', True),
    ('75 refused unit -1', 'Players[0]:GetUnitBaktun(-1)', False),
    ('75 refused unit 0.5', 'Players[0]:GetUnitBaktun(0.5)', False),
    # CL30: spy 0 of a player without spies hit VP's GetSpyByID PRECONDITION (state30-01, T141) -> refused; the admitted form
    # needs an own spy (EspionageChoicePopup is raised only for one), which the owner path does not have before Medieval.
    ('74 refused spy 0 without spies (CL30)', 'c:IsCityEventChoiceValidEspionage(0,-1,0,0)', False),
    ('74 refused spy -1 (CL30)', 'c:IsCityEventChoiceValidEspionage(0,-1,-1,0)', False),
    ('74 refused values for an event with spy 0 without spies (CL30)', 'Players[0]:GetEspionageValues(GameInfo.CityEvents()().ID,0)', False),
    ('74 EspionageChoicePopup GetEspionageValues', 'Players[0]:GetEspionageValues(-1,0)', True),
    ('74 refused spy owner 64', 'c:IsCityEventChoiceValidEspionage(0,-1,0,64)', False),
    ('74 refused choice past the table', 'c:IsCityEventChoiceValidEspionage(100000,-1,0,0)', False),
    ('74 refused event -2', 'Players[0]:GetEspionageValues(-2,0)', False),
    ('72/74 UI.LookAt (camera)', 'UI.LookAt(cp,0)', True),
    ('71/77 UI.SetCityScreenViewingMode', 'UI.SetCityScreenViewingMode(0)', True),
    ('76 DiploVotePopup.lua:42 IsEverAlive', 't:IsEverAlive()', True),
    ('76 DiploVotePopup.lua:53 GetLeaderID', 't:GetLeaderID()', True),
]
# Row 78 in the leader window (speaker = the message's AI, h = the human).
# CL31 (rows 80-82, 84): the informational windows' reads (CL28 gaps) in the client's form, in a returned choice and inside
# an answer transaction. m = the lowest living met city-state, o = the lowest other living major, t = the active team.
INFO_SETUP = ('t=Teams[Players[0]:GetTeam()];o=-1;for p=1,62 do local x=Players[p] if x and x:IsAlive() and x:IsMajorCiv() then o=p;break end end;'
    'm=-1;for p=0,63 do local x=Players[p] if x and x:IsAlive() and x:IsMinorCiv() and t:IsHasMet(x:GetTeam()) then m=p;break end end;'
    'mp=Players[m];c=Players[0]:GetCapitalCity();cp=c:Plot();q=MinorCivQuestTypes.MINOR_CIV_QUEST_KILL_CAMP')
INFO = [
    ('80 NotificationPanel.lua:924 CanMajorWithdrawProtection', 'mp:CanMajorWithdrawProtection(0)', True),
    ('80 :834 GetActiveQuestForPlayer', 'mp:GetActiveQuestForPlayer(0)', True),
    ('80 :956 GetDoFCounter', 'Players[0]:GetDoFCounter(o)', True),
    ('80 :1702 GetMinorCivType', 'mp:GetMinorCivType()', True),
    ('80 :1337 GetQuestData2', 'mp:GetQuestData2(0,q)', True),
    ('80 :928 GetTurnLastPledgedProtectionByMajor', 'mp:GetTurnLastPledgedProtectionByMajor(0)', True),
    ('80 :830 IsMinorCivActiveQuestForPlayer', 'mp:IsMinorCivActiveQuestForPlayer(0,q)', True),
    ('80 :1150 GetScoreFromCities', 'Players[o]:GetScoreFromCities()', True),
    ('80 :1151 GetScoreFromPopulation', 'Players[o]:GetScoreFromPopulation()', True),
    ('80 :1152 GetScoreFromLand', 'Players[o]:GetScoreFromLand()', True),
    ('80 :1153 GetScoreFromWonders', 'Players[o]:GetScoreFromWonders()', True),
    ('80 :1155 GetScoreFromTechs', 'Players[o]:GetScoreFromTechs()', True),
    ('80 :1156 GetScoreFromFutureTech', 'Players[o]:GetScoreFromFutureTech()', True),
    ('80 :1160 GetScoreFromVassals', 'Players[o]:GetScoreFromVassals()', True),
    ('80 :1164 GetScoreFromMinorAllies', 'Players[o]:GetScoreFromMinorAllies()', True),
    ('80 :1165 GetScoreFromMilitarySize', 'Players[o]:GetScoreFromMilitarySize()', True),
    ('80 :1169 GetScoreFromReligion', 'Players[o]:GetScoreFromReligion()', True),
    ('80 :1172 GetScoreFromPolicies', 'Players[o]:GetScoreFromPolicies()', True),
    ('80 :1174 GetScoreFromGreatWorks', 'Players[o]:GetScoreFromGreatWorks()', True),
    ('80 :1217 IsConnected', 'Players[o]:IsConnected()', True),
    ('80 :1691 IsPotentiallyAlive', 'Players[o]:IsPotentiallyAlive()', True),
    ('80 :496 Team.GetLeaderID', 'Teams[Players[o]:GetTeam()]:GetLeaderID()', True),
    ('80 :1024 Team.GetNumTurnsLockedIntoWar', 't:GetNumTurnsLockedIntoWar(Players[o]:GetTeam())', True),
    ('80 refused DoFCounter player 64', 'Players[0]:GetDoFCounter(64)', False),
    ('80 refused quest player 64', 'mp:GetActiveQuestForPlayer(64)', False),
    ('80 refused quest type -1', 'mp:GetQuestData2(0,-1)', False),
    ('80 refused locked war team 64', 't:GetNumTurnsLockedIntoWar(64)', False),
    ('80 refused DoBeginDiploWithHuman (mutation)', 'Players[o]:DoBeginDiploWithHuman()', False),
    ('81 CityStateDiploPopup.lua:1201 CanMajorBullyUnit', 'mp:CanMajorBullyUnit(0)', True),
    ('81 :629 CanMajorBuyout', 'mp:CanMajorBuyout(0)', True),
    ('81 :1041 CanMajorGiftTileImprovement', 'mp:CanMajorGiftTileImprovement(0)', True),
    ('81 :655 CanMajorMarry', 'mp:CanMajorMarry(0)', True),
    ('81 :634 GetAlliedTurns', 'mp:GetAlliedTurns()', True),
    ('81 :626 GetBuyoutCost', 'mp:GetBuyoutCost(0)', True),
    ('81 :980 GetFriendshipFromGoldGift', 'mp:GetFriendshipFromGoldGift(0,250)', True),
    ('81 :1019 GetFriendshipFromUnitGift', 'mp:GetFriendshipFromUnitGift(0,false,true)', True),
    ('81 :1039 GetGiftTileImprovementCost', 'mp:GetGiftTileImprovementCost(0)', True),
    ('81 :1023 GetIncomingUnitCountdown', 'mp:GetIncomingUnitCountdown(0)', True),
    ('81 :1213 GetMajorBullyAnnexDetails', 'mp:GetMajorBullyAnnexDetails(0)', True),
    ('81 :1184 GetMajorBullyGoldDetails', 'mp:GetMajorBullyGoldDetails(0)', True),
    ('81 :1200 GetMajorBullyUnitDetails', 'mp:GetMajorBullyUnitDetails(0)', True),
    ('81 :652 GetMarriageCost', 'mp:GetMarriageCost(0)', True),
    ('81 :1182 GetMinorCivBullyGoldAmount', 'mp:GetMinorCivBullyGoldAmount(0)', True),
    ('81 :1196 GetMinorCivBullyGoldAmount(.., true)', 'mp:GetMinorCivBullyGoldAmount(0,true)', True),
    ('81 :533 GetMinorCivTrait', 'mp:GetMinorCivTrait()', True),
    ('81 :295 GetPersonality', 'mp:GetPersonality()', True),
    ('81 :595 GetPledgeProtectionInvalidReason', 'mp:GetPledgeProtectionInvalidReason(0)', True),
    ('81 :1173 GetRestingPointChange', 'mp:GetRestingPointChange(0)', True),
    ('81 :632 IsAbleToAnnexCityStates', 'Players[0]:IsAbleToAnnexCityStates()', True),
    ('81 :1212 IsBullyAnnex', 'Players[0]:IsBullyAnnex()', True),
    ('81 :658 IsDiplomaticMarriage', 'Players[0]:IsDiplomaticMarriage()', True),
    ('81 :538 IsMinorCivUnitSpawningDisabled', 'mp:IsMinorCivUnitSpawningDisabled(0)', True),
    ('81 :518 IsMinorWarQuestWithMajorActive', 'mp:IsMinorWarQuestWithMajorActive(o)', True),
    ('81 :423 IsPeaceBlocked', 'mp:IsPeaceBlocked(t:GetID())', True),
    ('81 :498 IsProtectedByMajor', 'mp:IsProtectedByMajor(0)', True),
    ('81 :375 Plot.GetNumResource', 'cp:GetNumResource()', True),
    ('81 :352 Map.GetPlotXY', 'Map.GetPlotXY(cp:GetX(),cp:GetY(),1,0)', True),
    ('81 refused bully player 64', 'mp:GetMajorBullyGoldDetails(64)', False),
    ('81 refused DoMinorGoldGift (mutation)', 'Game.DoMinorGoldGift(m,250)', False),
    ('82 DeclareWarPopup GetRelationshipDuration', 'Game.GetRelationshipDuration()', True),
    ('82 GetCivilizationDescriptionKey', 'Players[o]:GetCivilizationDescriptionKey()', True),
    ('82 GetDenouncedPlayerCounter', 'Players[0]:GetDenouncedPlayerCounter(o)', True),
    ('82 IsHasDefensivePactWithPlayer', 'Players[0]:IsHasDefensivePactWithPlayer(o)', True),
    ('82 Plot.GetTeam', 'cp:GetTeam()', True),
    ('82 Plot.IsCity', 'cp:IsCity()', True),
    ('82 Team.GetNameKey', 'Teams[Players[o]:GetTeam()]:GetNameKey()', True),
    ('82 Team.IsMinorCiv', 'Teams[Players[o]:GetTeam()]:IsMinorCiv()', True),
    ('82 Team.IsOpenBordersTradingAllowedWithTeam', 't:IsOpenBordersTradingAllowedWithTeam(Players[o]:GetTeam())', True),
    ('82 GetTradeRoutes', 'Players[0]:GetTradeRoutes()', True),
    ('82 GetTradeRoutesToYou', 'Players[0]:GetTradeRoutesToYou()', True),
    ('82 refused SelectionListMove (mutation)', 'Game.SelectionListMove(cp,false,false,false)', False),
    ('84 NotificationLogPopup GetNumNotifications', 'Players[0]:GetNumNotifications()', True),
    ('84 GetNotificationStr', 'Players[0]:GetNotificationStr(0)', True),
    ('84 GetNotificationIndex', 'Players[0]:GetNotificationIndex(0)', True),
    ('84 GetNotificationTurn', 'Players[0]:GetNotificationTurn(0)', True),
    ('84 GetNotificationDismissed', 'Players[0]:GetNotificationDismissed(0)', True),
    ('84 IsInstantYieldNotificationDisabled', 'Players[0]:IsInstantYieldNotificationDisabled(0)', True),
    ('84 WhosWinning GetNumWorldWonders', 'Game.GetNumWorldWonders()', True),
    ('84 refused Game.Rand (RNG mutation)', 'Game.Rand(10,"CL31")', False),
    ('84 refused SetInstantYieldNotificationDisabled (mutation)', 'Players[0]:SetInstantYieldNotificationDisabled(0,true)', False),
]


LEADER = [
    ('78 DiscussionDialog GetBorderPromiseDuration', 'Game.GetBorderPromiseDuration()', True),
    ('78 GetExpansionPromiseDuration', 'Game.GetExpansionPromiseDuration()', True),
    ('78 GetMilitaryPromiseDuration', 'Game.GetMilitaryPromiseDuration()', True),
    ('78 IsDoFMessageTooSoon', 's:IsDoFMessageTooSoon(0)', True),
    ('78 IsDenounceMessageTooSoon', 's:IsDenounceMessageTooSoon(0)', True),
    ('78 IsDontSettleMessageTooSoon', 's:IsDontSettleMessageTooSoon(0)', True),
    ('78 IsStopSpyingMessageTooSoon', 's:IsStopSpyingMessageTooSoon(0)', True),
    ('78 MoveRequestTooSoon', 's:MoveRequestTooSoon(0)', True),
    ('78 IsAskedToStopConverting', 's:IsAskedToStopConverting(0)', True),
    ('78 IsAskedToStopDigging', 's:IsAskedToStopDigging(0)', True),
    ('78 IsActHostileTowardsHuman', 's:IsActHostileTowardsHuman(0)', True),
    ('78 GetNegativeArchaeologyPoints', 's:GetNegativeArchaeologyPoints(0)', True),
    ('78 GetNegativeReligiousConversionPoints', 's:GetNegativeReligiousConversionPoints(0)', True),
    ('78 HasRecentIntrigueAbout', 's:HasRecentIntrigueAbout(0)', True),
    ('78 GetRecentIntrigueInfo', 'select(2,s:GetRecentIntrigueInfo(0))', True),
    ('78 CanRequestCoopWar', 's:CanRequestCoopWar(0,o)', True),
    ('78 OwnsReligion', 's:OwnsReligion()', True),
    ('78 LeaderHeadRoot Team.GetNumTurnsLockedIntoWar', 'Teams[s:GetTeam()]:GetNumTurnsLockedIntoWar(Players[0]:GetTeam())', True),
    ('78 refused player -1', 's:IsDoFMessageTooSoon(-1)', False),
    ('78 refused minor slot', 's:IsDenounceMessageTooSoon(%d)' % 50, False),
    ('78 refused player 0.5', 's:MoveRequestTooSoon(0.5)', False),
    ('78 refused intrigue 64', 's:HasRecentIntrigueAbout(64)', False),
    ('78 refused coop target 64', 's:CanRequestCoopWar(0,64)', False),
    ('78 refused team -1', 'Teams[s:GetTeam()]:GetNumTurnsLockedIntoWar(-1)', False),
]


def census(core, out, label, rows, setup, response=False):
    """Each read in the window (idle) and, with response=True, all admitted ones once more inside an answer transaction
    that stages nothing (the response is refused for lack of an answer; the reads' refusals are what is counted)."""
    core.execute(setup)
    before = state_hash(core, out, label + '_before'); result = []
    for name, lua, admitted in rows:
        m = mark(core)
        value = core.execute('local ok,v=pcall(function() return %s end);return {ok=ok,value=tostring(v)}' % lua, 1)[0]
        value.update(label=name, call=lua, expected='admitted' if admitted else 'refused', **core.execute(TRACE_SINCE % m, 1)[0])
        value['pass'] = value['ok'] == admitted and (admitted or 'refused' in value['value'])
        result.append(value)
    inside = None
    if response:
        core.execute('function CL29ResponseReads() CL29Inside={} %s end' % ' '.join(
            'CL29Inside[#CL29Inside+1]={pcall(function() return %s end)};' % lua for _, lua, a in rows if a))
        m = mark(core); ok, error = core.respond('CL29ResponseReads')
        inside = dict(returned=ok, error=error, **core.execute(TRACE_SINCE % m, 1)[0])
        inside['admitted_ok'] = core.execute('local n=0;for _,r in ipairs(CL29Inside or {}) do if r[1] then n=n+1 end end;return n', 1)[0]
        inside['admitted_total'] = sum(1 for _, _, a in rows if a)
    after = state_hash(core, out, label + '_after')
    value = dict(rows=result, passed=sum(r['pass'] for r in result), total=len(result), inside_response=inside,
                 state_before=before, state_after=after, state_equal=before == after)
    print('CL29 census', label, value['passed'], '/', value['total'], 'state_equal', value['state_equal'],
          'inside', inside and (inside['admitted_ok'], inside['admitted_total'], inside['refused']),
          [r['label'] for r in result if not r['pass']], flush=True)
    return value


def respond(core, out, name, body):
    log = out / 'core/core_requests.jsonl'
    core.execute('function %s() %s end' % (name, body))
    lines = len(log.read_text().splitlines()) if log.is_file() else 0
    m = mark(core); ok, error = core.respond(name)
    return dict(returned=ok, error=(error or '')[:300] or None, trace=core.execute(TRACE_SINCE % m, 1)[0],
                submitted=[json.loads(l) for l in log.read_text().splitlines()[lines:]] if log.is_file() else [])


def routes(core, out):
    """The staged answers of rows 71/72/75/76 at a returned choice whose blocker is another: each call stages its one command,
    the engine's preflight refuses it (blocker absent / native test), nothing is applied, the state hash is unchanged. Then the
    forms the bridge itself refuses (wrong arity, task without a shared command, project purchase)."""
    city = core.execute('return Players[0]:GetCapitalCity():GetID()', 1)[0]
    gp = core.execute('return GameInfoTypes.UNIT_GREAT_GENERAL', 1)[0]
    before = state_hash(core, out, 'cl29_routes_before')
    cases = {
        'archaeology (player, unit, choice)': 'Network.SendArchaeologyChoice(0,-1,1)',
        'Maya bonus': 'Network.SendMayaBonusChoice(0,%d)' % gp,
        'UN vote': 'Network.SendDiploVote(0)',
        'raze the capital (PuppetCityPopup.lua:97)': 'Network.SendDoTask(%d,TaskTypes.TASK_RAZE,-1,-1,false,false,false,false)' % city,
        'puppet an own city (:79)': 'Network.SendDoTask(%d,TaskTypes.TASK_CREATE_PUPPET,-1,-1,false,false,false,false)' % city,
        'liberate (:46)': 'Network.SendLiberateMinor(1,%d)' % city,
        'sell the palace': 'Network.SendSellBuilding(%d,GameInfoTypes.BUILDING_PALACE)' % city,
        'bridge refuses: disband task': 'Network.SendDoTask(%d,TaskTypes.TASK_DISBAND,-1,-1,false,false,false,false)' % city,
        'bridge refuses: project purchase': 'Game.CityPurchaseProject(Players[0]:GetCityByID(%d),0,GameInfoTypes.YIELD_GOLD)' % city,
        'bridge refuses: ChooseProduction without an annex': 'Players[0]:GetCityByID(%d):ChooseProduction()' % city,
        'bridge refuses: vote arity': 'Network.SendDiploVote(0,1)',
    }
    rows = {k: respond(core, out, 'CL29Route%d' % i, v) for i, (k, v) in enumerate(cases.items())}
    after = state_hash(core, out, 'cl29_routes_after')
    for k, r in rows.items():
        statuses = [s.get('reply', {}).get('status') if isinstance(s.get('reply'), dict) else s.get('status') for s in r['submitted']]
        r['statuses'] = statuses
        r['pass'] = r['returned'] != 1 and (k.startswith('bridge refuses') and not r['submitted'] or not k.startswith('bridge refuses') and len(r['submitted']) == 1)
    value = dict(rows=rows, passed=sum(r['pass'] for r in rows.values()), total=len(rows), state_equal=before == after,
                 state_before=before, state_after=after)
    print('CL29 routes', value['passed'], '/', value['total'], 'state_equal', value['state_equal'],
          {k: (r['submitted'][0].get('request') if r['submitted'] else None, (r['error'] or '')[:90]) for k, r in rows.items()}, flush=True)
    return value


def cityview(core, out):
    """Row 77 inside the returned production choice: EUI CityView's controls as the handlers send them, each one transaction
    staging one shared command (focus, avoid growth, buy plot, purchase), then the reverse focus/avoid-growth commands."""
    q = core.execute('local c=Players[0]:GetCapitalCity();local x,y=-1,-1;local cost=-1;'
                     'for _,p in ipairs(c:GetBuyablePlotList()) do local k=c:GetBuyPlotCost(p:GetX(),p:GetY());'
                     'if c:CanBuyPlotAt(p:GetX(),p:GetY(),false) and (cost<0 or k<cost) then x,y,cost=p:GetX(),p:GetY(),k end end;'
                     'local unit,ucost=-1,-1;for u in GameInfo.Units() do if c:IsCanPurchase(true,true,u.ID,-1,-1,YieldTypes.YIELD_GOLD) then '
                     'local k=c:GetUnitPurchaseCost(u.ID);if ucost<0 or k<ucost then unit,ucost=u.ID,k end end end;'
                     'return {city=c:GetID(),focus=c:GetFocusType(),avoid=c:IsForcedAvoidGrowth(),gold=Players[0]:GetGold(),x=x,y=y,plot_cost=cost,unit=unit,unit_cost=ucost}', 1)[0]
    city = q['city']; focus = 1 if q['focus'] != 1 else 2
    steps = [('SendSetCityAIFocus', 'Network.SendSetCityAIFocus(%d,%d)' % (city, focus), 'city_focus'),
             ('SendSetCityAIFocus back', 'Network.SendSetCityAIFocus(%d,%d)' % (city, q['focus']), 'city_focus'),
             ('SendSetCityAvoidGrowth', 'Network.SendSetCityAvoidGrowth(%d,%s)' % (city, 'false' if q['avoid'] else 'true'), 'city_avoid_growth'),
             ('SendSetCityAvoidGrowth back', 'Network.SendSetCityAvoidGrowth(%d,%s)' % (city, 'true' if q['avoid'] else 'false'), 'city_avoid_growth')]
    if q['x'] >= 0: steps.append(('SendCityBuyPlot', 'Network.SendCityBuyPlot(%d,%d,%d)' % (city, q['x'], q['y']), 'tile_purchase'))
    if q['unit'] >= 0: steps.append(('Game.CityPurchaseUnit', 'Game.CityPurchaseUnit(Players[0]:GetCityByID(%d),%d,YieldTypes.YIELD_GOLD)' % (city, q['unit']), 'city_purchase'))
    rows = []
    for i, (label, lua, kind) in enumerate(steps):
        before = state_hash(core, out, 'cl29_cityview_%d_before' % i)
        r = respond(core, out, 'CL29CityView%d' % i, lua); after = state_hash(core, out, 'cl29_cityview_%d_after' % i)
        sub = r['submitted']
        r.update(label=label, call=lua, kind=kind, state_changed=before != after,
                 pass_=r['returned'] == 1 and len(sub) == 1 and sub[0]['request'].split()[6] == kind)
        rows.append(r)
    value = dict(query=q, rows=rows, passed=sum(r['pass_'] for r in rows), total=len(rows))
    print('CL29 CityView', value['passed'], '/', value['total'], [(r['label'], r['returned'], [s['request'] for s in r['submitted']], (r['error'] or '')[:80]) for r in rows], flush=True)
    return value
