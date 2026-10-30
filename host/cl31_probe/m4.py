"""CL20 deliverable 2: M4 on the engine from H130. Every returned decision is answered through its contract control:
mandatory choices through the CL5 choice policy (production as production_push, research as research_choice), returned
diplomacy per the R6 row (state 12 DiscussionDialog Back and state 4 TradeLogic Back/Cancel = choice 0, state 28
DiscussionDialog Button1 = choice 1), units needing orders with fortify (sleep where Fortify is absent), then End Turn.
The first decision without a contract row stops the run and is named with the installed Lua handler that would answer it.
At the target turn (idle) a private save (civ5core_save_private, the C7d SaveMenu service) and a fresh-process reload
(reload20.py) compare the state hash and the observation."""
import ctypes as c
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from common import ROOT,WORK,cl3,disk_wait,gate,STATIC_YIELDS
from host.cl5_probe.run import choose_mandatory

# R6 rows (host/CONTRACT.md "R6 mandatory diplomacy during end_turn"): state -> (choice, original control).
ROWS = {12: (0, 'VP DiscussionDialog BackButton (OnBack)'), 4: (0, 'EUI TradeLogic Back/Cancel (OnBack -> DoTradeScreenClosed)'),
        28: (1, 'VP DiscussionDialog Button1 (OnButton1, FROM_UI_DIPLO_EVENT_WORK_WITH_US_RESPONSE)'),
        # R11/R12 rows (host/CONTRACT.md "State13", "State41", first-contact INTRO): the lowest offered original button (B1 policy).
        13: (1, 'VP DiscussionDialog Button1 Sorry (OnButton1 -> OnBack(true), no diplomatic event)'),
        0: (0, 'VP DiscussionDialog Back (first-contact INTRO)'),
        41: (0, 'EUI TradeLogic Refuse (generous offer: clear deal, REQUEST_HUMAN_REFUSAL)'),
        # CL31 (state31-01, T160): DIPLO_UI_STATE_DISCUSS_COOP_WAR, the lowest offered original button (B1 policy, as 13):
        # DiscussionDialog Button1 -> FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE button 1 = "sorry, no" (small penalty; 2 warns the
        # target, 3 prepare, 4 war now; CvDiplomacyAI.cpp FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE).
        30: (1, 'VP DiscussionDialog Button1 No (OnButton1 -> FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE 1)')}
TRADE = {3, 4, 5, 6, 7, 8, 9, 10, 41}  # the states EUI TradeLogic's LeaderMessageHandler opens the trade screen for


def handler(state):
    return ('EUI TradeLogic.lua LeaderMessageHandler (trade screen)' if state in TRADE
            else 'VP DiscussionDialog.lua LeaderMessageHandler (discussion buttons)')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


SECTIONS = (('game', 623862), ('map', 24809200), ('teams', 26123632), ('players', 51266271), ('support', 51364727))  # the dump's printed ends


def diff(a, b, limit=200):
    """Changed bytes between two state dumps, by dump section; at most `limit` spans are kept (offset, hex before/after)."""
    x, y = a.read_bytes(), b.read_bytes(); spans = []; sections = {}; changed = 0; block = 4096
    for start in range(0, max(len(x), len(y)), block):
        if x[start:start + block] == y[start:start + block]: continue
        for i in range(start, min(start + block, max(len(x), len(y)))):
            if i < len(x) and i < len(y) and x[i] == y[i]: continue
            changed += 1
            name = next((n for n, end in SECTIONS if i < end), 'beyond')
            sections[name] = sections.get(name, 0) + 1
            if spans and spans[-1]['end'] == i: spans[-1]['end'] = i + 1
            elif len(spans) < limit: spans.append(dict(offset=i, end=i + 1, section=name))
    for s in spans:
        s.update(before=x[s['offset']:s['end']][:64].hex(), after=y[s['offset']:s['end']][:64].hex(),
                 context_before=x[max(0, s['offset'] - 48):s['end'] + 48].decode('latin-1'), context_after=y[max(0, s['offset'] - 48):s['end'] + 48].decode('latin-1'))
    return dict(changed_bytes=changed, sections=sections, spans=spans, sizes=[len(x), len(y)])


def state_hash(core, out, label, keep=False):
    # CL30 (state30-04 T143): the core refuses a snapshot label twice; a step met again later in the long game (a second
    # research choice, the same AI speaking again) gets a numbered label.
    used = core.__dict__.setdefault('cl30_labels', {}); used[label] = used.get(label, 0) + 1
    if used[label] > 1: label = '%s_%d' % (label, used[label])
    disk_wait('CL20 state hash ' + label, out / 'disk-gates.jsonl')
    core.checked(core.dll.civ5core_cl10_probe_snapshot(core.handle, label.encode()))
    path = out / 'core' / ('state_cl10_' + label + '.bin')
    data = path.read_bytes()
    if not keep: path.unlink()
    return dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))


UNITPANEL_TICK = ('local mark=#CL15Trace;CL15Enumerate=%s;local okd,errd=pcall(Events.SerialEventUnitInfoDirty);'
    'local u=rawget(CL16Env_UnitPanel.ContextPtr,"__update");local ok,err=pcall(u or error);CL15Enumerate=false;'
    'local names,refused={},{};for i=mark+1,#CL15Trace do local t=CL15Trace[i];names[#names+1]=t.name;'
    'if not t.ok then refused[#refused+1]=t.name..": "..tostring(t.error) end end;'
    'local h=UI.GetHeadSelectedUnit();return {dirty_ok=okd,ticked=u~=nil,ok=ok,err=tostring(err),natives=names,refused=refused,'
    'head=h and h:GetID() or -1}')


def unitpanel(core, out, legal):
    """CL21 item 2: EUI UnitPanel's UpdateDisplayNow (UnitPanel.lua:1988, armed by SerialEventUnitInfoDirty -> UpdateUnits)
    in the T130 returned mandatory choice, as the unchanged client's frame runs it: as loaded, then a census (refused
    natives return nil so later reads are reached), then with a unit as the head selection (UI state only, restored)."""
    rows = {}
    before = state_hash(core, out, 'cl21_unitpanel_before')
    for label, census in (('as_loaded', 'false'), ('census', 'true')):
        rows[label] = core.execute(UNITPANEL_TICK % census, 1)[0]
    unit = next((u['id'] for u in sorted(legal['units'], key=lambda u: u['id'])), None)
    if unit is not None:
        cl3.signature(core.dll, 'civ5core_ui_select_unit', c.c_int, [c.c_uint64, c.c_int, c.c_int])
        if core.dll.civ5core_ui_select_unit(core.handle, 0, unit):
            for label, census in (('selected', 'false'), ('selected_census', 'true')):
                rows[label] = dict(core.execute(UNITPANEL_TICK % census, 1)[0], selected_unit=unit)
            core.checked(core.dll.civ5core_ui_select_unit(core.handle, -1, -1))
        else: rows['selected'] = dict(selected_unit=unit, select_refused=core.dll.civ5core_last_error().decode(errors='replace'))
    after = state_hash(core, out, 'cl21_unitpanel_after')
    value = dict(rows=rows, state_equal=before == after, before=before, after=after)
    print('CL21 UnitPanel', {k: (v.get('ok'), v.get('head'), v.get('refused')) for k, v in rows.items()}, flush=True)
    return value


# CL22 (row 48): the C5q client path. CL8Receive is the start of VP DiscussionDialog's LeaderMessageHandler (the globals its
# buttons read); each control is the installed body (DiscussionDialog OnButton1/OnBack, EUI TradeLogic OnBack) run inside
# civ5core_lua_pending_response, as the client's click does.
RECEIVE = ('function CL8Receive(p,s,text,a,d) UIManager.current=ContextPtr;CL22Received={player=p,state=s,text=text,animation=a,data=d};'
    'g_DiploUIState=s;g_iDiploData=d;g_iAIPlayer=p;g_iAITeam=Players[p]:GetTeam() end')
BODIES = {28: 'CL22DiscussionButton1', 13: 'CL22DiscussionButton1', 30: 'CL22DiscussionButton1', 41: 'OnBack', 12: 'CL13DiscussionBack', 0: 'CL13DiscussionBack', 4: 'OnBack'}


def drain_all(core):
    """Both event streams: core events and the client UI callback stream (engine records go there once it is enabled)."""
    rows = core.json('drain_events')
    while True:
        batch = json.loads(core.dll.civ5core_ui_drain_callbacks(core.handle) or b'[]')
        if not batch: return rows
        rows += batch


def dispatch(core):
    core.execute(RECEIVE)
    cl3.signature(core.dll, 'civ5core_lua_dispatch_pending', c.c_int, [c.c_uint64, c.c_void_p, c.c_int])
    top = core.lua.lua_gettop(core.state); core.lua.lua_getfield(core.state, -10002, b'CL8Receive')
    try: result = core.dll.civ5core_lua_dispatch_pending(core.handle, core.state, -1)
    finally: core.lua.lua_settop(core.state, top)
    value = dict(result=result)
    if result < 0: value['error'] = core.dll.civ5core_last_error().decode(errors='replace')
    if result == 1: value['received'] = core.execute('return CL22Received', 1)[0]
    return value


def discussion_bodies(core):
    """The installed VP DiscussionDialog OnBack and OnButton1 bodies (OnBack renamed so EUI TradeLogic's OnBack stays)."""
    from state20 import DISCUSSION
    text = DISCUSSION.read_bytes().decode('latin-1')
    def body(head, tail):
        start = text.index(head); return text[start:text.index(tail, start)]
    back = body('function OnBack(bForce)', 'Controls.BackButton:RegisterCallback')
    button1 = body('function OnButton1()', 'Controls.Button1:RegisterCallback')
    core.execute('Controls=Controls or {};Controls.LeaderPanel={SetHide=function() end};g_bCanGoBack=true;'
                 'g_InstanceManager=g_InstanceManager or {ResetInstances=function() end}\n'
                 + back.replace('function OnBack(bForce)', 'function CL13DiscussionBack(bForce)', 1) + '\n'
                 + button1.replace('function OnButton1()', 'function CL22DiscussionButton1()', 1).replace('OnBack(', 'CL13DiscussionBack('))
    return dict(cl3.info(DISCUSSION), on_back_sha256=hashlib.sha256(back.encode('latin-1')).hexdigest(),
                on_button1_sha256=hashlib.sha256(button1.encode('latin-1')).hexdigest())


