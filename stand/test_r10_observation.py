"""R10 additive display fields retain strict legacy and fog boundaries."""
import copy
import json
from pathlib import Path
import unittest

from stand.bench import agent
from stand.play.view import Names, render, select_default
from stand.test_observation import fake_observations


class RiverEdges(unittest.TestCase):
    def setUp(self):
        self.obs = json.loads((Path(__file__).parent / 'bench/states/s1_settler/observation.json').read_bytes())
        for plot in self.obs['plots']:
            if plot['current']:
                plot['current']['river_edges'] = dict(east=False, southeast=False, southwest=False)

    def test_renders_native_edge_names_and_accepts_legacy(self):
        selected = select_default(self.obs)
        plot = next(p for p in self.obs['plots'] if p['current'] and (p['x'], p['y']) == (2, 3))
        plot['current']['river_edges']['east'] = True
        agent.validate_observation(self.obs)
        self.assertIn('(2,3)=E', render(self.obs, selected, Names()))
        for p in self.obs['plots']:
            if p['current']:
                del p['current']['river_edges']
        agent.validate_observation(self.obs)

    def test_rejects_partial_invalid_and_hidden_edges(self):
        for mutation in ('partial', 'type', 'hidden'):
            obs = copy.deepcopy(self.obs)
            p = next(p for p in obs['plots'] if p['current'])
            if mutation == 'partial':
                del p['current']['river_edges']
            elif mutation == 'type':
                p['current']['river_edges']['east'] = 1
            else:
                p['visible'] = False
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                agent.validate_observation(obs)


class CitizenNeeds(unittest.TestCase):
    def setUp(self):
        self.obs = json.loads((Path(__file__).parent / 'bench/states/s6_unhappiness/observation.json').read_bytes())
        cities = [dict.fromkeys(agent.CITY_NEEDS, 0) for c in self.obs['own']['cities']]
        for row, city in zip(cities, self.obs['own']['cities']):
            row.update(city=city['id'], total=5, local_happiness=3, distress=4, poverty=4)
        self.obs['own']['details']['economy']['citizen_needs'] = dict(
            happiness=3 * len(cities), unhappiness=5 * len(cities), raw_ratio_percent=30, cities=cities)

    def test_native_total_need_not_equal_uncapped_components(self):
        agent.validate_observation(self.obs)
        text = render(self.obs, select_default(self.obs), Names())
        self.assertIn('citizen needs happiness=', text)
        self.assertIn('distress=4', text)

    def test_v1_cannot_accept_v2_display_details(self):
        obs = fake_observations()[2][0]
        agent.validate_observation(obs)
        obs['own']['details'] = self.obs['own']['details']
        with self.assertRaises(ValueError):
            agent.validate_observation(obs)

    def test_rejects_forged_totals_foreign_city_and_missing_components(self):
        for mutation in ('total', 'foreign', 'component', 'ratio'):
            obs = copy.deepcopy(self.obs)
            needs = obs['own']['details']['economy']['citizen_needs']
            if mutation == 'total':
                needs['unhappiness'] += 1
            elif mutation == 'foreign':
                needs['cities'][0]['city'] += 1
            elif mutation == 'component':
                del needs['cities'][0]['occupation']
            else:
                needs['raw_ratio_percent'] += 1
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                agent.validate_observation(obs)


if __name__ == '__main__':
    unittest.main()
