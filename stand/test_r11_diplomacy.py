import copy
import json
from pathlib import Path
import unittest
from stand.bench import agent, run_episode
from stand.play.commands import parse
from stand.play.test_diplomacy import dialog


class BlankDiscussion(unittest.TestCase):
    def test_only_back_is_legal_and_b1_answers_before_inactive_check(self):
        obs=json.loads((Path(__file__).parent/'bench/states/s2_explorer/observation.json').read_text())
        obs['contacts']=[dict(player=1,team=1,at_war=False)]
        d=dialog(); d.update(state=12,options=[dict(id=0,text_key='TXT_KEY_BACK_BUTTON',text='Back')])
        obs['choices']['diplomacy']=[d]; obs['viewer']['can_issue_commands']=False
        answer=agent.decide(obs)['command']
        self.assertEqual(answer,parse('diplomacy_choice 1 0',obs,None)[1]['command'])
        self.assertEqual(run_episode.wire_command(answer,1,obs)['phase'],'diplomacy')
        trade=copy.deepcopy(obs);trade['choices']['diplomacy'][0]['state']=4
        self.assertEqual(agent.decide(trade)['command'],answer)
        with self.assertRaises(ValueError):parse('diplomacy_choice 1 1',trade,None)
        for state,ids in [(4,[1,2]),(12,[1,2]),(28,[0]),(13,[0])]:
            bad=copy.deepcopy(obs); bad['choices']['diplomacy'][0].update(state=state,options=[dict(id=i,text_key='TXT_KEY_BACK_BUTTON',text='Back') for i in ids])
            with self.subTest(state=state,ids=ids),self.assertRaises(ValueError):agent.validate_observation(bad)


if __name__=='__main__':unittest.main()
