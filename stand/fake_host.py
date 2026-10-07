"""FAKE HOST - tests the runner, not VP. No game code runs here.

Takes civ5host.exe's command line and imitates its result.json / exit code patterns (host/CONTRACT.md) so that
stand/test_stand.py can check the runner's verdicts. Behaviour from env FAKE_HOST:
  pass          every stage of the mode passes, exit 0 (load/new write snap_initial.json and snap_final.json)
  fail          the second stage (init in init mode) fails, teardown runs, exit 2
  crash         result.json left with init 'running', exit 0xC0000005
  hang          spawns a child process, writes fake_pids.json, sleeps forever
  inconsistent  status pass, exit 2
  random        like pass, but the snapshot differs on every run"""
import ctypes
import json
import os
import random
import subprocess
import sys
import time

STAGES = ('init', 'create', 'load', 'validate', 'command', 'turn', 'snapshot', 'teardown')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    print('FAKE HOST — tests the runner, not VP', flush=True)
    args = {k[2:]: v for k, v in zip(sys.argv[1::2], sys.argv[2::2])}
    behaviour = os.environ.get('FAKE_HOST', 'pass')
    for key in ('dll', 'db', 'text', 'save', 'map'):           # like the host: a missing input is exit 3 before any stage
        if key in args and not os.path.isfile(args[key]):
            print(f'missing input --{key} {args[key]}')
            return 3
    out, mode, turns = args['out'], args['mode'], int(args.get('turns', 0))
    plan = ['init'] if mode == 'init' else \
        ['init', 'load' if mode == 'load' else 'create', 'validate'] + (['command', 'turn'] if turns else []) + ['snapshot']
    res = {'mode': mode, 'status': 'running', 'stages': dict.fromkeys(STAGES, 'skipped'), 'error': None, 'asserts': [],
           'unsupported_calls': {}, 'engine_calls': {}, 'injected': args.get('inject'), 'game': {'turn': -1, 'players_alive': -1},
           'snapshots': [], 'inputs': {}, 'elapsed_ms': 0, 'fake': True}

    def write():
        with open(os.path.join(out, 'result.json.tmp'), 'w') as f:
            json.dump(res, f)
        os.replace(os.path.join(out, 'result.json.tmp'), os.path.join(out, 'result.json'))

    write()
    for stage in plan:
        res['stages'][stage] = 'running'
        write()
        if behaviour == 'crash':
            ctypes.windll.kernel32.ExitProcess(ctypes.c_uint(0xC0000005))
        if behaviour == 'hang':
            child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(3600)'])
            with open(os.path.join(out, 'fake_pids.json'), 'w') as f:
                json.dump({'host': os.getpid(), 'child': child.pid}, f)
            while True:
                time.sleep(1)
        if behaviour == 'fail' and stage == plan[min(1, len(plan) - 1)]:
            res['stages'][stage], res['status'] = 'fail', 'fail'
            res['error'] = {'stage': stage, 'message': 'fake failure'}
            break
        if stage in ('validate', 'command', 'snapshot'):      # the contract's snapshot names, as the real host writes them
            name = {'validate': 'snap_initial.json', 'command': 'snap_after_command.json', 'snapshot': 'snap_final.json'}[stage]
            x = random.SystemRandom().getrandbits(32) if behaviour == 'random' else 5
            with open(os.path.join(out, name), 'w') as f:
                json.dump({'turn': turns, 'players': [{'id': 0, 'units': [{'id': 1, 'x': x, 'y': 4}]}]}, f, sort_keys=True)
            res['snapshots'].append(name)
        res['stages'][stage] = 'pass'
    res['stages']['teardown'] = 'pass'
    if res['status'] == 'running':
        res['status'] = 'pass'
    write()
    return 2 if behaviour == 'inconsistent' or res['status'] != 'pass' else 0


if __name__ == '__main__':
    sys.exit(main())