def state41_refusals(core, out, speaker):
    """Exercise atomic rollback at the observed generous offer, before its real control answers."""
    from state20 import DUMP
    import cl29
    clear = 'UI.GetScratchDeal():ClearItems();'
    event = 'FromUIDiploEventTypes.FROM_UI_DIPLO_EVENT_REQUEST_HUMAN_REFUSAL'
    answer = 'Game.DoFromUIDiploEvent(%s,%d,0,0)' % (event, speaker)
    cases = [
        ('error_after_clear', clear + 'error("CL31 deliberate abort")', 'CL31 deliberate abort'),
        ('wrong_speaker', clear + 'Game.DoFromUIDiploEvent(%s,0,0,0)' % event, 'diplomacy speaker differs from pending description'),
        ('wrong_event', clear + 'Game.DoFromUIDiploEvent(FromUIDiploEventTypes.FROM_UI_DIPLO_EVENT_DEMAND_HUMAN_REFUSAL,%d,0,0)' % speaker,
         'original diplomacy event is not an offered pending answer'),
        ('wrong_b', clear + 'Game.DoFromUIDiploEvent(%s,%d,0,1)' % (event, speaker), 'original diplomacy event is not an offered pending answer'),
        ('duplicate_answer', clear + answer + ';' + answer, 'a pending response may submit exactly one command'),
    ]
    result = []
    for name, body, expected in cases:
        before = state_hash(core, out, 'cl31_41_%s_before' % name)
        scratch = core.execute(DUMP, 1)[0]
        pending = core.json('legal_commands')
        row = cl29.respond(core, out, 'CL31Negative41', body)
        after = state_hash(core, out, 'cl31_41_%s_after' % name)
        scratch_after = core.execute(DUMP, 1)[0]
        pending_after = core.json('legal_commands')
        row.update(name=name, phase='healthy_visible_state41_before_positive_cancel', expected_error=expected,
                   intended_error=expected in (row.get('error') or ''), state_before=before, state_after=after, state_equal=before == after,
                   scratch_before=scratch, scratch_after=scratch_after, scratch_equal=scratch == scratch_after,
                   pending_before=pending, pending_after=pending_after, pending_equal=pending == pending_after)
        row['pass'] = row['returned'] != 1 and row['intended_error'] and not row['submitted'] and row['state_equal'] and row['scratch_equal'] and row['pending_equal']
        result.append(row)
        cl3.write(out / 'state41-refusals.json', dict(qualified_positive=False, transition_complete=False, cases=result))
        assert row['pass'], row
    return result


def client_answer(core, out, row, state, speaker, request):
    """Answer one returned decision through its installed control, then the reply window (row 48): the speaker's
    in-response reply is delivered to the leader screen and closed by DiscussionDialog's BackButton (no command)."""
    if state not in BODIES:
        row['stop'] = 'no installed body for state %s in this probe' % state; return False
    if state == 4:
        core.execute('g_bPVPTrade=false;g_bTradeReview=false;g_Deal=CL5Deal;g_iThem=%d;g_iUs=0;g_bAIMakingOffer=true;'
                     'g_iDiploUIState=4;g_iConcessionsPreviousDiploUIState=-1;g_bMessageFromDiploAI=true' % speaker)
    elif state == 41:
        from state20 import DUMP
        row['discussion_source'] = discussion_bodies(core)
        setup_mark = mark(core)
        setup_before = state_hash(core, out, 'cl31_41_setup_before')
        setup_pending = core.json('legal_commands')
        setup_scratch = core.execute(DUMP, 1)[0]
        row['trade_setup'] = core.execute('local r=CL22Received;local before=#CL16ListenerErrors;'
            'local ok,err=pcall(CL31Trade.LeaderMessageHandler,r.player,r.state,r.text,r.animation,r.data);'
            'function CL31TradeBack() local b=CL31Trade.Controls.CancelButton;'
            'assert(b.__callbacks[Mouse.eLClick],"original CancelButton callback absent")(b:GetVoid1(),b:GetVoid2()) end;'
            'local errors={};for i=before+1,#CL16ListenerErrors do errors[#errors+1]=CL16ListenerErrors[i] end;'
            'return {ok=ok,error=tostring(err),hidden=CL31Trade.ContextPtr:IsHidden(),visibility=CL31Visibility.TradeLogic,listener_errors=errors}',1)[0]
        setup = row['trade_setup']
        setup.update(trace=core.execute(TRACE_SINCE % setup_mark,1)[0], state_before=setup_before,
                     state_after=state_hash(core, out, 'cl31_41_setup_after'), pending_before=setup_pending,
                     pending=core.json('legal_commands'), scratch_before=setup_scratch, scratch_after=core.execute(DUMP, 1)[0])
        cl3.write(out / 'state41-setup.json', setup)
        if not row['trade_setup']['ok']:
            row['state41_refusals'] = dict(status='NOT RUN',reason='full TradeLogic setup failed before the intended negative operations')
            row['stop'] = 'full TradeLogic leader delivery failed'; return False
        if setup['hidden'] or setup['visibility']['shows'] != 1 or setup['listener_errors'] or setup['trace']['refused']:
            row['state41_refusals'] = dict(status='NOT RUN',reason='full TradeLogic setup did not qualify its visible native chain')
            row['stop'] = 'full TradeLogic did not show cleanly'; return False
        if (setup['pending'].get('diplomacy') or {}).get('state') != 41 or (setup['pending'].get('diplomacy') or {}).get('from') != speaker:
            row['state41_refusals'] = dict(status='NOT RUN',reason='full TradeLogic setup changed the pending offer')
            row['stop'] = 'full TradeLogic setup did not preserve the pending offer'; return False
        row['state41_refusals'] = state41_refusals(core, out, speaker)
    else: row['discussion_source'] = discussion_bodies(core)
    # DiscussionDialog's OnBack dequeues its own ContextPtr; the probe loads no DiscussionDialog context, so a dequeue of a
    # context without GetID is counted (CL22Dequeued) and the R129 recorder keeps the loaded contexts' dequeues.
    core.execute('if not CL22DequeueWrapped then CL22DequeueWrapped=true;local d=UIManager.DequeuePopup;'
                 'function UIManager:DequeuePopup(ctx) if type(ctx)=="table" and ctx.GetID then return d(self,ctx) end;CL22Dequeued=(CL22Dequeued or 0)+1 end end')
    drain_all(core)
    log = out / 'core/core_requests.jsonl'
    lines = len(log.read_text().splitlines()) if log.is_file() else 0
    handler = 'CL31TradeBack' if state == 41 else BODIES[state]
    before_response = mark(core)
    ok, error = core.respond(handler)
    submitted = [json.loads(l)['request'] for l in log.read_text().splitlines()[lines:]] if log.is_file() else []
    row.update(response=dict(function=handler, ok=bool(ok), error=error or None, submitted=submitted,
                             trace=core.execute(TRACE_SINCE % before_response,1)[0]))
    if state == 41:
        from state20 import DUMP
        row['response']['visibility'] = core.execute('return {hidden=CL31Trade.ContextPtr:IsHidden(),transitions=CL31Visibility.TradeLogic}',1)[0]
        row['response']['pending_after'] = core.json('legal_commands')
        row['response']['scratch_after'] = core.execute(DUMP, 1)[0]
    if not ok or len(submitted) != 1 or submitted[0].split()[-4:] != request.split()[-4:]:
        row['stop'] = 'installed control did not submit the offered answer'; return False
    if state == 41:
        visibility = row['response']['visibility']
        if not visibility['hidden'] or visibility['transitions']['hides'] != 1:
            row['stop'] = 'full TradeLogic refusal did not synchronously hide once'; return False
        cl3.write(out / 'state41-refusals.json', dict(qualified_positive=True, transition_complete=False,
                                                   cases=row['state41_refusals'], response=row['response']))
    events = drain_all(core); names = [e.get('name') for e in events]
    window = dict(events=[e for e in events if str(e.get('name', '')).startswith(('CL22.', 'CL8.', 'engine.GameplayDiplomacy'))])
    row['reply_window'] = window
    if 'CL22.LeaderReplyOpened' not in names: return True
    # Refusals that keep the decision's answer single: before delivery the close and a repeated answer refuse.
    window['before_delivery'] = core.execute('local a,ea=pcall(UI.RequestLeaveLeader);local b,eb=pcall(Game.DoFromUIDiploEvent,'
        'FromUIDiploEventTypes.FROM_UI_DIPLO_EVENT_WORK_WITH_US_RESPONSE,%d,1,0);return {leave_ok=a,leave_error=tostring(ea),'
        'answer_ok=b,answer_error=tostring(eb)}' % speaker, 1)[0]
    before = state_hash(core, out, 'cl22_reply_%d_before' % speaker)
    window['delivered'] = []
    for _ in range(8):
        value = dispatch(core); window['delivered'].append(value)
        if value['result'] != 1: break
    cl3.signature(core.dll, 'civ5core_end_turn_interactive', c.c_char_p, [c.c_uint64, c.c_uint32])
    resume = core.dll.civ5core_end_turn_interactive(core.handle, 90000)
    window['resume_while_open'] = dict(refused=resume is None, error=core.dll.civ5core_last_error().decode(errors='replace'))
    if resume is not None:
        row['stop'] = 'continuation accepted while the delivered reply was open'; return False
    window['close'] = core.execute('local ok,err=pcall(CL13DiscussionBack);return {ok=ok,err=tostring(err),root=UI.GetLeaderHeadRootUp()}', 1)[0]
    window['after_close'] = core.execute('local a,ea=pcall(UI.RequestLeaveLeader);return {leave_ok=a,leave_error=tostring(ea)}', 1)[0]
    window['dispatch_after_close'] = dispatch(core)
    window['close_events'] = [e for e in drain_all(core) if str(e.get('name', '')).startswith(('CL22.', 'CL8.'))]
    after = state_hash(core, out, 'cl22_reply_%d_after' % speaker)
    window.update(state_before=before, state_after=after, state_equal=before == after,
                  requests_unchanged=len(log.read_text().splitlines()) == lines + 1)
    print('CL22 reply window', speaker, {k: window.get(k) for k in ('delivered', 'close', 'state_equal', 'requests_unchanged')}, flush=True)
    if not window['close']['ok'] or window['before_delivery']['leave_ok'] or window['before_delivery']['answer_ok'] or window['after_close']['leave_ok']:
        row['stop'] = 'reply window rule not met'; return False
    return True


