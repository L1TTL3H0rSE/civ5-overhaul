import json
import unittest
from stand import test_choices
from stand.play.test_play import observation
from stand.play.commands import parse
from stand.bench import llm_agent,run_episode


def dialog():
    return dict(**{'from':1},state=28,message='Shall we declare friendship?',options=[
        dict(id=1,text_key='TXT_KEY_DIPLO_DISCUSS_YES_WORK_TOGETHER',text='Yes'),
        dict(id=2,text_key='TXT_KEY_DIPLO_DISCUSS_NO_GO_IT_ALONE',text='No')])


class Diplomacy(unittest.TestCase):
    def test_foreign_dialog_is_not_visible(self):
        values=test_choices.views_v2();state,audit,observations,promotions=values
        for viewer,obs in observations.items():
            obs['choices']['diplomacy']=[dialog()] if viewer==0 else []
            audit['viewers'][viewer]['choices']['diplomacy']=[dialog()] if viewer==0 else []
        test_choices.ChoiceTests().check(values)
        observations[1]['choices']['diplomacy']=[dialog()]
        with self.assertRaises(test_choices.run.Refused):test_choices.ChoiceTests().check(values)

    def test_only_real_buttons_while_turn_is_pending(self):
        obs=observation('city');obs['choices']['diplomacy']=[dialog()];obs['viewer']['can_issue_commands']=False
        cmd=parse('diplomacy_choice 1 2',obs,None)[1]['command']
        self.assertEqual(llm_agent.parse_response(json.dumps(dict(command=cmd,why='Decline')),obs)['command'],cmd)
        self.assertEqual(run_episode.wire_command(cmd,5,obs),dict(op='action',version=1,id=5,turn=obs['turn'],phase='diplomacy',player=0,unit=-1,type='diplomacy_choice',x=1,y=2,symbol='-'))
        for text in ('diplomacy_choice 1 3','diplomacy_choice 2 1','end_turn','save'):
            with self.subTest(text=text),self.assertRaises(ValueError):parse(text,obs,None)
