"""Incremental caller -> Rust -> fake host tests. No engine is loaded."""
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import unittest

import test_session as session


def action(seq, kind='checkpoint', *, turn=0, phase='initial', player=0, unit=-1, x=-1, y=-1, symbol='check'):
    return dict(op='action', version=1, id=seq, player=player, turn=turn, phase=phase,
                unit=unit, type=kind, x=x, y=y, symbol=symbol)


class InteractiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='civ5-interactive-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.count = 0

    def start(self, *, mutation='', fault='pass', timeout=4000, flags=None, large=False, read_output=True):
        self.count += 1
        out = self.root / str(self.count)
        out.mkdir()
        source = (session.HERE / 'fake_host.py').read_text()
        if large:
            source = source.replace('            # Observation mutation point for tests; private debug state remains unchanged.',
                "            obs['plots'] = [dict(x=x,y=y,visible=False,owner=None,improvement=-1,route=-1,current=None) for y in range(16) for x in range(16)]")
        if mutation:
            source = source.replace('    data = copy.deepcopy(state)\n',
                                    '    data = copy.deepcopy(state)\n' + mutation + '\n')
        # One refusal followed by successful requests tests recovery, not just repeated refusal.
        source = source.replace("if fault == 'rejected':", "if fault == 'rejected' and seq == 1:")
        host = out / 'host.py'
        host.write_text(source, encoding='utf-8')
        cmd = [str(session.EXE), 'session', '--interactive', '--host', sys.executable,
               '--out', str(out), '--timeout-ms', str(timeout), '--', str(host),
               '--out', str(out), '--command', 'none', '--mode', 'new']
        cmd += ['--observe-players', '0,1'] if flags is None else flags
        proc = subprocess.Popen(cmd, env={**os.environ, 'SESSION_FAULT': fault},
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(lambda: proc.poll() is None and proc.kill())
        lines = queue.Queue()
        def read():
            for line in proc.stdout:
                lines.put(line)
            lines.put(b'')
        if read_output:
            threading.Thread(target=read, daemon=True).start()
        return out, proc, lines

    def reply(self, run):
        line = run[2].get(timeout=7)
        self.assertTrue(line, 'runtime closed stdout before reply')
        value = json.loads(line)
        self.assertEqual(set(value), {'version', 'step', 'observation'})
        return value

    def send(self, run, value):
        run[1].stdin.write((json.dumps(value) + '\n').encode())
        run[1].stdin.flush()

    def finish(self, run, code=0):
        self.assertEqual(run[1].wait(timeout=7), code, run[1].stderr.read().decode())
        record = json.loads((run[0] / 'session_result.json').read_text())
        self.assertEqual(record['status'], 'pass' if code == 0 else 'fail')
        if record['host_pid'] is not None:
            self.assertFalse(session.alive(record['host_pid']))
        for stream in (run[1].stdin, run[1].stdout, run[1].stderr):
            stream.close()
        return record

    def close(self, run, seq, player=0):
        self.send(run, dict(op='close', version=1, id=seq, player=player))
        reply = self.reply(run)
        self.assertEqual(reply['step'], dict(id=seq, status='closed', error=None))
        self.assertEqual(reply['observation'], json.loads((run[0] / f'obs_final_p{player}.json').read_text()))
        self.finish(run)

    def test_incremental_ready_action_observation_and_close(self):
        run = self.start()
        ready = self.reply(run)
        self.assertEqual(ready['step']['status'], 'ready')
        self.assertFalse((run[0] / 'received.jsonl').exists())
        self.send(run, action(1, 'move', phase='human_active', unit=1002, x=4, y=4, symbol='-'))
        ack = self.reply(run)
        self.assertEqual(ack['observation'], json.loads((run[0] / 'obs_step_1_p0.json').read_text()))
        self.send(run, action(2, 'end_turn', phase='human_active', symbol='-'))
        self.assertEqual(self.reply(run)['observation']['turn'], 1)
        self.close(run, 3, player=1)

    def test_host_refusal_preserves_initial_phase_and_can_continue(self):
        run = self.start(fault='rejected')
        ready = self.reply(run)
        self.send(run, action(1, 'move', phase='human_active', unit=1002, x=4, y=4, symbol='-'))
        refused = self.reply(run)
        self.assertEqual(refused['step'], dict(id=1, status='rejected', error='not applicable'))
        self.assertEqual(refused['observation'], ready['observation'])
        self.send(run, action(2))
        self.assertEqual(self.reply(run)['step']['status'], 'ok')
        self.close(run, 3)

    def test_refusal_cannot_hide_state_change(self):
        run = self.start(fault='rejected', mutation="    if seq == 1: data['diagnostics']['rng']['sync']['call_count'] += 1")
        self.reply(run)
        self.send(run, action(1))
        self.assertIn('rejection', self.finish(run, 2)['error'])

    def test_refused_checkpoint_does_not_reserve_accepted_checkpoint_name(self):
        run = self.start(fault='rejected')
        self.reply(run)
        self.send(run, action(1))
        self.assertEqual(self.reply(run)['step']['status'], 'rejected')
        self.send(run, action(2))
        self.assertEqual(self.reply(run)['step']['status'], 'ok')
        self.close(run, 3)

    def test_checkpoint_and_damage_guards_remain_active(self):
        for kind, phase, mutation, reason in (
            ('checkpoint', 'initial', "data['players'][0]['units'][0]['x'] += 1", 'checkpoint'),
            ('end_turn', 'human_active', "data['players'][0]['units'][0]['damage'] += 40", 'damage')):
            with self.subTest(kind=kind):
                run = self.start(mutation='    if seq == 1: ' + mutation)
                self.reply(run)
                self.send(run, action(1, kind, phase=phase, symbol='check' if kind == 'checkpoint' else '-'))
                self.assertIn(reason, self.finish(run, 2)['error'])

    def test_stale_step_and_duplicate_request_fields_fail(self):
        run = self.start()
        self.reply(run)
        (run[0] / 'obs_step_1_p1.json').write_text('{}')
        self.send(run, action(1))
        self.assertIn('stale', self.finish(run, 2)['error'])
        run = self.start()
        self.reply(run)
        run[1].stdin.write(b'{"op":"close","version":1,"id":1,"id":1,"player":0}\n')
        run[1].stdin.flush()
        self.assertIn('duplicate', self.finish(run, 2)['error'])

    def test_unknown_viewer_and_missing_observation_mode_fail(self):
        run = self.start()
        self.reply(run)
        self.send(run, dict(op='close', version=1, id=1, player=2))
        self.assertIn('player', self.finish(run, 2)['error'])
        run = self.start(flags=[])
        self.assertIn('observe-players', self.finish(run, 2)['error'])

    def test_client_eof_and_idle_timeout_reap_host(self):
        run = self.start()
        self.reply(run)
        run[1].stdin.close()
        self.assertIn('EOF', self.finish(run, 2)['error'])
        run = self.start(timeout=700)
        self.reply(run)
        self.assertIn('timeout', self.finish(run, 2)['error'])

    def test_large_observations_and_output_backpressure(self):
        run = self.start(large=True)
        self.assertGreater(len(json.dumps(self.reply(run))), 16000)
        self.close(run, 1)
        run = self.start(large=True, timeout=700, read_output=False)
        self.assertIn('timeout', self.finish(run, 2)['error'])


if __name__ == '__main__':
    unittest.main()
