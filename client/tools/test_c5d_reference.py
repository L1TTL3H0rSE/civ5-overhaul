"""Bound the standalone reference to the recorded M3 commands; no native load."""
import unittest

from c5d_reference import canonical_submission


class CanonicalSubmissionTest(unittest.TestCase):
    def test_recorded_commands(self):
        for request in (
            '1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -',
            '1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -',
            '1 4 129 human_active 0 -1 notification_dismiss 324 -1 -',
            '1 5 129 human_active 0 -1 notification_activate 324 -1 -',
            '1 6 129 human_active 0 1174 production_push 1 4 BUILDING_LIBRARY',
            *(f'1 7 129 human_active 0 {unit} fortify -1 -1 -' for unit in (1002, 1003, 1758)),
        ):
            with self.subTest(request=request):
                self.assertTrue(canonical_submission(request))

    def test_unexpected_action_is_not_defaulted(self):
        for request in (
            '1 2 128 diplomacy 0 -1 diplomacy_choice 9 1 -',
            '1 2 128 diplomacy 0 -1 diplomacy_choice 10 0 -',
            '1 3 128 diplomacy 0 -1 diplomacy_choice 16 2 -',
            '1 6 129 human_active 0 1174 production_push 1 0 BUILDING_LIBRARY',
            '1 7 129 human_active 0 9999 fortify -1 -1 -',
            '1 7 130 human_active 0 1002 fortify -1 -1 -',
            '1 7 129 human_active 0 1002 sleep -1 -1 -',
            '2 7 129 human_active 0 1002 fortify -1 -1 -',
            '',
        ):
            with self.subTest(request=request):
                self.assertFalse(canonical_submission(request))


if __name__ == '__main__':
    unittest.main()
