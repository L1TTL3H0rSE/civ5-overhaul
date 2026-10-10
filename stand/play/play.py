"""Minimal H1 human client on the guarded Rust observation/action boundary."""
import argparse
from contextlib import nullcontext
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from stand.bench import agent, run_episode as bench
from stand.play.commands import HELP, parse
from stand.play.view import Names, plain, render, select_default

stand = bench.stand


def prepare(args, out):
    if args.load and not Path(args.load).is_file():
        raise ValueError('R-H1-01: missing load input; provide a copy of an existing Austria or runtime save')
    fixture = Path(args.fixture)
    if fixture.name == str(fixture):
        fixture = ROOT / 'host/fixtures' / fixture
    fixture = fixture.resolve()
    source = ROOT / 'stand/scenarios/tiny_map_policy_completion_plot_init.json'
    exp = stand.read_experiment(str(source))
    if stand.sha256(fixture) != exp['fixture']['sha256']:
        raise ValueError('H1 currently supports the pinned tiny_map.lua fixture only')
    host = Path(args.host).resolve()
    native = bench.is_x64(host)
    dll = Path(args.dll).resolve() if args.dll else host.parent / 'CvGameCore_Expansion2.dll'
    setup = stand.parse(['--scenario', 'new', '--host', str(host), '--dll', str(dll),
        '--game', args.game or str(host.parent), '--db-source', args.db_source, '--text-source', args.text_source,
        '--session-client', args.runtime, '--runs-dir', str(out / 'sessions'),
        '--observe-players', '0,1', '--observation-version', '2', '--timeout', str(args.timeout)])
    setup.experiment, setup.experiment_data = str(source), dict(exp, name='interactive', actions=[])
    saved_registry=None
    if args.load and Path(args.load).suffix.lower()=='.civ5save':
        from stand.save_registry import registry
        saved_registry=registry(args.load)
        if not getattr(args,'mods',None):
            args.mods=str((out/'activated-mods.json').resolve())
            bench.write_json(Path(args.mods),saved_registry)
    if getattr(args,'mods',None):
        setup.mods=str(Path(args.mods).resolve())
        if saved_registry is not None and saved_registry!=json.loads(Path(setup.mods).read_text()):
            raise ValueError('activated registry differs from the copied save header')
        setup.experiment_data['environment']=dict(exp['environment'],mods_sha256=stand.sha256(setup.mods))
    setup.map, setup.seed, setup.repeat = str(fixture), exp['seed'], 1
    if args.load:
        setup.scenario, setup.save, setup.map = 'load', str(Path(args.load).resolve()), None
    for path in (setup.host, setup.dll, setup.session_client, setup.db_source, setup.text_source):
        if not Path(path).is_file():
            raise ValueError(f'missing input: {path}')
    for path, digest in ((setup.db_source, exp['environment']['db_sha256']),
                         (setup.text_source, exp['environment']['text_sha256'])):
        if stand.sha256(path) != digest:
            raise ValueError(f'pinned input changed: {path}')
    directory, cmd = stand.prepare_run(setup, 1, 'episode', stand.git_state(), stand.build_defines(), interactive=True)
    directory = Path(directory)
    if native:
        cmd += ['--save-out', str(directory / 'checkpoint.c5rt')]
        manifest_path = directory / 'manifest.json'
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        manifest['command_line'] = cmd
        bench.write_json(manifest_path, manifest)
    versions = {key: stand.file_info(path) for key, path in dict(host=setup.host, dll=setup.dll,
        db=setup.db_source, localization=setup.text_source, fixture=setup.save or fixture, rust=setup.session_client,
        client=__file__, transport=bench.__file__, commands=ROOT / 'stand/play/commands.py',
        renderer=ROOT / 'stand/play/view.py').items()}
    if native:
        versions.update({name: stand.file_info(host.parent / name) for name in ('r1_lua.dll', 'r1_sqlite.dll', 'zlib1.dll')})
    bench.write_json(out / 'environment.json', dict(version=1, inputs=versions, git=stand.git_state(),
        protocol='runtime-interactive-v1', observation='player_v1', observation_version=2, player=0,
        seed=setup.seed, timeout_seconds=args.timeout, architecture='x64' if native else 'x86', downloads=[]))
    args.audit_player = True
    return directory, cmd, native


