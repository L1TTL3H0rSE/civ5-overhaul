"""R5 opt-in real x64 regressions; fresh outputs and private input copies only.

CIV5_R5_REAL=1; CIV5_R5_HOST=<branch-built executable>
python -m unittest stand.play.test_r5_real -v
"""
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from stand.play import play


@unittest.skipUnless(os.environ.get('CIV5_R5_REAL') == '1', 'R5 real x64 regression requires CIV5_R5_REAL=1')
class R5Moves(unittest.TestCase):
    def test_h1_occupied_destination_refuses_then_saves(self):
        host = Path(os.environ['CIV5_R5_HOST']).resolve()
        self.assertTrue(play.bench.is_x64(host), 'this regression is x64 only')
        out = play.ROOT / 'host/work/r5' / ('move-' + play.datetime.datetime.now(play.datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        args = SimpleNamespace(host=str(host), dll=None, game=None, load=None, fixture='tiny_map.lua',
            db_source=os.environ.get('CIV5_R5_DB', str(play.ROOT / 'host/work/modded.db')),
            text_source=os.environ.get('CIV5_R5_TEXT', str(play.ROOT / 'host/work/localization.db')),
            runtime=str(play.ROOT / 'runtime/target/debug/civ5-runtime.exe'), out=str(out), timeout=600)
        # Exact H1 crash commands, followed by a valid command and a clean save.
        script = 'select 1003\nmove 3 3\nselect 1002\nmove 3 3\nskip\nsave\n'
        output = io.StringIO()
        self.assertEqual(play.play(args, io.StringIO(script), output), 0, output.getvalue()[-3000:])
        rows = [json.loads(line) for line in (out / 'steps.jsonl').read_text().splitlines()]
        self.assertEqual([r['host_result']['status'] for r in rows], ['ok', 'rejected', 'ok'])
        self.assertIn('cannot end movement', rows[1]['host_result']['error'])
        result = json.loads((out / 'result.json').read_text())
        self.assertEqual(result['observation_audit'], 'PASS')
        self.assertEqual(Path(result['save']['path']).read_bytes()[:8], b'C5RTSAVE')
        self.assertEqual(rows[1]['observation']['sha256'], rows[1]['next_observation']['sha256'])
