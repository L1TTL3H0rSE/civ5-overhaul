"""B1 boundary qualification, currently BLOCKED before the first agent action.

The supplied Rust session consumes a complete action file before creating its host.
Use the existing stand for a checkpoint-only bootstrap; never replay a guessed prefix,
edit a live action file, or connect Python to the host to simulate an interactive API.
"""
import argparse
from contextlib import contextmanager
import csv
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
import run as stand
if __package__:
    from . import agent
else:
    import agent

DLL = Path(r'C:\Dev\_Personal\_Mods\civ5-vp-runtime\clang-output\Release\CvGameCore_Expansion2.dll')
TRANSPORT_GAP = 'R-B1-01: Rust session has no external observe/act input; --actions is read before host spawn'


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def process_is_x64(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x1000, False, int(pid))
    if not handle:
        return False  # Unknown architecture fails closed until the next tasklist.
    process_machine, native_machine = ctypes.c_ushort(), ctypes.c_ushort()
    try:
        ok = kernel.IsWow64Process2(ctypes.c_void_p(handle), ctypes.byref(process_machine), ctypes.byref(native_machine))
        return bool(ok and process_machine.value == 0 and native_machine.value == 0x8664)
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


def process_blockers(rows, is_x64=process_is_x64):
    result = []
    for row in rows:
        if len(row) < 2:
            continue
        name = row[0].lower()
        if name in ('civilizationv_dx11.exe', 'civilizationv.exe', 'civ5-runtime.exe') or (
                name == 'civ5host.exe' and not is_x64(row[1])):
            result.append(row[:2])
    return result


@contextmanager
def x86_slot(log_path):
    """Serialize B1 invocations and wait for the game/other x86 sessions, never stop them."""
    if os.name != 'nt':
        raise RuntimeError('real B1 qualification requires Windows')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel.CreateMutexW(None, False, 'Global\\Civ5.B1.x86')
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    acquired = False
    try:
        while True:
            wait = kernel.WaitForSingleObject(ctypes.c_void_p(handle), 1000)
            if wait in (0, 0x80):
                acquired = True
                break
            if wait != 0x102:
                raise ctypes.WinError(ctypes.get_last_error())
        while True:
            listing = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True,
                                     text=True, check=True, timeout=15)
            rows = list(csv.reader(io.StringIO(listing.stdout)))
            if not rows or not any(len(row) >= 2 and row[1].isdigit() for row in rows):
                raise RuntimeError('tasklist returned no parseable process inventory')
            blockers = process_blockers(rows)
            with log_path.open('a', encoding='utf-8') as log:
                log.write(json.dumps(dict(utc=time.time(), blockers=blockers,
                    engines=[r[:2] for r in rows if r and r[0].lower().startswith(('civ5', 'civilizationv'))])) + '\n')
            if not blockers:
                break
            print(f'Waiting for game/x86 slot: {blockers}', flush=True)
            time.sleep(5)
        yield
    finally:
        if acquired:
            kernel.ReleaseMutex(ctypes.c_void_p(handle))
        kernel.CloseHandle(ctypes.c_void_p(handle))


def call_agent(obs):
    payload = agent.request_bytes(obs)  # Validate BEFORE any bytes reach the subprocess.
    env = {k: v for k, v in os.environ.items() if k.upper() in ('SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP')}
    with tempfile.TemporaryDirectory(prefix='civ5-b1-agent-') as cwd:
        completed = subprocess.run([sys.executable, '-I', str(HERE / 'agent.py')], input=payload,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env,
                                   check=True, timeout=10)
    response = json.loads(completed.stdout, object_pairs_hook=agent.unique_object)
    if set(response) != {'command', 'reason'}:
        raise ValueError('invalid agent response envelope')
    return response, payload


def stop_before_action(obs, response, *, turns, commands, n, k, refused=()):
    """The controller owns limits and refusal policy, never invents agent actions."""
    if turns >= n:
        return 'turn_limit', 'N reached'
    if commands >= k:
        return 'stuck', 'K commands per turn reached'
    if response['command'] is None:
        return 'stuck', response['reason']
    command = response['command']
    encoded = json.dumps(command, sort_keys=True)
    digest = hashlib.sha256(json.dumps(obs, sort_keys=True).encode()).hexdigest()
    if (digest, encoded) in refused:
        return 'stuck', 'same refused command and unchanged observation'
    if refused:
        return 'stuck', 'refusal policy: end episode on first host refusal'
    if command['type'] == 'end_turn' and agent.mandatory(obs):
        return 'stuck', '; '.join(agent.mandatory(obs))
    return 'stuck', TRANSPORT_GAP


def count_refusals(out):
    reasons = {}
    for journal in out.glob('sessions/*/protocol.jsonl'):
        for line in journal.read_text(encoding='utf-8').splitlines():
            event = json.loads(line, object_pairs_hook=agent.unique_object)
            if event['direction'] == 'response':
                ack = json.loads(event['line'], object_pairs_hook=agent.unique_object)
                if ack['status'] == 'rejected':
                    reason = ack['error']
                    reasons[reason] = reasons.get(reason, 0) + 1
    return reasons


