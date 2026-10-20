"""CL18: after the Library answer and the resume, the resume-time engine callbacks delivered to the installed
contexts per the interim resume contract (host/CONTRACT.md CL18), then the original controls at idle T129:
ActionInfoPanel End Turn (UNIT NEEDS ORDERS -> Actions.SelectUnit(GetFirstReadyUnit)), UnitPanel's Fortify
action and CycleLeft, and End Turn -> T130. Game.HandleAction/CycleUnits/DoControl and
Player.EndTurnsForReadyUnits are mapped to commands as the client's m3_actions.cpp/m2_bridge.cpp map them.
Raw pairs around every delivery and every non-command click; refusals are recorded, never hidden."""
import json

# InterfaceDirtyBits (CvEnums.h:992-1032, declaration order) -> the installed Lua's SerialEvent*Dirty transport.
BITS = ['SelectionCamera', 'Fog', 'Waypoints', 'PercentButtons', 'MiscButtons', 'PlotListButtons', 'SelectionButtons',
    'CitizenButtons', 'ResearchButtons', 'Event', 'Center', 'GameData', 'Score', 'TurnTimer', 'Help', 'MinimapSection',
    'SelectionSound', 'Cursor', 'CityInfo', 'UnitInfo', 'Popup', 'CityScreen', 'InfoPane', 'HighlightPlot', 'ColoredPlots',
    'BlockadedPlots', 'Financial_Screen', 'Foreign_Screen', 'Soundtrack', 'Domestic_Advisor', 'Advanced_Start',
    'NationalBorders', 'Policies', 'PlotData', 'EspionageScreen', 'LeagueScreen', 'GreatWorksScreen']
DIRTY = {8: 'SerialEventResearchDirty', 11: 'SerialEventGameDataDirty', 12: 'SerialEventScoreDirty',
    13: 'SerialEventTurnTimerDirty', 18: 'SerialEventCityInfoDirty', 19: 'SerialEventUnitInfoDirty',
    21: 'SerialEventCityScreenDirty', 34: 'SerialEventEspionageScreenDirty', 35: 'SerialEventLeagueScreenDirty',
    36: 'SerialEventGreatWorksScreenDirty'}
UNIT_INFO = 19
CONTEXTS = ('TopPanel', 'UnitPanel', 'ActionInfoPanel', 'NotificationPanel')


def fields(record):
    return [f.get('value') for f in record.get('payload', [])]


def lua_value(value):
    if isinstance(value, bool): return 'true' if value else 'false'
    if value is None: return 'nil'
    return json.dumps(value)



def dirty_reconciliation(stream):
    """CL21 (C6o Q3): the frame's setDirty records against C6O-DIRTY-01/02, read-only (delivery is unchanged). If these
    records were written off the UI thread (the exe's core thread runs the AI round and the turn start), they would land in
    the pending set and one merge would replay the last-true bits ascending through setDirty: at most one ScoreDirty.
    The engine delivers them live in stream order: one ScoreDirty per setDirty(12, any) record (row 7)."""
    last, score = {}, 0
    for x in stream:
        if x['name'] != 'ui.setDirty': continue
        bit, value = x['args'][0], bool(x['args'][1])
        last[bit] = value; score += bit == 12
    pending = sorted(b for b, v in last.items() if v)
    return dict(set_dirty=sum(x['name'] == 'ui.setDirty' for x in stream), engine_score_dirty=score,
                pending_merge_score_dirty=int(12 in pending), pending_true_ascending=pending,
                pending_false_last=sorted(b for b, v in last.items() if not v))

