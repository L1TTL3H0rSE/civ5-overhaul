"""C4t per-build regression receipt: M1, M2, SV, vectors and the unchanged CL8 M3 stop."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from c4b_profile import OUT, REPO, identity
from c4h_observe import summarize
from sv_gate import disk_gate
from sv_storage import copy_file, prepare_run, write
from sv_storage import C4P_RUNS


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def usage():
    files = {}
    for root in (OUT, C4P_RUNS.parent):
        for path in root.rglob('*'):
            if path.is_file():
                stat = path.stat()
                files[stat.st_dev, stat.st_ino] = stat.st_size
    return sum(files.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--build-source', type=Path, help='preserved build directory; default current client/out')
    parser.add_argument('--c4s', action='store_true', help='require the native C4s control/submission/GPU receipt')
    parser.add_argument('--existing', action='store_true', help='finish reporting and M3 after fully completed M1/M2/SV/C4 outputs')
    args = parser.parse_args()
    build_source = (args.build_source or OUT).resolve()
    assert args.step.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c4t'
    assert subprocess.check_output(['git', 'branch', '--show-current'], text=True).strip() == 'codex/C4t'
    assert C4P_RUNS.resolve().is_relative_to(Path('E:/civ5-c4t-20261016'))
    # M1/vector fixtures also create guarded DB copies: run every native process
    # below a physical E: cwd, keeping the no-reparse-point guard unchanged.
    alias = OUT / 'core/runs' / ('checks-' + args.step)
    if args.existing:
        root = alias.resolve()
        out = root / 'client/out'
        assert read(out / ('m2-' + args.step) / 'm2-core.json')['close_success']
    else:
        root, out, _ = prepare_run('checks-' + args.step, 'm2-profile.json', ('c3c-profile.json', 'sv-profile.json'))
        (root / 'client/tools').mkdir()
        for source in (REPO / 'client/tools').glob('*.py'):
            copy_file(source, root / 'client/tools' / source.name)
        for name in ('client.exe', 'r1_lua.dll', 'build.json', 'm2-source-freeze.json', 'm2-deployment.json', 'sv-camera.json', 'sv-c4f-camera.json'):
            copy_file((build_source if name in ('client.exe', 'r1_lua.dll', 'build.json') else OUT) / name, out / name)
        # Historical vector snapshots can be older than M1's profile.
        for folder in ('data', 'userdata'):
            (out / folder).mkdir(exist_ok=True)
            for source in (OUT / folder).glob('*.db'):
                target = out / folder / source.name
                if target.exists():
                    assert identity(target)['sha256'] == identity(source)['sha256']
                else:
                    copy_file(source, target)
    env = dict(os.environ, GIT_DIR=subprocess.check_output(['git', 'rev-parse', '--absolute-git-dir'], cwd=REPO, text=True).strip())
    commands = [dict(name='reuse completed checks', artifacts=[identity(out / name) for name in
        ('sv-vectors.json', 'm2-c4-vectors.json', 'm2-' + args.step + '/commands.json')])] if args.existing else []
    if not args.existing:
        assert identity(out / 'client.exe')['sha256'] == identity(build_source / 'client.exe')['sha256']

    def run(name, argv, allowed=(0,)):
        if name in ('m2', 'm3'):
            while True:
                active = subprocess.run(['powershell', '-NoProfile', '-Command',
                    'Get-Process client,civ5host64 -ErrorAction SilentlyContinue | Select-Object Id,Path | ConvertTo-Json -Compress'],
                    capture_output=True, text=True)
                if not active.stdout.strip():
                    break
                commands.append(dict(name='native process wait', seconds=60, active=active.stdout.strip()))
                print('WAIT 60 s for native process: ' + active.stdout.strip(), flush=True)
                time.sleep(60)
        reserve = 1024**3 if name in ('m2', 'm3') else 64 * 1024**2
        assert usage() + reserve < 20 * 1024**3, 'C4t E: storage budget/reserve reached; preserve attempts'
        disk_gate(name)
        started = time.time()
        log = OUT / ('c4t-' + args.step + '-' + name + '.log')
        assert not log.exists(), 'fresh attempt name required'
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run(list(map(str, argv)), cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, argv=list(map(str, argv)), exit=result.returncode,
                             seconds=time.time()-started, log=identity(log)))
        write(OUT / ('c4t-' + args.step + ('-resume' if args.existing else '') + '-commands.json'), commands)
        print(name, result.returncode, flush=True)
        assert result.returncode in allowed, str(log)

    if not args.existing:
        run('m2', [sys.executable, 'client/tools/c4b_check.py', args.step, '--no-build'])
    directory = out / ('m2-' + args.step)
    executable = identity(out / 'client.exe')
    m1 = read(directory / 'm1.json')
    assert m1['executable']['sha256'] == executable['sha256']
    assert m1['vectors']['PASS'] == 707 and m1['vectors']['FAIL'] == 0
    assert m1['self_test_exit'] == 0 and m1['matches_c3f']
    if not args.existing:
        run('sv', [sys.executable, 'client/tools/run_sv_vectors.py'], (0, 1))
    sv = read(out / 'sv-vectors.json')
    assert len(sv['vectors']) == 1068 and sv['executable']['sha256'] == executable['sha256']
    assert sv['PASS'] >= 915 and sv['FAIL'] <= 22 and sv['NOT RUN'] <= 131
    previous = read(REPO / 'stand/evidence/c4t-m2.json')['checkpoints'] if (REPO / 'stand/evidence/c4t-m2.json').exists() else []
    if previous:
        baseline = read(Path(previous[0]['runtime_root']) / 'client/out/sv-vectors.json')
        current = {r['id']: r['status'] for r in sv['vectors']}
        assert all(current[r['id']] in (r['status'], 'PASS') for r in baseline['vectors']), 'SV per-ID regression'
    copy_file(out / 'sv-vectors.json', directory / 'sv-vectors.json')
    for suite in ('default', 'c4o', 'c7c', 'c4q', 'c4s'):
        for self_test in (False, True):
            run('schema-' + suite + ('-self' if self_test else '') + ('-resume' if args.existing else ''),
                [sys.executable, 'client/tools/contract_vectors.py'] + ([] if suite == 'default' else ['--suite', suite]) +
                (['--self-test'] if self_test else []))
    if not args.existing:
        run('c4', [sys.executable, 'client/tools/run_c4_vectors.py', '--all', '--loaded-checkpoint', args.step], (0, 1))
    c4 = read(out / 'm2-c4-vectors.json')
    assert len(c4['vectors']) == 1840
    # The deleted C4r ModsDB snapshot is not replaced by a new historical pin.
    # Keep the original failed identity guard visible in this supplementary suite.
    failures = [(r['id'], r['errors']) for r in c4['vectors'] if r['status'] == 'FAIL']
    assert not failures or failures == [('C4-VFS.owner-import-and-fallthrough-winners', ['C4j ModsDB identity differs'])]
    assert c4['PASS'] >= 1606 and c4['NOT RUN'] <= 233
    copy_file(out / 'm2-c4-vectors.json', directory / 'c4-vectors.json')
    if not args.step.startswith('baseline'):
        run('c4q-lua', [sys.executable, 'client/tools/c4r_vectors.py'])
    if args.c4s:
        run('c4s-renderer', [sys.executable, 'client/tools/c4t_vectors.py'])
        c4s = read(out / 'c4t-vectors/summary.json')
        assert c4s['executable']['sha256'] == executable['sha256']
        assert (c4s['PASS'],c4s['FAIL'],c4s['NOT RUN']) == (136,0,5)
        assert all(r['status'] == 'PASS' for r in c4s['regular_mip_checks'])
    observed = summarize(alias / 'client/out' / ('m2-' + args.step))
    write(directory / 'c4t-observed.json', observed)
    complete = sorted(r['manifest_id'] for r in observed['contexts']['ledger'] if r['complete'])
    inherited = read(REPO / 'stand/evidence/c4r-m2.json')['checkpoints'][-1]['m2']['complete']
    assert set(inherited) <= set(complete) and len(complete) >= 116
    if previous:
        assert set(previous[-1]['m2']['complete']) <= set(complete), 'earlier C4t row regressed'
    assert observed['addins']['executed'] == (22 if args.step.startswith('baseline') else 21)
    assert observed['addins']['completed'] >= (20 if args.step.startswith('baseline') else 19)
    record = dict(step=args.step, runtime_root=str(root), executable=executable, build=identity(out / 'build.json'),
        m1=dict(vectors=m1['vectors'], self_test_exit=m1['self_test_exit'], frames=m1['frames']),
        sv={k: sv[k] for k in ('PASS', 'FAIL', 'NOT RUN')},
        c4={k: c4[k] for k in ('PASS', 'FAIL', 'NOT RUN')}, commands=commands,
        m2=dict(complete=complete, count=len(complete), target=125, addins_executed=observed['addins']['executed'],
                addins_completed=observed['addins']['completed'], ledger=identity(directory / 'c4t-observed.json')),
        frames=observed['frames'], status='PARTIAL')
    if not args.step.startswith('baseline'):
        record['c4q_lua'] = identity(out / 'c4r-vectors/summary.json')
    if args.c4s:
        record['c4s_renderer'] = identity(out / 'c4t-vectors/summary.json')
    try:
        name = args.step + '-m3'
        run('m3', [sys.executable, 'client/tools/c4b_check.py', name, '--no-build', '--reuse-m1', args.step, '--resume', '--m3'])
        m3dir = out / ('m2-' + name)
        m3 = read(m3dir / 'm3-ui-run.json')
        original = read(REPO / 'stand/evidence/c5d-m3.json')
        observation = identity(out / 'core/runs' / name / 'client/out/run/obs_step_1_p0.json')
        assert observation['sha256'] == original['pending_prefix']['client_observation']['sha256']
        assert m3['status'] == 'BLOCKED'
        assert 'GameplayUtilities.lua:24: core calls cannot reenter an engine operation' in m3['reason']
        assert m3['decisions_completed'] == 0 and m3['actions_completed'] == 0
        first = m3['checkpoints']['T128-leader-1']['legal']
        assert first['turn'] == 128 and first['phase'] == 'diplomacy'
        assert first['diplomacy']['from'] == 9 and first['diplomacy']['state'] == 12
        assert len(m3['pending_messages']) == 1 and m3['pending_messages'][0][:2] == [9, 12]
        assert len(m3['pending_dispatch']) == 1 and m3['pending_dispatch'][0]['result'] == -1
        record['m3_boundary'] = dict(status='KEPT', observation=observation,
            report=identity(m3dir / 'm3-ui-run.json'), reason=m3['reason'],
            turn=first['turn'], speaker=first['diplomacy']['from'], state=first['diplomacy']['state'])
        record['status'] = 'PASS'
    finally:
        record['storage_bytes'] = usage()
        assert record['storage_bytes'] < 20 * 1024**3
        copy_file(out / 'build.json', directory / 'build.json')
        write(directory / 'c4t-checkpoint.json', record)
        target = REPO / 'stand/evidence/c4t-m2.json'
        evidence = read(target) if target.exists() else dict(schema='C4t-M2-1', status='PARTIAL',
            branch='codex/C4t', launch_head='e868d9309a9a2a6b7b9b76b0694fba4c2583c164',
            started_utc='2026-10-16T09:53:58Z', checkpoints=[])
        assert not any(c['step'] == args.step for c in evidence['checkpoints'])
        evidence['checkpoints'].append(record)
        data = json.dumps(evidence, indent=2) + '\n'
        assert len(data.encode()) <= 1 << 20
        target.write_text(data, encoding='utf-8')
    print('PASS', args.step, 'M1 707/707 + P2; M2', len(complete), '/125; SV/C4 kept; schemas; M3 boundary')


if __name__ == '__main__':
    main()
