"""CL0 bounded x86 measurement, with the shared slot and pipeline process gate.

python -m host.cl0_probe --dll DLL --out host/work/cl0/before --repeat 2
python -m host.cl0_probe --dll DLL --out host/work/cl0/surface --turns 10
Never installs a DLL, changes a fixture/pin, launches the game, or kills a process.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'stand'))
from stand import pipeline, run, pins, snapdiff
from stand.bench.run_episode import x86_slot


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def compare(directories):
    """Compare all nine PATHS at every checkpoint and every gameplay journal, without pins."""
    directories = [Path(p) for p in directories]
    baseline = directories[0]
    files = sorted(p.name for p in baseline.glob('snap_*.json'))
    if not files:
        raise ValueError('No snapshots in baseline')
    journals = sorted(p.name for p in baseline.glob('*.jsonl')
                      if not p.name.startswith(('cl0-', 'process-', 'pipeline-')))
    if 'events.jsonl' not in journals:
        raise ValueError('Missing gameplay journal')
    differences = []
    for directory in directories:
        receipt = json.loads((directory/'measurement-manifest.json').read_text())
        result = json.loads((directory/'result.json').read_text())
        if receipt['exit_code'] != 0 or result['status'] != 'pass' or receipt['verdict'] != 'PASS':
            raise ValueError(f'Run did not pass: {directory}')
        if sorted(p.name for p in directory.glob('snap_*.json')) != files:
            raise ValueError(f'Different checkpoint set: {directory}')
        other_journals = sorted(p.name for p in directory.glob('*.jsonl')
                                if not p.name.startswith(('cl0-', 'process-', 'pipeline-')))
        if other_journals != journals:
            raise ValueError(f'Different journal set: {directory}')
        for name in files:
            before = json.loads((baseline/name).read_text())
            after = json.loads((directory/name).read_text())
            for path in pins.PATHS:
                a, b = snapdiff.get_path(before, path), snapdiff.get_path(after, path)
                if a is snapdiff.MISSING or b is snapdiff.MISSING or a is None or b is None:
                    raise ValueError(f'Missing measured PATH {directory}/{name}: {path}')
                difference = snapdiff.first_diff(a, b, path)
                if difference:
                    differences.append(dict(run=str(directory), checkpoint=name,
                                            difference=snapdiff.describe(difference)))
        for name in journals:
            if (baseline/name).read_bytes() != (directory/name).read_bytes():
                differences.append(dict(run=str(directory), journal=name, difference='bytes differ'))
    return dict(status='PASS' if not differences else 'FAIL', runs=[str(p) for p in directories],
                paths=list(pins.PATHS), checkpoints=files, differences=differences,
                journals={name: dict(sha256=sha(baseline/name), bytes=(baseline/name).stat().st_size)
                          for name in journals},
                scope='Nine PATHS and complete gameplay journals for this fixture only; not whole-state or original-client equivalence.')


def surface(directory, turns):
    directory = Path(directory)
    files = sorted(directory.glob('cl0-*-*.json'))
    reports = [json.loads(p.read_text()) for p in files]
    if not reports:
        raise ValueError('No CL0 reports')
    markers = [r['turn_end_sequence'] for r in reports if r['reason'] == 'turn_end']
    if markers != list(range(1, turns+1)):
        raise ValueError(f'Missing/extra turn markers: {markers}')
    shutdown = [r for r in reports if r['reason'] == 'shutdown']
    if len(shutdown) != 1 or shutdown[0]['turn_end_sequence'] != turns:
        raise ValueError('Missing or inconsistent shutdown report')
    last = shutdown[0]
    absolute_turns = [r['game_turn'] for r in reports if r['reason']=='turn_end']
    if absolute_turns != list(range(absolute_turns[0], absolute_turns[0]+turns)):
        raise ValueError('Nonconsecutive absolute game turns')
    if any(not p.with_suffix('.txt').is_file() or not p.with_suffix('.txt').stat().st_size for p in files):
        raise ValueError('Missing text report pair')
    for report in reports:
        if report['build_id'] != last['build_id'] or report['pid'] != last['pid']:
            raise ValueError('Mixed build/process reports')
        if any(e['unknown_origin_count'] for e in report['entries']):
            raise ValueError('C++ calls with unknown origin')
        if any(e['count'] < e['external_count'] or e['external_count'] < 0
               or e['count'] and e['first_turn'] > e['last_turn'] for e in report['entries']):
            raise ValueError('Invalid entry counters/turns')
    if not any(e['external_count'] for e in last['entries'] if e['family']=='cpp'):
        raise ValueError('No native boundary calls measured')
    if not any(e['count'] for e in last['entries'] if e['family']=='lua'):
        raise ValueError('No Lua calls measured')
    if not any(e['external_count'] for e in last['entries'] if e['family']=='export'):
        raise ValueError('No export calls measured')
    totals = {}
    for family in ('cpp', 'cpp_helper', 'lua', 'export'):
        rows = [e for e in last['entries'] if e['family']==family]
        totals[family] = dict(catalog_entries=len(rows), exercised_total=sum(e['count']>0 for e in rows),
                              calls_total=sum(e['count'] for e in rows),
                              exercised_external=sum(e['external_count']>0 for e in rows),
                              calls_external=sum(e['external_count'] for e in rows))
    return dict(status='PASS', directory=str(directory), build_id=last['build_id'], pid=last['pid'],
                turn_markers=markers, absolute_turns=absolute_turns,
                totals=totals, allocations=last['allocations'], measurement=last['measurement'],
                exercised_entries=[e for e in last['entries'] if
                                   (e['count'] if e['family']=='lua' else e['external_count'])],
                reports={p.name: dict(sha256=sha(p), bytes=p.stat().st_size)
                         for p in sorted(directory.glob('cl0-*')) if p.is_file()})


def measure(args, number):
    out = args.out.resolve()/f'run-{number}'
    out.mkdir(parents=True, exist_ok=False)
    scenario = ROOT/'stand/scenarios'/('tiny_map_policy_completion.json' if args.turns else 'tiny_map_city_five_turns.json')
    experiment = run.read_experiment(str(scenario))
    fixture = (scenario.parent/experiment['fixture']['path']).resolve()
    assert sha(fixture) == experiment['fixture']['sha256']
    inputs = {}
    for source, filename in ((args.db_source,'gameplay.db'),(args.text_source,'localization.db')):
        run.sqlite_copy(str(source), str(out/filename))
        inputs[filename] = dict(source=str(source), source_sha256=sha(source), copy_sha256=sha(out/filename))
    (out/'map.lua').write_bytes(fixture.read_bytes())
    inputs['fixture'] = dict(path=str(fixture), sha256=sha(fixture))
    inputs['scenario'] = dict(path=str(scenario), sha256=sha(scenario), prefix_through='turn_10' if args.turns else None)
    inputs['dll'] = dict(path=str(args.dll), sha256=sha(args.dll))
    inputs['host'] = dict(path=str(args.host), sha256=sha(args.host))
    command = [str(args.host.resolve()), '--mode','new','--out',str(out),'--dll',str(args.dll.resolve()),
               '--db',str(out/'gameplay.db'),'--text',str(out/'localization.db'),'--map',str(out/'map.lua'),
               '--game',run.DEFAULTS['game'],'--seed','12345','--intro-greeting','close']
    actions = experiment['actions']
    if args.turns:
        last = next(i for i,a in enumerate(actions) if a['type']=='checkpoint' and a['params']['name']=='turn_10')
        actions = actions[:last+1]
        assert actions[-1]['turn']==10 and sum(a['type']=='end_turn' for a in actions)==10
    (out/'actions.txt').write_text(run.action_text(actions), encoding='ascii')
    inputs['actions'] = dict(sha256=sha(out/'actions.txt'))
    command += ['--actions',str(out/'actions.txt'),'--command','none']
    receipt = dict(command=command, inputs=inputs, started_utc=datetime.now(timezone.utc).isoformat())
    write(out/'measurement-manifest.json',receipt)
    with x86_slot(args.out/'process-gate.jsonl'):
        while True:
            blockers = pipeline.engines_running()
            with (args.out/'pipeline-gate.jsonl').open('a',encoding='utf-8') as stream:
                stream.write(json.dumps(dict(utc=time.time(), blockers=blockers, command=command))+'\n')
            if not blockers:
                break
            print('Waiting for pipeline engines:', blockers, flush=True)
            time.sleep(5)
        with (out/'host.log').open('wb') as log:
            process = subprocess.Popen(command,cwd=out,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            receipt['pid'] = process.pid
            write(out/'measurement-manifest.json',receipt)
            # No timeout kill: CL0 must wait for x86 engines, including its own.
            receipt['exit_code'] = process.wait()
    result = json.loads((out/'result.json').read_text())
    verdict, reasons = run.judge(result,receipt['exit_code'],False,'new',turns=0,
                               command='none',run_dir=str(out),actions=actions)
    if result.get('error'):
        reasons.append(result['error'])
    receipt.update(verdict=verdict,reasons=reasons,ended_utc=datetime.now(timezone.utc).isoformat())
    write(out/'measurement-manifest.json',receipt)
    print(out,verdict,reasons,flush=True)
    if verdict != 'PASS':
        raise RuntimeError(f'Measurement failed: {out}: {reasons}')
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dll',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--repeat',type=int,default=1,choices=(1,2))
    parser.add_argument('--turns',type=int,choices=(10,))
    parser.add_argument('--host',type=Path,default=ROOT/'host/out/civ5host.exe')
    parser.add_argument('--db-source',type=Path,default=ROOT.with_name('civ5')/'host/work/modded.db')
    parser.add_argument('--text-source',type=Path,default=ROOT.with_name('civ5')/'host/work/localization.db')
    args=parser.parse_args()
    directories=[measure(args,n) for n in range(1,args.repeat+1)]
    if len(directories)>1:
        result=compare(directories)
        write(args.out/'repeatability.json',result)
        if result['status']!='PASS':
            raise RuntimeError('Repeatability failed')
    if args.turns:
        write(args.out/'surface.json',surface(directories[-1],args.turns))


if __name__=='__main__':
    main()
