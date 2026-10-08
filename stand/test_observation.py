"""P2.6 strict player-view tests. Pure cases are synthetic; real runs require explicit opt-in."""
import argparse
import copy
import json
import io
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest import mock
from contextlib import closing, redirect_stdout

from stand.test_city import write
from stand.test_multi_city import RealDevelopment
from stand.test_policy import policies
from stand.test_stand import run, snapdiff
from stand import test_session

RESOURCE_MAP_SHA256 = 'b6606de2cc10d4b81b5790927fca8eee7b8c31061078e29dd062c9d4f52fbe29'


def fake_observations():
    """A three-player map with one unseen resource, a fogged foreign city and visible barbarians."""
    def economy(player, city):
        return dict(id=player, blocking_type=-1, known_techs=['TECH_AGRICULTURE'], policies=policies(),
                    research=dict(id=-1, type=None, progress100=None, cost=None),
                    cities=[dict(id=city, owner=player, x=player*2, y=0, built_buildings=[],
                        production=dict(kind='none', id=-1, type=None, progress100=None, cost=None))])
    players = [dict(id=p, human=p == 0, alive=True, turn_active=p == 0,
                    units=[dict(id=10+p, type='UNIT_WARRIOR', x=x, y=0, moves=120, damage=0)],
                    cities=[dict(id=42+p, x=x, y=0, name=f'City{p}', pop=1)] if p != 63 else [])
               for p, x in ((0, 0), (1, 2), (63, 1))]
    met = {0: {0, 63}, 1: {0, 1, 63}, 63: {0, 1, 63}}
    state = dict(version=2, turn=0, active_player=0, map=dict(w=3, h=2), players=players,
        diagnostics=dict(debug_mode=False,
            ai=dict(players=[dict(id=p, team=p, observer=False, current_research=-1) for p in (0, 1, 63)]),
            teams=[dict(id=p, met=[i in met[p] for i in range(64)], at_war=[i == 63 for i in range(64)]) for p in (0, 1, 63)],
            economy=dict(version=1, players=[economy(0, 42)]),
            combat=dict(version=1, promotion_types=[dict(id=36, type='PROMOTION_SHOCK_1'), dict(id=39, type='PROMOTION_DRILL_1')],
                units=[dict(player=p, id=10+p, max_hp=100, experience100=0, level=1, promotion_ready=False,
                            in_combat=False, promotions=[303]) for p in (0, 1, 63)], events=[], last_event=None),
            city_health=dict(version=1, cities=[dict(player=p, id=42+p, damage=0, max_hp=200) for p in (0, 1)], changes=[]),
            coverage=dict(observed=['diagnostics.combat', 'diagnostics.city_health'], missing={})))
    raw = [dict(x=x, y=y, plot_type=0, terrain=0, feature=-1, resource=9,
                improvement_pillaged=False, route_pillaged=False) for y in range(2) for x in range(3)]
    audit = dict(version=1, turn=0, plots=raw, viewers=[])
    observations = {}
    promotions = {303: 'PROMOTION_SPAWN_GENERALS_I'}
    for viewer in (0, 1):
        facts = dict(player=viewer, team=viewer,
            plots=[dict(x=p['x'], y=p['y'], revealed=p['y'] == 0, visible=p['y'] == 0 and (viewer == 1 or p['x'] < 2),
                        owner=1 if p['x'] == 2 else -1, improvement=-1, route=-1, resource=-1) for p in raw],
            units=[dict(player=p, id=10+p, invisible=False) for p in (0, 1, 63)])
        audit['viewers'].append(facts)
        contacts = [dict(player=p, team=p, at_war=p == 63) for p in sorted(met[viewer] - {viewer})]
        own = players[viewer]
        units = [dict(own['units'][0], max_hp=100, experience100=0, level=1, promotion_ready=False,
                      promotions=['PROMOTION_SPAWN_GENERALS_I'])]
        cities = [dict(own['cities'][0], damage=0, max_hp=200)]
        observation = dict(version=1, turn=0, viewer=dict(player=viewer, team=viewer, can_issue_commands=viewer == 0),
            map=dict(width=3, height=2), own=dict(units=units, cities=cities,
                economy=dict(version=1, players=[economy(viewer, 42+viewer)])), contacts=contacts,
            plots=[], visible_units=[], visible_cities=[])
        for plot, cached in zip(raw, facts['plots']):
            if cached['revealed']:
                observation['plots'].append(dict(x=plot['x'], y=plot['y'], visible=cached['visible'],
                    owner=cached['owner'] if cached['owner'] in met[viewer] or cached['owner'] == -1 else None,
                    improvement=-1, route=-1, current=dict(plot_type=0, terrain=0, feature=-1, resource=-1,
                        improvement_pillaged=False, route_pillaged=False) if cached['visible'] else None))
        for p in players:
            if p['id'] != viewer and (viewer == 1 or p['id'] == 63):
                u = p['units'][0]
                observation['visible_units'].append(dict(owner=p['id'], **{k: u[k] for k in ('id', 'type', 'x', 'y', 'damage')}, max_hp=100))
                observation['visible_cities'].extend(dict(c, owner=p['id'], damage=0, max_hp=200) for c in p['cities'])
        observations[viewer] = observation
    return state, audit, observations, promotions


