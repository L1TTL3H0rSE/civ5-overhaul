"""Stand tests:  python -m unittest stand.test_stand -v   or   python stand/test_stand.py

RunnerOnFakeHost  - the runner's own logic against stand/fake_host.py; no VP code runs. Labelled [FAKE HOST].
RealEngine        - civ5host.exe + the VP DLL on the real inputs. Labelled [REAL ENGINE]; skipped with the reason
                    when the host or an input is missing. Env CIV5_FIXTURE_SAVE=<.Civ5Save> adds the truncated-save
                    test (the file is copied, never modified); CIV5_FIXTURE_MAP overrides the map script for 'new'."""
import json
import os
from pathlib import Path
import random
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run          # noqa: E402
import snapdiff     # noqa: E402
import pins         # noqa: E402

FAKE = os.path.join(HERE, 'fake_host.py')
ROOT = os.path.dirname(HERE)
SYNTHETIC_TRACE = '''P15 start turn=0 player=1 unit=7 x=2 y=3 moves=60 value=10 elapsed=0 rng=123 calls=0
P15 candidate player=1 unit=7 x=2 y=3 value=10 incumbent=10 accept=0
P15 choice player=1 unit=7 x=2 y=3 value=10
'''


def alive(pid):
    out = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH', '/FO', 'CSV'], capture_output=True, text=True).stdout
    return f'"{pid}"' in out


def make_db(path):
    with sqlite3.connect(path) as c:
        c.execute('create table t (v text)')
        c.execute("insert into t values ('row')")
    c.close()


