"""P2.3 pure checks. Synthetic turns/IDs/yields are not a real-engine fixture."""
import copy
import json
import os
from pathlib import Path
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
    """[PURE/FAKE] Fixed fixture, exact wire/journal fields and acknowledgments; effects are pinned (pins.py)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='worker-fake-')
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.exp = synthetic_experiment()
        fake_evidence(self.directory, self.exp)

    def change(self, name, mutate):
        path = self.directory / f'snap_{name}.json'
        state = snapdiff.load(path)
        mutate(state)
        write(path, state)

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


if __name__ == '__main__':
    unittest.main()
