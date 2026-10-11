"""Real CL4 caller Lua, native getters, organic HUD callbacks and standalone comparison."""
import argparse
from collections import Counter
import ctypes as c
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host import memory_gate
from host.cl2_probe.run_host import info
from host.cl3_probe import run as cl3
from stand.save_registry import registry

WORK = ROOT/'host/work/cl4'
require, write, read, encoded = cl3.require, cl3.write, cl3.read, cl3.encoded


class Input(c.Structure):
    _fields_ = [('size', c.c_uint32)] + [(name, c.c_int32) for name in
        ('mode', 'value', 'focused', 'widget', 'popup', 'city', 'alt', 'shift', 'ctrl')]


class BridgeCore(cl3.Core):
    def __init__(self, bundle, out):
        super().__init__(bundle, out)
        for name in ('ui_read', 'ui_notifications', 'ui_drain_callbacks', 'ui_request_minimap'):
            cl3.signature(self.dll, 'civ5core_'+name, c.c_char_p, [c.c_uint64])
        for name in ('lua_install_ui', 'lua_push_scratch_deal', 'lua_push_head_unit',
                     'lua_push_head_city', 'lua_push_selection_plot', 'lua_init_framework'):
            cl3.signature(self.dll, 'civ5core_'+name, c.c_int, [c.c_uint64, c.c_void_p])
        for name in ('unit', 'city', 'plot'):
            cl3.signature(self.dll, 'civ5core_ui_select_'+name, c.c_int, [c.c_uint64, c.c_int, c.c_int])
        for name in ('ui_rebroadcast_notifications', 'ui_update_notifications'):
            cl3.signature(self.dll, 'civ5core_'+name, c.c_int, [c.c_uint64])
        cl3.signature(self.dll, 'civ5core_ui_set_input', c.c_int, [c.c_uint64, c.POINTER(Input)])
        cl3.signature(self.dll, 'civ5core_notification_can_dismiss', c.c_int, [c.c_uint64, c.c_int])
        cl3.signature(self.dll, 'civ5core_lua_push_notification', c.c_int, [c.c_uint64, c.c_void_p, c.c_int])
        for name, result, args in [('luaL_loadstring', c.c_int, [c.c_void_p, c.c_char_p]),
                                  ('lua_toboolean', c.c_int, [c.c_void_p, c.c_int])]:
            cl3.signature(self.lua, name, result, args)

    def value(self, index):
        lua, state = self.lua, self.state
        if index < 0:
            index += lua.lua_gettop(state)+1
        kind = lua.lua_type(state, index)
        if kind == 0:
            return None
        if kind == 1:
            return bool(lua.lua_toboolean(state, index))
        if kind == 3:
            return lua.lua_tonumber(state, index)
        if kind == 4:
            return self.text(index)
        require(kind == 5, 'probe result must contain only copied Lua scalar/table data')
        result = {}
        lua.lua_pushnil(state)
        while lua.lua_next(state, index):
            key = self.value(-2)
            require(isinstance(key, (str, float)), 'unsupported probe result key')
            result[key] = self.value(-1)
            lua.lua_settop(state, -2)
        if result and set(result) == set(range(1, len(result)+1)):
            return [result[i] for i in range(1, len(result)+1)]
        return result

    def execute(self, source, results=0):
        top = self.lua.lua_gettop(self.state)
        try:
            code = self.lua.luaL_loadstring(self.state, source.encode('utf-8'))
            if not code:
                code = self.lua.lua_pcall(self.state, 0, results, 0)
            require(not code, 'client Lua: '+self.text(-1) if code else '')
            return [self.value(top+i+1) for i in range(results)]
        finally:
            self.lua.lua_settop(self.state, top)

    def script(self, name, results=0):
        return self.execute((ROOT/'host/cl4_probe'/name).read_text(encoding='utf-8'), results)


def compare_notification_getters(cache, native):
    native = native or []
    require(len({row['id'] for row in cache}) == len(cache) and len({row['id'] for row in native}) == len(native),
            'duplicate native notification lookup ID')
    require({row['id'] for row in cache} == {row['id'] for row in native}, 'native notification IDs differ from callback cache')
    by_id = {row['id']: row for row in native}
    for row in cache:
        require(all(row[key] == by_id[row['id']][key] for key in ('id', 'text', 'summary')),
                'native notification getter text/summary differs')
    return dict(status='PASS', count=len(cache), fields=['id', 'text', 'summary'])


