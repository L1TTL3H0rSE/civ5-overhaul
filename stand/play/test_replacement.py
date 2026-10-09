"""Replacement client and audit boundary checks; native measurements are recorded separately."""
import copy
import unittest
from stand.play.commands import parse
from stand.play.test_play import observation
from stand import run


class Replacement(unittest.TestCase):
    def test_observed_retention_enables_legal_replacement(self):
        obs = observation('city')
        player = obs['own']['economy']['players'][0]
        player['research']['id'] = 1
        player['research_bank'] = []
        self.assertEqual(parse('research 1', obs, None)[1]['command']['type'], 'research')
        city = player['cities'][0]
        city['production']['kind'] = 'unit'
        city['production_bank'] = []
        self.assertEqual(parse(f"production {city['id']} 1", obs, None)[1]['command']['type'], 'production')
        with self.assertRaisesRegex(ValueError, 'legal choices'):
            parse('research TECH_NONEXISTENT', obs, None)

    def test_retained_progress_requires_exact_identity_and_amount(self):
        selection = dict(id=1, type='TECH_POTTERY', progress100=1268, cost=63)
        rows = [{k: selection[k] for k in ('id', 'type', 'progress100')}]
        run.validate_progress_bank(rows, ('TECH_',), selection)
        for mutation in ('lost', 'wrong_id', 'duplicate', 'missing', 'extra'):
            with self.subTest(mutation=mutation):
                bad = copy.deepcopy(rows)
                if mutation == 'lost': bad[0]['progress100'] -= 1
                if mutation == 'wrong_id': bad[0]['id'] += 1
                if mutation == 'duplicate': bad += bad
                if mutation == 'missing': bad = []
                if mutation == 'extra': bad[0]['private'] = 1
                with self.assertRaises(run.Refused):
                    run.validate_progress_bank(bad, ('TECH_',), selection)
