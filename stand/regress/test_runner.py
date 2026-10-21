"""RG1 runner on the stand-in core (fake_core.py): queue, ledger, PAUSE, STOP, resume after a killed runner. No native core."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runner
import report
import status

SCRATCH = Path('E:/civ5-rg1-20261020/tmp')  # decision 99: run data on E:, not C:


def args(data, root, *extra):
    return ['run', '--data', str(data), '--root', str(root), '--batch-dir', str(root/'work'), '--bundle', str(root/'bundle'), *extra,
            '--command', sys.executable, str(HERE/'fake_core.py'), '--workers', '1']


class RunnerTest(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=SCRATCH if SCRATCH.parent.exists() else None)
        self.root = Path(self.tmp.name)
        (self.root/'bundle').mkdir()
        (self.root/'bundle/core.dll').write_text('abc')
        self.data = self.root/'data'
        self.gates = []
        patches = [mock.patch.object(runner, 'POLL', 0.05), mock.patch.object(runner, 'PAUSE', self.root/'PAUSE'),
                   mock.patch.object(runner.memory_gate, 'wait', lambda *a: self.gates.append(a)),
                   mock.patch.dict(os.environ, FAKE_SECONDS='0.05', FAKE_FAIL='row-b')]
        for patch in patches:
            patch.start(); self.addCleanup(patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def ledger(self):
        return runner.read(self.data/'ledger.json')

    def test_full_queue(self):
        self.assertEqual(runner.main(args(self.data, self.root)), 0)
        ledger = self.ledger()
        self.assertEqual(ledger['status'], 'DONE')
        self.assertEqual([r['name'] for r in ledger['results']], os.environ.get('FAKE_ROWS', 'cl2,row-a,row-b,cl5-canonical,cl5-fresh-reload,row-c').split(','))
        self.assertEqual(ledger['counts'], {'PASS': 4, 'FAIL': 1, 'NOT RUN': 1})
        rows = {r['name']: r for r in ledger['results']}
        self.assertEqual(rows['cl2']['reason'], 'Excluded from the runner queue')
        self.assertEqual(rows['row-b']['error'], 'fake failure')
        # the dependent row runs in its prerequisite's batch, one gate per batch at 4096 MB
        self.assertEqual(rows['cl5-canonical']['ledger'], rows['cl5-fresh-reload']['ledger'])
        self.assertEqual([g[0] for g in self.gates], ['rg1-row-a', 'rg1-row-b', 'rg1-cl5-canonical', 'rg1-row-c'])
        self.assertTrue(all(g[2] == 4096 for g in self.gates))
        attempt = rows['row-a']['attempts'][0]
        self.assertEqual(attempt['inner_memory_wait_seconds'], 60)
        self.assertAlmostEqual(attempt['core_seconds'], attempt['seconds']-60)
        # after the row only reports remain
        target = Path(attempt['target'])
        self.assertTrue((target/'run.json').is_file())
        self.assertFalse(list(target.rglob('*.dmp')))
        self.assertEqual(len((self.data/'pruned.jsonl').read_text().splitlines()), 5)
        s = status.summary(self.data)
        self.assertEqual((s['queued'], s['remaining_estimate_seconds'], s['runner_alive']), (0, 0, False))
        e = report.evidence(self.data, 'test', 'RG1')
        self.assertEqual(e['regressions']['counts'], ledger['counts'])
        self.assertEqual(set(e['regressions']['rows'][1]) >= {'name', 'status', 'reason', 'ledger'}, True)
        self.assertEqual(e['regressions']['ledgers']['data']['binaries'], ledger['binaries'])

    def test_stop_then_restart_continues(self):
        def gate(*a):
            self.gates.append(a)
            if len(self.gates) == 2:
                (self.data/'STOP').touch()
        with mock.patch.object(runner.memory_gate, 'wait', gate):
            runner.main(args(self.data, self.root))
        ledger = self.ledger()
        self.assertEqual((ledger['status'], ledger['reason']), ('STOPPED', 'STOP file'))
        self.assertEqual([r['name'] for r in ledger['results'] if r['state'] == 'done'], ['cl2', 'row-a'])
        (self.data/'STOP').unlink()
        runner.main(['run', '--data', str(self.data)])  # restart: config and queue from the data directory
        ledger = self.ledger()
        self.assertEqual(ledger['status'], 'DONE')
        self.assertEqual([len(r['attempts']) for r in ledger['results']], [0, 1, 1, 1, 1, 1])

    def test_pause_blocks_new_rows(self):
        (self.root/'PAUSE').touch()
        thread = threading.Thread(target=runner.main, args=(args(self.data, self.root),))
        thread.start()
        time.sleep(1.5)
        self.assertTrue(thread.is_alive())
        self.assertEqual(self.gates, [])
        self.assertTrue(all(r['state'] != 'running' and not r['attempts'] for r in self.ledger()['results']))
        self.assertTrue(status.summary(self.data)['paused'])
        (self.root/'PAUSE').unlink()
        thread.join(30)
        self.assertEqual(self.ledger()['status'], 'DONE')

    def test_window_admits_rows_that_fit(self):
        """Decision 170 (c): with UNTIL set, a row longer than the time left stays queued and shorter ones run."""
        history = self.root/'history.json'
        runner.write(history, dict(results=[dict(name='row-a', attempts=[dict(seconds=3500), dict(seconds=3700)]),
                                            dict(name='row-c', seconds=30)]))
        self.data.mkdir()
        (self.data/'UNTIL').write_text((runner.datetime.now(runner.timezone.utc)+runner.timedelta(seconds=600)).isoformat())
        thread = threading.Thread(target=runner.main, args=(args(self.data, self.root, '--history', str(history)),))
        thread.start()
        for _ in range(300):
            if [g[0] for g in self.gates] == ['rg1-row-b', 'rg1-cl5-canonical', 'rg1-row-c']:
                break
            time.sleep(0.05)
        time.sleep(0.5)
        self.assertEqual([g[0] for g in self.gates], ['rg1-row-b', 'rg1-cl5-canonical', 'rg1-row-c'])
        self.assertTrue(thread.is_alive())  # row-a (median 3600 s) does not fit in 600 s: waiting, not dropped
        self.assertEqual(next(r for r in self.ledger()['results'] if r['name'] == 'row-a')['state'], 'queued')
        (self.data/'UNTIL').unlink()
        thread.join(30)
        self.assertEqual(self.ledger()['status'], 'DONE')
        self.assertEqual(self.gates[-1][0], 'rg1-row-a')
        self.assertEqual(runner.durations([history]), {'row-a': [3500, 3700], 'row-c': [30]})

    def killed_runner(self, also_core):
        """A real runner process killed mid-row (TerminateProcess), optionally with its probe."""
        env = dict(os.environ, FAKE_SECONDS='4')
        proc = subprocess.Popen([sys.executable, str(HERE/'runner.py'), *args(self.data, self.root, '--memory-mb', '0')], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(300):
            if (self.data/'ledger.json').is_file() and any(r['state'] == 'running' for r in self.ledger()['results']):
                break
            time.sleep(0.1)
        running = next(r for r in self.ledger()['results'] if r['state'] == 'running')
        proc.kill(); proc.wait()
        core = running['running']['process']
        self.assertTrue(runner.alive(core))
        if also_core:
            os.kill(core[0], 9)
            while runner.alive(core):
                time.sleep(0.05)
        return running['name'], core

    def test_restart_waits_for_live_core(self):
        name, core = self.killed_runner(also_core=False)
        runner.main(['run', '--data', str(self.data)])
        rows = {r['name']: r for r in self.ledger()['results']}
        self.assertEqual(self.ledger()['status'], 'DONE')
        self.assertEqual(len(rows[name]['attempts']), 1)  # no second native process for the same row
        self.assertEqual(rows[name]['status'], 'PASS')
        self.assertEqual(rows[name]['attempts'][0]['process'], core)

    def test_restart_reruns_killed_row(self):
        name, _ = self.killed_runner(also_core=True)
        runner.main(['run', '--data', str(self.data)])
        row = next(r for r in self.ledger()['results'] if r['name'] == name)
        self.assertEqual([a['status'] for a in row['attempts']], [None, 'PASS'])
        self.assertTrue(row['attempts'][0]['reason'].startswith('Interrupted'))
        self.assertEqual(self.ledger()['counts'], {'PASS': 4, 'FAIL': 1, 'NOT RUN': 1})

    def test_second_runner_refused(self):
        self.data.mkdir()
        other = runner.process_identity(os.getppid())  # any live process stands in for a running runner
        runner.write(self.data/'runner.pid', other)
        with self.assertRaisesRegex(AssertionError, 'already alive'):
            runner.main(args(self.data, self.root))
        self.assertEqual(self.gates, [])


if __name__ == '__main__':
    unittest.main()
