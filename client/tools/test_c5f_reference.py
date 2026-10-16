"""Test admission/configuration ordering without loading a native library."""
import unittest
from c5b_reference import GuardedFunction


class ConfiguredAdmissionTest(unittest.TestCase):
    def test_configuration_follows_open_and_preserves_ctypes_attributes(self):
        events = []
        def function(value):
            events.append(('open', value))
            return value + 1
        wrapped = GuardedFunction(function, lambda: events.append('admit'),
                                  lambda handle: events.append(('configure', handle)))
        wrapped.restype = int
        self.assertIs(function.restype, int)
        self.assertEqual(wrapped(7), 8)
        self.assertEqual(events, ['admit', ('open', 7), ('configure', 8)])

    def test_failed_admission_does_not_open_or_configure(self):
        def refused():
            raise RuntimeError('gate')
        wrapped = GuardedFunction(lambda: self.fail('opened'), refused,
                                  lambda handle: self.fail('configured'))
        with self.assertRaisesRegex(RuntimeError, 'gate'):
            wrapped()


if __name__ == '__main__':
    unittest.main()