class Resume:
    def __init__(self, core, out, tail, abi, pair, submit_legal, auto_unit_cycle):
        self.core, self.out, self.tail, self.abi, self.pair = core, out, tail, abi, pair
        self.submit_legal, self.auto = submit_legal, auto_unit_cycle
        self.mode = None
        self.rows = tail.setdefault('cl18', {}).setdefault('deliveries', [])

    def plan(self, records):
        """CL19 resume table (host/CONTRACT.md): the direct events in stream order. Dirty transports come from the
        engine's flush (civ5core_ui_flush_dirty), except ScoreDirty, which setDirty(12, any) posts itself (C5P-DIRTY-02)."""
        calls, retained, cycle = [], [], False
        for r in records:
            name, args = r.get('name'), fields(r)
            if name == 'ui.PublishActivePlayerTurnStart': calls.append(('Events.ActivePlayerTurnStart', []))
            elif name == 'ui.PublishActivePlayerTurnEnd' and getattr(self.core, 'cl20_skip_turn_end', 0):
                self.core.cl20_skip_turn_end -= 1
                retained.append(dict(name=name, args=args, reason='CL20: delivered in the first AI-progress frame (the client routes it there, C5o Q4)'))
            elif name == 'ui.PublishActivePlayerTurnEnd': calls.append(('Events.ActivePlayerTurnEnd', []))
            elif name == 'ui.PublishRemotePlayerTurnStart': calls.append(('Events.RemotePlayerTurnStart', []))
            elif name == 'ui.PublishRemotePlayerTurnEnd': calls.append(('Events.RemotePlayerTurnEnd', []))
            elif name == 'ui.PublishPlayerTurnStatus':
                status, player, tag = args[0], args[1], (args[2] or '')[:63]
                if status == 0: calls.append(('Events.AIProcessingStartedForPlayer', [player, tag]))
                elif status == 1: calls.append(('Events.AIProcessingEndedForPlayer', [player, tag]))
                else: retained.append(dict(name=name, args=args, reason='status %s: no bound Lua name (C5P-TURN-06)' % status))
            elif name == 'ui.SetEndTurnBlockingChanged': calls.append(('Events.EndTurnBlockingChanged', args[:2]))
            elif name in ('ui.UpdateEndTurn', 'ui.PublishEndTurnDirty', 'ui.setCanEndTurn'): calls.append(('Events.SerialEventEndTurnDirty', []))
            elif name == 'CL19.InterfaceModeChanged': calls.append(('Events.InterfaceModeChanged', args[:2]))
            elif name == 'CL19.UnitSelectionCleared': calls.append(('Events.UnitSelectionCleared', []))
            elif name == 'engine.GameplayUnitShouldDimFlag':
                unit = args[0] or {}
                calls.append(('Events.UnitShouldDimFlag', [unit.get('player'), unit.get('id'), args[1]]))
            elif name == 'ui.RemoveNotification': calls.append(('Events.NotificationRemoved', args[:2]))
            elif name == 'ui.SetSpecificCityInfoDirty':
                city = args[0] or {}
                calls.append(('Events.SpecificCityInfoDirty', [city.get('player'), city.get('id'), args[1]]))
            elif name == 'ui.setDirty':
                if args[0] == 12: calls.append(('Events.SerialEventScoreDirty', []))
            elif name in ('ui.setCycleSelectionCounter', 'ui.changeCycleSelectionCounter'):
                cycle = True; retained.append(dict(name=name, args=args, reason='exe cycle counter: civ5core_ui_cycle_frame at idle'))
            elif name == 'ui.VisuallyDeselectUnit':
                retained.append(dict(name=name, args=args, reason='UnitSelectionChanged(false) needs the renderer hex; not on the T129 path'))
            else: retained.append(dict(name=name, args=args, reason='no Lua event in the CL19 table'))
        return calls, retained, cycle

    def natives(self, mark):
        """Natives reached since mark: counts by name and every refusal (the harness trace)."""
        value = self.core.execute(f'''local n,names,refused=0,{{}},{{}}
            for i={int(mark)}+1,#CL15Trace do local t=CL15Trace[i];n=n+1;names[t.name]=(names[t.name] or 0)+1
                if not t.ok then refused[#refused+1]=t.name..': '..tostring(t.error) end end
            return {{count=n,names=names,refused=refused}}''', 1)[0]
        value['refused'] = list(value['refused'].values()) if isinstance(value.get('refused'), dict) else (value.get('refused') or [])
        return value

    def drain(self):
        records = []
        while True:
            batch = self.abi('ui_drain_callbacks')
            if not batch: return records
            records += batch

    def deliver(self, label, records, idle=False):
        calls, retained, cycle = self.plan(records)
        cycle_tick = None
        if idle:  # EXE-C5P-FLUSH: the auto unit cycle runs before the dirty flush; its records are drained before the flush
            cycle_tick = self.abi('ui_cycle_frame', self.auto)
            more = self.drain(); records = records + more
            c2, r2, _ = self.plan(more); calls += c2; retained += r2
        flush = self.abi('ui_flush_dirty')
        calls += [('Events.' + e['event'], []) for e in flush.get('events', [])]
        mark = self.core.execute('return #CL15Trace', 1)[0]
        lua = ['local r={}']
        for event, args in calls:
            lua.append(f'do local e={event};local n=e.Count();local ok,err=pcall(e{"," if args else ""}{",".join(lua_value(a) for a in args)});'
                       f'r[#r+1]={{event={json.dumps(event)},listeners=n,ok=ok,err=tostring(err)}} end')
        for name in CONTEXTS:  # one frame: every loaded context's update callback
            lua.append(f'do local u=rawget(CL16Env_{name}.ContextPtr,"__update");if u then local ok,err=xpcall(u,debug.traceback);'
                       f'r[#r+1]={{tick={json.dumps(name)},ok=ok,err=tostring(err)}} end end')
        lua.append('return r')
        row = self.pair('cl18_' + label, lambda: self.core.execute('\n'.join(lua), 1)[0])
        row['natives'] = self.natives(mark)
        stream = [dict(name=r.get('name'), args=fields(r)) for r in records]
        row['cl21_dirty'] = dirty_reconciliation(stream)
        if len(stream) > 400:  # the R129 frame: AI-turn records; keep the active player's and the counts
            row['stream_counts'] = {}
            for x in stream: row['stream_counts'][x['name']] = row['stream_counts'].get(x['name'], 0) + 1
            stream = [x for x in stream if x['name'] not in ('ui.setDirty', 'engine.GameplayUnitShouldDimFlag',
                'engine.GameplayYieldMightHaveChanged', 'ui.SetSpecificCityInfoDirty', 'engine.GameplayUnitWork')]
        row.update(stream=stream, delivered=[e for e, _ in calls], delivered_args=[[e, a] for e, a in calls if a][:200], flush=flush, cycle_tick=cycle_tick,
                   retained=retained, cycle_requested=cycle,
                   listener_errors=self.core.execute('local r=CL16ListenerErrors;CL16ListenerErrors={};return r', 1)[0])
        self.rows.append(row)
        return row, cycle

    def frame(self, label, records=None, idle=True):
        """One native frame per delivery: drained records (until []), the idle cycle frame, the dirty flush, the context
        ticks. At idle, further frames run while the stream is non-empty or the cycle counter is positive (at most 8)."""
        records = self.drain() if records is None else records
        row, cycle = self.deliver(label, records, idle)
        frames = 0
        while idle and frames < 8 and (row['cycle_tick'] or {}).get('counter_after', 0) > 0:
            frames += 1
            row, _ = self.deliver(label + f'_frame{frames}', self.drain(), True)
        return row

    def state(self):
        return self.core.execute('''local u=UI.GetHeadSelectedUnit();local c=CL16Env_UnitPanel.Controls;local a=CL16Env_ActionInfoPanel.Controls
            local fort,buttons=nil,0
            for _,b in ipairs(CL15Controls) do if tostring(b.__name):find('UnitAction.UnitActionButton',1,true) and b.__callbacks[Mouse.eLClick] then
                buttons=buttons+1;if b.__voids[1]==CL18Fortify and not rawget(b,'__disabled') then fort=b end end end
            CL18FortifyButton=fort
            return {head=u and u:GetID() or -1,cycle_left_hidden=rawget(c.CycleLeft,'__hidden'),cycle_left_click=c.CycleLeft.__callbacks[Mouse.eLClick]~=nil,
                action_buttons=buttons,fortify_button=fort~=nil,end_turn_text=rawget(a.EndTurnText,'__text'),
                blocking=Players[0]:GetEndTurnBlockingType(),turn=Game.GetGameTurn(),
                top_turn=rawget(CL16Env_TopPanel.Controls.CurrentTurn,'__text'),camera=#CL18Camera,
                city_screen_up=UI.IsCityScreenUp(),popup_up=UI.IsPopupUp(),can_work=UI.CanSelectionListWork(),can_found=UI.CanSelectionListFound(),head_city=(UI.GetHeadSelectedCity() and UI.GetHeadSelectedCity():GetID() or -1)}''', 1)[0]

    def click(self, label, lua):
        """An original control's registered callback; the mapped Game/Player calls are recorded, then submitted."""
        self.core.execute('CL18Calls={}')
        mark = self.core.execute('return #CL15Trace', 1)[0]
        row = self.pair('cl18_click_' + label, lambda: self.core.execute(
            f'local ok,err=xpcall(function() {lua} end,debug.traceback);return {{ok=ok,err=tostring(err)}}', 1)[0])
        calls = self.core.execute('return CL18Calls', 1)[0] or []
        row['mapped_calls'] = calls; row['natives'] = self.natives(mark)
        self.rows.append(row)
        return row, calls


