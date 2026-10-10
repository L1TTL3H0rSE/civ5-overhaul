"""Measurement verdicts cannot turn incomplete engine evidence into a PASS."""
import json
from pathlib import Path
import tempfile
import unittest

from .owner_game import load_result


class LoadVerdict(unittest.TestCase):
    def test_stages_exit_and_unsupported_are_independent_gates(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            result = dict(mode='load', status='pass', injected=None, error=None,
                stages={s: 'pass' if s in ('init','load','validate','snapshot','teardown') else 'skipped'
                        for s in ('init','create','load','validate','command','turn','snapshot','teardown')},
                snapshots=['snap_final.json'])
            (path/'snap_final.json').write_text('{}')
            (path/'result.json').write_text(json.dumps(result))
            self.assertEqual(load_result(path, 0, 1)['status'], 'PASS')
            self.assertNotEqual(load_result(path, 78, 1)['status'], 'PASS')
            result['stages']['load'] = 'skipped'
            (path/'result.json').write_text(json.dumps(result))
            self.assertNotEqual(load_result(path, 0, 1)['status'], 'PASS')
            result['stages']['load'] = 'pass'
            (path/'result.json').write_text(json.dumps(result))
            (path/'calls.jsonl').write_text('{"event":"unsupported","name":"missing"}\n')
            self.assertNotEqual(load_result(path, 0, 1)['status'], 'PASS')


if __name__ == '__main__':
    unittest.main()
