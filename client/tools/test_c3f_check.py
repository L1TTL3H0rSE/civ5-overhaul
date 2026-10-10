"""Checks for C2-LOAD-25 profile filtering and C3f's fixed measurement wrapper."""
import unittest

from m1_profile import eligible_skin
from c3d_measure import definitions


class C3fChecks(unittest.TestCase):
    def test_selected_set_and_all_criteria(self):
        self.assertTrue(eligible_skin(dict(set='BaseGame', platform='Common'), 'Expansion2', 'PC'))
        self.assertTrue(eligible_skin(dict(set='Expansion2', platform='PC', name='Primary'),
                                     'Expansion2', 'PC', dict(name='Primary')))
        self.assertFalse(eligible_skin(dict(set='Expansion1', platform='Common'), 'Expansion2', 'PC'))
        self.assertFalse(eligible_skin(dict(set='Expansion2'), 'Expansion2', 'PC'))
        self.assertFalse(eligible_skin(dict(set='Expansion2', platform='Touch'), 'Expansion2', 'PC'))
        self.assertFalse(eligible_skin(dict(set='Expansion2', platform='PC'), 'Expansion2', 'PC', dict(name='Primary')))

    def test_fixed_regions_are_not_mutated(self):
        original = dict(comparison=dict(regions=[dict(name='a', rect=[1, 2, 3, 4], metrics={'max': 9})]),
                        detail_regions=[], diagnostic_label_regions=[])
        self.assertEqual(definitions(original), [dict(name='a', rect=[1, 2, 3, 4], kind='diagnostic')])
        self.assertIn('metrics', original['comparison']['regions'][0])


if __name__ == '__main__':
    unittest.main()