# CL22 item 2 (row 49): every major's replay data as "player:dataset:turn=value" rows (CvPlayer::getReplayData).
REPLAY = ('local r={} for p=0,GameDefines.MAX_MAJOR_CIVS-1 do local pl=Players[p] if pl and pl:IsEverAlive() and not pl:IsMinorCiv() then '
          'for set,turns in pairs(pl:GetReplayData()) do for t,v in pairs(turns) do r[#r+1]=p..":"..set..":"..t.."="..tostring(v) end end end end return r')


def guarded(measure, *args):
    try: return measure(*args)
    except Exception as error: return dict(status='NOT RUN', error=str(error)[:600])


def infoaddict(core, out):
    """InfoAddictDataManager's SerialEventEndTurnDirty listener (EndTurnDetector -> SavePlayerDataTurnEnd) in the first M4
    returned choice after a turn change, as the client's frame delivers the event: natives and refusals of the census
    listener, Player.SetReplayDataValue calls, the replay-data rows that changed, the state dump difference by section,
    observation and legal commands before/after."""
    mark = core.execute('return #CL15Trace', 1)[0]
    replay_before = core.execute(REPLAY, 1)[0]
    obs_before, legal_before = core.json('observe'), core.json('legal_commands')
    before = state_hash(core, out, 'cl22_infoaddict_before', keep=True)
    fired = core.execute('local ok,err=pcall(Events.SerialEventEndTurnDirty);return {ok=ok,err=tostring(err),'
                         'listeners=Events.SerialEventEndTurnDirty.Count()}', 1)[0]
    trace = core.execute(f'''local names,refused,writes={{}},{{}},0
        for i={int(mark)}+1,#CL15Trace do local t=CL15Trace[i];names[t.name]=(names[t.name] or 0)+1
            if t.name=='Player.SetReplayDataValue' and t.ok then writes=writes+1 end
            if not t.ok then local k=t.name..': '..tostring(t.error):sub(1,80);refused[k]=(refused[k] or 0)+1 end end
        return {{names=names,refused=refused,writes=writes}}''', 1)[0]
    after = state_hash(core, out, 'cl22_infoaddict_after', keep=True)
    replay_after = core.execute(REPLAY, 1)[0]
    obs_after, legal_after = core.json('observe'), core.json('legal_commands')
    a, b = out / 'core/state_cl10_cl22_infoaddict_before.bin', out / 'core/state_cl10_cl22_infoaddict_after.bin'
    changes = diff(a, b, limit=40)
    a.unlink(); b.unlink()
    added = sorted(set(replay_after) - set(replay_before)); removed = sorted(set(replay_before) - set(replay_after))
    value = dict(fired=fired, trace=trace, state_before=before, state_after=after, state_equal=before == after,
                 dump_changed_bytes=changes['changed_bytes'], dump_sections=changes['sections'], dump_spans=changes['spans'][:12],
                 replay_rows_added=len(added), replay_rows_removed=len(removed), replay_added=added[:120], replay_removed=removed[:40],
                 replay_turns=sorted({r.split('=')[0].split(':')[-1] for r in added}),
                 replay_sets=sorted({r.split(':')[1] for r in added}),
                 observation_equal=obs_before == obs_after, legal_equal=legal_before == legal_after)
    print('CL22 InfoAddict', {k: value[k] for k in ('fired', 'state_equal', 'dump_changed_bytes', 'dump_sections', 'replay_rows_added',
          'replay_rows_removed', 'replay_sets', 'observation_equal', 'legal_equal')}, trace.get('refused'), trace.get('writes'), flush=True)
    return value


TRACE_SINCE = ('local names,refused={},{};for i=%d+1,#CL15Trace do local t=CL15Trace[i];names[t.name]=(names[t.name] or 0)+1;'
               'if not t.ok then local k=t.name..": "..tostring(t.error):sub(1,100);refused[k]=(refused[k] or 0)+1 end end;'
               'return {names=names,refused=refused}')


def mark(core):
    return int(core.execute('return #CL15Trace', 1)[0])


def techtree(core, out, research):
    """CL24 (C5s Q4, row 55): the client's T134 path through the original UI. NotificationPanel's GenericLeftClick on the
    blocking Tech notification (inside civ5core_lua_pending_response -> notification_activate), the BUTTONPOPUP_CHOOSETECH
    record it queues delivered to EUI TechTree's SerialEventGameMessagePopup handler (TechTree.lua:668, RefreshDisplay ->
    TechButtonInclude AddSmallButtonsToTechButton), then the chosen tech's TechButton left click (TechSelected ->
    Network.SendResearch -> research_choice, CloseTechTree) inside the response."""
    from r129 import body, NOTIFICATION
    value = dict(status='RUNNING', policy_command=research['request'], symbol=research['symbol'])
    before = state_hash(core, out, 'cl24_techtree_before')
    lookup = int(core.execute('return Players[0]:GetEndTurnBlockingNotificationIndex()', 1)[0]); value['notification'] = lookup
    cl3.signature(core.dll, 'civ5core_lua_push_notification', c.c_int, [c.c_uint64, c.c_void_p, c.c_int])
    top = core.lua.lua_gettop(core.state); count = core.dll.civ5core_lua_push_notification(core.handle, core.state, lookup)
    core.checked(count > 0); data = [core.value(top + i + 1) for i in range(count)]; core.lua.lua_settop(core.state, top)
    click = body(NOTIFICATION, 'local function GenericLeftClick( Id )', 'local function GenericRightClick')
    core.execute('Map_GetPlot=Map.GetPlot;g_mouseExit=true;g_ActiveNotifications={[%d]=1}\n'
                 'g_NotificationButtons={[1]={Sequence=1,{%s}}}\n' % (lookup, ','.join(json.dumps(v) for v in data))
                 + click.replace('local function GenericLeftClick( Id )', 'function CL24GenericLeftClick()\nlocal Id=%d' % lookup, 1))
    value['drained_before'] = len(drain_all(core))
    log = out / 'core/core_requests.jsonl'
    def respond(function):
        lines = len(log.read_text().splitlines()) if log.is_file() else 0
        ok, error = core.respond(function)
        return dict(returned=ok, error=error or None,
                    submitted=[json.loads(l)['request'] for l in log.read_text().splitlines()[lines:]] if log.is_file() else [])
    value['notification_click'] = respond('CL24GenericLeftClick')
    if value['notification_click']['returned'] != 1 or not any(' notification_activate ' in r for r in value['notification_click']['submitted']):
        value['status'] = 'STOPPED'; value['stop'] = 'NotificationPanel click did not activate the notification'; return value
    # CL31 (state31-04 T180): the record is ui.AddPopup, not a ui.AddPopupText (floating plot text) drained with it.
    records = drain_all(core); popup = next((r for r in records if str(r.get('name', '')).endswith('AddPopup')), None)
    info = {f['name']: f['value'] for f in (popup or {}).get('payload', [])}.get('kPopup', {})
    args = dict(Type=info.get('eButtonPopupType'), Data1=info.get('iData1'), Data2=info.get('iData2'), Data3=info.get('iData3'),
                Option1=info.get('bOption1'), Option2=info.get('bOption2'), Text=info.get('szText'), Data4=info.get('iFlags'), Data5=0, Priority=10000)
    value.update(popup_record=popup and popup.get('name'), popup_info=args,
                 choose_tech=core.execute('return ButtonPopupTypes.BUTTONPOPUP_CHOOSETECH', 1)[0])
    if args['Type'] != value['choose_tech']:
        value['status'] = 'STOPPED'; value['stop'] = 'activation queued no BUTTONPOPUP_CHOOSETECH'; return value
    popupinfo = '{' + ','.join(f'{k}={str(v).lower() if isinstance(v, bool) else json.dumps(v)}' for k, v in args.items() if v is not None) + '}'
    # The client's input snapshot: no modifier key held (TechSelected reads UIManager:GetShift for queueing).
    core.execute('UIManager.GetShift=function() return false end;CL16ListenerErrors={}')
    buttons = ('local n,b=0,nil;for _,c in ipairs(CL15Controls) do if tostring(c.__name):find("TechTree/TechButtonInstance.TechButton",1,true) '
               'and c.__callbacks[Mouse.eLClick] then n=n+1;if c.__voids[1]==%d then b=c end end end;CL24TechButton=b;return n,b~=nil')
    tech = int(core.execute('return GameInfoTypes[%s]' % json.dumps(research['symbol']), 1)[0]); value['tech'] = tech
    def show(label):
        m = mark(core)
        shown = core.execute('local ok,err=pcall(Events.SerialEventGameMessagePopup,%s);local e=CL16ListenerErrors;CL16ListenerErrors={};'
                             'local n,b=(function() %s end)();return {ok=ok,err=tostring(err),listener_errors=e,clickable=n,button=b}' % (popupinfo, buttons % tech), 1)[0]
        shown.update(core.execute(TRACE_SINCE % m, 1)[0]); value[label] = shown
        print('CL24 TechTree', label, {k: shown.get(k) for k in ('ok', 'clickable', 'button', 'refused', 'listener_errors')}, flush=True)
        return shown
    # 1. The popup as delivered (TechTree refreshes the tree; its small buttons were built at load).
    show('popup')
    # 2. The client's chain: TechTree rebuilds the small buttons (AddSmallButtonsToTechButton) when g_NeedsFullRefresh is set,
    # which its CityConstructed listener does for a world wonder (TechTree.lua:760). Close through its CloseButton
    # (CloseTechTree), arm the flag through that listener with a world wonder, and deliver the popup again.
    wonder = core.execute('for b in GameInfo.Buildings() do local c=GameInfo.BuildingClasses[b.BuildingClass];'
                          'if c and c.MaxGlobalInstances==1 then return b.ID end end', 1)[0]
    value['close'] = core.execute('local f;for _,c in ipairs(CL15Controls) do if c.__name=="TechTree.CloseButton" then f=c.__callbacks[Mouse.eLClick] end end;'
                                  'local ok,err=pcall(f or error);return {ok=ok,err=tostring(err)}', 1)[0]
    m = mark(core)
    value['armed'] = dict(core.execute('local ok,err=pcall(GameEvents.CityConstructed,0,-1,%d);return {ok=ok,err=tostring(err),'
                                       'listeners=GameEvents.CityConstructed.Count()}' % int(wonder), 1)[0], wonder=wonder)
    value['armed'].update(core.execute(TRACE_SINCE % m, 1)[0])
    shown = show('popup_full_refresh')
    value['window_refusals'] = sum(value['popup']['refused'].values()) + sum(shown['refused'].values())
    if not shown['button']:
        value['status'] = 'STOPPED'; value['stop'] = 'no clickable TechButton for %s' % research['symbol']; return value
    # 3. The chosen tech's TechButton (left click registered by RefreshDisplayOfSpecificTech) inside the response.
    core.execute('function CL24TechClick() local b=CL24TechButton;return b.__callbacks[Mouse.eLClick](b.__voids[1],b.__voids[2],b) end')
    m = mark(core)
    value['tech_click'] = dict(respond('CL24TechClick'), **core.execute(TRACE_SINCE % m, 1)[0])
    value['after_click'] = core.execute('local e=CL16ListenerErrors;CL16ListenerErrors={};return {listener_errors=e}', 1)[0]
    after = state_hash(core, out, 'cl24_techtree_after')
    value.update(state_before=before, state_after=after)
    submitted = value['tech_click']['submitted']
    print('CL24 TechTree click', value['tech_click'], flush=True)
    if value['tech_click']['returned'] != 1 or len(submitted) != 1 or submitted[0].split()[-6:] != research['request'].split()[-6:]:
        value['status'] = 'STOPPED'; value['stop'] = 'TechButton click did not submit the policy research choice'; return value
    value['status'] = 'PASS'; value['command'] = submitted[0]
    return value


