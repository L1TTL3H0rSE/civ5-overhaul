"""Owner-game guard failures keep FAIL and let native EOF teardown exit itself."""
import unittest
import test_interactive as interactive


class OwnerCleanup(unittest.TestCase):
    setUp=interactive.InteractiveTests.setUp
    start=interactive.InteractiveTests.start
    reply=interactive.InteractiveTests.reply
    send=interactive.InteractiveTests.send
    finish=interactive.InteractiveTests.finish

    def test_changed_rejection_still_fails_without_terminating_child(self):
        run=self.start(fault='rejected',flags=['--observe-players','0,1','--profile','owner-game'],
            mutation="    if seq>0: data['players'][0]['units'][0]['moves']-=1")
        self.reply(run)
        self.send(run,interactive.action(1,'move',phase='human_active',unit=1002,x=4,y=4,symbol='-'))
        record=self.finish(run,2)
        self.assertIn('snapshot changed',record['error'])
        self.assertEqual(record['host_exit_code'],2)  # fake host exits 2 on EOF; TerminateProcess exits 1


if __name__=='__main__':unittest.main()
