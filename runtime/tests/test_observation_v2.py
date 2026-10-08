"""Version negotiation and strict choices boundary; fake host only."""
import unittest

import test_session as session
import test_observation as observation


class ObservationV2Tests(unittest.TestCase):
    setUp = observation.ObservationTests.setUp
    invoke = observation.ObservationTests.invoke
    passed = observation.ObservationTests.passed
    refused = observation.ObservationTests.refused
    flags = ['--mode', 'new', '--observe-players', '0,1', '--observation-version', '2']

    def test_v2_choices_and_all_viewers(self):
        self.passed(self.invoke(session.CITY_ACTIONS, flags=self.flags))

    def test_version_is_explicit_and_cannot_downgrade(self):
        self.refused(self.invoke(flags=self.flags, mutation="obs['version'] = 1"))
        self.refused(self.invoke(mutation="obs['choices'] = None"))
        for flags in (self.flags[:-1] + ['3'], self.flags + ['--observation-version', '2']):
            self.refused(self.invoke(flags=flags))

    def test_choices_are_required_typed_unique_and_own(self):
        for mutation in ("del obs['choices']", "del obs['mandatory']", "obs['choices']['research'] = None",
                         "obs['choices']['research'] *= 2", "obs['choices']['research'] = ['SECRET']",
                         "obs['choices']['policies'] = [42]", "obs['choices']['rng'] = 1",
                         "obs['mandatory']['production'] = [99]", "obs['mandatory']['policy'] = True",
                         "obs['choices']['production'] = [dict(city=99,buildings=[],units=[],projects=[],processes=[])]"):
            with self.subTest(mutation=mutation):
                self.refused(self.invoke(flags=self.flags, mutation=mutation))

    def test_checkpoint_retains_choices_for_each_viewer(self):
        self.refused(self.invoke(flags=self.flags, condition='seq == 1 and viewer == 1',
                                mutation="obs['choices']['research'] = []"), 1)


if __name__ == '__main__':
    unittest.main()
