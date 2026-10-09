"""R10 additive display fields retain strict legacy and fog boundaries."""
import copy
import json
from pathlib import Path
import unittest

from stand.bench import agent
from stand.play.view import Names, render, select_default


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


if __name__ == '__main__':
    unittest.main()
