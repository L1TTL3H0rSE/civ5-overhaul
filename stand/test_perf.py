"""R7 pure/OS sampler checks; no engine or native fixture runs."""
import os
import unittest
from unittest.mock import patch
from contextlib import redirect_stderr
import io
from stand.test_big_game import r4


class PerfTests(unittest.TestCase):
    def test_fixture_checker_refuses_non_x64_before_running_anything(self):
        from stand import check_x64_pins
        with patch('sys.argv', ['check_x64_pins', '--build-dir', 'unused', '--output', 'unused.json']), \
             patch.object(check_x64_pins, 'is_x64', return_value=False), \
             patch.object(check_x64_pins.subprocess, 'run') as child, redirect_stderr(io.StringIO()), \
             self.assertRaises(SystemExit) as stopped:
            check_x64_pins.main()
        self.assertEqual(stopped.exception.code, 2)
        child.assert_not_called()

    def test_sparse_policy_cannot_weaken_historical_experiments(self):
        a = r4.stand.parse(['--experiment', 'unread', '--state-hash-every', '10'])
        with self.assertRaisesRegex(r4.stand.Refused, 'sparse state hashes'):
            r4.stand.prepare_experiment(a)
        self.assertEqual(r4.stand.parse(['--scenario', 'new']).state_hash_every, 1)
        for value in ('0', '-1', '2147483648', 'bad'):
            with self.assertRaises(r4.stand.argparse.ArgumentTypeError):
                r4.stand.positive_interval(value)

    def test_missing_turn_cannot_be_called_a_window(self):
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            r4.perf.window({'curve': [{'turn': 41}, {'turn': 50}]})

    def test_comparison_reports_every_difference_and_coverage(self):
        left = {'semantic_paths': {'0': {'players': 'a'}, '10': {'players': 'b'}}}
        right = {'semantic_paths': {'0': {'players': 'c'}, '5': {'players': 'a'}}}
        result = r4.perf.compare(left, right)
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['checkpoints'], [0])
        self.assertEqual(result['left_only'], ['10'])
        self.assertEqual(result['right_only'], ['5'])
        self.assertEqual(result['differences'][0]['path'], 'players')

    @unittest.skipUnless(os.name == 'nt', 'Win32 process inventory')
    def test_inventory_contains_this_process_without_command_lines(self):
        rows = r4.perf.inventory()
        own = [r for r in rows if r['pid'] == os.getpid()]
        self.assertEqual(len(own), 1)
        self.assertTrue(own[0]['name'].lower().startswith('python'))
        self.assertTrue(all(set(r) == {'pid', 'name'} for r in rows))


if __name__ == '__main__':
    unittest.main()
