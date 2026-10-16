"""C7d per-build gates in physical E: directories; retain every attempted result."""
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

STORAGE = Path('E:/civ5-c7d-20261016')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def usage():
    files = {}
    for path in STORAGE.rglob('*'):
        if path.is_file():
            stat = path.stat()
            files[stat.st_dev, stat.st_ino] = stat.st_size
    return sum(files.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--existing', action='store_true', help='reuse only this build completed M1/M2/SV gates')
    parser.add_argument('--m4-run', help='also report the completed same-build M4/SV context ledger; never replace baseline M2')
    parser.add_argument('--recorded-build', action='store_true', help='resume checks of the preserved immutable build recorded by this step')
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c7d'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C7d'
    if args.existing:
        root = (OUT / 'core/runs' / ('checks-' + args.step)).resolve()
        out = root / 'client/out'
        expected = read(OUT / ('c7d-' + args.step + '.json'))['executable'] if args.recorded_build else identity(OUT / 'client.exe')
        assert identity(out / 'client.exe')['sha256'] == expected['sha256']
    else:
        assert not args.recorded_build
        build_source = OUT
        runtime_receipt = OUT / ('c7d-run-' + args.step + '.json')
        if runtime_receipt.exists():
            runtime = read(runtime_receipt)
            build_source = (Path(runtime['cwd']) / 'client/out').resolve(strict=True)
            assert build_source.is_relative_to(STORAGE)
            assert identity(build_source / 'client.exe')['sha256'] == runtime['executable']['sha256']
        root, out, _ = prepare_run('checks-' + args.step, 'm2-profile.json', ('c3c-profile.json', 'sv-profile.json'))
        (root / 'client/tools').mkdir()
        for source in (REPO / 'client/tools').glob('*.py'):
            copy_file(source, root / 'client/tools' / source.name)
        for name in ('client.exe', 'r1_lua.dll', 'build.json', 'm2-source-freeze.json', 'm2-deployment.json', 'sv-camera.json', 'sv-c4f-camera.json'):
            copy_file((build_source if name in ('client.exe', 'build.json') else OUT) / name, out / name)
        for folder in ('data', 'userdata'):
            (out / folder).mkdir(exist_ok=True)
            for source in (OUT / folder).glob('*.db'):
                target = out / folder / source.name
                if target.exists():
                    assert identity(target)['sha256'] == identity(source)['sha256']
                else:
                    copy_file(source, target)
    executable = identity(out / 'client.exe')
    m4_directory = None
    if args.m4_run:
        assert args.m4_run.replace('-', '').isalnum()
        previous = read(OUT / ('c7d-run-' + args.m4_run + '.json'))
        assert previous['executable']['sha256'] == executable['sha256'] and previous['exit'] in (0, 2)
        m4_directory = OUT / 'core/runs' / ('m4-' + args.m4_run) / 'client/out'
        assert m4_directory.resolve() == (Path(previous['cwd']) / 'client/out').resolve()
        assert m4_directory.resolve().is_relative_to(STORAGE)
        assert read(m4_directory / 'm4-ui.json')['status'] == 'PASS'
        assert read(m4_directory / 'm2-core.json')['close_success']
    env = dict(os.environ, GIT_DIR=subprocess.check_output(['git', 'rev-parse', '--absolute-git-dir'], cwd=REPO, text=True).strip(),
        CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0', CIV5_STATE_DUMP='1')
    receipt = dict(step=args.step, runtime_root=str(root), executable=executable, build=identity(out / 'build.json'), commands=[], status='RUNNING',
        environment={k:v for k,v in env.items() if k in ('CIV5_R1_JOURNAL_SUMMARY','CIV5_R1_JOURNAL_PERSISTENT','CIV5_R7_PERF','CIV5_STATE_DUMP')})
    destination = OUT / ('c7d-' + args.step + '.json')
    if args.existing:
        old = read(destination)
        archive = destination.with_name(destination.stem + '-before-resume.json')
        assert not archive.exists(), 'preserve prior attempt'
        copy_file(destination, archive)
        receipt['previous_attempt'] = identity(archive)
        receipt['commands'] = old['commands']

    def run(name, argv, allowed=(0,)):
        assert usage() + (1 << 30) < 30 * 1024**3, 'C7d storage reserve exhausted; preserve all attempts'
        disk_gate(name)
        started = time.time()
        log = OUT / ('c7d-' + args.step + '-' + name + '.log')
        assert not log.exists(), 'fresh attempt name required: ' + str(log)
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run(list(map(str, argv)), cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
        receipt['commands'].append(dict(name=name, argv=list(map(str, argv)), exit=result.returncode,
            seconds=time.time()-started, log=identity(log)))
        write(destination, receipt)
        print(name, result.returncode, flush=True)
        assert result.returncode in allowed, str(log)

    try:
        if not args.existing:
            run('m2', [sys.executable, 'client/tools/c4b_check.py', args.step, '--no-build'], (0, 1))
        directory = out / ('m2-' + args.step)
        m1 = read(directory / 'm1.json')
        assert m1['executable']['sha256'] == executable['sha256']
        assert m1['vectors']['PASS'] == 707 and m1['vectors']['FAIL'] == 0 and m1['self_test_exit'] == 0 and m1['matches_c3f']
        receipt['m1'] = {k:m1[k] for k in ('vectors', 'self_test_exit', 'frames', 'matches_c3f')}
        if not args.existing:
            run('sv', [sys.executable, 'client/tools/run_sv_vectors.py'], (0, 1))
        sv = read(out / 'sv-vectors.json')
        assert len(sv['vectors']) == 1068 and sv['executable']['sha256'] == executable['sha256']
        assert (sv['PASS'],sv['FAIL'],sv['NOT RUN']) == (915,22,131), 'inherited SV outcomes changed'
        receipt['sv'] = {k:sv[k] for k in ('PASS', 'FAIL', 'NOT RUN')}
        for suite in ('default', 'm4', 'c7c'):
            for self_test in (False, True):
                if args.existing:
                    name = 'schema-' + suite + ('-self' if self_test else '')
                    assert any(r['name'] == name and r['exit'] == 0 for r in receipt['commands'])
                    continue
                run('schema-' + suite + ('-self' if self_test else '') + ('-resume' if args.existing else ''),
                    [sys.executable, 'client/tools/contract_vectors.py'] + ([] if suite == 'default' else ['--suite', suite]) +
                    (['--self-test'] if self_test else []))
        baseline = OUT / 'core/runs' / ('checks-' + args.step) / 'client/out' / ('m2-' + args.step)
        if not (baseline / 'm2-core.json').exists():
            # Resume an older interrupted report whose M1 command omitted native M2.
            assert args.existing
            repair = args.step + '-baseline'
            run('m2-repair', [sys.executable, 'client/tools/c4b_check.py', repair, '--no-build', '--reuse-m1', args.step], (0, 1))
            baseline = baseline.parent / ('m2-' + repair)
        observed = summarize(baseline)
        write(directory / 'c7d-observed.json', observed)
        complete = sorted(r['manifest_id'] for r in observed['contexts']['ledger'] if r['complete'])
        prior = read(REPO / 'stand/evidence/c4t-m2.json')['checkpoints'][-1]['m2']['complete']
        receipt['m2'] = dict(complete=complete, count=len(complete), target=125,
            gained=sorted(set(complete)-set(prior)), lost=sorted(set(prior)-set(complete)),
            addins_executed=observed['addins']['executed'], addins_completed=observed['addins']['completed'],
            ledger=identity(directory / 'c7d-observed.json'))
        receipt['frames'] = observed['frames']
        if m4_directory:
            extended = summarize(m4_directory)
            extended_ids = sorted(r['manifest_id'] for r in extended['contexts']['ledger'] if r['complete'])
            receipt['m4_contexts'] = dict(count=len(extended_ids), complete=extended_ids,
                lost_from_baseline=sorted(set(complete)-set(extended_ids)), directory=str(m4_directory),
                receipt=identity(OUT / ('c7d-run-' + args.m4_run + '.json')))
        assert len(complete) >= 119 and observed['addins']['executed'] == 21
        name = args.step + '-m3'
        run('m3', [sys.executable, 'client/tools/c4b_check.py', name, '--no-build', '--reuse-m1', args.step, '--resume', '--m3'])
        m3dir = out / ('m2-' + name)
        m3 = read(m3dir / 'm3-ui-run.json')
        observation = identity(out / 'core/runs' / name / 'client/out/run/obs_step_1_p0.json')
        assert observation['sha256'] == read(REPO / 'stand/evidence/c5f-m3.json')['checkpoints'][-1]['m3']['pending_observation']['sha256']
        receipt['m3'] = dict(status=m3['status'], reason=m3.get('reason'), decisions=m3['decisions_completed'],
            actions=m3['actions_completed'], report=identity(m3dir / 'm3-ui-run.json'), pending_observation=observation)
        assert m3['status'] == 'BLOCKED' and m3['decisions_completed'] == 0 and m3['actions_completed'] == 0
        assert 'InfoTooltipInclude.lua:4482' in m3['reason']
        receipt['status'] = 'PASS' if m3['status'] == 'PASS' else 'PARTIAL'
    except Exception as error:
        receipt['status'] = 'FAIL'
        receipt['error'] = str(error)
        raise
    finally:
        receipt['storage_bytes'] = usage()
        write(destination, receipt)
        print(receipt['status'], args.step, flush=True)


if __name__ == '__main__':
    main()
