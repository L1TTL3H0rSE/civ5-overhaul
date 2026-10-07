"""P2.3 pure checks. Synthetic turns/IDs/yields are not a real-engine fixture."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from stand.test_city import EXPERIMENT as CITY_EXPERIMENT, write, write_lines
from stand.test_policy import policies
from stand.test_stand import run, snapdiff
from stand import test_session

EXPERIMENT = Path(__file__).resolve().parent / 'scenarios' / 'tiny_map_worker_farm.json'


def synthetic_experiment():
    exp = run.read_experiment(CITY_EXPERIMENT)
    exp['name'], exp['actions'] = 'synthetic_worker_farm', []

    def add(turn, kind, params=None, unit=-1):
        exp['actions'].append(dict(seq=len(exp['actions']) + 1, turn=turn, phase='human_active',
                                  player=0, unit=unit, type=kind, params=params or {}))

    add(0, 'found', unit=1001)
    add(0, 'checkpoint', dict(name='after_found'))
    add(0, 'research', dict(tech='TECH_POTTERY'))
    add(0, 'checkpoint', dict(name='before_train'))
    add(0, 'train', dict(x=3, y=3, unit_type='UNIT_WORKER'))
    add(0, 'checkpoint', dict(name='after_choices'))
    for turn in range(6):
        if turn == 2:
            add(turn, 'research', dict(tech='TECH_MINING'))
            add(turn, 'checkpoint', dict(name='after_research_1'))
            add(turn, 'production', dict(x=3, y=3, building='BUILDING_MONUMENT'))
            add(turn, 'checkpoint', dict(name='after_production_1'))
            add(turn, 'move', dict(x=4, y=3), unit=2000)
            add(turn, 'checkpoint', dict(name='before_build'))
            add(turn, 'build', dict(x=4, y=3, build='BUILD_FARM'), unit=2000)
            add(turn, 'checkpoint', dict(name='after_build'))
        for unit in (1002, 1003):
            add(turn, 'skip', unit=unit)
        add(turn, 'end_turn')
        add(turn + 1, 'checkpoint', dict(name=f'turn_{turn + 1}'))
    exp['conformance']['checkpoints'] = [c['params']['name'] for c in exp['actions'] if c['type'] == 'checkpoint']
    return exp


def fake_evidence(directory, exp):
    """Small synthetic Worker-at-turn-2, Farm-at-turn-5 projection with actual protocol artifacts."""
    idle = dict(id=-1, type=None, progress100=None, cost=None)
    human = dict(id=0, human=True, alive=True, turn_active=True, cities=[], units=[
        dict(id=i, type=kind, x=3, y=3, moves=120) for i, kind in
        ((1001, 'UNIT_SETTLER'), (1002, 'UNIT_WARRIOR'), (1003, 'UNIT_PATHFINDER'))])
    economy = dict(id=0, blocking_type=-1, known_techs=[], research=dict(idle), cities=[], policies=policies())
    work = dict(version=1, build=dict(id=1, type='BUILD_FARM', improvement_id=0, improvement_type='IMPROVEMENT_FARM'),
                plots=[dict(index=x + y * 16, x=x, y=y, owner=0, improvement_id=-1, improvement_type=None,
                            pillaged=False, yields=[2, 0, 0], progress=0, build_time=[dict(player=0, value=400)])
                       for x, y in ((3, 3), (3, 4), (4, 3))])
    state = dict(version=2, turn=0, active_player=0, players=[human],
                 diagnostics=dict(economy=dict(version=1, players=[economy]), work=work,
                                  coverage=dict(observed=['diagnostics.economy', 'diagnostics.work'], missing={})))
    target = work['plots'][-1]
    entries, journal = [], []

    def response(seq, status, name, phase='human_active'):
        write(Path(directory, name), state)
        entries.append(dict(direction='response', line=json.dumps(dict(version=1, id=seq, status=status,
            pid=1234, turn=state['turn'], active_player=0, phase=phase, snapshot=name, error=None))))

    response(0, 'ready', 'snap_initial.json', 'initial')
    for action in exp['actions']:
        outgoing = dict(action, unit=42) if action['type'] in ('production', 'train') else action
        entries.append(dict(direction='request', line='1 ' + run.action_text([outgoing]).strip()))
        kind, params = action['type'], action['params']
        if kind == 'found':
            human['units'] = [u for u in human['units'] if u['id'] != 1001]
            human['cities'].append(dict(id=42, x=3, y=3, pop=1))
            economy['cities'].append(dict(id=42, owner=0, x=3, y=3,
                                          production=dict(idle, kind='none'), built_buildings=[]))
        elif kind == 'research':
            economy['research'] = dict(id=7 if params['tech'] == 'TECH_POTTERY' else 8,
                type=params['tech'], progress100=0, cost=2 if params['tech'] == 'TECH_POTTERY' else 4)
        elif kind in ('production', 'train'):
            economy['cities'][0]['production'] = dict(kind='unit' if kind == 'train' else 'building',
                id=11 if kind == 'train' else 15, type=params.get('unit_type', params.get('building')),
                progress100=0, cost=4 if kind == 'train' else 65)
        elif kind == 'move':
            next(u for u in human['units'] if u['id'] == action['unit']).update(x=params['x'], y=params['y'], moves=60)
        elif kind == 'build':
            target['progress'] = 100
            next(u for u in human['units'] if u['id'] == action['unit'])['moves'] = 0
        elif kind == 'skip':
            next(u for u in human['units'] if u['id'] == action['unit'])['moves'] = 0
        elif kind == 'end_turn':
            state['turn'] += 1
            for unit in human['units']:
                unit['moves'] = 120
            research = economy['research']
            if research['id'] != -1:
                research['progress100'] += 100
                if research['progress100'] >= research['cost'] * 100:
                    economy['known_techs'].append(research['type'])
                    economy['research'] = dict(idle)
            production = economy['cities'][0]['production']
            if production['id'] != -1:
                production['progress100'] += 200
                if production['kind'] == 'unit' and production['progress100'] >= production['cost'] * 100:
                    human['units'].append(dict(id=2000, type='UNIT_WORKER', x=3, y=4, moves=120))
                    economy['cities'][0]['production'] = dict(idle, kind='none')
            if target['progress']:
                target['progress'] += 100
                if target['progress'] >= 400:
                    target.update(progress=0, improvement_id=0, improvement_type='IMPROVEMENT_FARM', yields=[3, 0, 0])
        elif kind == 'checkpoint':
            write(Path(directory, 'snap_' + params['name'] + '.json'), state)
        journal.append(dict(action, params=dict(params, city=42)) if kind in ('production', 'train') else action)
        response(action['seq'], 'ok', f'snap_step_{action["seq"]}.json')
    entries.append(dict(direction='request', line=f'1 {len(exp["actions"]) + 1} close'))
    response(len(exp['actions']) + 1, 'closed', 'snap_final.json')
    write_lines(Path(directory, 'commands.jsonl'), journal)
    write_lines(Path(directory, 'protocol.jsonl'), entries)


class WorkRunner(unittest.TestCase):
    """[PURE/FAKE] Strict work schema, exact unit birth and genuine farm completion."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='worker-fake-')
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.exp = synthetic_experiment()
        fake_evidence(self.directory, self.exp)

    def effects(self):
        run.check_city_effects(self.directory, self.exp, turns=6, require_completed=True)
        run.check_worker_effects(self.directory, self.exp, yield_delta=(1, 0, 0))

    def change(self, name, mutate):
        path = self.directory / f'snap_{name}.json'
        state = snapdiff.load(path)
        mutate(state)
        write(path, state)

    def test_worker_may_spawn_next_to_city_then_complete_farm(self):
        self.effects()
        self.assertEqual(run.check_experiment_run(self.directory, self.exp), [])
        self.assertEqual(run.check_session_run(self.directory, self.exp['actions'], 1234), [])
        birth = snapdiff.load(self.directory / 'snap_turn_2.json')
        worker = next(u for u in birth['players'][0]['units'] if u['type'] == 'UNIT_WORKER')
        self.assertEqual((worker['x'], worker['y']), (3, 4))

    def test_observed_fixture_pins_actions_and_completion_boundary(self):
        exp = run.read_experiment(EXPERIMENT)
        old = run.read_experiment(CITY_EXPERIMENT)
        self.assertEqual((exp['fixture'], exp['seed'], exp['intro_greeting']),
                         (old['fixture'], 12345, 'close'))
        self.assertEqual(exp['environment']['dll_sha256'], 'eb49c2087c25118f929254d418cca371bc30969c1c6a041e0cd10e3a9c0a11c8')
        for key in ('db_sha256', 'text_sha256'):
            self.assertEqual(exp['environment'][key], old['environment'][key])
        self.assertFalse(exp['conformance']['required'])
        # Required-reference objects reject nested nulls; absent improvements legitimately have null types.
        self.assertNotIn('diagnostics.work.plots', exp['conformance']['required_fields'])
        self.assertEqual(len(exp['actions']), 126)
        self.assertEqual([(c['turn'], c['params']) for c in exp['actions'] if c['type'] == 'research'],
                         [(0, dict(tech='TECH_POTTERY')), (10, dict(tech='TECH_MINING')), (20, dict(tech='TECH_ANIMAL_HUSBANDRY'))])
        self.assertEqual([(c['turn'], c['unit'], c['params']) for c in exp['actions'] if c['type'] == 'build'],
                         [(20, 1018, dict(x=4, y=3, build='BUILD_FARM'))])
        self.assertEqual(exp['actions'][-1]['params'], dict(name='after_farm'))
        self.assertEqual(exp['actions'][-1]['turn'], 27)
        for turn in range(27):
            self.assertEqual([c['unit'] for c in exp['actions'] if c['turn'] == turn and c['type'] == 'skip'], [1002, 1003])

    def test_train_and_build_use_exact_json_and_wire_fields(self):
        path = self.directory / 'experiment.json'
        write(path, self.exp)
        exp = run.read_experiment(path)
        train = next(c for c in exp['actions'] if c['type'] == 'train')
        build = next(c for c in exp['actions'] if c['type'] == 'build')
        self.assertEqual(run.action_text([train]).strip(), '5 0 human_active 0 -1 train 3 3 UNIT_WORKER')
        self.assertEqual(run.action_text([build]).split()[4:], ['2000', 'build', '4', '3', 'BUILD_FARM'])
        for action, field, value in [(train, 'unit', 42), (train, 'phase', 'initial'), (build, 'unit', -1),
                (train, 'params', {'x': 3, 'y': 3, 'unit_type': 'TECH_POTTERY'}),
                (train, 'params', {'x': True, 'y': 3, 'unit_type': 'UNIT_WORKER'}),
                (train, 'params', {'x': 3, 'y': 3, 'unit_type': 'UNIT_' + 'A' * 92}),
                (train, 'params', {'x': 3, 'y': 3, 'unit_type': 'UNIT_WORKER', 'city': 42}),
                (build, 'params', {'x': 4, 'y': 3, 'build': 'BUILD_MINE'}),
                (build, 'params', {'x': 4, 'y': -1, 'build': 'BUILD_FARM'}),
                (build, 'params', {'x': 4, 'y': 3, 'build': 'IMPROVEMENT_FARM'})]:
            with self.subTest(type=action['type'], field=field, value=value):
                bad = copy.deepcopy(exp)
                bad['actions'][action['seq'] - 1][field] = value
                write(path, bad)
                with self.assertRaises(run.Refused):
                    run.read_experiment(path)

    def test_missing_work_schema_fields_and_coverage_fail(self):
        base = snapdiff.load(self.directory / 'snap_before_build.json')
        changes = [lambda w: w.pop('build'), lambda w: w.update(version=True),
                   lambda w: w['build'].update(type='BUILD_MINE'), lambda w: w['build'].update(id=-1),
                   lambda w: w['plots'].append(copy.deepcopy(w['plots'][0])),
                   lambda w: w['plots'][0].update(owner=True), lambda w: w['plots'][0].update(progress=None),
                   lambda w: w['plots'][0].update(improvement_type='IMPROVEMENT_FARM'),
                   lambda w: w['plots'][0].update(pillaged=0), lambda w: w['plots'][0].update(yields=[2, 0]),
                   lambda w: w['plots'][0].update(yields=[2, False, 0]),
                   lambda w: w['plots'][0].update(build_time=[dict(player=0, value=400)] * 2),
                   lambda w: w['plots'][0]['build_time'][0].update(value=None)]
        for mutate in changes:
            state = copy.deepcopy(base)
            mutate(state['diagnostics']['work'])
            with self.assertRaises(run.Refused):
                run.validate_work(state)
        for gap in ('diagnostics', 'diagnostics.work', 'diagnostics.work.plots[0].progress'):
            state = copy.deepcopy(base)
            state['diagnostics']['coverage']['missing'][gap] = 'getter unavailable'
            with self.assertRaises(run.Refused):
                run.validate_work(state)
        for key in ('work', 'coverage'):
            state = copy.deepcopy(base)
            del state['diagnostics'][key]
            with self.assertRaises(run.Refused):
                run.validate_work(state)

    def test_queue_idle_needs_exactly_one_new_owned_worker_and_retained_identity(self):
        def units(state):
            return state['players'][0]['units']

        mutations = [
            lambda s: s['players'][0].update(units=[u for u in units(s) if u['id'] != 2000]),
            lambda s: next(u for u in units(s) if u['id'] == 2000).update(type='UNIT_SCOUT'),
            lambda s: units(s).append(dict(id=2001, type='UNIT_WORKER', x=3, y=4, moves=120)),
            lambda s: next(u for u in units(s) if u['id'] == 2000).update(id=2001),
        ]
        for name in ('turn_2', 'turn_3', 'turn_6'):
            for mutate in mutations:
                with self.subTest(checkpoint=name, mutation=mutate):
                    fake_evidence(self.directory, self.exp)
                    self.change(name, mutate)
                    if name == 'turn_6':
                        self.change('final', mutate)
                    with self.assertRaises(run.Refused):
                        self.effects()
        fake_evidence(self.directory, self.exp)
        # An existing unit acquiring the requested type is not a newly trained unit.
        self.change('before_train', lambda s: units(s).append(dict(id=2000, type='UNIT_SCOUT', x=3, y=4, moves=120)))
        with self.assertRaises(run.Refused):
            self.effects()

    def test_training_selection_progress_and_completion_cannot_be_faked(self):
        for update in (dict(progress100=0), dict(type='UNIT_SCOUT'), dict(id=99),
                       dict(kind='none', id=-1, type=None, progress100=None, cost=None)):
            fake_evidence(self.directory, self.exp)
            self.change('turn_1', lambda s: s['diagnostics']['economy']['players'][0]['cities'][0]['production'].update(update))
            with self.assertRaises(run.Refused):
                self.effects()
        fake_evidence(self.directory, self.exp)
        # Deleting all birth evidence must fail despite idle production and later building progress.
        for path in self.directory.glob('snap_*.json'):
            state = snapdiff.load(path)
            state['players'][0]['units'] = [u for u in state['players'][0]['units'] if u['id'] != 2000]
            write(path, state)
        with self.assertRaises(run.Refused):
            self.effects()
        fake_evidence(self.directory, self.exp)
        self.change('turn_2', lambda s: s['diagnostics']['economy']['players'][0]['cities'][0].update(
            production=dict(kind='unit', id=11, type='UNIT_WORKER', progress100=400, cost=4)))
        with self.assertRaisesRegex(run.Refused, 'before its production completed'):
            self.effects()

    def test_build_requires_worker_location_target_ownership_and_build_time(self):
        def target(state):
            return state['diagnostics']['work']['plots'][-1]

        mutations = [lambda s: target(s).update(owner=1), lambda s: target(s).update(progress=100),
                     lambda s: target(s).update(build_time=[]),
                     lambda s: target(s).update(build_time=[dict(player=1, value=400)]),
                     lambda s: s['diagnostics']['work']['plots'].pop(),
                     lambda s: next(u for u in s['players'][0]['units'] if u['id'] == 2000).update(x=3),
                     lambda s: next(u for u in s['players'][0]['units'] if u['id'] == 2000).update(moves=0)]
        for mutate in mutations:
            fake_evidence(self.directory, self.exp)
            self.change('before_build', mutate)
            with self.assertRaises(run.Refused):
                self.effects()

    def test_reset_stall_regression_missing_improvement_and_wrong_yields_fail(self):
        def target(state):
            return state['diagnostics']['work']['plots'][-1]

        cases = [('after_build', dict(progress=0)), ('turn_3', dict(progress=100)),
                 ('turn_3', dict(build_time=[])),
                 ('after_build', dict(improvement_id=1, improvement_type='IMPROVEMENT_MINE')),
                 ('turn_4', dict(progress=150)), ('turn_5', dict(pillaged=True)),
                 ('turn_5', dict(improvement_id=-1, improvement_type=None)),
                 ('turn_5', dict(improvement_id=1, improvement_type='IMPROVEMENT_MINE')),
                 ('turn_5', dict(progress=400)), ('turn_5', dict(yields=[2, 0, 0])),
                 ('turn_5', dict(yields=[3, 1, 0])), ('turn_6', dict(pillaged=True)),
                 ('turn_6', dict(improvement_id=-1, improvement_type=None, progress=500))]
        for name, update in cases:
            with self.subTest(checkpoint=name, update=update):
                fake_evidence(self.directory, self.exp)
                self.change(name, lambda s: target(s).update(update))
                if name == 'turn_6':
                    self.change('final', lambda s: target(s).update(update))
                with self.assertRaises(run.Refused):
                    self.effects()
        fake_evidence(self.directory, self.exp)
        for name, progress in (('turn_5', 350), ('turn_6', 375), ('final', 375)):
            self.change(name, lambda s: target(s).update(progress=progress, improvement_id=-1,
                                                       improvement_type=None, yields=[2, 0, 0]))
        with self.assertRaisesRegex(run.Refused, 'did not complete'):
            self.effects()
        fake_evidence(self.directory, self.exp)
        self.change('after_build', lambda s: next(u for u in s['players'][0]['units'] if u['id'] == 2000).update(moves=60))
        with self.assertRaisesRegex(run.Refused, 'did not spend'):
            self.effects()

    def test_zero_effective_build_time_requires_immediate_actual_completion(self):
        build = next(c for c in self.exp['actions'] if c['type'] == 'build')
        names = ['initial', 'final'] + [c['params']['name'] for c in self.exp['actions'] if c['type'] == 'checkpoint']
        after = {'final'} | {c['params']['name'] for c in self.exp['actions']
                            if c['type'] == 'checkpoint' and c['seq'] > build['seq']}
        for name in names:
            def mutate(state):
                plot = state['diagnostics']['work']['plots'][-1]
                plot['build_time'][0]['value'] = 0
                if name in after:
                    plot.update(progress=0, improvement_id=0, improvement_type='IMPROVEMENT_FARM', yields=[3, 0, 0])
            self.change(name, mutate)
        self.effects()
        self.change('after_build', lambda s: s['diagnostics']['work']['plots'][-1].update(
            improvement_id=-1, improvement_type=None, yields=[2, 0, 0]))
        with self.assertRaises(run.Refused):
            self.effects()

    def test_only_first_build_boundary_may_restore_movement_without_work(self):
        def restoration():
            fake_evidence(self.directory, self.exp)
            mission = dict(type=33, data1=1, data2=-1, flags=0, push_turn=2)
            for name in ('after_build', 'turn_3'):
                self.change(name, lambda s: s['diagnostics'].update(ai=dict(players=[dict(id=0,
                    units=[dict(id=2000, mission=mission)])])))
            self.change('turn_3', lambda s: s['diagnostics']['work']['plots'][-1].update(progress=100))

        restoration()
        self.effects()
        cases = [('turn_3', lambda s: next(u for u in s['players'][0]['units'] if u['id'] == 2000).update(moves=0)),
                 ('turn_3', lambda s: s['diagnostics']['ai']['players'][0]['units'][0]['mission'].update(data1=2)),
                 ('turn_3', lambda s: s['diagnostics']['coverage']['missing'].update({'diagnostics.ai': 'unavailable'})),
                 ('after_build', lambda s: s['diagnostics'].pop('ai')),
                 ('turn_4', lambda s: s['diagnostics']['work']['plots'][-1].update(progress=100))]
        for name, mutate in cases:
            restoration()
            self.change(name, mutate)
            with self.assertRaises(run.Refused):
                self.effects()

    def test_exact_journal_city_build_identity_and_named_ack_are_required(self):
        path = self.directory / 'commands.jsonl'
        original = path.read_text()
        journal = [json.loads(line) for line in original.splitlines()]
        train = next(i for i, c in enumerate(journal) if c['type'] == 'train')
        build = next(i for i, c in enumerate(journal) if c['type'] == 'build')
        for index, key, value in [(train, 'unit', 42), (train, 'params', dict(x=3, y=3, unit_type='UNIT_WORKER')),
                (train, 'params', dict(city=99, x=3, y=3, unit_type='UNIT_WORKER')),
                (build, 'unit', 2001), (build, 'params', dict(x=4, y=3, build='BUILD_MINE'))]:
            changed = copy.deepcopy(journal)
            changed[index][key] = value
            write_lines(path, changed)
            self.assertTrue(run.check_experiment_run(self.directory, self.exp))
        path.write_text(original.rstrip('\n'))
        self.assertTrue(run.check_experiment_run(self.directory, self.exp))
        fake_evidence(self.directory, self.exp)
        checkpoint = next(c for c in self.exp['actions'] if c['params'].get('name') == 'after_build')
        self.change(f'step_{checkpoint["seq"]}', lambda s: s['diagnostics']['work']['plots'][-1].update(progress=101))
        self.assertTrue(any('differs from acknowledgment' in p for p in
                            run.check_session_run(self.directory, self.exp['actions'], 1234)))

    def test_train_city_comes_from_last_ack_and_work_rng_and_unknown_fields_stay_compared(self):
        train = next(c for c in self.exp['actions'] if c['type'] == 'train')
        self.change(f'step_{train["seq"] - 1}', lambda s: s['players'][0]['cities'][0].update(id=43))
        self.assertTrue(run.check_session_run(self.directory, self.exp['actions'], 1234))
        base = snapdiff.load(self.directory / 'snap_final.json')
        base['diagnostics']['rng'] = dict(sync=dict(seed='12345', call_count=6))
        mutations = [lambda s: s['diagnostics']['work']['plots'][-1].update(progress=1),
                     lambda s: s['diagnostics']['work']['plots'][-1].update(yields=[3, 1, 0]),
                     lambda s: s['diagnostics']['work']['build'].update(id=9),
                     lambda s: s['diagnostics']['rng']['sync'].update(call_count=7),
                     lambda s: s['players'][0]['units'][-1].update(id=2001),
                     lambda s: s['diagnostics']['work'].update(unknown_observed_field=1)]
        for mutate in mutations:
            changed = copy.deepcopy(base)
            mutate(changed)
            self.assertIsNotNone(snapdiff.first_diff(base, changed))


