"""Synthetic trace checks only: python -m unittest stand.test_decision_trace -v."""
import contextlib
import io
import json
import pathlib
import tempfile
import unittest

from stand import decision_trace as trace


# Entirely synthetic; no game log, save, or installed DLL is a test dependency.
LOG = '''unrelated host startup
P15 start turn=7 player=2 unit=99 x=3 y=4 moves=60 value=-8 elapsed=11 rng=18446744073709551615 calls=5
P15 candidate player=2 unit=99 x=3 y=4 value=-8 incumbent=-8 accept=0
unrelated runtime line
P15 candidate player=2 unit=99 x=2 y=4 value=19 incumbent=-8 accept=1
P15 choice player=2 unit=99 x=2 y=4 value=19
'''
DATA = json.loads('{"decisions":[{"start":{"turn":7,"player":2,"unit":99,"x":3,"y":4,"moves":60,"value":-8,"elapsed":11,"rng":18446744073709551615,"calls":5},"candidates":[{"player":2,"unit":99,"x":3,"y":4,"value":-8,"incumbent":-8,"accept":0},{"player":2,"unit":99,"x":2,"y":4,"value":19,"incumbent":-8,"accept":1}],"choice":{"player":2,"unit":99,"x":2,"y":4,"value":19}}]}')


class DecisionTrace(unittest.TestCase):
    def test_prefixes_values_and_order(self):
        host = '\n'.join('net: ' + line for line in LOG.splitlines())
        game = '\n'.join('[123.456] DBG: ' + line for line in LOG.splitlines())
        self.assertEqual(trace.parse_trace(host), DATA)
        self.assertEqual(trace.parse_trace(game), DATA)
        self.assertEqual(trace.parse_trace(LOG + LOG)['decisions'], DATA['decisions'] * 2)

    def test_missing_and_invalid(self):
        broken = [
            '', 'P15 other unrelated=1',
            LOG.replace(' calls=5', ''),
            LOG.replace('moves=60', 'moves=60.0'),
            LOG.replace('moves=60', 'moves=true'),
            LOG.replace('calls=5', 'calls=5 extra=1'),
            LOG.replace('calls=5', 'calls=5 calls=6'),
            LOG.replace('P15 start', 'P15 ignored'),
            LOG[:LOG.index('P15 choice')],
            LOG[:LOG.index('P15 candidate')] + LOG[LOG.index('P15 choice'):],
            LOG.replace('P15 candidate player=2 unit=99', 'P15 candidate player=2 unit=98', 1),
            LOG.replace('P15 choice player=2', 'P15 choice player=3'),
            LOG.replace('P15 candidate', 'P15 typo', 1),
            LOG[:LOG.index('P15 choice')] + LOG,
            LOG + 'P15 choice player=2 unit=99 x=2 y=4 value=19',
        ]
        for text in broken:
            with self.subTest(text=text), self.assertRaises(trace.TraceError):
                trace.parse_trace(text)

    def test_first_difference_follows_events(self):
        changed = trace.parse_trace(LOG.replace('value=19', 'value=20', 1))
        self.assertEqual(trace.first_diff(DATA, changed), ('decisions[0].candidates[1].value', 19, 20))
        changed['decisions'][0]['start']['rng'] = 4
        self.assertEqual(trace.first_diff(DATA, changed), ('decisions[0].start.rng', 18446744073709551615, 4))
        changed = trace.parse_trace(LOG)
        changed['decisions'][0]['candidates'].reverse()
        self.assertTrue(trace.first_diff(DATA, changed)[0].startswith('decisions[0].candidates[0].'))
        self.assertEqual(trace.first_diff(DATA, trace.parse_trace(LOG + LOG))[0], 'decisions[1]')
        self.assertIsNone(trace.first_diff(DATA, trace.parse_trace(LOG)))

    def test_cli_and_files(self):
        with tempfile.TemporaryDirectory() as directory:
            a, b = (pathlib.Path(directory, name) for name in ('host.log', 'net_message_debug.log'))
            a.write_text(LOG, encoding='utf-8')
            b.write_text(LOG, encoding='utf-8-sig')
            self.assertIsNone(trace.compare_logs(a, b))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(trace.main([str(a)]), 0)
            self.assertEqual(json.loads(output.getvalue()), DATA)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(trace.main([str(a), str(b)]), 0)
                b.write_text(LOG.replace('elapsed=11', 'elapsed=12'), encoding='utf-8')
                self.assertEqual(trace.main([str(a), str(b)]), 1)
            with contextlib.redirect_stderr(io.StringIO()):
                b.write_text('no decisions', encoding='utf-8')
                self.assertEqual(trace.main([str(a), str(b)]), 2)
                self.assertEqual(trace.main([str(a), str(b.with_name('missing.log'))]), 2)


if __name__ == '__main__':
    unittest.main()
