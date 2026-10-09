"""R-H1-01's explicit version boundary; real fog/round-trip evidence is recorded separately."""
import unittest
from stand.bench import run_episode as bench
from stand.play.commands import parse


class LoadedBoundary(unittest.TestCase):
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
