"""Retain each C5d build's measured regressions; schema checks are separate."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from c4b_profile import OUT, REPO, identity
from c4h_observe import summarize
from sv_gate import disk_gate
from sv_storage import STORAGE, copy_file, write


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def usage():
    files = {}
    for path in STORAGE.parent.rglob('*'):
        if path.is_file():
            stat = path.stat()
            files[stat.st_dev, stat.st_ino] = stat.st_size
    return sum(files.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--existing', action='store_true')
    parser.add_argument('--boundary', action='store_true', help='also remeasure the original C5b T128 stop')
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c5d'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C5d'
    commands = []

    def run(name, argv, allowed=(0,)):
        reserve = 2 * 1024**3 if name in ('m2', 'm3') else 0
        assert usage() + reserve < 10 * 1024**3, 'C5d storage budget/reserve reached; preserve all attempts'
        disk_gate(name)
        start = time.time()
        log = OUT / ('c5d-' + args.step + '-' + name + '.log')
        assert not log.exists(), 'fresh attempt name required'
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run(list(map(str, argv)), cwd=REPO, stdout=stream, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, argv=list(map(str, argv)), exit=result.returncode,
                             seconds=time.time()-start, log=identity(log)))
        print(name, result.returncode, flush=True)
        assert result.returncode in allowed, str(log)

    if not args.existing:
        run('m2', [sys.executable, 'client/tools/c4b_check.py', args.step, '--no-build'], (0, 1))
    directory = OUT / ('m2-' + args.step)
    m1 = read(directory / 'm1.json')
    executable = identity(OUT / 'client.exe')
    assert m1['executable']['sha256'] == executable['sha256']
    assert m1['vectors']['PASS'] == 707 and m1['self_test_exit'] == 0 and m1['matches_c3f']
    run('sv', [sys.executable, 'client/tools/run_sv_vectors.py'], (0, 1))
    sv = read(OUT / 'sv-vectors.json')
    assert len(sv['vectors']) == 1068 and sv['executable']['sha256'] == executable['sha256']
    assert (sv['PASS'], sv['FAIL'], sv['NOT RUN']) == (915, 22, 131), 'inherited SV outcome changed'
    copy_file(OUT / 'sv-vectors.json', directory / 'sv-vectors.json')
    for suite in ('default', 'c5e', 'c4o'):
        for self_test in (False, True):
            run('schema-' + suite + ('-self' if self_test else ''),
                [sys.executable, 'client/tools/contract_vectors.py'] + ([] if suite == 'default' else ['--suite', suite]) +
                (['--self-test'] if self_test else []))
    def persist(record):
        record['storage_bytes'] = usage()
        assert record['storage_bytes'] < 10 * 1024**3
        copy_file(OUT / 'build.json', directory / 'build.json')
        write(directory / 'c5d-checkpoint.json', record)
        target = REPO / 'stand/evidence/c5d-m3.json'
        evidence = read(target) if target.exists() else dict(schema='C5d-M3-1', status='PARTIAL',
            branch='codex/C5d', launch_head='b88bc50683a601226fb407d3012445c2474c7676',
            started_utc='2026-10-14T23:41:32Z', checkpoints=[], real_game_reference='NOT RUN: elevated Steam')
        assert not any(c['step'] == args.step for c in evidence['checkpoints'])
        evidence['checkpoints'].append(record)
        data = json.dumps(evidence, indent=2) + '\n'
        assert len(data.encode()) <= 1 << 20
        target.write_text(data, encoding='utf-8')

    base = dict(step=args.step, executable=executable, build=identity(OUT / 'build.json'),
        m1=dict(vectors=m1['vectors'], self_test_exit=m1['self_test_exit'], frames=m1['frames']),
        sv={k: sv[k] for k in ('PASS', 'FAIL', 'NOT RUN')}, commands=commands)
    if not (directory / 'm2-lua.json').exists():
        persist(dict(base, status='FAIL', m2=dict(status='NOT COMPLETED',
            reason='Native process stopped before UI diagnostics; see retained core.log and live traces'),
            core_log=identity(directory / 'core.log')))
        raise SystemExit('FAIL: M1/SV/schema gates retained; M2 did not finish')
    observed = summarize(directory)
    write(directory / 'c5d-observed.json', observed)
    complete = sorted(r['manifest_id'] for r in observed['contexts']['ledger'] if r['complete'])
    inherited = read(REPO / 'stand/evidence/c4m-m2.json')['checkpoints'][-1]['m2']['complete']
    record = dict(base,
        m2=dict(complete=complete, count=len(complete), target=125, addins_executed=observed['addins']['executed'],
                addins_completed=observed['addins']['completed'], ledger=identity(directory / 'c5d-observed.json')),
        frames=observed['frames'])
    if not (set(inherited) <= set(complete) and len(complete) >= 106 and observed['addins']['executed'] == 22):
        record['status'] = 'FAIL'
        record['m2']['lost_inherited_contexts'] = sorted(set(inherited) - set(complete))
        persist(record)
        raise SystemExit('FAIL: M2 regression retained in the checkpoint')
    if args.boundary:
        name = args.step + '-m3'
        try:
            run('m3', [sys.executable, 'client/tools/c4b_check.py', name, '--no-build',
                       '--reuse-m1', args.step, '--resume', '--m3'])
            m3dir = OUT / ('m2-' + name)
            m3 = read(m3dir / 'm3-ui-run.json')
            original = read(REPO / 'stand/evidence/c5b-m3.json')['comparison']['clients'][0]
            observation = identity(STORAGE / 'core/runs' / name / 'client/out/run/obs_step_1_p0.json')
            assert m3['commands'] and ' end_turn ' in m3['commands'][0]['request']
            assert observation['sha256'] == original['pending_observation']['sha256'], 'C5b pending observation changed'
            record['m3_boundary'] = dict(observation=observation, original=original['pending_observation'],
                                         report=identity(m3dir / 'm3-ui-run.json'))
        except Exception as error:
            record['status'] = 'PARTIAL'
            record['m3_boundary'] = dict(status='NOT QUALIFIED', error=str(error))
            persist(record)
            raise
    persist(record)
    print('PASS', args.step, 'M1 707/707 + P2; M2', len(complete), '/125; SV 1068 kept; schemas default/c5e/c4o')


if __name__ == '__main__':
    main()
