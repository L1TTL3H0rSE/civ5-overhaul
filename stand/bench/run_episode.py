"""B1/B2 player-only agents driven through the guarded Rust interactive session."""
import argparse
from contextlib import contextmanager, nullcontext
import csv
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import re
import queue
import threading
import subprocess
import struct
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


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def process_blockers(rows, all_hosts=False):
    result = []
    for row in rows:
        if len(row) < 2:
            continue
        name = row[0].lower()
        if (name.startswith('civilizationv') and name.endswith('.exe')
                or name in ('civ5-runtime.exe', 'civ5host.exe')
                or all_hosts and name == 'civ5host64.exe'):
            result.append(row[:2])
    return result


@contextmanager
def x86_slot(log_path, all_hosts=False):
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
            blockers = process_blockers(rows, all_hosts)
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
    return None, None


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


def wire_command(command, seq, obs):
    action = dict(command, seq=seq, turn=obs['turn'], phase='diplomacy' if command['type']=='diplomacy_choice' else 'human_active', player=obs['viewer']['player'])
    fields = stand.action_text([action]).split()
    return dict(op='action', version=1, id=seq, turn=action['turn'], phase=action['phase'],
                player=action['player'], unit=command['unit'], type=command['type'],
                x=int(fields[6]), y=int(fields[7]), symbol=fields[8])


def observation_reply(directory, reply, seq, status=None):
    """Check only the player sidecar; private state guards belong to Rust/the bench audit."""
    stand.exact_keys(reply, 'version step observation', 'interactive reply')
    stand.exact_keys(reply['step'], 'id status error', 'interactive step')
    step = reply['step']
    if (reply['version'] != 1 or step['id'] != seq or step['status'] not in ('ready', 'ok', 'rejected', 'closed', 'pending')
            or status is not None and step['status'] != status
            or status is None and step['status'] not in ('ok', 'rejected', 'pending')
            or (step['status'] == 'rejected') != (isinstance(step['error'], str) and bool(step['error']))
            or step['status'] != 'rejected' and step['error'] is not None):
        raise ValueError('interactive response identity/status/error mismatch')
    suffix = 'initial' if step['status'] == 'ready' else 'final' if step['status'] == 'closed' else f'step_{seq}'
    agent.validate_observation(reply['observation'])
    if step['status']=='pending' and (reply['observation']['viewer']['can_issue_commands'] or not reply['observation']['choices'].get('diplomacy')):
        raise ValueError('pending turn requires an inactive player and native diplomacy choices')
    path = directory / f'obs_{suffix}_p0.json'
    if path.resolve().parent != directory.resolve():
        raise ValueError('observation escapes session directory')
    obs = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=agent.unique_object)
    if reply['observation'] != obs:
        raise ValueError('interactive observation differs from player file')
    return path


def audit_reply(directory, reply, seq, status=None):
    path = observation_reply(directory, reply, seq, status)
    suffix = path.stem.removeprefix('obs_').removesuffix('_p0')
    def read(name):
        return json.loads((directory / name).read_text(encoding='utf-8'), object_pairs_hook=agent.unique_object)
    snapshot = read(f'snap_{suffix}.json')
    audit = stand.validate_observation_audit(read(f'observation_audit_{suffix}.json'), snapshot, [0, 1])
    stand.validate_combat(snapshot)
    with stand.closing(stand.sqlite3.connect((directory / 'gameplay.db').resolve().as_uri() + '?mode=ro', uri=True)) as db:
        promotions = dict(db.execute('SELECT ID, Type FROM UnitPromotions'))
    for player in (0, 1):
        obs = read(f'obs_{suffix}_p{player}.json')
        stand.validate_observation(obs, snapshot, audit, player, promotions)
        if player == 0 and reply['observation'] != obs:
            raise ValueError('interactive observation differs from the complete validated player file')
    return directory / f'obs_{suffix}_p0.json'


