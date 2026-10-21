"""T1: checks for the owner's launch path (play.py and the PLAY hooks in c5h_prepare, sv_gate, c7d_fonts).

python -m unittest client.tools.test_play
No network, no native core, no build: those subsystems are replaced by recording fakes. Scratch data goes to
E:\\civ5-t1-20261021 (decision 99) and is removed after each test.
"""
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import types
import unittest
from unittest import mock

TOOLS = Path(__file__).resolve().parent
SCRATCH = Path('E:/civ5-t1-20261021')
sys.path.insert(0, str(TOOLS))
import play  # noqa: E402

REAL_RUN = subprocess.run


def mklink(link, target):
    target.mkdir(parents=True, exist_ok=True)
    link.parent.mkdir(parents=True, exist_ok=True)
    REAL_RUN(['cmd', '/c', 'mklink', '/J', str(link), str(target)], check=True, capture_output=True)


def clean_env():
    return {k: v for k, v in os.environ.items() if not k.startswith('CIV5_')}


class Scratch(unittest.TestCase):
    def setUp(self):
        self.tmp = SCRATCH / self.id().rsplit('.', 1)[-1]
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.tmp.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def bundle(self, tag, files=None):
        path = self.tmp / 'bundles' / tag
        path.mkdir(parents=True)
        files = files or {'core.dll': b'core ' + tag.encode()}
        for name, data in files.items():
            (path / name).write_bytes(data)
        (path / 'SHA256SUMS').write_text(''.join(hashlib.sha256(d).hexdigest() + '  ' + n + '\n' for n, d in files.items()))
        return path


class Bundle(Scratch):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(play, 'BUNDLES', self.tmp / 'bundles')
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_highest_by_number_not_string(self):
        for tag in ('cl9', 'cl10', 'cl27'):
            self.bundle(tag)
        (self.tmp / 'bundles/cl99').mkdir()  # no SHA256SUMS: not a bundle
        self.bundle('cl100x')
        self.assertEqual(play.latest_bundle(), 'cl27')

    def test_empty_bundles_refuses(self):
        (self.tmp / 'bundles').mkdir()
        with self.assertRaisesRegex(AssertionError, 'no clNN bundle'):
            play.latest_bundle()

    def test_verify_counts_files_including_spaces(self):
        self.assertEqual(play.verify(self.bundle('cl5', {'a.dll': b'a', 'b c.txt': b'b'})), 2)

    def test_broken_sums_refuse_with_reason(self):
        bundle = self.bundle('cl5')
        (bundle / 'core.dll').write_bytes(b'changed')
        with self.assertRaisesRegex(AssertionError, 'differs from SHA256SUMS'):
            play.verify(bundle)
        for text in ('', 'deadbeef\n'):
            (bundle / 'SHA256SUMS').write_text(text)
            with self.assertRaisesRegex(AssertionError, 'empty or malformed'):
                play.verify(bundle)
        (bundle / 'SHA256SUMS').write_text('00  missing.dll\n')
        with self.assertRaises(FileNotFoundError):
            play.verify(bundle)


class Junction(Scratch):
    def setUp(self):
        super().setUp()
        (self.tmp / 'repo/client').mkdir(parents=True)
        patcher = mock.patch.object(play, 'REPO', self.tmp / 'repo')
        patcher.start()
        self.addCleanup(patcher.stop)
        self.link = self.tmp / 'repo/client/out'

    def test_creates(self):
        play.junction(self.tmp / 'data/cl2/out')
        self.assertTrue(self.link.is_junction())
        self.assertEqual(self.link.resolve(), (self.tmp / 'data/cl2/out').resolve())

    def test_real_directory_stops(self):
        self.link.mkdir()
        (self.link / 'keep.txt').write_text('x')
        with self.assertRaisesRegex(AssertionError, 'real directory'):
            play.junction(self.tmp / 'data/cl2/out')
        self.assertTrue((self.link / 'keep.txt').exists())

    def test_elsewhere_redirects_and_keeps_old_data(self):
        old = self.tmp / 'data/cl1/out'
        mklink(self.link, old)
        (old / 'keep.txt').write_text('x')
        play.junction(self.tmp / 'data/cl2/out')
        self.assertEqual(self.link.resolve(), (self.tmp / 'data/cl2/out').resolve())
        self.assertTrue((old / 'keep.txt').exists())
        play.junction(self.tmp / 'data/cl2/out')  # already right: no change
        self.assertTrue(self.link.is_junction())


