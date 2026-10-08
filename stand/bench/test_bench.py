"""Pure tests: never launches Rust, the host, or Civilization V."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from stand.bench import agent
from stand.bench import run_episode as runner


def observation():
    return dict(version=1, turn=0, viewer=dict(player=0, team=0, can_issue_commands=True),
        map=dict(width=16, height=10), own=dict(units=[dict(id=1001, type='UNIT_SETTLER', x=3, y=3,
            moves=120, damage=0, max_hp=100, experience100=0, level=1, promotion_ready=False, promotions=[])],
            cities=[], economy=dict(version=1, players=[dict(id=0, blocking_type=-1,
                research=dict(id=-1, type=None, progress100=None, cost=None), known_techs=['TECH_AGRICULTURE'],
                policies=dict(version=1, culture100=0, next_cost=25, free=0, owned=[], branches=[]), cities=[])])),
        contacts=[], plots=[dict(x=3, y=3, visible=True, owner=-1, improvement=-1, route=-1,
            current=dict(plot_type=2, terrain=0, feature=-1, resource=-1,
                         improvement_pillaged=False, route_pillaged=False))], visible_units=[], visible_cities=[])


def with_city(obs):
    city = dict(id=8192, x=3, y=3, name='Capital', pop=1, damage=0, max_hp=200)
    obs['own']['cities'] = [city]
    obs['own']['units'] = []
    obs['own']['economy']['players'][0]['cities'] = [dict(id=8192, x=3, y=3, owner=0,
        production=dict(kind='none', id=-1, type=None, cost=None, progress100=None), built_buildings=[])]
    return obs


class Decisions(unittest.TestCase):
    def test_found_uses_observed_settler_id_and_does_not_mutate_input(self):
        obs = observation()
        obs['own']['units'][0]['id'] = 321
        before = copy.deepcopy(obs)
        self.assertEqual(agent.decide(obs)['command'], dict(type='found', unit=321, params={}))
        self.assertEqual(obs, before)

    def test_research_and_production_are_not_invented(self):
        obs = with_city(observation())
        result = agent.decide(obs)
        self.assertIsNone(result['command'])
        self.assertIn('research choices absent', result['reason'])
        self.assertIn('production choices absent', result['reason'])
        obs['own']['economy']['players'][0]['research'] = dict(id=4, type='TECH_POTTERY', cost=50, progress100=1)
        self.assertIn('production choices absent', agent.decide(obs)['reason'])

    def test_policy_is_lexicographic_observed_unowned_affordable_branch(self):
        obs = with_city(observation())
        economy = obs['own']['economy']['players'][0]
        economy['blocking_type'] = 0
        economy['policies'].update(free=1, branches=[
            dict(id=3, type='POLICY_BRANCH_TRADITION', opener='POLICY_TRADITION', unlocked=False),
            dict(id=4, type='POLICY_BRANCH_HONOR', opener='POLICY_HONOR', unlocked=False)])
        self.assertEqual(agent.decide(obs)['command']['params']['branch'], 'POLICY_BRANCH_HONOR')
        economy['policies']['free'] = 0
        self.assertIsNone(agent.decide(obs)['command'])

    def test_explore_only_adjacent_current_visible_land(self):
        obs = observation()
        obs['own']['units'][0]['type'] = 'UNIT_PATHFINDER'
        for x, y, visible, terrain in [(4, 3, True, 2), (3, 4, False, 2), (4, 4, True, 3), (12, 6, True, 2)]:
            plot = copy.deepcopy(obs['plots'][0])
            plot.update(x=x, y=y, visible=visible)
            plot['current']['plot_type'] = terrain
            if not visible:
                plot['current'] = None
            obs['plots'].append(plot)
        self.assertEqual(agent.decide(obs)['command'], dict(type='move', unit=1001, params=dict(x=4, y=3)))
        obs['plots'][1]['current']['plot_type'] = 3
        self.assertEqual(agent.decide(obs)['command']['type'], 'skip')

    def test_even_and_odd_hex_rows(self):
        self.assertTrue(agent.adjacent(dict(x=3, y=3), dict(x=4, y=4)))
        self.assertFalse(agent.adjacent(dict(x=3, y=2), dict(x=4, y=3)))
        self.assertTrue(agent.adjacent(dict(x=3, y=2), dict(x=2, y=3)))

    def test_end_turn_requires_no_mandatory_choice(self):
        obs = observation()
        obs['own']['units'][0]['moves'] = 0
        self.assertEqual(agent.decide(obs)['command']['type'], 'end_turn')
        obs['own']['economy']['players'][0]['blocking_type'] = 9
        self.assertIsNone(agent.decide(obs)['command'])

    def test_inactive_is_not_guessed_to_be_defeat(self):
        obs = observation()
        obs['viewer']['can_issue_commands'] = False
        response = agent.decide(obs)
        self.assertIsNone(response['command'])
        self.assertIn('no terminal status', response['reason'])


class Boundary(unittest.TestCase):
    def test_actual_process_gets_only_exact_observation_and_constant_schemas(self):
        obs = observation()
        response, payload = runner.call_agent(obs)
        request = json.loads(payload)
        self.assertEqual(set(request), {'observation', 'allowed_commands'})
        self.assertEqual(request['observation'], obs)
        self.assertEqual(request['allowed_commands'], agent.COMMANDS)
        self.assertEqual(response, agent.decide(obs))

    def test_unknown_fields_at_every_object_depth_never_reach_process(self):
        def objects(value):
            if isinstance(value, dict):
                yield value
                for child in value.values():
                    yield from objects(child)
            elif isinstance(value, list):
                for child in value:
                    yield from objects(child)
        obs = with_city(observation())
        for obj in list(objects(obs)):
            for forbidden in ('snap_initial', 'diagnostics', 'rng', 'audit', 'foreign_ids', 'foreign_coords'):
                obj[forbidden] = {'secret': 938491}
                with self.subTest(key=forbidden), patch.object(runner.subprocess, 'run') as launch:
                    with self.assertRaises(ValueError):
                        runner.call_agent(obs)
                    launch.assert_not_called()
                del obj[forbidden]

    def test_wrong_player_foreign_economy_and_hidden_entities_blocked(self):
        for mutation in ('viewer', 'economy', 'city_owner', 'hidden_unit', 'fog_current'):
            obs = with_city(observation())
            if mutation == 'viewer':
                obs['viewer']['player'] = 1
            elif mutation == 'economy':
                obs['own']['economy']['players'].append(copy.deepcopy(obs['own']['economy']['players'][0]))
            elif mutation == 'city_owner':
                obs['own']['economy']['players'][0]['cities'][0]['owner'] = 1
            elif mutation == 'hidden_unit':
                obs['visible_units'] = [dict(id=999, owner=None, type='UNIT_WARRIOR', x=12, y=6, damage=0, max_hp=100)]
            else:
                obs['plots'][0]['visible'] = False
            with self.subTest(mutation=mutation), patch.object(runner.subprocess, 'run') as launch:
                with self.assertRaises(ValueError):
                    runner.call_agent(obs)
                launch.assert_not_called()

    def test_missing_nullable_and_wrong_scalar_types(self):
        obs = observation()
        del obs['plots'][0]['current']['resource']
        with self.assertRaises(ValueError):
            agent.request_bytes(obs)
        obs = observation()
        obs['viewer']['player'] = False
        with self.assertRaises(ValueError):
            agent.request_bytes(obs)

    def test_schema_cannot_smuggle_options_or_diagnostics(self):
        payload = json.loads(agent.request_bytes(observation()))
        payload['allowed_commands'][0]['diagnostics'] = {'rng': 9876}
        completed = subprocess.run([runner.sys.executable, '-I', str(Path(agent.__file__))],
            input=json.dumps(payload), capture_output=True, text=True, check=True, timeout=10)
        self.assertIsNone(json.loads(completed.stdout)['command'])

    def test_duplicate_keys_rejected(self):
        with self.assertRaises(ValueError):
            json.loads('{"turn":0,"turn":1}', object_pairs_hook=agent.unique_object)

    def test_literal_foreign_id_constraint_blocks_even_visible_contacts_before_spawn(self):
        obs = observation()
        obs['contacts'] = [dict(player=63, team=63, at_war=True)]
        with patch.object(runner.subprocess, 'run') as launch:
            with self.assertRaises(agent.BoundaryBlocked):
                runner.call_agent(obs)
            launch.assert_not_called()


class Controller(unittest.TestCase):
    def test_limits_mandatory_end_turn_and_refusal_fail_closed(self):
        obs = observation()
        response = agent.decide(obs)
        args = dict(turns=0, commands=0, n=30, k=12)
        self.assertEqual(runner.stop_before_action(obs, response, **dict(args, turns=30))[0], 'turn_limit')
        self.assertIn('K commands', runner.stop_before_action(obs, response, **dict(args, commands=12))[1])
        refused = [(hashlib.sha256(json.dumps(obs, sort_keys=True).encode()).hexdigest(),
                    json.dumps(response['command'], sort_keys=True))]
        self.assertIn('unchanged observation', runner.stop_before_action(obs, response, refused=refused, **args)[1])
        obs['turn'] += 1
        self.assertIn('first host refusal', runner.stop_before_action(obs, response, refused=refused, **args)[1])
        response['command'] = dict(type='end_turn', unit=-1, params={})
        self.assertIn('research choices', runner.stop_before_action(with_city(obs), response, **args)[1])
        self.assertEqual(runner.stop_before_action(observation(), agent.decide(observation()), **args),
                         ('stuck', runner.TRANSPORT_GAP))

    def test_game_runtime_x86_and_unknown_block_x64_is_allowed(self):
        rows = [['CivilizationV_DX11.exe', '1'], ['civ5host.exe', '2'], ['civ5host.exe', '3'],
                ['civ5-runtime.exe', '4'], ['other.exe', '5']]
        self.assertEqual(runner.process_blockers(rows, lambda pid: pid == '3'), [rows[0], rows[1], rows[3]])

    def test_refusals_count_real_protocol_response_status_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            session = root / 'sessions' / 'one'
            session.mkdir(parents=True)
            rows = [dict(direction='request', line='1 1 0 human_active 0 1 move 4 4 -')]
            rows += [dict(direction='response', line=json.dumps(dict(status=status, error=error)))
                     for status, error in [('rejected', 'illegal move'), ('ok', None),
                                           ('rejected', 'illegal move'), ('rejected', 'mandatory choice')]]
            (session / 'protocol.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in rows))
            self.assertEqual(runner.count_refusals(root), {'illegal move': 2, 'mandatory choice': 1})


if __name__ == '__main__':
    unittest.main()
