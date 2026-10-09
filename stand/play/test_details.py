"""R-H1-02: own-side scope, missing getters and symbolic metadata under fog."""
import copy
import unittest
from stand.test_choices import views_v2, run
from stand.bench import agent
from stand.play.view import render, Names
from stand.play.commands import parse


def detailed_views():
    values = views_v2()
    state, audit, observations, _ = values
    for viewer, obs in observations.items():
        details = dict(version=1, player=viewer,
            economy=dict(treasury100=1234, gross_income100=450, expenses=2, net_income100=250,
                         happiness=8, unhappiness=3, excess_happiness=5),
            units=[dict(id=u['id'], activity=0, automated=False, mission=None) for u in obs['own']['units']],
            cities=[dict(id=c['id'], food100=700, growth_threshold=20, growth_turns=4,
                         yields=[dict(type='YIELD_FOOD', rate100=350)]) for c in obs['own']['cities']])
        obs['own']['details'] = details
        facts = audit['viewers'][viewer]
        facts['own_details'] = copy.deepcopy(details)
        for plot in facts['plots']:
            plot['symbols'] = dict(terrain='TERRAIN_GRASS', feature=None, resource=None, improvement=None) if plot['visible'] else None
        for plot in obs['plots']:
            if plot['current'] is not None:
                plot['current']['symbols'] = dict(terrain='TERRAIN_GRASS', feature=None, resource=None, improvement=None)
    return values


class DisplayDetails(unittest.TestCase):
    def test_occupied_move_reaches_r5_host_preflight(self):
        obs = detailed_views()[2][0]
        own = obs['own']['units'][0]
        foreign = obs['visible_units'][0]
        result = parse(f"move {foreign['x']} {foreign['y']}", obs, ('units', own['id']))
        self.assertEqual(result[1]['command']['type'], 'move')

    def check(self, values):
        state, audit, observations, promotions = values
        run.validate_observation_audit(audit, state, [0, 1])
        for viewer, obs in observations.items():
            run.validate_observation(obs, state, audit, viewer, promotions)
        agent.validate_observation(observations[0])

    def test_scope_display_and_decisions(self):
        values = detailed_views()
        self.check(values)
        obs = values[2][0]
        self.assertEqual(agent.decide(obs), agent.decide(views_v2()[2][0]))
        text = render(obs, ('units', 10), Names())
        for value in ('gold=12.34', 'gross income=4.5', 'expenses=2', 'food=7/20', 'YIELD_FOOD=3.5', 'orders=awake needs_order=yes'):
            self.assertIn(value, text)

    def test_foreign_missing_or_invented_fields_fail(self):
        mutations = [lambda d: d.update(player=1), lambda d: d['units'].append(dict(d['units'][0], id=999)),
                     lambda d: d['economy'].update(treasury100=None), lambda d: d['economy'].update(enemy_gold=5),
                     lambda d: d['cities'][0].update(yields=[]), lambda d: d['units'][0].pop('mission')]
        for change in mutations:
            values = detailed_views()
            change(values[2][0]['own']['details'])
            with self.subTest(change=change), self.assertRaises((run.Refused, ValueError)):
                self.check(values)

    def test_hidden_or_inconsistent_symbol_fails(self):
        values = detailed_views()
        values[2][0]['plots'][0]['current']['symbols']['resource'] = 'RESOURCE_IRON'
        with self.assertRaises(run.Refused):
            self.check(values)
        values = detailed_views()
        fog = next(p for p in values[1]['viewers'][0]['plots'] if not p['visible'])
        fog['symbols'] = dict(terrain='TERRAIN_GRASS', feature=None, resource=None, improvement=None)
        with self.assertRaisesRegex(run.Refused, 'under fog'):
            self.check(values)

    def test_extension_cannot_disappear_from_one_side(self):
        values = detailed_views()
        del values[2][0]['own']['details']
        with self.assertRaisesRegex(run.Refused, 'missing'):
            self.check(values)