class Transport:
    """The bench's bounded newline transport, also used by the human client."""
    def __init__(self, proc, timeout):
        self.proc, self.timeout = proc, timeout
        self.replies = queue.Queue()
        self.reader = threading.Thread(target=self.read_replies, daemon=True)
        self.reader.start()

    def read_replies(self):
        while True:
            line = self.proc.stdout.readline(32 * 1024 * 1024 + 1)
            self.replies.put(line)
            if not line or len(line) > 32 * 1024 * 1024:
                return

    def receive(self):
        line = self.replies.get(timeout=self.timeout + 5)
        if not line or not line.endswith(b'\n') or len(line) > 32 * 1024 * 1024:
            raise RuntimeError('missing/truncated/oversized runtime reply; see session_result.json')
        return json.loads(line, object_pairs_hook=agent.unique_object)

    def send(self, request):
        self.proc.stdin.write((json.dumps(request) + '\n').encode())
        self.proc.stdin.flush()

    def finish(self, directory, players):
        self.proc.stdin.close()
        code = self.proc.wait(timeout=10)
        self.reader.join(timeout=2)
        if self.replies.get(timeout=2):
            raise RuntimeError('extra runtime response after close')
        self.proc.stdout.close()
        session, errors = stand.read_session_result(directory, players)
        if code != 0 or session.get('status') != 'pass' or errors:
            raise RuntimeError(f'Rust session failed: {session}, {errors}')
        return session


def dispatch(transport, out, directory, obs, obs_path, response, payload, seq, seconds, verify):
    """One journal format for recorded human commands and deterministic agent replay."""
    (out / 'agent-inputs' / f'{seq}.json').write_bytes(payload)
    request = wire_command(response['command'], seq, obs)
    started = time.perf_counter()
    row = dict(step=seq, turn=obs['turn'], observation=dict(path=obs_path.relative_to(out).as_posix(),
        sha256=stand.sha256(obs_path)), agent_input_sha256=hashlib.sha256(payload).hexdigest(),
        agent_response=response, command=request, host_result=None, next_observation=None,
        latency=f'latency.jsonl#{seq}')
    try:
        transport.send(request)
        ack = transport.receive()
        next_path = verify(directory, ack, seq)
        row.update(host_result=ack['step'], next_observation=dict(
            path=next_path.relative_to(out).as_posix(), sha256=stand.sha256(next_path)))
        return ack, next_path
    except Exception as error:
        row['host_result'] = dict(status='error', error=str(error))
        raise
    finally:
        with (out / 'steps.jsonl').open('a', encoding='utf-8') as journal:
            journal.write(json.dumps(row, sort_keys=True) + '\n')
        with (out / 'latency.jsonl').open('a', encoding='utf-8') as timing:
            timing.write(json.dumps(dict(step=seq, boundary_and_agent_seconds=seconds,
                action_seconds=time.perf_counter() - started)) + '\n')


def is_x64(host):
    with Path(host).open('rb') as binary:
        if binary.read(2) != b'MZ':
            raise ValueError('host must be a Windows PE executable')
        binary.seek(0x3c)
        binary.seek(struct.unpack('<I', binary.read(4))[0])
        signature, machine = struct.unpack('<4sH', binary.read(6))
    if signature != b'PE\0\0' or machine not in (0x14c, 0x8664):
        raise ValueError('unsupported host PE architecture')
    return machine == 0x8664


