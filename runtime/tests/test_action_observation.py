"""New legal-list boundaries over an unchanged fake-host file; no engine success claim."""
import unittest
import test_observation as observation
import test_state_guard as guards

PROMOTIONS = "obs['choices']['promotions']=[dict(unit=u['id'],promotions=['PROMOTION_SHOCK_2']) for u in obs['own']['units']]"


class ActionObservations(unittest.TestCase):
    setUp = observation.ObservationTests.setUp
    invoke = observation.ObservationTests.invoke
    passed = observation.ObservationTests.passed
    refused = observation.ObservationTests.refused
    flags = ['--mode', 'new', '--observe-players', '0,1', '--observation-version', '2']

    def test_complete_own_promotion_choices(self):
        self.passed(self.invoke(flags=self.flags, condition='True', mutation=PROMOTIONS))

    def test_missing_foreign_duplicate_and_bad_promotion_lists_reject(self):
        for mutation in ("obs['choices']['promotions']=[]", "obs['choices']['promotions'][0]['unit']=99999",
                         "obs['choices']['promotions']+=obs['choices']['promotions'][:1]",
                         "obs['choices']['promotions'][0]['promotions']=['TECH_POTTERY']"):
            with self.subTest(mutation=mutation):
                self.refused(self.invoke(flags=self.flags, mutation=PROMOTIONS+'; '+mutation))


class CityHealthComponents(unittest.TestCase):
    setUp = guards.StateGuardTests.setUp
    command = guards.StateGuardTests.command
    invoke = guards.StateGuardTests.invoke
    passed = guards.StateGuardTests.passed
    refused = guards.StateGuardTests.refused

    def test_native_hp_components_require_exact_sum_and_nonnegative_values(self):
        owner = "data['diagnostics']['city_health']['cities'][0]"
        self.passed('components', fault='city_second', condition='True',
                    mutation=f"{owner}['max_hp_components']=[{owner}['max_hp'],0,0]")
        for name, values in [('sum', '[1,0,0]'), ('negative', '[-1,0,0]'), ('missing', '[1,0]'),
                             ('overflow', '[9223372036854775807,9223372036854775807,0]')]:
            with self.subTest(name=name):
                self.refused(name, fault='city_second', condition='True',
                             mutation=f"{owner}['max_hp_components']={values}", sent=0, reason='city HP')


if __name__ == '__main__': unittest.main()
