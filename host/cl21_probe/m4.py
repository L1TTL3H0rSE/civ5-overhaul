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
        41: (0, 'EUI TradeLogic Refuse (generous offer: clear deal, REQUEST_HUMAN_REFUSAL)')}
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


def run(core, out, report, turns):
    m4 = dict(status='RUNNING', decisions=[], commands=[], turns=[])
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
                row = dict(turn=reply['turn'], kind=kind, blocking=reply.get('blocking_type'), mandatory=obs.get('mandatory'),
                           offered=len(legal['commands']), busy=busy())
                m4['decisions'].append(row)
                if action and action['type'] == 'research':
                    action = next((a for a in legal['commands'] if a['type'] == 'research_choice' and a['symbol'] == action['symbol']
                                   and a['unit'] == 0 and a['x'] == 0 and a['y'] == -1), None)
                if not action:
                    stop(dict(turn=reply['turn'], kind=kind, blocking=reply.get('blocking_type'),
                              reason='no contract row answers this mandatory blocker (CL5 choice policy found no command)'))
                    break
                if 'cl21_unitpanel' not in m4: m4['cl21_unitpanel'] = unitpanel(core, out, legal)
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
                if state not in TRADE:
                    # CL20 (e): DiploTrade's listener clears the UI scratch deal in a non-trade leader state (TradeLogic.lua:401).
                    before = state_hash(core, out, f'm4_clear_{len(m4["decisions"])}_before')
                    value = core.execute('local d=UI.GetScratchDeal();local n=d:GetNumItems();local ok,err=pcall(function() d:ClearItems() end);'
                                         'return {ok=ok,err=tostring(err),items_before=n,items_after=d:GetNumItems()}', 1)[0]
                    after = state_hash(core, out, f'm4_clear_{len(m4["decisions"])}_after')
                    row['cl20_clear_items'] = dict(value, state_equal=before == after, before=before, after=after)
                request = next((r for r in offered if r.split()[-3:] == ['diplomacy_choice', str(speaker), str(choice)]
                                or r.split()[-4:-1] == ['diplomacy_choice', str(speaker), str(choice)]), None)
                if not request:
                    stop(dict(turn=reply['turn'], state=state, reason='contract control %s not offered' % control)); break
                row.update(control=control, command=request); submit(request, 'diplomacy state %s' % state)
                reply = core.json('end_turn_interactive', 90000)
            elif status == 'ok':
                turn = reply['turn']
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
                                       'work_args={pcall(UI.CanSelectionListWork,1,2)},found_args={pcall(UI.CanSelectionListFound,1)}}', 1)[0]
                    core.checked(core.dll.civ5core_ui_select_unit(core.handle, -1, -1))
                    can['empty'] = core.execute('return {work=UI.CanSelectionListWork(),found=UI.CanSelectionListFound()}', 1)[0]
                    m4.setdefault('selection_queries', []).append(dict(turn=turn, unit=unit['id'], **can))
                    submit(action['request'], action['type']); orders.append(action['request'])
                if m4['status'] == 'STOPPED': break
                core.cl20_route_turn_end()
                began = time.perf_counter(); reply = core.json('end_turn_interactive', 90000)
                m4['turns'].append(dict(turn=turn, orders=orders, end_turn=dict(status=reply.get('status'), turn=reply.get('turn'),
                    kind=reply.get('decision_kind'), blocking=reply.get('blocking_type')), seconds=time.perf_counter() - began))
                # The engine-level M4 delivers no UI frames; the callback stream is drained (counted) so it stays bounded.
                drained = 0
                while True:
                    batch = json.loads(core.dll.civ5core_ui_drain_callbacks(core.handle) or b'[]')
                    if not batch: break
                    drained += len(batch)
                m4['turns'][-1]['callbacks_drained'] = drained
                segment('T%d->' % turn); print('M4 turn', m4['turns'][-1], flush=True)
            else:
                stop(dict(reply={k: reply.get(k) for k in ('status', 'turn', 'decision_kind', 'error')})); break
            cl3.write(out / 'm4.json', m4)
        m4['reached_turn'] = reply.get('turn'); m4['turns_completed'] = (reply.get('turn') or start) - start
        if m4['status'] == 'RUNNING' and reply.get('status') == 'ok' and reply.get('turn') == target:
            save(core, out, report, m4)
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
    print('M4 saved', m4['saved'], flush=True)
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
        saved = after['observation']; loaded = fresh['observation']
        m4['observation_differences'] = sorted(k for k in set(saved) | set(loaded) if saved.get(k) != loaded.get(k))
    kept = out / 'core' / 'state_cl10_m4_save_after.bin'; loaded = WORK / name / 'core' / 'state_cl10_reload.bin'
    if not m4['reload_state_equal'] and kept.is_file() and loaded.is_file():
        m4['reload_state_diff'] = diff(kept, loaded); cl3.write(out / 'reload-state-diff.json', m4['reload_state_diff'])
        print('M4 reload diff', {k: m4['reload_state_diff'][k] for k in ('changed_bytes', 'sections')}, flush=True)
    loaded_yields = fresh.get('static_yields') or []
    key = lambda r: (r['player'], r['city'])
    before_y = {key(r): r for r in saved_yields}
    m4['static_yield_differences'] = [dict(player=r['player'], city=r['city'], name=r['name'],
        changed={i: [before_y[key(r)]['y'][i], v] for i, v in enumerate(r['y']) if before_y.get(key(r)) and before_y[key(r)]['y'][i] != v})
        for r in loaded_yields if before_y.get(key(r)) and before_y[key(r)]['y'] != r['y']]
    print('M4 static yields', m4['static_yield_differences'], flush=True)
    if not m4['reload_state_equal'] and loaded.is_file():
        # CL21 item 1: the load path's map step (RecalculateLandmasses) once in this continuing game, after the save.
        cl3.signature(core.dll, 'civ5core_cl21_probe_recalculate_landmasses', c.c_int, [c.c_uint64])
        core.checked(core.dll.civ5core_cl21_probe_recalculate_landmasses(core.handle))
        post = state_hash(core, out, 'm4_post_load_step', keep=True)
        stepped = out / 'core' / 'state_cl10_m4_post_load_step.bin'
        m4['post_load_step'] = dict(state=post, equal_to_reload=post == fresh.get('state'),
            static_yields_equal_to_reload=core.execute(STATIC_YIELDS, 1)[0] == loaded_yields,
            diff_to_reload=None if post == fresh.get('state') else diff(stepped, loaded))
        print('M4 post-load step', {k: v for k, v in m4['post_load_step'].items() if k != 'diff_to_reload'}, flush=True)
        if stepped.is_file(): stepped.unlink()
    for path in (kept, loaded):
        if path.is_file(): path.unlink()
    # CL21 row 47: reload equality = observation equal and the state dump equal to the continuing game after the load
    # path's post-load step (byte-equal without it, or equal once that step has run here).
    m4['reload_rule_equal'] = m4['reload_state_equal'] or bool((m4.get('post_load_step') or {}).get('equal_to_reload'))
    m4['status'] = 'PASS' if child.returncode == 0 and m4['reload_rule_equal'] and m4['reload_observation_equal'] else 'FAIL'
