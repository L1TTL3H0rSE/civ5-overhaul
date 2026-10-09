import unittest
import test_observation as observation
import test_interactive as interactive

DIALOG="obs['contacts']=[dict(player=1-viewer,team=1-viewer,at_war=False)]; obs['choices']['diplomacy']=[{'from':1-viewer,'state':28,'message':'Friendship?', 'options':[dict(id=1,text_key='TXT_KEY_YES',text='Yes'),dict(id=2,text_key='TXT_KEY_NO',text='No')]}]"


class DiplomacyObservations(unittest.TestCase):
    setUp=observation.ObservationTests.setUp
    invoke=observation.ObservationTests.invoke
    passed=observation.ObservationTests.passed
    refused=observation.ObservationTests.refused
    flags=['--mode','new','--observe-players','0,1','--observation-version','2']

    def test_native_dialog_shape(self):
        self.passed(self.invoke(flags=self.flags,condition='True',mutation=DIALOG))

    def test_foreign_unmet_and_wrong_buttons_refuse(self):
        for mutation in ("obs['choices']['diplomacy']*=2", "obs['choices']['diplomacy'][0]['from']=63",
                         "obs['choices']['diplomacy'][0]['options'][1]['id']=3", "obs['choices']['diplomacy'][0]['state']=29"):
            with self.subTest(mutation=mutation):self.refused(self.invoke(flags=self.flags,condition='True',mutation=DIALOG+'; '+mutation))


class PendingTurnGuards(unittest.TestCase):
    setUp=interactive.InteractiveTests.setUp
    start=interactive.InteractiveTests.start
    send=interactive.InteractiveTests.send
    reply=interactive.InteractiveTests.reply
    finish=interactive.InteractiveTests.finish

    def test_pending_is_not_a_way_to_bypass_turn_or_mission_checks(self):
        mutation="    global phase\n    if seq>0: phase='diplomacy'; status='pending'"
        for kind,params,reason in [('end_turn',{},'invalid suspended end_turn'),('move',dict(unit=1002,x=4,y=4),'invalid response phase')]:
            with self.subTest(kind=kind):
                run=self.start(mutation=mutation,flags=['--observe-players','0,1','--observation-version','2'])
                self.reply(run)
                self.send(run,interactive.action(1,kind,phase='human_active',symbol='-',**params))
                record=self.finish(run,2)
                self.assertIn(reason,record['error'])

    def test_rejection_cannot_change_phase_into_a_dialogue(self):
        run=self.start(mutation="    global phase\n    if seq>0: phase='diplomacy'; status='rejected'; error='not applicable'",flags=['--observe-players','0,1','--observation-version','2'])
        self.reply(run)
        self.send(run,interactive.action(1,'end_turn',phase='human_active',symbol='-'))
        self.assertIn('initial end_turn rejection cannot enter',self.finish(run,2)['error'])


if __name__=='__main__':unittest.main()
