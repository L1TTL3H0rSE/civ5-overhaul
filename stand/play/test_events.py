"""Event IDs, legality filtering, terminal controls and deterministic mandatory choice."""
import json
import unittest
from stand import test_choices
views_v2=test_choices.views_v2
run=test_choices.run
from stand.play.test_play import observation
from stand.play.commands import parse
from stand.bench import agent, llm_agent


def event():
    text = dict(id=7, type='PLAYER_EVENT_TEST', description_key='TXT_KEY_EVENT', description='Event title',
                help_key='TXT_KEY_EVENT_HELP', help='Event help')
    return dict(text, options=[dict(text, id=19, type='PLAYER_EVENT_CHOICE_TEST')])


class Events(unittest.TestCase):
    def test_fog_filter_rejects_foreign_or_illegal_event_option(self):
        values = views_v2()
        state, audit, observations, promotions = values
        for viewer, obs in observations.items():
            obs['choices']['events'] = [event()] if viewer == 0 else []
            audit['viewers'][viewer]['choices']['events'] = [dict(event(), active=viewer == 0,
                options=[dict(event()['options'][0], allowed=viewer == 0)])]
        test_choices.ChoiceTests().check(values)
        observations[1]['choices']['events'] = [event()]
        with self.assertRaises(run.Refused): test_choices.ChoiceTests().check(values)
        observations[1]['choices']['events'] = []
        audit['viewers'][0]['choices']['events'][0]['options'][0]['allowed'] = False
        with self.assertRaises(run.Refused): test_choices.ChoiceTests().check(values)

    def test_client_ids_and_flat_llm_schema(self):
        obs = observation('city'); obs['choices']['events'] = [event()]
        result = parse('event_choice 7 19', obs, None)[1]['command']
        self.assertEqual(result, dict(type='event_choice', unit=-1, params=dict(event=7, choice=19)))
        with self.assertRaises(ValueError): parse('event_choice 7 20', obs, None)
        with self.assertRaises(ValueError): parse('event_choice 8 19', obs, None)
        self.assertEqual(run.action_text([dict(result, seq=1, turn=5, phase='human_active', player=0)]),
                         '1 5 human_active 0 -1 event_choice 7 19 -\n')
        response = json.dumps(dict(command=result, why='Mandatory event'))
        self.assertEqual(llm_agent.parse_response(response, obs)['command'], result)
        self.assertNotIn('oneOf', json.dumps(llm_agent.command_schema()))

    def test_b1_only_first_listed_mandatory_option(self):
        obs = observation('city')
        # Extend the preserved historical view with the additive current fields.
        for p in obs['own']['economy']['players']:
            p.update(research_bank=[], project_counts=[]); p['policies']['finishers'] = []
            for c in p['cities']: c['production_bank'] = []
        obs['choices']['promotions'] = [dict(unit=u['id'], promotions=[]) for u in obs['own']['units']]
        obs['choices']['events'] = [event()]
        obs['choices']['events'][0]['options'].append(dict(event()['options'][0], id=3))
        obs['mandatory'].update(research=False, production=[], policy=False, blocking_type=26)
        obs['own']['economy']['players'][0]['blocking_type'] = 26
        # The H1 view predates details; use the current detailed view in the actual native qualification.
        from unittest.mock import patch
        with patch.object(agent, 'validate_observation'):
            self.assertEqual(agent.decide(obs)['command'], dict(type='event_choice', unit=-1, params=dict(event=7, choice=19)))
            obs['mandatory']['blocking_type'] = 28
            obs['own']['economy']['players'][0]['blocking_type'] = 28
            self.assertIsNone(agent.decide(obs)['command'])
