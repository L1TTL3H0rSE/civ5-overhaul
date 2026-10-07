"""P2.1 city smoke. Pure checks always run; real tests require CIV5_CITY_REAL=1."""
import copy
import json
import os
import subprocess
from pathlib import Path
import tempfile
import unittest

from stand.test_stand import HERE, run, snapdiff
from stand import test_session


EXPERIMENT = Path(HERE, 'scenarios', 'tiny_map_city_five_turns.json')


def write(path, value):
    Path(path).write_text(json.dumps(value), encoding='utf-8')


def write_lines(path, values):
    Path(path).write_text(''.join(json.dumps(v) + '\n' for v in values), encoding='utf-8')


def fake_evidence(directory, exp):
    """Synthetic city state, explicitly not engine evidence."""
    idle = dict(id=-1, type=None, progress100=None, cost=None)
    human = dict(id=0, cities=[], units=[dict(id=i, x=3, y=3) for i in (1001, 1002, 1003)])
    economy = dict(id=0, blocking_type=0, known_techs=[], research=dict(idle), cities=[])
    state = dict(version=2, turn=0, active_player=0, players=[human],
                 diagnostics=dict(economy=dict(version=1, players=[economy]),
                                  coverage=dict(observed=['diagnostics.economy'], missing={})))
    entries, journal = [], []

    def response(seq, status, name, phase='human_active'):
        write(Path(directory, name), state)
        entries.append(dict(direction='response', line=json.dumps(dict(version=1, id=seq, status=status,
            pid=1234, turn=state['turn'], active_player=0, phase=phase, snapshot=name, error=None))))

    response(0, 'ready', 'snap_initial.json', 'initial')
    for c in exp['actions']:
        outgoing = dict(c, unit=42) if c['type'] == 'production' else c
        entries.append(dict(direction='request', line='1 ' + run.action_text([outgoing]).strip()))
        if c['type'] == 'found':
            human['units'] = [u for u in human['units'] if u['id'] != 1001]
            human['cities'].append(dict(id=42, x=3, y=3, pop=1))
            economy['cities'].append(dict(id=42, owner=0, x=3, y=3,
                production=dict(idle, kind='none'), built_buildings=[]))
        elif c['type'] == 'research':
            economy['research'] = dict(id=7, type=c['params']['tech'], progress100=0, cost=35)
        elif c['type'] == 'production':
            economy['cities'][0]['production'] = dict(kind='building', id=15,
                type=c['params']['building'], progress100=0, cost=65)
        elif c['type'] == 'end_turn':
            state['turn'] += 1
            economy['research']['progress100'] += 100
            economy['cities'][0]['production']['progress100'] += 200
        elif c['type'] == 'checkpoint':
            write(Path(directory, 'snap_' + c['params']['name'] + '.json'), state)
        journal.append(dict(c, params=dict(c['params'], city=42)) if c['type'] == 'production' else c)
        response(c['seq'], 'ok', f'snap_step_{c["seq"]}.json')
    entries.append(dict(direction='request', line=f'1 {len(exp["actions"]) + 1} close'))
    response(len(exp['actions']) + 1, 'closed', 'snap_final.json')
    write_lines(Path(directory, 'commands.jsonl'), journal)
    write_lines(Path(directory, 'protocol.jsonl'), entries)
    write_lines(Path(directory, 'events.jsonl'), [dict(seq=1, turn=2, phase='engine_callback',
        type='intro_greeting', **{'from': 1}, state=0, animation=1, data=-1, action='close')])


