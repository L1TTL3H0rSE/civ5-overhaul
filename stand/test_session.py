"""P2 checks. RunnerSession is fake-only; RealSession requires CIV5_SESSION_REAL=1.

    python -m unittest stand.test_session.RunnerSession -v
    $env:CIV5_SESSION_REAL='1'; python -m unittest stand.test_session.RealSession -v
"""
import copy
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from stand.test_stand import FAKE, HERE, ROOT, alive, make_db, run, snapdiff


class RunnerSession(unittest.TestCase):
    """[FAKE CLIENT/HOST] Private preparation and session evidence; no game code runs."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='session-fake-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db, self.text, self.fixture = [os.path.join(self.tmp, n) for n in ('db', 'text', 'fixture')]
        make_db(self.db)
        make_db(self.text)
        Path(self.fixture).write_bytes(b'fake fixture and DLL')
        self.actions = [dict(seq=1, turn=0, phase='human_active', player=0, unit=1002,
                             type='move', params=dict(x=4, y=4)),
                        dict(seq=2, turn=0, phase='human_active', player=0, unit=-1,
                             type='checkpoint', params=dict(name='after_move')),
                        dict(seq=3, turn=0, phase='human_active', player=0, unit=-1,
                             type='end_turn', params={})]
        self.exp = dict(version=1, name='fake_session', mode='new', repeat=3, seed=12345,
                        fixture=dict(kind='map', path=self.fixture, sha256=run.sha256(self.fixture)),
                        environment=dict(dll_sha256=run.sha256(self.fixture), db_sha256=run.sha256(self.db)),
                        actions=self.actions, conformance=dict(required=False, checkpoints=['initial', 'final'],
                                                             required_fields=['version', 'turn', 'players']))
        self.experiment = os.path.join(self.tmp, 'experiment.json')
        self.write(self.experiment, self.exp)
        self.argv = ['--experiment', self.experiment, '--host', FAKE, '--session-client', sys.executable,
                     '--db-source', self.db, '--text-source', self.text, '--dll', self.fixture,
                     '--runs-dir', os.path.join(self.tmp, 'runs')]
        self.behavior = 'pass'

    @staticmethod
    def write(path, value):
        Path(path).write_text(json.dumps(value), encoding='utf-8')

    def fake_client(self, cmd, **kwargs):
        self.assertEqual(cmd[:2], [sys.executable, 'session'])
        split = cmd.index('--')
        args = dict(zip(cmd[2:split:2], cmd[3:split:2]))
        host_args = dict(zip(cmd[split + 1::2], cmd[split + 2::2]))
        self.assertNotIn('--actions', host_args)
        self.assertNotIn('--turns', host_args)
        self.assertEqual(host_args['--command'], 'none')
        self.assertEqual(kwargs['stdout'], subprocess.DEVNULL)
        self.assertEqual(Path(host_args['--map']).read_bytes(), Path(self.fixture).read_bytes())
        self.assertNotEqual(host_args['--db'], self.db)
        directory = args['--out']
        kwargs['stderr'].write(b'fake host stderr\n')
        state = dict(version=2, turn=0, active_player=0, players=[dict(id=0, x=3)],
                     diagnostics=dict(coverage=dict(observed=['turn', 'players'], missing={})))
        entries, snapshots = [], []

        def snapshot(name):
            self.write(os.path.join(directory, name), state)
            snapshots.append(name)

        def response(seq, status, name, phase):
            entries.append(dict(direction='response', line=json.dumps(dict(
                version=1, id=seq, status=status, pid=1234, turn=state['turn'], active_player=0,
                phase=phase, snapshot=name, error=None))))

        snapshot('snap_initial.json')
        response(0, 'ready', 'snap_initial.json', 'initial')
        for c, line in zip(self.actions, run.action_text(self.actions).splitlines()):
            entries.append(dict(direction='request', line='1 ' + line))
            if c['type'] == 'move':
                state['players'][0]['x'] = c['params']['x']
            elif c['type'] == 'end_turn':
                state['turn'] += 1
            elif c['type'] == 'checkpoint':
                snapshot(f'snap_{c["params"]["name"]}.json')
            name = f'snap_step_{c["seq"]}.json'
            snapshot(name)
            response(c['seq'], 'ok', name, 'human_active')
        snapshot('snap_after_command.json')
        snapshot('snap_final.json')
        entries.append(dict(direction='request', line=f'1 {len(self.actions) + 1} close'))
        response(len(self.actions) + 1, 'closed', 'snap_final.json', 'human_active')
        result = dict(mode='new', status='pass', stages=dict.fromkeys(run.STAGES, 'skipped'), error=None,
                      injected=None, snapshots=snapshots)
        result['stages'].update(dict.fromkeys(run.required_stages('new', actions=self.actions), 'pass'))
        session = dict(version=1, status='pass', error=None, host_exit_code=0, host_pid=1234)
        client_code = 0
        if self.behavior in ('client_fail', 'crash', 'timeout'):
            client_code = 1
            session.update(status='fail', error='client failed')
        if self.behavior in ('crash', 'timeout'):
            result.update(status='running', stages=dict.fromkeys(run.STAGES, 'skipped'), snapshots=[])
            result['stages']['init'] = 'running'
            session['host_exit_code'] = 0xC0000005 if self.behavior == 'crash' else 1
            if self.behavior == 'timeout':
                session['error'] = 'timeout: waiting for ready'
        if self.behavior == 'bad_transcript':
            entries.pop()
        self.write(os.path.join(directory, 'result.json'), result)
        if self.behavior != 'missing_result':
            self.write(os.path.join(directory, 'session_result.json'), session)
        Path(directory, 'protocol.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in entries), encoding='utf-8')
        Path(directory, 'commands.jsonl').write_text(''.join(json.dumps(c) + '\n' for c in self.actions), encoding='utf-8')
        return mock.Mock(pid=5678, wait=mock.Mock(return_value=client_code))

    def stand(self):
        with mock.patch.object(run.subprocess, 'Popen', side_effect=self.fake_client), \
                mock.patch.object(run, 'git_state', return_value=dict(head='fake', dirty=True)):
            return run.main(self.argv)

    def test_pass_prepares_and_assesses(self):
        code, records = self.stand()
        self.assertEqual((code, len(records)), (0, 3))
        for rec in records:
            self.assertEqual((rec['pid'], rec['client_pid'], rec['exit_code'], rec['client_exit_code']), (1234, 5678, 0, 0))
            self.assertEqual(rec['repeatability']['status'], 'PASS')
            self.assertEqual(rec['conformance']['status'], 'NOT_CHECKED')
            manifest = snapdiff.load(os.path.join(rec['run_dir'], 'manifest.json'))
            self.assertEqual(manifest['transport'], 'session-stdio-v1')
            self.assertEqual(manifest['session_client']['sha256'], run.sha256(sys.executable))
            self.assertEqual(Path(rec['run_dir'], 'host.log').read_text(), 'fake host stderr\n')

    def test_client_host_failures_are_distinct(self):
        for behavior, verdict, host_code in [('client_fail', 'FAIL', 0), ('crash', 'CRASH', 0xC0000005),
                                             ('timeout', 'TIMEOUT', 1), ('missing_result', 'INCONSISTENT', None),
                                             ('bad_transcript', 'INCONSISTENT', 0)]:
            with self.subTest(behavior=behavior):
                self.behavior = behavior
                code, records = self.stand()
                self.assertEqual(code, 1)
                self.assertEqual([(r['verdict'], r['exit_code']) for r in records], [(verdict, host_code)] * 3)

    def test_requires_experiment_and_client(self):
        self.assertEqual(run.main(['--scenario', 'new', '--session-client', sys.executable]), (2, []))
        self.argv[self.argv.index('--session-client') + 1] = os.path.join(self.tmp, 'absent.exe')
        self.assertEqual(run.main(self.argv), (2, []))

    def test_protocol_corruption_cannot_pass(self):
        _, [rec, *_] = self.stand()
        directory = rec['run_dir']
        path = Path(directory, 'protocol.jsonl')
        entries = [json.loads(line) for line in path.read_text().splitlines()]
        for field, value in [('version', 2), ('id', 99), ('pid', 99), ('status', 'rejected'),
                             ('phase', 'initial'), ('turn', 99), ('active_player', 99),
                             ('snapshot', '../snap_initial.json'), ('error', 'oops'), ('extra', True)]:
            with self.subTest(field=field):
                changed = copy.deepcopy(entries)
                response = json.loads(changed[2]['line'])
                response[field] = value
                changed[2]['line'] = json.dumps(response)
                path.write_text(''.join(json.dumps(e) + '\n' for e in changed))
                self.assertTrue(run.check_session_run(directory, self.actions, 1234))
        path.write_text(''.join(json.dumps(e) + '\n' for e in entries[:-1]))
        self.assertTrue(run.check_session_run(directory, self.actions, 1234))
        path.write_text('\n'.join(json.dumps(e) for e in entries))
        self.assertTrue(run.check_session_run(directory, self.actions, 1234))

    def test_common_comparison_does_not_hide_session_repeat_difference(self):
        _, records = self.stand()
        directories = [r['run_dir'] for r in records]
        step = Path(directories[1], 'snap_step_1.json')
        state = json.loads(step.read_text())
        state['players'][0]['x'] = 99
        self.write(step, state)
        expected = run.snapshot_names(self.actions)
        self.assertTrue(run.compare_snapshots(directories, expected)[1])
        self.assertEqual(run.compare_snapshots(directories, expected, expected_only=True), (sorted(expected), []))


@unittest.skipUnless(os.environ.get('CIV5_SESSION_REAL') == '1', 'REAL ENGINE session checks require CIV5_SESSION_REAL=1')
class RealSession(unittest.TestCase):
    """[REAL ENGINE] Explicit opt-in; every process uses private copies and is reaped."""

    @classmethod
    def setUpClass(cls):
        cls.inputs = {key: os.environ.get('CIV5_SESSION_' + key.upper(), run.DEFAULTS[key])
                      for key in ('host', 'dll', 'db_source', 'text_source', 'game')}
        cls.client = os.environ.get('CIV5_SESSION_CLIENT', os.path.join(ROOT, 'runtime', 'target', 'debug', 'civ5-runtime.exe'))
        cls.map = os.environ.get('CIV5_FIXTURE_MAP', os.path.join(ROOT, 'host', 'fixtures', 'tiny_map.lua'))
        for key in ('host', 'dll', 'db_source', 'text_source'):
            if not os.path.isfile(cls.inputs[key]):
                raise unittest.SkipTest(f'real input missing: {key} {cls.inputs[key]}')

    def prepare(self, name):
        directory = run.make_run_dir(run.DEFAULTS['runs_dir'], 'test-session-' + name)
        for key, filename in (('db_source', 'gameplay.db'), ('text_source', 'localization.db')):
            run.sqlite_copy(self.inputs[key], os.path.join(directory, filename))
        shutil.copy2(self.map, os.path.join(directory, 'map.lua'))
        args = ['--mode', 'new', '--out', directory, '--db', os.path.join(directory, 'gameplay.db'),
                '--text', os.path.join(directory, 'localization.db'), '--dll', self.inputs['dll'],
                '--game', self.inputs['game'], '--map', os.path.join(directory, 'map.lua'), '--command', 'none']
        return directory, args

    def start(self, name, extra_args=()):
        self.directory, args = self.prepare(name)
        log = open(os.path.join(self.directory, 'host.log'), 'wb')
        self.addCleanup(log.close)
        self.proc = subprocess.Popen([self.inputs['host'], *args, *extra_args, '--session', 'stdio'], cwd=self.directory,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
        self.addCleanup(self.cleanup_process, self.proc)
        self.responses = queue.Queue()

        def read():
            for line in self.proc.stdout:
                self.responses.put(line)
            self.responses.put(b'')

        self.reader = threading.Thread(target=read, daemon=True)
        self.reader.start()
        ready = self.receive()
        self.assertEqual((ready['status'], ready['id'], ready['pid'], ready['phase']), ('ready', 0, self.proc.pid, 'initial'))
        return self.snapshot(ready)

    @staticmethod
    def cleanup_process(proc):
        if proc.poll() is None:
            run.kill_tree(proc)
        for stream in (proc.stdin, proc.stdout):
            if stream:
                stream.close()

    def receive(self):
        line = self.responses.get(timeout=60)
        self.assertTrue(line.endswith(b'\n'), f'missing or truncated response: {line!r}')
        response = json.loads(line)
        self.assertEqual(set(response), set('version id status pid turn active_player phase snapshot error'.split()))
        self.assertEqual(response['version'], 1)
        return response

    def send(self, line):
        self.proc.stdin.write((line + '\n').encode('ascii'))
        self.proc.stdin.flush()
        return self.receive()

    def snapshot(self, response):
        name = response['snapshot']
        self.assertEqual(os.path.basename(name), name)
        data = snapdiff.load(os.path.join(self.directory, name))
        self.assertEqual(data['version'], 2)
        self.assertEqual((data['turn'], data['active_player']), (response['turn'], response['active_player']))
        return data

    def test_rejections_do_not_advance_and_session_continues(self):
        previous = self.start('rejections')
        invalid = ['0 ai 0 1002 skip -1 -1 -', '99 human_active 0 1002 skip -1 -1 -',
                   '0 human_active 1 1002 skip -1 -1 -', '0 human_active 0 99999 skip -1 -1 -',
                   '0 human_active 0 1002 move 99999 99999 -', '0 human_active 0 1002 move 3 4 -',
                   '0 human_active 0 1002 move 8 4 -', '0 human_active 0 -1 end_turn -1 -1 -']
        for seq, action in enumerate(invalid, 1):
            response = self.send(f'1 {seq} {action}')
            self.assertEqual((response['id'], response['status'], response['phase'], response['snapshot']),
                             (seq, 'rejected', 'initial', f'snap_step_{seq}.json'))
            self.assertIsNotNone(response['error'])
            current = self.snapshot(response)
            self.assertIsNone(snapdiff.first_diff(previous, current), response)
            previous = current
        seq = len(invalid) + 1
        accepted = self.send(f'1 {seq} 0 human_active 0 1002 move 4 4 -')
        self.assertEqual((accepted['status'], accepted['phase']), ('ok', 'human_active'))
        state = self.snapshot(accepted)
        human = next(p for p in state['players'] if p['id'] == 0)
        warrior = next(u for u in human['units'] if u['id'] == 1002)
        self.assertEqual((warrior['x'], warrior['y']), (4, 4))
        closed = self.send(f'1 {seq + 1} close')
        self.assertEqual(closed['status'], 'closed')
        self.assertEqual(self.proc.wait(timeout=10), 0)
        result = snapdiff.load(os.path.join(self.directory, 'result.json'))
        self.assertEqual((result['status'], result['stages']['teardown']), ('pass', 'pass'))
        journal = [json.loads(s) for s in Path(self.directory, 'commands.jsonl').read_text().splitlines()]
        self.assertEqual([(c['seq'], c['type'], c['unit']) for c in journal], [(1, 'move', 1002)])

    def test_unknown_version_type_and_malformed_requests_do_not_dispatch(self):
        previous = self.start('invalid-protocol')
        for seq, line in enumerate(['2 1 0 human_active 0 1002 skip -1 -1 -',
                                    '1 2 0 human_active 0 1002 teleport 4 4 -', '1 3 nonsense'], 1):
            response = self.send(line)
            self.assertEqual((response['id'], response['status'], response['snapshot']),
                             (seq, 'rejected', f'snap_step_{seq}.json'))
            self.assertIsNone(snapdiff.first_diff(previous, self.snapshot(response)))
        journal = Path(self.directory, 'commands.jsonl')
        self.assertFalse(journal.exists() and journal.read_text().strip())
        self.assertEqual(self.send('1 4 0 human_active 0 1002 move 4 4 -')['status'], 'ok')
        self.assertEqual(self.send('1 5 close')['status'], 'closed')
        self.assertEqual(self.proc.wait(timeout=10), 0)

    def test_reused_or_wrong_id_ends_without_overwriting_snapshot(self):
        for request in ('1 1 0 human_active 0 1002 skip -1 -1 -', '1 99 close'):
            with self.subTest(request=request):
                self.start('bad-id')
                response = self.send('1 1 0 initial 0 -1 checkpoint -1 -1 before_input')
                self.assertEqual(response['status'], 'ok')
                path = Path(self.directory, response['snapshot'])
                before = path.read_bytes()
                response = self.send(request)
                self.assertEqual((response['status'], response['snapshot']), ('error', None))
                self.assertNotEqual(self.proc.wait(timeout=10), 0)
                self.assertEqual(path.read_bytes(), before)

    def test_truncated_and_eof_fail(self):
        for fragment in (b'', b'1 1 0 human_active 0 1002 skip -1 -1 -', b'1 1 ' + b'x' * 1025 + b'\n'):
            with self.subTest(fragment=fragment[:20]):
                self.start('eof')
                self.proc.stdin.write(fragment)
                self.proc.stdin.close()
                self.assertNotEqual(self.proc.wait(timeout=15), 0)
                result = snapdiff.load(os.path.join(self.directory, 'result.json'))
                self.assertEqual(result['status'], 'fail')
                self.assertEqual(result['stages']['command'], 'fail')
                self.assertEqual(result['error']['stage'], 'command')
                self.assertEqual(run.judge(result, self.proc.returncode, False, 'new')[0], 'FAIL')
                journal = Path(self.directory, 'commands.jsonl')
                self.assertFalse(journal.exists() and journal.read_text().strip())
                self.assertFalse(alive(self.proc.pid))

    def test_broken_output_at_close_cannot_leave_pass(self):
        directory, args = self.prepare('broken-output')
        with open(os.path.join(directory, 'host.log'), 'wb') as log:
            proc = subprocess.Popen([self.inputs['host'], *args, '--session', 'stdio'], cwd=directory,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
            self.addCleanup(self.cleanup_process, proc)
            ready = queue.Queue()
            reader = threading.Thread(target=lambda: ready.put(proc.stdout.readline()), daemon=True)
            reader.start()
            self.assertEqual(json.loads(ready.get(timeout=60))['status'], 'ready')
            reader.join(timeout=5)
            proc.stdout.close()
            proc.stdin.write(b'1 1 close\n')
            proc.stdin.flush()
            self.assertNotEqual(proc.wait(timeout=15), 0)
        result = snapdiff.load(os.path.join(directory, 'result.json'))
        self.assertEqual((result['status'], result['error']['stage']), ('fail', 'command'))
        self.assertEqual(result['stages']['teardown'], 'pass')
        self.assertEqual(run.judge(result, proc.returncode, False, 'new')[0], 'FAIL')

    def test_fixed_batch_and_session_share_existing_checkpoints(self):
        if not os.path.isfile(self.client):
            self.skipTest(f'Rust client missing: {self.client}')
        experiment = os.path.join(HERE, 'scenarios', 'tiny_map_move_turn.json')
        args = ['--experiment', experiment, '--map', self.map, '--host', self.inputs['host'],
                '--dll', self.inputs['dll'], '--db-source', self.inputs['db_source'],
                '--text-source', self.inputs['text_source'], '--game', self.inputs['game']]
        batch_code, batch = run.main(args)
        session_code, sessions = run.main(args + ['--session-client', self.client])
        self.assertEqual((batch_code, session_code), (0, 0))
        names = {p.name for p in Path(batch[0]['run_dir']).glob('snap_*.json')}
        names.update(run.snapshot_names(run.read_experiment(experiment)['actions']))
        _, problems = run.compare_snapshots([batch[0]['run_dir'], sessions[0]['run_dir']], names, expected_only=True)
        self.assertEqual(problems, [])
        # Default repeatability includes every extra snap_step file.
        self.assertEqual(run.compare_snapshots([r['run_dir'] for r in sessions], names)[1], [])

    def test_rust_crash_timeout_and_parent_cancellation_leave_no_host(self):
        if not os.path.isfile(self.client):
            self.skipTest(f'Rust client missing: {self.client}')
        for fault in ('crash', 'hang', 'cancel'):
            with self.subTest(fault=fault):
                directory, args = self.prepare(fault)
                actions = os.path.join(directory, 'actions.txt')
                Path(actions).write_text('1 0 human_active 0 1002 move 4 4 -\n')
                args += ['--inject', 'crash' if fault == 'crash' else 'hang']
                log = open(os.path.join(directory, 'host.log'), 'wb')
                self.addCleanup(log.close)
                client = subprocess.Popen([self.client, 'session', '--host', self.inputs['host'], '--actions', actions,
                                           '--out', directory, '--timeout-ms', '60000' if fault == 'cancel' else '3000',
                                           '--', *args], cwd=directory, stdout=subprocess.DEVNULL, stderr=log)
                self.addCleanup(self.cleanup_process, client)
                if fault == 'cancel':
                    # Kill only the owner: the Rust Job Object must dispose of its host.
                    deadline, host_pid = time.monotonic() + 10, None
                    while time.monotonic() < deadline:
                        children = subprocess.run(['powershell', '-NoProfile', '-Command',
                                                   f'(Get-CimInstance Win32_Process -Filter "ParentProcessId={client.pid}").ProcessId'],
                                                  capture_output=True, text=True, timeout=5).stdout.split()
                        if children:
                            host_pid = int(children[0])
                            break
                        time.sleep(.05)
                    self.assertIsNotNone(host_pid, 'host never started')
                    client.kill()
                    client.wait(timeout=10)
                else:
                    self.assertNotEqual(client.wait(timeout=15), 0)
                    result = snapdiff.load(os.path.join(directory, 'session_result.json'))
                    self.assertEqual(result['status'], 'fail')
                    host_pid = result['host_pid']
                    if fault == 'hang':
                        self.assertTrue(result['error'].startswith('timeout:'), result)
                    else:
                        self.assertNotIn(result['host_exit_code'], (0, 2, 3, 4), result)
                deadline = time.monotonic() + 5
                while alive(host_pid) and time.monotonic() < deadline:
                    time.sleep(.05)
                self.assertFalse(alive(host_pid), f'orphan host {host_pid}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