def install(core):
    """The client's command mapping for the original controls' gameplay calls (recorded, submitted by the probe)."""
    core.execute('''CL18Calls={}
        CL18Fortify=nil;for id,a in pairs(GameInfoActions) do if a.Type=='MISSION_FORTIFY' then CL18Fortify=id end end
        Game.HandleAction=function(id) local u=UI.GetHeadSelectedUnit();CL18Calls[#CL18Calls+1]={api='Game.HandleAction',id=id,
            can=Game.CanHandleAction(id,nil,false),unit=u and u:GetID() or -1} end
        Game.CycleUnits=function(clear,forward,workers) CL18Calls[#CL18Calls+1]={api='Game.CycleUnits',clear=clear,forward=forward,workers=workers} end
        Game.DoControl=function(id) CL18Calls[#CL18Calls+1]={api='Game.DoControl',id=id,endturn=GameInfoTypes.CONTROL_ENDTURN,can=Game.CanDoControl(id)} end
        LuaTypes.Player.EndTurnsForReadyUnits=function(p,linked)
            local candidate=false
            for u in p:Units() do candidate=candidate or (u:IsReadyToMove() and (not linked or (u.IsLinked and u:IsLinked()))) end
            CL18Calls[#CL18Calls+1]={api='Player.EndTurnsForReadyUnits',linked=linked==true,candidate=candidate} end
        UIManager.GetShift=function() return false end -- unmodified click (the client's key snapshot)''')
    return core.execute('return CL18Fortify', 1)[0]


