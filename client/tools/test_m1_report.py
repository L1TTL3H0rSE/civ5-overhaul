import unittest

from m1_report import compare_labels


class DiagnosticComparisonTests(unittest.TestCase):
    def test_old_labels_remain_when_zero_and_new_frontier_is_separate(self):
        table, new = compare_labels([{'api': 'old', 'occurrences': 3}, {'api': 'cascade', 'occurrences': 2}],
            [{'api': 'cascade', 'context': 'hidden', 'reason': 'include failed'},
             {'api': 'next', 'context': 'hidden', 'reason': 'UNKNOWN'}])
        self.assertEqual([0, 1], [row['after'] for row in table])
        self.assertEqual([-3, -1], [row['delta'] for row in table])
        self.assertEqual([{'api': 'next', 'count': 1, 'contexts': ['hidden'], 'reasons': ['UNKNOWN']}], new)
        with self.assertRaises(ValueError):
            compare_labels([{'api': 'same', 'occurrences': 1}] * 2, [])


if __name__ == '__main__':
    unittest.main()
