"""Native one-millisecond turn deadline, failed-core guards and same-process recovery."""
import argparse
from collections import Counter
import ctypes as c
import json
import os
from pathlib import Path
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'stand')]
from host.cl3_probe.run import (Core, ENVIRONMENT, PROGRESS, SAVE, SAVE_SHA, WORK,
    choose, count_events, encoded, info, is_x64, private_bytes, registry, require, write)


def timeout_result(reply, progress):
    require(reply['status'] == 'error', 'deadline did not produce a structured error')
    require(isinstance(reply.get('error'), str) and any(text in reply['error'] for text in ('deadline', 'did not complete')),
            'error did not identify deadline or incomplete turn')
    require(progress and progress[0]['status'] == 'running' and progress[-1]['status'] == 'incomplete',
            'deadline did not report running then incomplete progress')
    require(not any(row['status'] == 'completed' for row in progress), 'deadline also reported a completed turn')


def exercise(bundle, out, mods, report):
    core = Core(bundle, out)
    events = dict(total=0, first_sequence=1, last_sequence=0, by_kind=Counter(), by_name=Counter(), order='PASS')
    event_file = out / 'events.jsonl'
    event_file.touch()
    report.update(pid=os.getpid(), caller_thread=threading.get_native_id(), commands=[], progress=[], callback_errors=[])

    def drain():
        while True:
            chunk = core.json('drain_events')
            require(isinstance(chunk, list) and len(chunk) <= 4096, 'event drain shape/bound mismatch')
            if not chunk:
                return
            count_events(events, chunk)
            with event_file.open('a', encoding='utf-8') as stream:
                for row in chunk:
                    stream.write(json.dumps(row) + '\n')

    def progress(_, payload):
        try:
            require(threading.get_native_id() == report['caller_thread'], 'deadline progress changed caller thread')
            report['progress'].append(json.loads(payload))
            drain()
        except Exception as error:
            report['callback_errors'].append(str(error))

    callback = PROGRESS(progress)
    try:
        report['load'] = core.open(out / 'core', WORK / SAVE, mods)
        initial = core.json('observe')
        require(initial['turn'] == 128 and initial['viewer']['can_issue_commands'], 'T128 human control required')
        drain()
        for _ in range(256):
            observation = core.json('observe')
            legal = core.json('legal_commands')
            action = next((row for row in legal['commands'] if row['type'] == 'end_turn'), None)
            if action is not None:
                break
            action = choose(legal, observation, True, True)
            require(action is not None, 'no legal preparation for deadline test')
            reply = core.json('submit', action['request'].encode('ascii'))
            report['commands'].append(dict(request=action['request'], reply=reply))
            require(reply['status'] == 'ok', 'deadline preparation command failed')
        else:
            raise ValueError('deadline preparation exceeded 256 legal commands')
        drain()
        report['events_before_turn'] = events['total']
        started = time.perf_counter()
        reply = core.json('end_turn', 1, callback, None)
        report['timeout'] = dict(request=action['request'], timeout_ms=1, seconds=time.perf_counter() - started, reply=reply)
        require(not report['callback_errors'], '; '.join(report['callback_errors']))
        timeout_result(reply, report['progress'])
        report['guards'] = {}
        for name, arguments in (('observe', ()), ('legal_commands', ()),
                                ('submit', (action['request'].encode('ascii'),)),
                                ('save', (encoded(out / 'must-not-exist.c5rt'),))):
            value = getattr(core.dll, 'civ5core_' + name)(core.handle, *arguments)
            error = (core.dll.civ5core_last_error() or b'').decode('utf-8', 'replace')
            require((value == 0 if name == 'save' else value is None) and 'healthy loaded core' in error,
                    name + ' did not refuse the failed core')
            report['guards'][name] = dict(status='PASS', error=error)
        require(not (out / 'must-not-exist.c5rt').exists(), 'failed-core save created a file')
        drain()
        report['events'] = dict(events, during_or_after_turn=events['total'] - report['events_before_turn'], artifact=info(event_file))
        report['private_failed_bytes'] = private_bytes()
        stale = core.handle
        core.close()
        report['close_after_failure'] = 'PASS'
        report['recovery'] = core.open(out / 'recovery', WORK / SAVE, mods)
        require(core.handle != stale, 'fresh core reused failed generation')
        require(core.json('observe') == initial, 'fresh recovery differs from original loaded observation')
        require(core.json('legal_commands')['commands'], 'fresh recovery still refuses commands')
        require(core.dll.civ5core_observe(stale) is None, 'failed generation rebound after recovery')
        report['recovery'].update(status='PASS', observation_equal=True, old_handle_refused=True)
        core.close()
    finally:
        core.close()
        report['private_final_bytes'] = private_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=ROOT / 'host/out/x64-43')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    bundle, out = args.bundle.resolve(), args.out.resolve()
    require(os.name == 'nt' and c.sizeof(c.c_void_p) == 8, 'Windows x64 Python required')
    require(WORK.resolve() in out.parents and not out.exists(), 'output must be new under host/work/cl3')
    require((ROOT/'host/out').resolve() in bundle.parents, 'bundle must be private to this worktree')
    require(all(is_x64(bundle / name) for name in ('civ5core64.dll', 'CvGameCore_Expansion2.dll')), 'x64 core required')
    inputs = [info(WORK / name) for name in (SAVE, 'modded.db', 'localization.db')]
    require(inputs[0]['sha256'] == SAVE_SHA, 'owner T128 copy hash differs')
    out.mkdir(parents=True)
    mods = out / 'mods.json'
    write(mods, registry(WORK / SAVE))
    os.environ.update(ENVIRONMENT)
    report = dict(status='RUNNING', inputs_before=inputs, environment=ENVIRONMENT,
                  binaries=[info(path) for path in sorted(bundle.glob('*.dll'))],
                  limits=['One native frame or callback is not preempted; one millisecond is a cooperative deadline.',
                          'A partial turn is discarded; no continuation of the failed generation is attempted.'])
    write(out / 'timeout.json', report)
    started = time.perf_counter()
    previous_directory = Path.cwd()
    os.chdir(out)
    try:
        exercise(bundle, out, mods, report)
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAIL', error=f'{type(error).__name__}: {error}')
    finally:
        os.chdir(previous_directory)
        report.update(seconds=time.perf_counter() - started, inputs_after=[info(row['path']) for row in inputs],
                      binaries_after=[info(row['path']) for row in report['binaries']])
        if report['inputs_after'] != inputs or report['binaries_after'] != report['binaries']:
            report.update(status='FAIL', preservation_error='source inputs or binaries changed')
        gate = out / 'memory-gates.jsonl'
        report['memory_gates'] = [json.loads(line) for line in gate.read_text().splitlines()] if gate.exists() else []
        write(out / 'timeout.json', report)
    print(report['status'], round(report['seconds'], 3), report.get('error', ''), flush=True)
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
