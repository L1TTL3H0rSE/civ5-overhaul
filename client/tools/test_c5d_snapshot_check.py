"""Byte comparisons must retain a difference even across read boundaries."""
from io import BytesIO
import unittest

from c5d_snapshot_check import byte_delta


class ByteDeltaTest(unittest.TestCase):
    def test_exact_ranges_and_values(self):
        before = b'a' * ((1 << 20) + 3)
        after = bytearray(before)
        after[(1 << 20) - 1:(1 << 20) + 1] = b'bc'
        after[-1] = ord('d')
        result = byte_delta(BytesIO(before), BytesIO(after))
        self.assertEqual(result['different_bytes'], 3)
        self.assertEqual(result['different_ranges'], [[1048575, 1048577], [1048578, 1048579]])
        self.assertEqual(result['first_64_byte_changes'], [[1048575, 97, 98], [1048576, 97, 99], [1048578, 97, 100]])

    def test_length_difference_is_not_accepted(self):
        self.assertFalse(byte_delta(BytesIO(b'ab'), BytesIO(b'a'))['equal_length'])


if __name__ == '__main__':
    unittest.main()
