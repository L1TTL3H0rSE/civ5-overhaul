import unittest
import contextlib
import ctypes
import io
import json
import os
import subprocess
import sys
import tempfile
import types
from unittest.mock import Mock, patch

from pathlib import Path
import run_vectors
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


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.here = self.root / 'client'
        self.spec = self.here / 'spec/contract-vectors/C2-TEST.json'
        self.spec.parent.mkdir(parents=True)
        self.spec.write_text(json.dumps(dict(family='test', vectors=[dict(id='C2-TEST.1', input={}, expected={'value': 1})])))
        self.runner = self.here / 'tools/run_vectors.py'
        self.runner.parent.mkdir()
        self.runner.write_text('# test runner identity\n')
        self.profile = self.root / 'profile.json'
        self.profile.write_text('{}')
        self.output = self.root / 'results'
        self.corpus = types.SimpleNamespace(check_unchanged=Mock())
        self.enterContext(patch.object(run_vectors, '__file__', str(self.runner)))
        self.enterContext(patch.dict(sys.modules, c3c_profile=types.SimpleNamespace(
            Corpus=lambda roots: self.corpus, destination=lambda p: p, snapshot=Mock())))
        self.stdout = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.stderr = self.enterContext(contextlib.redirect_stderr(io.StringIO()))
        self.argv = ['--client', sys.executable, '--profile', str(self.profile), '--family', 'C2-TEST',
                     '--output', str(self.output), '--quiet']

    def response(self, code=0):
        return subprocess.CompletedProcess([], code, json.dumps({'results': [
            {'id': 'C2-TEST.1', 'actual': {'value': 1}}]}), 'test stderr')

    def test_success_keeps_evidence_and_one_line_summary(self):
        with patch.object(run_vectors, 'run_family', return_value=self.response()) as launch:
            self.assertEqual(0, run_vectors.main(self.argv))
        self.assertEqual(1, len(self.stdout.getvalue().splitlines()))
        summary = json.loads(self.stdout.getvalue())
        self.assertEqual('CHECKS_PASSED', summary['status'])
        receipt = json.loads((self.output / 'run.json').read_text())
        self.assertEqual('NOT_ASSESSED', receipt['gameplay_acceptance'])
        self.assertEqual(4, len(receipt['inputs']))
        self.assertEqual(600, launch.call_args.args[2])
        self.assertEqual('test stderr', (self.output / 'C2-TEST.stderr.log').read_text())
        self.assertFalse((self.here / 'out/vectors').exists())
        self.corpus.check_unchanged.assert_called_once()

    def test_failed_process_cannot_pass_with_good_stdout(self):
        with patch.object(run_vectors, 'run_family', return_value=self.response(7)):
            self.assertEqual(1, run_vectors.main(self.argv))
        receipt = json.loads((self.output / 'run.json').read_text())
        self.assertEqual('FAIL', receipt['status'])
        self.assertEqual(7, receipt['runs'][0]['exit'])
        self.assertEqual(1, json.loads(self.stdout.getvalue())['FAIL'])

    def test_unknown_family_missing_client_and_empty_vectors_do_not_launch(self):
        with patch.object(run_vectors, 'run_family') as launch:
            with self.assertRaisesRegex(ValueError, 'no vector families'):
                run_vectors.main(self.argv + ['--family', 'C2-MISSING'])
            with self.assertRaises(FileNotFoundError):
                run_vectors.main(self.argv + ['--client', str(self.root / 'missing.exe')])
            self.spec.write_text('{"family":"test","vectors":[]}')
            with self.assertRaisesRegex(ValueError, 'empty or invalid'):
                run_vectors.main(self.argv)
            launch.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_existing_results_are_not_overwritten(self):
        self.output.mkdir()
        evidence = self.output / 'run.json'
        evidence.write_text('preserve')
        with patch.object(run_vectors, 'run_family') as launch:
            with self.assertRaisesRegex(ValueError, 'must be new'):
                run_vectors.main(self.argv)
            launch.assert_not_called()
        self.assertEqual('preserve', evidence.read_text())

    def test_input_change_and_corpus_error_fail_even_with_passing_vectors(self):
        def launch(*_):
            self.profile.write_text('{"changed":true}')
            return self.response()
        with patch.object(run_vectors, 'run_family', side_effect=launch):
            self.assertEqual(2, run_vectors.main(self.argv))
        self.assertIn('input changed', json.loads((self.output / 'run.json').read_text())['input_error'])
        self.corpus.check_unchanged.side_effect = ValueError('asset changed')
        with patch.object(run_vectors, 'run_family', return_value=self.response()):
            self.assertEqual(2, run_vectors.main(self.argv + ['--output', str(self.root / 'second')]))
        self.assertEqual('asset changed', json.loads((self.root / 'second/run.json').read_text())['input_error'])

    def test_partial_fixture_cannot_pass_as_full_suite(self):
        argv = self.argv.copy()
        i = argv.index('--family')
        del argv[i:i + 2]
        with patch.object(run_vectors, 'run_family', return_value=self.response()):
            self.assertEqual(1, run_vectors.main(argv))
        self.assertEqual('FAIL', json.loads(self.stdout.getvalue())['status'])

    def test_timeout_values_must_be_finite_positive(self):
        for value in ('0', '-1', 'nan', 'inf'):
            with self.subTest(value=value), self.assertRaises(SystemExit):
                arguments(['--timeout', value])

    def test_real_child_success_failure_and_start_error(self):
        success = run_vectors.run_family([sys.executable, '-c', 'print("ok")'], self.root, 5)
        self.assertEqual((0, 'ok'), (success.returncode, success.stdout.strip()))
        failed = run_vectors.run_family([sys.executable, '-c', 'import sys; sys.exit(7)'], self.root, 5)
        self.assertEqual(7, failed.returncode)
        missing = run_vectors.run_family([str(self.root / 'missing.exe')], self.root, 5)
        self.assertEqual(127, missing.returncode)

    @unittest.skipUnless(os.name == 'nt', 'Windows process lifetime check')
    def test_timeout_reaps_only_the_launched_child(self):
        other = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'],
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            result = run_vectors.run_family([sys.executable, '-c',
                'import os,time; print(os.getpid(), flush=True); time.sleep(30)'], self.root, 1)
            self.assertEqual(124, result.returncode)
            self.assertIn('TIMEOUT', result.stderr)
            pid = int(result.stdout.strip())
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.OpenProcess.restype = ctypes.c_void_p
            kernel.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            handle = kernel.OpenProcess(0x100000, False, pid)
            if handle:
                try:
                    self.assertEqual(0, kernel.WaitForSingleObject(handle, 0))
                finally:
                    kernel.CloseHandle(handle)
            self.assertIsNone(other.poll())
        finally:
            other.terminate()
            other.wait(timeout=5)


if __name__ == '__main__':
    unittest.main()
