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
        rows[n] = dict(calls=r['calls'] - o.get('calls', 0), natives=r['natives'] - o.get('natives', 0), refused=refused,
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
    records = drain_all(core); popup = next((r for r in records if 'Popup' in str(r.get('name', ''))), None)
    info = {f['name']: f['value'] for f in (popup or {}).get('payload', [])}.get('kPopup', {})
    args = dict(Type=info.get('eButtonPopupType'), Data1=info.get('iData1'), Data2=info.get('iData2'), Data3=info.get('iData3'),
                Option1=info.get('bOption1'), Option2=info.get('bOption2'), Text=info.get('szText'), Data4=info.get('iFlags'), Data5=0, Priority=10000)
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
    value['status'] = 'PASS' if value['click']['returned'] == 1 and refusals == 0 and value['state_equal'] else 'FAIL'
    print('CL29 popup', value['turn'], value['blocking'], value['popup_name'], value['status'], 'refusals', refusals,
          {n: r['refused'] for n, r in shown['contexts'].items() if r['refused']}, flush=True)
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
