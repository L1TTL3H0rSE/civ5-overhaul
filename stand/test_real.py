"""[REAL ENGINE] Every stand/scenarios/*.json, serially. Opt-in only:

    CIV5_REAL=1 CIV5_DLLS=<a.dll>;<b.dll> [CIV5_AUSTRIA_REFERENCE_DIR=stand/runs/p15-reference-bundle] python -m unittest stand.test_real -v

Host/db/text/game/client come from the test_session.RealSession environment (CIV5_SESSION_*); each scenario
runs with the CIV5_DLLS entry whose SHA256 it declares, and skips when there is none."""
import os
from pathlib import Path
import subprocess
import unittest
from unittest import mock

from stand.test_stand import HERE, pins, run, snapdiff
from stand import test_session

SCENARIOS = sorted(p for p in Path(HERE, 'scenarios').glob('*.json') if not p.name.endswith('.pins.json'))
# Stock VP 5.4.6 never initialises CvPlot::m_iFreeMoveAcross (host/REPORT.md, P2.2): fresh processes may differ in the
# raw map block from the first snapshot on. Only that hash may differ; the semantic pins and everything else must agree.
STOCK_MAP_DEFECT = {'tiny_map_move_turn', 'tiny_map_city_five_turns', 'tiny_map_policy_completion'}


def only_raw_map(problems):
    return all('state_hash.map' in p for p in problems)


@unittest.skipUnless(os.environ.get('CIV5_REAL') == '1', 'REAL ENGINE scenarios require CIV5_REAL=1')
class RealScenarios(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        test_session.RealSession.setUpClass()
        cls.inputs, cls.client = test_session.RealSession.inputs, test_session.RealSession.client
        cls.dlls = {run.sha256(p): p for p in os.environ.get('CIV5_DLLS', '').split(os.pathsep) if p}

    def dll(self, exp):
        digest = exp['environment']['dll_sha256']
        if digest not in self.dlls:
            self.skipTest(f'no CIV5_DLLS entry with SHA256 {digest}')
        return self.dlls[digest]

    def test_batch_and_sessions_match(self):
        if not os.path.isfile(self.client):
            self.skipTest(f'Rust client missing: {self.client}')
        for path in SCENARIOS:
            with self.subTest(scenario=path.stem):
                stock = path.stem in STOCK_MAP_DEFECT
                exp = run.read_experiment(path)
                args = ['--experiment', str(path), '--dll', self.dll(exp)]
                for key in ('host', 'db_source', 'text_source', 'game'):
                    args += ['--' + key.replace('_', '-'), self.inputs[key]]
                if exp['mode'] == 'new':                    # player views: strict Rust mode plus the fog audit on every snapshot
                    args += ['--observe-players', '0,1']
                env, conformance = {}, 'NOT_CHECKED'
                if path.stem == 'austria_skip_turn':
                    reference = os.environ.get('CIV5_AUSTRIA_REFERENCE_DIR')
                    if not reference:
                        self.skipTest('austria_skip_turn needs CIV5_AUSTRIA_REFERENCE_DIR')
                    args += ['--reference-dir', reference, '--reference-trace', os.path.join(reference, 'decision.log')]
                    env, conformance = {'CIV5_P15_TRACE': '1'}, 'PASS'
                with mock.patch.dict(os.environ, env):
                    batch_code, batch = run.main(args)
                    session_code, sessions = run.main(args + ['--session-client', self.client])
                self.assertEqual(len({r['pid'] for r in batch + sessions}), 6)
                pinned = 'PASS' if pins.read(path) is not None else 'NOT_CHECKED'
                for code, records in ((batch_code, batch), (session_code, sessions)):
                    repeat = records[0]['repeatability']
                    if stock and repeat['status'] == 'FAIL' and only_raw_map(repeat['problems']):
                        self.assertEqual(code, 1, records[0]['run_dir'])       # the known stock defect, reported not hidden
                    else:
                        self.assertEqual((code, repeat['status']), (0, 'PASS'), repeat['problems'][:3])
                    for r in records:
                        self.assertEqual([r[k]['status'] for k in ('execution', 'pins', 'conformance')],
                                         ['PASS', pinned, conformance], r['run_dir'])
                first, session = batch[0]['run_dir'], sessions[0]['run_dir']
                names = run.snapshot_names(exp['actions'])
                self.assertEqual(run.compare_snapshots([first, session], names, expected_only=True)[1], [])
                self.assertEqual(Path(first, 'commands.jsonl').read_bytes(), Path(session, 'commands.jsonl').read_bytes())

    def test_final_only_diagnostics_match_full(self):
        for path in SCENARIOS:
            exp = run.read_experiment(path)
            if exp['mode'] != 'new':
                continue
            with self.subTest(scenario=path.stem):
                host = test_session.RealSession()
                host.inputs = dict(self.inputs, dll=self.dll(exp))
                host.map = str((path.parent / exp['fixture']['path']).resolve())
                finals, directories = [], []
                for mode in ('full', 'final'):
                    directory, args = host.prepare(f'{path.stem}-{mode}')
                    actions = Path(directory, 'actions.txt')
                    actions.write_text(run.action_text(exp['actions']), encoding='ascii')
                    args += ['--actions', str(actions), '--diagnostics', mode,
                             '--intro-greeting', exp.get('intro_greeting', 'reject'), '--seed', str(exp['seed'])]
                    with open(Path(directory, 'host.log'), 'wb') as log:
                        code = subprocess.run([host.inputs['host'], *args], cwd=directory, stdout=log, stderr=log, timeout=300).returncode
                    self.assertEqual((code, snapdiff.load(Path(directory, 'result.json'))['status']), (0, 'pass'), directory)
                    finals.append(snapdiff.load(Path(directory, 'snap_final.json')))
                    directories.append(directory)
                self.assertEqual({p.name for p in Path(directory).glob('snap_*.json')}, {'snap_final.json'})
                if path.stem in STOCK_MAP_DEFECT:
                    for final in finals:
                        final['state_hash'].pop('map')
                self.assertIsNone(snapdiff.first_diff(*finals))
                self.assertEqual(run.compare_combat_journals(directories), [])


if __name__ == '__main__':
    unittest.main()