class CityRunner(unittest.TestCase):
    """[FAKE/PURE] Schema, exact journal, live city resolution and economic effect evidence."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='city-fake-')
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.exp = run.read_experiment(EXPERIMENT)
        fake_evidence(self.directory, self.exp)

    def test_greeting_policy_and_event_are_explicit(self):
        for policy in ('reject', None):
            exp = dict(self.exp, intro_greeting=policy)
            if policy is None:
                del exp['intro_greeting']
            self.assertTrue(run.check_experiment_run(self.directory, exp))
        path = self.directory / 'events.jsonl'
        event = path.read_text()
        for bad in (event.rstrip('\n'), event.replace('"turn": 2', '"turn": 999, "turn": 2')):
            path.write_text(bad)
            self.assertTrue(run.check_experiment_run(self.directory, self.exp))
        path.write_text(event)
        for policy in ('accept_trade', False, 1):
            exp = dict(self.exp, intro_greeting=policy)
            write(self.directory / 'bad.json', exp)
            with self.assertRaises(run.Refused):
                run.read_experiment(self.directory / 'bad.json')
        for events in ([], [dict(turn=2)], [dict(seq=1, turn=3, phase='engine_callback',
                type='intro_greeting', **{'from': 1}, state=0, animation=1, data=-1, action='close')]):
            write_lines(self.directory / 'events.jsonl', events)
            self.assertTrue(run.check_experiment_run(self.directory, self.exp))

    def test_fixed_scenario_pins_and_nine_fields(self):
        old = run.read_experiment(Path(HERE, 'scenarios', 'tiny_map_move_turn.json'))
        for key in ('fixture', 'seed', 'repeat'):
            self.assertEqual(self.exp[key], old[key])
        for key, digest in old['environment'].items():
            self.assertEqual(self.exp['environment'][key], digest)
        lines = run.action_text(self.exp['actions']).splitlines()
        self.assertTrue(all(len(line.split()) == 9 for line in lines))
        self.assertEqual(lines[0], '1 0 human_active 0 1001 found -1 -1 -')
        self.assertEqual(lines[2], '3 0 human_active 0 -1 research -1 -1 TECH_POTTERY')
        self.assertEqual(lines[3], '4 0 human_active 0 -1 production 3 3 BUILDING_MONUMENT')
        self.assertEqual([c['unit'] for c in self.exp['actions'] if c['type'] == 'skip'], [1002, 1003] * 5)
        self.assertEqual(run.check_experiment_run(self.directory, self.exp), [])
        self.assertEqual(run.check_session_run(self.directory, self.exp['actions'], 1234), [])

    def test_new_actions_reject_invalid_fields_types_and_selectors(self):
        for index, field, value in [(0, 'unit', -1), (2, 'unit', 1001), (3, 'unit', 42),
                                    (0, 'phase', 'initial'), (3, 'type', 'build')]:
            with self.subTest(index=index, field=field):
                exp = copy.deepcopy(self.exp)
                exp['actions'][index][field] = value
                write(self.directory / 'bad.json', exp)
                with self.assertRaises(run.Refused):
                    run.read_experiment(self.directory / 'bad.json')
        for index, params in [(0, {'city': 42}), (2, {'tech': 7}), (2, {'tech': 'TECH_A B'}),
                              (2, {'tech': ''}), (2, {'tech': 'BUILDING_MONUMENT'}),
                              (3, {'x': True, 'y': 3, 'building': 'BUILDING_MONUMENT'}),
                              (3, {'x': -1, 'y': 3, 'building': 'BUILDING_MONUMENT'}),
                              (3, {'x': 3, 'y': 3, 'building': 15}),
                              (3, {'x': 3, 'y': 3, 'building': 'TECH_POTTERY'}),
                              (3, {'x': 3, 'y': 3, 'building': 'BUILDING_MONUMENT', 'city': 42})]:
            with self.subTest(params=params):
                exp = copy.deepcopy(self.exp)
                exp['actions'][index]['params'] = params
                write(self.directory / 'bad.json', exp)
                with self.assertRaises(run.Refused):
                    run.read_experiment(self.directory / 'bad.json')

    def test_optional_localization_pin_is_checked_before_engine(self):
        exp = copy.deepcopy(self.exp)
        paths = {}
        for name in ('map', 'dll', 'db', 'text'):
            paths[name] = self.directory / name
            paths[name].write_bytes(name.encode())
        exp['fixture'].update(path=str(paths['map']), sha256=run.sha256(paths['map']))
        exp['environment'] = {name + '_sha256': run.sha256(paths[name]) for name in ('dll', 'db', 'text')}
        path = self.directory / 'pinned.json'
        write(path, exp)
        args = ['--experiment', str(path), '--dll', str(paths['dll']), '--db-source', str(paths['db']),
                '--text-source', str(paths['text'])]
        run.prepare_experiment(run.parse(args))
        paths['text'].write_bytes(b'wrong localization database')
        with self.assertRaisesRegex(run.Refused, 'text: input SHA256 does not match experiment'):
            run.prepare_experiment(run.parse(args))
        exp['environment']['extra_sha256'] = exp['environment']['text_sha256']
        write(path, exp)
        with self.assertRaisesRegex(run.Refused, 'environment: expected exactly fields'):
            run.read_experiment(path)

    def test_journal_resolved_city_is_checked_not_discarded(self):
        path = self.directory / 'commands.jsonl'
        journal = [json.loads(line) for line in path.read_text().splitlines()]
        for field, value in [('city', 43), ('city', True), ('building', 'BUILDING_GRANARY'), ('x', 4)]:
            changed = copy.deepcopy(journal)
            changed[3]['params'][field] = value
            write_lines(path, changed)
            self.assertTrue(run.check_experiment_run(self.directory, self.exp))
        write_lines(path, journal)
        for field, value in [('owner', 1), ('x', 4)]:
            fake_evidence(self.directory, self.exp)
            snapshot = snapdiff.load(self.directory / 'snap_after_found.json')
            snapshot['diagnostics']['economy']['players'][0]['cities'][0][field] = value
            write(self.directory / 'snap_after_found.json', snapshot)
            self.assertTrue(run.check_experiment_run(self.directory, self.exp))

    def test_production_uses_last_acknowledged_snapshot(self):
        # Initial state has no city; a valid later city resolves successfully.
        self.assertEqual(run.check_session_run(self.directory, self.exp['actions'], 1234), [])
        path = self.directory / 'snap_step_3.json'
        snapshot = snapdiff.load(path)
        for cities in ([], [dict(id=43, x=3, y=3)], [dict(id=42, x=3, y=3)] * 2):
            snapshot['players'][0]['cities'] = cities
            write(path, snapshot)
            self.assertTrue(run.check_session_run(self.directory, self.exp['actions'], 1234))

    def test_economic_noops_missing_fields_and_regressions_fail(self):
        cases = [('turn', 4), ('owner', 1), ('research', None), ('research', 0),
                 ('production', 0), ('selection', 'TECH_WRITING'), ('settler', True), ('coverage', True)]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                fake_evidence(self.directory, self.exp)
                path = self.directory / 'snap_turn_5.json'
                snapshot = snapdiff.load(path)
                player = snapshot['diagnostics']['economy']['players'][0]
                if field == 'turn':
                    snapshot['turn'] = value
                elif field == 'owner':
                    player['cities'][0]['owner'] = value
                elif field == 'research':
                    player['research']['progress100'] = value
                elif field == 'production':
                    player['cities'][0]['production']['progress100'] = value
                elif field == 'selection':
                    player['research']['type'] = value
                elif field == 'settler':
                    snapshot['players'][0]['units'].append(dict(id=1001, x=3, y=3))
                elif field == 'coverage':
                    snapshot['diagnostics']['coverage']['missing']['diagnostics.economy'] = 'getter absent'
                write(path, snapshot)
                self.assertTrue(run.check_experiment_run(self.directory, self.exp))
        fake_evidence(self.directory, self.exp)
        for path in self.directory.glob('snap_*.json'):
            snapshot = snapdiff.load(path)
            player = snapshot['diagnostics']['economy']['players'][0]
            if player['research']['id'] != -1:
                player['research']['progress100'] = 0
            write(path, snapshot)
        self.assertTrue(any('no research progress' in p for p in run.check_experiment_run(self.directory, self.exp)))

    def test_completed_choices_allow_idle_nulls_and_remain_compared(self):
        for name in ('turn_5', 'final'):
            path = self.directory / f'snap_{name}.json'
            snapshot = snapdiff.load(path)
            player = snapshot['diagnostics']['economy']['players'][0]
            player['known_techs'] = ['TECH_POTTERY']
            player['research'] = dict(id=-1, type=None, progress100=None, cost=None)
            player['cities'][0]['built_buildings'] = ['BUILDING_MONUMENT']
            player['cities'][0]['production'] = dict(player['research'], kind='none')
            write(path, snapshot)
        self.assertEqual(run.check_experiment_run(self.directory, self.exp), [])
        first = snapdiff.load(self.directory / 'snap_final.json')
        for path, value in [('blocking_type', 99), ('known_techs', []), ('research', {})]:
            other = copy.deepcopy(first)
            other['diagnostics']['economy']['players'][0][path] = value
            self.assertIsNotNone(snapdiff.first_diff(first, other))
        other = copy.deepcopy(first)
        other['diagnostics']['economy']['players'][0]['cities'][0]['built_buildings'] = []
        self.assertIsNotNone(snapdiff.first_diff(first, other))

    def test_founding_requires_exact_city_delta_and_complete_unit_list(self):
        for case, error in [('extra_city', 'exactly one new own city'),
                            ('lost_existing_city', 'exactly one new own city'),
                            ('missing_units', 'missing units list'),
                            ('invalid_units', 'invalid or duplicate units identity'),
                            ('duplicate_city_id', 'invalid or duplicate cities identity')]:
            with self.subTest(case=case):
                fake_evidence(self.directory, self.exp)
                name = 'initial' if case == 'lost_existing_city' else 'after_found'
                path = self.directory / f'snap_{name}.json'
                snapshot = snapdiff.load(path)
                human = snapshot['players'][0]
                if case in ('extra_city', 'lost_existing_city', 'duplicate_city_id'):
                    target = self.exp['actions'][3]['params']
                    human['cities'].append(dict(id=42 if case == 'duplicate_city_id' else 99,
                                                x=target['x'] + 1, y=target['y']))
                elif case == 'missing_units':
                    del human['units']
                else:
                    human['units'] = [{}]
                write(path, snapshot)
                self.assertTrue(any(error in p for p in run.check_experiment_run(self.directory, self.exp)))

    def test_economic_progress_belongs_to_each_turn_and_stable_selection(self):
        for label in ('research', 'production'):
            for case, error in [('stalled_turn', f'no {label} progress'),
                                ('changed_id', f'{label} identity changed'),
                                ('only_close_progress', 'final changed state')]:
                with self.subTest(label=label, case=case):
                    fake_evidence(self.directory, self.exp)
                    names = ['turn_1'] if case != 'only_close_progress' else [
                        'after_choices', 'turn_1', 'turn_2', 'turn_3', 'turn_4', 'turn_5', 'final']
                    for name in names:
                        path = self.directory / f'snap_{name}.json'
                        snapshot = snapdiff.load(path)
                        player = snapshot['diagnostics']['economy']['players'][0]
                        selected = player['research'] if label == 'research' else player['cities'][0]['production']
                        if case == 'changed_id':
                            selected['id'] += 1
                        else:
                            selected['progress100'] = 100 if name == 'final' else 0
                        write(path, snapshot)
                    self.assertTrue(any(error in p for p in run.check_experiment_run(self.directory, self.exp)))

    def test_named_checkpoint_matches_acknowledged_state(self):
        for action in [c for c in self.exp['actions'] if c['type'] == 'checkpoint']:
            with self.subTest(checkpoint=action['params']['name']):
                fake_evidence(self.directory, self.exp)
                path = self.directory / f'snap_step_{action["seq"]}.json'
                snapshot = snapdiff.load(path)
                snapshot['diagnostics']['economy']['players'][0]['blocking_type'] += 1
                write(path, snapshot)
                problems = run.check_session_run(self.directory, self.exp['actions'], 1234)
                self.assertTrue(any('differs from acknowledgment' in p for p in problems))


@unittest.skipUnless(os.environ.get('CIV5_CITY_REAL') == '1', 'REAL ENGINE city checks require CIV5_CITY_REAL=1')
class RealCity(unittest.TestCase):
    """[REAL ENGINE] Reuses the P2 process harness; isolated inputs, explicit opt-in."""

    @classmethod
    def setUpClass(cls):
        test_session.RealSession.setUpClass()

    def setUp(self):
        self.host = test_session.RealSession()
        self.addCleanup(self.host.doCleanups)

    def test_five_turn_effects_repeat_and_batch_session_match(self):
        host = self.host
        if not os.path.isfile(host.client):
            self.skipTest(f'Rust client missing: {host.client}')
        args = ['--experiment', str(EXPERIMENT), '--map', host.map]
        for key, value in host.inputs.items():
            args.extend(['--' + key.replace('_', '-'), value])
        batch_code, batch = run.main(args)
        session_code, sessions = run.main(args + ['--session-client', host.client])
        self.assertEqual((batch_code, session_code), (0, 0))
        for record in batch + sessions:
            self.assertEqual(record['execution']['status'], 'PASS')
            self.assertEqual(record['repeatability']['status'], 'PASS')
            self.assertEqual(record['conformance']['status'], 'NOT_CHECKED')
            self.assertEqual(run.check_experiment_run(record['run_dir'], run.read_experiment(EXPERIMENT)), [])
        names = {p.name for p in Path(batch[0]['run_dir']).glob('snap_*.json')}
        names.update(run.snapshot_names(run.read_experiment(EXPERIMENT)['actions']))
        self.assertEqual(run.compare_snapshots([batch[0]['run_dir'], sessions[0]['run_dir']], names, expected_only=True)[1], [])

    def test_rejected_city_actions_preserve_state_then_accept_choices(self):
        host = self.host
        previous = host.start('city-rejections')
        seq = 0

        def request(action, status):
            nonlocal seq, previous
            seq += 1
            response = host.send(f'1 {seq} {action}')
            self.assertEqual(response['status'], status, response)
            current = host.snapshot(response)
            if status == 'rejected':
                self.assertIsNotNone(response['error'])
                self.assertIsNone(snapdiff.first_diff(previous, current), response)
            previous = current
            return current

        for action in ('0 initial 0 1001 found -1 -1 -', '1 human_active 0 1001 found -1 -1 -',
                       '0 human_active 1 1001 found -1 -1 -', '0 human_active 0 99999 found -1 -1 -',
                       '0 human_active 0 1002 found -1 -1 -',
                       '0 human_active 0 -1 research -1 -1 TECH_DOES_NOT_EXIST',
                       '0 human_active 0 -1 research -1 -1 TECH_FUTURE_TECH',
                       '0 human_active 0 99999 production 3 3 BUILDING_MONUMENT'):
            request(action, 'rejected')
        state = request('0 human_active 0 1001 found -1 -1 -', 'ok')
        city = run.production_city(state, run.read_experiment(EXPERIMENT)['actions'][3])
        for action in ('0 human_active 0 1001 found -1 -1 -',
                       f'0 human_active 0 {city} production 4 4 BUILDING_MONUMENT',
                       f'0 human_active 0 {city} production 3 3 BUILDING_DOES_NOT_EXIST',
                       f'0 human_active 0 {city} production 3 3 BUILDING_BARRACKS',
                       '0 human_active 0 -1 end_turn -1 -1 -'):
            request(action, 'rejected')
        request('0 human_active 0 -1 research -1 -1 TECH_POTTERY', 'ok')
        request(f'0 human_active 0 {city} production 3 3 BUILDING_MONUMENT', 'ok')
        request('0 human_active 0 -1 research -1 -1 TECH_POTTERY', 'rejected')
        request(f'0 human_active 0 {city} production 3 3 BUILDING_MONUMENT', 'rejected')
        for unit in (1002, 1003):
            request(f'0 human_active 0 {unit} skip -1 -1 -', 'ok')
        state = request('0 human_active 0 -1 end_turn -1 -1 -', 'ok')
        foreign = next(c for p in state['players'] if p['id'] == 1 for c in p['cities'])
        request(f'1 human_active 0 {foreign["id"]} production {foreign["x"]} {foreign["y"]} BUILDING_MONUMENT', 'rejected')
        self.assertEqual(host.send(f'1 {seq + 1} close')['status'], 'closed')
        self.assertEqual(host.proc.wait(timeout=10), 0)

    def test_observer_control_greeting_guard_and_moved_settler(self):
        exp = run.read_experiment(EXPERIMENT)
        snapshots = []
        for mode in ('full', 'final', 'reject', 'moved_settler'):
            directory, args = self.host.prepare('city-' + mode)
            actions = copy.deepcopy(exp['actions'])
            if mode == 'moved_settler':
                actions = [c for c in actions if c['turn'] <= 1]
                actions = actions[:next(i for i, c in enumerate(actions) if c['turn'] == 1)]
                actions.insert(0, dict(seq=0, turn=0, phase='human_active', player=0, unit=1001,
                                       type='move', params=dict(x=4, y=3)))
                for seq, action in enumerate(actions, 1):
                    action['seq'] = seq
                    if action['type'] == 'production':
                        action['params']['x'] = 4
            path = Path(directory, 'actions.txt')
            path.write_text(run.action_text(actions), encoding='ascii')
            args += ['--actions', str(path), '--diagnostics', 'final' if mode == 'final' else 'full']
            if mode != 'reject':
                args += ['--intro-greeting', 'close']
            with open(Path(directory, 'host.log'), 'wb') as log:
                result = subprocess.run([self.host.inputs['host'], *args], cwd=directory,
                                        stdout=log, stderr=log, timeout=60)
            evidence = snapdiff.load(Path(directory, 'result.json'))
            if mode == 'reject':
                self.assertEqual(result.returncode, 2)
                self.assertIn('engine.GameplayDiplomacyAILeaderMessage', evidence['unsupported_calls'])
                self.assertEqual(evidence['game']['turn'], 2)
            else:
                self.assertEqual((result.returncode, evidence['status']), (0, 'pass'))
                state = snapdiff.load(Path(directory, 'snap_final.json'))
                if mode == 'moved_settler':
                    self.assertEqual(state['turn'], 1)
                    self.assertEqual(run.production_city(state, next(c for c in actions if c['type'] == 'production')), 1007)
                else:
                    snapshots.append(state)
        self.assertIsNone(snapdiff.first_diff(*snapshots))


if __name__ == '__main__':
    unittest.main()
