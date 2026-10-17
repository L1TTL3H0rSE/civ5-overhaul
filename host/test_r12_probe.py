import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import mock_open, patch

from host.memory_gate import wait, disk_wait
from host.r12_probe import wire, cl3, editor_plan
from host.r12_units import select, refusal
from stand.bench import agent
from stand import run as stand


class R12Checks(unittest.TestCase):
    def test_generous_offer_keeps_accept_and_refuse_without_editor_buttons(self):
        obs = json.loads((Path(__file__).resolve().parents[1]/'stand/bench/states/s2_explorer/observation.json').read_text())
        obs['contacts'] = [dict(player=1,team=1,at_war=False)]
        obs['choices']['diplomacy'] = [{'from':1,'state':41,'message':'Native gift',
            'options':[dict(id=i,text_key='TXT_KEY_DIPLO_TEST',text=str(i)) for i in (0,1)]}]
        obs['viewer']['can_issue_commands'] = False
        self.assertEqual(agent.decide(obs)['command']['params']['choice'], 0)
        obs['choices']['diplomacy'][0]['options'].append(dict(id=2,text_key='TXT_KEY_DIPLO_TEST',text='2'))
        with self.assertRaises(ValueError): agent.validate_observation(obs)

    def test_cooperative_war_keeps_four_original_buttons_and_b1_declines(self):
        obs = json.loads((Path(__file__).resolve().parents[1]/'stand/bench/states/s2_explorer/observation.json').read_text())
        obs['contacts'] = [dict(player=1,team=1,at_war=False)]
        obs['choices']['diplomacy'] = [{'from':1,'state':30,'message':'Native request',
            'options':[dict(id=i,text_key='TXT_KEY_DIPLO_TEST',text=str(i)) for i in (1,2,3,4)]}]
        obs['viewer']['can_issue_commands'] = False
        self.assertEqual(agent.decide(obs)['command']['params']['choice'], 1)
        cities = {c['id'] for c in obs['own']['cities']}
        units = {u['id'] for u in obs['own']['units']}
        stand.validate_choices(obs['choices'],obs['mandatory'],cities,unit_ids=units)
        obs['choices']['diplomacy'][0]['options'].pop()
        with self.assertRaises(ValueError): agent.validate_observation(obs)
        with self.assertRaises(stand.Refused): stand.validate_choices(obs['choices'],obs['mandatory'],cities,unit_ids=units)

    def test_editor_restores_observed_item_and_only_uses_offered_amount_kinds(self):
        legal = dict(trade=dict(items=[dict(index=2, type=11, **{'from': 0})]),
                     commands=[dict(type='deal_gpt', y=1, symbol='8')])
        plan = editor_plan(legal, 0)
        self.assertIn(('deal_embassy', 0, '0', False), plan)
        self.assertIn(('deal_embassy', 0, '0', True), editor_plan(legal, 0, 'duplicate'))
        self.assertIn(('deal_gpt', 1, '8', False), editor_plan(legal, 0, 'gpt'))
        self.assertNotIn('deal_gold', [row[0] for row in plan])
        self.assertEqual(plan[-1], ('diplomacy_choice', 0, '-', False))

    def test_large_evidence_is_disk_gated(self):
        path = SimpleNamespace(name='run.json', parent=cl3.WORK, write_bytes=lambda data: len(data))
        with patch.object(cl3.memory_gate, 'disk_wait') as gate:
            cl3.write(path, {'data': 'x' * (1024 * 1024)})
            gate.assert_called_once()

    def test_disk_gate_records_wait_without_cleanup(self):
        stream = mock_open()
        with patch('host.memory_gate.Path.mkdir'), patch('host.memory_gate.Path.open', stream), \
             patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='9,9'), SimpleNamespace(stdout='10,0')]), \
             patch('host.memory_gate.time.sleep') as sleep:
            self.assertEqual(disk_wait('build', 'disk.jsonl')['free_gb'], 10)
            sleep.assert_called_once_with(60)
        rows = [json.loads(call.args[0]) for call in stream().write.call_args_list]
        self.assertEqual([r['wait_seconds'] for r in rows], [60, 0])

    def test_link_gate_waits_for_eight_gib(self):
        stream = mock_open()
        with patch('host.memory_gate.Path.mkdir'), patch('host.memory_gate.Path.open', stream), \
             patch('host.memory_gate.subprocess.run', side_effect=[SimpleNamespace(stdout='8191 49152 10000'), SimpleNamespace(stdout='8192 49152 10000')]), \
             patch('host.memory_gate.time.sleep') as sleep:
            self.assertEqual(wait('link', 'gate.jsonl', 8192)['wait_seconds'], 0)
            sleep.assert_called_once_with(60)
        rows = [json.loads(call.args[0]) for call in stream().write.call_args_list]
        self.assertEqual([row['wait_seconds'] for row in rows], [60, 0])
        self.assertEqual([row['minimum_mb'] for row in rows], [8192, 8192])

    def test_b1_city_coordinates_resolve_exact_owned_id(self):
        obs = dict(turn=129, viewer=dict(player=0), own=dict(cities=[dict(id=1174, x=65, y=33)]))
        command = dict(type='production', unit=-1, params=dict(x=65, y=33, building='BUILDING_FORGE'))
        self.assertEqual(wire(command, 4, obs), '1 4 129 human_active 0 1174 production 65 33 BUILDING_FORGE')
        command['params']['x'] = 66
        with self.assertRaises(StopIteration):
            wire(command, 4, obs)

    def test_worker_case_requires_the_requested_native_build(self):
        legal=dict(commands=[dict(type='build',symbol='BUILD_FARM'),dict(type='build',symbol='BUILD_REPAIR')])
        self.assertEqual(select(legal,'build_repair')['symbol'],'BUILD_REPAIR')
        with self.assertRaises(ValueError): select(legal,'build_road')

    def test_build_refusal_preserves_the_requested_build_type(self):
        command=dict(request='1 1 139 human_active 0 1628 build 65 33 BUILD_MINE')
        obs=dict(own=dict(units=[dict(id=1758,x=67,y=31)]))
        parts=refusal(command,'build_mine',obs)
        self.assertEqual(parts[5:10],['1758','build','67','31','BUILD_MINE'])

    def test_move_case_requires_more_than_one_adjacent_step(self):
        legal=dict(commands=[dict(type='move_to',path=dict(plots=[[1,2],[1,3]]))])
        with self.assertRaises(ValueError): select(legal,'move_to')
        legal['commands'][0]['path']['plots'].append([2,3])
        self.assertEqual(select(legal,'move_to'),legal['commands'][0])


if __name__ == '__main__':
    unittest.main()
