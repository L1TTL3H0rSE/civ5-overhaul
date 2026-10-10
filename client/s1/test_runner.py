import unittest
from run_vectors import compare


class ComparisonTests(unittest.TestCase):
    def test_tolerance_and_exact_fields(self):
        self.assertEqual(compare({'point':[1.00001], 'count':3},
                                 {'point':[1.0], 'count':3, 'absolute_tolerance':0.00002})[0], [])
        self.assertTrue(compare({'count':3.01}, {'count':3, 'absolute_tolerance':1})[0])
        self.assertTrue(compare({'x':float('nan')}, {'x':1.0, 'absolute_tolerance':1})[0])
        self.assertTrue(compare({'x':True}, {'x':1})[0])
        self.assertTrue(compare({'x':[]}, {'x':[1]})[0])
        self.assertTrue(compare({}, {'x':None})[0])

    def test_pose_tolerances(self):
        e = dict(world_matrices=[1.0], vertex0=[1.0], pelvis_translation=[1.0],
                 channel_absolute_tolerance=2e-5, matrix_absolute_tolerance=2e-4,
                 skinned_position_absolute_tolerance=0.002)
        self.assertEqual(compare(dict(world_matrices=[1.0001], vertex0=[1.001], pelvis_translation=[1.00001]), e)[0], [])
        self.assertTrue(compare(dict(world_matrices=[1.001], vertex0=[1.001], pelvis_translation=[1.00001]), e)[0])


if __name__ == '__main__':
    unittest.main()
