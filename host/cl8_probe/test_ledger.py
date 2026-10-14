from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from host.cl8_probe.ledger import verify_row


class RetainedRows(unittest.TestCase):
    def test_interrupted_native_work_never_becomes_pass(self):
        verify = Mock()
        row = verify_row(dict(name='unit-build_trading_post', status='RUNNING',
                             started_utc='stopped'), Path('unused'), verify)
        self.assertEqual(row['status'], 'NOT RUN')
        verify.assert_not_called()

    def test_completed_row_needs_matching_outer_and_worker_results(self):
        row = dict(name='unit-fortify', status='PASS', started_utc='completed',
                   input_before=[], input_after=[], reports=[], target='private', exit=0, seconds=1)
        with patch.object(Path, 'is_file', return_value=True), \
             patch('host.cl8_probe.ledger.cl3.read', return_value=row), \
             patch('host.cl8_probe.ledger.result', return_value=dict(status='FAIL')):
            with self.assertRaisesRegex(ValueError, 'Historical validator disagrees'):
                verify_row(row, Path('private'), Mock())

    def test_unadmitted_row_does_not_replace_a_completed_attempt(self):
        self.assertIsNone(verify_row(dict(name='unit-fortify', status='NOT RUN'), Path('unused'), Mock()))

    def test_expired_admission_is_unqualified_and_never_hides_a_success(self):
        expired = dict(path='expired.json', bytes=1, sha256='record')
        row = dict(name='unit-fortify', status='NOT RUN', started_utc='started',
                   reason='Admission budget expired', admission_expired=expired,
                   incomplete_result=dict(status='FAIL'), input_before=[], input_after=[],
                   reports=[], target='private', exit=1, seconds=2)
        verify = Mock()
        with patch.object(Path, 'is_file', return_value=True), \
             patch('host.cl8_probe.ledger.cl3.read', return_value=row), \
             patch('host.cl8_probe.ledger.cl3.info', return_value={}), \
             patch('host.cl8_probe.ledger.result', return_value=dict(status='FAIL')) as result:
            self.assertEqual(verify_row(row, Path('private'), verify)['status'], 'NOT RUN')
            verify.assert_called_once_with(expired)
            result.return_value = dict(status='PASS')
            with self.assertRaisesRegex(ValueError, 'Expired row cannot pass'):
                verify_row(row, Path('private'), verify)


if __name__ == '__main__':
    unittest.main()