class Main(Scratch):
    """play.main() with the native core, build, gates and storage replaced by recording fakes."""

    def setUp(self):
        super().setUp()
        self.bundle('cl3')
        self.bundle('cl12')
        (self.tmp / 'repo/client').mkdir(parents=True)
        self.saves = self.tmp / 'saves'
        self.data = self.tmp / 'data'
        self.root = (self.data / 'cl12').resolve()
        self.out = self.root / 'out'
        self.calls = []
        self.ui = {'status': 'PASS'}  # what the fake client writes to m4-ui.json; None = nothing
        self.client_exit = 2
        patcher = mock.patch.multiple(play, BUNDLES=self.tmp / 'bundles', REPO=self.tmp / 'repo', SAVES=self.saves)
        patcher.start()
        self.addCleanup(patcher.stop)
        memory_gate = types.SimpleNamespace(disk_wait=lambda *a: self.calls.append(('disk_wait',) + a[:1]),
                                            wait=lambda *a: self.calls.append(('memory_wait',) + a[:1]))
        fakes = {'asset_inventory': types.SimpleNamespace(GAME='GAME', MODS='MODS'),
                 'host': types.SimpleNamespace(memory_gate=memory_gate), 'host.memory_gate': memory_gate,
                 'sv_gate': types.SimpleNamespace(disk_gate=lambda c: self.calls.append(('disk_gate', c))),
                 'sv_storage': types.SimpleNamespace(copy_file=lambda s, t: None, prepare_run=self.prepare_run,
                                                     write=lambda p, v: p.write_text(json.dumps(v)))}
        for patcher in (mock.patch.dict(sys.modules, fakes), mock.patch.dict(os.environ, clean_env(), clear=True),
                        mock.patch.object(sys, 'path', list(sys.path)), mock.patch('subprocess.run', self.fake_run),
                        mock.patch('sys.stdout', io.StringIO())):
            patcher.start()
            self.addCleanup(patcher.stop)

    def prepare_run(self, name, profile_name):
        root = Path(os.environ['CIV5_PLAY_ROOT'])
        run = root / 'runs/core/runs' / name
        mklink(root / 'out/core/runs' / name, run)
        (run / 'client/out').mkdir(parents=True)
        return run, run / 'client/out', {'core': {'save': {'path': 'SAVE'}}}

    def fake_run(self, argv, **kwargs):
        if argv[0] == 'cmd':
            return REAL_RUN(argv, **kwargs)
        exe = Path(argv[0]).name if argv[0] != sys.executable else Path(argv[2]).name
        self.calls.append((exe, argv, os.environ.get('CIV5_CLIENT_MEMORY_CAP_MB')))
        if exe == 'client.exe' and self.ui is not None:
            (Path(argv[0]).parent / 'm4-ui.json').write_text(json.dumps(self.ui))
        return subprocess.CompletedProcess(argv, self.client_exit if exe == 'client.exe' else 0)

    def main(self, *args):
        with mock.patch.object(sys, 'argv', ['play.py', '--data', str(self.data), *args]):
            return play.main()

    def clients(self):
        return [c[1] for c in self.calls if c[0] == 'client.exe']

    def test_first_launch_order(self):
        self.assertEqual(self.main(), 0)
        names = [c[0] for c in self.calls]
        self.assertEqual(names, ['c5h_prepare.py', 'build.py',
                                 'disk_gate', 'disk_wait', 'memory_wait', 'client.exe',  # seed on the empty save root
                                 'disk_gate', 'disk_wait', 'memory_wait', 'client.exe'])  # game
        self.assertEqual(self.calls[2], ('disk_gate', 'core'))
        self.assertIn('--lua-dir', self.calls[1][1])
        seed, game = self.clients()
        self.assertEqual(seed[-4:], ['--sv', '--sv-loaded', '--m4', 'save'])
        self.assertEqual(game[-4:], ['--sv', '--sv-loaded', '--m4', 'fresh'])
        self.assertTrue(str(game[game.index('--profile') + 1]).endswith('sv-profile.json'))
        self.assertEqual(os.environ['CIV5_PLAY_ROOT'], str(self.root))
        self.assertEqual(os.environ['CIV5_C5H_BUNDLE'], 'cl12')  # highest by number
        self.assertEqual(os.environ['CIV5_PRIVATE_SAVES'], str(self.saves))

    def test_prepared_root_skips_prepare_build_and_seed(self):
        self.out.mkdir(parents=True)
        (self.out / 'c5h-preparation-cl12.json').write_text('{}')
        (self.out / 'client.exe').write_bytes(b'')
        (self.saves / 'manual').mkdir(parents=True)
        (self.saves / 'manual/old.c5rt').write_bytes(b'')
        self.assertEqual(self.main(), 0)
        self.assertEqual([c[0] for c in self.calls], ['disk_gate', 'disk_wait', 'memory_wait', 'client.exe'])
        self.assertEqual(self.clients()[0][-1], 'fresh')

    def test_autosaves_only_still_seed(self):
        for name in ('auto', 'quick'):
            (self.saves / name).mkdir(parents=True)
            (self.saves / name / 'a.c5rt').write_bytes(b'')
        self.main()
        self.assertEqual([c[-1] for c in self.clients()], ['save', 'fresh'])

    def test_memory_cap_reaches_client_env(self):
        self.main('--memory-cap-mb', '4096')
        self.assertEqual({c[2] for c in self.calls if c[0] == 'client.exe'}, {'4096'})

    def test_measure_flags(self):
        self.assertEqual(self.main('--mode', 'measure'), 2)  # measure returns the client exit
        (command,) = self.clients()
        for flag in ('--m2', '--m2-resume', '--m3', '--sv-camera'):
            self.assertIn(flag, command)
        self.assertNotIn('--m4', command)
        self.assertTrue(str(command[command.index('--profile') + 1]).endswith('m2-profile.json'))

    def test_m4_ui_result(self):
        self.ui = {'status': 'FAIL', 'error': 'LoadScreen timeout'}
        self.assertEqual(self.main(), 1)
        self.ui = None
        self.assertEqual(self.main('--bundle', 'cl3'), 1)  # no receipt: FAIL with a reason, no traceback

    def test_keeps_two_newest_own_runs(self):
        own = [self.out / 'core/runs' / n for n in ('game-20261020-000003', 'seed-20261020-000001', 'game-20261020-000002')]
        for link in own:
            mklink(link, self.root / 'runs/core/runs' / link.name)
        foreign_target = self.tmp / 'foreign/run'
        mklink(self.out / 'core/runs/other-20200101-000000', foreign_target)  # older, but not play's
        (self.out / 'core/runs/real-20200101-000000').mkdir()
        (self.saves / 'manual').mkdir(parents=True)
        (self.saves / 'manual/s.c5rt').write_bytes(b'')
        self.main()
        self.assertFalse(own[1].exists() or (self.root / 'runs/core/runs' / own[1].name).exists())  # oldest by time
        for link in own[::2]:
            self.assertTrue(link.is_junction())
        self.assertTrue(foreign_target.exists() and (self.out / 'core/runs/real-20200101-000000').exists())
        self.assertEqual(len([p for p in (self.root / 'runs/core/runs').iterdir()]), 3)  # two kept + the new one


