import unittest

from pathlib import Path
from run_vectors import arguments, differences


class ComparisonTests(unittest.TestCase):
    def test_exe_alias_preserves_default_and_client_option(self):
        self.assertEqual(Path(__file__).resolve().parents[1] / 'out/client.exe', arguments([]).client)
        self.assertEqual(Path('bevy.exe'), arguments(['--exe', 'bevy.exe']).client)
        self.assertEqual(Path('cpp.exe'), arguments(['--client', 'cpp.exe']).client)

    def test_observables_and_numeric_tolerance(self):
        self.assertEqual([], differences({'size': [1.0, 2], 'extra': False}, {'size': [1, 2.0]}))
        self.assertTrue(differences({}, {'hidden': False}))
        self.assertTrue(differences({'hidden': 0}, {'hidden': False}))
        self.assertTrue(differences({'size': [1, 2, 3]}, {'size': [1, 2]}))
        self.assertTrue(differences({'width': float('nan')}, {'width': 1}))
        self.assertTrue(differences({'text': 'Mods'}, {'text': 'MODS'}))


if __name__ == '__main__':
    unittest.main()
