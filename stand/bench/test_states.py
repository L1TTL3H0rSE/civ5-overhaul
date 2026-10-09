"""B4 single-decision regression checks. Pure tests; never invokes a model or engine."""
import copy
from pathlib import Path
import unittest

from stand.bench import make_states as states, llm_agent
from stand.play.test_play import observation


def isolated():
    obs = observation('initial')
    economy = obs['own']['economy']['players'][0]
    economy.update(research_bank=[], project_counts=[])
    economy['policies']['finishers'] = []
    obs['own']['details'] = dict(version=1, player=0, cities=[],
        economy=dict(treasury100=0, gross_income100=0, expenses=0, net_income100=0,
                     happiness=0, unhappiness=0, excess_happiness=0),
        units=[dict(id=u['id'], activity=0 if u['id'] == 1001 else 1,
                    automated=False, mission=None) for u in obs['own']['units']])
    obs['choices']['promotions'] = [dict(unit=u['id'], promotions=[]) for u in obs['own']['units']]
    for plot in obs['plots']:
        if plot['current']:
            plot['current']['symbols'] = dict(terrain='TERRAIN_GRASS', feature=None, resource=None, improvement=None)
    return obs


class SingleDecisionTests(unittest.TestCase):
    def test_held_units_with_moves_do_not_compete(self):
        obs = isolated()
        before = copy.deepcopy(obs)
        check = states.single_decision(obs, dict(kind='unit', unit=1001))
        self.assertEqual(check['needs_order'], [1001])
        self.assertEqual(obs, before)
        self.assertEqual(llm_agent.render_observation(obs).count('needs_order=yes'), 1)

    def test_round_two_extra_unit_research_and_promotion_reject(self):
        mutations = [
            lambda o: o['own']['details']['units'][1].update(activity=0),
            lambda o: o['mandatory'].update(research=True),
            lambda o: o['mandatory'].update(production=[1007]),
            lambda o: o['mandatory'].update(policy=True),
            lambda o: o['own']['units'][2].update(promotion_ready=True),
            lambda o: o['choices']['promotions'][2].update(promotions=['PROMOTION_SURVIVALISM_1']),
            lambda o: o['mandatory'].update(blocking_type=26),
            lambda o: o['viewer'].update(can_issue_commands=False),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index):
                obs = isolated()
                mutate(obs)
                with self.assertRaises(ValueError):
                    states.single_decision(obs, dict(kind='unit', unit=1001))

    def test_wrong_intended_unit_and_no_pending_unit_reject(self):
        for unit in (1002, 9999):
            with self.assertRaises(ValueError):
                states.single_decision(isolated(), dict(kind='unit', unit=unit))
        obs = isolated()
        obs['own']['units'][0]['moves'] = 0
        with self.assertRaises(ValueError):
            states.single_decision(obs, dict(kind='unit', unit=1001))

    def test_policy_is_the_only_pending_decision(self):
        obs = isolated()
        obs['own']['details']['units'][0]['activity'] = 1
        obs['mandatory'].update(policy=True, blocking_type=0)
        obs['own']['economy']['players'][0]['blocking_type'] = 0
        obs['choices']['policy_branches'] = ['POLICY_BRANCH_TRADITION', 'POLICY_BRANCH_LIBERTY']
        self.assertEqual(states.single_decision(obs, dict(kind='policy'))['needs_order'], [])
        obs['choices']['policy_branches'].pop()
        with self.assertRaisesRegex(ValueError, 'too few'):
            states.single_decision(obs, dict(kind='policy'))

    def test_idle_research_and_production_cannot_hide_behind_another_blocker(self):
        for kind in ('research', 'production'):
            with self.subTest(kind=kind):
                obs = isolated()
                city_obs = observation('city')
                city = city_obs['own']['cities'][0]
                obs['own']['cities'] = [city]
                economy = obs['own']['economy']['players'][0]
                economy['cities'] = city_obs['own']['economy']['players'][0]['cities']
                economy['cities'][0]['production_bank'] = []
                if kind == 'research':
                    economy['cities'][0]['production'].update(kind='building', id=25, type='BUILDING_MONUMENT',
                                                            progress100=0, cost=50)
                else:
                    economy['research'].update(id=1, type='TECH_POTTERY', progress100=0, cost=60)
                obs['choices']['production'] = city_obs['choices']['production']
                obs['choices']['research'] = city_obs['choices']['research']
                obs['own']['details']['cities'] = [dict(id=city['id'], food100=0, growth_threshold=20,
                                                       growth_turns=10, yields=[])]
                with self.assertRaisesRegex(ValueError, 'idle ' + kind):
                    states.single_decision(obs, dict(kind='unit', unit=1001))
                obs['own']['details']['units'][0]['activity'] = 1
                decision = dict(kind=kind)
                if kind == 'research':
                    obs['mandatory'].update(research=True, blocking_type=1)
                else:
                    decision['city'] = city['id']
                    obs['mandatory'].update(production=[city['id']], blocking_type=2)
                economy['blocking_type'] = obs['mandatory']['blocking_type']
                self.assertEqual(states.single_decision(obs, decision)['needs_order'], [])


class LibraryTests(unittest.TestCase):
    def test_every_published_state(self):
        files = sorted(states.LIBRARY.glob('*/meta.json'))
        self.assertTrue(files, 'no native states published; library qualification is NOT RUN')
        for meta_path in files:
            with self.subTest(state=meta_path.parent.name):
                meta = states.read(meta_path)
                obs = states.read(meta_path.parent / 'observation.json')
                check = states.single_decision(obs, meta['recipe']['decision'])
                self.assertEqual(check, meta['single_decision'])
                states.check_design(meta['name'], obs)
                for filename in states.FILES:
                    artifact = meta_path.parent / filename
                    if filename in meta.get('oversize', {}):
                        artifact = Path(meta['oversize'][filename])
                    else:
                        self.assertLessEqual(artifact.stat().st_size, 1024 * 1024)
                    self.assertEqual(states.digest(artifact), meta['hashes'][filename])
                self.assertEqual((meta_path.parent / 'rendered.txt').read_bytes(),
                                 llm_agent.render_observation(obs).encode())
                save = meta_path.parent / 'state.c5rt'
                if save.exists():
                    self.assertEqual(save.read_bytes()[:12], b'C5RTSAVE\x01\x00\x00\x00')


if __name__ == '__main__':
    unittest.main()