def visibility_changes(directory, viewers, actions):
    """An absent foreign object counts as fog exit only while its exact identity remains alive."""
    names = run.snapshot_names(actions)
    changes, previous = [], None
    for name in names:
        state = snapdiff.load(Path(directory, name))
        living = {(p['id'], u['id']): u for p in state['players'] for u in p['units']}
        visible = {}
        for viewer in viewers:
            observation = snapdiff.load(Path(directory, run.observation_name(name, viewer)))
            visible[viewer] = {(p, identity) for (p, identity), root in living.items() if p != viewer
                and any(u['id'] == identity and (u['owner'] is None or u['owner'] == p)
                        and all(u[k] == root[k] for k in ('x', 'y', 'type')) for u in observation['visible_units'])}
        if previous:
            before_name, before_living, before_visible = previous
            for viewer in viewers:
                for key in sorted(set(living) & set(before_living)):
                    was, now = key in before_visible[viewer], key in visible[viewer]
                    if was != now:
                        changes.append(dict(viewer=viewer, player=key[0], unit=key[1],
                            before=before_name, after=name, direction='enter' if now else 'exit', alive_both=True))
        previous = name, living, visible
    return changes


class ObservationRunner(unittest.TestCase):
    """[PURE/FAKE] No game executable is started."""

    def setUp(self):
        self.state, self.audit, self.views, self.promotions = fake_observations()

    def validate(self, view=None, viewer=0):
        run.validate_observation_audit(self.audit, self.state, [0, 1])
        run.validate_observation(self.views[viewer] if view is None else view, self.state, self.audit, viewer, self.promotions)

    def test_explicit_human_and_ai_views_validate_without_active_player_substitution(self):
        self.validate()
        self.validate(viewer=1)
        self.assertFalse(self.views[1]['viewer']['can_issue_commands'])
        self.assertIsNone(self.views[0]['plots'][2]['owner'])
        self.assertIsNone(self.views[0]['plots'][2]['current'])

    def test_missing_unknown_and_wrongly_typed_fields_fail_at_each_privacy_boundary(self):
        mutations = [lambda v: v.pop('plots'), lambda v: v.update(diagnostics={}),
            lambda v: v['viewer'].update(can_issue_commands=1), lambda v: v['viewer'].update(player=1),
            lambda v: v['map'].update(width=True), lambda v: v['own'].update(enemy_research=[]),
            lambda v: v['own']['units'][0].update(moves=None), lambda v: v['own']['units'][0].update(promotions=[]),
            lambda v: v['own']['units'][0].update(experience100=True), lambda v: v['own']['cities'][0].pop('damage'),
            lambda v: v['contacts'][0].update(at_war=1), lambda v: v['contacts'].append(dict(player=1, team=1, at_war=False)),
            lambda v: v['own']['economy']['players'].append(copy.deepcopy(v['own']['economy']['players'][0])),
            lambda v: v['own']['economy']['players'][0].update(id=1),
            lambda v: v['own']['economy']['players'][0]['research'].update(id=99),
            lambda v: v['own']['economy']['players'][0]['cities'][0].update(owner=1),
            lambda v: v['plots'][0].update(route=True), lambda v: v['plots'][0]['current'].update(resource=9),
            lambda v: v['plots'][0]['current'].update(yields=[2, 0, 0]), lambda v: v['plots'][2].update(owner=1),
            lambda v: v['plots'][2].update(current=copy.deepcopy(v['plots'][0]['current'])),
            lambda v: v['plots'].reverse(), lambda v: v['plots'].pop(),
            lambda v: v['visible_units'].clear(), lambda v: v['visible_units'][0].update(owner=-1)]
        for mutate in mutations:
            view = copy.deepcopy(self.views[0])
            mutate(view)
            with self.subTest(mutation=mutate), self.assertRaises(run.Refused):
                self.validate(view)
        for field in ('moves', 'experience100', 'level', 'promotion_ready', 'promotions', 'mission', 'ai_type'):
            view = copy.deepcopy(self.views[0])
            view['visible_units'][0][field] = 0
            with self.subTest(private=field), self.assertRaises(run.Refused):
                self.validate(view)
        view = copy.deepcopy(self.views[1])
        view['visible_cities'][0]['production'] = {}
        with self.assertRaises(run.Refused):
            self.validate(view, 1)

    def test_self_consistent_hidden_or_invisible_unit_leaks_fail_against_separate_audit(self):
        view = copy.deepcopy(self.views[0])
        view['plots'][2].update(visible=True, current=copy.deepcopy(view['plots'][0]['current']))
        view['visible_units'].insert(0, dict(owner=None, id=11, type='UNIT_WARRIOR', x=2, y=0, damage=0, max_hp=100))
        with self.assertRaisesRegex(run.Refused, 'audit getters'):
            self.validate(view)
        self.audit['viewers'][0]['units'][2]['invisible'] = True
        with self.assertRaisesRegex(run.Refused, 'foreign observation roster'):
            self.validate()
        view = copy.deepcopy(self.views[0])
        view['visible_units'].clear()
        self.validate(view)

    def test_missing_and_forged_audit_fields_fail(self):
        original = copy.deepcopy(self.audit)
        mutations = [lambda a: a.pop('plots'), lambda a: a.update(version=True),
            lambda a: a['plots'].pop(), lambda a: a['plots'][0].update(hidden='private'),
            lambda a: a['viewers'].reverse(), lambda a: a['viewers'][0]['units'].pop(),
            lambda a: a['viewers'][0]['units'][0].update(invisible=None),
            lambda a: a['viewers'][0]['plots'][0].update(visible=1),
            lambda a: a['viewers'][0]['plots'][0].update(revealed=False)]
        for mutate in mutations:
            self.audit = copy.deepcopy(original)
            mutate(self.audit)
            with self.assertRaises(run.Refused):
                self.validate()

    def test_debug_and_any_observer_team_member_are_refused(self):
        self.state['diagnostics']['debug_mode'] = True
        with self.assertRaises(run.Refused):
            self.validate()
        self.state['diagnostics']['debug_mode'] = False
        self.state['diagnostics']['ai']['players'][1].update(team=0, observer=True)
        with self.assertRaises(run.Refused):
            self.validate()

    def test_ordered_cli_and_session_result_contract(self):
        self.assertEqual(run.parse(['--scenario', 'new', '--observe-players', '1,0']).observe_players, [1, 0])
        for raw in ('', '0,0', '64', '-1', '1,', '0, 1', '00,1', '0,true'):
            with self.assertRaises(argparse.ArgumentTypeError):
                run.parse_observe_players(raw)
        for mode in ('init', 'load'):
            with self.assertRaises(run.Refused):
                run.prepare_experiment(run.parse(['--scenario', mode, '--observe-players', '0']))
        with tempfile.TemporaryDirectory() as directory:
            result = dict(version=1, status='pass', error=None, host_exit_code=0, host_pid=42,
                          observation_mode='player_v1', observe_players=[1, 0])
            write(Path(directory, 'session_result.json'), result)
            self.assertEqual(run.read_session_result(directory, [1, 0])[1], [])
            self.assertTrue(run.read_session_result(directory, [0, 1])[1])
            result['observation_mode'] = 'debug_control'
            write(Path(directory, 'session_result.json'), result)
            self.assertTrue(run.read_session_result(directory, [1, 0])[1])

    def test_every_named_ack_and_final_view_requires_its_audit_and_unique_json(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            with sqlite3.connect(directory / 'gameplay.db') as db:
                db.execute('CREATE TABLE UnitPromotions (ID INTEGER, Type TEXT)')
                db.executemany('INSERT INTO UnitPromotions VALUES (?,?)', self.promotions.items())
            db.close()
            names = ['snap_initial.json', 'snap_step_1.json', 'snap_named.json', 'snap_final.json']
            for name in names:
                write(directory / name, self.state)
                write(directory / f'observation_audit_{name[5:]}', self.audit)
                for viewer, view in self.views.items():
                    write(directory / run.observation_name(name, viewer), view)
            actions = [dict(seq=1, type='checkpoint', params=dict(name='named'))]
            self.assertEqual(run.check_observation_run(directory, [0, 1], actions), [])
            path = directory / 'obs_step_1_p1.json'
            original = path.read_text()
            path.unlink()
            self.assertTrue(run.check_observation_run(directory, [0, 1], actions))
            path.write_text(original.replace('"version": 1', '"version": 1, "version": 1', 1))
            self.assertTrue(run.check_observation_run(directory, [0, 1], actions))
            path.write_text(original)
            (directory / 'observation_audit_named.json').unlink()
            self.assertTrue(run.check_observation_run(directory, [0, 1], actions))

    def test_runtime_forwarding_records_the_exact_viewer_order_and_missing_views_fail(self):
        helper = test_session.RunnerSession()
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        with mock.patch.object(run.subprocess, 'Popen', helper.fake_client), mock.patch.object(run, 'git_state', return_value={}), redirect_stdout(io.StringIO()):
            code, records = run.main(helper.argv + ['--observe-players', '1,0'])
        self.assertNotEqual(code, 0)
        self.assertEqual(len(records), 3)
        for record in records:
            manifest = snapdiff.load(Path(record['run_dir'], 'manifest.json'))
            command = manifest['command_line']
            self.assertGreater(command.index('--observe-players'), command.index('--'))
            self.assertEqual(command[command.index('--observe-players')+1], '1,0')
            self.assertEqual(manifest['observe_players'], [1, 0])
            self.assertEqual(manifest['observation_mode'], 'player_v1')
            self.assertIn('requested player observations were not used', str(record['why']))

    def test_visibility_exit_requires_the_same_foreign_unit_alive_on_both_boundaries(self):
        with tempfile.TemporaryDirectory() as directory:
            hidden, hidden_view = copy.deepcopy(self.state), copy.deepcopy(self.views[0])
            hidden['players'][2]['units'][0]['x'] = 2
            hidden_view['visible_units'] = []
            for name, state, view in (('initial', self.state, self.views[0]), ('hidden', hidden, hidden_view),
                                      ('returned', self.state, self.views[0]), ('final', self.state, self.views[0])):
                write(Path(directory, f'snap_{name}.json'), state)
                write(Path(directory, f'obs_{name}_p0.json'), view)
            actions = [dict(type='checkpoint', params=dict(name=n)) for n in ('hidden', 'returned')]
            changes = visibility_changes(directory, [0], actions)
            self.assertEqual([c['direction'] for c in changes], ['exit', 'enter'])
            self.assertTrue(all((c['player'], c['unit'], c['alive_both']) == (63, 73, True) for c in changes))
            hidden['players'][2]['units'] = []
            write(Path(directory, 'snap_hidden.json'), hidden)
            self.assertEqual(visibility_changes(directory, [0], actions), [])


@unittest.skipUnless(os.environ.get('CIV5_OBSERVATION_REAL') == '1', 'REAL ENGINE observations require CIV5_OBSERVATION_REAL=1')
class RealObservation(unittest.TestCase):
    """Reuse the accepted P2.5 inputs and fifty-turn commands; only the observer option changes."""

    @classmethod
    def setUpClass(cls):
        RealDevelopment.setUpClass()

    def setUp(self):
        RealDevelopment.setUp(self)

    def test_three_batch_and_three_sessions_preserve_views_and_alive_visibility_transitions(self):
        self.assertTrue(os.path.isfile(self.host.client), self.host.client)
        args = self.args + ['--observe-players', '0,1']
        batch_code, batch = run.main(args)
        session_code, sessions = run.main(args + ['--session-client', self.host.client])
        self.assertEqual((batch_code, session_code), (0, 0))
        records = batch + sessions
        self.assertEqual(len({r['pid'] for r in records}), 6)
        for record in records:
            self.assertEqual(record['execution']['status'], 'PASS')
            self.assertEqual(record['repeatability']['status'], 'PASS')
            self.assertEqual(record['conformance']['status'], 'NOT_CHECKED')
            self.assertEqual(run.check_observation_run(record['run_dir'], [0, 1], self.exp['actions']), [])
            manifest = snapdiff.load(Path(record['run_dir'], 'manifest.json'))
            self.assertEqual((manifest['observation_mode'], manifest['observe_players']), ('player_v1', [0, 1]))
            changes = visibility_changes(record['run_dir'], [0, 1], self.exp['actions'])
            for viewer in (0, 1):
                entered = {(c['player'], c['unit']) for c in changes if c['viewer'] == viewer and c['direction'] == 'enter'}
                exited = {(c['player'], c['unit']) for c in changes if c['viewer'] == viewer and c['direction'] == 'exit'}
                self.assertTrue(entered & exited, f'viewer{viewer}: no same living unit entered and exited')
            write(Path(record['run_dir'], 'visibility_changes.json'), changes)
        directories = [r['run_dir'] for r in records]
        names = run.snapshot_names(self.exp['actions'])
        self.assertEqual(run.compare_snapshots(directories, names, expected_only=True)[1], [])
        self.assertEqual(run.compare_combat_journals(directories), [])
        self.assertEqual(run.compare_observations(directories, [0, 1], snapshot_files=names), [])

    def test_reverse_viewer_order_and_final_only_debug_control_preserve_world_rng_and_events(self):
        directories, snapshots = [], []
        for label, viewers in (('debug-control', []), ('forward', [0, 1]), ('reverse', [1, 0])):
            directory, args = self.host.prepare('observation-' + label)
            directories.append(directory)
            actions = Path(directory, 'actions.txt')
            actions.write_text(run.action_text(self.exp['actions']), encoding='ascii')
            args += ['--actions', str(actions), '--diagnostics', 'full' if viewers else 'final',
                     '--intro-greeting', 'close', '--seed', str(self.exp['seed'])]
            if viewers:
                args += ['--observe-players', ','.join(map(str, viewers))]
            with open(Path(directory, 'host.log'), 'wb') as log:
                result = subprocess.run([self.host.inputs['host'], *args], cwd=directory, stdout=log, stderr=log, timeout=180)
            evidence = snapdiff.load(Path(directory, 'result.json'))
            self.assertEqual((result.returncode, evidence['status'], evidence['stages']['teardown']), (0, 'pass', 'pass'))
            snapshots.append(snapdiff.load(Path(directory, 'snap_final.json')))
            self.assertEqual(snapshots[-1]['turn'], 50)
            if viewers:
                self.assertEqual(run.check_experiment_run(directory, self.exp), [])
                self.assertEqual(run.check_observation_run(directory, viewers, self.exp['actions']), [])
            else:
                self.assertEqual({p.name for p in Path(directory).glob('snap_*.json')}, {'snap_final.json'})
                self.assertEqual(list(Path(directory).glob('obs_*.json')), [])
                self.assertEqual(list(Path(directory).glob('observation_audit_*.json')), [])
        for state in snapshots[1:]:
            self.assertIsNone(snapdiff.first_diff(snapshots[0], state))
        self.assertEqual(run.compare_combat_journals(directories), [])
        self.assertEqual(run.compare_snapshots(directories[1:], run.snapshot_names(self.exp['actions']))[1], [])
        self.assertEqual(run.compare_observations(directories[1:], [0, 1]), [])

    def test_three_fresh_resource_sessions_hide_unknown_iron_and_unexplored_plots(self):
        fixture = Path(run.ROOT, 'host', 'fixtures', 'tiny_observation_resources.lua')
        self.assertEqual(run.sha256(fixture), RESOURCE_MAP_SHA256)
        directories, pids = [], set()
        for repetition in range(3):
            host = test_session.RealSession()
            self.addCleanup(host.doCleanups)
            host.map = str(fixture)
            before = host.start(f'observation-resources-{repetition+1}', ['--observe-players', '0,1', '--seed', str(self.exp['seed'])])
            directories.append(host.directory)
            pids.add(host.proc.pid)
            with closing(sqlite3.connect(Path(host.directory, 'gameplay.db').resolve().as_uri() + '?mode=ro', uri=True)) as db:
                resources = db.execute("SELECT ID, Type, TechReveal FROM Resources WHERE Type IN ('RESOURCE_IRON','RESOURCE_WHEAT') ORDER BY ID").fetchall()
            self.assertEqual(resources, [(0, 'RESOURCE_IRON', 'TECH_BRONZE_WORKING'), (6, 'RESOURCE_WHEAT', 'TECH_AGRICULTURE')])
            view = snapdiff.load(Path(host.directory, 'obs_initial_p0.json'))
            audit = snapdiff.load(Path(host.directory, 'observation_audit_initial.json'))
            plots = {(p['x'], p['y']): p for p in view['plots']}
            raw = {(p['x'], p['y']): p for p in audit['plots']}
            self.assertTrue(plots[(4, 3)]['visible'])
            self.assertEqual((raw[(4, 3)]['resource'], plots[(4, 3)]['current']['resource']), (0, -1))
            self.assertTrue(plots[(4, 4)]['visible'])
            self.assertEqual((raw[(4, 4)]['resource'], plots[(4, 4)]['current']['resource']), (6, 6))
            self.assertEqual(raw[(14, 7)]['resource'], 0)
            self.assertNotIn((14, 7), plots)
            techs = view['own']['economy']['players'][0]['known_techs']
            self.assertIn('TECH_AGRICULTURE', techs)
            self.assertNotIn('TECH_BRONZE_WORKING', techs)
            closed = host.send('1 1 close')
            self.assertEqual(closed['status'], 'closed')
            self.assertIsNone(snapdiff.first_diff(before, host.snapshot(closed)))
            self.assertEqual(host.proc.wait(timeout=10), 0)
            result = snapdiff.load(Path(host.directory, 'result.json'))
            self.assertEqual((result['status'], result['stages']['teardown']), ('pass', 'pass'))
            self.assertEqual(run.check_observation_run(host.directory, [0, 1]), [])
            write(Path(host.directory, 'resource_proof.json'), dict(fixture=run.file_info(fixture),
                  dll=run.file_info(host.inputs['dll']), database=run.file_info(Path(host.directory, 'gameplay.db')),
                  seed=self.exp['seed'], resources=resources, iron_hidden=True, wheat_visible=True, unexplored_omitted=True))
        self.assertEqual(len(pids), 3)
        self.assertEqual(run.compare_snapshots(directories, ['snap_initial.json', 'snap_final.json'], expected_only=True)[1], [])
        self.assertEqual(run.compare_observations(directories, [0, 1]), [])


if __name__ == '__main__':
    unittest.main()
