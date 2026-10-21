"""CL3 caller-owned Lua, legal human turn, save/reload and direct host replay.

All native execution is x64, private, admission-gated, and never killed on timeout.
"""
import argparse
from collections import Counter
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'stand')]
from host import memory_gate
from host.cl2_probe.run_host import info
from host.client_memmap import PMC, sample as memory_sample
from stand import pins, snapdiff, run as stand
from stand.bench.run_episode import is_x64
from stand.cl2_compare import extract
from stand.save_registry import registry

WORK = ROOT / 'host/work/cl3'
SAVE = 'AutoSave_Post_0128 BC-0800.Civ5Save'
SAVE_SHA = '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'
ENVIRONMENT = dict(CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')
REFUSAL_PATHS = ('version', 'turn', 'game_state', 'active_player', 'players', 'map', 'diagnostics')
PROGRESS = c.CFUNCTYPE(None, c.c_void_p, c.c_char_p)


def write(path, value):
    data = (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    if len(data) >= 1024 * 1024:
        memory_gate.disk_wait('evidence-' + path.name, path.parent / 'disk-gates.jsonl')
    path.write_bytes(data)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compare_paths(left, right, paths=pins.PATHS):
    """Missing evidence is failure even if both inputs omit the same field."""
    result = {}
    for path in paths:
        a, b = snapdiff.get_path(left, path), snapdiff.get_path(right, path)
        require(a is not snapdiff.MISSING and a is not None and b is not snapdiff.MISSING and b is not None,
                'missing semantic path: ' + path)
        require(a == b, 'state differs: ' + path)
        result[path] = hashlib.sha256(json.dumps(a, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return result


def boundary(directory, suffix, observation=None):
    snapshot = read(directory / f'snap_{suffix}.json')
    player = snapshot['active_player']
    obs_path = directory / f'obs_{suffix}_p{player}.json'
    obs = read(obs_path)
    if observation is not None:
        require(observation == obs, 'API observation differs from snapshot sidecar')
    audit = stand.validate_observation_audit(read(directory / f'observation_audit_{suffix}.json'), snapshot, [player])
    with stand.closing(stand.sqlite3.connect((directory / 'gameplay.db').as_uri() + '?mode=ro', uri=True)) as db:
        promotions = dict(db.execute('SELECT ID, Type FROM UnitPromotions'))
    stand.validate_observation(obs, snapshot, audit, player, promotions)
    stand.validate_combat(snapshot)
    return snapshot, obs


def compare_boundaries(left, right, a, b=None):
    b = a if b is None else b
    sx, ox = boundary(left, a)
    sy, oy = boundary(right, b)
    paths = compare_paths(sx, sy)
    require(ox == oy, f'observation differs: {a}/{b}')
    x = left / f'obs_{a}_p{sx["active_player"]}.json'
    y = right / f'obs_{b}_p{sy["active_player"]}.json'
    return dict(left=a, right=b, status='PASS', tolerance=0, paths=paths,
                observation_bytes_equal=x.read_bytes() == y.read_bytes(),
                observation_left=info(x), observation_right=info(y))


def choose(legal, obs, production_done, moved, resume_post_save=False):
    """Use only offered requests; preserve the selected request verbatim for replay."""
    commands = legal['commands']
    require(legal['turn'] == obs['turn'] and legal['player'] == obs['viewer']['player'], 'stale legal-command list')
    if resume_post_save:
        return next((x for x in commands if x['type'] == 'end_turn'), None)
    mandatory = obs['mandatory']
    if mandatory['research']:
        return next((x for x in commands if x['type'] == 'research'), None)
    production = sorted((x for x in commands if x['type'] in ('production', 'train', 'project', 'process')
                         and (not mandatory['production'] or x['unit'] in mandatory['production'])),
                        key=lambda x: (x['symbol'] != 'BUILDING_MONUMENT', x['unit'], x['symbol']))
    if mandatory['production']:
        return production[0] if production else None
    if mandatory['policy']:
        return next((x for x in commands if x['type'] in ('policy_branch', 'policy')), None)
    if mandatory['blocking_type'] in (9, 26):
        kind = 'promotion' if mandatory['blocking_type'] == 9 else 'event_choice'
        return next((x for x in commands if x['type'] == kind), None)
    if not moved:
        move = next((x for x in commands if x['type'] == 'move'), None)
        if move:
            return move
    if not production_done and production:
        return production[0]
    for unit in legal['units']:
        kind = 'continue_mission' if unit['can_continue_mission'] else 'skip'
        if unit['can_continue_mission'] or unit['needs_order']:
            action = next((x for x in commands if x['type'] == kind and x['unit'] == unit['id']), None)
            if action:
                return action
            return None
    return next((x for x in commands if x['type'] == 'end_turn'), None)


def illegal_target_request(legal):
    action = next((row for row in legal['commands'] if row['type'] in ('production', 'train')), None)
    require(action is not None, 'illegal-target control requires an offered city production command')
    fields = action['request'].split()
    fields[7] = str(action['x'] + 1)
    return ' '.join(fields)


def diplomacy_answer(legal, observation):
    require(legal['phase'] == 'diplomacy' and len(observation['choices'].get('diplomacy', [])) == 1,
            'pending callback has no observed native dialog')
    dialog = observation['choices']['diplomacy'][0]
    choices = [row for row in legal['commands'] if row['type'] == 'diplomacy_choice']
    edits = {'deal_remove', 'deal_gold', 'deal_gpt', 'deal_embassy', 'deal_open_borders'} if dialog['state'] == 4 else set()
    require(all(row['x'] == dialog['from'] and row['type'] in edits | {'diplomacy_choice'} for row in legal['commands']),
            'legal diplomacy editor differs from observed dialog')
    require(choices and all(row['x'] == dialog['from']
            and row['y'] in [option['id'] for option in dialog['options']] for row in choices),
            'legal diplomacy choices differ from observed buttons')
    decline = 2 if dialog['state'] == 28 else 1 if dialog['state'] in (13, 30) else 0
    return next(row for row in choices if row['y'] == decline)


def preserve_pending(directory, suffix, target, observation):
    snapshot, observed = boundary(directory, suffix, observation)
    target.mkdir(parents=True, exist_ok=False)
    write(target / 'snapshot.json', snapshot)
    write(target / 'observation.json', observed)
    shutil.copy2(directory / f'observation_audit_{suffix}.json', target / 'audit.json')
    return {name: info(target / f'{name}.json') for name in ('snapshot', 'observation', 'audit')}


def compare_pending(directory, suffix, preserved):
    snapshot, observation = boundary(directory, suffix)
    expected = read(Path(preserved['observation']['path']))
    require(observation == expected, 'pending host observation/choices differ')
    return dict(status='PASS', tolerance=0, observation_equal=True,
                paths=compare_paths(read(Path(preserved['snapshot']['path'])), snapshot))


def compare_reply(reply, expected):
    require(reply.get('native_result') == expected.get('native_result'), 'host native trade result differs')
    for key in ('id', 'status', 'turn', 'active_player', 'phase', 'snapshot', 'error'):
        require(reply[key] == expected[key], f'host reply differs on {key}: {reply.get("id")}')


def signature(dll, name, result, args):
    fn = getattr(dll, name)
    fn.restype, fn.argtypes = result, args
    return fn


def encoded(value):
    return str(value).encode('mbcs')


def private_bytes():
    kernel = c.WinDLL('kernel32', use_last_error=True)
    process = signature(kernel, 'GetCurrentProcess', c.c_void_p, [])()
    get = signature(kernel, 'K32GetProcessMemoryInfo', c.c_int, [c.c_void_p, c.POINTER(PMC), c.c_ulong])
    result = PMC()
    result.cb = c.sizeof(result)
    require(get(process, c.byref(result), result.cb), 'process memory sample failed')
    return result.PrivateUsage


class Options(c.Structure):
    _fields_ = [('size', c.c_uint32), ('output_directory', c.c_char_p), ('mods_registry', c.c_char_p)]


class Core:
    def __init__(self, bundle, out):
        memory_gate.wait('cl3-load-caller-dlls', out / 'memory-gates.jsonl')
        self.search = os.add_dll_directory(str(bundle))
        self.dll = c.CDLL(str(bundle / 'civ5core64.dll'))
        self.lua = c.CDLL(str(bundle / 'r1_lua.dll'))
        for name, result, args in (
            ('open', c.c_uint64, [c.c_char_p, c.c_char_p, c.c_char_p, c.POINTER(Options)]),
            ('load_save', c.c_int, [c.c_uint64, c.c_char_p]),
            ('lua_attach', c.c_int, [c.c_uint64, c.c_void_p]),
            ('last_error', c.c_char_p, []), ('close', c.c_int, [c.c_uint64]),
            ('observe', c.c_char_p, [c.c_uint64]), ('legal_commands', c.c_char_p, [c.c_uint64]),
            ('submit', c.c_char_p, [c.c_uint64, c.c_char_p]),
            ('end_turn', c.c_char_p, [c.c_uint64, c.c_uint32, PROGRESS, c.c_void_p]),
            ('drain_events', c.c_char_p, [c.c_uint64]), ('save', c.c_int, [c.c_uint64, c.c_char_p]),
        ):
            signature(self.dll, 'civ5core_' + name, result, args)
        for name, result, args in (
            ('luaL_newstate', c.c_void_p, []), ('luaL_openlibs', None, [c.c_void_p]),
            ('lua_close', None, [c.c_void_p]), ('lua_gettop', c.c_int, [c.c_void_p]),
            ('lua_settop', None, [c.c_void_p, c.c_int]),
            ('luaL_loadfile', c.c_int, [c.c_void_p, c.c_char_p]),
            ('lua_pcall', c.c_int, [c.c_void_p, c.c_int, c.c_int, c.c_int]),
            ('lua_type', c.c_int, [c.c_void_p, c.c_int]),
            ('lua_tolstring', c.c_void_p, [c.c_void_p, c.c_int, c.POINTER(c.c_size_t)]),
            ('lua_tonumber', c.c_double, [c.c_void_p, c.c_int]),
            ('lua_pushnil', None, [c.c_void_p]), ('lua_next', c.c_int, [c.c_void_p, c.c_int]),
        ):
            signature(self.lua, name, result, args)
        self.bundle, self.out, self.handle, self.state = bundle, out, 0, None
        self.cwd_before = None

    def checked(self, ok):
        require(ok, (self.dll.civ5core_last_error() or b'core failed without error').decode('utf-8', 'replace'))
        return ok

    def json(self, name, *args):
        if os.environ.get('CIV5_CL9_ROOT') and name in ('submit', 'end_turn', 'end_turn_interactive', 'begin_mandatory_choice', 'save_private'):
            memory_gate.disk_wait('cl9-core-write-' + name, self.out / 'disk-gates.jsonl')
        # c_char_p restype copies the borrowed bytes before any other ABI call.
        value = getattr(self.dll, 'civ5core_' + name)(self.handle, *args)
        self.checked(value is not None)
        self.last_json = value
        return json.loads(value)

    def open(self, directory, save, mods):
        memory_gate.disk_wait('cl3-open-' + directory.name, self.out / 'disk-gates.jsonl')
        copy_databases(directory)
        self.cwd_before = Path.cwd()
        os.chdir(directory)
        options = Options(c.sizeof(Options), encoded(directory), encoded(mods))
        memory_gate.wait('cl3-open-' + directory.name, self.out / 'memory-gates.jsonl')
        started = time.perf_counter()
        self.handle = self.dll.civ5core_open(encoded(self.bundle), encoded(directory / 'gameplay.db'),
                                            encoded(directory / 'localization.db'), c.byref(options))
        self.checked(self.handle)
        opened = time.perf_counter()
        memory_gate.wait('cl3-load-' + directory.name, self.out / 'memory-gates.jsonl')
        load = time.perf_counter()
        self.checked(self.dll.civ5core_load_save(self.handle, encoded(save)))
        loaded = time.perf_counter()
        self.state = self.lua.luaL_newstate()
        require(self.state, 'caller luaL_newstate failed')
        self.lua.luaL_openlibs(self.state)
        self.checked(self.dll.civ5core_lua_attach(self.handle, self.state))
        return dict(open_seconds=opened-started, load_seconds=loaded-load, private_loaded_bytes=private_bytes())

    def close(self):
        try:
            if self.state:
                self.lua.lua_close(self.state)
                self.state = None
            if self.handle:
                self.checked(self.dll.civ5core_close(self.handle))
                self.handle = 0
        finally:
            if self.cwd_before is not None:
                os.chdir(self.cwd_before)
                self.cwd_before = None

    def text(self, index):
        size = c.c_size_t()
        pointer = self.lua.lua_tolstring(self.state, index, c.byref(size))
        require(pointer, 'Lua value is not a string')
        return c.string_at(pointer, size.value).decode('utf-8')

    def hud(self):
        lua, state = self.lua, self.state
        top = lua.lua_gettop(state)
        try:
            code = lua.luaL_loadfile(state, encoded(ROOT / 'host/cl2_probe/hud.lua'))
            if not code:
                code = lua.lua_pcall(state, 0, 1, 0)
            if code:
                raise ValueError('HUD Lua: ' + self.text(-1))
            require(lua.lua_type(state, -1) == 5, 'HUD did not return a table')
            result = {}
            lua.lua_pushnil(state)
            while lua.lua_next(state, -2):
                require(lua.lua_type(state, -2) == 4, 'HUD key is not a string')
                kind = lua.lua_type(state, -1)
                require(kind in (3, 4), 'HUD value is neither number nor string')
                result[self.text(-2)] = self.text(-1) if kind == 4 else lua.lua_tonumber(state, -1)
                lua.lua_settop(state, -2)
            return result
        finally:
            lua.lua_settop(state, top)


def copy_databases(directory):
    directory.mkdir(parents=True, exist_ok=False)
    for source, target in (('modded.db', 'gameplay.db'), ('localization.db', 'localization.db')):
        shutil.copy2(WORK / source, directory / target)


def hud_check(values, snapshot, observation):
    expected = extract(snapshot, observation)
    require(all(values.get(key) == value for key, value in expected.items()), 'Lua HUD differs from observation/snapshot')
    return dict(status='PASS', compared=list(expected), values=values)


def run_core(bundle, out, save, mods, report, timeout_ms, finish_edited_turn=False):
    core = Core(bundle, out)
    directory = out / 'core'
    report['core'] = dict(status='RUNNING', pid=os.getpid(), caller_thread=threading.get_native_id(),
                         callback_threads=[], commands=[], progress=[], event_batches=[], pending_dialogs=[],
                         diplomacy_policy='Decline offered friendship (button 2); otherwise select the offered Back, Sorry, or refusal button.')
    result = report['core']
    events = dict(total=0, first_sequence=1, last_sequence=0, by_kind=Counter(), by_name=Counter(), order='PASS')
    event_file = out / 'caller-events.jsonl'
    event_file.touch()
    progress_file = out / 'progress.jsonl'
    progress_file.touch()
    result['progress_count'] = 0
    owner = threading.get_ident()
    callback_errors = []

    def progress(_, payload):
        try:
            require(threading.get_ident() == owner, 'progress callback changed thread')
            native_thread = threading.get_native_id()
            if native_thread not in result['callback_threads']:
                result['callback_threads'].append(native_thread)
            row = json.loads(payload)
            result['progress_count'] += 1
            if result['progress_count'] == 1:
                nested = core.dll.civ5core_end_turn(core.handle, timeout_ms, PROGRESS(), None)
                error = (core.dll.civ5core_last_error() or b'').decode('utf-8', 'replace')
                result['reentry_control'] = dict(refused=nested is None, error=error)
                require(nested is None and 'reenter' in error, 'end_turn reentered a running turn')
                write(out / 'callback-controls.json', dict(caller_thread=result['caller_thread'],
                    callback_thread=native_thread, reentry=result['reentry_control']))
            with progress_file.open('a', encoding='utf-8') as stream:
                stream.write(json.dumps(row) + '\n')
            previous = result['progress'][-1] if result['progress'] else None
            if previous is None or row['status'] == 'pending' or row['status'] != previous['status'] or row['elapsed_ms'] >= previous['elapsed_ms'] + 1000:
                result['progress'].append(row)
                print('TURN', json.dumps(row), flush=True)
            drain('progress')
            if row['status'] == 'pending':
                observation = core.json('observe')
                legal = core.json('legal_commands')
                require(legal == row['legal'] and legal['next_sequence'] == row['id'] + 1,
                        'pending legal query differs from callback')
                action = diplomacy_answer(legal, observation)
                index = len(result['pending_dialogs'])
                pending = dict(index=index, reply={key: value for key, value in row.items() if key != 'legal'},
                               legal=legal, request=action['request'],
                               boundary=preserve_pending(directory, f'step_{row["id"]}', out / 'pending' / str(index), observation))
                result['pending_dialogs'].append(pending)
                write(out / 'run.json', report)
                answer = core.json('submit', action['request'].encode('ascii'))
                pending['answer'] = answer
                write(out / 'run.json', report)
                require(answer['status'] == 'ok' and answer['id'] == legal['next_sequence'],
                        'offered diplomacy answer was rejected or failed: ' + json.dumps(answer))
        except Exception as error:
            callback_errors.append(str(error))
            result['callback_errors'] = callback_errors
            write(out / 'run.json', report)

    callback = PROGRESS(progress)

    def drain(label):
        count = 0
        while True:
            chunk = core.json('drain_events')
            require(isinstance(chunk, list) and len(chunk) <= 4096, 'event drain exceeds array bound')
            if not chunk:
                break
            count_events(events, chunk)
            with event_file.open('a', encoding='utf-8') as stream:
                for event in chunk:
                    stream.write(json.dumps(event, ensure_ascii=False) + '\n')
            count += len(chunk)
        batch = next((item for item in result['event_batches'] if item['label'] == label), None)
        if batch is None:
            batch = dict(label=label, count=0, drains=0)
            result['event_batches'].append(batch)
        batch['count'] += count
        batch['drains'] += 1

    try:
        result['load'] = core.open(directory, save, mods)
        wrong_thread = []

        def observe_wrong_thread():
            reply = core.dll.civ5core_observe(core.handle)
            wrong_thread.append(dict(refused=reply is None, error=(core.dll.civ5core_last_error() or b'').decode('utf-8', 'replace')))

        thread = threading.Thread(target=observe_wrong_thread)
        thread.start()
        thread.join()
        require(wrong_thread and wrong_thread[0]['refused'] and 'thread' in wrong_thread[0]['error'], 'wrong-thread observation accepted')
        result['wrong_thread'] = wrong_thread[0]
        obs = core.json('observe')
        snap, obs = boundary(directory, 'initial', obs)
        require(obs['turn'] == 128 and obs['viewer']['can_issue_commands'], 'owner T128 human control required')
        result['hud_before'] = hud_check(core.hud(), snap, obs)
        initial = obs
        drain('load')
        legal = core.json('legal_commands')
        legal_bytes = core.last_json
        require(core.json('observe') == obs, 'legal query changed observation')
        require(core.json('legal_commands') == legal and core.last_json == legal_bytes,
                'repeated legal query differs without a command')
        result['query_purity'] = dict(status='PASS', repeated_legal_bytes_equal=True,
                                      observation_unchanged=True, next_sequence=legal['next_sequence'])
        result['timeout_preflight'] = []
        for timeout in (0, 90001):
            refused = core.dll.civ5core_end_turn(core.handle, timeout, PROGRESS(), None)
            error = (core.dll.civ5core_last_error() or b'').decode('utf-8', 'replace')
            require(refused is None and 'timeout' in error, 'invalid timeout did not fail preflight')
            result['timeout_preflight'].append(dict(timeout_ms=timeout, refused=True, error=error))
        require(core.json('observe') == obs and core.json('legal_commands') == legal,
                'invalid timeout changed state, consumed sequence, or poisoned the core')
        write(out / 'legal-initial.json', legal)
        require(legal['commands'], 'no legal commands offered')
        post_save = bool(obs['own']['units']) and all(unit['moves'] == 0 for unit in obs['own']['units']) and not any(
            unit['needs_order'] or unit['can_continue_mission'] for unit in legal['units'])
        require(not finish_edited_turn or post_save, 'finish-edited-turn requires the observed post-save boundary')
        target_turn = 130 if finish_edited_turn else 129
        result['script_order'] = ('resume_post_save_then_complete_returned_human_turn' if finish_edited_turn else
                                  'resume_post_save_then_edit_returned_turn' if post_save else 'edit_loaded_turn_then_end')
        result['target_turn'] = target_turn
        result['initial_orders'] = dict(unit_moves={str(unit['id']): unit['moves'] for unit in obs['own']['units']},
                                       readiness=legal['units'])
        request = illegal_target_request(legal)
        before = snap
        reply = core.json('submit', request.encode('ascii'))
        require(reply['id'] == 1 and reply['status'] == 'rejected' and reply['error'], 'illegal target was not structurally refused')
        require('coordinates mismatch' in reply['error'], 'illegal city target did not reach shared coordinate validation')
        snap, obs = boundary(directory, 'step_1', core.json('observe'))
        result['refusal'] = dict(request=request, reply=reply, unchanged=compare_paths(before, snap, REFUSAL_PATHS))
        require(obs == initial, 'rejected command changed observation')
        result['commands'].append(dict(request=request, reply=reply, kind='illegal_target'))
        write(out / 'run.json', report)
        production_done, moved, resumed, last_sequence = False, False, False, 1
        for _ in range(256):
            sequence = last_sequence + 1
            legal = core.json('legal_commands')
            write(out / f'legal-before-step_{sequence}.json', legal)
            write(out / f'observation-before-step_{sequence}.json', obs)
            needs_orders = any(unit['needs_order'] or unit['can_continue_mission'] for unit in legal['units'])
            if post_save and resumed and production_done and moved and not needs_orders and not finish_edited_turn:
                break
            action = choose(legal, obs, production_done, moved, resume_post_save=post_save and not resumed)
            require(action is not None, 'unsupported mandatory choice or unit order; no legal scripted action')
            if post_save and resumed and action['type'] == 'end_turn':
                require(finish_edited_turn and production_done and moved and not needs_orders,
                        'returned T129 must complete its move, production and unit orders before another end_turn')
            request = action['request']
            require(request.split()[:2] == ['1', str(sequence)], 'legal request has wrong protocol sequence')
            started = time.perf_counter()
            result['pending_request'] = dict(request=request, kind=action['type'])
            write(out / 'run.json', report)
            pending_start = len(result['pending_dialogs'])
            if action['type'] == 'end_turn':
                drain('before-end-turn')
                reply = core.json('end_turn', timeout_ms, callback, None)
            else:
                reply = core.json('submit', request.encode('ascii'))
            pending_ids = list(range(pending_start, len(result['pending_dialogs'])))
            row = dict(request=request, reply=reply, kind=action['type'], pending=pending_ids, seconds=time.perf_counter()-started)
            del result['pending_request']
            result['commands'].append(row)
            write(out / 'run.json', report)
            require(not callback_errors, 'progress callback failed: ' + '; '.join(callback_errors))
            expected_id = result['pending_dialogs'][pending_ids[-1]]['answer']['id'] if pending_ids else sequence
            require(reply['id'] == expected_id and reply['status'] == 'ok', 'legal command refused/failed: ' + json.dumps(reply))
            last_sequence = reply['id']
            observed = core.json('observe')
            write(out / f'observation-after-step_{last_sequence}.json', observed)
            snap, obs = boundary(directory, f'step_{last_sequence}', observed)
            production_done |= action['type'] in ('production', 'train', 'project', 'process')
            moved |= action['type'] == 'move'
            if action['type'] == 'end_turn':
                expected_turn = 130 if resumed else 129
                require(obs['turn'] == expected_turn and obs['viewer']['can_issue_commands'],
                        f'end_turn did not return T{expected_turn} human control')
                if not post_save or resumed:
                    break
                resumed = True
        else:
            raise ValueError('257-command limit reached before human turn completed')
        require(production_done and moved, 'script did not exercise city production and one unit move')
        require(obs['turn'] == target_turn and obs['viewer']['can_issue_commands'],
                f'turn did not return T{target_turn} human control')
        expected_ends = 2 if finish_edited_turn else 1
        require(sum(row['kind'] == 'end_turn' for row in result['commands']) == expected_ends,
                'script end-turn count differs from its declared post-save/human-round plan')
        result['completed_edited_human_rounds'] = int(finish_edited_turn)
        result['final_suffix'] = f'step_{last_sequence}'
        require(result['progress'] and result['callback_threads'] == [result['caller_thread']],
                'turn did not report progress on caller thread')
        require(result['progress_count'] > 1 and result['progress'][-1]['status'] == 'completed',
                'progress did not continue to completion after reentrant refusal')
        result['hud_after'] = hud_check(core.hud(), snap, obs)
        drain('turn')
        require(events['total'], 'no native events delivered')
        result['events'] = dict(events, artifact=info(event_file))
        result['progress_artifact'] = info(progress_file)
        require(core.json('drain_events') == [], 'event queue did not drain')
        checkpoint = out / 'checkpoint.c5rt'
        started = time.perf_counter()
        core.checked(core.dll.civ5core_save(core.handle, encoded(checkpoint)))
        result['save'] = dict(**info(checkpoint), seconds=time.perf_counter()-started)
        with checkpoint.open('rb') as stream:
            require(stream.read(12) == b'C5RTSAVE\x02\0\0\0', 'library did not write save v2')
        require(core.dll.civ5core_save(core.handle, encoded(checkpoint)) == 0, 'save silently overwrote an existing path')
        result['save']['overwrite_refusal'] = (core.dll.civ5core_last_error() or b'').decode('utf-8', 'replace')
        require('exists' in result['save']['overwrite_refusal'] and info(checkpoint)['sha256'] == result['save']['sha256'],
                'save refusal changed file bytes or omitted its reason')
        result['private_turn_bytes'] = private_bytes()
        stale = core.handle
        core.close()
        require(core.dll.civ5core_observe(stale) is None, 'observation accepted a closed core handle')
        result['stale_handle'] = dict(closed_refused=True)
        result['private_closed_bytes'] = private_bytes()
        problems = stand.check_observation_run(directory, [obs['viewer']['player']])
        require(not problems, '; '.join(problems))
        result['observation_audit'] = 'PASS'
        reload_dir = out / 'reload'
        result['reload'] = core.open(reload_dir, checkpoint, mods)
        require(core.handle != stale and core.dll.civ5core_observe(stale) is None, 'old handle rebound to replacement core')
        result['stale_handle']['replacement_refused'] = True
        fresh_snap, fresh_obs = boundary(reload_dir, 'initial', core.json('observe'))
        result['reload']['comparison'] = compare_boundaries(directory, reload_dir, result['final_suffix'], 'initial')
        result['reload']['hud'] = hud_check(core.hud(), fresh_snap, fresh_obs)
        require(result['hud_after']['values'] == result['reload']['hud']['values'], 'HUD differs after fresh core reload')
        core.close()
        result['status'] = 'PASS'
    finally:
        core.close()
        result['private_final_bytes'] = private_bytes()
        write(out / 'run.json', report)


def event_summary(events):
    require(events, 'no native events delivered')
    result = dict(total=0, first_sequence=1, last_sequence=0, by_kind=Counter(), by_name=Counter(), order='PASS')
    count_events(result, events)
    return result


def count_events(result, events):
    for event in events:
        require(type(event['seq']) is int and event['seq'] == result['last_sequence'] + 1,
                'event sequence lost/repeated/reordered')
        require(isinstance(event['name'], str) and event['name'] and 'payload' in event, 'event name/payload missing')
        result['last_sequence'] = event['seq']
        result['total'] += 1
        result['by_kind'][event['kind']] += 1
        result['by_name'][event['name']] += 1


def replay(host, out, save, mods, core_result):
    memory_gate.disk_wait('cl3-host-replay', out / 'disk-gates.jsonl')
    directory = out / 'host'
    copy_databases(directory)
    command = [str(host), '--mode', 'load', '--out', str(directory), '--game', str(host.parent),
        '--dll', str(host.parent / 'CvGameCore_Expansion2.dll'), '--db', str(directory / 'gameplay.db'),
        '--text', str(directory / 'localization.db'), '--save', str(save), '--turns', '0', '--command', 'none',
        '--diagnostics', 'full', '--observe-players', '0', '--observation-version', '2', '--mods', str(mods),
        '--session', 'stdio', '--profile', 'owner-game', '--save-out', str(directory / 'checkpoint.c5rt')]
    result = dict(status='RUNNING', command=command, replies=[], comparisons=[], turns=[])
    memory_gate.wait('cl3-standalone-host-load', out / 'memory-gates.jsonl')
    started = time.perf_counter()
    with (directory / 'host.log').open('wb') as log:
        child = subprocess.Popen(command, cwd=directory, env=dict(os.environ, **ENVIRONMENT),
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
        result['pid'] = child.pid
        sequence = 0
        closed = False

        def receive():
            line = child.stdout.readline(32 * 1024 * 1024 + 1)
            require(line.endswith(b'\n') and len(line) <= 32 * 1024 * 1024, 'host reply missing/truncated/oversized')
            reply = json.loads(line)
            result['replies'].append(reply)
            return reply

        def send(request):
            if os.environ.get('CIV5_CL9_ROOT') and request.startswith('1 '):
                memory_gate.disk_wait('cl9-host-command-write', out / 'disk-gates.jsonl')
            child.stdin.write((request + '\n').encode('ascii'))
            child.stdin.flush()

        def compare_ui_state(suffix):
            if suffix in core_result.get('player_states', {}):
                send('player_state')
                require(receive() == core_result['player_states'][suffix], 'CL7 native player state differs: ' + suffix)
                result.setdefault('player_state_comparisons', []).append(dict(boundary=suffix,status='PASS',tolerance=0))
            expected = core_result.get('ui_states', {}).get(suffix)
            if expected is not None:
                send('ui_state')
                actual = receive()
                require(actual == expected, 'CL5 native UI state differs: ' + suffix)
                result.setdefault('ui_state_comparisons', []).append(dict(boundary=suffix,status='PASS',tolerance=0))

        previous = started

        def turn_sample(reply):
            nonlocal previous
            if result['turns'] and result['turns'][-1]['turn'] == reply['turn']:
                return
            now = time.perf_counter()
            sample = memory_sample(str(child.pid))
            require(sample['pid'] == child.pid and sample['target_bits'] == 64
                    and sample['process_memory']['PrivateUsage'] > 0, 'invalid native host memory sample')
            path = out / ('host-memory-' + str(reply['turn']) + '.json')
            write(path, sample)
            result['turns'].append(dict(turn=reply['turn'], seconds=now-previous,
                private_bytes=sample['process_memory']['PrivateUsage'], memory=info(path)))
            previous = now

        try:
            ready = receive()
            require(ready['status'] == 'ready' and ready['id'] == 0, 'standalone host did not become ready')
            turn_sample(ready)
            result['comparisons'].append(compare_boundaries(out / 'core', directory, 'initial'))
            compare_ui_state('initial')
            if core_result.get('initial_legal'):
                send('legal_commands')
                require(receive()==read(Path(core_result['initial_legal']['path'])), 'standalone initial legal_commands differs')
                result['initial_legal_equal']=True
            for row in core_result['commands']:
                send(row['request'])
                sequence = int(row['request'].split()[1])
                reply = receive()
                for index in row.get('pending', []):
                    pending = core_result['pending_dialogs'][index]
                    compare_reply(reply, pending['reply'])
                    if core_result.get('query_pending_legal') and 'legal' in pending:  # CL30: decisions only with --evidence-at-decisions
                        send('legal_commands')
                        require(receive()==pending['legal'], 'standalone pending legal_commands differs')
                    if 'player_state' in pending:
                        send('player_state')
                        require(receive()==pending['player_state'],'CL7 suspended player state differs: '+str(index))
                        result.setdefault('player_state_comparisons',[]).append(dict(pending=index,status='PASS',tolerance=0))
                    if 'boundary' in pending:
                        comparison = compare_pending(directory, f'step_{reply["id"]}', pending['boundary'])
                        result['comparisons'].append(dict(kind='pending', index=index, **comparison))
                    send(pending['request'])
                    sequence = int(pending['request'].split()[1])
                    reply = receive()
                expected = row['reply']
                compare_reply(reply, expected)
                sequence = reply['id']
                turn_sample(reply)
                result['comparisons'].append(compare_boundaries(out / 'core', directory, f'step_{sequence}'))
                compare_ui_state(f'step_{sequence}')
            send(f'1 {sequence+1} close')
            closed = True
            require(receive()['status'] == 'closed', 'host did not close cleanly')
        finally:
            if not closed and child.poll() is None:
                try:
                    send(f'1 {sequence+1} close')
                    result['error_close'] = receive()
                except (OSError, ValueError) as error:
                    result['error_close_error'] = str(error)
            child.stdin.close()
            # No timeout kill: EOF/close is the only request made to this owned host.
            result['exit'] = child.wait()
            child.stdout.close()
            result['seconds'] = time.perf_counter()-started
            write(out / 'host-replay.json', result)
    require(result['exit'] == 0, 'standalone host failed')
    problems = stand.check_observation_run(directory, [0])
    require(not problems, '; '.join(problems))
    result['observation_audit'] = 'PASS'
    result['journals'] = {}
    result['all_journal_identities'] = {}
    names = {p.name for directory in (out / 'core', directory) for p in directory.glob('*.jsonl')}
    diagnostics = ('calls.jsonl', 'core_requests.jsonl')
    if os.environ.get('CIV5_CL12_ROOT'):
        diagnostics += ('running-memory-gates.jsonl',)
    for name in sorted(names):
        left, right = out / 'core' / name, directory / name
        result['all_journal_identities'][name] = dict(
            left=info(left) if left.exists() else None, right=info(right) if right.exists() else None,
            bytes_equal=left.read_bytes() == right.read_bytes() if left.exists() and right.exists() else False)
        # CL12 admission telemetry contains PID, wall time and free commit, not game state.
        # Retain both byte identities above; gameplay journals below remain exact.
        if name not in diagnostics:
            require(result['all_journal_identities'][name]['bytes_equal'], 'native gameplay journal differs: ' + name)
    for name in (*pins.JOURNALS, 'diplomacy.jsonl', 'trade_actions.jsonl', 'mission_ends.jsonl'):
        left, right = out / 'core' / name, directory / name
        require(left.exists() == right.exists(), 'journal presence differs: ' + name)
        if left.exists():
            equal = left.read_bytes() == right.read_bytes()
            result['journals'][name] = dict(equal=equal, left=info(left), right=info(right))
            require(equal, 'native event journal differs: ' + name)
    result['status'] = 'PASS'
    write(out / 'host-replay.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=ROOT / 'host/out/x64-43')
    parser.add_argument('--host', type=Path, help='default: bundle/civ5host64.exe')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--turn-timeout-ms', type=int, default=90000)
    parser.add_argument('--finish-edited-turn', action='store_true',
                        help='after resuming the post-save boundary, complete the edited T129 human round and reach T130')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    bundle, out = args.bundle.resolve(), args.out.resolve()
    host = args.host.resolve() if args.host else bundle / 'civ5host64.exe'
    require(os.name == 'nt' and c.sizeof(c.c_void_p) == 8, 'Windows x64 Python required')
    require(WORK.resolve() in out.parents and not out.exists(), 'output must be new under host/work/cl3')
    require(0 < args.turn_timeout_ms <= 90000, 'turn timeout must be 1..90000 ms')
    require(is_x64(host) and is_x64(bundle / 'civ5core64.dll') and is_x64(bundle / 'CvGameCore_Expansion2.dll'), 'x64 binaries required')
    inputs = [info(WORK / name) for name in (SAVE, 'modded.db', 'localization.db')]
    require(inputs[0]['sha256'] == SAVE_SHA, 'owner save copy SHA256 differs')
    if not args.worker:
        started = time.perf_counter()
        child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *sys.argv[1:], '--worker'], cwd=ROOT)
        code = child.wait()
        receipt = dict(exit_code=code, pid=child.pid, seconds=time.perf_counter()-started,
                       inputs_unchanged=all(info(row['path']) == row for row in inputs))
        if out.exists():
            write(out / 'completion.json', receipt)
            if (out / 'run.json').exists():
                report = read(out / 'run.json')
                report['process_completion'] = receipt
                if code or report['status'] != 'PASS' or not receipt['inputs_unchanged']:
                    report.update(status='FAIL', exit_code=code)
                    if report.get('core', {}).get('status') == 'RUNNING':
                        report['core']['status'] = 'FAIL'
                    report.setdefault('error', 'native worker exited before successful completion')
                write(out / 'run.json', report)
        return code
    out.mkdir(parents=True)
    mods = out / 'mods.json'
    write(mods, registry(WORK / SAVE))
    os.environ.update(ENVIRONMENT)
    report = dict(status='RUNNING', inputs_before=inputs, environment=ENVIRONMENT,
                  binaries=[info(p) for p in [host, *sorted(bundle.glob('*.dll'))]],
                  guard_scope='host shared validation/effect checks plus stand observation audit; Rust process containment is not used',
                  limits=['Timeout cooperatively bounds engine frame transitions; native calls cannot be preempted.',
                          'Native events only; executable-synthesised UI events remain the client responsibility.',
                          'Full callback/database journals include additional caller Lua queries and are not asserted byte-identical.'])
    write(out / 'run.json', report)
    started = time.perf_counter()
    previous_cwd = Path.cwd()
    os.chdir(out)
    try:
        run_core(bundle, out, WORK / SAVE, mods, report, args.turn_timeout_ms, args.finish_edited_turn)
        report['host'] = replay(host, out, WORK / SAVE, mods, report['core'])
        report['unsupported'] = []
        for path in out.glob('*/calls.jsonl'):
            with path.open(encoding='utf-8') as stream:
                report['unsupported'] += [dict(source=str(path), event=json.loads(line))
                    for line in stream if '"event":"unsupported"' in line]
        require(not report['unsupported'], 'unsupported native journal entries')
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAIL', error=f'{type(error).__name__}: {error}')
        print(report['error'], flush=True)
    finally:
        os.chdir(previous_cwd)
        report.update(seconds=time.perf_counter()-started, inputs_after=[info(row['path']) for row in inputs])
        if report['inputs_after'] != report['inputs_before']:
            report.update(status='FAIL', preservation_error='source save/database copies changed')
        write(out / 'run.json', report)
    print(report['status'], round(report['seconds'], 3), flush=True)
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
