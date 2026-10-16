"""Replay the provided CL5 canonical prefix on CL8 with C5d admission guards."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from c4b_profile import OUT, REPO, identity, write
from c5b_reference import ENV, guarded_replay
from c5d_check import usage
from sv_gate import disk_gate
from sv_storage import STORAGE

ROOT = STORAGE.parent


def canonical_submission(request):
    fields = request.split()
    if len(fields) != 10 or fields[0] != '1':
        return False
    unit, kind, x, y, symbol = fields[5:]
    return (kind in ('notification_activate', 'notification_dismiss') and
        fields[2:] == ['129', 'human_active', '0', '-1', kind, '324', '-1', '-'] or
        kind == 'production_push' and fields[2:] == ['129', 'human_active', '0', '1174', 'production_push', '1', '4', 'BUILDING_LIBRARY'] or
        kind == 'fortify' and fields[2:5] == ['129', 'human_active', '0'] and unit in ('1002', '1003', '1758') and (x, y, symbol) == ('-1', '-1', '-') or
        kind == 'diplomacy_choice' and fields[2:6] == ['128', 'diplomacy', '0', '-1'] and x in ('9', '16') and (y, symbol) == ('0', '-'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    args = parser.parse_args()
    assert args.name.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c5d'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C5d'
    # The retained same-input CL5 --turns 0 run uses 668,379,311 bytes.
    # Reserve 1 GiB for that bounded prefix and its private input copies.
    assert usage() + 1024**3 < 10 * 1024**3, 'preserve attempts within private C budget'
    disk_gate('C5d reference preparation')
    # The provided CL5 runner reads its already-prepared inputs here. Keep the
    # old D: directory untouched; --out puts every new run artifact on C:.
    inputs_root = REPO / 'host/work/cl3'
    assert inputs_root.resolve() == Path('D:/civ5-c5d-20261015/reference-inputs')
    assert ROOT.resolve().is_relative_to(OUT.resolve())
    run_root = ROOT / 'reference'
    target = run_root / 'host/work/cl5' / args.name
    receipt_path = ROOT / ('c5d-reference-' + args.name + '.json')
    assert not target.exists() and not receipt_path.exists(), 'fresh reference name required'
    target.parent.mkdir(parents=True, exist_ok=True)
    profile = json.loads((OUT / 'm2-profile.json').read_text(encoding='utf-8'))
    inputs = []
    for key in ('save', 'database', 'localization'):
        source = Path(profile['core'][key]['path'])
        before = identity(source)
        assert before['sha256'] == profile['core'][key]['sha256']
        destination = inputs_root / source.name
        assert identity(destination)['sha256'] == before['sha256']
        inputs.append(dict(source=before, copy=identity(destination)))
    binaries = {n: identity(OUT / 'core' / n) for n in
                ('civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'civ5host64.exe')}
    for name, row in binaries.items():
        assert row['sha256'] == identity(Path('D:/civ5-cl8-20261012/out/cl8') / name)['sha256']
        assert row['sha256'] == profile['core']['bundle_files'][name]['sha256']
    # Prevent imports from writing __pycache__ under the engine-owned source tree.
    sys.dont_write_bytecode = True
    os.environ.update(ENV)
    sys.path.insert(0, str(REPO))
    from host.cl3_probe import run as cl3
    from host.cl5_probe.interactive import Core
    from host.cl5_probe import run as runner
    assert runner.ROOT == REPO, 'unexpected provided runner root'
    # Relocate the guarded private output root, keeping the provided runner's
    # containment/freshness checks. Its input copies stay read-only on D:.
    runner.ROOT = run_root
    answer = cl3.diplomacy_answer
    core_json = Core.json
    expected = iter(((9, 12), (16, 4)))

    def exact_answer(legal, observation):
        actual = (legal['diplomacy']['from'], legal['diplomacy']['state'])
        assert observation['turn'] == 128 and actual == next(expected, None), 'unexpected decision: ' + str(actual)
        result = answer(legal, observation)
        assert result['type'] == 'diplomacy_choice' and result['x'] == actual[0] and result['y'] == 0
        return result

    cl3.diplomacy_answer = exact_answer

    def canonical_json(core, name, *values):
        if name == 'submit':
            request = values[0].decode('ascii')
            assert canonical_submission(request), 'unexpected canonical reference command: ' + request
        return core_json(core, name, *values)

    Core.json = canonical_json
    receipt = dict(status='RUNNING', kind='CL5 canonical prefix on CL8', inputs=inputs, binaries=binaries,
                   environment=ENV, memory_gates=[], private_output_root=str(run_root),
                   boundary='Standalone reference only; no rendered client acceptance')
    command = [sys.executable, REPO / 'host/cl5_probe/run.py', '--out', target,
               '--bundle', OUT / 'core', '--turns', '0']
    log = target.parent / (args.name + '-driver.log')
    try:
        result = guarded_replay(command, log, receipt, receipt_path, entry=runner.main)
        assert result == 0, 'reference runner failed: ' + str(result)
        measured = json.loads((target / 'run.json').read_text(encoding='utf-8'))
        assert measured['status'] == 'PASS' and measured['m3'] == 'PASS', 'incomplete reference receipt'
        assert next(expected, None) is None, 'both recorded decisions must be reached'
        receipt.update(status='PASS', exit=result, output=str(target), log=identity(log), run=identity(target / 'run.json'))
    except Exception as error:
        receipt.update(status='FAILED', error=str(error))
        raise
    finally:
        cl3.diplomacy_answer = answer
        Core.json = core_json
        runner.ROOT = REPO
        receipt['protected_inputs_unchanged'] = all(identity(Path(r['source']['path'])) == r['source'] and
            identity(Path(r['copy']['path'])) == r['copy'] for r in inputs)
        receipt['storage_bytes'] = usage()
        assert receipt['protected_inputs_unchanged'] and receipt['storage_bytes'] < 10 * 1024**3
        assert binaries == {n: identity(OUT / 'core' / n) for n in binaries}
        write(receipt_path, receipt)
    print('CL5 reference exit', result, receipt_path)
    return result


if __name__ == '__main__':
    raise SystemExit(main())
