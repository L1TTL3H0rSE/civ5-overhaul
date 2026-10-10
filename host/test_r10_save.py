"""Save-v2 framing checks without loading a DLL; native cases are check_r2_save.py."""
import struct
import unittest
import zlib

try:
    from check_r2_save import encode, inspect_save
except ImportError:
    from host.check_r2_save import encode, inspect_save


class SaveV2(unittest.TestCase):
    def artifact(self, selection=(-1, -1), version=2, history='host-events-v2'):
        fields = [(str(i), 'value') for i in range(13)]
        fields += [('diagnostic_history', history), ('native_state', 'vp-r10-v2')]
        raw = b'pregame' + b'engine' + struct.pack('<IIiiI', 0, 0, *selection, 16)
        payload = zlib.compress(raw)
        return encode(fields, [100, 0, 7, len(raw), len(payload)], payload, version)

    def test_selection_and_engine_boundary(self):
        saved = inspect_save(self.artifact((22, 5234)))
        self.assertEqual(saved['version'], 2)
        self.assertEqual(saved['engine_end'], 13)
        self.assertEqual(saved['history']['selection'], dict(player=22, unit=5234))

    def test_reject_malformed_version_and_selection(self):
        for kwargs in (dict(version=1), dict(version=3), dict(history='host-events-r8-selection'),
                       dict(selection=(64, 1)), dict(selection=(-1, 1)), dict(selection=(1, -1))):
            with self.subTest(kwargs=kwargs), self.assertRaises(AssertionError):
                inspect_save(self.artifact(**kwargs))


if __name__ == '__main__':
    unittest.main()
