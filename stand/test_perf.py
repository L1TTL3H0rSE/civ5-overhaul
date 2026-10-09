"""R7 pure/OS sampler checks; no engine or native fixture runs."""
import os
import unittest
from stand.test_big_game import r4


class PerfTests(unittest.TestCase):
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
