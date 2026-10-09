"""Qualify ten B1 turns through scripted terminal stdin, using the existing bench runner."""
import argparse
import collections
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'host'))
from stand.bench import run_episode as bench
from check_r2_save import inspect_save


def stdin_command(command):
    kind, unit, p = command['type'], command['unit'], command['params']
    prefix = f'select {unit}\n' if unit != -1 else ''
    if kind in ('found', 'skip', 'end_turn'):
        return prefix + kind + '\n'
    if kind == 'move':
        return prefix + f"move {p['x']} {p['y']}\n"
    if kind == 'research':
        return f"research {p['tech']}\n"
    if kind == 'policy_branch':
        return f"policy {p['branch']}\n"
    if kind in ('production', 'train'):
        raise ValueError('city identity must be resolved from that step observation')
    raise ValueError(f'unsupported scripted command: {kind}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', type=Path, required=True)
    parser.add_argument('--episode', default='h1-reference')
    parser.add_argument('--out', type=Path, default=ROOT / 'host/work/h1/scripted')
    args = parser.parse_args()
    host = args.host.resolve()
    if not bench.is_x64(host):
        parser.error('qualification uses x64 only')
    os.environ['CIV5_R1_JOURNAL_SUMMARY'] = '1'
    overrides = ['--host', str(host), '--dll', str(host.parent / 'CvGameCore_Expansion2.dll'),
                 '--game', str(host.parent)]
    code = bench.run_episode(args.episode, 10, 12, overrides)
    if code:
        raise RuntimeError('B1 reference failed; see its result.json')
    reference = ROOT / 'stand/bench' / args.episode
    rows = [json.loads(line) for line in (reference / 'steps.jsonl').read_text().splitlines()]
    script = ''
    for row in rows:
        command = row['agent_response']['command']
        if command['type'] in ('production', 'train'):
            obs = json.loads((reference / row['observation']['path']).read_text())
            p = command['params']
            city = next(c for c in obs['own']['cities'] if (c['x'], c['y']) == (p['x'], p['y']))
            script += f"production {city['id']} {p.get('building', p.get('unit_type'))}\n"
        else:
            script += stdin_command(command)
    script += 'save\n'
    args.out.parent.mkdir(parents=True, exist_ok=True)
    script_path = args.out.parent / (args.out.name + '-stdin.txt')
    script_path.write_text(script, encoding='ascii')
    with script_path.open('rb') as stdin, args.out.with_suffix('.log').open('wb') as log:
        client = subprocess.run([sys.executable, str(ROOT / 'stand/play/play.py'), '--host', str(host),
            '--fixture', 'tiny_map.lua', '--player', '0', '--out', str(args.out), '--timeout', '1200'],
            stdin=stdin, stdout=log, stderr=subprocess.STDOUT, timeout=1260)
    result = json.loads((args.out / 'result.json').read_text())
    same = (reference / 'steps.jsonl').read_bytes() == (args.out / 'steps.jsonl').read_bytes()
    save_check = None
    if 'save' in result:
        saved = inspect_save(Path(result['save']['path']).read_bytes())
        fields = saved['fields']
        assert saved['numbers'][:2] == [10, 0]
        assert fields['commands_sha256'] == bench.stand.sha256(fields['commands_path'])
        assert fields['host_sha256'] == bench.stand.sha256(host)
        assert fields['dll_sha256'] == bench.stand.sha256(host.parent / 'CvGameCore_Expansion2.dll')
        save_check = dict(status='PASS', scope='v1 checksum, complete zlib, turn/player, binary/journal identity; no reload',
                          fields=fields, numbers=saved['numbers'])
    evidence = dict(version=1, task='H1', status='PARTIAL',
        scripted=dict(status='PASS' if client.returncode == 0 and same and result['turns_completed'] == 10 else 'FAIL',
            bench=str(reference.relative_to(ROOT)), client=str(args.out.resolve().relative_to(ROOT)),
            bench_result=json.loads((reference / 'result.json').read_text()), client_result=result,
            exact_journal_equal=same, journal_sha256=bench.stand.sha256(args.out / 'steps.jsonl'),
            stdin=bench.stand.file_info(script_path), rendering=bench.stand.file_info(args.out.with_suffix('.log')),
            commands=dict(collections.Counter(r['command']['type'] for r in rows))),
        save_check=save_check, owner_playtest='NOT_ASSESSED',
        boundary_requests=['R-H1-01', 'R-H1-02', 'R-H1-03', 'R-H1-04', 'R-H1-05'])
    bench.write_json(ROOT / 'stand/evidence/h1-play.json', evidence)
    observations = {}
    for label, row, which in [('initial', rows[0], 'observation'), ('city', rows[0], 'next_observation'),
                              ('turn10', rows[-1], 'next_observation')]:
        path = reference / row[which]['path']
        observations[label] = dict(source=str(path.relative_to(ROOT)), sha256=bench.stand.sha256(path),
                                   observation=json.loads(path.read_text()))
    bench.write_json(ROOT / 'stand/evidence/h1-observations.json', observations)
    print(json.dumps(evidence['scripted'], indent=2))
    return 0 if evidence['scripted']['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
