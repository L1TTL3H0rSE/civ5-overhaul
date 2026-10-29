"""Admission regressions: an incomplete or failed interactive cycle must never pass."""
import copy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest import mock

from play_smoke import admission, play_command


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.args = SimpleNamespace(data=Path('E:/play'), saves=Path('E:/saves'), cap_gb=8,
                                    bundle=None, bundle_dir=None)

    def test_default_launch_does_not_override_resolver(self):
        with mock.patch('play_smoke.play.latest_bundle', return_value='cl30-r1') as latest:
            command, tag = play_command(self.args, [])
        latest.assert_called_once_with()
        self.assertEqual(tag, 'cl30-r1')
        self.assertNotIn('--bundle', command)
        self.assertNotIn('--bundle-dir', command)
        self.assertEqual(command[command.index('--memory-cap-mb') + 1], '8192')

    def test_explicit_bundle_and_candidate_keep_their_paths(self):
        for bundle, folder, flag, value in [('cl30-r1', None, '--bundle', 'cl30-r1'),
                (None, Path('E:/candidate/cl30-c5z-header'), '--bundle-dir', str(Path('E:/candidate/cl30-c5z-header')))]:
            with self.subTest(flag=flag), mock.patch('play_smoke.play.latest_bundle') as latest:
                self.args.bundle, self.args.bundle_dir = bundle, folder
                command, tag = play_command(self.args, ['--save', 'Chosen'])
                latest.assert_not_called()
                self.assertEqual(tag, folder.name if folder else bundle)
                self.assertEqual(command[command.index(flag) + 1], value)
                self.assertEqual(command[command.index('--save') + 1], 'Chosen')


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        common = dict(window_alive_until_menu_exit=True, peak_private_mb=4000, play_exit=0,
                      window_left=False, core_close_success=True, executable_sha256='same-build', journal=[dict(kind='exit', reason='exit_game')])
        moved = dict(unit=1, **{'from': [1, 1]}, to=[2, 1], after=[2, 1], after_unit=1, turn=128,
                     offer={'plot': [2, 1], 'type': 'move'}, sequence=[1, 2])
        self.p1 = dict(copy.deepcopy(common), moved=moved, save={'name': 'test'}, start_turn=128, move_turn=128, next_turn=129, front='MainMenu', back_escape=True,
                       commands=[dict(turn=128, unit=1, type='move_to'), dict(turn=129)])
        self.p1['journal'] += [dict(kind='turn', turn=128), dict(kind='turn', turn=129)]
        self.p1['journal'].append(dict(kind='right', move=dict(kind='right_move', head=1, plot=[2, 1], offers=1, result='submitted')))
        self.p2 = dict(copy.deepcopy(common), loaded_turn=129, front='MainMenu')

    def test_complete_cycle(self):
        self.assertTrue(all(admission(self.p1, self.p2, 8).values()))

    def test_each_missing_requirement_fails(self):
        for key, value in [('moved', None), ('save', None), ('play_exit', 1), ('window_left', True),
                           ('forced_cleanup', True), ('core_close_success', False), ('peak_private_mb', None),
                           ('peak_private_mb', 8193), ('error', 'truncated journal'), ('commands', []), ('front', 'explicit-save'), ('back_escape', False)]:
            with self.subTest(key=key, value=value):
                broken = dict(self.p1, **{key: value})
                self.assertFalse(all(admission(broken, self.p2, 8).values()))
        for key, value in [('loaded_turn', 128), ('front', 'LoadMenu'), ('play_exit', 1), ('executable_sha256', 'different-build')]:
            with self.subTest(key=key):
                self.assertFalse(all(admission(self.p1, dict(self.p2, **{key: value}), 8).values()))

    def test_missing_reload_is_failure(self):
        self.assertFalse(all(admission(self.p1, {}, 8).values()))

    def test_bootstrap_requires_zero_movement_and_selected_units(self):
        self.p1.update(start_turn=127, bootstrap={'from': 127, 'to': 128, 'units': [{'moves': 0}],
                                               'probes': [{'selected': True, 'moves': []}]})
        self.p1['journal'].insert(1, dict(kind='turn', turn=127))
        self.assertTrue(all(admission(self.p1, self.p2, 8).values()))
        for key, value in [('units', [{'moves': 60}]), ('probes', [{'selected': False, 'moves': []}]),
                           ('probes', [{'selected': True, 'moves': [{'type': 'move'}]}]), ('to', 129)]:
            broken = copy.deepcopy(self.p1)
            broken['bootstrap'][key] = value
            self.assertFalse(all(admission(broken, self.p2, 8).values()))

    def test_unconfirmed_move_or_input_failure_cannot_pass(self):
        for key, value in [('after', [1, 1]), ('after_unit', 2), ('sequence', [1, 1]), ('offer', {}), ('turn', 127)]:
            broken = copy.deepcopy(self.p1)
            broken['moved'][key] = value
            self.assertFalse(all(admission(broken, self.p2, 8).values()))
        broken = copy.deepcopy(self.p1)
        broken['journal'].append(dict(kind='input_error', error='native refusal'))
        self.assertFalse(all(admission(broken, self.p2, 8).values()))

    def test_native_move_requires_both_submission_and_decision(self):
        for key, value in [('result', 'refused'), ('offers', 0), ('head', 2), ('plot', [1, 1])]:
            broken = copy.deepcopy(self.p1)
            broken['journal'][-1]['move'][key] = value
            self.assertFalse(all(admission(broken, self.p2, 8).values()))
        for key, value in [('type', 'fortify'), ('unit', 2), ('turn', 127)]:
            broken = copy.deepcopy(self.p1)
            broken['commands'][0][key] = value
            self.assertFalse(all(admission(broken, self.p2, 8).values()))


if __name__ == '__main__':
    unittest.main()
