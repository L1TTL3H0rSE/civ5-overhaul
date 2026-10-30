"""C5g per-build gates in physical E: directories; retain every attempted result."""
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

TASK = REPO.name[5:] if REPO.name in ('civ5-c5h', 'civ5-c5i', 'civ5-c5j', 'civ5-c5k', 'civ5-c5l', 'civ5-c5m', 'civ5-c5n', 'civ5-c5o', 'civ5-c5q', 'civ5-c5r', 'civ5-c5s', 'civ5-c5t', 'civ5-c5u', 'civ5-c5v', 'civ5-c5w', 'civ5-c5x', 'civ5-c5z') else 'c5g'
BRANCH = 'codex/C5Q' if TASK == 'c5q' else 'codex/C5' + TASK[-1]  # C5q's branch is upper-case
STORAGE = Path('E:/civ5-' + TASK + ('-20261021' if TASK == 'c5x' else '-20261020' if TASK in ('c5s', 'c5t', 'c5u', 'c5v', 'c5w') else '-20261019' if TASK in ('c5o', 'c5q', 'c5r') else '-20261018' if TASK in ('c5j', 'c5k', 'c5l', 'c5m', 'c5n') else '-20261017'))
if TASK == 'c5z':
    STORAGE = Path(os.environ.get('CIV5_PLAY_ROOT', 'E:/civ5-c5z-20261021'))



def memory_summary(out):
    """C5w: peak private/commit of the client from its c5w-memory.jsonl; the cap stop (exit 86) with its reason."""
    rows = [json.loads(line) for line in (out / 'c5w-memory.jsonl').read_text().splitlines()] if (out / 'c5w-memory.jsonl').exists() else []
    if not rows:
        return dict(status='NO JOURNAL')
    gate = next((r['gate'] for r in rows if 'gate' in r), None)
    return dict(peak_private_mb=max(r['private_mb'] for r in rows), peak_commit_mb=max(r['peak_commit_mb'] for r in rows),
                cap_mb=next((r['cap_mb'] for r in rows if 'cap_mb' in r), None), samples=len(rows), gate=gate)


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
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum()
    assert REPO.name == 'civ5-' + TASK
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == BRANCH
    if args.existing:
        root = (OUT / 'core/runs' / ('checks-' + args.step)).resolve()
        out = root / 'client/out'
        assert identity(out / 'client.exe')['sha256'] == identity(OUT / 'client.exe')['sha256']
    else:
        root, out, _ = prepare_run('checks-' + args.step, 'm2-profile.json', ('c3c-profile.json', 'sv-profile.json'))
        (root / 'client/tools').mkdir()
        for source in (REPO / 'client/tools').glob('*.py'):
            copy_file(source, root / 'client/tools' / source.name)
        for name in ('client.exe', 'r1_lua.dll', 'build.json', 'm2-source-freeze.json', 'm2-deployment.json', 'sv-camera.json', 'sv-c4f-camera.json'):
            copy_file(OUT / name, out / name)
        for folder in ('data', 'userdata'):
            (out / folder).mkdir(exist_ok=True)
            for source in (OUT / folder).glob('*.db'):
                target = out / folder / source.name
                if target.exists():
                    assert identity(target)['sha256'] == identity(source)['sha256']
                else:
                    copy_file(source, target)
    executable = identity(out / 'client.exe')
    env = dict(os.environ, GIT_DIR=subprocess.check_output(['git', 'rev-parse', '--absolute-git-dir'], cwd=REPO, text=True).strip(),
        CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0', CIV5_STATE_DUMP='1')
    receipt = dict(step=args.step, runtime_root=str(root), executable=executable, build=identity(out / 'build.json'), commands=[], status='RUNNING',
        environment={k:v for k,v in env.items() if k in ('CIV5_R1_JOURNAL_SUMMARY','CIV5_R1_JOURNAL_PERSISTENT','CIV5_R7_PERF','CIV5_STATE_DUMP')})
    destination = OUT / (TASK + '-' + args.step + '.json')
    if args.existing:
        old = read(destination)
        archive = destination.with_name(destination.stem + '-before-resume.json')
        assert not archive.exists(), 'preserve prior attempt'
        copy_file(destination, archive)
        receipt['previous_attempt'] = identity(archive)
        receipt['commands'] = old['commands']

    def run(name, argv, allowed=(0,)):
        assert usage() + (1 << 30) < 30 * 1024**3, 'storage reserve exhausted; preserve all attempts'
        disk_gate(name)
        started = time.time()
        log = OUT / (TASK + '-' + args.step + '-' + name + '.log')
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
        for suite in ('default', 'c5e', 'c4o', 'c7c', 'c4q', 'c4s', 'm4'):
            for self_test in (False, True):
                if args.existing:
                    name = 'schema-' + suite + ('-self' if self_test else '')
                    assert any(r['name'] == name and r['exit'] == 0 for r in receipt['commands'])
                    continue
                run('schema-' + suite + ('-self' if self_test else '') + ('-resume' if args.existing else ''),
                    [sys.executable, 'client/tools/contract_vectors.py'] + ([] if suite == 'default' else ['--suite', suite]) +
                    (['--self-test'] if self_test else []))
        observed = summarize(OUT / 'core/runs' / ('checks-' + args.step) / 'client/out' / ('m2-' + args.step))
        write(directory / (TASK + '-observed.json'), observed)
        complete = sorted(r['manifest_id'] for r in observed['contexts']['ledger'] if r['complete'])
        prior = read(REPO / 'stand/evidence/c5f-m3.json')['checkpoints'][-1]['m2']['complete']
        receipt['m2'] = dict(complete=complete, count=len(complete), target=125,
            gained=sorted(set(complete)-set(prior)), lost=sorted(set(prior)-set(complete)),
            addins_executed=observed['addins']['executed'], addins_completed=observed['addins']['completed'],
            ledger=identity(directory / (TASK + '-observed.json')))
        receipt['frames'] = observed['frames']
        assert len(complete) >= 119 and observed['addins']['executed'] == 21
        name = args.step + '-m3'
        run('m3', [sys.executable, 'client/tools/c4b_check.py', name, '--no-build', '--reuse-m1', args.step, '--resume', '--m3'])
        m3dir = out / ('m2-' + name)
        m3 = read(m3dir / 'm3-ui-run.json')
        observation = identity(out / 'core/runs' / name / 'client/out/run/obs_step_1_p0.json')
        receipt['m3'] = dict(status=m3['status'], reason=m3.get('reason'), decisions=m3['decisions_completed'],
            actions=m3['actions_completed'], report=identity(m3dir / 'm3-ui-run.json'), pending_observation=observation)
        receipt['status'] = 'PASS' if m3['status'] == 'PASS' else 'PARTIAL'
    except Exception as error:
        receipt['status'] = 'FAIL'
        receipt['error'] = str(error)
        raise
    finally:
        receipt['storage_bytes'] = usage()
        receipt['memory'] = memory_summary(out)  # C5w: client peak memory and the cap stop of all commands
        write(destination, receipt)
        print(receipt['status'], args.step, flush=True)


if __name__ == '__main__':
    main()
