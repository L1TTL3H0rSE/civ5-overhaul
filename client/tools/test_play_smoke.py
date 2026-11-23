"""Admission regressions: an incomplete or failed interactive cycle must never pass."""
import copy
import hashlib
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

import json

from play_smoke import Window, admission, play_command, repeat_equal, run_pass, select_unit, smoke_save_name, unit_order, verified_bundle_identity


class InputTests(unittest.TestCase):
    def test_save_menu_keeps_short_labels_and_distinguishes_long_labels(self):
        stamp = '235959'
        for short in ('canonical19-02', 'x' * 15):
            self.assertEqual(smoke_save_name(short, stamp), f'C5z smoke {short} {stamp}')
        labels = ('x' * 16, 'canonical-settlements22-02', 'canonical-settlements22-03', '100%')
        names = [smoke_save_name(label, stamp) for label in labels]
        self.assertEqual(len(names), len(set(names)))
        for name in names:
            self.assertRegex(name, r'^C5z smoke [a-f0-9]{15} 235959$')
            self.assertEqual(len(name), 32)

    def test_unit_selection_prefers_actual_original_ribbon_over_obstructed_map_centre(self):
        unit = dict(unit=42, screen=[400, 300])
        state = dict(controls=[dict(xml='unitpanel.xml', id='Button', void1=42, at=[35, 650]),
                               dict(xml='unitpanel.xml', id='Button', void1=7, at=[35, 100]),
                               dict(xml='cityview.xml', id='Button', void1=42, at=[400, 300])],
                     world=dict(units=[unit], head=-1, moves=[]))
        win = SimpleNamespace(read=lambda: state, click=mock.Mock())
        observed = select_unit(win, unit)
        win.click.assert_called_once_with([35, 650], why='select unit 42 via original UnitPanel ribbon')
        # Selection/offers remain the actual returned state, never assumed from the click.
        self.assertEqual(observed['world']['head'], -1)
        self.assertEqual(observed['world']['moves'], [])

    def test_unit_selection_refreshes_map_point_and_refuses_missing_or_ambiguous_target(self):
        unit = dict(unit=42, screen=[400, 300])
        current = dict(unit=42, screen=[500, 350])
        state = dict(controls=[], world=dict(units=[current]))
        win = SimpleNamespace(read=lambda: state, click=mock.Mock())
        select_unit(win, unit)
        win.click.assert_called_once_with([500, 350], why='select unit 42 via map')
        win.click.reset_mock()
        state['world']['units'] = []
        with self.assertRaisesRegex(AssertionError, 'no longer visible'):
            select_unit(win, unit)
        button = dict(xml='unitpanel.xml', id='Button', void1=42, at=[35, 650])
        state['controls'] = [button, dict(button)]
        with self.assertRaisesRegex(AssertionError, 'ambiguous'):
            select_unit(win, unit)
        win.click.assert_not_called()

    def test_post_preserves_client_pixels_at_175_percent_dpi_and_restores_sender(self):
        current, received = [1], []
        def set_context(value):
            previous, current[0] = current[0], value
            return previous
        def post(hwnd, message, wparam, lparam):
            x, y = lparam & 65535, lparam >> 16
            received.append((x, y) if current[0] == 2 else (round(x * 1.75), round(y * 1.75)))
            return True
        api = SimpleNamespace(IsWindow=lambda hwnd: True, GetWindowDpiAwarenessContext=lambda hwnd: 2,
                              SetThreadDpiAwarenessContext=set_context, PostMessageW=post)
        window = Window(Path('unused'), []); window.hwnd = 123
        with mock.patch('play_smoke.user32', api):
            window.post(0x201, 1, (797 << 16) | 1918)
            self.assertEqual(current, [1])
            window.post(0x202, 0, (797 << 16) | 1918)
        self.assertEqual(received, [(1918, 797), (1918, 797)])
        self.assertEqual(current, [1])

    def test_post_restores_context_on_failure_and_refuses_missing_context(self):
        window = Window(Path('unused'), []); window.hwnd = 123
        api = mock.Mock()
        api.IsWindow.return_value = True
        api.GetWindowDpiAwarenessContext.return_value = 2
        api.SetThreadDpiAwarenessContext.side_effect = [1, 2]
        api.PostMessageW.return_value = False
        with mock.patch('play_smoke.user32', api):
            with self.assertRaisesRegex(AssertionError, 'PostMessageW failed'):
                window.post(0x201)
        self.assertEqual(api.SetThreadDpiAwarenessContext.call_args_list, [mock.call(2), mock.call(1)])
        for context, previous, reason in [(None, 1, 'context unavailable'), (2, None, 'cannot match')]:
            api.reset_mock(); api.GetWindowDpiAwarenessContext.return_value = context
            api.SetThreadDpiAwarenessContext.side_effect = None
            api.SetThreadDpiAwarenessContext.return_value = previous
            with mock.patch('play_smoke.user32', api), self.assertRaisesRegex(AssertionError, reason):
                window.post(0x201)
            api.PostMessageW.assert_not_called()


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

    def test_fresh_data_root_reaches_launcher_and_retains_early_failure(self):
        with TemporaryDirectory() as temporary:
            self.args.data = Path(temporary) / 'new' / 'play'
            self.args.label = 'fresh'
            process = mock.Mock(returncode=1)
            process.poll.return_value = 1
            with mock.patch('play_smoke.play_command', return_value=(['launcher'], 'cl30-r1')), \
                    mock.patch('play_smoke.verified_bundle_identity', return_value={}), \
                    mock.patch('play_smoke.subprocess.Popen', return_value=process) as launch:
                result = run_pass(self.args, 'pass1', [], mock.Mock())
            launch.assert_called_once()
            self.assertTrue((self.args.data / 'smoke-fresh-pass1.log').is_file())
            self.assertEqual(result['play_exit'], 1)
            self.assertIn('before the window published its state', result['error'])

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

    def test_portable_inputs_and_3d_reach_both_launcher_passes(self):
        self.args.bundle_dir = Path('D:/bundles/cl30-r1')
        self.args.play_3d = True
        for key in ('source_runtime', 'owner_save', 'user_settings', 'install', 'mods'):
            setattr(self.args, key, Path('D:/frozen') / key)
        command, _ = play_command(self.args, [])
        self.assertIn('--play-3d', command)
        for key in ('source_runtime', 'owner_save', 'user_settings', 'install', 'mods'):
            self.assertEqual(command[command.index('--' + key.replace('_', '-')) + 1], str(getattr(self.args, key)))

    def test_bundle_identity_verifies_and_excludes_path(self):
        manifest = b'abc  civ5core64.dll\ndef  r1_lua.dll\n'
        with mock.patch.object(Path, 'read_bytes', return_value=manifest), mock.patch('play_smoke.play.verify') as verify:
            candidate = verified_bundle_identity(Path('E:/candidate/cl30-c5z-header'))
            published = verified_bundle_identity(Path('E:/civ5-bundles/cl30-r1'))
        self.assertEqual(candidate, published)
        self.assertEqual(candidate['bundle_files_sha256'], {'civ5core64.dll': 'abc', 'r1_lua.dll': 'def'})
        self.assertEqual(candidate['bundle_manifest_sha256'], hashlib.sha256(manifest).hexdigest())
        self.assertEqual(verify.call_count, 2)
        with mock.patch.object(Path, 'read_bytes', return_value=manifest), mock.patch('play_smoke.play.verify', side_effect=AssertionError('bad hash')):
            with self.assertRaisesRegex(AssertionError, 'bad hash'):
                verified_bundle_identity(Path('E:/candidate/cl30-c5z-header'))


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        common = dict(window_alive_until_menu_exit=True, peak_private_mb=4000, play_exit=0,
                      window_left=False, core_close_success=True, executable_sha256='same-build', journal=[dict(kind='exit', reason='exit_game')],
                      native_identity=dict(bundle_manifest_sha256='same-manifest', runtime_lua_sha256='same-lua',
                        loaded_files_sha256={'civ5core64.dll': 'same-core', 'CvGameCore_Expansion2.dll': 'same-gamecore', 'r1_lua.dll': 'same-lua'},
                        bundle_files_sha256={'civ5core64.dll': 'same-core', 'CvGameCore_Expansion2.dll': 'same-gamecore',
                                             'r1_lua.dll': 'same-lua', 'r1_sqlite.dll': 'same-sqlite', 'zlib1.dll': 'same-zlib'}))
        moved = dict(unit=1, **{'from': [1, 1]}, to=[2, 1], after=[2, 1], after_unit=1, turn=128,
                     offer={'plot': [2, 1], 'type': 'move'}, sequence=[1, 2])
        self.p1 = dict(copy.deepcopy(common), moved=moved, save={'name': 'test'}, start_turn=128, move_turn=128, next_turn=129, front='MainMenu', back_escape=True,
                       commands=[dict(seq=1, turn=128, unit=1, type='move_to', params={'x': 2, 'y': 1}), dict(turn=129)])
        self.p1['journal'] += [dict(kind='turn', turn=128), dict(kind='turn', turn=129)]
        self.p1['journal'].append(dict(kind='right', move=dict(kind='right_move', head=1, plot=[2, 1], offers=1, result='submitted')))
        self.p1.update(initial_unit_types={'1': 'UNIT_WARRIOR'}, hotkey_f=dict(unit=1, turn=128, vk=70,
            offered=dict(action='MISSION_FORTIFY', void1=465), sequence=[2, 3], journal_index=len(self.p1['journal'])))
        self.p1['journal'].append(dict(kind='key', vk=70, lua_handled=False, hotkey={'id': 465}))
        self.p1['commands'].append(dict(seq=2, turn=128, phase='human_active', player=0, unit=1, type='fortify'))
        self.p1['core_requests'] = [dict(request='1 2 128 human_active 0 1 fortify -1 -1 -', reply=dict(status='ok', id=2, turn=128, active_player=0))]
        self.p1['unit_orders'] = [dict(unit=1, turn=128, action=self.p1['hotkey_f']['offered'], command=self.p1['commands'][-1], input='F')]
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

    def test_repeat_requires_all_four_native_identities(self):
        prior = dict(status='PASS', passes=[copy.deepcopy(self.p1), copy.deepcopy(self.p2)], decisions=['same-decisions'])
        current = copy.deepcopy(prior)
        for p in prior['passes']:
            p.update(bundle_tag='cl30-c5z-header', run_out='E:/candidate/run')
        for p in current['passes']:
            p.update(bundle_tag='cl30-r1', run_out='E:/published/run')
        self.assertTrue(repeat_equal(prior, current))
        for field in ('bundle_manifest_sha256', 'runtime_lua_sha256', 'civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll'):
            changed = copy.deepcopy(current)
            for p in changed['passes']:
                identity = p['native_identity']
                (identity if field in identity else identity['bundle_files_sha256'])[field] = 'different'
            self.assertFalse(repeat_equal(prior, changed), field)
            self.assertFalse(all(admission(prior['passes'][0], changed['passes'][1], 8).values()), field)
        for name in ('civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll'):
            changed = copy.deepcopy(current)
            for p in changed['passes']:
                p['native_identity']['loaded_files_sha256'][name] = 'different'
            self.assertFalse(repeat_equal(prior, changed), name)
            self.assertFalse(all(admission(*changed['passes'], 8).values()), name)
        for index in (0, 1):
            changed = copy.deepcopy(prior)
            changed['passes'][index].pop('native_identity')
            self.assertFalse(repeat_equal(changed, current))
        changed = copy.deepcopy(prior)
        changed['passes'][1]['executable_sha256'] = 'different'
        self.assertFalse(repeat_equal(changed, current))
        current['status'] = 'FAIL'
        self.assertFalse(repeat_equal(prior, current))

    def test_bootstrap_requires_zero_movement_and_selected_units(self):
        self.p1.update(start_turn=127, bootstrap={'from': 127, 'to': 128, 'units': [{'moves': 0}],
                                               'probes': [{'selected': True, 'moves': []}]})
        self.p1['journal'].insert(1, dict(kind='turn', turn=127))
        self.p1['hotkey_f']['journal_index'] += 1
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
            next(r for r in broken['journal'] if r.get('kind') == 'right')['move'][key] = value
            self.assertFalse(all(admission(broken, self.p2, 8).values()))
        for key, value in [('type', 'fortify'), ('unit', 2), ('turn', 127), ('seq', 999), ('params', {'x': 99, 'y': 99})]:
            broken = copy.deepcopy(self.p1)
            broken['commands'][0][key] = value
            self.assertFalse(all(admission(broken, self.p2, 8).values()))

    def test_f_requires_exact_offered_action_unit_and_native_sequence(self):
        for field, value in [('unit', 2), ('turn', 127), ('vk', 32), ('journal_index', -1), ('sequence', [99, 100]),
                             ('offered', {'action': 'MISSION_SLEEP', 'void1': 465}), ('offered', {'action': 'MISSION_FORTIFY'})]:
            broken = copy.deepcopy(self.p1); broken['hotkey_f'][field] = value
            self.assertFalse(all(admission(broken, self.p2, 8).values()), field)
        for row in ({'kind': 'key', 'vk': 70, 'lua_handled': True, 'hotkey': {'id': 465}},
                    {'kind': 'key', 'vk': 70, 'lua_handled': False, 'hotkey': {'id': 285}}):
            broken = copy.deepcopy(self.p1); broken['journal'][broken['hotkey_f']['journal_index']] = row
            self.assertFalse(all(admission(broken, self.p2, 8).values()))

    def test_unit_order_requires_exact_successful_native_reply(self):
        for field, value in [('status', 'rejected'), ('status', 'error'), ('id', 99), ('turn', 127), ('active_player', 1)]:
            broken = copy.deepcopy(self.p1)
            broken['core_requests'][0]['reply'][field] = value
            checks = admission(broken, self.p2, 8)
            self.assertFalse(checks['native_hotkey_f'], field)
            self.assertFalse(checks['unit_orders_accepted'], field)
        for requests in ([], [dict(request='1 2 128 human_active 0 2 fortify -1 -1 -', reply=self.p1['core_requests'][0]['reply'])],
                         self.p1['core_requests'] * 2):
            broken = dict(self.p1, core_requests=requests)
            self.assertFalse(all(admission(broken, self.p2, 8).values()))