# CL24 (row 54, C5s Q5): each request's call in the client's form (source line), then the forms the argument checks refuse.
# u = the lowest-ID unit of the active player, cp = its capital's plot (both read through admitted getters).
REQUESTS = [
    ('1 TechButtonInclude.lua:154 GetCivilizationBuilding', 'Players[0]:GetCivilizationBuilding(GameInfoTypes.BUILDINGCLASS_LIBRARY)', True),
    ('1 refused class -1', 'Players[0]:GetCivilizationBuilding(-1)', False),
    ('1 refused class past the table', 'Players[0]:GetCivilizationBuilding(100000)', False),
    ('1 refused class 1.5', 'Players[0]:GetCivilizationBuilding(1.5)', False),
    ('1 TechButtonInclude.lua:242 AnyoneHasWonder', 'Game.AnyoneHasWonder(GameInfoTypes.BUILDING_GREAT_LIBRARY)', True),
    ('1 refused building -1', 'Game.AnyoneHasWonder(-1)', False),
    ('1 refused building past the table', 'Game.AnyoneHasWonder(100000)', False),
    ('1 TechButtonInclude.lua:224 IsCorporationFounded', 'Game.IsCorporationFounded(0)', True),
    ('2 TechButtonInclude.lua:381 GetSpecificUnitType civ-only', 'Players[0]:GetSpecificUnitType("UNITCLASS_WORKER",true)', True),
    ('2 GetSpecificUnitType', 'Players[0]:GetSpecificUnitType("UNITCLASS_SETTLER")', True),
    ('2 refused non-unit-class type', 'Players[0]:GetSpecificUnitType("TECH_AGRICULTURE",true)', False),
    ('2 refused unknown type', 'Players[0]:GetSpecificUnitType("UNITCLASS_CL24_NONE")', False),
    ('2 refused number', 'Players[0]:GetSpecificUnitType(5)', False),
    ('2 InfoTooltipInclude GetUnitProductionNeeded', 'Players[0]:GetUnitProductionNeeded(GameInfoTypes.UNIT_WORKER)', True),
    ('2 City GetUnitProductionNeeded', 'Players[0]:GetCapitalCity():GetUnitProductionNeeded(GameInfoTypes.UNIT_WORKER)', True),
    ('2 GetUnitUpgradeCost', 'Players[0]:GetUnitUpgradeCost(GameInfoTypes.UNIT_WARRIOR,GameInfoTypes.UNIT_SPEARMAN)', True),
    ('2 refused unit -1', 'Players[0]:GetUnitProductionNeeded(-1)', False),
    ('2 refused upgrade past the table', 'Players[0]:GetUnitUpgradeCost(GameInfoTypes.UNIT_WARRIOR,100000)', False),
    ('4 CityBannerManager.lua:981/1833 GetPlotByIndex', 'Map.GetPlotByIndex(cp:GetPlotIndex()):GetPlotCity():GetID()', True),
    ('4 GetPlotByIndex -1 -> nil', 'Map.GetPlotByIndex(-1)==nil', True),
    ('4 GetPlotByIndex past the map -> nil', 'Map.GetPlotByIndex(10000000)==nil', True),
    ('5 CultureOverview.lua:1796 GetOthersGreatWorks', '#Players[0]:GetOthersGreatWorks()', True),
    ('6 PlotHelpManager.lua:1225 GetPlot', 'Map.GetPlot(cp:GetX(),cp:GetY()):GetPlotIndex()==cp:GetPlotIndex()', True),
    ('6 GetPlot off the map -> nil', 'Map.GetPlot(-100,-100)==nil', True),
    ('7 YieldIconManager.lua:552 PlotXYWithRangeCheck', 'Map.PlotXYWithRangeCheck(cp:GetX(),cp:GetY(),1,1,2)~=nil', True),
    ('7 PlotXYWithRangeCheck out of range -> nil', 'Map.PlotXYWithRangeCheck(cp:GetX(),cp:GetY(),3,3,2)==nil', True),
    ('8 CityView.lua:1865 IsVisibleEnemyUnit', 'cp:IsVisibleEnemyUnit(0)', True),
    ('8 refused player -1', 'cp:IsVisibleEnemyUnit(-1)', False),
    ('8 refused player 64', 'cp:IsVisibleEnemyUnit(64)', False),
    ('8 refused player 0.5', 'cp:IsVisibleEnemyUnit(0.5)', False),
    ('9 Destination.lua:59 LastMissionPlot', 'u:LastMissionPlot():GetPlotIndex()', True),
    ('10 Squads.lua:438 GetSquadNumber', 'u:GetSquadNumber()', True),
]

# CL25 (item 3): CP TechPanel's building tooltip (InfoTooltipInclude.lua:1535/1536, GetHelpTextForBuilding), the two reads
# CL24 left refused. (item 2): the snapshot's per-team reads with their argument checks.
REQUESTS += [
    ('TP InfoTooltipInclude.lua:1536 GetTradeBuildingModifier', 'Players[0]:GetTradeBuildingModifier()', True),
    ('TP InfoTooltipInclude.lua:1535 IsWorldWonderClass', 'Game.IsWorldWonderClass(GameInfoTypes.BUILDINGCLASS_PYRAMID)', True),
    ('TP refused class -1', 'Game.IsWorldWonderClass(-1)', False),
    ('TP refused class past the table', 'Game.IsWorldWonderClass(100000)', False),
    ('TP refused class 0.5', 'Game.IsWorldWonderClass(0.5)', False),
    ('TP InfoTooltipInclude.lua:1882 GetStartEra', 'Game.GetStartEra()', True),
    ('TP InfoTooltipInclude.lua:1667 GetNumTimesAccomplishmentCompleted', 'Players[0]:GetNumTimesAccomplishmentCompleted(0)', True),
    ('TP refused accomplishment -1', 'Players[0]:GetNumTimesAccomplishmentCompleted(-1)', False),
    ('TP refused accomplishment past the table', 'Players[0]:GetNumTimesAccomplishmentCompleted(100000)', False),
    # CL26 (row 59's remainder): the tooltip's production section (InfoTooltipInclude.lua:1889/1890, 1944/1945).
    ('TP InfoTooltipInclude.lua:1890 Player GetBuildingProductionNeeded', 'Players[0]:GetBuildingProductionNeeded(GameInfoTypes.BUILDING_MONUMENT)', True),
    ('TP InfoTooltipInclude.lua:1889 City GetBuildingProductionNeeded', 'Players[0]:GetCapitalCity():GetBuildingProductionNeeded(GameInfoTypes.BUILDING_MONUMENT)', True),
    ('TP InfoTooltipInclude.lua:1944 GetBuildingClassCount', 'Players[0]:GetBuildingClassCount(GameInfoTypes.BUILDINGCLASS_MONUMENT)', True),
    ('TP InfoTooltipInclude.lua:1945 GetBuildingClassMaking', 'Players[0]:GetBuildingClassMaking(GameInfoTypes.BUILDINGCLASS_MONUMENT)', True),
    ('TP refused building -1', 'Players[0]:GetBuildingProductionNeeded(-1)', False),
    ('TP refused city building past the table', 'Players[0]:GetCapitalCity():GetBuildingProductionNeeded(100000)', False),
    ('TP refused class count -1', 'Players[0]:GetBuildingClassCount(-1)', False),
    ('TP refused class making 0.5', 'Players[0]:GetBuildingClassMaking(0.5)', False),
    ('S sv_snapshot IsRevealed', 'cp:IsRevealed(Players[0]:GetTeam(),false)', True),
    ('S sv_snapshot GetResourceType(team)', 'cp:GetResourceType(Players[0]:GetTeam())', True),
    ('S sv_snapshot IsInvisible', 'u:IsInvisible(Players[0]:GetTeam(),false,1)', True),
    ('S refused team -1', 'cp:IsRevealed(-1,false)', False),
    ('S refused team past MAX_TEAMS', 'cp:IsVisible(1000,false)', False),
    ('S refused debug form', 'cp:IsVisible(Players[0]:GetTeam(),true)', False),
    ('S refused team 0.5', 'cp:GetResourceType(0.5)', False),
]
# CL27 (row 59): the tooltip's yield and national-population lines; CIV5_CL27_TP=0 leaves them out (the repeat pair on the cl26
# bundle, which refuses them, compares the CL26 census).
if os.environ.get('CIV5_CL27_TP', '1') != '0': REQUESTS += [
    ('TP InfoTooltipInclude GetBuildingYieldChange', 'Game.GetBuildingYieldChange(GameInfoTypes.BUILDING_MONUMENT, YieldTypes.YIELD_CULTURE)', True),
    ('TP InfoTooltipInclude GetBuildingYieldModifier', 'Game.GetBuildingYieldModifier(GameInfoTypes.BUILDING_MONUMENT, YieldTypes.YIELD_CULTURE)', True),
    ('TP InfoTooltipInclude GetScalingNationalPopulationRequired', 'Players[0]:GetScalingNationalPopulationRequired(GameInfoTypes.BUILDING_MONUMENT)', True),
    ('TP refused yield building -1', 'Game.GetBuildingYieldChange(-1, 0)', False),
    ('TP refused yield past the table', 'Game.GetBuildingYieldModifier(GameInfoTypes.BUILDING_MONUMENT, 100000)', False),
    ('TP refused yield 0.5', 'Game.GetBuildingYieldChange(GameInfoTypes.BUILDING_MONUMENT, 0.5)', False),
    ('TP refused national population building -1', 'Players[0]:GetScalingNationalPopulationRequired(-1)', False),
    # CL30 (row 59): InfoTooltipInclude.lua:3713 era scaling line.
    ('TP InfoTooltipInclude HasReachedEra', 'Players[0]:HasReachedEra((function() local n=0 for _ in GameInfo.Eras() do n=n+1 end return n end)()-1)', True),
    ('TP InfoTooltipInclude HasReachedEra(#GameInfo.Eras - 1) as the listener passes it', 'Players[0]:HasReachedEra(#GameInfo.Eras - 1)', True),
    ('TP HasReachedEra past the table (a comparison, no index)', 'Players[0]:HasReachedEra(100000)', True),
    ('TP refused era 0.5', 'Players[0]:HasReachedEra(0.5)', False),
    ('TP refused era string', 'Players[0]:HasReachedEra("ERA_ANCIENT")', False),
    ('TP refused era 2^31', 'Players[0]:HasReachedEra(2147483648)', False),
]
SNAPSHOT = Path('C:/Dev/_Personal/_Mods/civ5-c5t/client/src/sv_snapshot.lua')
if not SNAPSHOT.is_file(): SNAPSHOT = Path('C:/Dev/_Personal/_Mods/civ5/client/src/sv_snapshot.lua')


