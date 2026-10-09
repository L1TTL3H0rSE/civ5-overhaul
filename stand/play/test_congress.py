import json
import unittest
from stand import test_choices
from stand.play.test_play import observation
from stand.play.commands import parse
from stand.bench import llm_agent


def league():
    return dict(id=0, remaining=1, can_propose=True, options=[dict(id=3, choice=1,
        enact=True, type='RESOLUTION_TEST', description='Resolution', choice_text='Target', help='Effect')])


class Congress(unittest.TestCase):
    def test_proposals_are_filtered_by_native_legality_and_viewer(self):
        values = test_choices.views_v2(); state, audit, observations, promotions = values
        for viewer, obs in observations.items():
            obs['choices']['congress'] = [league()] if viewer == 0 else []
            audit['viewers'][viewer]['choices']['congress'] = [league()] if viewer == 0 else []
        audit['viewers'][0]['choices']['congress'][0]['options'][0]['allowed'] = True
        test_choices.ChoiceTests().check(values)
        audit['viewers'][0]['choices']['congress'][0]['options'][0]['allowed'] = False
        with self.assertRaises(test_choices.run.Refused): test_choices.ChoiceTests().check(values)
        audit['viewers'][0]['choices']['congress'][0]['options'][0]['allowed'] = True
        observations[1]['choices']['congress'] = [league()]
        with self.assertRaises(test_choices.run.Refused): test_choices.ChoiceTests().check(values)

    def test_client_enact_and_repeal_only_observed_options(self):
        obs=observation('city');obs['choices']['congress']=[league()]
        cmd=parse('league_enact 3 1',obs,None)[1]['command']
        self.assertEqual(cmd,dict(type='league_enact',unit=-1,params=dict(resolution=3,choice=1)))
        self.assertEqual(llm_agent.parse_response(json.dumps(dict(command=cmd,why='Required proposal')),obs)['command'],cmd)
        with self.assertRaises(ValueError): parse('league_enact 3 2',obs,None)
        with self.assertRaises(ValueError): parse('league_repeal 3',obs,None)
        obs['choices']['congress'][0]['options'][0]['choice'] = -1
        cmd=parse('league_enact 3 -1',obs,None)[1]['command']
        self.assertEqual(llm_agent.parse_response(json.dumps(dict(command=cmd,why='No target required')),obs)['command'],cmd)
        obs['choices']['congress'][0]['options'][0].update(enact=False,choice=-1)
        cmd=parse('league_repeal 3',obs,None)[1]['command']
        self.assertEqual(test_choices.run.action_text([dict(cmd,seq=1,turn=253,phase='human_active',player=0)]),'1 253 human_active 0 -1 league_repeal 3 -1 -\n')
