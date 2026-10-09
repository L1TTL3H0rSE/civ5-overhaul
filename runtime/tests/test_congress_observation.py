import unittest
import test_observation as observation

LEAGUE="obs['choices']['congress']=[dict(id=0,remaining=1,can_propose=True,options=[dict(id=3,choice=1,enact=True,type='RESOLUTION_TEST',description='Resolution',choice_text='Target',help='Effect')])]"


class CongressObservations(unittest.TestCase):
    setUp=observation.ObservationTests.setUp
    invoke=observation.ObservationTests.invoke
    passed=observation.ObservationTests.passed
    refused=observation.ObservationTests.refused
    flags=['--mode','new','--observe-players','0,1','--observation-version','2']

    def test_native_proposal_shape_and_actual_zero_budget(self):
        self.passed(self.invoke(flags=self.flags,condition='True',mutation=LEAGUE))
        self.passed(self.invoke(flags=self.flags,condition='True',mutation=LEAGUE+"; obs['choices']['congress'][0].update(remaining=0,can_propose=False,options=[])"))

    def test_duplicate_and_invalid_choices_refuse(self):
        for mutation in ("obs['choices']['congress']*=2", "obs['choices']['congress'][0]['options']*=2",
                         "obs['choices']['congress'][0]['remaining']=-1", "obs['choices']['congress'][0]['can_propose']=False"):
            with self.subTest(mutation=mutation):
                self.refused(self.invoke(flags=self.flags,condition='True',mutation=LEAGUE+'; '+mutation))


if __name__=='__main__':unittest.main()