def snapshot(core, out, label):
    """CL25 (item 2, C5t Q1 "stale_in_decision"): the client's team-knowledge snapshot (sv_snapshot.lua as C5t delivers it,
    read only) run inside the returned decision: refusals, the snapshot's shape, and the state dump unchanged."""
    source = SNAPSHOT.read_text(encoding='utf-8'); assert ']==]' not in source
    m = mark(core); before = state_hash(core, out, 'cl25_snapshot_%s_before' % label)
    value = core.execute('local f=assert(loadstring([==[\n' + source + ']==],"sv_snapshot"));local ok,r=pcall(f);'
        'if not ok then return {ok=false,err=tostring(r)} end;local n=0;for _,b in ipairs(r.plot_batches) do n=n+#b end;'
        'return {ok=true,turn=r.turn,width=r.width,height=r.height,plots=n,counts=r.counts,owners=#r.owner_colors,'
        'selection=r.selection and r.selection.id or -1}', 1)[0]
    value.update(core.execute(TRACE_SINCE % m, 1)[0])
    after = state_hash(core, out, 'cl25_snapshot_%s_after' % label)
    value.update(label=label, source=cl3.info(SNAPSHOT), state_before=before, state_after=after, state_equal=before == after)
    value['status'] = 'PASS' if value.get('ok') and not value.get('refused') and value['state_equal'] else 'FAIL'
    print('CL25 snapshot', label, {k: value.get(k) for k in ('status', 'ok', 'err', 'plots', 'counts', 'refused', 'state_equal')}, flush=True)
    return value


PATH_TYPES = ('move_to', 'move', 'group_move_to', 'embark', 'disembark')
READY_TYPES = ('skip', 'found', 'build', 'attack', 'ranged_attack', 'attack_city', 'ranged_attack_city')
UNITS = ('local r={} for u in Players[0]:Units() do r[#r+1]={id=u:GetID(),activity=u:GetActivityType(),fortified=u:GetFortifyTurns()>0,'
         'moves=u:MovesLeft(),automated=u:IsAutomated(),x=u:GetX(),y=u:GetY()} end return r')


def q4_moves(core, out):
    """CL25 (item 1, C5t Q4, row 57) at the idle T140 after the save: the legal list's path offers per unit activity (a
    sleeping/fortified or alert head now offers move_to/move as the native selection-list move; skip/found/build/attacks
    keep ReadyToSelect; heal stays excluded), the legal query leaves the state unchanged, then move_to submitted for a
    fortified head and a single-step move for a sleeping one: the unit moves and its activity after is the native one."""
    acts = core.execute('return {awake=ActivityTypes.ACTIVITY_AWAKE,sleep=ActivityTypes.ACTIVITY_SLEEP,sentry=ActivityTypes.ACTIVITY_SENTRY,'
                        'heal=ActivityTypes.ACTIVITY_HEAL,mission=ActivityTypes.ACTIVITY_MISSION,hold=ActivityTypes.ACTIVITY_HOLD}', 1)[0]
    name = {v: k for k, v in acts.items()}
    before = state_hash(core, out, 'cl25_q4_legal_before'); legal = core.json('legal_commands')
    after = state_hash(core, out, 'cl25_q4_legal_after')
    units = core.execute(UNITS, 1)[0]; ready = {u['id']: u['needs_order'] for u in legal['units']}
    rows = []
    for u in units:
        offers = [a for a in legal['commands'] if a['unit'] == u['id']]
        count = {t: sum(a['type'] == t for a in offers) for t in PATH_TYPES + READY_TYPES}
        activity = name.get(u['activity'], u['activity'])
        sleeper = activity in ('sleep', 'sentry') and u['moves'] > 0 and not u['automated']
        paths = sum(count[t] for t in PATH_TYPES); readies = sum(count[t] for t in READY_TYPES)
        if sleeper: expect, ok = 'path offers, no ready-only offers', paths > 0 and readies == 0
        elif not ready.get(u['id']) and activity != 'awake': expect, ok = 'no path or ready-only offers', paths == 0 and readies == 0
        else: expect, ok = 'as ReadyToSelect', True
        rows.append(dict(u, activity=activity, needs_order=ready.get(u['id']), offers=count, expect=expect, ok=ok))
    value = dict(activities=acts, rows=rows, legal_state_equal=before == after, state_before=before, state_after=after, submits=[])

    def submit_case(label, pick, kind):
        current = {r['id']: r for r in core.execute(UNITS, 1)[0]}
        unit = next((r for r in rows if pick(r) and r['offers'][kind] > 0 and current.get(r['id'], {}).get('x') == r['x']
                     and current.get(r['id'], {}).get('y') == r['y']), None)
        if not unit:
            value['submits'].append(dict(label=label, status='NOT RUN', reason='no unmoved unit of this activity with a %s offer' % kind)); return
        fresh = core.json('legal_commands')
        offers = [a for a in fresh['commands'] if a['unit'] == unit['id'] and a['type'] == kind]
        if not offers:
            value['submits'].append(dict(label=label, unit=unit['id'], status='NOT RUN', reason='offer gone after the previous submit')); return
        offer = min(offers, key=lambda a: ((a.get('path') or {}).get('turns', 0), a['request']))
        answer = core.json('submit', offer['request'].encode())
        later = {r['id']: r for r in core.execute(UNITS, 1)[0]}.get(unit['id'])
        moved = bool(later) and (later['x'], later['y']) != (unit['x'], unit['y'])
        row = dict(label=label, unit=unit['id'], before={k: unit[k] for k in ('activity', 'fortified', 'moves', 'x', 'y')},
                   request=offer['request'], path_turns=(offer.get('path') or {}).get('turns'), status=answer.get('status'),
                   reason=answer.get('reason'), after=later and dict(later, activity=name.get(later['activity'], later['activity'])))
        row['pass'] = answer.get('status') == 'ok' and moved and later['activity'] in (acts['awake'], acts['mission']) and not later['fortified']
        value['submits'].append(row); print('CL25 Q4 submit', row, flush=True)

    submit_case('fortified head move_to', lambda r: r['activity'] == 'sleep' and r['fortified'], 'move_to')
    submit_case('sleeping head move', lambda r: r['activity'] == 'sleep' and not r['fortified'], 'move')
    submit_case('alert head move_to', lambda r: r['activity'] == 'sentry', 'move_to')
    value['rows_ok'] = all(r['ok'] for r in rows); ran = [s for s in value['submits'] if s.get('status') != 'NOT RUN']
    value['status'] = 'PASS' if value['rows_ok'] and value['legal_state_equal'] and ran and all(s['pass'] for s in ran) else 'FAIL'
    print('CL25 Q4', value['status'], 'rows_ok', value['rows_ok'], 'legal_state_equal', value['legal_state_equal'],
          [(r['id'], r['activity'], r['fortified'], r['offers']['move_to'], r['offers']['move']) for r in rows], flush=True)
    return value



