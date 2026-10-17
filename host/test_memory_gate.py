import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from host.memory_gate import disk_wait, wait


class CommitGate(unittest.TestCase):
    def test_disk_hook_rechecks_after_memory_wait(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory)/'memory.jsonl'
            with patch.dict('os.environ', {'CIV5_CL4_DISK_GATE_LOG': str(Path(directory)/'disk.jsonl')}), patch('host.disk_gate.wait') as disk, patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='8191 49152 9000'), SimpleNamespace(stdout='8192 49152 9000')]), patch('host.memory_gate.time.sleep'):
                self.assertEqual(wait('43-civ-link', log, 8192)['free_commit_mb'], 8192)
            self.assertEqual(disk.call_count, 2)

    def test_parallel_cl4_disk_receipts(self):
        from host import disk_gate
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory)/'disk.jsonl'
            with patch('host.disk_gate.subprocess.run', return_value=SimpleNamespace(stdout='20')), patch('builtins.print'):
                with ThreadPoolExecutor(max_workers=8) as pool:
                    list(pool.map(lambda i: disk_gate.wait(str(i), log), range(160)))
            rows = list(map(json.loads, log.read_text().splitlines()))
            self.assertEqual(len(rows), 160)
            self.assertEqual({r['command'] for r in rows}, {str(i) for i in range(160)})

    def test_parallel_compilers_preserve_every_json_receipt(self):
        work = Path(__file__).parent/'work/cl2/tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as directory:
            log = Path(directory)/'gate.jsonl'
            with patch('host.memory_gate.subprocess.run', return_value=SimpleNamespace(stdout='20000')), patch('host.memory_gate.sample', return_value=(20000.0, 0.0, 9000.0)), patch('builtins.print'):
                with ThreadPoolExecutor(max_workers=8) as pool:
                    futures = [pool.submit(wait if i % 2 else disk_wait, str(i), log) for i in range(160)]
                    for future in futures:
                        future.result()
            rows = list(map(json.loads, log.read_text().splitlines()))
            self.assertEqual(len(rows), 160)
            self.assertEqual({r['command'] for r in rows}, {str(i) for i in range(160)})

    def test_43_civ_link_requires_eight_gib(self):
        work = Path(__file__).parent/'work/cl4/tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as directory:
            log = Path(directory)/'gate.jsonl'
            with patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='8191 49152 9000'), SimpleNamespace(stdout='8192 49152 9000')]), patch('host.memory_gate.time.sleep') as sleep:
                self.assertEqual(wait('43-civ-link', log, 8192)['free_commit_mb'], 8192)
                sleep.assert_called_once_with(60)
            self.assertEqual([r['minimum_mb'] for r in map(json.loads, log.read_text().splitlines())], [8192, 8192])

    def test_wait_is_recorded_before_admission(self):
        work = Path(__file__).parent/'work/cl2/tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as directory:
            log = Path(directory)/'gate.jsonl'
            with patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='6143,5 49152 9000'), SimpleNamespace(stdout='6144 49152 9000')]), patch('host.memory_gate.time.sleep') as sleep:
                self.assertEqual(wait('test', log)['free_commit_mb'], 6144)
                sleep.assert_called_once_with(60)
            self.assertEqual([r['wait_seconds'] for r in map(json.loads, log.read_text().splitlines())], [60, 0])

    def test_decision_118_counts_pagefile_room_with_physical_memory(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory)/'gate.jsonl'
            # 3000 free + 4000 room >= 6144 but only 4095 MB physical: wait; then 4096: admit.
            with patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='3000 45152 4095'), SimpleNamespace(stdout='3000 45152 4096')]), patch('host.memory_gate.time.sleep') as sleep, patch('builtins.print'):
                row = wait('link', log, 6144)
                sleep.assert_called_once_with(60)
            self.assertEqual((row['free_commit_mb'], row['expansion_room_mb']), (3000, 4000))
            self.assertEqual([r['wait_seconds'] for r in map(json.loads, log.read_text().splitlines())], [60, 0])


if __name__ == '__main__':
    unittest.main()
