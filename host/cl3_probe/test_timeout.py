"""A refusal, unrelated error or contradictory progress cannot pass the timeout control."""
import unittest

from host.cl3_probe.timeout import timeout_result


class TimeoutResult(unittest.TestCase):
    def test_only_explicit_incomplete_execution_passes(self):
        progress = [dict(status='running'), dict(status='incomplete')]
        timeout_result(dict(status='error', error='turn deadline exceeded after a native frame'), progress)
        timeout_result(dict(status='error', error='turn did not complete: turn 128, human active 0'), progress)
        for reply, rows in (
            (dict(status='rejected', error='turn deadline exceeded'), progress),
            (dict(status='error', error='unsupported mandatory choice'), progress),
            (dict(status='error', error='turn deadline exceeded'), []),
            (dict(status='error', error='turn deadline exceeded'), [dict(status='running'), dict(status='completed'), dict(status='incomplete')]),
        ):
            with self.subTest(reply=reply, progress=rows), self.assertRaises(ValueError):
                timeout_result(reply, rows)


if __name__ == '__main__':
    unittest.main()
