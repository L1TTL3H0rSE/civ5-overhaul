import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from host.memory_gate import wait


class CommitGate(unittest.TestCase):
    def test_43_civ_link_requires_eight_gib(self):
        work = Path(__file__).parent/'work/cl4/tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as directory:
            log = Path(directory)/'gate.jsonl'
            with patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='8191'), SimpleNamespace(stdout='8192')]), patch('host.memory_gate.time.sleep') as sleep:
                self.assertEqual(wait('43-civ-link', log, 8192)['free_commit_mb'], 8192)
                sleep.assert_called_once_with(60)
            self.assertEqual([r['minimum_mb'] for r in map(json.loads, log.read_text().splitlines())], [8192, 8192])

    def test_wait_is_recorded_before_admission(self):
        work = Path(__file__).parent/'work/cl2/tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as directory:
            log = Path(directory)/'gate.jsonl'
            with patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='6143,5'), SimpleNamespace(stdout='6144')]), patch('host.memory_gate.time.sleep') as sleep:
                self.assertEqual(wait('test', log)['free_commit_mb'], 6144)
                sleep.assert_called_once_with(60)
            self.assertEqual([r['wait_seconds'] for r in map(json.loads, log.read_text().splitlines())], [60, 0])


if __name__ == '__main__':
    unittest.main()