def select_city(core, out, action):
    """CL26 (C5u Q3, row 60): EUI CityView.lua:1178-1190 inside the returned production choice, staged through the same
    bridge as the client's list click: Game.CityPushOrder (the policy's production_push), then UI.SelectCity(the next own
    city with an empty queue) and UI.LookAtSelectionPlot(). Refused forms first (nothing submitted, state equal)."""
    t = action['request'].split()
    city, order, flags, symbol = int(t[5]), int(t[7]), int(t[8]), t[9]
    other = core.execute('for c in Players[0]:Cities() do if c:GetID()~=%d and c:GetOrderQueueLength()==0 and not c:IsPuppet() '
                         'then return c:GetID() end end return -1' % city, 1)[0]
    value = dict(status='RUNNING', policy_command=action['request'], city=city, other=other, look_at=core.execute('return UI.LookAtSelectionPlot~=nil', 1)[0])
    if other is None or other < 0: return dict(value, status='NOT RUN', reason='no other own city with an empty queue')
    push = 'Game.CityPushOrder(Players[0]:GetCityByID(%d),%d,GameInfoTypes[%s],%s,%s,%s)' % (
        city, order, json.dumps(symbol), *['true' if flags & b else 'false' for b in (1, 2, 4)])
    foreign = core.execute('for p=1,21 do local pl=Players[p] if pl and pl:IsAlive() then if pl:GetCapitalCity() then return p end end end return -1', 1)[0]
    log = out / 'core/core_requests.jsonl'
    def respond(name, body):
        core.execute('function %s() %s end' % (name, body))
        lines = len(log.read_text().splitlines()) if log.is_file() else 0
        m = mark(core); ok, error = core.respond(name)
        return dict(returned=ok, error=error or None, trace=core.execute(TRACE_SINCE % m, 1)[0],
                    submitted=[json.loads(l)['request'] for l in log.read_text().splitlines()[lines:]] if log.is_file() else [])
    before = state_hash(core, out, 'cl26_select_city_refusals_before')
    value['refused_forms'] = {
        'foreign city': respond('CL26SelectForeign', push + ';UI.SelectCity(Players[%d]:GetCapitalCity())' % foreign),
        'no argument': respond('CL26SelectNone', push + ';UI.SelectCity()'),
        'twice': respond('CL26SelectTwice', push + ';UI.SelectCity(Players[0]:GetCityByID(%d));UI.SelectCity(Players[0]:GetCityByID(%d))' % (other, other)),
    }
    after = state_hash(core, out, 'cl26_select_city_refusals_after')
    value['refusals_ok'] = all(r['returned'] != 1 and not r['submitted'] for r in value['refused_forms'].values())
    value['refusals_state_equal'] = before == after
    look = ';UI.LookAtSelectionPlot()' if value['look_at'] else ''
    value['answer'] = respond('CL26SelectCity', push + ';UI.SelectCity(Players[0]:GetCityByID(%d))' % other + look)
    value['head_city'] = core.execute('local c=UI.GetHeadSelectedCity();return c and c:GetID() or -1', 1)[0]
    sub = value['answer']['submitted']
    value['status'] = 'PASS' if (value['answer']['returned'] == 1 and len(sub) == 2 and sub[0].split()[-6:] == t[-6:]
        and sub[1].split()[5:7] == [str(other), 'city_select'] and value['head_city'] == other and value['refusals_ok']
        and value['refusals_state_equal']) else 'FAIL'
    print('CL26 SelectCity', value['status'], value['answer'], 'head', value['head_city'], 'refusals', value['refusals_ok'], flush=True)
    return value


def requests_census(core, out, legal):
    """CL24 (row 54): the C5s Q5 requests in the first returned mandatory choice (T130, where the client meets them): the
    client's call form admitted, the out-of-bounds forms refused, the state hash unchanged; then the loaded chain
    listeners of requests 2 and 5 (CP TechPanel SerialEventGameDataDirty, VP CultureOverview SerialEventGreatWorksScreenDirty)."""
    unit = min(u['id'] for u in legal['units'])
    core.execute('CL24U=Players[0]:GetUnitByID(%d);CL24CP=Players[0]:GetCapitalCity():Plot()' % unit)
    before = state_hash(core, out, 'cl24_requests_before'); rows = []
    for label, lua, admitted in REQUESTS:
        m = mark(core)
        value = core.execute('local u,cp=CL24U,CL24CP;local ok,v=pcall(function() return %s end);return {ok=ok,value=tostring(v)}' % lua, 1)[0]
        value.update(label=label, call=lua, expected='admitted' if admitted else 'refused', **core.execute(TRACE_SINCE % m, 1)[0])
        value['pass'] = value['ok'] == admitted and (admitted or 'refused during a mandatory human choice' in value['value'])
        rows.append(value)
    chains = {}
    for event in ('SerialEventGameDataDirty', 'SerialEventGreatWorksScreenDirty'):
        old = core.execute('return CL21Chains', 1)[0] or {}
        fired = core.execute('local ok,err=pcall(Events.%s);local e=CL16ListenerErrors;CL16ListenerErrors={};return {ok=ok,err=tostring(err),errors=e}' % event, 1)[0]
        new = core.execute('return CL21Chains', 1)[0] or {}
        chains[event] = dict(fired, contexts={n: dict(calls=r['calls'] - (old.get(n) or {}).get('calls', 0),
            refused={k: v - ((old.get(n) or {}).get('refused') or {}).get(k, 0) for k, v in (r.get('refused') or {}).items()
                     if v - ((old.get(n) or {}).get('refused') or {}).get(k, 0)})
            for n, r in new.items() if r['calls'] != (old.get(n) or {}).get('calls', 0)})
    after = state_hash(core, out, 'cl24_requests_after')
    value = dict(unit=unit, rows=rows, passed=sum(r['pass'] for r in rows), total=len(rows), listeners=chains,
                 state_before=before, state_after=after, state_equal=before == after)
    print('CL24 requests', value['passed'], '/', value['total'], 'state_equal', value['state_equal'],
          [r['label'] for r in rows if not r['pass']], {e: {n: c['refused'] for n, c in v['contexts'].items()} for e, v in chains.items()}, flush=True)
    return value


