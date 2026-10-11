import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from host.disk_gate import wait
from host import memory_gate


class DiskGateTests(unittest.TestCase):
    def test_waits_without_deleting_and_records_threshold(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory)/'disk.jsonl'
            with patch('host.disk_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='9,9'), SimpleNamespace(stdout='10,0')]), patch('host.disk_gate.time.sleep') as sleep:
                self.assertEqual(wait('probe', log)['free_gb'], 10)
                sleep.assert_called_once_with(60)
            self.assertEqual([row['wait_seconds'] for row in map(json.loads, log.read_text().splitlines())], [60, 0])

    def test_disk_is_rechecked_after_a_memory_wait(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory)/'memory.jsonl'
            with patch.dict('os.environ', CIV5_CL4_DISK_GATE_LOG=str(Path(directory)/'disk.jsonl')), patch('host.disk_gate.wait') as disk, patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='6000'), SimpleNamespace(stdout='7000')]), patch('host.memory_gate.time.sleep'):
                memory_gate.wait('load', log)
                self.assertEqual(disk.call_count, 2)


if __name__ == '__main__':
    unittest.main()
