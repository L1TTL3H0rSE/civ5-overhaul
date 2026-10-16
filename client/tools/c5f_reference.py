"""Execute the existing CL5 canonical replay on private CL10 inputs, without client actions."""
import argparse
import json
import os
from pathlib import Path
import sys

from c4b_profile import OUT, REPO, identity, write
from c5b_reference import ENV, guarded_replay
from c5d_reference import canonical_submission
from c5f_check import usage, STORAGE
from sv_gate import disk_gate
from sv_storage import copy_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    args = parser.parse_args()
    assert args.name.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c5f'
    assert usage() + 2 * 1024**3 < 30 * 1024**3
    disk_gate('core')
    root = STORAGE / 'reference' / args.name
    assert not root.exists(), 'fresh reference only'
    inputs_root = root / 'inputs'
    inputs_root.mkdir(parents=True)
    profile = json.loads((OUT / 'm2-profile.json').read_text())
    for row in profile['core']['bundle_files'].values():
        actual = identity(Path(row['path']))
        assert actual['sha256'] == row['sha256'] and actual['bytes'] == row['bytes'], 'STOP: CL10 bundle mismatch'
    inputs = []
    for key in ('save', 'database', 'localization', 'registry_identity', 'tutorial_settings'):
        row = profile['core'][key]
        source = Path(row['path'])
        assert identity(source)['sha256'] == row['sha256']
        target = inputs_root / source.name
        copy_file(source, target)
        assert identity(target)['sha256'] == row['sha256']
        inputs.append(dict(source=identity(source), copy=identity(target)))
    sys.dont_write_bytecode = True
    environment = dict(ENV, CIV5_STATE_DUMP='1')
    os.environ.update(environment)
    sys.path.insert(0, str(REPO))
    from host.cl3_probe import run as cl3
    from host.cl5_probe.interactive import Core
    from host.cl5_probe import run as runner
    old_root, old_work = runner.ROOT, cl3.WORK
    runner.ROOT, cl3.WORK = root, inputs_root
    answer, core_json = cl3.diplomacy_answer, Core.json
    expected = iter(((9, 12), (16, 4)))

    def exact_answer(legal, observation):
        actual = (legal['diplomacy']['from'], legal['diplomacy']['state'])
        assert observation['turn'] == 128 and actual == next(expected, None), 'unexpected decision: ' + str(actual)
        value = answer(legal, observation)
        assert value['type'] == 'diplomacy_choice' and value['x'] == actual[0] and value['y'] == 0
        return value

    def canonical_json(core, name, *values):
        if name == 'submit':
            assert canonical_submission(values[0].decode('ascii')), 'unexpected canonical reference command'
        return core_json(core, name, *values)

    cl3.diplomacy_answer, Core.json = exact_answer, canonical_json
    target = root / 'host/work/cl5/run'
    target.parent.mkdir(parents=True)
    receipt_path = OUT / ('c5f-reference-' + args.name + '.json')
    receipt = dict(status='RUNNING', kind='CL5 canonical on CL10; standalone evidence only', inputs=inputs,
        binaries=profile['core']['bundle_files'], environment=environment, memory_gates=[], output=str(target))
    log = root / 'driver.log'
    command = [sys.executable, REPO / 'host/cl5_probe/run.py', '--bundle', OUT / 'core', '--out', target, '--turns', '0']
    try:
        result = guarded_replay(command, log, receipt, receipt_path, entry=runner.main,
            tutorial_settings=inputs_root / 'UserSettings.ini')
        receipt.update(exit=result, log=identity(log))
        assert result == 0, 'reference failed; see ' + str(log)
        measured = json.loads((target / 'run.json').read_text())
        assert measured['status'] == 'PASS' and measured['m3'] == 'PASS'
        assert next(expected, None) is None, 'both recorded decisions required'
        receipt.update(status='PASS', run=identity(target / 'run.json'))
    except Exception as error:
        receipt.update(status='FAIL', error=str(error))
        raise
    finally:
        cl3.diplomacy_answer, Core.json = answer, core_json
        runner.ROOT, cl3.WORK = old_root, old_work
        receipt['protected_inputs_unchanged'] = all(identity(Path(r['source']['path'])) == r['source'] and
            identity(Path(r['copy']['path'])) == r['copy'] for r in inputs)
        receipt['storage_bytes'] = usage()
        write(receipt_path, receipt)
        assert receipt['protected_inputs_unchanged'] and receipt['storage_bytes'] < 30 * 1024**3
    print(receipt['status'], receipt_path)


if __name__ == '__main__':
    main()
