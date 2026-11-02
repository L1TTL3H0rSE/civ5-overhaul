"""Exercise the recovery gate's boundary and wait without a real low-disk run."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import sv_gate
from sv_storage import relocate, write


def test_relocate():
    old = Path('C:/example/client/out')
    new = Path('D:/private/client/out')
    value = {'paths': [str(old), str(old / 'core/save'), str(old) + '-other'],
             'file_availability': {str(old / 'maps/a.Civ5Map'): True, str(old) + '-other': False},
             'nested': [{str(old): {'path': str(old / 'core/save'), 'keep': None}}], 'n': 4}
    original = json.dumps(value)
    moved = relocate(value, old, new)
    assert moved == {'paths': [str(new), str(new / 'core/save'), str(old) + '-other'],
                     'file_availability': {str(new / 'maps/a.Civ5Map'): True, str(old) + '-other': False},
                     'nested': [{str(new): {'path': str(new / 'core/save'), 'keep': None}}], 'n': 4}
    assert json.dumps(value) == original, 'source profile was mutated'
    assert relocate(value, old, old) == value
    assert relocate({7: False}, old, new) == {7: False}
    collision = {str(old / 'same'): True, str(new / 'same'): False}
    for item in (collision, {'nested': [collision]}):
        try:
            relocate(item, old, new)
        except ValueError as error:
            assert 'duplicate dictionary keys' in str(error)
        else:
            raise AssertionError('relocation silently overwrote a dictionary key')
    assert len(collision) == 2


def main():
    test_relocate()
    try:
        write(Path('client/spec/forbidden.json'), {})
    except AssertionError:
        pass
    else:
        raise AssertionError('run evidence writer accepted a protected path')
    with TemporaryDirectory() as directory:
        log = Path(directory) / 'gate.jsonl'
        with patch.object(sv_gate, 'LOG', log), patch.object(sv_gate, 'C4P', False), \
                patch.object(sv_gate.subprocess, 'run',
                side_effect=[SimpleNamespace(stdout='9,9\n60\n'), SimpleNamespace(stdout='10.0\n60\n')]), \
                patch.object(sv_gate.time, 'sleep') as sleep:
            sv_gate.disk_gate('boundary')
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        assert [r['wait_seconds'] for r in rows] == [60, 0]
        assert [r['free_c_gb'] for r in rows] == [9.9, 10]
        assert [r['free_d_gb'] for r in rows] == [60, 60]
        sleep.assert_called_once_with(60)
    print('PASS disk gate boundary, decimal locale and recorded wait')


if __name__ == '__main__':
    main()