def r129_frame(core, out, tail, abi, pair, auto_unit_cycle, records):
    """The returned T129 choice: the callbacks published up to the boundary (the AI turns and the T129 activation:
    ActivePlayerTurnStart, EndTurnBlockingChanged, the dirties), delivered per the contract after the CL16 leave
    (CL8.LeavingLeaderViewMode is delivered by its own CL16 step). No cycle frame: the counter runs at idle."""
    cl18 = tail.setdefault('cl18', {})
    r = Resume(core, out, tail, abi, pair, None, auto_unit_cycle)
    r.mode = abi('ui_read').get('interface_mode'); cl18['r129_interface_mode'] = r.mode
    row, cycle = r.deliver('r129', [x for x in records if x.get('name') != 'CL8.LeavingLeaderViewMode'], idle=False)
    cl18['r129_cycle_requested'] = cycle
    cl18['r129_state'] = r.state(); print('CL18 R129 frame', cl18['r129_state'], row['natives']['refused'][:20], flush=True)
    return r.mode


def run(core, out, tail, abi, pair, auto_unit_cycle):
    cl18 = tail.setdefault('cl18', {})
    def submit(kind, unit=None, x=None, y=None):
        legal = core.json('legal_commands')['commands']
        row = next(r for r in legal if r['type'] == kind and (unit is None or r['unit'] == unit)
                   and (x is None or r['x'] == x) and (y is None or r['y'] == y))
        reply = core.json('submit', row['request'].encode())
        cl18.setdefault('commands', []).append(dict(request=row['request'], status=reply['status']))
        assert reply['status'] == 'ok', reply
        return row['request']
    fortify = install(core); cl18['fortify_action'] = fortify
    r = Resume(core, out, tail, abi, pair, submit, auto_unit_cycle)
    r.mode = abi('ui_read').get('interface_mode')
    cl18['initial_interface_mode'] = r.mode
    resume_records = tail.pop('cl18_resume_records') + r.drain()
    # 1. The resume batch (the callbacks published by the Library answer's tail and end_turn_interactive).
    resume = r.frame('resume', resume_records)
    cl18['resume_names'] = [s['name'] for s in resume['stream']]
    cl18['after_resume'] = r.state(); print('CL18 after resume', cl18['after_resume'], flush=True)
    # The candidates each original selection rule would pick (reads only): Player:Units() order (ActionInfoPanel
    # standby, CvPlayer::GetFirstReadyUnit) and the distance from (0,0) CvMap::findUnit minimises (AutoUnitCycle on).
    cl18['unit_order'] = core.execute('''local r={};local first=Players[0]:GetFirstReadyUnit()
        for u in Players[0]:Units() do r[#r+1]={id=u:GetID(),x=u:GetX(),y=u:GetY(),ready=u:IsReadyToMove(),automated=u:IsAutomated(),
            delayed=u:IsDelayedDeath(),distance=Map.PlotDistance(0,0,u:GetX(),u:GetY())} end
        return {units=r,first_ready=first and first:GetID() or -1}''', 1)[0]
    print('CL18 unit order', cl18['unit_order'], flush=True)
    cl18['units'] = []
    def run_controls(units):
        for step in range(units):
            state = r.state()
            if state['head'] != -1 and state['fortify_button'] and state['head'] not in [u['command_unit'] for u in cl18['units']]:
                control = 'already head-selected'  # e.g. the CityView exit listener's re-selection (CL17 Q7)
            elif state['head'] == -1:
                # ActionInfoPanel End Turn button: UNIT NEEDS ORDERS -> Actions.SelectUnit(player:GetFirstReadyUnit(), true).
                row, calls = r.click(f'endturn_select{step}', 'CL16Env_ActionInfoPanel.Controls.EndTurnButton.__callbacks[Mouse.eLClick]()')
                control = 'ActionInfoPanel EndTurnButton'
            else:
                row, calls = r.click(f'cycleleft{step}', 'CL16Env_UnitPanel.Controls.CycleLeft.__callbacks[Mouse.eLClick]()')
                control = 'UnitPanel CycleLeft'
                for call in calls:
                    if call['api'] == 'Game.CycleUnits':
                        row['command'] = submit('unit_cycle', x=int(call['forward']), y=int(call['workers']))
            if control != 'already head-selected':
                for call in calls:
                    if call['api'] == 'Player.EndTurnsForReadyUnits' and call['candidate']: row['command'] = submit('end_ready_units', x=int(call['linked']))
                r.frame(f'select{step}')
            selected = r.state()
            assert selected['head'] != -1 and selected['fortify_button'], (control, row['value'], selected)
            row, calls = r.click(f'fortify{step}', 'local b=assert(CL18FortifyButton);b.__callbacks[Mouse.eLClick](b.__voids[1],b.__voids[2],b)')
            action = next(c for c in calls if c['api'] == 'Game.HandleAction')
            assert action['can'] and action['unit'] == selected['head'], action
            command = submit('fortify', unit=action['unit'])
            core.execute('UI.SetInterfaceMode(InterfaceModeTypes.INTERFACEMODE_SELECTION)')  # m3_actions.cpp after HandleAction
            r.frame(f'fortified{step}')
            cl18['units'].append(dict(control=control, selected=selected, command=command, command_unit=action['unit'], after=r.state()))
            print('CL18 unit', cl18['units'][-1], flush=True)
    run_controls(3)
    cl18['before_end_turn'] = r.state()
    row, calls = r.click('endturn', 'CL16Env_ActionInfoPanel.Controls.EndTurnButton.__callbacks[Mouse.eLClick]()')
    for call in calls:
        if call['api'] == 'Player.EndTurnsForReadyUnits' and call['candidate']: row['command'] = submit('end_ready_units', x=int(call['linked']))
    control = next((c for c in calls if c['api'] == 'Game.DoControl'), None)
    cl18['end_turn_control'] = control
    assert control and control['id'] == control['endturn'] and control['can'], calls
    if getattr(core, 'cl20_route_turn_end', None): core.cl20_route_turn_end()
    final = core.json('end_turn_interactive', 90000)
    cl18['end_turn'] = dict(turn=final.get('turn'), status=final.get('status'), kind=final.get('decision_kind'), blocking=final.get('blocking_type'))
    cl18['h130'] = final.get('turn') == 130
    core.cl20_last_reply = final
    return cl18
