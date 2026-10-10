import unittest
from test_diplomacy_observation import DiplomacyObservations, DIALOG


class BackObservation(unittest.TestCase):
    setUp=DiplomacyObservations.setUp
    invoke=DiplomacyObservations.invoke
    passed=DiplomacyObservations.passed
    refused=DiplomacyObservations.refused
    flags=DiplomacyObservations.flags

    def test_back_only_for_blank_discussion(self):
        blank=DIALOG+"; obs['choices']['diplomacy'][0].update(state=12,options=[dict(id=0,text_key='TXT_KEY_BACK_BUTTON',text='Back')])"
        self.passed(self.invoke(flags=self.flags,condition='True',mutation=blank))
        self.passed(self.invoke(flags=self.flags,condition='True',mutation=blank+"; obs['choices']['diplomacy'][0]['state']=4"))
        warning=blank+"; obs['choices']['diplomacy'][0].update(state=13,options=[dict(id=1,text_key='TXT_KEY_DIPLO_DISCUSS_MESSAGE_SORRY',text='Sorry')])"
        self.passed(self.invoke(flags=self.flags,condition='True',mutation=warning))
        self.refused(self.invoke(flags=self.flags,condition='True',mutation=warning+"; obs['choices']['diplomacy'][0]['options'][0]['id']=2"))
        for mutation in ("['state']=13", "['state']=28", "['options'][0]['id']=1"):
            with self.subTest(mutation=mutation):self.refused(self.invoke(flags=self.flags,condition='True',mutation=blank+"; obs['choices']['diplomacy'][0]"+mutation))


if __name__=='__main__':unittest.main()
