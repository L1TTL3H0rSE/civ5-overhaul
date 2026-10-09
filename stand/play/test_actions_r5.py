"""R5 player command resolution; engine success/refusal evidence lives in the native runs."""
import unittest
from stand.play.commands import parse
from stand.play.test_play import observation


class Actions(unittest.TestCase):
    def test_policy_project_process_and_legal_promotion(self):
        obs = observation('city')
        unit = obs['own']['units'][0]
        obs['choices']['promotions'] = [dict(unit=u['id'], promotions=['PROMOTION_SHOCK_2'] if u == unit else []) for u in obs['own']['units']]
        obs['choices']['policies'] = ['POLICY_LEGALISM']
        self.assertEqual(parse('policy POLICY_LEGALISM', obs, None)[1]['command']['type'], 'policy')
        city = obs['own']['cities'][0]['id']
        for kind in ('project', 'process'):
            symbol = kind.upper() + '_TEST'
            obs['choices']['production'][0][kind + ('es' if kind == 'process' else 's')] = [symbol]
            command = parse(f'production {city} {symbol}', obs, None)[1]['command']
            self.assertEqual((command['type'], command['params'][kind]), (kind, symbol))
        command = parse('promote 1', obs, ('units', unit['id']))[1]['command']
        self.assertEqual(command, dict(type='promotion', unit=unit['id'], params=dict(promotion='PROMOTION_SHOCK_2')))
        with self.assertRaisesRegex(ValueError, 'legal choices'):
            parse('promote PROMOTION_DRILL_2', obs, ('units', unit['id']))

    def test_ranged_requires_visible_identified_enemy_at_war(self):
        obs = observation()
        unit = obs['own']['units'][0]
        target = dict(id=9000, owner=63, type='UNIT_WARRIOR', x=unit['x']+2, y=unit['y'], damage=0, max_hp=100)
        obs['visible_units'] = [target]
        obs['contacts'] = [dict(player=63, team=63, at_war=True)]
        self.assertEqual(parse('ranged 63:9000', obs, ('units', unit['id']))[1]['command']['type'], 'ranged_attack')
        obs['contacts'][0]['at_war'] = False
        with self.assertRaises(ValueError): parse('ranged 63:9000', obs, ('units', unit['id']))
