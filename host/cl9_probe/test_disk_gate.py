"""CL9 admission thresholds and wait cadence, without files or native processes."""
import io
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from host import disk_gate


class Log:
    def __init__(self):
        self.parent = Mock()
        self.rows = []

    def open(self, *args, **kwargs):
        log = self

        class Stream(io.StringIO):
            def close(self):
                log.rows.extend(json.loads(line) for line in self.getvalue().splitlines())
                super().close()

        return Stream()


class DiskGate(unittest.TestCase):
    def check_samples(self, free, used):
        log, deadline = Log(), Mock()
        samples = [SimpleNamespace(stdout=json.dumps(dict(c=c, e=e))) for c, e in free]
        with patch.dict('os.environ', CIV5_CL9_ROOT=str(Path(disk_gate.__file__).resolve().parents[1])), \
                patch.object(disk_gate.subprocess, 'run', side_effect=samples) as sample, \
                patch.object(disk_gate, 'cl9_usage', side_effect=used), \
                patch.object(disk_gate.time, 'sleep') as sleep:
            result = disk_gate.wait_cl9('control', log, deadline)
        self.assertEqual(sample.call_count, len(free))
        self.assertEqual(sleep.call_args_list, [unittest.mock.call(60)] * (len(free) - 1))
        self.assertEqual([row['wait_seconds'] for row in log.rows], [60] * (len(free)-1) + [0])
        self.assertEqual(result['task_limit_gb'], 80)
        self.assertEqual(deadline.call_count, len(free)+1)

    def test_exact_free_thresholds_admit(self):
        self.check_samples([(30, 100)], [79.99])

    def test_low_c_waits(self):
        self.check_samples([(29.99, 100), (30, 100)], [15, 15])

    def test_low_e_waits(self):
        self.check_samples([(30, 99.99), (30, 100)], [15, 15])

    def test_usage_cap_waits(self):
        self.check_samples([(30, 100), (30, 100)], [80, 79.99])


if __name__ == '__main__':
    unittest.main()
