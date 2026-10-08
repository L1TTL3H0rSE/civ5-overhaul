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
    for key in ('dll', 'db', 'text', 'save', 'map', 'actions'):           # like the host: a missing input is exit 3 before any stage
        if key in args and not os.path.isfile(args[key]):
            print(f'missing input --{key} {args[key]}')
            return 3
    out, mode, turns = args['out'], args['mode'], int(args.get('turns', 0))
    actions = []
    if 'actions' in args:
        with open(args['actions'], encoding='ascii') as f:
            for line in f:
                seq, turn, phase, player, unit, kind, x, y, checkpoint = line.split()
                params = {'x': int(x), 'y': int(y)} if kind == 'move' else {'name': checkpoint} if kind == 'checkpoint' else {}
                actions.append(dict(seq=int(seq), turn=int(turn), phase=phase, player=int(player), unit=int(unit), type=kind, params=params))
    plan = ['init'] if mode == 'init' else \
        ['init', 'load' if mode == 'load' else 'create', 'validate'] + (['command', 'turn'] if turns else []) + ['snapshot']
    if actions:
        plan = ['init', 'load' if mode == 'load' else 'create', 'validate', 'command'] + (['turn'] if any(c['type'] == 'end_turn' for c in actions) else []) + ['snapshot']
    res = {'mode': mode, 'status': 'running', 'stages': dict.fromkeys(STAGES, 'skipped'), 'error': None, 'asserts': [],
           'unsupported_calls': {}, 'engine_calls': {}, 'injected': args.get('inject'), 'game': {'turn': -1, 'players_alive': -1},
           'snapshots': [], 'inputs': {}, 'elapsed_ms': 0, 'fake': True}

    def write():
        with open(os.path.join(out, 'result.json.tmp'), 'w') as f:
            json.dump(res, f)
        os.replace(os.path.join(out, 'result.json.tmp'), os.path.join(out, 'result.json'))

    current_turn, current_x = 0, 5

    def snapshot(name):
        x = random.SystemRandom().getrandbits(32) if behaviour == 'random' else current_x
        data = {'version': 2, 'turn': current_turn if actions else turns, 'active_player': 0, 'players': [{'id': 0, 'units': [{'id': 1001, 'x': x, 'y': 4}]}],
                'map': {'w': 16, 'h': 10, 'owned': 0, 'plots_hash': '0'},      # constant sections so pins can be made/checked on the fake
                'diagnostics': {'rng': {'sync': {'seed': '12345'}}, 'economy': {'version': 1, 'players': []}, 'work': {'version': 1, 'plots': []},
                                'combat': {'version': 1, 'events': []}, 'city_health': {'version': 1, 'cities': [], 'changes': []},
                                'coverage': {'observed': ['turn', 'players', 'diagnostics.rng.sync.seed'], 'missing': {}}}}
        if behaviour == 'missing_field':
            del data['diagnostics']['rng']['sync']['seed']
        with open(os.path.join(out, name), 'w') as f:
            json.dump(data, f, sort_keys=True)
        res['snapshots'].append(name)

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
        if stage == 'command' and actions:
            with open(os.path.join(out, 'commands.jsonl'), 'w') as journal:
                for c in actions:
                    if c['type'] in ('move', 'skip') and c['unit'] not in (1001, 1002, 1003):
                        res['stages'][stage], res['status'] = 'fail', 'fail'
                        res['error'] = {'stage': stage, 'message': 'unknown unit ID; no substitution'}
                        break
                    if c['turn'] != current_turn or behaviour == 'inapplicable':
                        res['stages'][stage], res['status'] = 'fail', 'fail'
                        res['error'] = {'stage': stage, 'message': 'command inapplicable at current phase/turn'}
                        break
                    if behaviour != 'bad_journal':
                        journal.write(json.dumps(c) + '\n')
                    if c['type'] == 'move':
                        current_x = c['params']['x']
                    elif c['type'] == 'end_turn':
                        current_turn += 1
                    elif c['type'] == 'checkpoint':
                        snapshot(f'snap_{c["params"]["name"]}.json')
            if res['status'] == 'fail':
                break
        elif stage in ('validate', 'command', 'snapshot'):      # the contract's snapshot names, as the real host writes them
            name = {'validate': 'snap_initial.json', 'command': 'snap_after_command.json', 'snapshot': 'snap_final.json'}[stage]
            snapshot(name)
        res['stages'][stage] = 'pass'
    res['stages']['teardown'] = 'pass'
    if res['status'] == 'running':
        res['status'] = 'pass'
    write()
    return 2 if behaviour == 'inconsistent' or res['status'] != 'pass' else 0


if __name__ == '__main__':
    sys.exit(main())
