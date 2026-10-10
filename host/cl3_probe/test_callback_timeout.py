"""Distinguish final-callback overrun from ordinary timeout or successful completion."""
import unittest

from host.cl3_probe.callback_timeout import overrun_result


class CallbackTimeoutResult(unittest.TestCase):
    def test_requires_native_completion_then_deadline_failure(self):
        reply = dict(status='error', error='turn deadline exceeded after completed callback')
        completed = dict(status='completed', start_turn=128, turn=129, elapsed_ms=7000)
        progress = [dict(status='running'), completed, dict(status='incomplete', turn=129)]
        wait = dict(estimated_return_elapsed_ms=10075)
        overrun_result(reply, progress, wait, 10000)
        for answer, rows, waited in (
            (dict(status='ok', error=None), progress, wait),
            (dict(status='error', error='unsupported choice'), progress, wait),
            (reply, [dict(status='running'), dict(status='incomplete', turn=128)], wait),
            (reply, progress[:-1], wait),
            (reply, [progress[0], dict(completed, turn=128), progress[-1]], wait),
            (reply, progress, dict(estimated_return_elapsed_ms=9999)),
            (reply, progress, None),
        ):
            with self.subTest(reply=answer, progress=rows, wait=waited), self.assertRaises(ValueError):
                overrun_result(answer, rows, waited, 10000)


if __name__ == '__main__':
    unittest.main()
