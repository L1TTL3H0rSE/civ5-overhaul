"""Additive event records remain strictly typed; the historical fake host is unchanged."""
import unittest
import test_observation as observation

EVENT = "obs['choices']['events']=[dict(id=0,type='PLAYER_EVENT_COMET',description_key='TXT_KEY_EVENT',description='Comet',help_key=None,help=None,options=[dict(id=1,type='PLAYER_EVENT_COMET_CHOICE_1',description_key='TXT_KEY_CHOICE',description='Good omen',help_key=None,help=None)])]"


class EventObservations(unittest.TestCase):
    setUp = observation.ObservationTests.setUp
    invoke = observation.ObservationTests.invoke
    passed = observation.ObservationTests.passed
    refused = observation.ObservationTests.refused
    flags = ['--mode', 'new', '--observe-players', '0,1', '--observation-version', '2']

    def test_native_event_shape_and_nullable_database_text(self):
        self.passed(self.invoke(flags=self.flags, condition='True', mutation=EVENT))

    def test_event_ids_text_and_exact_keys_are_checked(self):
        for mutation in (
            "obs['choices']['events']*=2",
            "obs['choices']['events'][0]['options']*=2",
            "obs['choices']['events'][0]['id']=-1",
            "obs['choices']['events'][0]['description']=False",
            "obs['choices']['events'][0]['extra']=0",
            "del obs['choices']['events'][0]['help']",
        ):
            with self.subTest(mutation=mutation):
                self.refused(self.invoke(flags=self.flags, condition='True', mutation=EVENT+'; '+mutation))


if __name__ == '__main__': unittest.main()
