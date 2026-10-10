"""Original synthetic bytes only; no game fixture is redistributed."""
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

import fpk_probe


class FpkProbeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='c1-test-', dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'synthetic.fpk'
        # Four names exercise every padding length; offsets are independent constants.
        self.data = bytearray(bytes.fromhex('0600000046504b5f0000') + struct.pack('<I', 4))
        for name, pad, offset, size in [(b'a', b'\3\0\0', 112, 3), (b'bc', b'\2\0', 116, 4),
                                        (b'def', b'\1', 120, 1), (b'ghij', b'', 124, 2)]:
            self.data += struct.pack('<I', len(name)) + name + pad + struct.pack('<4I', 7, 0, size, offset)
        self.data += b'\0\0abc\0DEFGh\0\0\0ij\0\0'
        self.path.write_bytes(self.data)

    def test_offsets_padding_and_extracted_digest(self):
        result = fpk_probe.inspect(self.path)
        self.assertEqual(result['table_end'], 110)
        self.assertEqual([e['offset'] for e in result['entries']], [112, 116, 120, 124])
        self.assertEqual([fpk_probe.payload(self.path, e) for e in result['entries']], [b'abc', b'DEFG', b'h', b'ij'])
        self.assertEqual(fpk_probe.measure(self.path)['vectors'][0]['sha256'], hashlib.sha256(b'abc').hexdigest())

    def test_reject_malformed_input(self):
        cases = [self.data[:10], self.data[:-1]]
        for offset, value in [(10, 999), (14, 0xffffffff), (34, 16), (38, 0xffffffff)]:
            damaged = self.data.copy()
            struct.pack_into('<I', damaged, offset, value)
            cases.append(damaged)
        damaged = self.data.copy()
        damaged[19] = 0
        cases.append(damaged)
        for data in cases:
            with self.subTest(length=len(data)):
                self.path.write_bytes(data)
                with self.assertRaises(ValueError):
                    fpk_probe.inspect(self.path)


if __name__ == '__main__':
    unittest.main()