def play(args, input_stream=sys.stdin, output=sys.stdout):
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out / 'agent-inputs').mkdir()
    for filename in ('steps.jsonl', 'latency.jsonl', 'input.jsonl'):
        (out / filename).touch()
    (out / 'PLAYTEST.md').write_text((ROOT / 'stand/play/PLAYTEST.md').read_text(encoding='utf-8'), encoding='utf-8')
    result = dict(version=1, status='PARTIAL', end_reason='error', turns_completed=0,
                  commands=0, refused_commands=0, owner_playtest='NOT_ASSESSED')
    bench.write_json(out / 'result.json', result)
    proc = None
    initial_turn, seq = None, 0
    refused = set()
    resume = None

    def show(message):
        print(message, file=output, flush=True)

    def log_input(text, disposition):
        with (out / 'input.jsonl').open('a', encoding='utf-8') as log:
            log.write(json.dumps(dict(after_step=seq, input=text, result=disposition, utc=time.time())) + '\n')

    try:
        directory, cmd, native = prepare(args, out)
        verify = bench.audit_reply if getattr(args, 'audit_player', False) else bench.observation_reply
        names = Names(directory / 'localization.db')
        env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='1')
        gate = nullcontext() if native else bench.x86_slot(out / 'process-gate.jsonl', all_hosts=True)
        with gate, (directory / 'host.log').open('wb') as log:
            proc = subprocess.Popen(cmd, cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                env=env, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0)
            transport = bench.Transport(proc, args.timeout)
            reply = transport.receive()
            obs_path = verify(directory, reply, 0, 'ready')
            obs = reply['observation']
            initial_turn = obs['turn']
            selection = select_default(obs)
            show(f'H1 session: {out}\n{HELP}\nSession deadline: {args.timeout:g} seconds including thinking time. '
                 'Use save before it expires; only clean close writes a save.')
            while True:
                result.update(turns_completed=obs['turn'] - initial_turn, last_observed_turn=obs['turn'],
                              terminal=obs['terminal'], commands=seq)
                selection = select_default(obs, selection)
                show(render(obs, selection, names))
                started = time.perf_counter()
                show('play>')
                try:
                    line = input_stream.readline()
                except KeyboardInterrupt:
                    line = 'quit\n'
                if not line:
                    line = 'quit\n'
                line = line.rstrip('\r\n')
                try:
                    op, value = parse(line, obs, selection)
                    if op in ('save', 'reload') and not native:
                        raise ValueError('own save v1/v2 is available on x64 only')
                    if op == 'action':
                        payload = agent.request_bytes(obs)
                        key = (hashlib.sha256(payload).hexdigest(), json.dumps(value['command'], sort_keys=True))
                        if key in refused:
                            raise ValueError('same host-refused command and unchanged observation; choose another action')
                except ValueError as error:
                    show('Not sent: ' + plain(error))
                    log_input(line, dict(status='not_sent', error=str(error)))
                    continue
                log_input(line, dict(status=op))
                if op in ('quit', 'save', 'reload'):
                    transport.send(dict(op='close', version=1, id=seq + 1, player=0))
                    verify(directory, transport.receive(), seq + 1, 'closed')
                    result['session'] = transport.finish(directory, [0, 1])
                    result.update(status='PASS', end_reason=op)
                    if native:
                        save = directory / 'checkpoint.c5rt'
                        header = b''
                        if save.is_file():
                            with save.open('rb') as stream:
                                header = stream.read(12)
                        if header not in (b'C5RTSAVE\x01\0\0\0', b'C5RTSAVE\x02\0\0\0'):
                            raise RuntimeError('clean close did not produce a v1/v2 save')
                        result['save'] = stand.file_info(save)
                        version = header[8]
                        show(f'Saved v{version}: {save}\nLoad with --load "{save}" using this binary profile.')
                    if verify is bench.audit_reply:
                        problems = stand.check_observation_run(directory, [0, 1])
                        if problems:
                            raise RuntimeError(f'final observation audit: {problems}')
                        result['observation_audit'] = 'PASS'
                    if op == 'reload':
                        resume = argparse.Namespace(**vars(args))
                        resume.load, resume.out = str(save), str(out / 'reload')
                        result['continuation'] = resume.out
                    break
                if op == 'help':
                    show(HELP)
                elif op == 'select':
                    selection = value
                elif op == 'next':
                    ids = sorted(u['id'] for u in obs['own']['units'])
                    if ids:
                        current = ids.index(selection[1]) if selection[0] == 'units' and selection[1] in ids else -1
                        selection = 'units', ids[(current + 1) % len(ids)]
                elif op == 'action':
                    seq += 1
                    ack, next_path = bench.dispatch(transport, out, directory, obs, obs_path, value, payload,
                                                   seq, time.perf_counter() - started, verify)
                    show('Host: ' + plain(ack['step']['status']) + (': ' + plain(ack['step']['error']) if ack['step']['error'] else ''))
                    if ack['step']['status'] == 'rejected':
                        refused.add(key)
                        result['refused_commands'] += 1
                    obs, obs_path = ack['observation'], next_path
    except (Exception, KeyboardInterrupt) as error:
        result.update(status='PARTIAL', end_reason='error', detail=f'{type(error).__name__}: {error}')
        show('Session stopped: ' + plain(result['detail']))
    finally:
        if proc is not None and proc.poll() is None:
            stand.kill_tree(proc)
        if proc is not None:
            for stream in (proc.stdin, proc.stdout):
                if stream and not stream.closed:
                    stream.close()
            if (directory / 'session_result.json').exists():
                result['session'], result['session_errors'] = stand.read_session_result(directory, [0, 1])
                if result['session'].get('error'):
                    show('Rust: ' + plain(result['session']['error']))
        result['commands'] = seq
        result['journal_sha256'] = stand.sha256(out / 'steps.jsonl')
        bench.write_json(out / 'result.json', result)
    show(f"Session {result['status']}; journal: {out / 'steps.jsonl'}; owner questions: {out / 'PLAYTEST.md'}")
    if resume is not None and result['status'] == 'PASS':
        return play(resume, input_stream, output)
    return 0 if result['status'] == 'PASS' else 2


def main(argv=None):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--fixture', default='tiny_map.lua')
    parser.add_argument('--load', help='load a copied .Civ5Save or matching-profile runtime save with audited player_v1 v2')
    parser.add_argument('--mods',help='explicit activated registry; CIV5 loads require equality with the copied save header')
    parser.add_argument('--player', type=int, choices=[0], default=0)
    parser.add_argument('--dll', help='default: CvGameCore_Expansion2.dll beside host')
    parser.add_argument('--game', help='x86 dependency directory; x64 ignores it')
    parser.add_argument('--runtime', default=str(ROOT / 'runtime/target/debug/civ5-runtime.exe'))
    parser.add_argument('--db-source', default=str(ROOT / 'host/work/modded.db'))
    parser.add_argument('--text-source', default=str(ROOT / 'host/work/localization.db'))
    parser.add_argument('--out', default=str(ROOT / 'host/work/h1' / datetime.datetime.now(datetime.timezone.utc).strftime('play-%Y%m%d-%H%M%S-%f')))
    parser.add_argument('--timeout', type=float, default=14400, help='whole session deadline, including human input (seconds)')
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    if os.name == 'nt':
        bench.ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002)
    try:
        return play(args)
    except (OSError, ValueError) as error:
        print(f'play: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
