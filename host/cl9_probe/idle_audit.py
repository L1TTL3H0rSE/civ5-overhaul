"""Bounded idle-audit acceptance; remote native execution only, under the existing supervisor.

Imports the unchanged pinned baseline worker for ABI, inputs, resources and resume.
No historical runner imports, original UI files, production fault hooks or extra turns.
"""
import argparse
import ctypes as c
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import threading
import time
from contextlib import contextmanager

WORKER_SHA = '455149be49ef58c552d88c186b8a14e3ae6df815b9dd6b87e2162808ae36841c'
SCENARIOS = ('default', 'deferred', 'rejection', 'choice', 'write-fault', 'read-fault',
             'choice-write-fault', 'choice-read-fault', 'malformed', 'save', 'generation')
_retained = []


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def load_worker(row):
    path = Path(row['path']).resolve()
    require(row['sha256'] == WORKER_SHA and hashlib.sha256(path.read_bytes()).hexdigest() == WORKER_SHA,
            'unqualified baseline worker')
    spec = importlib.util.spec_from_file_location('idle_audit_baseline', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.pinned(row)
    return module


def update_delta(b, before, after, elapsed_ns, deferred):
    b.perf_validate(before)
    b.perf_validate(after)
    require(type(elapsed_ns) is int and elapsed_ns >= 0, 'invalid interval duration')
    result = {}
    for section in ('phases', 'journal_groups'):
        result[section] = {}
        for name, row in before[section].items():
            delta = {field: after[section][name][field] - value for field, value in row.items()}
            require(all(math.isfinite(value) and value >= 0 for value in delta.values()), 'PERF counter regression')
            result[section][name] = delta
    require(result['phases']['snapshot']['calls'] == (0 if deferred else 1), 'idle audit count differs from policy')
    require(result['phases']['native_update']['calls'] == 0, 'unexpected turn Update during idle')
    result['outer_seconds'] = elapsed_ns / 1e9
    result['residual_seconds'] = result['outer_seconds'] - result['phases']['snapshot']['inclusive_seconds']
    require(result['residual_seconds'] >= 0, 'audit time exceeds interval')
    return result


def bind(b, core):
    for name, result, args in (
        ('set_ui_idle_audit_deferred', c.c_int, [c.c_uint64, c.c_int]),
        ('begin_mandatory_choice', c.c_char_p, [c.c_uint64]),
        ('end_turn_interactive', c.c_char_p, [c.c_uint64, c.c_uint32]),
        ('save', c.c_int, [c.c_uint64, c.c_char_p]),
        ('lua_choice_response', c.c_char_p, [c.c_uint64, c.c_void_p, c.c_int]),
        *[('lua_install_' + name, c.c_int, [c.c_uint64, c.c_void_p]) for name in ('hud_ui', 'pending', 'choices')]):
        b.signature(core.dll, 'civ5core_' + name, result, args)
    b.signature(core.lua, 'lua_settop', None, [c.c_void_p, c.c_int])


def policy(b, core, deferred, report):
    setter = core.dll.civ5core_set_ui_idle_audit_deferred
    rows = report['setter'] = []
    def call(handle, value, expected, label):
        result = setter(handle, value)
        error = core.error() if not result else None
        rows.append(dict(stage=label, value=value, result=result, error=error))
        require(result == expected and (expected or error), 'setter outcome: ' + label)
    if deferred:
        call(core.handle, 0, 1, 'preload-off')
        call(core.handle, 1, 1, 'preload-on')
    for value in (-1, 2):
        call(core.handle, value, 0, 'invalid-value')
    failures = []
    def other_thread():
        try:
            call(core.handle, 0 if deferred else 1, 0, 'wrong-thread')
        except BaseException as error:
            failures.append(str(error))
    thread = threading.Thread(target=other_thread)
    thread.start()
    thread.join()
    require(not failures, str(failures))


def journal(directory, name='core_requests.jsonl'):
    path = directory / name
    return path.read_bytes() if path.exists() else b''


def invalid_target(legal):
    action = next((a for a in legal['commands'] if a['type'] in ('production', 'train')), None)
    require(action is not None, 'qualified city production refusal requires an offered command')
    fields = action['request'].split()
    require(int(fields[1]) == legal['next_sequence'], 'offered envelope ID mismatch')
    fields[7] = str(action['x'] + 1)
    return ' '.join(fields)


def library_action(legal):
    action = next((a for a in legal['commands'] if a['type'] == 'production_push' and
                   a['unit'] == 1174 and a['x'] == 1 and a['y'] == 4 and a['symbol'] == 'BUILDING_LIBRARY'), None)
    require(action is not None, 'qualified Rome Library answer not offered')
    return action


def artifacts(b, directory, name):
    paths = [directory / (prefix + name + suffix + '.json')
             for prefix, suffix in (('snap_', ''), ('obs_', '_p0'), ('observation_audit_', ''))]
    result = [b.identity(path) for path in paths]
    for path in paths:
        b.read(path)
    return result


def unchanged(b, diff, directory, before, after):
    require(diff.first_diff(b.read(directory / ('snap_' + before + '.json')),
                           b.read(directory / ('snap_' + after + '.json'))) is None,
            'rejection changed full snapshot projection')
    require((directory / ('obs_' + before + '_p0.json')).read_bytes() ==
            (directory / ('obs_' + after + '_p0.json')).read_bytes(), 'rejection changed observation bytes')


@contextmanager
def fault(path, kind):
    require(not path.exists(), 'fault checkpoint must be new')
    if kind == 'write':
        path.mkdir()
        yield
        return
    require(kind == 'read' and os.name == 'nt', 'read fault requires Windows')
    win = c.WinDLL('kernel32', use_last_error=True)
    win.CreateFileW.argtypes = [c.c_wchar_p, c.c_uint32, c.c_uint32, c.c_void_p, c.c_uint32, c.c_uint32, c.c_void_p]
    win.CreateFileW.restype = c.c_void_p
    win.CloseHandle.argtypes = [c.c_void_p]
    win.CloseHandle.restype = c.c_int
    handle = win.CreateFileW(str(path), 0x40000000, 2 | 4, None, 4, 0x80, None)
    require(handle not in (None, c.c_void_p(-1).value), 'CreateFileW read fault failed: ' + str(c.get_last_error()))
    try:
        yield
    finally:
        require(win.CloseHandle(handle) == 1, 'read fault handle close failed')


def refusal(b, core, directory, report, request, name, kind=None, choice=False):
    before = journal(directory)
    commands_before = journal(directory, 'commands.jsonl')
    path = directory / ('snap_' + name + '.json')
    call = (lambda: core.dll.civ5core_begin_mandatory_choice(core.handle)) if choice else \
           (lambda: core.dll.civ5core_submit(core.handle, request.encode('ascii') if request is not None else None))
    require(not path.exists(), 'checkpoint exists before failing operation')
    if kind:
        with fault(path, kind):
            result = call()
            error = core.error()
    else:
        result, error = call(), core.error()
    report['fault'] = dict(request=request, result=result.decode('utf-8') if result else None, error=error, checkpoint=str(path), kind=kind)
    require(result is None, 'failed checkpoint/envelope returned a reply')
    if kind == 'read':
        require('cannot read core audit artifact' in error, 'legacy CRT did not reach intended read failure: ' + error)
        require(path.stat().st_size > 0, 'write did not finish before read failure')
        b.read(path)
        report['fault']['written_snapshot'] = b.identity(path)
    elif kind == 'write':
        require('observation/audit failed' in error or 'snapshot' in error.lower(), 'unexpected write failure: ' + error)
    else:
        require('null command request' in error, 'unexpected envelope error: ' + error)
    require(journal(directory) == before, 'failed checkpoint/envelope submitted a request')
    require(journal(directory, 'commands.jsonl') == commands_before,
            'failed checkpoint/envelope changed execution journal')
    report['fault']['commands_unchanged'] = True
    require(not (directory / 'snap_step_4.json').exists(), 'failed pre-checkpoint reached post-command execution')
    result = core.dll.civ5core_observe(core.handle)
    require(result is None and 'healthy loaded core' in core.error(), 'entered failure did not make core terminal')


def lua_answer(core, source):
    # Load a real Lua callback function; do not fabricate a core command reply.
    try:
        require(core.lua.luaL_loadstring(core.state, ('return function() ' + source + ' end').encode('ascii')) == 0,
                'answer callback compilation failed')
        require(core.lua.lua_pcall(core.state, 0, 1, 0) == 0, 'answer callback construction failed')
        raw = core.dll.civ5core_lua_choice_response(core.handle, core.state, -1)
        return raw, core.error() if raw is None else None
    finally:
        core.lua.lua_settop(core.state, 0)


def exercise(b, core, output, scenario, report, diff):
    if scenario in ('default', 'deferred'):
        return
    directory = output / 'core'
    legal = core.json('legal_commands')
    require(legal['next_sequence'] == 4, 'scenario must start at exact READY ID 4')
    if scenario == 'save':
        target = output / 'checkpoint.Civ5Save'
        core.checked(core.dll.civ5core_save(core.handle, str(target).encode('mbcs', 'strict')))
        report['save'] = dict(file=b.identity(target), artifacts=artifacts(b, directory, 'final'))
        return
    if scenario == 'malformed':
        refusal(b, core, directory, report, None, 'pre_command_4')
        require(not (directory / 'snap_pre_command_4.json').exists(), 'malformed envelope audited as admitted')
        return
    if scenario.endswith('-fault'):
        choice = scenario.startswith('choice-')
        name = 'choice_1' if choice else 'pre_command_4'
        refusal(b, core, directory, report, library_action(legal)['request'], name,
                'read' if 'read' in scenario else 'write', choice)
        if 'read' in scenario:
            unchanged(b, diff, directory, 'step_3', name)
            report['fault']['pre_state_unchanged'] = True
        return
    if scenario == 'rejection':
        request = invalid_target(legal)
        require(not (directory / 'snap_pre_command_4.json').exists(), 'pre-command snapshot existed before submission')
        before = journal(directory)
        reply = core.json('submit', request.encode('ascii'))
        require(reply['status'] == 'rejected' and reply['id'] == 4 and reply['snapshot'] == 'snap_step_4.json',
                'semantic rejection envelope mismatch')
        require('coordinates mismatch' in reply['error'], 'unexpected semantic rejection')
        report['rejection'] = dict(request=request, reply=reply, before=artifacts(b, directory, 'pre_command_4'),
                                   after=artifacts(b, directory, 'step_4'))
        unchanged(b, diff, directory, 'pre_command_4', 'step_4')
        tail = journal(directory)[len(before):].splitlines()
        require(len(tail) == 1 and b.parse(tail[0])['request'] == request, 'rejection journal mismatch')
        require(core.json('legal_commands')['next_sequence'] == 5, 'rejection did not consume exactly one ID')
        return
    require(scenario == 'choice', 'unsupported scenario')
    for name in ('hud_ui', 'pending', 'choices'):
        core.checked(getattr(core.dll, 'civ5core_lua_install_' + name)(core.handle, core.state))
    receipts = report['choice'] = []
    def publication(api, *args):
        previous = set(directory.glob('snap_choice_*.json'))
        reply = core.json(api, *args)
        require(reply['status'] == 'pending_decision' and reply['decision_kind'] == 'mandatory_choice', 'choice not pending')
        path = directory / reply['snapshot']
        require(path not in previous and path.exists(), 'publication reused a stale checkpoint')
        receipts.append(dict(reply=reply, artifacts=artifacts(b, directory, path.stem[5:])))
        return reply
    before = journal(directory)
    first = publication('begin_mandatory_choice')
    second = publication('end_turn_interactive', 90000)
    require(first['id'] == second['id'] == 3 and journal(directory) == before, 'no-answer publication consumed a command')
    action = library_action(core.json('legal_commands'))
    db = sqlite3.connect((output / 'gameplay.db').resolve().as_uri() + '?mode=ro', uri=True)
    try:
        item = db.execute('SELECT ID FROM Buildings WHERE Type=?', (action['symbol'],)).fetchone()
    finally:
        db.close()
    require(item is not None, 'Library absent in actual DB')
    source = 'Game.CityPushOrder(Players[0]:GetCityByID(1174),1,%d,false,false,true)' % item[0]
    observed = core.json('observe')
    choice_legal = core.json('legal_commands')
    for invalid in (source + ';error("abort staged answer")',
                    'pcall(function() Players[0]:ChangeGold(1) end);' + source):
        raw, error = lua_answer(core, invalid)
        require(raw is None and error and journal(directory) == before, 'aborted handler submitted a request')
        require(core.json('observe') == observed and core.json('legal_commands') == choice_legal, 'rollback changed live state/legal')
        receipts.append(dict(handler=invalid, error=error))
    rejected = core.json('submit', invalid_target(core.json('legal_commands')).encode('ascii'))
    require(rejected['status'] == 'rejected' and rejected['id'] == 4, 'mandatory answer refusal mismatch')
    unchanged(b, diff, directory, 'pre_command_4', 'step_4')
    publication('end_turn_interactive', 90000)
    raw, error = lua_answer(core, source)
    require(raw is not None, 'qualified production answer failed: ' + str(error))
    accepted = b.parse(raw)
    require(accepted['status'] == 'ok' and accepted['id'] == 5, 'staged production answer count/status mismatch')
    receipts.append(dict(handler=source, reply=accepted, before=artifacts(b, directory, 'pre_command_5'),
                         after=artifacts(b, directory, 'step_5')))
    final = core.json('end_turn_interactive', 90000)
    require(final['status'] == 'ok' and final['id'] == 5, 'choice continuation did not complete without another command')
    rows = [b.parse(line) for line in journal(directory)[len(before):].splitlines()]
    require(len(rows) == 2 and rows[1]['request'].split()[2:] == action['request'].split()[2:], 'choice journal changed')
    report['choice_final'] = final
    serials = sorted(int(path.stem.split('_')[-1]) for path in directory.glob('snap_choice_*.json'))
    require(serials == list(range(1, len(serials) + 1)), 'choice serial gap or duplicate')
    report['choice_audits'] = [artifacts(b, directory, 'choice_' + str(i)) for i in serials]


def run(b, plan, report, output, scenario):
    core = None
    inputs = []
    report.update(status='FAIL', scenario=scenario, pid=os.getpid(), owner_thread=threading.get_ident(),
                  resources=[], modules=[], close={}, resume={})
    original_cwd = Path.cwd()
    deferred = scenario != 'default'
    def gate(stage):
        row = dict(stage=stage, **b.windows_resources())
        report['resources'].append(row)
        b.resource_check(row)
    try:
        require(os.name == 'nt', 'Windows required')
        b.layout_check()
        docs, bundle, bundle_files, sources, inputs = b.input_set(plan)
        inputs += [report['plan'], b.pinned(plan['driver'])]
        report['inputs_before'], report['core_selection'] = inputs, docs['core_selection']
        b.exact(docs['expected_core_observation'], docs['expected_observation'], 'accepted observation artifacts')
        spec = importlib.util.spec_from_file_location('idle_audit_snapdiff', plan['snapdiff_module']['path'])
        diff = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(diff)
        directory, temporary = output / 'core', output / 'temp'
        directory.mkdir()
        temporary.mkdir()
        for key in list(os.environ):
            if key.upper().startswith(('CIV5_', 'FAKE_')) or (key.upper().startswith('CL') and key.upper().endswith('_ROOT')):
                del os.environ[key]
        os.environ.update(CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='1',
                          CIV5_ENGINE_MEMORY_LOG=str(output / 'engine-memory.jsonl'), TEMP=str(temporary), TMP=str(temporary))
        report['diagnostic_environment'] = {k: v for k, v in os.environ.items() if k.startswith('CIV5_')}
        os.chdir(output)
        gate('copy-and-DLL-load')
        for source, target in (('database', 'gameplay.db'), ('localization', 'localization.db')):
            shutil.copyfile(sources[source]['path'], output / target)
            b.pinned(dict(sources[source], path=str(output / target)))
        core = b.Core(bundle)
        _retained.append(core)
        bind(b, core)
        gate('open')
        values = [str(p).encode('mbcs', 'strict') for p in
                  (bundle, output / 'gameplay.db', output / 'localization.db', directory, sources['registry_identity']['path'])]
        options = b.Options(c.sizeof(b.Options), values[3], values[4])
        core.handle = core.dll.civ5core_open(*values[:3], c.byref(options))
        core.checked(core.handle)
        report['modules'].append(dict(stage='open', rows=b.module_inventory(bundle_files)))
        policy(b, core, deferred, report)
        core.checked(core.dll.civ5core_set_tutorial_settings(core.handle, sources['tutorial_settings']['path'].encode('mbcs', 'strict')))
        gate('load')
        core.checked(core.dll.civ5core_load_save(core.handle, sources['save']['path'].encode('mbcs', 'strict')))
        result = core.dll.civ5core_set_ui_idle_audit_deferred(core.handle, 0 if deferred else 1)
        error = core.error()
        require(result == 0 and 'before load' in error, 'after-load setter not refused')
        report['setter'].append(dict(stage='after-load', result=result, error=error))
        core.attach()
        report['loaded'] = dict(legal=core.json('legal_commands'), observation=core.json('observe'))
        require(report['loaded']['legal']['turn'] == 128 and report['loaded']['observation']['turn'] == 128, 'not T128')
        resume = b.Resume(core, docs['accepted_profile']['sv_resume_choices'], report['resume'])
        callback = b.PROGRESS(resume.progress)
        gate('resume')
        reply = core.json('end_turn', 90000, callback, None)
        require(resume.error is None, resume.error)
        require(reply['id'] == 3 and reply['status'] == 'ok' and reply['snapshot'] == 'snap_step_3.json', 'resume mismatch')
        require(len(report['resume']['responses']) == 2, 'nested response count changed')
        report['resume']['reply'] = reply
        resume.drain('drain_events', 'after-resume')
        legal, observation = core.json('legal_commands'), core.json('observe')
        b.exact(legal, docs['expected_legal'], 'READY legal')
        b.exact(observation, docs['expected_observation'], 'READY observe')
        require(diff.first_diff(b.read(directory / 'snap_step_3.json'), docs['expected_snapshot']) is None, 'READY snapshot changed')
        b.exact(b.read(directory / 'obs_step_3_p0.json'), observation, 'READY observation sidecar')
        report.update(ready=True, ready_legal=legal, ready_observation=observation)
        if deferred:
            report['resume_pre_audits'] = [artifacts(b, directory, 'pre_command_' + str(i)) for i in (1, 2, 3)]
        resume.drain('ui_drain_callbacks', 'initial')
        initial = core.json('ui_notifications')
        require(initial['native_updates'] == 0, 'initial update count changed')
        report['initial_cache'] = initial
        core.checked(core.dll.civ5core_ui_rebroadcast_notifications(core.handle))
        updates = report['updates'] = []
        for index in (1, 2, 3):
            gate('update-' + str(index))
            before = core.json('performance', 0)
            began = time.perf_counter_ns()
            core.checked(core.dll.civ5core_ui_update_notifications(core.handle))
            elapsed = time.perf_counter_ns() - began
            after = core.json('performance', 0)
            resume.drain('ui_drain_callbacks', 'update-' + str(index))
            resume.drain('drain_events', 'update-' + str(index))
            cache = core.json('ui_notifications')
            require(cache['native_updates'] == index, 'Update count changed')
            row = dict(index=index, before=before, after=after, delta=update_delta(b, before, after, elapsed, deferred), cache=cache)
            updates.append(row)
            path = directory / ('snap_ui_notifications_' + str(index) + '.json')
            if deferred:
                require(not path.exists(), 'deferred idle wrote a snapshot')
            else:
                require(diff.first_diff(b.read(path), docs['expected_snapshot']) is None, 'default idle snapshot changed')
                b.exact(b.read(directory / ('obs_ui_notifications_' + str(index) + '_p0.json')), observation, 'idle observe')
                row['artifacts'] = artifacts(b, directory, 'ui_notifications_' + str(index))
            b.write(output / 'receipt.json', report)
        expected = [] if deferred else sorted(prefix + 'ui_notifications_' + str(i) + suffix + '.json'
                   for i in (1, 2, 3) for prefix, suffix in (('snap_', ''), ('obs_', '_p0'), ('observation_audit_', '')))
        b.exact(sorted(p.name for p in directory.glob('*ui_notifications*')), expected, 'idle artifact inventory')
        report['final_legal'] = core.json('legal_commands')
        report['final_observation'] = core.json('observe')
        b.exact(report['final_legal'], legal, 'idle final legal')
        b.exact(report['final_observation'], observation, 'idle final observation')
        gate('scenario')
        report['scenario_started_after_updates'] = time.perf_counter_ns()
        exercise(b, core, output, scenario, report, diff)
        report['modules'].append(dict(stage='completed', rows=b.module_inventory(bundle_files)))
        report['status'] = 'PASS'
    except BaseException as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
    finally:
        if core is not None:
            try:
                old = core.handle
                core.close(report['close'])
                result = core.dll.civ5core_set_ui_idle_audit_deferred(old, 1)
                error = core.error()
                require(result == 0 and 'invalid or closed' in error, 'stale setter handle accepted')
                report['stale_setter'] = dict(result=result, error=error)
            except BaseException as error:
                report['status'], report['close']['error'] = 'FAIL', str(error)
        try:
            report['inputs_after'] = [b.pinned(row) for row in inputs]
        except BaseException as error:
            report['status'], report['input_recheck_error'] = 'FAIL', str(error)
        if report['close'].get('lua_closed') is not True or report['close'].get('core_return') != 1:
            report['status'] = 'FAIL'
        os.chdir(original_cwd)
        b.write(output / 'receipt.json', report)
    return 0 if report['status'] == 'PASS' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True)
    parser.add_argument('--plan-sha256', required=True)
    args = parser.parse_args()
    require(hashlib.sha256(Path(args.plan).read_bytes()).hexdigest() == args.plan_sha256, 'plan hash mismatch')
    plan = json.loads(Path(args.plan).read_text(encoding='utf-8-sig'))
    b = load_worker(plan['worker'])
    plan_pin = b.pinned(dict(path=args.plan, sha256=args.plan_sha256))
    b.pinned(plan['driver'])
    require(b.no_redirect(plan['driver']['path']) == Path(__file__).resolve(), 'driver path mismatch')
    require(plan.get('version') == 1 and plan.get('scenario') in SCENARIOS, 'unknown plan/scenario')
    output = b.fresh_output(plan['output_root'], plan['output_parent'])
    if plan['scenario'] != 'generation':
        return run(b, plan, dict(plan=plan_pin), output, plan['scenario'])
    # Same process/module, fresh output/DBs: a second generation must default off.
    reports = []
    for scenario in ('deferred', 'default'):
        directory = output / scenario
        directory.mkdir()
        report = dict(plan=plan_pin)
        reports.append(report)
        if run(b, plan, report, directory, scenario):
            b.write(output / 'receipt.json', dict(status='FAIL', generations=reports))
            return 1
    b.write(output / 'receipt.json', dict(status='PASS', generations=reports))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps(dict(status='FAIL', error=str(error))), file=sys.stderr)
        sys.exit(1)