def run(core, out, report, turns):
    m4 = dict(status='RUNNING', decisions=[], commands=[], turns=[])
    lab = os.environ.get('CIV5_CL31_LAB') == '1'
    reply = core.cl20_last_reply
    start = reply.get('turn'); target = start + turns; m4.update(start_turn=start, target_turn=target)

    def submit(request, label):
        answer = core.json('submit', request.encode())
        m4['commands'].append(dict(request=request, status=answer.get('status'), label=label))
        assert answer['status'] == 'ok', answer
        return answer

    def stop(why):
        m4.update(status='STOPPED', stop=why); print('M4 STOP', why, flush=True)

    cl3.signature(core.dll, 'civ5core_ui_core_busy', c.c_int, [c.c_uint64])
    def busy():  # CL21 (C6o Q2): the engine busy value in this window (native ABI; 1 only inside an AI-progress callback)
        return core.dll.civ5core_ui_core_busy(core.handle)

    def segment(label):
        if getattr(core, 'cl20_progress_segment', None): core.cl20_progress_segment(label)

    m4['cl21_busy_arity'] = core.execute('local ok,n=pcall(function() return select("#",IsGameCoreBusy(1)) end);'
                                         'return {zero=select("#",IsGameCoreBusy()),one_ok=ok,one=n,value=IsGameCoreBusy()}', 1)[0]
    try:
        for _ in range(400):
            status, kind = reply.get('status'), reply.get('decision_kind')
            if status == 'pending_decision' and kind == 'mandatory_choice':
                legal, obs = core.json('legal_commands'), core.json('observe')
                action = choose_mandatory(legal, obs)
                import cl29
                if not action: action = cl29.choose(legal, obs)
                if getattr(core, 'cl21_chains', False):
                    seen = m4.setdefault('cl29_popups', [])
                    # After T140 only (the T130-T140 path must reproduce state26-01's T140); research (CL24) and production
                    # (CityView, CL15-CL17) have their own client-path steps.
                    # CL30 (row 74): CIV5_CL30_EVENT_T139=1 also takes the natural T139 city event (CITY_EVENT_NOMADS, blocking 26).
                    first = 139 if os.environ.get('CIV5_CL30_EVENT_T139') == '1' and reply.get('blocking_type') == 26 else 140
                    if lab: first = 139  # CL31 item 1: the lab copies are T139
                    if reply['turn'] >= first and reply.get('blocking_type') not in [p['blocking'] for p in seen] + [1, 2]:
                        seen.append(guarded(cl29.popup_census, core, out, reply)); seen[-1].setdefault('blocking', reply.get('blocking_type'))
                        if seen[-1].get('status') != 'PASS':
                            stop(dict(turn=reply['turn'],kind=kind,blocking=reply.get('blocking_type'),reason='blocking popup consumer not qualified',
                                      popup=seen[-1].get('popup_name'),detail=seen[-1].get('reason') or seen[-1].get('error'))); break
                    if 'cl29_reads' not in m4 and reply['turn'] >= 140 and not lab:
                        m4['cl29_reads'] = dict(turn=reply['turn'], **guarded(cl29.census, core, out, 'cl29_reads', cl29.READS,
                            'c=Players[0]:GetCapitalCity();cp=c:Plot();t=Teams[Players[0]:GetTeam()];o=-1;for p=1,62 do local x=Players[p] if x and x:IsAlive() and x:IsMajorCiv() then o=p;break end end', True))
                        m4['cl29_routes'] = dict(turn=reply['turn'], **guarded(cl29.routes, core, out))
                    if 'cl31_info' not in m4 and (reply['turn'] >= 160 or lab):
                        # CL31 (rows 80-82, 84): the informational windows' reads, in the choice and inside an answer transaction.
                        m4['cl31_info'] = dict(turn=reply['turn'], **guarded(cl29.census, core, out, 'cl31_info', cl29.INFO, cl29.INFO_SETUP, True))
                    if 'cl29_cityview' not in m4 and reply['turn'] >= 140 and reply.get('blocking_type') == 2 and not lab:
                        m4['cl29_cityview'] = dict(turn=reply['turn'], **guarded(cl29.cityview, core, out))
                    # CL30 (state30-03 T139): the census steps submit their own requests (notification_activate, staged answers),
                    # so the answer is re-chosen from a fresh legal list (next sequence); the state is unchanged (checked above).
                    legal, obs = core.json('legal_commands'), core.json('observe')
                    action = choose_mandatory(legal, obs) or cl29.choose(legal, obs)
                row = dict(turn=reply['turn'], kind=kind, blocking=reply.get('blocking_type'), mandatory=obs.get('mandatory'),
                           offered=len(legal['commands']), busy=busy())
                m4['decisions'].append(row)
                if action and action['type'] == 'research':
                    action = next((a for a in legal['commands'] if a['type'] == 'research_choice' and a['symbol'] == action['symbol']
                                   and a['unit'] == 0 and a['x'] == 0 and a['y'] == -1), None)
                    if action and getattr(core, 'cl21_chains', False):
                        # CL24: the client's path through the original TechTree (the click submits the same command).
                        if 'cl21_unitpanel' not in m4: m4['cl21_unitpanel'] = unitpanel(core, out, legal)
                        tree = guarded(techtree, core, out, action); m4.setdefault('cl24_techtree', []).append(dict(turn=reply['turn'], **tree))
                        if tree.get('status') != 'PASS':
                            stop(dict(turn=reply['turn'], kind=kind, reason='TechTree path: %s' % tree.get('stop', tree.get('error')))); break
                        row.update(command=tree['command'], control='EUI TechTree TechButton (TechSelected -> Network.SendResearch)')
                        reply = core.json('end_turn_interactive', 90000); cl3.write(out / 'm4.json', m4); continue
                if not action:
                    stop(dict(turn=reply['turn'], kind=kind, blocking=reply.get('blocking_type'),
                              reason='no contract row answers this mandatory blocker (CL5 choice policy found no command)'))
                    break
                if 'cl22_infoaddict' not in m4 and getattr(core, 'cl21_chains', False) and not lab: m4['cl22_infoaddict'] = guarded(infoaddict, core, out)
                if 'cl24_requests' not in m4 and getattr(core, 'cl21_chains', False) and not lab: m4['cl24_requests'] = guarded(requests_census, core, out, legal)
                if 'cl25_snapshot_choice' not in m4 and getattr(core, 'cl21_chains', False) and not lab: m4['cl25_snapshot_choice'] = guarded(snapshot, core, out, 'choice')
                if 'cl21_unitpanel' not in m4: m4['cl21_unitpanel'] = unitpanel(core, out, legal)
                if (getattr(core, 'cl21_chains', False) and action['type'] == 'production_push' and 'cl26_select_city' not in m4
                        and reply['turn'] >= 138 and not lab):
                    sel = guarded(select_city, core, out, action)
                    m4.setdefault('cl26_select_city_attempts', []).append(dict(turn=reply['turn'], status=sel.get('status'), reason=sel.get('reason')))
                    if sel.get('status') != 'NOT RUN':
                        m4['cl26_select_city'] = dict(turn=reply['turn'], **sel)
                        if sel.get('status') != 'PASS':
                            stop(dict(turn=reply['turn'], kind=kind, reason='CityView SelectCity path: %s' % sel.get('error', sel.get('answer')))); break
                        row.update(command=sel['answer']['submitted'][0], control='EUI CityView list (CityPushOrder, UI.SelectCity, LookAtSelectionPlot)')
                        reply = core.json('end_turn_interactive', 90000)
                        m4['cl26_select_city']['next'] = dict(status=reply.get('status'), kind=reply.get('decision_kind'), turn=reply.get('turn'),
                                                              head_city=core.execute('local c=UI.GetHeadSelectedCity();return c and c:GetID() or -1', 1)[0])
                        cl3.write(out / 'm4.json', m4); continue
                row['command'] = action['request']; submit(action['request'], 'mandatory %s' % action['type'])
                reply = core.json('end_turn_interactive', 90000)
            elif status == 'pending_decision':
                legal = core.json('legal_commands'); d = legal.get('diplomacy') or {}
                state, speaker = d.get('state'), d.get('from')
                offered = [a['request'] for a in legal['commands']]
                row = dict(turn=reply['turn'], kind=kind, state=state, speaker=speaker, message=d.get('message'), offered=offered,
                           dialog=handler(state), busy=busy())
                m4['decisions'].append(row)
                if state not in ROWS:
                    stop(dict(turn=reply['turn'], kind=kind, state=state, speaker=speaker, handler=handler(state),
                              reason='first returned state without a contract row (host/CONTRACT.md R6)'))
                    break
                choice, control = ROWS[state]
                # CL22: the client path (C5q): the FIFO head reaches the leader screen first (civ5core_lua_dispatch_pending).
                row['dispatch'] = dispatch(core)
                if row['dispatch']['result'] != 1:
                    stop(dict(turn=reply['turn'], state=state, speaker=speaker, reason='leader message not dispatchable', **row['dispatch'])); break
                if state not in TRADE:
                    # CL20 (e): DiploTrade's listener clears the UI scratch deal in a non-trade leader state (TradeLogic.lua:401).
                    before = state_hash(core, out, f'm4_clear_{len(m4["decisions"])}_before')
                    value = core.execute('local d=UI.GetScratchDeal();local n=d:GetNumItems();local ok,err=pcall(function() d:ClearItems() end);'
                                         'return {ok=ok,err=tostring(err),items_before=n,items_after=d:GetNumItems()}', 1)[0]
                    after = state_hash(core, out, f'm4_clear_{len(m4["decisions"])}_after')
                    row['cl20_clear_items'] = dict(value, state_equal=before == after, before=before, after=after)
                if 'cl29_leader' not in m4 and getattr(core, 'cl21_chains', False):
                    import cl29
                    m4['cl29_leader'] = dict(turn=reply['turn'], state=state, speaker=speaker, **guarded(cl29.census, core, out, 'cl29_leader', cl29.LEADER,
                        's=Players[%d];o=-1;for p=1,62 do local x=Players[p] if p~=%d and x and x:IsAlive() and x:IsMajorCiv() then o=p;break end end' % (speaker, speaker)))
                if 'cl25_snapshot_diplomacy' not in m4 and getattr(core, 'cl21_chains', False) and not lab: m4['cl25_snapshot_diplomacy'] = dict(guarded(snapshot, core, out, 'diplomacy'), turn=reply['turn'], state=state, speaker=speaker)
                request = next((r for r in offered if r.split()[-3:] == ['diplomacy_choice', str(speaker), str(choice)]
                                or r.split()[-4:-1] == ['diplomacy_choice', str(speaker), str(choice)]), None)
                if not request:
                    stop(dict(turn=reply['turn'], state=state, reason='contract control %s not offered' % control)); break
                row.update(control=control, command=request)
                if not client_answer(core, out, row, state, speaker, request):
                    stop(dict(turn=reply['turn'], state=state, speaker=speaker, reason=row.get('stop'))); break
                reply = core.json('end_turn_interactive', 90000)
                row['continuation'] = dict(envelope={k:reply.get(k) for k in ('status','turn','decision_kind','blocking_type')},
                                           legal=core.json('legal_commands'))
                if state == 41:
                    from state20 import DUMP
                    pending = row['continuation']['legal'].get('diplomacy') or {}
                    row['continuation']['scratch'] = core.execute(DUMP, 1)[0]
                    row['continuation']['scratch_equal_to_refusal'] = row['continuation']['scratch'] == row['response']['scratch_after']
                    if pending.get('state') != 13 or pending.get('from') != speaker:
                        stop(dict(turn=reply['turn'],state=state,speaker=speaker,reason='state41 refusal did not retain the same speaker in explicit terminal state13')); break
                    if not row['continuation']['scratch_equal_to_refusal']:
                        stop(dict(turn=reply['turn'],state=state,speaker=speaker,reason='state41 cleared scratch changed before terminal state13 delivery')); break
                    row['terminal13'] = dict(status='WAITING_FOR_EXPLICIT_ANSWER', pending=pending)
                elif state == 13 and len(m4['decisions']) >= 2:
                    offer = m4['decisions'][-2]
                    if offer.get('state') == 41 and offer.get('speaker') == speaker:
                        if not row['cl20_clear_items']['state_equal'] or row['command'] in [a['request'] for a in row['continuation']['legal']['commands']]:
                            stop(dict(turn=reply['turn'],state=state,speaker=speaker,reason='terminal state13 did not preserve the cleared scratch or consume its explicit answer')); break
                        offer['terminal13'] = dict(status='PASS', command=row['command'], response=row['response'], continuation=row['continuation'])
                        cl3.write(out / 'state41-refusals.json', dict(qualified_positive=True, transition_complete=True,
                            cases=offer['state41_refusals'], response=offer['response'], terminal13=offer['terminal13']))
            elif status == 'ok':
                turn = reply['turn']
                if turn == 140 and 'cl29_t140' not in m4 and not lab:
                    # CL29: the continuing game equals state26-01's saved T140 (E:\civ5-cl26-20261020\work\state26-01\saves\T140.c5rt).
                    t140 = state_hash(core, out, 'cl29_t140')
                    m4['cl29_t140'] = dict(state=t140, equal_state26_01=t140['sha256'] == 'a9ef66f3d03d5ed333f74c61f3ec8590cf2e139b60e89c27891f1937ea1617b2')
                    print('CL29 T140', m4['cl29_t140'], flush=True)
                if turn == 160 and 'cl31_t160' not in m4:
                    # CL31: the replay reaches CL30's T160 (state30-05's saved state, E:\civ5-cl30-20261021\work\state30-05\saves\T160.c5rt).
                    t160 = state_hash(core, out, 'cl31_t160', keep=True)
                    m4['cl31_t160'] = dict(state=t160, equal_state30_05=t160['sha256'] == '08d245aed06ca78708438d1fa557c9c1c5c9ab69ce07fc94f17d03d8e1e4d0c0')
                    print('CL31 T160', m4['cl31_t160'], flush=True)
                    if not m4['cl31_t160']['equal_state30_05']:
                        stop(dict(turn=turn,reason='candidate prefix differs from accepted raw T160')); break
                if turn >= target: break
                if os.environ.get('CIV5_CL20_IDLE_CITIZENS') and 'idle_citizens' not in m4:
                    # CL20 (b) at idle: the CityView enter listener's call outside a returned choice (opt-in check).
                    before = state_hash(core, out, 'm4_idle_citizens_before'); count = len(m4['commands'])
                    lines = (out / 'core/core_requests.jsonl').read_text().splitlines()
                    value = core.execute('local ok,err=pcall(Network.SendUpdateCityCitizens,Players[0]:GetCapitalCity():GetID());return {ok=ok,err=tostring(err)}', 1)[0]
                    after = state_hash(core, out, 'm4_idle_citizens_after')
                    m4['idle_citizens'] = dict(turn=turn, value=value, state_equal=before == after,
                        submitted=[json.loads(l)['request'] for l in (out / 'core/core_requests.jsonl').read_text().splitlines()[len(lines):]])
                    print('CL20 idle citizens', m4['idle_citizens'], flush=True)
                orders = []; m4.setdefault('idle_busy', []).append(dict(turn=turn, busy=busy()))
                for _ in range(64):
                    legal = core.json('legal_commands')
                    unit = next((u for u in sorted(legal['units'], key=lambda u: u['id']) if u['needs_order']), None)
                    if not unit: break
                    action = next((a for kind_ in ('fortify', 'sleep') for a in legal['commands'] if a['type'] == kind_ and a['unit'] == unit['id']), None)
                    if not action:
                        stop(dict(turn=turn, unit=unit['id'], reason='unit needs orders and offers neither Fortify nor Sleep (EUI UnitPanel action list)'))
                        break
                    # CL20 (d): the unit as the head selection (UI state only), the two queries, then the list cleared again.
                    cl3.signature(core.dll, 'civ5core_ui_select_unit', c.c_int, [c.c_uint64, c.c_int, c.c_int])
                    core.checked(core.dll.civ5core_ui_select_unit(core.handle, 0, unit['id']))
                    can = core.execute('return {work=UI.CanSelectionListWork(),found=UI.CanSelectionListFound(),type=UI.GetHeadSelectedUnit():GetUnitType(),'
                                       'work_args={pcall(UI.CanSelectionListWork,1,2)},found_args={pcall(UI.CanSelectionListFound,1)},'
                                       # CL22 (row 50): InGame.lua:997/1003 through ICvUserInterface::GetSelectedUnits.
                                       'worker_plots={pcall(function() local t=Players[0]:GetRecommendedWorkerPlots();if not t then return -1 end;'
                                       'local r={};for _,v in ipairs(t) do r[#r+1]=v.plot:GetX()..","..v.plot:GetY()..":"..v.buildType end;return table.concat(r," ") end)},'
                                       'found_plots={pcall(function() local t=Players[0]:GetRecommendedFoundCityPlots();if not t then return -1 end;'
                                       'local r={};for _,p in ipairs(t) do r[#r+1]=p:GetX()..","..p:GetY() end;return table.concat(r," ") end)}}', 1)[0]
                    core.checked(core.dll.civ5core_ui_select_unit(core.handle, -1, -1))
                    can['empty'] = core.execute('return {work=UI.CanSelectionListWork(),found=UI.CanSelectionListFound(),'
                        'worker_plots={pcall(function() return Players[0]:GetRecommendedWorkerPlots() or -1 end)},'
                        'found_plots={pcall(function() return Players[0]:GetRecommendedFoundCityPlots() or -1 end)}}', 1)[0]
                    m4.setdefault('selection_queries', []).append(dict(turn=turn, unit=unit['id'], **can))
                    submit(action['request'], action['type']); orders.append(action['request'])
                if m4['status'] == 'STOPPED': break
                core.cl20_route_turn_end()
                began = time.perf_counter(); reply = core.json('end_turn_interactive', 90000)
                m4['turns'].append(dict(turn=turn, orders=orders, end_turn=dict(status=reply.get('status'), turn=reply.get('turn'),
                    kind=reply.get('decision_kind'), blocking=reply.get('blocking_type')), seconds=time.perf_counter() - began))
                # The engine-level M4 delivers no UI frames; the callback stream is drained (counted) so it stays bounded.
                drained = 0; queued = []
                while True:
                    batch = json.loads(core.dll.civ5core_ui_drain_callbacks(core.handle) or b'[]')
                    if not batch: break
                    drained += len(batch)
                    queued += [r for r in batch if str(r.get('name', '')).endswith('AddPopup')]  # ui.AddPopup (not AddPopupText)
                m4['turns'][-1]['callbacks_drained'] = drained
                # CL31 (rows 81/83/84): the BUTTONPOPUP records the engine queued during the turn (splashes, overviews); the
                # first of each type from T160 on is delivered to the installed contexts (CIV5_CL31_SPLASHES=1), counted.
                import cl29
                types = [cl29.popup_args(r)['Type'] for r in queued]
                m4['turns'][-1]['queued_popups'] = types
                if os.environ.get('CIV5_CL31_SPLASHES') == '1' and reply.get('turn', 0) >= (139 if lab else 160):
                    met = m4.setdefault('cl31_queued', [])
                    for record, kind_ in zip(queued, types):
                        if kind_ is None or kind_ in [q['popup_info']['Type'] for q in met if q.get('popup_info')]: continue
                        met.append(guarded(cl29.splash_census, core, out, reply.get('turn'), record))
                        met[-1].setdefault('popup_info', cl29.popup_args(record))
                        if met[-1].get('status') != 'PASS':
                            stop(dict(turn=reply.get('turn'),reason='queued popup consumer not qualified',
                                      popup=met[-1].get('popup_name'),detail=met[-1].get('reason') or met[-1].get('error'))); break
                    if m4['status'] != 'RUNNING': break
                if m4['turns'][-1]['seconds'] > 90: print('CL31 long AI turn', turn, m4['turns'][-1]['seconds'], flush=True)
                segment('T%d->' % turn); print('M4 turn', m4['turns'][-1], flush=True)
            else:
                stop(dict(reply={k: reply.get(k) for k in ('status', 'turn', 'decision_kind', 'error')})); break
            cl3.write(out / 'm4.json', m4)
        m4['reached_turn'] = reply.get('turn'); m4['turns_completed'] = (reply.get('turn') or start) - start
        if m4['status'] == 'RUNNING' and reply.get('status') == 'ok' and reply.get('turn') == target and lab:
            m4['status'] = 'PASS'  # CL31 item 1: a lab copy is not saved
        elif m4['status'] == 'RUNNING' and reply.get('status') == 'ok' and reply.get('turn') == target:
            save(core, out, report, m4)
            if getattr(core, 'cl21_chains', False): m4['cl25_q4'] = guarded(q4_moves, core, out)
    except Exception as error:
        m4.update(status='FAIL', error=str(error)[:1500]); print('M4 FAIL', error, flush=True)
    cl3.write(out / 'm4.json', m4)
    return m4


