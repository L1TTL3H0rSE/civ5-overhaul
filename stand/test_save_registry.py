import struct
import tempfile
import unittest
from pathlib import Path
from stand.save_registry import registry


class SaveRegistry(unittest.TestCase):
    def test_explicit_lists_and_invalid_headers(self):
        def integer(n):return struct.pack('<I',n)
        def string(s):return integer(len(s))+s.encode()
        prefix=b'CIV5'+integer(8)+string('game')+string('build')+integer(139)+b'\0'+string('field')*7
        body=integer(0)+integer(1)+string('d1b6328c-ff44-4b0d-aad7-c657f83610cd')+integer(151)+string('Community Patch')
        with tempfile.TemporaryDirectory() as name:
            p=Path(name)/'copy.Civ5Save';p.write_bytes(prefix+body)
            self.assertEqual(registry(p)['mods'][0]['version'],151)
            self.assertEqual(registry(p)['dlc'],[])
            for data in [b'C5RT',prefix+body[:-1],prefix+integer(256),prefix+integer(0)+integer(1)+integer(4097)]:
                p.write_bytes(data)
                with self.subTest(data=data[-8:]),self.assertRaises(ValueError):registry(p)


if __name__=='__main__':unittest.main()
