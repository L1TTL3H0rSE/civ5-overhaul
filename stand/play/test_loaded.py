"""R-H1-01's explicit version boundary; real fog/round-trip evidence is recorded separately."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from stand.bench import run_episode as bench
from stand.play.commands import parse
from stand.test_stand import make_db


class LoadedBoundary(unittest.TestCase):
    def test_loaded_checkpoint_copy_does_not_occupy_next_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db, save = root / 'source.db', root / 'checkpoint.c5rt'
            make_db(db)
            save.write_bytes(b'private v1 input copy')
            args = bench.stand.parse(['--scenario', 'load', '--save', str(save),
                '--host', sys.executable, '--dll', str(save), '--db-source', str(db),
                '--text-source', str(db), '--runs-dir', str(root / 'runs')])
            bench.stand.prepare_experiment(args)
            directory, command = bench.stand.prepare_run(args, 1, 'reload', {}, {})
            copied = Path(command[command.index('--save') + 1])
            self.assertEqual(copied.read_bytes(), save.read_bytes())
            self.assertEqual(copied.name, 'input-checkpoint.c5rt')
            self.assertFalse((Path(directory) / 'checkpoint.c5rt').exists())
            manifest = json.loads((Path(directory) / 'manifest.json').read_text())
            self.assertEqual(manifest['inputs']['save']['copy']['sha256'], manifest['inputs']['save']['source']['sha256'])

    def test_only_explicit_v2_load_is_accepted(self):
        for version in (None, 1, 2):
            flags = ['--scenario', 'load', '--observe-players', '0,1']
            if version is not None:
                flags += ['--observation-version', str(version)]
            args = bench.stand.parse(flags)
            if version == 2:
                bench.stand.prepare_experiment(args)
                self.assertEqual(args.scenario, 'load')
            else:
                with self.assertRaises(bench.stand.Refused):
                    bench.stand.prepare_experiment(args)

    def test_reload_is_an_explicit_client_operation(self):
        self.assertEqual(parse('reload', {}, None), ('reload', None))
        with self.assertRaises(ValueError):
            parse('reload arbitrary-file', {}, None)
