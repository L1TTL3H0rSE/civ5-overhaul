"""Protocol-only fake. Never imports or starts the game or its DLL."""
import copy
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
out = Path(args['--out'])
fault = os.environ.get('SESSION_FAULT', 'pass')
assert args['--session'] == 'stdio' and args['--command'] == 'none'
state = {'version': 2, 'turn': 0, 'active_player': 0, 'players': [
    {'id': 0, 'human': True, 'alive': True, 'turn_active': True, 'units': [
        {'id': 1001, 'x': 3, 'y': 4, 'moves': 120},
        {'id': 1002, 'x': 3, 'y': 4, 'moves': 120}]}]}
phase = 'initial'


def emit(seq, status, name, error=None):
    data = copy.deepcopy(state)
    if fault == 'snapshot_version':
        data['version'] = 1
    if fault == 'snapshot_turn':
        data['turn'] += 1
    if fault == 'snapshot_player':
        data['active_player'] = 1
    if fault != 'missing_snapshot':
        (out / name).write_text(json.dumps(data), encoding='utf-8')
    response = dict(version=1, id=seq, status=status, pid=os.getpid(), turn=state['turn'],
                    active_player=0, phase=phase, snapshot=name, error=error)
    if fault == 'wrong_id': response['id'] += 1
    if fault == 'wrong_pid': response['pid'] += 1
    if fault == 'wrong_version': response['version'] = 2
    if fault == 'unknown_status': response['status'] = 'done'
    if fault == 'unknown_field': response['unexpected'] = 1
    if fault == 'missing_field': del response['error']
    if fault == 'wrong_path': response['snapshot'] = '../' + name
    if fault == 'wrong_phase': response['phase'] = 'human_active'
    line = json.dumps(response)
    if fault == 'duplicate_field': line = line[:-1] + ', "id": 0}'
    if fault == 'invalid_json': line = '{bad json}'
    if fault == 'oversized': line = 'x' * 65537
    if fault == 'truncated':
        sys.stdout.write(line)
        sys.stdout.flush()
        sys.exit(0)
    print(line, flush=True)


if fault in ('hang', 'parent_death'):
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])
    (out / 'fake_pids.json').write_text(json.dumps([os.getpid(), child.pid]))
    time.sleep(120)
    sys.exit(2)
if fault == 'crash': sys.exit(7)
if fault == 'startup_error':
    print(json.dumps(dict(version=1, id=0, status='error', pid=os.getpid(), turn=-1,
                         active_player=-1, phase='unavailable', snapshot=None, error='startup failed')), flush=True)
    sys.exit(2)
if fault == 'missing_unit': state['players'][0]['units'].pop()
if fault == 'inactive': state['players'][0]['turn_active'] = False
emit(0, 'ready', 'snap_initial.json')
if fault == 'write_blocked':
    # Spoof acknowledgments without consuming stdin: the client must bound writes too.
    for seq in range(1, 10001):
        emit(seq, 'ok', f'snap_step_{seq}.json')
    time.sleep(120)
for request in sys.stdin:
    with (out / 'received.jsonl').open('a') as journal:
        journal.write(json.dumps(request.strip()) + '\n')
    tokens = request.split()
    seq = int(tokens[1])
    if tokens[2] == 'close':
        result = dict(status='pass', stages={'teardown': 'pass'}, error=None)
        if fault == 'bad_result': result['status'] = 'fail'
        if fault != 'missing_result':
            (out / 'result.json').write_text(json.dumps(result))
        emit(seq, 'closed', 'snap_final.json')
        if fault == 'extra_response': emit(seq, 'closed', 'snap_final.json')
        sys.exit(7 if fault == 'exit_nonzero' else 0)
    _, _, turn, request_phase, player, unit, kind, x, y, checkpoint = tokens
    assert int(turn) == state['turn'] and int(player) == state['active_player']
    # The driver must wait for this response before supplying another request.
    if os.name == 'nt':
        import msvcrt
        available = ctypes.c_ulong()
        kernel = ctypes.windll.kernel32
        kernel.PeekNamedPipe.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
                                        ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong), ctypes.c_void_p]
        assert kernel.PeekNamedPipe(msvcrt.get_osfhandle(sys.stdin.fileno()), None, 0, None,
                                    ctypes.byref(available), None)
        assert available.value == 0, 'driver pipelined commands before acknowledgment'
    if fault == 'rejected':
        emit(seq, 'rejected', f'snap_step_{seq}.json', 'not applicable')
        continue
    if fault == 'step_timeout': time.sleep(120)
    phase = request_phase
    units = state['players'][0]['units']
    if kind == 'move':
        target = next(u for u in units if u['id'] == int(unit))
        if fault != 'no_move': target.update(x=int(x), y=int(y))
        if fault != 'no_spend': target['moves'] -= 60
    elif kind == 'skip':
        next(u for u in units if u['id'] == int(unit))['moves'] = 0
    elif kind == 'end_turn':
        if fault != 'no_turn': state['turn'] += 1
        if fault == 'double_turn': state['turn'] += 1
        if fault != 'no_restore':
            for u in units: u['moves'] = 120
    if fault == 'unit_disappeared' and kind == 'move': units.pop()
    emit(seq, 'ok', f'snap_step_{seq}.json')
sys.exit(2)
