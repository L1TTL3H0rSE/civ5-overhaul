"""Run: python runtime/tests/test_session.py <path-to-civ5-runtime.exe>. Fake host only."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

EXE = Path(sys.argv.pop(1)).resolve()
HERE = Path(__file__).resolve().parent
ACTIONS = '''1 0 initial 0 -1 checkpoint -1 -1 before_human
2 0 human_active 0 1002 move 4 4 -
3 0 human_active 0 -1 checkpoint -1 -1 after_move
4 0 human_active 0 1001 skip -1 -1 -
5 0 human_active 0 1002 skip -1 -1 -
6 0 human_active 0 -1 end_turn -1 -1 -
'''


def alive(pid):
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(0x100000, False, pid)
    if not handle:
        return False
    try:
        return kernel.WaitForSingleObject(handle, 0) == 258
    finally:
        kernel.CloseHandle(handle)


@unittest.skipUnless(os.name == 'nt', 'Windows process-containment checks')
class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='civ5-session-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def command(self, name, actions=ACTIONS, timeout=3000):
        out = self.root / name
        out.mkdir()
        path = out / 'actions.txt'
        path.write_text(actions, encoding='ascii')
        return out, [str(EXE), 'session', '--host', sys.executable, '--actions', str(path),
                     '--out', str(out), '--timeout-ms', str(timeout), '--',
                     str(HERE / 'fake_host.py'), '--out', str(out), '--command', 'none']

    def invoke(self, name, actions=ACTIONS, timeout=3000):
        out, cmd = self.command(name, actions, timeout)
        completed = subprocess.run(cmd, env={**os.environ, 'SESSION_FAULT': name},
                                   capture_output=True, text=True, timeout=timeout / 1000 + 5)
        record = json.loads((out / 'session_result.json').read_text())
        return out, completed, record

    def test_incremental_success_and_run_wrapper(self):
        out, result, record = self.invoke('pass')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')
        self.assertEqual(record['host_exit_code'], 0)
        self.assertIsNone(record['error'])
        self.assertFalse(alive(record['host_pid']))
        protocol = [json.loads(line) for line in (out / 'protocol.jsonl').read_text().splitlines()]
        self.assertEqual([p['direction'] for p in protocol], ['response'] + ['request', 'response'] * 7)
        self.assertEqual([p['line'] for p in protocol if p['direction'] == 'request'],
                         ['1 ' + line for line in ACTIONS.splitlines()] + ['1 7 close'])
        stand = self.root / 'stand.py'
        stand.write_text('import json,sys\nfrom pathlib import Path\n'
                         'Path(sys.argv[-1]).write_text(json.dumps(sys.argv[1:]))\n'
                         'sys.exit(1)\n')
        output = self.root / 'wrapper_args.json'
        wrapped = subprocess.run([str(EXE), 'run', '--stand', str(stand), '--', 'argument with spaces', str(output)],
                                 capture_output=True, text=True, timeout=5)
        self.assertEqual(wrapped.returncode, 1, wrapped.stderr)
        self.assertEqual(json.loads(output.read_text()),
                         ['--session-client', str(EXE), 'argument with spaces', str(output)])

    def test_protocol_and_state_fail_closed(self):
        faults = ['wrong_id', 'wrong_pid', 'wrong_version', 'unknown_status', 'unknown_field',
                  'missing_field', 'duplicate_field', 'wrong_path', 'wrong_phase', 'invalid_json',
                  'oversized', 'truncated', 'missing_snapshot', 'snapshot_version', 'snapshot_turn',
                  'snapshot_player', 'inactive', 'missing_unit', 'unit_disappeared', 'rejected',
                  'startup_error', 'crash', 'no_move', 'no_spend', 'no_turn', 'double_turn',
                  'no_restore', 'bad_result', 'missing_result', 'exit_nonzero', 'extra_response']
        for fault in faults:
            with self.subTest(fault=fault):
                out, result, record = self.invoke(fault)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertTrue(record['error'])
                self.assertFalse(alive(record['host_pid']))
                if fault in ('rejected', 'no_move', 'no_spend', 'unit_disappeared'):
                    requests = [json.loads(line) for line in (out / 'received.jsonl').read_text().splitlines()]
                    self.assertLessEqual(len(requests), 2, 'sent actions after failed acknowledgment')

    def test_preflight_and_current_state_stop_before_dispatch(self):
        cases = {
            'bad_type': ACTIONS.replace('move 4 4', 'teleport 4 4'),
            'bad_phase': ACTIONS.replace('initial', 'ai_active'),
            'duplicate_id': ACTIONS.replace('2 0 human_active', '1 0 human_active'),
            'truncated_actions': ACTIONS.rstrip(),
            'reserved_checkpoint': ACTIONS.replace('before_human', 'step_1'),
            'wrong_turn': ACTIONS.replace(' 0 ', ' 1 ', 1),
            'actual_wrong_turn': ACTIONS.replace(' 0 initial', ' 2 initial').replace(' 0 human_active', ' 2 human_active'),
            'wrong_player': ACTIONS.replace('initial 0 ', 'initial 1 '),
        }
        for name, actions in cases.items():
            with self.subTest(case=name):
                out, completed, record = self.invoke(name, actions)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertFalse((out / 'received.jsonl').exists())

    def test_timeouts_kill_only_owned_tree(self):
        unrelated = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])
        try:
            for fault in ('hang', 'step_timeout'):
                with self.subTest(fault=fault):
                    out, result, record = self.invoke(fault, timeout=800)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertTrue(record['error'].startswith('timeout:'), record)
                    self.assertFalse(alive(record['host_pid']))
                    if (out / 'fake_pids.json').exists():
                        self.assertTrue(all(not alive(pid) for pid in json.loads((out / 'fake_pids.json').read_text())))
                    self.assertIsNone(unrelated.poll())
        finally:
            unrelated.kill()
            unrelated.wait()

    def test_write_timeout(self):
        actions = ''.join(f'{i} 0 initial 0 -1 checkpoint -1 -1 c{i}\n' for i in range(1, 10001))
        _, result, record = self.invoke('write_blocked', actions, timeout=1500)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertTrue(record['error'].startswith('timeout:'), record)
        self.assertFalse(alive(record['host_pid']))

    def test_console_cancellation(self):
        out, cmd = self.command('cancel', timeout=10000)
        startup = subprocess.STARTUPINFO()
        startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        driver = subprocess.Popen(cmd, env={**os.environ, 'SESSION_FAULT': 'hang'},
                                  creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            until = time.monotonic() + 5
            while not (out / 'fake_pids.json').exists() and time.monotonic() < until:
                time.sleep(.02)
            self.assertTrue((out / 'fake_pids.json').exists(), 'host did not start')
            # An isolated helper attaches to the hidden driver's console and sends Ctrl+Break.
            helper = '''import ctypes,sys,time
k=ctypes.windll.kernel32
k.FreeConsole()
assert k.AttachConsole(int(sys.argv[1]))
handler=ctypes.WINFUNCTYPE(ctypes.c_int,ctypes.c_ulong)(lambda event: 1)
assert k.SetConsoleCtrlHandler(handler,True)
assert k.GenerateConsoleCtrlEvent(1,0)
time.sleep(.2)
k.FreeConsole()
'''
            subprocess.run([sys.executable, '-c', helper, str(driver.pid)], check=True, timeout=3)
            _, stderr = driver.communicate(timeout=5)
            self.assertEqual(driver.returncode, 2, stderr)
            record = json.loads((out / 'session_result.json').read_text())
            self.assertEqual(record['error'], 'cancelled')
            self.assertTrue(all(not alive(pid) for pid in json.loads((out / 'fake_pids.json').read_text())))
        finally:
            if driver.poll() is None:
                driver.kill()
                driver.communicate(timeout=5)

    def test_driver_death_kills_host_and_descendant(self):
        out, cmd = self.command('parent_death', timeout=10000)
        driver = subprocess.Popen(cmd, env={**os.environ, 'SESSION_FAULT': 'parent_death'},
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            until = time.monotonic() + 5
            while not (out / 'fake_pids.json').exists() and time.monotonic() < until:
                time.sleep(.02)
            self.assertTrue((out / 'fake_pids.json').exists(), 'host did not start')
            pids = json.loads((out / 'fake_pids.json').read_text())
            self.assertTrue(all(alive(pid) for pid in pids))
            driver.kill()
            driver.communicate(timeout=5)
            until = time.monotonic() + 3
            while any(alive(pid) for pid in pids) and time.monotonic() < until:
                time.sleep(.02)
            self.assertTrue(all(not alive(pid) for pid in pids))
            self.assertNotEqual(json.loads((out / 'session_result.json').read_text())['status'], 'pass')
        finally:
            if driver.poll() is None:
                driver.kill()
                driver.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main(verbosity=2)
