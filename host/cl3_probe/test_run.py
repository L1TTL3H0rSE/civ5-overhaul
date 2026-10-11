"""Pure controls for CL3 probe planning and strict comparisons; no native loads."""
import copy
import unittest
from unittest.mock import patch

from host.cl3_probe.run import Core, choose, compare_paths, compare_reply, count_events, diplomacy_answer, event_summary, illegal_target_request


class ProbeControls(unittest.TestCase):
    def setUp(self):
        self.obs = dict(turn=128, viewer=dict(player=0), mandatory=dict(
            research=False, production=[], policy=False, blocking_type=3))
        self.commands = [dict(type=kind, unit=unit, symbol=symbol, request=f'legal-{kind}-{unit}')
            for kind, unit, symbol in [('research', -1, 'TECH_POTTERY'),
                ('production', 1174, 'BUILDING_GRANARY'), ('production', 1174, 'BUILDING_MONUMENT'),
                ('move', 1002, '-'), ('skip', 1002, '-'), ('continue_mission', 1003, '-'),
                ('end_turn', -1, '-')]]
        self.legal = dict(turn=128, player=0, commands=self.commands,
            units=[dict(id=1002, needs_order=True, can_continue_mission=False),
                   dict(id=1003, needs_order=True, can_continue_mission=True)])

    def test_legal_script_orders_requirements_production_move_units_end(self):
        self.obs['mandatory']['research'] = True
        self.assertIs(choose(self.legal, self.obs, False, False), self.commands[0])
        self.obs['mandatory']['research'] = False
        self.obs['mandatory']['production'] = [1174]
        self.assertEqual(choose(self.legal, self.obs, False, False)['symbol'], 'BUILDING_MONUMENT')
        self.obs['mandatory']['production'] = []
        self.assertEqual(choose(self.legal, self.obs, False, False)['type'], 'move')
        self.assertEqual(choose(self.legal, self.obs, False, True)['symbol'], 'BUILDING_MONUMENT')
        self.assertEqual(choose(self.legal, self.obs, True, False)['type'], 'move')
        self.assertEqual(choose(self.legal, self.obs, True, True)['type'], 'skip')
        self.legal['units'][0]['needs_order'] = False
        self.assertEqual(choose(self.legal, self.obs, True, True)['type'], 'continue_mission')
        self.legal['units'][1].update(needs_order=False, can_continue_mission=False)
        self.assertEqual(choose(self.legal, self.obs, True, True)['type'], 'end_turn')

    def test_missing_legal_mandatory_choice_never_becomes_end_turn(self):
        self.obs['mandatory']['research'] = True
        self.legal['commands'] = [row for row in self.commands if row['type'] != 'research']
        self.assertIsNone(choose(self.legal, self.obs, True, True))
        self.obs['mandatory']['research'] = False
        self.obs['mandatory']['production'] = [9999]
        self.assertIsNone(choose(self.legal, self.obs, True, True))
        self.obs['mandatory']['production'] = []
        self.legal['commands'] = [row for row in self.commands if row['type'] != 'skip']
        self.assertIsNone(choose(self.legal, self.obs, True, True))

    def test_stale_legality_refused(self):
        self.legal['turn'] = 127
        with self.assertRaisesRegex(ValueError, 'stale'):
            choose(self.legal, self.obs, False, False)

    def test_post_save_resumes_before_editing_returned_turn(self):
        self.assertEqual(choose(self.legal, self.obs, False, False, resume_post_save=True)['type'], 'end_turn')
        self.obs['turn'] = self.legal['turn'] = 129
        self.assertEqual(choose(self.legal, self.obs, False, False)['type'], 'move')
        self.assertEqual(choose(self.legal, self.obs, False, True)['type'], 'production')
        self.legal['commands'] = [row for row in self.commands if row['type'] != 'end_turn']
        self.assertIsNone(choose(self.legal, self.obs, False, False, resume_post_save=True))

    def test_illegal_city_target_preserves_valid_envelope_and_symbol(self):
        legal = dict(commands=[dict(type='production', x=65,
            request='1 1 128 human_active 0 1174 production 65 33 BUILDING_FORGE')])
        self.assertEqual(illegal_target_request(legal),
                         '1 1 128 human_active 0 1174 production 66 33 BUILDING_FORGE')
        with self.assertRaisesRegex(ValueError, 'offered'):
            illegal_target_request(dict(commands=[]))

    def test_pending_choices_require_observed_buttons_and_prefer_decline(self):
        observation = dict(choices=dict(diplomacy=[dict(from_=8, state=28, options=[dict(id=1), dict(id=2)])]))
        observation['choices']['diplomacy'][0]['from'] = 8
        legal = dict(phase='diplomacy', commands=[dict(type='diplomacy_choice', x=8, y=i,
            request=f'1 3 128 diplomacy 0 -1 diplomacy_choice 8 {i} -') for i in (1, 2)])
        self.assertEqual(diplomacy_answer(legal, observation)['y'], 2)
        legal['commands'][1]['x'] = 9
        with self.assertRaisesRegex(ValueError, 'observed'):
            diplomacy_answer(legal, observation)

    def test_trade_editor_and_hostile_button_do_not_change_historical_decline(self):
        for state, buttons, expected in ((4, (0, 1, 2), 0), (13, (1, 2), 1)):
            dialog = {'from': 8, 'state': state, 'options': [dict(id=i) for i in buttons]}
            legal = dict(phase='diplomacy', commands=[dict(type='diplomacy_choice', x=8, y=i) for i in buttons])
            if state == 4:
                legal['commands'].append(dict(type='deal_gold', x=8, y=1))
            self.assertEqual(diplomacy_answer(legal, dict(choices=dict(diplomacy=[dialog])))['y'], expected)

    def test_pending_reply_identity_and_final_consumed_id_are_exact(self):
        pending = dict(id=2, status='pending', turn=128, active_player=0, phase='diplomacy',
                       snapshot='snap_step_2.json', error=None, pid=100)
        compare_reply(dict(pending, pid=200), pending)
        final = dict(pending, id=3, status='ok', turn=129, phase='human_active', snapshot='snap_step_3.json')
        compare_reply(dict(final, pid=200), final)
        with self.assertRaisesRegex(ValueError, 'id'):
            compare_reply(dict(final, id=2), final)
        with self.assertRaisesRegex(ValueError, 'status'):
            compare_reply(dict(pending, status='ok'), pending)

    def test_missing_or_differing_projection_fails(self):
        a = dict(turn=128, diagnostics=dict(economy=dict(gold=60)))
        paths = ('turn', 'diagnostics.economy')
        self.assertEqual(set(compare_paths(a, copy.deepcopy(a), paths)), set(paths))
        with self.assertRaisesRegex(ValueError, 'missing'):
            compare_paths(a, a, ('players',))
        b = copy.deepcopy(a)
        b['diagnostics']['economy']['gold'] += 1
        with self.assertRaisesRegex(ValueError, 'state differs'):
            compare_paths(a, b, paths)

    def test_event_count_order_payload_controls(self):
        events = [dict(seq=i, kind='ui', name='ui.setDirty', payload=[]) for i in range(1, 4)]
        self.assertEqual(event_summary(events)['by_kind'], dict(ui=3))
        for broken in ([], events[::-1], events[:1] + events[2:], events + events[-1:]):
            with self.assertRaises(ValueError):
                event_summary(broken)
        del events[0]['payload']
        with self.assertRaisesRegex(ValueError, 'payload'):
            event_summary(events)

    def test_streamed_event_chunks_preserve_order_and_counts(self):
        events = [dict(seq=i, kind='ui', name='ui.setDirty', payload=[]) for i in range(1, 6)]
        result = event_summary(events[:2])
        count_events(result, events[2:])
        self.assertEqual(result, event_summary(events))
        with self.assertRaisesRegex(ValueError, 'sequence'):
            count_events(result, events[-1:])

    def test_close_restores_caller_working_directory(self):
        core = Core.__new__(Core)
        core.state, core.handle, core.cwd_before = None, 0, 'caller-cwd'
        with patch('host.cl3_probe.run.os.chdir') as chdir:
            core.close()
            core.close()
        chdir.assert_called_once_with('caller-cwd')


if __name__ == '__main__':
    unittest.main()