def run_episode(name, n=30, k=12):
    if not re.fullmatch('[a-z0-9_-]+', name) or n < 1 or k < 1:
        raise ValueError('episode name and positive N/K required')
    out = HERE / name
    out.mkdir()  # Refuse stale episodes, never overwrite their evidence.
    result = dict(version=1, status='BLOCKED', end_reason='error', detail=None,
                  limits=dict(turns=n, commands_per_turn=k), turns_completed=0, agent_commands_dispatched=0,
                  refused_commands=0, refused_by_reason={}, agent_decisions=0, acceptance_30_turns=False)
    write_json(out / 'result.json', dict(result, detail='episode not completed'))
    (out / 'steps.jsonl').touch()
    (out / 'latency.jsonl').touch()
    try:
        # Inherit the exact data/DLL/map pins; use no gameplay actions from this scenario.
        source = ROOT / 'stand/scenarios/tiny_map_policy_completion_plot_init.json'
        experiment = stand.read_experiment(source)
        experiment.update(name='b1_bootstrap', actions=[dict(seq=1, turn=0, phase='initial', player=0,
            unit=-1, type='checkpoint', params=dict(name='b1_ready'))],
            conformance=dict(required=False, checkpoints=['b1_ready'], required_fields=['version', 'turn']))
        experiment['fixture']['path'] = str(ROOT / 'host/fixtures/tiny_map.lua')
        experiment_path = out / 'bootstrap.json'
        write_json(experiment_path, experiment)
        args = stand.parse(['--experiment', str(experiment_path), '--dll', str(DLL),
            '--session-client', str(ROOT / 'runtime/target/debug/civ5-runtime.exe'),
            '--runs-dir', str(out / 'sessions'), '--observe-players', '0,1'])
        stand.prepare_experiment(args)
        versions = {key: stand.file_info(path) for key, path in dict(host=args.host, dll=args.dll,
            db=args.db_source, localization=args.text_source, fixture=args.map, rust=args.session_client,
            agent=HERE / 'agent.py', controller=HERE / 'run_episode.py',
            runtime_source=ROOT / 'runtime/src/main.rs', observation_source=ROOT / 'runtime/src/observation.rs').items()}
        environment = dict(version=1, git=stand.git_state(), inputs=versions, protocol='session-stdio-v1',
                           observation='player_v1', player=0, observe_players=[0, 1], seed=args.seed,
                           python=sys.version, downloads=[], limits=result['limits'])
        write_json(out / 'environment.json', environment)
        result['environment'] = 'environment.json'
        records = []
        for repetition in range(1, args.repeat + 1):
            with x86_slot(out / 'process-gate.jsonl'):
                records.append(stand.run_once(args, repetition, 'bootstrap', environment['git'], stand.build_defines()))
            if records[-1]['verdict'] != 'PASS':
                raise RuntimeError(f"bootstrap failed: {records[-1]['why']}")
        dirs = [r['run_dir'] for r in records]
        _, differences = stand.compare_snapshots(dirs)
        differences += stand.compare_observations(dirs, [0, 1])
        if differences:
            raise RuntimeError(f'bootstrap repeatability failed: {differences}')
        write_json(out / 'bootstrap-results.json', dict(records=records, differences=differences,
                   scope='checkpoint-only initialization, not agent gameplay'))
        result['bootstrap'] = 'bootstrap-results.json'
        initial = Path(dirs[0]) / 'obs_initial_p0.json'
        obs = json.loads(initial.read_text(encoding='utf-8'), object_pairs_hook=agent.unique_object)
        started = time.perf_counter()
        response, payload, input_blocker = None, None, None
        try:
            response, payload = call_agent(obs)
        except agent.BoundaryBlocked as error:
            input_blocker = str(error)
        latency = time.perf_counter() - started
        if payload is not None:
            (out / 'agent-input.json').write_bytes(payload)
            result['agent_decisions'] = 1
            result['end_reason'], result['detail'] = stop_before_action(obs, response, turns=0, commands=0, n=n, k=k)
        else:
            result.update(end_reason='stuck', detail=input_blocker)
        result['transport_blocker'] = TRANSPORT_GAP
        record = dict(step=1, turn=obs['turn'], observation=dict(path=initial.relative_to(out).as_posix(),
                      sha256=stand.sha256(initial)),
                      agent_input_sha256=hashlib.sha256(payload).hexdigest() if payload else None,
                      input_blocker=input_blocker,
                      agent_response=response, command=None,
                      host_result=dict(status='not_dispatched', reason=TRANSPORT_GAP), latency='latency.jsonl#1')
        (out / 'steps.jsonl').write_text(json.dumps(record, sort_keys=True) + '\n', encoding='utf-8')
        (out / 'latency.jsonl').write_text(json.dumps(dict(step=1, boundary_and_agent_seconds=latency,
            action_seconds=None, bootstrap_seconds=[r['wall_s'] for r in records])) + '\n', encoding='utf-8')
        result['journal_sha256'] = stand.sha256(out / 'steps.jsonl')
        result['last_observed_turn'] = obs['turn']
    except (Exception, KeyboardInterrupt) as error:
        result.update(end_reason='error', detail=f'{type(error).__name__}: {error}')
    finally:
        # Refusals are counted from actual Rust protocol evidence, not guessed from an exit code.
        try:
            result['refused_by_reason'] = count_refusals(out)
            result['refused_commands'] = sum(result['refused_by_reason'].values())
        except (ValueError, OSError, KeyError, TypeError) as error:
            result.update(end_reason='error', detail=f'cannot count protocol refusals: {error}',
                          refused_commands=None, refused_by_reason=None)
        write_json(out / 'result.json', result)
    print(json.dumps(result, indent=2), flush=True)
    return 2  # No completed observe -> act loop exists on the pinned Rust interface.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode')
    parser.add_argument('--turns', type=int, default=30)
    parser.add_argument('--commands-per-turn', type=int, default=12)
    args = parser.parse_args()
    try:
        return run_episode(args.episode, args.turns, args.commands_per_turn)
    except (ValueError, OSError) as error:
        print(f'bench: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
