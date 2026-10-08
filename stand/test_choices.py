"""Independent eligibility evidence must match the complete own-player v2 projection."""
import copy
import unittest
from stand.test_observation import fake_observations, run


def views_v2():
    state, audit, observations, promotions = fake_observations()
    for viewer, obs in observations.items():
        obs.update(version=2, choices=dict(research=['TECH_POTTERY'], policy_branches=[], policies=[],
            production=[dict(city=42 + viewer, buildings=['BUILDING_MONUMENT'], units=[], projects=[], processes=[])]),
            mandatory=dict(research=True, production=[42 + viewer], policy=False, blocking_type=-1))
        facts = audit['viewers'][viewer]
        facts.update(mandatory=copy.deepcopy(obs['mandatory']), choices=copy.deepcopy(obs['choices']))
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


if __name__ == '__main__':
    unittest.main()
