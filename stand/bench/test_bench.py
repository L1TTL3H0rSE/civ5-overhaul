"""Pure tests: never launches Rust, the host, or Civilization V."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from contextlib import nullcontext, redirect_stdout
import io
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

    def test_native_move_filter_preserves_ranking_and_skips_unmovable_unit(self):
        obs = observation()
        obs['own']['units'][0]['type'] = 'UNIT_CARGO_SHIP'
        plot = copy.deepcopy(obs['plots'][0])
        plot.update(x=4, y=3)
        obs['plots'].append(plot)
        original = agent.decide(obs)
        self.assertEqual(original['command']['type'], 'move')
        self.assertEqual(agent.decide(obs, legal_moves={(1001,4,3)}), original)
        self.assertEqual(agent.decide(obs, legal_moves={(999,4,3)})['command'], dict(type='skip', unit=1001, params={}))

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

    def test_mandatory_promotion_uses_first_listed_legal_option_only(self):
        from stand.play.test_details import detailed_views
        obs = detailed_views()[2][0]
        economy = obs['own']['economy']['players'][0]
        economy.update(research_bank=[], project_counts=[])
        economy['policies']['finishers'] = []
        for city in economy['cities']:
            city['production_bank'] = []
        unit = obs['own']['units'][0]
        unit.update(promotion_ready=True, moves=0)
        obs['choices']['promotions'] = [dict(unit=u['id'], promotions=[]) for u in obs['own']['units']]
        options = obs['choices']['promotions'][0]['promotions']
        options.extend(['PROMOTION_SURVIVALISM_1', 'PROMOTION_DRILL_1'])
        obs['mandatory'].update(research=False, production=[], policy=False, blocking_type=9)
        economy['blocking_type'] = 9
        before = copy.deepcopy(obs)
        response, payload = runner.call_agent(obs)
        self.assertEqual(response['command'], dict(type='promotion', unit=unit['id'],
            params=dict(promotion='PROMOTION_SURVIVALISM_1')))
        self.assertEqual(json.loads(payload)['observation'], obs)
        self.assertEqual(obs, before)
        self.assertEqual(runner.wire_command(response['command'], 1, obs)['symbol'], options[0])
        for blocker in (-1, 3, 8, 26, 28):
            obs['mandatory']['blocking_type'] = economy['blocking_type'] = blocker
            self.assertNotEqual((agent.decide(obs)['command'] or {}).get('type'), 'promotion')
        obs['mandatory']['blocking_type'] = economy['blocking_type'] = 9
        unit['promotion_ready'] = False
        self.assertIsNone(agent.decide(obs)['command'])
        unit['promotion_ready'] = True
        options.clear()
        self.assertIsNone(agent.decide(obs)['command'])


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

    def test_full_valid_observation_including_foreign_contacts_reaches_agent(self):
        obs = observation()
        obs['contacts'] = [dict(player=63, team=63, at_war=True)]
        _, payload = runner.call_agent(obs)
        self.assertEqual(json.loads(payload)['observation'], obs)

    def test_v2_extension_objects_cannot_carry_debug_fields(self):
        obs = observation()
        obs.update(version=2, choices=dict(research=[], production=[], policy_branches=[], policies=[]),
            mandatory=dict(research=False, production=[], policy=False, blocking_type=-1),
            terminal=dict(state='alive', reason=dict(alive=True, observer=False, game_state=0, winner_team=-1, victory=None)))
        for obj in (obs['choices'], obs['mandatory'], obs['terminal'], obs['terminal']['reason']):
            obj['diagnostics'] = {'hidden': 123}
            with patch.object(runner.subprocess, 'run') as launch, self.assertRaises(ValueError):
                runner.call_agent(obs)
            launch.assert_not_called()
            del obj['diagnostics']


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
                         (None, None))

    def test_game_runtime_x86_and_unknown_block_x64_is_allowed(self):
        rows = [['CivilizationV_DX11.exe', '1'], ['civ5host.exe', '2'], ['civ5host64.exe', '3'],
                ['civ5-runtime.exe', '4'], ['other.exe', '5'], ['CivilizationV_Tablet.exe', '6']]
        self.assertEqual(runner.process_blockers(rows), [rows[0], rows[1], rows[3], rows[5]])

    def test_wire_command_uses_only_current_observation_and_agent_choice(self):
        obs = observation()
        obs['turn'] = 7
        request = runner.wire_command(dict(type='production', unit=-1,
            params=dict(x=3, y=3, building='BUILDING_MONUMENT')), 12, obs)
        self.assertEqual(request, dict(op='action', version=1, id=12, turn=7, phase='human_active', player=0,
            unit=-1, type='production', x=3, y=3, symbol='BUILDING_MONUMENT'))

    def test_v2_legal_choices_and_terminal_are_used_without_extra_input(self):
        obs = with_city(observation())
        obs.update(version=2, choices=dict(research=['TECH_MINING', 'TECH_POTTERY'], policy_branches=[], policies=[],
            production=[dict(city=8192, buildings=['BUILDING_SHRINE', 'BUILDING_MONUMENT'], units=[], projects=[], processes=[])]),
            mandatory=dict(research=True, production=[8192], policy=False, blocking_type=2),
            terminal=dict(state='alive', reason=dict(alive=True, observer=False, game_state=0, winner_team=-1, victory=None)))
        response, payload = runner.call_agent(obs)
        self.assertEqual(response['command']['params'], dict(tech='TECH_MINING'))
        self.assertEqual(json.loads(payload)['observation'], obs)
        obs['mandatory']['research'] = False
        self.assertEqual(agent.decide(obs)['command']['params']['building'], 'BUILDING_MONUMENT')
        obs['terminal']['state'] = 'defeated'
        obs['terminal']['reason']['alive'] = False
        self.assertIn('defeated', agent.decide(obs)['reason'])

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

    def test_interactive_loop_closes_at_limit_and_journals_refusal_without_retry(self):
        obs = observation()
        obs['own']['units'] = []
        obs.update(version=2, choices=dict(research=[], production=[], policy_branches=[], policies=[]),
            mandatory=dict(research=False, production=[], policy=False, blocking_type=-1),
            terminal=dict(state='alive', reason=dict(alive=True, observer=False, game_state=0, winner_team=-1, victory=None)))
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            fake = base / 'fake_runtime.py'
            fake.write_text('''import json,os,sys
from pathlib import Path
out=Path.cwd()
obs=json.loads(sys.argv[1])
reject=sys.argv[2]=='reject'
def reply(seq,status):
    suffix='initial' if status=='ready' else 'final' if status=='closed' else f'step_{seq}'
    (out/f'obs_{suffix}_p0.json').write_text(json.dumps(obs))
    error='synthetic refusal' if status=='rejected' else None
    with (out/'protocol.jsonl').open('a') as f:
        f.write(json.dumps(dict(direction='response',line=json.dumps(dict(status=status,error=error))))+'\\n')
    print(json.dumps(dict(version=1,step=dict(id=seq,status=status,error=error),observation=obs)),flush=True)
reply(0,'ready')
for line in sys.stdin:
    request=json.loads(line)
    with (out/'requests.jsonl').open('a') as f: f.write(line)
    if request['op']=='close':
        (out/'session_result.json').write_text(json.dumps(dict(version=1,status='pass',error=None,host_exit_code=0,
            host_pid=os.getpid(),observation_mode='player_v1',observe_players=[0,1])))
        reply(request['id'],'closed')
        break
    assert request['turn']==obs['turn']
    if not reject: obs['turn']+=1
    reply(request['id'],'rejected' if reject else 'ok')
''', encoding='utf-8')
            def prepare_args(args):
                args.experiment_data = {}
                args.seed = 12345
                args.map = str(fake)
            def prepare_run(args, *pos, **kw):
                self.assertTrue(kw['interactive'])
                directory = Path(args.runs_dir) / 'one'
                directory.mkdir(parents=True)
                return str(directory), [runner.sys.executable, str(fake), json.dumps(obs), mode]
            def audit(directory, reply, seq, status=None):
                self.assertEqual(reply['step']['id'], seq)
                if status: self.assertEqual(reply['step']['status'], status)
                suffix = 'initial' if seq == 0 else 'final' if status == 'closed' else f'step_{seq}'
                return directory / f'obs_{suffix}_p0.json'
            for mode in ('pass', 'reject'):
                with patch.object(runner, 'HERE', base), patch.object(runner, 'x86_slot', return_value=nullcontext()), \
                     patch.object(runner.stand, 'prepare_experiment', side_effect=prepare_args), \
                     patch.object(runner.stand, 'prepare_run', side_effect=prepare_run), \
                     patch.object(runner.stand, 'check_observation_run', return_value=[]), \
                     patch.object(runner, 'audit_reply', side_effect=audit), \
                     patch.object(runner, 'call_agent', side_effect=lambda o: (agent.decide(o), agent.request_bytes(o))), \
                     redirect_stdout(io.StringIO()):
                    code = runner.run_episode(mode, 2, 12)
                result = json.loads((base / mode / 'result.json').read_text())
                requests = [json.loads(line) for line in (base / mode / 'sessions/one/requests.jsonl').read_text().splitlines()]
                rows = (base / mode / 'steps.jsonl').read_text().splitlines()
                self.assertEqual(requests[-1]['op'], 'close')
                self.assertEqual(len(rows), 2 if mode == 'pass' else 1)
                self.assertEqual((code, result['turns_completed']), (0, 2) if mode == 'pass' else (2, 0))
                self.assertEqual(result['refused_by_reason'], {} if mode == 'pass' else {'synthetic refusal': 1})
                self.assertFalse(result['acceptance_30_turns'])


if __name__ == '__main__':
    unittest.main()