def save(core, out, report, m4):
    private = out / 'saves'; private.mkdir()
    for name, result, args in (('save_private', c.c_char_p, [c.c_uint64, c.c_char_p, c.c_char_p]),
                               ('read_save_header', c.c_char_p, [c.c_char_p, c.c_char_p])):
        cl3.signature(core.dll, 'civ5core_' + name, result, args)
    checkpoint = private / ('T%d.c5rt' % m4['target_turn'])
    before = dict(state=state_hash(core, out, 'm4_save_before'), observation=core.json('observe'))
    gate('CL20 private T%d save' % m4['target_turn'])
    m4['save'] = core.json('save_private', cl3.encoded(private), cl3.encoded(checkpoint))
    after = dict(state=state_hash(core, out, 'm4_save_after', keep=True), observation=core.json('observe'))
    m4['save_unchanged'] = before['state'] == after['state'] and before['observation'] == after['observation']
    m4['saved'] = dict(state=after['state'], observation_sha256=digest(after['observation']), file=cl3.info(checkpoint))
    cl3.write(out / 'saved-observation.json', after['observation'])
    saved_yields = core.execute(STATIC_YIELDS, 1)[0]
    m4['saved_static_yields'] = saved_yields
    # Capture the row-47 comparison before teardown; the fresh process starts only after this core closes.
    cl3.signature(core.dll, 'civ5core_cl21_probe_recalculate_landmasses', c.c_int, [c.c_uint64])
    core.checked(core.dll.civ5core_cl21_probe_recalculate_landmasses(core.handle))
    m4['post_load_step'] = dict(state=state_hash(core, out, 'm4_post_load_step', keep=True),
                                static_yields=core.execute(STATIC_YIELDS, 1)[0])
    print('M4 saved', m4['saved'], flush=True)
    m4['status'] = 'SAVED'


def finish_save(out, m4):
    """Run the fresh reload after state20 has released its native engine slot."""
    assert m4['status'] == 'SAVED'
    checkpoint = Path(m4['saved']['file']['path'])
    name = out.name + '-reload'
    with (out / 'fresh-process.log').open('wb') as log:
        child = subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('reload20.py')), '--name', name, '--source', str(out),
                                '--save', str(checkpoint)], cwd=Path(__file__).parent, env=os.environ, stdout=log, stderr=subprocess.STDOUT)
    fresh = cl3.read(WORK / name / 'run.json') if (WORK / name / 'run.json').is_file() else dict(status='FAIL', exit=child.returncode)
    m4['reload'] = dict(name=name, exit=child.returncode, status=fresh.get('status'), state=fresh.get('state'),
                        observation_sha256=fresh.get('observation_sha256'), error=fresh.get('error'))
    m4['reload_state_equal'] = fresh.get('state') == m4['saved']['state']
    m4['reload_observation_equal'] = fresh.get('observation_sha256') == m4['saved']['observation_sha256']
    if not m4['reload_observation_equal'] and fresh.get('observation') is not None:
        saved = cl3.read(out / 'saved-observation.json'); loaded = fresh['observation']
        m4['observation_differences'] = sorted(k for k in set(saved) | set(loaded) if saved.get(k) != loaded.get(k))
    kept = out / 'core' / 'state_cl10_m4_save_after.bin'; loaded = WORK / name / 'core' / 'state_cl10_reload.bin'
    if not m4['reload_state_equal'] and kept.is_file() and loaded.is_file():
        m4['reload_state_diff'] = diff(kept, loaded); cl3.write(out / 'reload-state-diff.json', m4['reload_state_diff'])
        print('M4 reload diff', {k: m4['reload_state_diff'][k] for k in ('changed_bytes', 'sections')}, flush=True)
    loaded_yields = fresh.get('static_yields') or []
    key = lambda r: (r['player'], r['city'])
    before_y = {key(r): r for r in m4['saved_static_yields']}
    m4['static_yield_differences'] = [dict(player=r['player'], city=r['city'], name=r['name'],
        changed={i: [before_y[key(r)]['y'][i], v] for i, v in enumerate(r['y']) if before_y.get(key(r)) and before_y[key(r)]['y'][i] != v})
        for r in loaded_yields if before_y.get(key(r)) and before_y[key(r)]['y'] != r['y']]
    print('M4 static yields', m4['static_yield_differences'], flush=True)
    if not m4['reload_state_equal'] and loaded.is_file():
        post = m4['post_load_step']['state']
        stepped = out / 'core' / 'state_cl10_m4_post_load_step.bin'
        m4['post_load_step'].update(equal_to_reload=post == fresh.get('state'),
            static_yields_equal_to_reload=m4['post_load_step']['static_yields'] == loaded_yields,
            diff_to_reload=None if post == fresh.get('state') else diff(stepped, loaded))
        print('M4 post-load step', {k: v for k, v in m4['post_load_step'].items() if k != 'diff_to_reload'}, flush=True)
    # CL21 row 47: reload equality = observation equal and the state dump equal to the continuing game after the load
    # path's post-load step (byte-equal without it, or equal once that step has run here).
    m4['reload_rule_equal'] = m4['reload_state_equal'] or bool((m4.get('post_load_step') or {}).get('equal_to_reload'))
    m4['status'] = 'PASS' if child.returncode == 0 and m4['save_unchanged'] and m4['reload_rule_equal'] and m4['reload_observation_equal'] else 'FAIL'
    cl3.write(out / 'm4.json', m4)
