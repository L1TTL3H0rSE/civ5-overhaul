"""R5 display DTO guards over the unchanged fake-host fixture."""
import unittest
import test_observation as observation

DETAILS = """obs['own']['details'] = dict(version=1,player=viewer,economy=dict(treasury100=100,gross_income100=100,expenses=0,net_income100=100,happiness=5,unhappiness=2,excess_happiness=3),units=[dict(id=u['id'],activity=0,automated=False,mission=None) for u in obs['own']['units']],cities=[dict(id=c['id'],food100=0,growth_threshold=20,growth_turns=4,yields=[dict(type='YIELD_FOOD',rate100=200)]) for c in obs['own']['cities']]); [p['current'].update(symbols=dict(terrain='TERRAIN_TEST',feature='FEATURE_TEST' if p['current']['feature']>=0 else None,resource='RESOURCE_TEST' if p['current']['resource']>=0 else None,improvement='IMPROVEMENT_TEST' if p['improvement']>=0 else None)) for p in obs['plots'] if p['current'] is not None]"""


class DisplayObservationTests(unittest.TestCase):
    setUp = observation.ObservationTests.setUp
    invoke = observation.ObservationTests.invoke
    passed = observation.ObservationTests.passed
    refused = observation.ObservationTests.refused
    flags = ['--mode', 'load', '--observe-players', '0,1', '--observation-version', '2']

    def test_typed_own_details_and_visible_symbols(self):
        self.passed(self.invoke(flags=self.flags, condition='True', mutation=DETAILS))

    def test_foreign_missing_and_private_details_reject(self):
        for mutation in ("obs['own']['details']['player']=99", "obs['own']['details']['units']=[]",
                         "obs['own']['details']['economy']['rng']=42", "del obs['own']['details']['units'][0]['mission']",
                         "obs['plots'][0]['current']['symbols']['resource']='RESOURCE_IRON'"):
            with self.subTest(mutation=mutation):
                self.refused(self.invoke(flags=self.flags, mutation=DETAILS + '; ' + mutation))


if __name__ == '__main__':
    unittest.main()
