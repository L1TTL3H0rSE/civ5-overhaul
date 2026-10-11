import tempfile
from pathlib import Path
import unittest

from host.cl4_probe.prepare import copy
from host.cl4_probe.run import compare_notification_getters
from host.cl4_probe.compare import snapshots


class BridgeEvidenceTests(unittest.TestCase):
    def test_notification_lookup_identity_and_text_are_independent_checks(self):
        rows = [dict(id=324, text='Rome', summary='Choose production')]
        self.assertEqual(compare_notification_getters(rows, list(rows))['count'], 1)
        for wrong in ([dict(rows[0], id=0)], [dict(rows[0], summary='Other')], rows*2):
            with self.assertRaises(ValueError):
                compare_notification_getters(rows, wrong)
        self.assertEqual(compare_notification_getters([], [])['count'], 0)

    def test_existing_input_is_never_overwritten(self):
        work = Path(__file__).resolve().parents[1]/'work/cl4/tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as directory:
            source, target = Path(directory)/'source', Path(directory)/'copy'
            source.write_bytes(b'owner input')
            self.assertEqual(copy(source, target)['copy']['bytes'], 11)
            source.write_bytes(b'different input')
            with self.assertRaises(ValueError):
                copy(source, target)
            self.assertEqual(target.read_bytes(), b'owner input')

    def test_snapshot_equality_requires_same_coverage_and_exact_bytes(self):
        work = Path(__file__).resolve().parents[1]/'work/cl4/tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as directory:
            left, right = Path(directory)/'left', Path(directory)/'right'
            left.mkdir(); right.mkdir()
            (left/'snap_initial.json').write_bytes(b'{"turn":128}')
            with self.assertRaises(ValueError):
                snapshots(left, right)
            (right/'snap_initial.json').write_bytes(b'{"turn":128}')
            self.assertTrue(snapshots(left, right)[0]['bytes_equal'])
            (right/'snap_initial.json').write_bytes(b'{ "turn":128}')
            with self.assertRaises(ValueError):
                snapshots(left, right)


if __name__ == '__main__':
    unittest.main()
