import unittest
from build import memory_gate, environment


class BuildTests(unittest.TestCase):
    def test_gate_opens_only_at_threshold(self):
        values = iter([8191, 8192])
        rows, waits = [], []
        self.assertTrue(memory_gate(rows, lambda: None, query=lambda: next(values), sleep=waits.append))
        self.assertEqual(waits, [60])
        self.assertEqual([r['opened'] for r in rows], [False, True])

    def test_gate_times_out_without_build(self):
        times = iter([0, 0, 5400])
        rows = []
        self.assertFalse(memory_gate(rows, lambda: None, query=lambda: 100, clock=lambda: next(times)))
        self.assertFalse(rows[0]['opened'])

    def test_own_cargo_home_and_jobs(self):
        env = environment()
        self.assertIn('client-bevy', env['CARGO_HOME']); self.assertTrue(env['CARGO_HOME'].endswith('.cargo-home'))
        self.assertEqual('4', env['CARGO_BUILD_JOBS'])


if __name__ == '__main__':
    unittest.main()