class RunnerOnFakeHost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        print('\n=== RUNNER SELF-TESTS on the FAKE HOST: these check the stand, no VP code runs ===')

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='stand-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db, self.text, self.save = (os.path.join(self.tmp, n) for n in ('src.db', 'text.db', 'x.Civ5Save'))
        make_db(self.db)
        make_db(self.text)
        with open(self.save, 'wb') as f:
            f.write(b'fixture')

    def stand(self, behaviour, *argv):
        base = ['--host', FAKE, '--runs-dir', os.path.join(self.tmp, 'runs'), '--db-source', self.db,
                '--text-source', self.text, '--dll', self.save, '--timeout', '30']
        with mock.patch.dict(os.environ, FAKE_HOST=behaviour):
            return run.main(base + list(argv))

    def test_pass(self):
        """[FAKE HOST] pass -> PASS, manifest with hashes, consistent SQLite copies"""
        code, [r] = self.stand('pass', '--scenario', 'init')
        self.assertEqual((code, r['verdict']), (0, 'PASS'), r)
        self.assertTrue(r['fake_host'])
        m = snapdiff.load(os.path.join(r['run_dir'], 'manifest.json'))
        self.assertTrue(m['host']['fake'])
        self.assertEqual(m['inputs']['db']['source']['sha256'], run.sha256(self.db))
        with sqlite3.connect(os.path.join(r['run_dir'], 'gameplay.db')) as c:
            self.assertEqual(c.execute('select v from t').fetchall(), [('row',)])
        c.close()

    def test_file_info_accepts_paths_in_json_evidence(self):
        for path in (self.save, os.path.join(self.tmp, 'missing')):
            self.assertEqual(json.loads(json.dumps(run.file_info(Path(path)))), run.file_info(path))

    def test_fail(self):
        """[FAKE HOST] stage fail + exit 2 -> FAIL with the stage and error"""
        code, [r] = self.stand('fail', '--scenario', 'load', '--save', self.save)
        self.assertEqual((code, r['verdict']), (1, 'FAIL'), r)
        self.assertEqual(r['stages']['load'], 'fail')
        self.assertIn('fake failure', r['error'])

    def test_crash(self):
        """[FAKE HOST] result left running + exit 0xC0000005 -> CRASH, names the stage"""
        code, [r] = self.stand('crash', '--scenario', 'init')
        self.assertEqual((code, r['verdict'], r['exit_code']), (1, 'CRASH', 0xC0000005), r)
        self.assertIn('died in stage init', r['why'])

    def test_timeout_kills_only_its_tree(self):
        """[FAKE HOST] hang -> TIMEOUT; the host and its child are dead, an unrelated process survives"""
        bystander = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])
        self.addCleanup(bystander.wait)
        self.addCleanup(bystander.kill)
        code, [r] = self.stand('hang', '--scenario', 'init', '--timeout', '3')
        self.assertEqual((code, r['verdict']), (1, 'TIMEOUT'), r)
        self.assertIn('killed after timeout in stage init', r['why'])
        pids = snapdiff.load(os.path.join(r['run_dir'], 'fake_pids.json'))
        self.assertFalse(alive(pids['host']), 'fake host still running')
        self.assertFalse(alive(pids['child']), "fake host's child still running")
        self.assertTrue(alive(bystander.pid), 'the runner killed a process it did not start')

    def test_inconsistent(self):
        """[FAKE HOST] status pass with exit 2 -> INCONSISTENT"""
        code, [r] = self.stand('inconsistent', '--scenario', 'init')
        self.assertEqual((code, r['verdict']), (1, 'INCONSISTENT'), r)

    def test_missing_save_is_usage(self):
        """[FAKE HOST] a missing --save reaches the host unchanged; exit 3 -> USAGE"""
        code, [r] = self.stand('pass', '--scenario', 'load', '--save', os.path.join(self.tmp, 'nope.Civ5Save'))
        self.assertEqual((code, r['verdict']), (1, 'USAGE'), r)

    def test_repeat_compares_snapshots(self):
        """[FAKE HOST] --repeat: identical snapshots pass, a differing one fails with its first path"""
        code, rs = self.stand('pass', '--scenario', 'load', '--save', self.save, '--repeat', '2')
        self.assertEqual((code, [r['verdict'] for r in rs]), (0, ['PASS', 'PASS']))
        self.assertEqual(run.compare_snapshots([r['run_dir'] for r in rs]), (['snap_final.json', 'snap_initial.json'], []))
        code, rs = self.stand('random', '--scenario', 'load', '--save', self.save, '--repeat', '2')
        names, problems = run.compare_snapshots([r['run_dir'] for r in rs])
        self.assertEqual(code, 1)
        self.assertIn('players[0].units[0].x: ', problems[0])

    def test_refuses_db_with_sidecar(self):
        """[FAKE HOST] a database with a -journal/-wal next to it is refused before anything runs"""
        open(self.db + '-journal', 'w').close()
        with self.assertRaises(run.Refused):
            run.sqlite_copy(self.db, os.path.join(self.tmp, 'copy.db'))
        code, rs = self.stand('pass', '--scenario', 'init')
        self.assertEqual((code, rs), (2, []))

    def test_judge_rules(self):
        """[runner only] verdict rules on hand-made result.json"""
        def res(status, mode='load', injected=None, snapshots=('snap_initial.json', 'snap_final.json'), **stages):
            return {'mode': mode, 'status': status, 'stages': dict(dict.fromkeys(run.STAGES, 'skipped'), **stages),
                    'error': None if status != 'fail' else {'stage': 'x', 'message': 'y'}, 'injected': injected,
                    'snapshots': list(snapshots)}
        ok = dict(init='pass', load='pass', validate='pass', snapshot='pass', teardown='pass')
        cases = [
            ('PASS', res('pass', **ok), 0, False, {}),
            ('PASS', res('pass', snapshots=('snap_final.json',), **ok), 0, False, {'diagnostics': 'final'}),
            ('INCONSISTENT', res('pass', snapshots=('snap_final.json',), **ok), 0, False, {}),
            ('INCONSISTENT', res('pass', **dict(ok, snapshot='skipped')), 0, False, {}),            # missing required stage
            ('INCONSISTENT', res('pass', **dict(ok, load='fail')), 0, False, {}),                   # stage fail, status pass
            ('INCONSISTENT', res('pass', snapshots=(), **ok), 0, False, {}),                        # snapshot stage wrote nothing
            ('INCONSISTENT', res('pass', **ok), 2, False, {}),                                      # status pass, exit 2
            ('INCONSISTENT', res('fail', **ok), 2, False, {}),                                      # status fail, no stage failed
            ('INCONSISTENT', res('fail', **ok), 0, False, {}),                                      # exit 0, status fail
            ('INCONSISTENT', None, 0, False, {}),                                                   # exit 0, no result.json
            ('INCONSISTENT', res('running', init='running'), 2, False, {}),                         # exited normally mid-stage
            ('INCONSISTENT', res('pass', mode='new', **ok), 0, False, {}),                          # wrong mode
            ('INCONSISTENT', res('pass', **ok), 0, False, {'inject': 'assert'}),                    # fault injected, passed
            ('INCONSISTENT', res('pass', injected='hang', **ok), 0, False, {}),                     # injected not asked for
            ('INCONSISTENT', res('pass', **dict(ok, turn='pass')), 0, False, {}),                   # unexpected extra stage
            ('PASS', res('pass', snapshots=('snap_initial.json', 'snap_after_command.json', 'snap_final.json'), **dict(ok, command='pass', turn='pass')), 0, False, {'turns': 1}),
            ('INCONSISTENT', res('pass', **dict(ok, command='pass', turn='pass')), 0, False, {'turns': 1}),   # command passed, its snapshot not listed
            ('INCONSISTENT', res('pass', **ok), 0, False, {'turns': 1}),                            # turns asked, not played
            ('FAIL', res('fail', **dict(ok, load='fail')), 2, False, {}),
            ('FAIL', res('fail', **dict(ok, init='fail')), 4, False, {}),                           # DLL not loadable
            ('CRASH', res('fail', init='fail'), 0xC000001D, False, {}),                             # DLL assert trap
            ('CRASH', None, 0xC0000005, False, {}),
            ('TIMEOUT', res('running', init='running'), 1, True, {}),
            ('USAGE', None, 3, False, {}),
            ('INCONSISTENT', res('running'), 3, False, {}),
        ]
        for i, (want, result, code, timed_out, kw) in enumerate(cases):
            got = run.judge(result, code, timed_out, 'load', **kw)
            self.assertEqual(got[0], want, f'case {i}: {got}')

    def experiment(self, required=False):
        exp = {'version': 1, 'name': 'fake_fixed', 'mode': 'load', 'repeat': 3, 'seed': 12345,
               'fixture': {'kind': 'save', 'path': self.save, 'sha256': run.sha256(self.save)},
               'environment': {'dll_sha256': run.sha256(self.save), 'db_sha256': run.sha256(self.db)},
               'actions': [
                   {'seq': 1, 'turn': 0, 'phase': 'human_active', 'player': 0, 'unit': 1001, 'type': 'move', 'params': {'x': 6, 'y': 4}},
                   {'seq': 2, 'turn': 0, 'phase': 'human_active', 'player': 0, 'unit': -1, 'type': 'checkpoint', 'params': {'name': 'after_human'}},
                   {'seq': 3, 'turn': 0, 'phase': 'human_active', 'player': 0, 'unit': -1, 'type': 'end_turn', 'params': {}}],
               'conformance': {'required': required, 'checkpoints': ['final'], 'required_fields': ['version', 'turn', 'players', 'diagnostics.rng.sync.seed']}}
        path = os.path.join(self.tmp, 'experiment.json')
        with open(path, 'w') as f:
            json.dump(exp, f)
        return path, exp

    def test_fixed_actions_and_four_assessments(self):
        """[FAKE HOST] fixed journal/checkpoints, 3 repeats, separate execution/reference claims."""
        path, exp = self.experiment()
        code, rs = self.stand('pass', '--experiment', path)
        self.assertEqual((code, len(rs)), (0, 3))
        self.assertEqual(run.action_text(exp['actions']).splitlines()[0], '1 0 human_active 0 1001 move 6 4 -')
        for r in rs:
            self.assertEqual(r['execution']['status'], 'PASS')
            self.assertEqual(r['repeatability']['status'], 'PASS')
            self.assertEqual(r['conformance']['status'], 'NOT_CHECKED')
            self.assertEqual(r['coverage']['status'], 'REPORTED')
            self.assertEqual(run.check_experiment_run(r['run_dir'], exp), [])
            m = snapdiff.load(os.path.join(r['run_dir'], 'manifest.json'))
            self.assertIn('--actions', m['command_line'])
            self.assertEqual(m['inputs']['save']['source']['sha256'], exp['fixture']['sha256'])

    def test_experiment_validation_before_execution(self):
        """[FAKE HOST] unknown fields/phase/type and input mismatches cannot become another command."""
        path, original = self.experiment()
        self.assertEqual(self.stand('pass', '--experiment', path, '--diagnostics', 'final'), (2, []))
        edits = [lambda e: e.update(unknown=1),
                 lambda e: e['actions'][0].update(phase='ai'),
                 lambda e: e['actions'][0].update(type='auto_move'),
                 lambda e: e['actions'][0]['params'].update(extra=1),
                 lambda e: e['actions'][0].update(unit=-1),
                 lambda e: e['fixture'].update(sha256='0' * 64),
                 lambda e: e['actions'][1].update(turn=1),
                 lambda e: e['conformance'].update(required_fields=['players..id']),
                 lambda e: e['actions'][1]['params'].update(name='loaded'),
                 lambda e: e['actions'][1]['params'].update(name='post_load'),
                 lambda e: e['actions'][1]['params'].update(name='after_command'),
                 lambda e: e['actions'][1]['params'].update(name='x' * 49)]
        for edit in edits:
            exp = json.loads(json.dumps(original))
            edit(exp)
            with open(path, 'w') as f:
                json.dump(exp, f)
            code, rs = self.stand('pass', '--experiment', path)
            self.assertEqual((code, rs), (2, []), exp)

    def test_experiment_host_rejection_and_journal(self):
        """[FAKE HOST] unknown unit/inapplicable action/altered journal are failures, never substitutions."""
        path, exp = self.experiment()
        for behaviour, verdict in [('inapplicable', 'FAIL'), ('bad_journal', 'INCONSISTENT')]:
            code, rs = self.stand(behaviour, '--experiment', path)
            self.assertEqual((code, [r['verdict'] for r in rs]), (1, [verdict] * 3))
        exp['actions'][0]['unit'] = 99999
        with open(path, 'w') as f:
            json.dump(exp, f)
        code, rs = self.stand('pass', '--experiment', path)
        self.assertEqual((code, [r['verdict'] for r in rs]), (1, ['FAIL'] * 3))
        self.assertIn('unknown unit', rs[0]['error'])

    def test_pins_regression(self):
        """[FAKE HOST] no pins -> NOT_CHECKED; a pinned reviewed run -> PASS; a changed value -> FAIL, exit 1."""
        path, exp = self.experiment()
        code, rs = self.stand('pass', '--experiment', path)
        self.assertEqual((code, rs[0]['pins']['status']), (0, 'NOT_CHECKED'))
        self.assertEqual(pins.main(['--experiment', path, '--run-dir', rs[0]['run_dir'], '--reviewed-by', 'test']), 0)
        pinned = pins.read(path)
        self.assertEqual((pinned['provenance']['kind'], set(pinned['checkpoints'])), ('host-regression-pin', {'initial', 'after_human', 'final'}))
        code, rs = self.stand('pass', '--experiment', path)
        self.assertEqual((code, rs[0]['pins']['status'], rs[0]['pins']['problems']), (0, 'PASS', []))
        self.assertEqual(pins.main(['--experiment', path, '--check', rs[0]['run_dir']]), 0)
        code, rs = self.stand('random', '--experiment', path)          # every snapshot differs from the pinned run
        self.assertEqual((code, rs[0]['execution']['status'], rs[0]['pins']['status']), (1, 'PASS', 'FAIL'))
        self.assertIn('snap_initial.json: players[0].units[0].x: ', rs[0]['pins']['problems'][0])
        self.assertEqual(pins.main(['--experiment', path, '--check', rs[0]['run_dir']]), 1)

    def test_required_conformance(self):
        """[FAKE HOST] execution PASS cannot hide absent reference, required field, or difference."""
        path, exp = self.experiment(required=True)
        code, rs = self.stand('pass', '--experiment', path)
        self.assertEqual(code, 1)
        self.assertEqual((rs[0]['execution']['status'], rs[0]['conformance']['status']), ('PASS', 'FAIL'))
        reference = os.path.join(self.tmp, 'refs')
        os.mkdir(reference)
        ref = {'version': 2, 'turn': 1, 'players': [{'id': 0, 'units': [{'id': 1001, 'x': 6, 'y': 4}]}],
               'diagnostics': {'rng': {'sync': {'seed': '12345'}}}}
        with open(os.path.join(reference, 'snap_final.json'), 'w') as f:
            json.dump(ref, f)
        for kind in (None, 'host-regression-pin'):            # a host run (or no provenance) is never an original
            if kind:
                with open(os.path.join(reference, 'provenance.json'), 'w') as f:
                    json.dump({'kind': kind}, f)
            self.assertEqual(self.stand('pass', '--experiment', path, '--reference-dir', reference)[0], 2, kind)
        with open(os.path.join(reference, 'provenance.json'), 'w') as f:
            json.dump({'kind': 'independent-original-client'}, f)
        for mode in ('equal', 'different', 'missing_reference_field', 'missing_actual_field'):
            data = json.loads(json.dumps(ref))
            if mode == 'different':
                data['turn'] = 2
            if mode == 'missing_reference_field':
                del data['diagnostics']['rng']['sync']['seed']
            with open(os.path.join(reference, 'snap_final.json'), 'w') as f:
                json.dump(data, f)
            code, rs = self.stand('missing_field' if mode == 'missing_actual_field' else 'pass', '--experiment', path, '--reference-dir', reference)
            self.assertEqual(code, 0 if mode == 'equal' else 1, mode)
            self.assertEqual(rs[0]['execution']['status'], 'PASS')
            self.assertEqual(rs[0]['conformance']['status'], 'PASS' if mode == 'equal' else 'FAIL')
            difference = snapdiff.load(os.path.join(rs[0]['run_dir'], 'first_diff.json'))
            if mode == 'equal':
                self.assertIsNone(difference)
            else:
                self.assertEqual(difference['area'], 'snapshot_conformance')
                self.assertTrue({'checkpoint', 'path', 'left', 'right'} <= difference.keys())
                if mode == 'different':
                    self.assertEqual((difference['path'], difference['left'], difference['right']), ('turn', 1, 2))

    def traced_stand(self, reference, logs, *argv):
        """Attach synthetic evidence to fake runs; never run or patch the game."""
        run_once = run.run_once

        def with_trace(a, n, *args):
            result = run_once(a, n, *args)
            with open(os.path.join(result['run_dir'], 'host.log'), 'a', encoding='utf-8') as f:
                f.write(logs[n - 1])
            return result

        with mock.patch.object(run, 'run_once', side_effect=with_trace):
            return self.stand('pass', '--scenario', 'load', '--save', self.save, '--repeat', str(len(logs)), '--reference-trace', reference, *argv)

    def test_reference_trace_manifest_and_difference(self):
        """[FAKE HOST] trace hashes/PDBs are recorded; changed trace fails despite equal snapshots."""
        reference = os.path.join(self.tmp, 'original.log')
        with open(reference, 'w') as f:
            f.write(SYNTHETIC_TRACE)
        host = os.path.join(self.tmp, 'fake_host.py')
        shutil.copy2(FAKE, host)
        pdbs = [os.path.splitext(path)[0] + '.pdb' for path in (host, self.save)]
        for path in pdbs:
            with open(path, 'wb') as f:
                f.write(b'synthetic symbols')
        code, rs = self.traced_stand(reference, [SYNTHETIC_TRACE] * 2, '--host', host)
        self.assertEqual(code, 0)
        self.assertEqual(rs[0]['trace_repeatability']['status'], 'PASS')
        manifest = snapdiff.load(os.path.join(rs[0]['run_dir'], 'manifest.json'))
        for side in ('source', 'copy'):
            self.assertEqual(manifest['references']['trace'][side]['sha256'], run.sha256(reference))
        for label, path in zip(('host', 'dll'), pdbs):
            self.assertEqual(manifest['symbols'][label]['sha256'], run.sha256(path))
        self.assertIsNone(snapdiff.load(os.path.join(rs[0]['run_dir'], 'first_diff.json')))
        changed = SYNTHETIC_TRACE.replace('value=10 incumbent', 'value=11 incumbent')
        code, rs = self.traced_stand(reference, [SYNTHETIC_TRACE, changed])
        self.assertEqual(code, 1)
        self.assertEqual([rs[0][name]['status'] for name in ('execution', 'repeatability', 'trace_repeatability', 'conformance')], ['PASS', 'PASS', 'FAIL', 'FAIL'])
        difference = snapdiff.load(os.path.join(rs[1]['run_dir'], 'first_diff.json'))
        self.assertEqual((difference['area'], difference['path'], difference['left'], difference['right']), ('trace_conformance', 'decisions[0].candidates[0].value', 11, 10))

    def test_reference_trace_missing_or_invalid(self):
        """[FAKE HOST] absent reference and absent/malformed host trace cannot pass conformance."""
        reference = os.path.join(self.tmp, 'original.log')
        for mode in ('missing_reference', 'missing_host', 'invalid_host'):
            if mode != 'missing_reference':
                with open(reference, 'w') as f:
                    f.write(SYNTHETIC_TRACE)
            log = {'missing_reference': SYNTHETIC_TRACE, 'missing_host': '', 'invalid_host': 'P15 start turn=nope\n'}[mode]
            code, rs = self.traced_stand(reference, [log] * 2)
            self.assertEqual(code, 1, mode)
            self.assertEqual(rs[0]['execution']['status'], 'PASS')
            self.assertEqual(rs[0]['repeatability']['status'], 'PASS')
            self.assertEqual(rs[0]['conformance']['status'], 'FAIL')
            self.assertEqual(rs[0]['trace_repeatability']['status'], 'PASS' if mode == 'missing_reference' else 'FAIL')
            difference = snapdiff.load(os.path.join(rs[0]['run_dir'], 'first_diff.json'))
            self.assertEqual(difference['area'], 'trace_conformance')
            self.assertIn('reason', difference)

    def test_snapdiff_first_difference(self):
        """[runner only] snapdiff reports the first differing path with both values"""
        a = {'turn': 1, 'players': [{'id': 0, 'units': [{'x': 5, 'y': 4}]}, {'id': 1, 'units': [{'x': 5}]}]}
        b = json.loads(json.dumps(a))
        self.assertIsNone(snapdiff.first_diff(a, b))
        b['players'][1]['units'][0]['x'] = 6
        b['turn'] = 1.0                                 # sorted keys: 'players' is reported before 'turn'
        self.assertEqual(snapdiff.describe(snapdiff.first_diff(a, b)), 'players[1].units[0].x: 5 != 6')
        self.assertEqual(snapdiff.first_diff({'a': [1]}, {'a': [1, 2]}), ('a[1]', snapdiff.MISSING, 2))
        self.assertEqual(snapdiff.first_diff({'a': 1}, {'b': 1})[0], 'a')
        self.assertEqual(snapdiff.first_diff({'t': 1}, {'t': True})[0], 't')
        files = []
        for i, d in enumerate((a, a, b)):
            files.append(os.path.join(self.tmp, f'snap{i}.json'))
            with open(files[-1], 'w') as f:
                json.dump(d, f)
        self.assertEqual(snapdiff.main(files[:2]), 0)
        self.assertEqual(snapdiff.main(files), 1)


