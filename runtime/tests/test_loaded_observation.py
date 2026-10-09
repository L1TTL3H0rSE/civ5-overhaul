"""Loaded v2 negotiation, retaining the historical v1 refusal and strict DTO checks."""
import unittest
import test_observation as observation


class LoadedObservationTests(unittest.TestCase):
    setUp = observation.ObservationTests.setUp
    invoke = observation.ObservationTests.invoke
    passed = observation.ObservationTests.passed
    refused = observation.ObservationTests.refused
    flags = ['--mode', 'load', '--observe-players', '0,1', '--observation-version', '2']

    def test_load_v2_retains_both_views_and_guards(self):
        self.passed(self.invoke(flags=self.flags))
        self.refused(self.invoke(flags=self.flags, mutation="obs['own']['economy']['players'][0]['id'] = 9"))
        self.refused(self.invoke(flags=self.flags, mutation="obs['plots'][0]['current'] = None"))
        self.refused(self.invoke(flags=self.flags[:-2]))


if __name__ == '__main__':
    unittest.main()
