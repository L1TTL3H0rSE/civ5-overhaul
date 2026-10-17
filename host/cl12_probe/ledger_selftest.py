"""Check that pre-engine admission classification cannot erase completed results."""
from copy import deepcopy
from pathlib import Path
import json
import tempfile
from common import WORK, cl3, configure
from ledger import classify_admission


def main():
    configure()
    error = 'free system commit below 6144 MB; wait 60 seconds and retry'
    with tempfile.TemporaryDirectory(prefix='ledger-selftest-', dir=WORK) as folder:
        folder = Path(folder)
        assert WORK.resolve() in folder.resolve().parents
        core = folder/'core'
        core.mkdir()
        for name in ('gameplay.db', 'localization.db'):
            (core/name).touch()
        run = dict(status='FAIL', error=error, input_unchanged=True,
                   core=dict(commands=[], pending_dialogs=[], ui_states={}))
        path = folder/'run.json'
        gate_path = folder/'memory-gates.jsonl'
        open_gate = json.dumps(dict(command='cl3-open-core', wait_seconds=0))+'\n'
        gate_path.write_text(open_gate)
        attempt = dict(status='FAIL', reason=error, reports=[dict(path=str(path))])

        def classify(value=run, earlier=None):
            cl3.write(path, value)
            attempts = ([dict(status=earlier, reason='completed earlier')] if earlier else [])
            attempts.append(deepcopy(attempt))
            report = dict(results=[dict(name='synthetic', attempts=attempts)])
            classify_admission(report)
            return report

        report = classify()
        assert report['counts'] == {'PASS': 0, 'FAIL': 0, 'NOT RUN': 1}
        assert report['results'][0]['attempts'][-1]['historical_validator_status'] == 'FAIL'
        for earlier in ('PASS', 'FAIL'):
            assert classify(earlier=earlier)['results'][0]['status'] == earlier
        populated = deepcopy(run)
        populated['core']['commands'] = ['actual engine work']
        assert classify(populated)['results'][0]['status'] == 'FAIL'
        changed = dict(run, input_unchanged=False)
        assert classify(changed)['results'][0]['status'] == 'FAIL'
        gate_path.write_text(open_gate+json.dumps(dict(command='cl3-load-core', wait_seconds=0))+'\n')
        assert classify()['results'][0]['status'] == 'FAIL'
        gate_path.write_text(open_gate)
        (core/'state_initial.bin').touch()
        assert classify()['results'][0]['status'] == 'FAIL'
    print('PASS: exact open refusal, retained raw FAIL, earlier PASS/FAIL, and four rejection cases including a later load gate')


if __name__ == '__main__':
    main()
