"""Pure controls for byte equality, HUD evidence completeness and load admission."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from host.cl3_probe.regression import WORK, compare_files, compare_hud, launch
from stand.cl2_compare import FIELDS


class Regression(unittest.TestCase):
    def setUp(self):
        work = WORK / 'tests'
        work.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=work)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_snapshot_comparison_requires_identical_bytes_and_all_boundaries(self):
        left, right = self.root / 'left', self.root / 'right'
        for directory in (left, right):
            directory.mkdir()
            for boundary in ('initial', 'final'):
                for name in (f'snap_{boundary}.json', f'obs_{boundary}_p0.json'):
                    (directory / name).write_bytes(b'{"turn":128}\n')
        self.assertEqual(compare_files(left, right)['status'], 'PASS')
        (right / 'snap_final.json').write_bytes(b'{ "turn":128 }\n')
        self.assertEqual(compare_files(left, right)['status'], 'FAIL')
        (right / 'snap_final.json').unlink()
        with self.assertRaises(FileNotFoundError):
            compare_files(left, right)

    def test_hud_missing_reference_boolean_alias_or_turn_never_passes(self):
        reference = dict(status='PASS', cycles=[dict(turn=turn, values={field: 1 for field in FIELDS}) for turn in (128, 139)])
        actual = json.loads(json.dumps(reference))
        self.assertEqual(compare_hud(actual, reference)['compared'], 42)
        self.assertEqual(compare_hud(actual, reference)['status'], 'PASS')
        actual['cycles'][0]['values']['gold'] = True
        self.assertEqual(compare_hud(actual, reference)['status'], 'FAIL')
        actual['cycles'][0]['values']['gold'] = 1
        del reference['cycles'][0]['values']['science']
        self.assertEqual(compare_hud(actual, reference)['status'], 'FAIL')
        actual['cycles'].pop()
        with self.assertRaisesRegex(ValueError, 'exact T128 then T139'):
            compare_hud(actual, reference)

    def test_process_wait_is_gated_and_unsupported_is_failure_even_with_exit_zero(self):
        order = []
        child = Mock(pid=123)
        child.wait.side_effect = lambda: order.append('wait') or 0
        (self.root / 'calls.jsonl').write_text('{"event":"unsupported","name":"control"}\n')
        with patch('host.cl3_probe.regression.memory_gate.wait', side_effect=lambda *args: order.append('gate')), \
             patch('host.cl3_probe.regression.memory_gate.disk_wait', side_effect=lambda *args: order.append('disk')), \
             patch('host.cl3_probe.regression.subprocess.Popen', side_effect=lambda *args, **kwargs: order.append('launch') or child):
            result = launch(['private-caller.exe'], self.root, self.root / 'memory-gates.jsonl')
        self.assertEqual(order, ['disk', 'gate', 'launch', 'wait'])
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['exit'], 0)
        child.kill.assert_not_called()
        child.terminate.assert_not_called()


if __name__ == '__main__':
    unittest.main()
