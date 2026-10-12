"""Pure reader checks: no native loads, temporary directories, or cleanup."""
import unittest
from pathlib import Path
from unittest.mock import patch
from host.cl6_probe.regressions import case_result, read_result


class CaseReceiptTests(unittest.TestCase):
    def test_outer_mode_paths_and_process_exit(self):
        root = Path('unused')
        good = dict(case='research_free', status='PASS', exit=0)
        with patch.object(Path, 'exists', return_value=True), \
             patch('host.cl6_probe.regressions.cl3.read', side_effect=[[good], good]) as read, \
             patch('host.cl6_probe.regressions.cl3.info', side_effect=lambda p: dict(path=str(p))):
            result = read_result('cl5-case-research_free', root, 0)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual([c.args[0] for c in read.call_args_list],
                         [root/'summary.json', root/'research_free/run.json'])
        with patch.object(Path, 'exists', return_value=True), \
             patch('host.cl6_probe.regressions.cl3.read', side_effect=[[good], good]), \
             patch('host.cl6_probe.regressions.cl3.info', return_value={}):
            self.assertEqual(read_result('cl5-case-research_free', root, 1)['status'], 'FAIL')

    def test_requires_both_finalized_matching_receipts(self):
        good = dict(case='research_free', status='PASS', exit=0)
        self.assertEqual(case_result([good], good, 'research_free'), ('PASS', None))
        for summary, native in (([], good), ([good, good], good), ({}, good),
                                ([good], {}), ([dict(good, status='FAIL')], good),
                                ([good], dict(good, status='RUNNING')),
                                ([dict(good, exit=1)], good), ([good], dict(good, exit=1)),
                                ([good], dict(good, case='research_queue'))):
            with self.subTest(summary=summary, native=native):
                status, error = case_result(summary, native, 'research_free')
                self.assertEqual(status, 'FAIL')
                self.assertTrue(error)


if __name__ == '__main__':
    unittest.main()
