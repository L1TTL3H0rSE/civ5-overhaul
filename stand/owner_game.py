"""R11 owner-save measurements. Private copies, one x64 process, no kill timeout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'stand'))
from stand import run as stand
from stand.bench.run_episode import is_x64
from stand import pins, snapdiff
from stand.bench import run_episode as bench
from stand.play.play import prepare
from host import client_memmap


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def environment():
    return dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2',
                CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')


def journal_prefixes(directory, tracked):
    """Hash only newly flushed bytes; protocol contains the process PID."""
    result = {}
    for path in sorted(directory.glob('*.jsonl')):
        if path.name == 'protocol.jsonl':
            continue
        offset, digest = tracked.setdefault(path.name, (0, hashlib.sha256()))
        with path.open('rb') as stream:
            stream.seek(offset)
            for block in iter(lambda: stream.read(1024*1024), b''):
                digest.update(block)
                offset += len(block)
        tracked[path.name] = (offset, digest)
        result[path.name] = dict(bytes=offset, sha256=digest.hexdigest())
    return result


def register(directory):
    path = ROOT / 'host/work/r11/cleanup.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    data['disposable'].append(str(directory))
    write(path, data)


def load_result(directory, code, wall):
    path = directory / 'result.json'
    result = json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
    verdict, reasons = stand.judge(result, code, False, 'load', 0, 'none',
                                  run_dir=str(directory), diagnostics='final')
    unsupported = []
    if (directory / 'calls.jsonl').exists():
        with (directory / 'calls.jsonl').open(encoding='utf-8') as source:
            for line in source:
                if '"event":"unsupported"' in line:
                    unsupported.append(json.loads(line))
    if unsupported:
        verdict = 'FAIL'
        reasons.append('unsupported journal entries')
    return dict(run_dir=str(directory), status=verdict, reasons=reasons,
                exit_code=code, wall_seconds=wall, result=result, unsupported=unsupported)


def sweep(args):
    host = args.host.resolve()
    dll = host.parent / 'CvGameCore_Expansion2.dll'
    if not is_x64(host) or not is_x64(dll):
        raise ValueError('R11 requires x64 host and DLL')
    if (ROOT / 'stand/runs').resolve().drive.upper() != 'D:':
        raise ValueError('R11 requires the D: run junction')
    if args.output.exists():
        raise ValueError('measurement output must be new')
    report = dict(task='R11', status='RUNNING', host=stand.file_info(host),
                  dll=stand.file_info(dll), runs=[], environment={k: v for k, v in environment().items()
                  if k.startswith('CIV5_R')}, timeout='none; never kill an engine')
    write(args.output, report)
    for index, item in enumerate(json.loads(args.inputs.read_text(encoding='utf-8'))):
        source = Path(item['copy'])
        match = re.search(r'_(\d{4}) ', source.name)
        if match and int(match[1]) < 90:
            continue
        if hashlib.sha256(source.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('input copy changed: ' + str(source))
        setup = stand.parse(['--scenario', 'load', '--host', str(host), '--dll', str(dll),
            '--game', str(host.parent), '--db-source', str(ROOT/'host/work/modded.db'),
            '--text-source', str(ROOT/'host/work/localization.db'), '--save', str(source),
            '--turns', '0', '--command', 'none', '--repeat', '1', '--diagnostics', 'final',
            '--runs-dir', str(ROOT/'stand/runs')])
        setup.experiment_data = None
        directory, command = stand.prepare_run(setup, 1, f'{args.label}-{index:02}',
                                               stand.git_state(), stand.build_defines())
        directory = Path(directory)
        register(directory)
        print('Loading', source.name, flush=True)
        started = time.perf_counter()
        with (directory/'host.log').open('wb') as log:
            child = subprocess.Popen(command, cwd=directory, env=environment(),
                                     stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            code = child.wait()
        row = dict(input=item, **load_result(directory, code, time.perf_counter()-started))
        report['runs'].append(row)
        write(args.output, report)
        print(row['status'], row['result'].get('game') if row['result'] else None,
              round(row['wall_seconds'], 3), row['reasons'], flush=True)
    report['status'] = 'PASS' if report['runs'] and all(r['status']=='PASS' for r in report['runs']) else 'FAIL'
    write(args.output, report)
    return 0 if report['status']=='PASS' else 1


def play(args):
    out = args.output.resolve()
    if out.drive.upper() != 'D:':
        raise ValueError('continuation output must be on D: through the run junction')
    out.mkdir(parents=True, exist_ok=False)
    register(out)
    (out/'agent-inputs').mkdir()
    for name in ('steps.jsonl', 'latency.jsonl'):
        (out/name).touch()
    setup = SimpleNamespace(host=str(args.host.resolve()), dll=None, game=None,
        runtime=str((ROOT/'runtime/target/debug/civ5-runtime.exe').resolve()),
        db_source=str(ROOT/'host/work/modded.db'), text_source=str(ROOT/'host/work/localization.db'),
        fixture='tiny_map.lua', load=str(args.save.resolve()), timeout=86400)
    setup.mods=str(args.mods.resolve())
    directory, command, native = prepare(setup, out)
    assert native, 'R11 requires x64'
    command += ['--profile', 'owner-game', '--state-hash-every', str(args.state_hash_every)]
    manifest = json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
    manifest.update(command_line=command, profile='r11-owner-game', state_hash_every=args.state_hash_every,
                    journal_summary=2, journal_persistent=1, perf=0)
    write(directory/'manifest.json', manifest)
    report = dict(status='RUNNING', run_dir=str(directory), input=stand.file_info(args.save),
                  requested_turns=args.turns, turns=[], boundaries=[], memory=[], refusals=[])
    write(out/'measurement.json', report)
    started = previous = time.perf_counter()
    with (directory/'host.log').open('wb') as log:
        child = subprocess.Popen(command, cwd=directory, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=log, env=environment())
        transport = bench.Transport(child, setup.timeout)
        sequence, initial, journal_state = 0, None, {}
        try:
            reply = transport.receive()
            path = bench.audit_reply(directory, reply, 0, 'ready')
            obs = reply['observation']
            initial = obs['turn']
            while True:
                turn = obs['turn']
                snapshot = directory/('snap_initial.json' if sequence==0 else f'snap_step_{sequence}.json')
                if not report['turns'] or turn != report['turns'][-1]['turn']:
                    data = json.loads(snapshot.read_text(encoding='utf-8'))
                    projection = {p: snapdiff.get_path(data, p) for p in pins.PATHS}
                    assert all(v is not snapdiff.MISSING and v is not None for v in projection.values())
                    now = time.perf_counter()
                    row = dict(turn=turn, snapshot=stand.file_info(snapshot),
                        journal_prefixes=journal_prefixes(directory,journal_state),
                        wall_seconds=now-started, turn_seconds=None if sequence==0 else now-previous,
                        paths={p: hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                               for p,v in projection.items()})
                    previous = now
                    report['turns'].append(row)
                    if turn in (initial, initial+args.turns, 139, 149):
                        pid = json.loads((directory/'session_result.json').read_text(encoding='utf-8'))['host_pid']
                        sample = client_memmap.sample(pid)
                        memory_path = out/f'memory-t{turn}.json'
                        write(memory_path, sample)
                        report['memory'].append(dict(turn=turn, source=stand.file_info(memory_path),
                            status=sample['status'], process_memory=sample['process_memory'], bytes=sample['bytes']))
                    print(f'T{turn}: {row["turn_seconds"]} seconds; {sequence} commands', flush=True)
                report['boundaries'].append(dict(step=sequence, turn=turn, mandatory=obs['mandatory'],
                    choices=obs['choices'], observation=stand.file_info(path)))
                report['turns_completed'] = turn-initial
                write(out/'measurement.json', report)
                if turn-initial >= args.turns:
                    report['status'] = 'PASS'
                    break
                response, payload = bench.call_agent(obs)
                if response['command'] is None:
                    report.update(status='BLOCKED', reason=response['reason'])
                    break
                if sequence >= 1000:
                    report.update(status='BLOCKED', reason='1000-command measurement limit')
                    break
                sequence += 1
                reply, path = bench.dispatch(transport, out, directory, obs, path, response,
                                            payload, sequence, 0, bench.audit_reply)
                obs = reply['observation']
                if reply['step']['status']=='rejected':
                    report['refusals'].append(dict(step=sequence, command=response, reason=reply['step']['error']))
                    report.update(status='BLOCKED', reason=reply['step']['error'])
                    break
            transport.send(dict(op='close', version=1, id=sequence+1, player=0))
            bench.audit_reply(directory, transport.receive(), sequence+1, 'closed')
            report['session'] = transport.finish(directory, [0,1])
            report['save'] = stand.file_info(directory/'checkpoint.c5rt')
        except Exception as error:
            report.update(status='FAIL', reason=str(error))
            if child.poll() is None:
                try:
                    transport.send(dict(op='close', version=1, id=sequence+1, player=0))
                    report['error_close'] = transport.receive()['step']
                except Exception as close_error:
                    report['close_error'] = str(close_error)
            # No kill or elapsed-time termination in the measurement controller.
            if not child.stdin.closed:
                try:
                    child.stdin.close()
                except OSError as pipe_error:
                    report['stdin_close_error'] = str(pipe_error)
            report['runtime_exit_code'] = child.wait()
        report['wall_seconds'] = time.perf_counter()-started
    report['journals'] = {p.name: stand.file_info(p) for p in directory.glob('*.jsonl')}
    if (directory/'session_result.json').exists():
        report['session'] = json.loads((directory/'session_result.json').read_text(encoding='utf-8'))
    report['refusal_counts'] = bench.count_refusals(out)
    write(out/'measurement.json', report)
    print(report['status'], report.get('reason'), flush=True)
    return 0 if report['status']=='PASS' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', type=Path, default=ROOT/'host/out/x64-43/civ5host64.exe')
    parser.add_argument('--inputs', type=Path, default=ROOT/'host/work/r11/inputs/manifest.json')
    parser.add_argument('--label', default='r11-load')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--save', type=Path, help='run B1 continuation instead of the load sweep')
    parser.add_argument('--mods',type=Path,default=ROOT/'stand/scenarios/r11_owner_mods.json')
    parser.add_argument('--turns', type=int, default=10)
    parser.add_argument('--state-hash-every', type=stand.positive_interval, default=10)
    args = parser.parse_args()
    return play(args) if args.save else sweep(args)


if __name__ == '__main__':
    raise SystemExit(main())