@unittest.skipUnless(os.environ.get('CIV5_WORK_REAL') == '1', 'REAL ENGINE Worker checks require CIV5_WORK_REAL=1')
class RealWork(unittest.TestCase):
    """[REAL ENGINE] Run serially using the observed fixed fixture and existing private harness."""

    @classmethod
    def setUpClass(cls):
        test_session.RealSession.setUpClass()

    def setUp(self):
        self.host = test_session.RealSession()
        self.addCleanup(self.host.doCleanups)
        self.exp = run.read_experiment(EXPERIMENT)
        self.args = ['--experiment', str(EXPERIMENT), '--map', self.host.map]
        for key, value in self.host.inputs.items():
            self.args.extend(['--' + key.replace('_', '-'), value])
        run.prepare_experiment(run.parse(self.args))

    def test_training_and_farm_repeat_and_batch_session_match(self):
        host = self.host
        if not os.path.isfile(host.client):
            self.skipTest(f'Rust client missing: {host.client}')
        batch_code, batch = run.main(self.args)
        session_code, sessions = run.main(self.args + ['--session-client', host.client])
        self.assertEqual((batch_code, session_code), (0, 0))
        self.assertEqual(len({record['pid'] for record in batch + sessions}), 6)
        journals = []
        for record in batch + sessions:
            for claim in ('execution', 'repeatability'):
                self.assertEqual(record[claim]['status'], 'PASS')
            self.assertEqual(record['conformance']['status'], 'NOT_CHECKED')
            self.assertEqual(run.check_experiment_run(record['run_dir'], self.exp), [])
            journals.append([json.loads(line) for line in
                             Path(record['run_dir'], 'commands.jsonl').read_text().splitlines()])
        for journal in journals[1:]:
            self.assertIsNone(snapdiff.first_diff(journals[0], journal))
        names = {p.name for p in Path(batch[0]['run_dir']).glob('snap_*.json')}
        names.update(run.snapshot_names(self.exp['actions']))
        self.assertEqual(run.compare_snapshots([batch[0]['run_dir'], sessions[0]['run_dir']], names, expected_only=True)[1], [])

    def test_rejected_training_and_building_preserve_state_then_continue(self):
        host = self.host
        previous = host.start('worker-rejections', ['--intro-greeting', 'close', '--seed', str(self.exp['seed'])])
        seq, rejected, journal = 0, [], []

        def request(body, status):
            nonlocal seq, previous
            seq += 1
            response = host.send(f'1 {seq} {body}')
            self.assertEqual((response['id'], response['status']), (seq, status), response)
            current = host.snapshot(response)
            if status == 'rejected':
                self.assertIsNotNone(response['error'])
                self.assertIsNone(snapdiff.first_diff(previous, current), response)
                rejected.append(dict(request=f'1 {seq} {body}', response=response, unchanged=True))
            previous = current

        for body in ('0 initial 0 -1 train 3 3 UNIT_WORKER',
                     '1 human_active 0 -1 train 3 3 UNIT_WORKER',
                     '0 human_active 1 -1 train 3 3 UNIT_WORKER',
                     '0 human_active 0 -1 train 3 3 UNIT_WORKER',
                     '0 human_active 0 1002 build 3 3 BUILD_FARM',
                     '0 human_active 0 1005 build 12 6 BUILD_FARM',
                     '0 human_active 0 2147483647 build 3 3 BUILD_FARM',
                     '0 human_active 0 -1 build 3 3 BUILD_FARM'):
            request(body, 'rejected')
        for action in self.exp['actions']:
            city = run.production_city(previous, action) if action['type'] in ('production', 'train') else None
            if action['type'] == 'train':
                prefix = f'{action["turn"]} human_active {action["player"]}'
                xy = f'{action["params"]["x"]} {action["params"]["y"]}'
                request(f'{prefix} {city} train {xy} UNIT_DOES_NOT_EXIST', 'rejected')
                request(f'{prefix} {city} train {xy} UNIT_TANK', 'rejected')
                request(f'{prefix} 2147483647 train {xy} UNIT_WORKER', 'rejected')
                request(f'{prefix} {city} train 0 0 UNIT_WORKER', 'rejected')
            if action['type'] == 'build':
                prefix = f'{action["turn"]} human_active {action["player"]} {action["unit"]} build'
                xy = f'{action["params"]["x"]} {action["params"]["y"]}'
                request(f'{prefix} {xy} BUILD_MINE', 'rejected')
                request(f'{prefix} 0 0 BUILD_FARM', 'rejected')
                request(f'{action["turn"] + 1} human_active {action["player"]} {action["unit"]} build {xy} BUILD_FARM', 'rejected')
                request(f'{action["turn"]} initial {action["player"]} {action["unit"]} build {xy} BUILD_FARM', 'rejected')
            outgoing = dict(action, seq=seq + 1, unit=city if city is not None else action['unit'])
            request(run.action_text([outgoing]).strip().split(' ', 1)[1], 'ok')
            canonical = dict(action, seq=len(journal) + 1)
            if city is not None:
                canonical['params'] = dict(action['params'], city=city)
            journal.append(canonical)
            if action['type'] == 'train':
                request(run.action_text([outgoing]).strip().split(' ', 1)[1], 'rejected')
            if action['type'] == 'build':
                self.assertEqual(run.player_entities(previous, action['player'], 'units')[action['unit']]['moves'], 0)
                request(run.action_text([outgoing]).strip().split(' ', 1)[1], 'rejected')
        build = next(c for c in self.exp['actions'] if c['type'] == 'build')
        request(f'{previous["turn"]} human_active {build["player"]} {build["unit"]} build '
                f'{build["params"]["x"]} {build["params"]["y"]} BUILD_FARM', 'rejected')
        closed = host.send(f'1 {seq + 1} close')
        self.assertEqual(closed['status'], 'closed')
        self.assertIsNone(snapdiff.first_diff(previous, host.snapshot(closed)))
        self.assertEqual(host.proc.wait(timeout=10), 0)
        result = snapdiff.load(Path(host.directory, 'result.json'))
        self.assertEqual((result['status'], result['stages']['teardown']), ('pass', 'pass'))
        actual = [json.loads(line) for line in Path(host.directory, 'commands.jsonl').read_text().splitlines()]
        self.assertIsNone(snapdiff.first_diff(journal, actual))
        self.assertEqual(run.check_experiment_run(host.directory, self.exp), [])
        write(Path(host.directory, 'rejections.json'), rejected)

    def test_full_and_final_only_observation_preserve_gameplay(self):
        snapshots = []
        for mode in ('full', 'final'):
            directory, args = self.host.prepare('worker-observer-' + mode)
            actions = Path(directory, 'actions.txt')
            actions.write_text(run.action_text(self.exp['actions']), encoding='ascii')
            args += ['--actions', str(actions), '--diagnostics', mode, '--intro-greeting', 'close',
                     '--seed', str(self.exp['seed'])]
            with open(Path(directory, 'host.log'), 'wb') as log:
                result = subprocess.run([self.host.inputs['host'], *args], cwd=directory,
                                        stdout=log, stderr=log, timeout=120)
            evidence = snapdiff.load(Path(directory, 'result.json'))
            self.assertEqual((result.returncode, evidence['status']), (0, 'pass'))
            snapshots.append(snapdiff.load(Path(directory, 'snap_final.json')))
            self.assertEqual(snapshots[-1]['turn'], self.exp['actions'][-1]['turn'])
            if mode == 'final':
                self.assertEqual({p.name for p in Path(directory).glob('snap_*.json')}, {'snap_final.json'})
        self.assertIsNone(snapdiff.first_diff(*snapshots))


if __name__ == '__main__':
    unittest.main()