class UnitOrderTests(unittest.TestCase):
    def test_original_endturn_precedes_each_order_and_f_has_no_fallback(self):
        for failure in (None, 'wrong_action', 'refused', 'late_rejected'):
            with self.subTest(failure=failure):
                events, rows, commands, requests = [], [], [], []
                button = dict(at=[10, 20], text='A UNIT NEEDS ORDERS')
                state = dict(turn=129, sequence=9, pending=False, popups=[], world={'head': -1})
                action = dict(xml='unitpanel.xml', id='UnitActionButton', at=[30, 40], action='MISSION_FORTIFY', void1=465)
                state['controls'] = [action]
                def submit(via):
                    events.append(via)
                    if failure == 'refused':
                        rows.append(dict(kind='input_error', error='native refusal')); return
                    rows.append(dict(kind='key', vk=70, lua_handled=False, hotkey={'id': 285 if failure == 'wrong_action' else 465}))
                    commands.append(dict(seq=state['sequence'], turn=129, phase='human_active', player=0, unit=1, type='fortify'))
                    requests.append(dict(request='1 %s 129 human_active 0 1 fortify -1 -1 -' % state['sequence'],
                        reply=dict(id=state['sequence'], status='rejected' if failure == 'late_rejected' else 'ok', turn=129, active_player=0)))
                    state['sequence'] += 1
                def click(at, why):
                    if at == button['at']:
                        events.append('EndTurn'); state['world']['head'] = 1
                    else:
                        submit('button')
                def wait(what, predicate, timeout):
                    self.assertTrue(predicate(state)); return state
                win = SimpleNamespace(out=Path('unused'), click=click, read=lambda: state, control=lambda *a, **k: button,
                                      key=lambda vk, why: submit('F' if vk == 70 else 'other-key'), wait=wait)
                result = dict(moved={'unit': 1}, initial_unit_types={'1': 'UNIT_WARRIOR'})
                with mock.patch('play_smoke.journal', side_effect=lambda out: list(rows)), \
                        mock.patch.object(Path, 'read_text', autospec=True, side_effect=lambda path: '\n'.join(map(json.dumps,
                            requests if path.name == 'core_requests.jsonl' else commands))):
                    if failure:
                        with self.assertRaises(AssertionError): unit_order(win, result, button)
                        self.assertEqual(events, ['EndTurn', 'F'])
                    else:
                        unit_order(win, result, button)
                        self.assertEqual(result['hotkey_f']['offered']['void1'], 465)
                        unit_order(win, result, button)
                        self.assertEqual(events, ['EndTurn', 'F', 'EndTurn', 'button'])


if __name__ == '__main__':
    unittest.main()