GAME = r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V"
REAL = {k: run.DEFAULTS[k] for k in ('host', 'db_source', 'text_source', 'dll')}
MISSING = [f'{k} {p}' for k, p in REAL.items() if not os.path.isfile(p)]


@unittest.skipIf(MISSING, 'real host or inputs missing: ' + '; '.join(MISSING))
class RealEngine(unittest.TestCase):
    """Runs land in stand/runs/ like any other run, so their artifacts can be inspected."""

    @classmethod
    def setUpClass(cls):
        print('\n=== REAL ENGINE: civ5host.exe + the VP DLL on the real inputs ===')
        cls.tmp = tempfile.mkdtemp(prefix='stand-fixtures-')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def stand(self, *argv):
        return run.main(['--timeout', '60'] + list(argv))

    def fixture(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, 'wb') as f:
            f.write(data)
        return path

    def assertVerdict(self, r, verdict, injected=None):
        self.assertEqual((r['verdict'], r['injected']), (verdict, injected), r)
        self.assertFalse(r['fake_host'])

    def test_init_passes(self):
        """[REAL ENGINE] init: the DLL loads and caches the modded database"""
        code, [r] = self.stand('--scenario', 'init')
        self.assertEqual(code, 0)
        self.assertVerdict(r, 'PASS')

    def test_inject_assert(self):
        """[REAL ENGINE] --inject assert -> FAIL, reported as an injected fault"""
        code, [r] = self.stand('--scenario', 'init', '--inject', 'assert')
        self.assertVerdict(r, 'FAIL', 'assert')
        self.assertIn('injected assert', r['error'])

    def test_inject_dllassert(self):
        """[REAL ENGINE] --inject dllassert: a real ASSERT inside the DLL goes through the redirected dialog -> recorded, DLL traps"""
        code, [r] = self.stand('--scenario', 'init', '--inject', 'dllassert')
        self.assertVerdict(r, 'CRASH', 'dllassert')
        self.assertEqual(r['exit_code'], 0xC000001D, r)
        self.assertTrue((r['error'] or '').startswith('init: assert:'), r)

    def test_inject_unsupported(self):
        """[REAL ENGINE] --inject unsupported -> FAIL, reported as an injected fault"""
        code, [r] = self.stand('--scenario', 'init', '--inject', 'unsupported')
        self.assertVerdict(r, 'FAIL', 'unsupported')
        self.assertIn('unsupported engine call', r['error'])

    def test_inject_hang(self):
        """[REAL ENGINE] --inject hang -> TIMEOUT, host killed"""
        code, [r] = run.main(['--scenario', 'init', '--inject', 'hang', '--timeout', '20'])
        self.assertVerdict(r, 'TIMEOUT', 'hang')
        self.assertEqual(r['stages'].get('init'), 'running')
        self.assertFalse(alive(r['pid']), 'host still running after the timeout')

    def test_inject_crash(self):
        """[REAL ENGINE] --inject crash -> CRASH, reported as an injected fault"""
        code, [r] = self.stand('--scenario', 'init', '--inject', 'crash')
        self.assertVerdict(r, 'CRASH', 'crash')

    def test_load_missing_save(self):
        """[REAL ENGINE] load with a save that does not exist -> USAGE (exit 3, no stage ran)"""
        code, [r] = self.stand('--scenario', 'load', '--save', os.path.join(self.tmp, 'nope.Civ5Save'))
        self.assertVerdict(r, 'USAGE')

    def test_load_empty_save(self):
        """[REAL ENGINE] load of an empty file -> FAIL in stage load"""
        code, [r] = self.stand('--scenario', 'load', '--save', self.fixture('empty.Civ5Save', b''))
        self.assertVerdict(r, 'FAIL')
        self.assertEqual(r['stages'].get('load'), 'fail', r)

    def test_load_random_1k(self):
        """[REAL ENGINE] load of 1 KB of random bytes -> FAIL in stage load"""
        code, [r] = self.stand('--scenario', 'load', '--save', self.fixture('random.Civ5Save', random.Random(1).randbytes(1024)))
        self.assertVerdict(r, 'FAIL')
        self.assertEqual(r['stages'].get('load'), 'fail', r)

    @unittest.skipUnless(os.environ.get('CIV5_FIXTURE_SAVE'), 'set CIV5_FIXTURE_SAVE=<a .Civ5Save> to run')
    def test_load_truncated_fixture(self):
        """[REAL ENGINE] load of the first half of a real save -> FAIL in stage load"""
        with open(os.environ['CIV5_FIXTURE_SAVE'], 'rb') as f:
            data = f.read()
        code, [r] = self.stand('--scenario', 'load', '--save', self.fixture('truncated.Civ5Save', data[:len(data) // 2]))
        self.assertVerdict(r, 'FAIL')
        self.assertEqual(r['stages'].get('load'), 'fail', r)

    MAP = os.environ.get('CIV5_FIXTURE_MAP') or os.path.join(ROOT, 'host', 'fixtures', 'tiny_map.lua')

    def test_fixed_actions_reject_invalid(self):
        """[REAL ENGINE] exact actions reject wrong turn, missing unit, illegal move and premature End Turn."""
        cases = [
            ('wrong_turn', '1 99 human_active 0 1001 skip -1 -1 -', 'wrong turn or active player'),
            ('missing_unit', '1 0 human_active 0 99999 skip -1 -1 -', 'unit missing or command not applicable'),
            ('illegal_move', '1 0 human_active 0 1002 move 99999 99999 -', 'move destination not applicable'),
            ('early_end_turn', '1 0 human_active 0 -1 end_turn -1 -1 -', 'end_turn is not applicable'),
        ]
        for name, action, expected in cases:
            with self.subTest(name=name):
                directory = run.make_run_dir(run.DEFAULTS['runs_dir'], 'test-fixed-' + name)
                db, text, actions = (os.path.join(directory, name) for name in ('gameplay.db', 'localization.db', 'actions.txt'))
                run.sqlite_copy(REAL['db_source'], db)
                run.sqlite_copy(REAL['text_source'], text)
                with open(actions, 'w', encoding='ascii') as f:
                    f.write(action + '\n')
                command = [REAL['host'], '--mode', 'new', '--out', directory, '--dll', REAL['dll'], '--db', db,
                           '--text', text, '--game', GAME, '--map', self.MAP, '--actions', actions, '--command', 'none']
                with open(os.path.join(directory, 'host.log'), 'wb') as log:
                    process = subprocess.run(command, cwd=directory, stdout=log, stderr=subprocess.STDOUT,
                                             stdin=subprocess.DEVNULL, timeout=60)
                result = snapdiff.load(os.path.join(directory, 'result.json'))
                self.assertEqual(process.returncode, 2, result)
                self.assertEqual(run.judge(result, process.returncode, False, 'new')[0], 'FAIL', result)
                self.assertIn(expected, result['error']['message'])

    def test_new_repeat_snapshots_agree(self):
        """[REAL ENGINE] new game, move, 1 turn, twice -> PASS and identical snapshots; the AI founded a city"""
        code, rs = self.stand('--scenario', 'new', '--map', self.MAP, '--turns', '1', '--repeat', '2')
        self.assertEqual(([r['verdict'] for r in rs], code), (['PASS', 'PASS'], 0), rs)
        with open(os.path.join(rs[0]['run_dir'], 'snap_final.json')) as f:
            final = json.load(f)
        self.assertEqual(final['turn'], 1)
        self.assertTrue(any(p['cities'] for p in final['players']), 'no city after the first AI turn')

    def test_new_turn_stuck(self):
        """[REAL ENGINE] --inject stuckturn: nobody ends the turn -> the turn stage FAILs at its bound, not a hang"""
        code, [r] = self.stand('--scenario', 'new', '--map', self.MAP, '--turns', '1', '--inject', 'stuckturn')
        self.assertVerdict(r, 'FAIL', 'stuckturn')
        self.assertEqual(r['stages'].get('turn'), 'fail', r)
        self.assertIn('turn did not complete', r['error'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