def run_episode(name, n=30, k=12, overrides=(), llm_options=None, load=None, preflight=False):
    if not re.fullmatch('[a-z0-9_-]+', name) or n < 1 or k < 1:
        raise ValueError('episode name and positive N/K required')
    if preflight and llm_options is None:
        raise ValueError('--preflight requires --agent llm')
    out = HERE / name
    out.mkdir()
    result = dict(version=2, status='PARTIAL', end_reason='error', detail='episode not completed',
                  limits=dict(turns=n, commands_per_turn=k), turns_completed=0, agent_commands_dispatched=0,
                  refused_commands=0, refused_by_reason={}, agent_decisions=0, acceptance_30_turns=False)
    if llm_options is not None:
        result.update(model=llm_options['model'], effort=llm_options.get('effort'), steps=0, invalid=0, refusals=0,
            total_usd='0.000000000000', mean_latency_seconds=0, max_latency_seconds=0, final_score=None)
    write_json(out / 'result.json', result)
    (out / 'steps.jsonl').touch()
    (out / 'latency.jsonl').touch()
    (out / 'agent-inputs').mkdir()
    proc, live, obs = None, None, None
    try:
        if llm_options is not None:
            # Package import also works when this file is invoked as a script.
            sys.path.insert(0, str(ROOT))
            from stand.bench.llm_agent import Session, loop_metrics
            live = Session(out, turns=n, commands_per_turn=k, preflight=preflight, **llm_options)
        # Reuse only this scenario's pinned inputs and setup; no fixture commands reach the agent.
        source = ROOT / 'stand/scenarios/tiny_map_policy_completion_plot_init.json'
        args = stand.parse(['--experiment', str(source), '--dll', str(DLL),
            '--session-client', str(ROOT / 'runtime/target/debug/civ5-runtime.exe'),
            '--runs-dir', str(out / 'sessions'), '--observe-players', '0,1', '--observation-version', '2',
            '--timeout', '14400' if live else '600', *overrides])
        if live and not is_x64(args.host):
            raise ValueError('B2 requires an x64 host')
        if overrides:
            # Preserve the pinned setup; architecture-specific DLL identity is recorded below.
            exp = stand.read_experiment(str(source))
            args.experiment_data = exp
            args.scenario, args.seed, args.repeat = 'new', exp['seed'], 1
            args.map = str((source.parent / exp['fixture']['path']).resolve())
            for path, sha in ((args.map, exp['fixture']['sha256']), (args.db_source, exp['environment']['db_sha256']),
                              (args.text_source, exp['environment']['text_sha256'])):
                if stand.sha256(path) != sha:
                    raise ValueError(f'pinned input changed: {path}')
        else:
            stand.prepare_experiment(args)
        if load is not None:
            if not Path(load).is_file():
                raise ValueError('loaded episode requires an existing copied save')
            args.scenario, args.save, args.map = 'load', str(Path(load).resolve()), None
        args.experiment_data = dict(args.experiment_data, name='interactive', actions=[])
        versions = {key: stand.file_info(path) for key, path in dict(host=args.host, dll=args.dll,
            db=args.db_source, localization=args.text_source, fixture=args.save or args.map, rust=args.session_client,
            agent=HERE / 'agent.py', controller=HERE / 'run_episode.py',
            runtime_source=ROOT / 'runtime/src/main.rs', observation_source=ROOT / 'runtime/src/observation.rs').items()}
        if live:
            versions.update({key: stand.file_info(path) for key, path in dict(
                llm_agent=HERE / 'llm_agent.py', prices=HERE / 'models.json',
                renderer=ROOT / 'stand/play/view.py',
                lua=Path(args.host).parent / 'r1_lua.dll', sqlite=Path(args.host).parent / 'r1_sqlite.dll',
                zlib=Path(args.host).parent / 'zlib1.dll').items()})
        environment = dict(version=2, git=stand.git_state(), inputs=versions, protocol='runtime-interactive-v1',
                           observation='player_v1', observation_version=2, player=0, observe_players=[0, 1], seed=args.seed,
                           python=sys.version, downloads=[], limits=result['limits'])
        write_json(out / 'environment.json', environment)
        if live and live.replay:
            previous = json.loads((live.replay / 'environment.json').read_text(encoding='utf-8'))
            if ({k: v.get('sha256') for k, v in versions.items()} !=
                    {k: v.get('sha256') for k, v in previous['inputs'].items()}):
                raise ValueError('replay divergence: environment input hashes')
        result['environment'] = 'environment.json'
        directory, cmd = stand.prepare_run(args, 1, 'episode', environment['git'], stand.build_defines(), interactive=True)
        directory = Path(directory)
        gate = nullcontext() if overrides and is_x64(args.host) else x86_slot(out / 'process-gate.jsonl')
        with gate, (directory / 'host.log').open('wb') as log:
            env = None
            if live:
                env = {key: value for key, value in os.environ.items()
                       if key.upper() not in ('CLAUDE_API_KEY', 'ANTHROPIC_API_KEY')}
                env['CIV5_R1_JOURNAL_SUMMARY'] = '1'
            proc = subprocess.Popen(cmd, cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, env=env)
            transport = Transport(proc, args.timeout)
            reply = transport.receive()
            obs_path = audit_reply(directory, reply, 0, 'ready')
            obs = reply['observation']
            initial_turn, commands, seq = obs['turn'], 0, 0
            refused = []
            while True:
                result['turns_completed'] = obs['turn'] - initial_turn
                result['last_observed_turn'] = obs['turn']
                result['terminal'] = obs['terminal']
                if obs['terminal']['state'] != 'alive':
                    result.update(end_reason=obs['terminal']['state'], detail=obs['terminal']['reason'])
                    break
                if result['turns_completed'] >= n:
                    result.update(end_reason='turn_limit', detail='N reached')
                    break
                if live:
                    if commands >= k or not obs['viewer']['can_issue_commands'] and not obs['choices'].get('diplomacy'):
                        result.update(end_reason='stuck', detail='K commands reached or player inactive')
                        break
                    response, row, reason, detail = live.choose(obs, obs_path, retry_invalid=not preflight)
                    result['agent_decisions'] = live.steps + (1 if row else 0)
                    if preflight:
                        measured = row or json.loads((out / 'steps.jsonl').read_bytes().splitlines()[-1])
                        result['preflight'] = {k: measured[k] for k in ('parsed_command', 'why', 'plan', 'usage', 'usd', 'latency_seconds')}
                    if reason:
                        result.update(end_reason=reason, detail=detail)
                        break
                    if preflight:
                        row['host_result'] = dict(status='not_dispatched', error=None)
                        live.record(row)
                        result.update(end_reason='preflight', detail='one validated decision; no game command dispatched')
                        break
                    seq += 1
                    result['agent_commands_dispatched'] += 1
                    row['command'] = wire_command(response['command'], seq, obs)
                    try:
                        transport.send(row['command'])
                        ack = transport.receive()
                        next_path = audit_reply(directory, ack, seq)
                    except Exception:
                        row['host_result'] = dict(status='error', error='runtime action failed; see session_result.json')
                        live.record(row)
                        raise
                    live.disposition(row, ack, next_path, obs)
                    commands = 0 if ack['observation']['turn'] != obs['turn'] else commands + 1
                    obs, obs_path = ack['observation'], next_path
                    if live.streak >= 3:
                        result.update(end_reason='refused', detail='three consecutive host refusals')
                        break
                    continue
                started = time.perf_counter()
                response, payload = call_agent(obs)
                agent_seconds = time.perf_counter() - started
                result['agent_decisions'] += 1
                reason, detail = stop_before_action(obs, response, turns=result['turns_completed'], commands=commands, n=n, k=k, refused=refused)
                if reason:
                    result.update(end_reason=reason, detail=detail)
                    break
                seq += 1
                result['agent_commands_dispatched'] += 1
                ack, next_path = dispatch(transport, out, directory, obs, obs_path, response, payload,
                                          seq, agent_seconds, audit_reply)
                if ack['step']['status'] == 'rejected':
                    refused.append((hashlib.sha256(json.dumps(obs, sort_keys=True).encode()).hexdigest(),
                                    json.dumps(response['command'], sort_keys=True)))
                    result.update(end_reason='stuck', detail='host refused: ' + ack['step']['error'])
                    break
                commands = 0 if ack['observation']['turn'] != obs['turn'] else commands + 1
                obs, obs_path = ack['observation'], next_path
            transport.send(dict(op='close', version=1, id=seq + 1, player=0))
            closed = transport.receive()
            audit_reply(directory, closed, seq + 1, 'closed')
            if live:
                obs = closed['observation']
                result.update(turns_completed=obs['turn'] - initial_turn, last_observed_turn=obs['turn'], terminal=obs['terminal'])
            result['session'] = transport.finish(directory, [0, 1])
        problems = stand.check_observation_run(directory, [0, 1])
        if problems:
            raise RuntimeError(f'final observation audit: {problems}')
        result['observation_audit'] = 'PASS'
        result['status'] = 'PASS' if result['end_reason'] in ('turn_limit', 'preflight') else 'PARTIAL'
        result['acceptance_30_turns'] = result['status'] == 'PASS' and result['turns_completed'] >= 30
        if live:
            result.update(live.summary(obs), loop_metrics=loop_metrics(out))
            live.verify_replay(result)
            if live.replay:
                result['replay'] = 'PASS: byte-identical steps.jsonl and matching final result'
    except (Exception, KeyboardInterrupt) as error:
        detail = f'{type(error).__name__}: {error}'
        if live and live.key:
            detail = detail.replace(live.key, '[credential omitted]')
        result.update(status='PARTIAL', acceptance_30_turns=False, end_reason='error', detail=detail)
    finally:
        if proc is not None and proc.poll() is None:
            stand.kill_tree(proc)
        if proc is not None:
            for stream in (proc.stdin, proc.stdout):
                if stream and not stream.closed: stream.close()
            if (directory / 'session_result.json').exists():
                result['session'], result['session_errors'] = stand.read_session_result(directory, [0, 1])
        result['refused_by_reason'] = count_refusals(out)
        result['refused_commands'] = sum(result['refused_by_reason'].values())
        result['journal_sha256'] = stand.sha256(out / 'steps.jsonl')
        if live:
            result.update(live.summary(obs), loop_metrics=loop_metrics(out))
        write_json(out / 'result.json', result)
    print(json.dumps(result, indent=2), flush=True)
    return 0 if result['status'] == 'PASS' else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode')
    parser.add_argument('--turns', type=int, default=30)
    parser.add_argument('--commands-per-turn', type=int, default=12)
    parser.add_argument('--load', help='copied original or matching-profile runtime save; keeps B1 decision rules')
    for option in ('dll', 'game', 'db-source', 'text-source', 'session-client'):
        parser.add_argument('--' + option)
    parser.add_argument('--agent', choices=('deterministic', 'llm'), default='deterministic')
    parser.add_argument('--model', default='claude-haiku-5-5')
    parser.add_argument('--effort', choices=('low', 'medium', 'high', 'xhigh', 'max'))
    parser.add_argument('--max-usd', default='2')
    parser.add_argument('--env-file', type=Path, default=ROOT / '.env')
    parser.add_argument('--api-base', default='https://api.anthropic.com')
    parser.add_argument('--replay', type=Path)
    parser.add_argument('--preflight', action='store_true', help='one model decision, then clean close without dispatch')
    parser.add_argument('--host', type=Path)
    args = parser.parse_args(argv)
    if args.replay and args.agent != 'llm':
        parser.error('--replay requires --agent llm')
    if args.preflight and args.agent != 'llm':
        parser.error('--preflight requires --agent llm')
    overrides, options = [], None
    if args.agent == 'llm':
        args.host = args.host or ROOT / 'host/out/x64-final-trace/civ5host64.exe'
        options = dict(model=args.model, effort=args.effort, max_usd=args.max_usd,
            env_file=args.env_file, base=args.api_base, replay=args.replay)
    if args.host:
        host = args.host.absolute()
        overrides = ['--host', str(host), '--dll', str(host.parent / 'CvGameCore_Expansion2.dll'), '--game', str(host.parent)]
    for option in ('dll', 'game', 'db-source', 'text-source', 'session-client'):
        value = getattr(args, option.replace('-', '_'))
        if value is not None:  # explicit R5 options win over the host-derived defaults
            overrides += ['--' + option, value]
    try:
        return run_episode(args.episode, args.turns, args.commands_per_turn, overrides, options, load=args.load, preflight=args.preflight)
    except (ValueError, OSError) as error:
        print(f'bench: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
