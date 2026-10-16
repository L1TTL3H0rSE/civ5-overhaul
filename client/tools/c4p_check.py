"""C4p per-build regression receipt: M1, M2, SV, vectors and the unchanged CL8 M3 stop."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from c4b_profile import OUT, REPO, identity
from c4h_observe import summarize
from sv_gate import disk_gate
from sv_storage import copy_file, write


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def usage():
    files = {}
    for root in (OUT, REPO / 'host/work/astra/20261016-c4p'):
        for path in root.rglob('*'):
            if path.is_file():
                stat = path.stat()
                files[stat.st_dev, stat.st_ino] = stat.st_size
    return sum(files.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c4p'
    assert subprocess.check_output(['git', 'branch', '--show-current'], text=True).strip() == 'codex/C4p'
    commands = []

    def run(name, argv, allowed=(0,)):
        reserve = 1024**3 if name in ('m2', 'm3') else 64 * 1024**2
        assert usage() + reserve < 10 * 1024**3, 'C4p storage budget/reserve reached; preserve attempts'
        disk_gate(name)
        started = time.time()
        log = OUT / ('c4p-' + args.step + '-' + name + '.log')
        assert not log.exists(), 'fresh attempt name required'
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run(list(map(str, argv)), cwd=REPO, stdout=stream, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, argv=list(map(str, argv)), exit=result.returncode,
                             seconds=time.time()-started, log=identity(log)))
        print(name, result.returncode, flush=True)
        assert result.returncode in allowed, str(log)

    run('m2', [sys.executable, 'client/tools/c4b_check.py', args.step, '--no-build'])
    directory = OUT / ('m2-' + args.step)
    executable = identity(OUT / 'client.exe')
    m1 = read(directory / 'm1.json')
    assert m1['executable']['sha256'] == executable['sha256']
    assert m1['vectors']['PASS'] == 707 and m1['vectors']['FAIL'] == 0
    assert m1['self_test_exit'] == 0 and m1['matches_c3f']
    run('sv', [sys.executable, 'client/tools/run_sv_vectors.py'], (0, 1))
    sv = read(OUT / 'sv-vectors.json')
    assert len(sv['vectors']) == 1068 and sv['executable']['sha256'] == executable['sha256']
    assert sv['PASS'] >= 915 and sv['FAIL'] <= 22 and sv['NOT RUN'] <= 131
    copy_file(OUT / 'sv-vectors.json', directory / 'sv-vectors.json')
    for suite in ('default', 'c4o', 'c7c'):
        for self_test in (False, True):
            run('schema-' + suite + ('-self' if self_test else ''),
                [sys.executable, 'client/tools/contract_vectors.py'] + ([] if suite == 'default' else ['--suite', suite]) +
                (['--self-test'] if self_test else []))
    run('c4', [sys.executable, 'client/tools/run_c4_vectors.py', '--all', '--loaded-checkpoint', args.step], (0, 1))
    c4 = read(OUT / 'm2-c4-vectors.json')
    assert len(c4['vectors']) == 1840 and c4['FAIL'] == 0 and c4['PASS'] >= 1607
    copy_file(OUT / 'm2-c4-vectors.json', directory / 'c4-vectors.json')
    observed = summarize(directory)
    write(directory / 'c4p-observed.json', observed)
    complete = sorted(r['manifest_id'] for r in observed['contexts']['ledger'] if r['complete'])
    inherited = read(REPO / 'stand/evidence/c5d-m3.json')['checkpoints'][-1]['m2']['complete']
    assert set(inherited) <= set(complete) and len(complete) >= 110
    assert observed['addins']['executed'] == 22 and observed['addins']['completed'] >= 20
    record = dict(step=args.step, executable=executable, build=identity(OUT / 'build.json'),
        m1=dict(vectors=m1['vectors'], self_test_exit=m1['self_test_exit'], frames=m1['frames']),
        sv={k: sv[k] for k in ('PASS', 'FAIL', 'NOT RUN')},
        c4={k: c4[k] for k in ('PASS', 'FAIL', 'NOT RUN')}, commands=commands,
        m2=dict(complete=complete, count=len(complete), target=125, addins_executed=observed['addins']['executed'],
                addins_completed=observed['addins']['completed'], ledger=identity(directory / 'c4p-observed.json')),
        frames=observed['frames'], status='PARTIAL')
    try:
        name = args.step + '-m3'
        run('m3', [sys.executable, 'client/tools/c4b_check.py', name, '--no-build', '--reuse-m1', args.step, '--resume', '--m3'])
        m3dir = OUT / ('m2-' + name)
        m3 = read(m3dir / 'm3-ui-run.json')
        original = read(REPO / 'stand/evidence/c5d-m3.json')
        observation = identity(OUT / 'core/runs' / name / 'client/out/run/obs_step_1_p0.json')
        assert observation['sha256'] == original['pending_prefix']['client_observation']['sha256']
        assert m3['status'] == 'BLOCKED'
        assert 'GameplayUtilities.lua:24: core calls cannot reenter an engine operation' in m3['reason']
        assert m3['decisions_completed'] == 0 and m3['actions_completed'] == 0
        record['m3_boundary'] = dict(status='KEPT', observation=observation,
            report=identity(m3dir / 'm3-ui-run.json'), reason=m3['reason'])
        record['status'] = 'PASS'
    finally:
        record['storage_bytes'] = usage()
        assert record['storage_bytes'] < 10 * 1024**3
        copy_file(OUT / 'build.json', directory / 'build.json')
        write(directory / 'c4p-checkpoint.json', record)
        target = REPO / 'stand/evidence/c4p-m2.json'
        evidence = read(target) if target.exists() else dict(schema='C4p-M2-1', status='PARTIAL',
            branch='codex/C4p', launch_head='59047bbddb41cd13b8207860e056a400c972808f',
            started_utc='2026-10-16T01:00:13Z', checkpoints=[])
        assert not any(c['step'] == args.step for c in evidence['checkpoints'])
        evidence['checkpoints'].append(record)
        data = json.dumps(evidence, indent=2) + '\n'
        assert len(data.encode()) <= 1 << 20
        target.write_text(data, encoding='utf-8')
    print('PASS', args.step, 'M1 707/707 + P2; M2', len(complete), '/125; SV/C4 kept; schemas; M3 boundary')


if __name__ == '__main__':
    main()
