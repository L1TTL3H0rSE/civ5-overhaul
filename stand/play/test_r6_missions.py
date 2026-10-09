"""Copied Sonnet step-80 commands, with real x64 refusal/continuation/save coverage."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]

class Missions(unittest.TestCase):
    def test_reproduction_has_exact_recorded_unit_and_contiguous_wire_commands(self):
        case = json.loads((ROOT/'stand/evidence/r6-sonnet80.json').read_text())
        self.assertEqual([r['command']['id'] for r in case['commands']], list(range(1, 71)))
        u = case['unit']
        self.assertEqual((u['id'], u['x'], u['y'], u['damage'], u['promotion_ready']), (1003, 9, 3, 28, True))
        self.assertEqual(case['commands'][-1]['step'], 80)

    @unittest.skipUnless(os.environ.get('CIV5_R6_REAL') == '1', 'R6 real x64 opt-in')
    def test_sonnet80_refuses_and_next_command_and_save_work(self):
        import datetime
        label = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        out = ROOT/'host/work/r6'/('sonnet-test-'+label)
        subprocess.run([sys.executable, str(ROOT/'host/check_r6_missions.py'), '--out', str(out),
                        '--host', os.environ['CIV5_R6_HOST']], check=True, cwd=ROOT)
        result = json.loads((out/'checks.json').read_text())
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['session']['host_exit_code'], 0)
        self.assertIn('native path first plot=', result['steps'][-1]['error'])