def standalone_reference(bundle, out, save, mods, expected):
    directory = out/'reference'
    cl3.copy_databases(directory)
    command = [bundle/'cl4_reference.exe', '--mode', 'load', '--out', directory, '--game', bundle,
        '--dll', bundle/'CvGameCore_Expansion2.dll', '--db', directory/'gameplay.db',
        '--text', directory/'localization.db', '--save', save, '--turns', '0', '--command', 'none',
        '--diagnostics', 'full', '--observe-players', '0', '--observation-version', '2', '--mods', mods]
    memory_gate.wait('cl4-standalone-native-reference-load', out/'memory-gates.jsonl')
    started = time.perf_counter()
    with (directory/'process.log').open('wb') as log:
        child = subprocess.Popen(list(map(str, command)), cwd=directory, env=dict(os.environ, **cl3.ENVIRONMENT),
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        code = child.wait()
    result = read(directory/'result.json')
    require(code == 0 and result['status'] == 'pass', 'standalone native reference failed')
    native = read(directory/'cl4-native.json')
    require(native == expected, 'standalone DLL getters differ from client object values')
    comparison = cl3.compare_boundaries(out/'core', directory, 'initial')
    return dict(status='PASS', exit=code, seconds=time.perf_counter()-started, native=native,
                comparison=comparison, command=list(map(str, command)), artifact=info(directory/'cl4-native.json'))


def exercise(bundle, out, report):
    core = BridgeCore(bundle, out)
    mods, save = out/'mods.json', WORK/cl3.SAVE
    write(mods, registry(save))
    result = report['core'] = dict(status='RUNNING', commands=[], pending_dialogs=[], refusals=[],
        caller_thread=threading.get_native_id(), callback_threads=[], callback_errors=[])
    streams = {name: dict(total=0, first_sequence=1, last_sequence=0, by_kind=Counter(), by_name=Counter(), order='PASS')
               for name in ('drain_events', 'ui_drain_callbacks')}
    ui_records, engine_records = [], []

    def drain():
        for name, summary in streams.items():
            while True:
                rows = core.json(name)
                if not rows:
                    break
                require(len(rows) <= 4096, 'event batch bound exceeded')
                cl3.count_events(summary, rows)
                with (out/(name+'.jsonl')).open('a', encoding='utf-8') as stream:
                    for row in rows:
                        stream.write(json.dumps(row, ensure_ascii=False)+'\n')
                if name == 'ui_drain_callbacks':
                    ui_records.extend(rows)
                else:
                    engine_records.extend(row for row in rows if row['kind'] in ('ui', 'engine'))

    def refused(ok, label):
        error = (core.dll.civ5core_last_error() or b'').decode('utf-8', 'replace')
        require(not ok and error, 'expected explicit refusal: '+label)
        result['refusals'].append(dict(label=label, error=error))

    @cl3.PROGRESS
    def progress(user, payload):
        try:
            event = json.loads(payload)
            thread = threading.get_native_id()
            if thread not in result['callback_threads']:
                result['callback_threads'].append(thread)
            drain()
            if event['status'] == 'pending':
                observation, legal = core.json('observe'), core.json('legal_commands')
                choice = cl3.diplomacy_answer(legal, observation)
                index = len(result['pending_dialogs'])
                pending = dict(index=index, reply={k: v for k, v in event.items() if k != 'legal'},
                    request=choice['request'], boundary=cl3.preserve_pending(out/'core', f'step_{event["id"]}', out/'pending'/str(index), observation))
                result['pending_dialogs'].append(pending)
                pending['answer'] = core.json('submit', encoded(choice['request']))
                require(pending['answer']['status'] == 'ok', 'explicit pending diplomacy answer failed')
        except Exception as error:
            result['callback_errors'].append(str(error))

    try:
        result['selection_load'] = core.open(out/'selection-core', save, mods)
        initial = core.json('observe')
        before = core.last_json
        require(initial['turn'] == 128, 'exact owner T128 required')
        result['hud_before'] = cl3.hud_check(core.hud(), *cl3.boundary(out/'selection-core', 'initial', initial))
        foreign = core.lua.luaL_newstate()
        require(foreign, 'cannot create independent Lua state')
        try:
            refused(core.dll.civ5core_lua_push_scratch_deal(core.handle, foreign), 'independent Lua state')
            require(core.lua.lua_gettop(foreign) == 0, 'foreign-state refusal changed Lua stack')
        finally:
            core.lua.lua_close(foreign)
        refused(core.dll.civ5core_lua_push_scratch_deal(core.handle, None), 'null Lua state')
        refused(core.dll.civ5core_close(core.handle), 'close with caller Lua alive')
        wrong = []
        def wrong_thread():
            wrong.append(core.dll.civ5core_ui_read(core.handle))
        thread = threading.Thread(target=wrong_thread)
        thread.start(); thread.join()
        refused(wrong[0], 'wrong thread UI query')
        core.execute('UI={CL4Keep=17}; CL4RootUI=UI')
        core.checked(core.dll.civ5core_lua_install_ui(core.handle, core.state))
        core.execute('assert(UI==CL4RootUI and UI.CL4Keep==17); CL4HeldDeal=UI.GetScratchDeal()')
        deal = core.script('objects.lua', 1)[0]
        state = core.json('ui_read')
        require({key: deal[key] for key in state['scratch_deal']} == state['scratch_deal'] and deal['items'] == 0,
                'Lua Deal differs from native interface getters')
        result['loaded_state'] = state
        result['scratch'] = dict(status='PASS', lua=deal, native=state['scratch_deal'])
        core.script('selection.lua')
        unit = core.execute('local u=UI.GetHeadSelectedUnit(); return {id=u:GetID(),player=u:GetOwner(),x=u:GetX(),y=u:GetY()}', 1)[0]
        selected = core.json('ui_read')
        require(selected['unit'] == dict(player=unit['player'], id=unit['id']) and selected['plot'] == dict(x=unit['x'], y=unit['y']), 'unit/plot getter mismatch')
        predicates = core.script('actions.lua', 1)[0]
        require(predicates['visible'] > 0, 'no native action predicates executed')
        core.checked(core.dll.civ5core_ui_select_city(core.handle, 0, 1174))
        city = core.execute('local x=UI.GetHeadSelectedCity(); assert(x==Players[0]:GetCityByID(1174)); assert(UI.GetHeadSelectedUnit()==nil); return {id=x:GetID(),player=x:GetOwner(),x=x:GetX(),y=x:GetY(),population=x:GetPopulation()}', 1)[0]
        selected = core.json('ui_read')
        require(selected['city'] == dict(player=city['player'], id=city['id']) and selected['plot'] == dict(x=city['x'], y=city['y']), 'city/plot getter mismatch')
        refused(core.dll.civ5core_ui_select_unit(core.handle, 0, 2147483647), 'missing unit')
        refused(core.dll.civ5core_ui_select_city(core.handle, 1, 1174), 'foreign city')
        refused(core.dll.civ5core_ui_select_city(core.handle, 0, 2147483647), 'missing city')
        refused(core.dll.civ5core_ui_select_plot(core.handle, 166, 118), 'out of bounds plot')
        require(core.json('ui_read') == selected, 'selection refusal mutated state')
        core.checked(core.dll.civ5core_ui_select_plot(core.handle, 68, 32))
        core.execute('assert(UI.GetSelectionPlot()==Map.GetPlot(68,32))')
        data = Input(c.sizeof(Input), state['interface_mode'], 9, 1, 1, 1, 1, 1, 1, 1)
        core.checked(core.dll.civ5core_ui_set_input(core.handle, c.byref(data)))
        core.execute('assert(not Game.CanDoControl(ControlTypes.CONTROL_SELECTCAPITAL)); assert(UI.IsCityScreenUp() and UI.GetInterfaceModeValue()==9)')
        focus = core.json('ui_read')
        require(all(focus[k] for k in ('focused','focused_widget','popup_up','city_screen_up','alt','shift','ctrl')), 'input getter mismatch')
        data.ctrl = 2
        refused(core.dll.civ5core_ui_set_input(core.handle, c.byref(data)), 'invalid input boolean')
        require(core.json('ui_read') == focus, 'input refusal mutated state')
        data = Input(c.sizeof(Input), state['interface_mode'], 0, 0, 0, 0, 0, 0, 0, 0)
        core.checked(core.dll.civ5core_ui_set_input(core.handle, c.byref(data)))
        for name in ('unit','city','plot'):
            core.checked(getattr(core.dll, 'civ5core_ui_select_'+name)(core.handle, -1, -1))
        core.execute('assert(Game.CanDoControl(ControlTypes.CONTROL_SELECTCAPITAL)); assert(UI.GetHeadSelectedUnit()==nil and UI.GetHeadSelectedCity()==nil and UI.GetSelectionPlot()==nil); assert(UI.GetSelectedUnitID()==-1)')
        core.json('observe')
        require(core.last_json == before, 'pure selection/input changed player observation')
        result['selection'] = dict(status='PASS', unit=unit, city=city, input=focus, action_predicates=predicates, observation_byte_equal=True)
        drain()
        require(any(r['name']=='ui.ToggleStrategicView' for r in ui_records), 'native strategic-view request not captured')
        result['selection']['streams'] = {name: dict(summary) for name, summary in streams.items()}
        core.close()
        for name in streams:
            (out/(name+'.jsonl')).rename(out/('selection-'+name+'.jsonl'))
        streams = {name: dict(total=0, first_sequence=1, last_sequence=0, by_kind=Counter(), by_name=Counter(), order='PASS')
                   for name in ('drain_events', 'ui_drain_callbacks')}
        ui_records.clear(); engine_records.clear()
        # Replay gameplay from a fresh load; standalone receives no client-only selection inputs.
        result['load'] = core.open(out/'core', save, mods)
        core.json('observe')
        require(core.last_json == before, 'fresh gameplay load differs from selection test input')
        core.execute('UI={}; CL4HeldDeal=nil')
        core.checked(core.dll.civ5core_lua_install_ui(core.handle, core.state))
        core.execute('CL4HeldDeal=UI.GetScratchDeal()')
        require(core.json('ui_read') == state and core.script('objects.lua', 1)[0] == deal,
                'fresh gameplay bridge differs from measured native objects')
        refused(core.dll.civ5core_lua_init_framework(core.handle, core.state), 'missing framework prerequisites')
        inventory = read(WORK/'ui-inventory.json')
        includes = ','.join(json.dumps(Path(r['copy']).as_posix()) for r in inventory['vpui_sources'])
        contexts = ','.join('['+json.dumps(name)+']='+json.dumps(Path(paths[0]).as_posix()) for name, paths in inventory['context_paths'].items())
        require(not inventory['loader_candidates'], 'probe expects the recorded missing owner VPUI_loader; inspect changed inputs')
        core.execute('Threads={}; IncludeFileList={'+includes+'}; CL4_CONTEXT_PATHS={'+contexts+'}; Events={}; LuaEvents={}')
        core.checked(core.dll.civ5core_lua_init_framework(core.handle, core.state))
        core.execute('CL4ThreadsMetatable=getmetatable(Threads)')
        core.checked(core.dll.civ5core_lua_init_framework(core.handle, core.state))
        core.execute('assert(CL4ThreadsMetatable==getmetatable(Threads))')
        result['framework'] = dict(status='PASS', native_request=core.script('framework.lua', 1)[0], full_vpui='NOT RUN: loader absent from supplied inventory')
        drain()
        ui_count = len(ui_records)
        core.execute("assert(select('#',UI.RebroadcastNotifications())==0)")
        drain()
        require(len(ui_records) == ui_count, 'rebroadcast emitted callbacks before update')
        core.checked(core.dll.civ5core_ui_update_notifications(core.handle))
        empty = core.json('ui_notifications')
        require(empty['items'] == [], 'recorded T128 should have no active notifications')
        native = core.script('notifications.lua', 1)[0]
        result['notifications_t128'] = dict(cache=empty, comparison=compare_notification_getters(empty['items'], native))
        legal = core.json('legal_commands')
        command = next(row for row in legal['commands'] if row['type'] == 'end_turn')
        reply = core.json('end_turn', 90000, progress, None)
        result['commands'].append(dict(kind='end_turn', request=command['request'], reply=reply, pending=list(range(len(result['pending_dialogs'])))))
        require(not result['callback_errors'] and reply['status']=='ok' and reply['turn']==129, 'T128 resume failed')
        require(result['callback_threads'] == [result['caller_thread']], 'native callbacks left owner thread')
        core.execute('assert(UI.GetScratchDeal()==CL4HeldDeal); assert(CL4HeldDeal:GetNumItems()==0)')
        result['scratch']['identity_after_real_trade_close'] = True
        result['scratch']['after_turn'] = core.script('objects.lua', 1)[0]
        result['scratch']['native_after_turn'] = core.json('ui_read')['scratch_deal']
        require({k: result['scratch']['after_turn'][k] for k in state['scratch_deal']} == result['scratch']['native_after_turn'], 'scratch getters differ after trade close')
        core.checked(core.dll.civ5core_ui_rebroadcast_notifications(core.handle))
        core.checked(core.dll.civ5core_ui_update_notifications(core.handle))
        cache = core.json('ui_notifications')
        require(cache['items'], 'empty native producer coverage is not PASS')
        native = core.script('notifications.lua', 1)[0]
        comparison = compare_notification_getters(cache['items'], native)
        permissions, payloads = {}, []
        for row in cache['items']:
            top = core.lua.lua_gettop(core.state)
            require(core.dll.civ5core_lua_push_notification(core.handle, core.state, row['id']) == 7, 'notification push did not produce seven values')
            values = [core.value(top+i+1) for i in range(7)]
            core.lua.lua_settop(core.state, top)
            require(values == [row[k] for k in ('id','type','text','summary','data','extra','player')], 'notification Lua payload differs')
            payloads.append(values)
            permission = core.dll.civ5core_notification_can_dismiss(core.handle, row['id'])
            require(permission in (0, 1), 'native dismissal permission failed')
            permissions[row['id']] = bool(permission)
        require(set(permissions.values()) == {False, True}, 'both native mandatory refusal and dismissible permission must be observed')
        top = core.lua.lua_gettop(core.state)
        refused(core.dll.civ5core_lua_push_notification(core.handle, core.state, 2147483647), 'absent notification payload')
        require(core.lua.lua_gettop(core.state)==top, 'absent notification changed Lua stack')
        core.execute('assert(not pcall(UI.ActivateNotification,1)); assert(not pcall(UI.RemoveNotification,1))')
        core.checked(core.dll.civ5core_ui_rebroadcast_notifications(core.handle))
        core.checked(core.dll.civ5core_ui_update_notifications(core.handle))
        require(core.json('ui_notifications')['items']==cache['items'], 'repeated real Adds duplicated/changed cache')
        legal = core.json('legal_commands')
        production = next(row for row in legal['commands'] if row['type']=='production' and row['unit']==1174 and row['symbol']=='BUILDING_FORGE')
        reply = core.json('submit', encoded(production['request']))
        result['commands'].append(dict(kind='production', request=production['request'], reply=reply))
        require(reply['status']=='ok', 'offered production command refused')
        core.checked(core.dll.civ5core_ui_update_notifications(core.handle))
        after = core.json('ui_notifications')
        after_comparison = compare_notification_getters(after['items'], core.script('notifications.lua', 1)[0])
        removed = sorted({row['id'] for row in cache['items']} - {row['id'] for row in after['items']})
        require(removed, 'native Remove callback not exercised')
        core.execute("assert(select('#',UI:RequestMinimapBroadcast())==0)")
        mini = core.json('ui_request_minimap')
        require(mini['status']=='pending_renderer' and mini['map_width_cells']==166 and mini['map_height_cells']==118
                and all(mini[k] is None for k in ('texture_handle','texture_width','texture_height','padding_x')), 'minimap fabricated a renderer resource')
        drain()
        for lookup in removed:
            require(any(r['name']=='ui.RemoveNotification' and any(p['value']==lookup for p in r['payload']) for r in ui_records), 'removed ID lacks native callback')
        require([{k:v for k,v in r.items() if k!='seq'} for r in ui_records] ==
                [{k:v for k,v in r.items() if k!='seq'} for r in engine_records], 'independent HUD/core callback streams differ')
        require(any(r['name']=='engine.AutoSave' for r in ui_records), 'actual autosave request not captured')
        result['notifications_t129'] = dict(status='PASS', before=cache, after=after, getter_comparison=comparison,
            after_getter_comparison=after_comparison, lua_payloads=payloads, native_can_dismiss=permissions, removed=removed)
        result['minimap'] = mini
        result['streams'] = {name: dict(summary, artifact=info(out/(name+'.jsonl'))) for name, summary in streams.items()}
        expected = dict(scratch_deal=state['scratch_deal'], unit=unit, city=city, map_width_cells=166, map_height_cells=118)
        stale = core.handle
        core.close()
        refused(core.dll.civ5core_ui_read(stale), 'closed handle')
        result['status'] = 'PASS'
        report['reference'] = standalone_reference(bundle, out, save, mods, expected)
        report['host_replay'] = cl3.replay(bundle/'civ5host64.exe', out, save, mods, result)
    finally:
        core.close()
        write(out/'run.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=ROOT/'host/out/x64-43')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--worker', action='store_true')
    args = parser.parse_args()
    # Keep the worktree path through the explicitly provisioned D: run junction.
    out, bundle = Path(os.path.abspath(args.out)), args.bundle.resolve()
    require(WORK in out.parents and not out.exists(), 'output must be fresh under host/work/cl4')
    require(ROOT in bundle.parents or (ROOT/'host/out').resolve() in bundle.parents,
            'bundle must belong to this worktree')
    for name in ('civ5core64.dll','CvGameCore_Expansion2.dll','civ5host64.exe','cl4_reference.exe'):
        require(cl3.is_x64(bundle/name), 'x64 binary required: '+name)
    inputs = [info(WORK/name) for name in (cl3.SAVE,'modded.db','localization.db','ui-inventory.json')]
    require(inputs[0]['sha256']==cl3.SAVE_SHA, 'owner save hash differs')
    inventory = read(WORK/'ui-inventory.json')
    source_rows = inventory['vpui_sources'] + inventory['probe_sources']
    inputs += [info(row[key]) for row in source_rows for key in ('source','copy')]
    inputs += [info(path) for directory in ('host/cl4_probe','host/core')
               for path in sorted((ROOT/directory).iterdir()) if path.suffix in ('.py','.lua','.cpp','.h')]
    inputs += [info(ROOT/name) for name in ('host/host.cpp','host/build_x64.py','host/memory_gate.py','host/disk_gate.py')]
    if not args.worker:
        child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *sys.argv[1:], '--worker'], cwd=ROOT)
        code = child.wait()
        if out.exists():
            record = dict(exit=code, pid=child.pid, inputs_unchanged=inputs==[info(row['path']) for row in inputs])
            write(out/'completion.json', record)
            report = read(out/'run.json')
            if code or report['status'] != 'PASS' or not record['inputs_unchanged']:
                code = code or 1
                report.update(status='FAIL', process_completion=record)
                report.setdefault('error', 'native worker did not complete successfully')
                write(out/'run.json', report)
        return code
    out.mkdir(parents=True)
    os.environ.update(cl3.ENVIRONMENT)
    # Reuse CL3's unchanged copy/replay functions with this probe's private inputs.
    cl3.WORK = WORK
    report = dict(status='RUNNING', inputs_before=inputs, binaries=[info(p) for p in
        [bundle/'civ5host64.exe', bundle/'cl4_reference.exe', *sorted(bundle.glob('*.dll'))]],
        environment=cl3.ENVIRONMENT, tolerance=0)
    write(out/'run.json', report)
    started = time.perf_counter()
    try:
        exercise(bundle, out, report)
        unsupported = []
        for path in out.rglob('calls.jsonl'):
            with path.open(encoding='utf-8') as stream:
                unsupported += [dict(path=str(path), event=json.loads(line)) for line in stream if '"event":"unsupported"' in line]
        require(not unsupported, 'native unsupported journal entries: '+str(unsupported[:2]))
        report.update(status='PASS', unsupported=unsupported)
    except Exception as error:
        report.update(status='FAIL', error=f'{type(error).__name__}: {error}')
        print(report['error'], flush=True)
    finally:
        report.update(seconds=time.perf_counter()-started, inputs_after=[info(row['path']) for row in inputs])
        if report['inputs_before'] != report['inputs_after']:
            report.update(status='FAIL', preservation_error='input bytes changed')
        write(out/'run.json', report)
    print(report['status'], round(report['seconds'], 3), flush=True)
    return 0 if report['status']=='PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
