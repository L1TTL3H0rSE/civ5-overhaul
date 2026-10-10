"""R11 native readiness is explicit; old observation shapes remain accepted."""
import copy
import json
from pathlib import Path
import unittest

from stand.bench import agent
from stand.play.commands import parse
from stand.play.view import order_text


class MissionBoundary(unittest.TestCase):
    def setUp(self):
        self.obs = json.loads((Path(__file__).parent/'bench/states/s2_explorer/observation.json').read_text())
        self.obs['mandatory'].update(research=False, production=[], policy=False, blocking_type=-1)
        self.obs['own']['economy']['players'][0]['blocking_type']=-1
        for order in self.obs['own']['details']['units']:
            order.update(needs_order=False, can_continue_mission=False)

    def test_sleeping_units_with_movement_do_not_receive_replacement_orders(self):
        self.assertTrue(any(u['moves']>0 for u in self.obs['own']['units']))
        self.assertEqual(agent.decide(self.obs)['command']['type'], 'end_turn')

    def test_saved_route_is_a_separate_legal_command(self):
        unit = next(u for u in self.obs['own']['units'] if u['moves']>0)
        order = next(o for o in self.obs['own']['details']['units'] if o['id']==unit['id'])
        order.update(can_continue_mission=True, mission=dict(type=0,data1=unit['x']+1,data2=unit['y'],flags=0,push_turn=self.obs['turn']))
        command = dict(type='continue_mission',unit=unit['id'],params={})
        self.assertEqual(agent.decide(self.obs)['command'], command)
        self.assertEqual(parse('continue_mission', self.obs, ('units',unit['id']))[1]['command'], command)
        self.assertIn('continue_mission=available', order_text(order,unit))
        bad = copy.deepcopy(self.obs)
        next(o for o in bad['own']['details']['units'] if o['id']==unit['id'])['mission']=None
        with self.assertRaises(ValueError):agent.validate_observation(bad)

    def test_partial_new_shape_is_not_legacy(self):
        del self.obs['own']['details']['units'][0]['can_continue_mission']
        with self.assertRaises(ValueError):agent.validate_observation(self.obs)


if __name__=='__main__':unittest.main()