class SharedTools(Scratch):
    """The PLAY branches in c5h_prepare, sv_gate and c7d_fonts, and their unchanged worktree branches."""

    def setUp(self):
        super().setUp()
        for patcher in (mock.patch.dict(os.environ, clean_env(), clear=True), mock.patch.dict(sys.modules)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def sv_gate(self, checkout, **env):
        """Execute sv_gate.py as if it lived in checkout (worktree name decides its flags)."""
        path = self.tmp / checkout / 'client/tools/sv_gate.py'
        (path.parent.parent / 'out').mkdir(parents=True, exist_ok=True)
        os.environ.update(env)
        ns = {'__file__': str(path), '__name__': 'sv_gate_t1'}
        exec(compile((TOOLS / 'sv_gate.py').read_text(encoding='utf-8'), str(path), 'exec'), ns)
        return types.SimpleNamespace(**ns)

    def test_sv_gate_play(self):
        gate = self.sv_gate('civ5', CIV5_PLAY_ROOT='E:\\civ5-play\\cl27')
        self.assertEqual(gate.STORAGE_ROOT, 'E:/civ5-play/cl27')
        self.assertTrue(gate.C7D and gate.C4P and not gate.C5H)
        self.assertEqual(os.environ['CIV5_CLIENT_RUNS_ROOT'], 'E:/civ5-play/cl27/runs')
        self.assertEqual(os.environ['CIV5_C4T_SINGLE_CORE'], '1')

    def test_sv_gate_without_play_unchanged(self):
        gate = self.sv_gate('civ5-c5w')
        self.assertEqual(gate.STORAGE_ROOT, 'E:/civ5-c5w-20261020')
        self.assertTrue(gate.C5H and gate.C7D)
        self.assertEqual(os.environ['CIV5_CLIENT_RUNS_ROOT'], 'E:/civ5-c5w-20261020/runs')
        os.environ.clear()
        os.environ.update(clean_env())
        gate = self.sv_gate('civ5')
        self.assertFalse(gate.C4P or gate.C7D or 'CIV5_CLIENT_RUNS_ROOT' in os.environ)

    def c5h(self):
        module = importlib.import_module('c5h_prepare')
        stop = type('Stop', (Exception,), {})
        patches = {'disk_gate': mock.Mock(side_effect=stop), 'subprocess': mock.Mock(check_output=lambda *a, **k: 'codex/C5w\n')}
        for name, value in patches.items():
            patcher = mock.patch.object(module, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        return module, stop

    def test_c5h_play_checks_out_against_play_root(self):
        module, stop = self.c5h()
        play_root = self.tmp / 'play'
        with mock.patch.multiple(module, PLAY=str(play_root), OUT=play_root / 'out', REPO=self.tmp / 'any-checkout'):
            with self.assertRaises(stop):
                module.main()
        with mock.patch.multiple(module, PLAY=str(play_root), OUT=self.tmp / 'other/out'):
            with self.assertRaises(AssertionError):
                module.main()

    def test_c5h_without_play_keeps_worktree_list(self):
        module, stop = self.c5h()
        storage = self.tmp / 'c5w'
        with mock.patch.multiple(module, PLAY=None, OUT=storage / 'out', STORAGE=storage, BRANCH='codex/C5w'):
            with mock.patch.object(module, 'REPO', self.tmp / 'civ5-c5w'):
                with self.assertRaises(stop):
                    module.main()
            with mock.patch.object(module, 'REPO', self.tmp / 'civ5-t1'):
                with self.assertRaises(AssertionError):
                    module.main()

    def test_c5h_play_private_root_from_env(self):
        module, stop = self.c5h()
        play_root, source, private = self.tmp / 'play', self.tmp / 'source', self.tmp / 'private'
        bundle = self.bundle('cl27')
        (bundle / 'SHA256SUMS').write_text(''.join('x  ' + n + '\n' for n in module.DEPLOY))
        row = {'path': 'p.db', 'sha256': 'x'}
        source.mkdir()
        (source / 'm2-profile.json').write_text(json.dumps({'core': dict.fromkeys(('database', 'localization', 'registry_identity'), row),
                                                           'm2_mod_registry': dict.fromkeys(('persisted_input', 'session'), row)}))
        copies = []
        os.environ['CIV5_PRIVATE_SAVES'] = str(private)
        module.disk_gate.side_effect = None
        with mock.patch.multiple(module, PLAY=str(play_root), OUT=play_root / 'out', BUNDLE=bundle, SOURCE=source,
                                 SAVE_SHA='x', PREFIXES={}, identity=lambda p: {'sha256': 'x'},
                                 copy_file=lambda s, t: copies.append(Path(t)), Corpus=mock.Mock(side_effect=stop)):
            with self.assertRaises(stop):
                module.main()
        self.assertIn(private / 'imports' / module.SAVE, copies)
        self.assertTrue(all((private / n).is_dir() for n in ('manual', 'quick', 'auto', 'imports')))

    def fonts(self, checkout, play_root=None):
        module = importlib.import_module('c7d_fonts')
        stop = type('Stop', (Exception,), {})
        if play_root:
            os.environ['CIV5_PLAY_ROOT'] = play_root
        with mock.patch.multiple(module, REPO=self.tmp / checkout, OUT=self.tmp / 'out', identity=mock.Mock(side_effect=stop)):
            with self.assertRaises(stop):  # reached the first manifest read: the checkout rule admitted it
                module.main()

    def test_fonts_play_admits_any_checkout(self):
        self.fonts('civ5', play_root=str(self.tmp / 'play'))

    def test_fonts_without_play_keeps_worktree_list(self):
        self.fonts('civ5-c5w')
        with self.assertRaises(AssertionError):
            self.fonts('civ5')


if __name__ == '__main__':
    unittest.main()
