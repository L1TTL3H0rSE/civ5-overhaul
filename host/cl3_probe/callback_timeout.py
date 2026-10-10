"""Overrun the final native completion callback and require a failed turn reply."""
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
    choose, count_events, diplomacy_answer, encoded, info, is_x64, private_bytes,
    registry, require, write)


def overrun_result(reply, progress, wait, timeout_ms):
    require(reply['status'] == 'error' and isinstance(reply.get('error'), str)
            and 'deadline' in reply['error'], 'callback overrun did not produce a structured deadline error')
    statuses = [row['status'] for row in progress]
    require(statuses and statuses[0] == 'running' and statuses[-2:] == ['completed', 'incomplete']
            and statuses.count('completed') == 1, 'final callback must report completed then incomplete')
    completed, incomplete = progress[-2:]
    require(completed['turn'] == completed['start_turn'] + 1 and incomplete['turn'] == completed['turn'],
            'overrun did not occur at the completed human turn')
    require(completed['elapsed_ms'] < timeout_ms and wait is not None
            and wait['estimated_return_elapsed_ms'] >= timeout_ms + 50,
            'final callback did not cross the requested deadline')


def exercise(bundle, out, mods, report, timeout_ms):
    core = Core(bundle, out)
    events = dict(total=0, first_sequence=1, last_sequence=0, by_kind=Counter(), by_name=Counter(), order='PASS')
    event_file = out / 'events.jsonl'
    event_file.touch()
    report.update(pid=os.getpid(), caller_thread=threading.get_native_id(), commands=[], progress=[],
                  callback_errors=[], pending_dialogs=[], callback_wait=None)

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
        entered = time.perf_counter()
        try:
            require(threading.get_native_id() == report['caller_thread'], 'progress changed caller thread')
            row = json.loads(payload)
            report['progress'].append(row)
            drain()
            if row['status'] == 'pending':
                observation, legal = core.json('observe'), core.json('legal_commands')
                require(legal == row['legal'], 'pending legal query differs from callback')
                action = diplomacy_answer(legal, observation)
                answer = core.json('submit', action['request'].encode('ascii'))
                report['pending_dialogs'].append(dict(request=action['request'], reply=answer))
                require(answer['status'] == 'ok' and answer['id'] == legal['next_sequence'],
                        'explicit offered diplomacy answer failed')
            elif row['status'] == 'completed':
                require(report['callback_wait'] is None, 'duplicate completion callback')
                require(row['elapsed_ms'] < timeout_ms, 'deadline expired before the final callback')
                until = entered + (timeout_ms - row['elapsed_ms'] + 75) / 1000
                time.sleep(max(0, until - time.perf_counter()))
                seconds = time.perf_counter() - entered
                report['callback_wait'] = dict(seconds=seconds,
                    estimated_return_elapsed_ms=row['elapsed_ms'] + seconds * 1000)
        except Exception as error:
            report['callback_errors'].append(str(error))

    callback = PROGRESS(progress)
    try:
        report['load'] = core.open(out / 'core', WORK / SAVE, mods)
        observation = core.json('observe')
        require(observation['turn'] == 128 and observation['viewer']['can_issue_commands'], 'T128 human control required')
        drain()
        for _ in range(256):
            observation, legal = core.json('observe'), core.json('legal_commands')
            action = next((row for row in legal['commands'] if row['type'] == 'end_turn'), None)
            if action is not None:
                break
            action = choose(legal, observation, True, True)
            require(action is not None, 'no legal preparation for callback deadline test')
            reply = core.json('submit', action['request'].encode('ascii'))
            report['commands'].append(dict(request=action['request'], reply=reply))
            require(reply['status'] == 'ok', 'callback deadline preparation failed')
        else:
            raise ValueError('callback deadline preparation exceeded 256 legal commands')
        drain()
        started = time.perf_counter()
        reply = core.json('end_turn', timeout_ms, callback, None)
        report['turn'] = dict(request=action['request'], reply=reply, seconds=time.perf_counter() - started)
        require(not report['callback_errors'], '; '.join(report['callback_errors']))
        overrun_result(reply, report['progress'], report['callback_wait'], timeout_ms)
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
        report['events'] = dict(events, artifact=info(event_file))
        report['private_failed_bytes'] = private_bytes()
        core.close()
        report['close_after_failure'] = 'PASS'
    finally:
        core.close()
        report['private_final_bytes'] = private_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=ROOT / 'host/out/x64-43')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--timeout-ms', type=int, default=59000)
    args = parser.parse_args()
    bundle, out = args.bundle.resolve(), args.out.resolve()
    require(os.name == 'nt' and c.sizeof(c.c_void_p) == 8, 'Windows x64 Python required')
    require(1000 <= args.timeout_ms <= 59000, 'probe timeout must be 1000..59000 ms, keeping callback waits below 60 seconds')
    require(WORK.resolve() in out.parents and not out.exists(), 'output must be new under host/work/cl3')
    require(ROOT in bundle.parents, 'bundle must be private to this worktree')
    require(all(is_x64(bundle / name) for name in ('civ5core64.dll', 'CvGameCore_Expansion2.dll')), 'x64 core required')
    inputs = [info(WORK / name) for name in (SAVE, 'modded.db', 'localization.db')]
    require(inputs[0]['sha256'] == SAVE_SHA, 'owner T128 copy hash differs')
    out.mkdir(parents=True)
    mods = out / 'mods.json'
    write(mods, registry(WORK / SAVE))
    os.environ.update(ENVIRONMENT)
    report = dict(status='RUNNING', timeout_ms=args.timeout_ms, inputs_before=inputs, environment=ENVIRONMENT,
                  binaries=[info(path) for path in sorted(bundle.glob('*.dll'))],
                  diplomacy_policy='Decline offered friendship; otherwise select the offered Back, Sorry, or refusal button.',
                  limits=['The final completed notification describes native state, not the final ABI outcome.',
                          'The callback deliberately waits until the cooperative deadline plus 75 ms; no state rollback is expected.'])
    write(out / 'callback-timeout.json', report)
    started, previous_directory = time.perf_counter(), Path.cwd()
    os.chdir(out)
    try:
        exercise(bundle, out, mods, report, args.timeout_ms)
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
        write(out / 'callback-timeout.json', report)
    print(report['status'], round(report['seconds'], 3), report.get('error', ''), flush=True)
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
