"""Independent eligibility evidence must match the complete own-player v2 projection."""
import copy
import unittest
from stand.test_observation import fake_observations, run


def views_v2():
    state, audit, observations, promotions = fake_observations()
    state['game_state'] = 0
    for viewer, obs in observations.items():
        obs.update(version=2, choices=dict(research=['TECH_POTTERY'], policy_branches=[], policies=[],
            production=[dict(city=42 + viewer, buildings=['BUILDING_MONUMENT'], units=[], projects=[], processes=[])]),
            mandatory=dict(research=True, production=[42 + viewer], policy=False, blocking_type=-1))
        obs['terminal'] = dict(state='alive', reason=dict(alive=True, observer=False,
            game_state=0, winner_team=-1, victory=None))
        facts = audit['viewers'][viewer]
        facts.update(mandatory=copy.deepcopy(obs['mandatory']), choices=copy.deepcopy(obs['choices']))
        facts['terminal'] = copy.deepcopy(obs['terminal'])
        for key in ('research', 'policy_branches', 'policies'):
            facts['choices'][key] = [dict(type=s, allowed=True) for s in obs['choices'][key]]
        facts['choices']['research'].append(dict(type='TECH_WRITING', allowed=False))
        for city in facts['choices']['production']:
            for key in ('buildings', 'units', 'projects', 'processes'):
                city[key] = [dict(type=s, allowed=True) for s in city[key]]
    return state, audit, observations, promotions


class ChoiceTests(unittest.TestCase):
    def check(self, values):
        state, audit, observations, promotions = values
        run.validate_observation_audit(audit, state, [0, 1])
        for viewer, obs in observations.items():
            run.validate_observation(obs, state, audit, viewer, promotions)

    def test_complete_engine_eligibility_and_own_city_scope(self):
        self.check(views_v2())

    def test_omitted_legal_and_added_illegal_choice_fail(self):
        for choices in ([], ['TECH_POTTERY', 'TECH_WRITING']):
            data = views_v2()
            data[2][0]['choices']['research'] = choices
            with self.assertRaisesRegex(run.Refused, 'getters'):
                self.check(data)

    def test_foreign_city_and_private_keys_fail_even_in_audit(self):
        for source in ('observation', 'audit'):
            for change in ('city', 'private', 'mandatory'):
                data = views_v2()
                obj = data[2][0] if source == 'observation' else data[1]['viewers'][0]
                if change == 'city': obj['choices']['production'][0]['city'] = 43
                if change == 'private': obj['choices']['research'].append(dict(rng=42))
                if change == 'mandatory': obj['mandatory']['production'] = [43]
                with self.subTest(source=source, change=change), self.assertRaises(run.Refused):
                    self.check(data)

    def test_readiness_must_match_engine_and_null_is_not_false(self):
        for key, value in (('research', None), ('production', []), ('blocking_type', 3)):
            data = views_v2()
            data[2][0]['mandatory'][key] = value
            with self.subTest(key=key), self.assertRaises(run.Refused):
                self.check(data)

    def test_terminal_reasons_and_observer_fog_remain_separate_from_capability(self):
        for status in ('defeated', 'victory', 'observer'):
            data = views_v2()
            state, audit, observations, _ = data
            obs = observations[0]
            obs['viewer']['can_issue_commands'] = False
            obs['terminal']['state'] = status
            if status == 'defeated':
                state['players'][0]['alive'] = False
                obs['terminal']['reason']['alive'] = False
            elif status == 'observer':
                state['diagnostics']['ai']['players'][0]['observer'] = True
                obs['terminal']['reason']['observer'] = True
                # The other viewer must also omit this observer contact.
                observations[1]['contacts'] = [c for c in observations[1]['contacts'] if c['player'] != 0]
                for u in observations[1]['visible_units'] + observations[1]['visible_cities']:
                    if u['owner'] == 0: u['owner'] = None
            else:
                obs['terminal']['reason'].update(winner_team=0, victory='VICTORY_DOMINATION')
            if status != 'victory':
                for key in ('contacts', 'plots', 'visible_units', 'visible_cities'):
                    obs[key] = []
            audit['viewers'][0]['terminal'] = copy.deepcopy(obs['terminal'])
            self.check(data)
            obs['terminal']['state'] = 'alive'
            with self.assertRaisesRegex(run.Refused, 'terminal'):
                self.check(data)

    def test_never_alive_observer_has_no_private_history_or_foreign_view(self):
        data = views_v2()
        state, audit, observations, _ = data
        # A setup observer has no IsEverAlive row; the audit still reads its engine terminal facts.
        obs = observations[1]
        obs['terminal'].update(state='observer', reason=dict(alive=False, observer=True, game_state=0, winner_team=-1, victory=None))
        for key in ('contacts', 'plots', 'visible_units', 'visible_cities'): obs[key] = []
        obs['own']['units'] = []
        obs['own']['cities'] = []
        obs['own']['economy']['players'][0]['cities'] = []
        obs['choices']['production'] = []
        obs['mandatory'].update(production=[], research=False)
        audit['viewers'][1].update(terminal=copy.deepcopy(obs['terminal']), mandatory=copy.deepcopy(obs['mandatory']))
        audit['viewers'][1]['choices']['production'] = []
        state['players'] = [p for p in state['players'] if p['id'] != 1]
        state['diagnostics']['ai']['players'] = [p for p in state['diagnostics']['ai']['players'] if p['id'] != 1]
        state['diagnostics']['combat']['units'] = [u for u in state['diagnostics']['combat']['units'] if u['player'] != 1]
        state['diagnostics']['city_health']['cities'] = [c for c in state['diagnostics']['city_health']['cities'] if c['player'] != 1]
        for view in audit['viewers']: view['units'] = [u for u in view['units'] if u['player'] != 1]
        self.check(data)
        obs['terminal']['reason']['alive'] = True
        with self.assertRaises(run.Refused): self.check(data)


if __name__ == '__main__':
    unittest.main()
