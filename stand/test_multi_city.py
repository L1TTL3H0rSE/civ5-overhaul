"""P2.5 multiple-city evidence checks. Synthetic timings and IDs are never an engine fixture."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from stand.test_city import EXPERIMENT, write, write_lines
from stand.test_policy import policies
from stand.test_stand import run, snapdiff
from stand import test_session

DEVELOPMENT_EXPERIMENT = Path(__file__).resolve().parent / 'scenarios' / 'tiny_hill_two_city_fifty_turns.json'


def synthetic_experiment():
    exp = run.read_experiment(EXPERIMENT)
    exp['name'], exp['actions'] = 'synthetic_two_city', []

    def add(turn, kind, params=None, unit=-1):
        exp['actions'].append(dict(seq=len(exp['actions'])+1, turn=turn, phase='human_active',
                                  player=0, unit=unit, type=kind, params=params or {}))

    add(0, 'found', unit=1001)
    add(0, 'checkpoint', dict(name='after_found'))
    add(0, 'research', dict(tech='TECH_POTTERY'))
    add(0, 'production', dict(x=3, y=3, building='BUILDING_MONUMENT'))
    add(0, 'checkpoint', dict(name='after_choices'))
    for turn in range(5):
        if turn == 1:
            add(turn, 'train', dict(x=3, y=3, unit_type='UNIT_SETTLER'))
            add(turn, 'checkpoint', dict(name='after_train'))
            add(turn, 'research', dict(tech='TECH_MINING'))
            add(turn, 'checkpoint', dict(name='after_research'))
        if turn == 3:
            add(turn, 'move', dict(x=6, y=3), unit=2000)
            add(turn, 'checkpoint', dict(name='before_found_2'))
            add(turn, 'found', unit=2000)
            add(turn, 'checkpoint', dict(name='after_found_2'))
            add(turn, 'production', dict(x=6, y=3, building='BUILDING_MONUMENT'))
            add(turn, 'checkpoint', dict(name='after_production_2'))
            add(turn, 'production', dict(x=3, y=3, building='BUILDING_GRANARY'))
            add(turn, 'checkpoint', dict(name='after_capital_production'))
        add(turn, 'end_turn')
        add(turn+1, 'checkpoint', dict(name=f'turn_{turn+1}'))
    exp['conformance']['checkpoints'] = [c['params']['name'] for c in exp['actions'] if c['type'] == 'checkpoint']
    return exp


def fake_evidence(directory, exp):
    idle = dict(id=-1, type=None, progress100=None, cost=None)
    human = dict(id=0, cities=[], units=[dict(id=1001, type='UNIT_SETTLER', x=3, y=3, moves=120)])
    economy = dict(id=0, blocking_type=-1, known_techs=[], research=dict(idle), cities=[], policies=policies())
    state = dict(version=2, turn=0, active_player=0, players=[human], diagnostics=dict(
        economy=dict(version=1, players=[economy]), coverage=dict(observed=['diagnostics.economy'], missing={})))
    journal, entries = [], []

    def response(seq, status, name, phase='human_active'):
        write(Path(directory, name), state)
        entries.append(dict(direction='response', line=json.dumps(dict(version=1, id=seq, status=status,
            pid=1234, turn=state['turn'], active_player=0, phase=phase, snapshot=name, error=None))))

    response(0, 'ready', 'snap_initial.json', 'initial')
    for action in exp['actions']:
        kind, params = action['type'], action['params']
        city_id = run.production_city(state, action) if kind in ('production', 'train') else None
        outgoing = dict(action, unit=city_id) if city_id is not None else action
        entries.append(dict(direction='request', line='1 ' + run.action_text([outgoing]).strip()))
        if kind == 'found':
            settler = next(u for u in human['units'] if u['id'] == action['unit'])
            city_id = 42 + len(human['cities'])
            human['cities'].append(dict(id=city_id, x=settler['x'], y=settler['y'], pop=1))
            economy['cities'].append(dict(id=city_id, owner=0, x=settler['x'], y=settler['y'],
                                          production=dict(idle, kind='none'), built_buildings=[]))
            human['units'].remove(settler)
        elif kind == 'research':
            economy['research'] = dict(id=7 if params['tech'] == 'TECH_POTTERY' else 8,
                type=params['tech'], progress100=0, cost=1 if params['tech'] == 'TECH_POTTERY' else 4)
        elif kind in ('production', 'train'):
            city = next(c for c in economy['cities'] if c['id'] == city_id)
            city['production'] = dict(kind='unit' if kind == 'train' else 'building', id=11 if kind == 'train' else 15,
                type=params.get('unit_type', params.get('building')), progress100=0,
                cost=2 if kind == 'train' else 4 if city_id == 43 else 1)
        elif kind == 'move':
            next(u for u in human['units'] if u['id'] == action['unit']).update(x=params['x'], y=params['y'], moves=60)
        elif kind == 'end_turn':
            state['turn'] += 1
            research = economy['research']
            if research['id'] != -1:
                research['progress100'] += 100
                if research['progress100'] >= research['cost'] * 100:
                    economy['known_techs'].append(research['type'])
                    economy['research'] = dict(idle)
            for city in economy['cities']:
                production = city['production']
                if production['id'] == -1:
                    continue
                production['progress100'] += 100
                if production['progress100'] >= production['cost'] * 100:
                    if production['kind'] == 'unit':
                        human['units'].append(dict(id=2000, type='UNIT_SETTLER', x=4, y=3, moves=120))
                    else:
                        city['built_buildings'].append(production['type'])
                    city['production'] = dict(idle, kind='none')
        elif kind == 'checkpoint':
            write(Path(directory, 'snap_' + params['name'] + '.json'), state)
        journal.append(dict(action, params=dict(params, city=city_id)) if kind in ('production', 'train') else action)
        response(action['seq'], 'ok', f'snap_step_{action["seq"]}.json')
    entries.append(dict(direction='request', line=f'1 {len(exp["actions"])+1} close'))
    response(len(exp['actions'])+1, 'closed', 'snap_final.json')
    write_lines(Path(directory, 'commands.jsonl'), journal)
    write_lines(Path(directory, 'protocol.jsonl'), entries)


class MultipleCityRunner(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='cities-fake-')
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.exp = synthetic_experiment()
        fake_evidence(self.directory, self.exp)

    def test_fifty_turn_fixture_is_separate_and_contains_only_observed_explicit_choices(self):
        development = run.read_experiment(DEVELOPMENT_EXPERIMENT)
        old = run.read_experiment(EXPERIMENT)
        self.assertEqual(development['fixture']['sha256'], 'a11b92d51a83a1894e01c8400f4fea216a8b35a19cb74c5e0a138b587f9dfd19')
        self.assertNotEqual(development['fixture'], old['fixture'])
        self.assertEqual((development['seed'], development['repeat'], len(development['actions'])), (12345, 3, 279))
        self.assertEqual(development['environment']['dll_sha256'], 'eb49c2087c25118f929254d418cca371bc30969c1c6a041e0cd10e3a9c0a11c8')
        self.assertFalse(development['conformance']['required'])
        self.assertEqual([a['turn'] for a in development['actions'] if a['type'] == 'end_turn'], list(range(50)))
        self.assertEqual([(a['turn'], a['unit']) for a in development['actions'] if a['type'] == 'found'], [(0, 1001), (45, 1030)])
        self.assertEqual([(a['turn'], a['params']['unit_type']) for a in development['actions'] if a['type'] == 'train'],
                         [(13, 'UNIT_WORKER'), (29, 'UNIT_SETTLER')])
        self.assertEqual([(a['turn'], a['params']['branch']) for a in development['actions'] if a['type'] == 'policy_branch'],
                         [(26, 'POLICY_BRANCH_TRADITION'), (41, 'POLICY_BRANCH_HONOR')])
        self.assertEqual([(a['turn'], a['params']['target_unit']) for a in development['actions'] if a['type'] == 'attack'],
                         [(45, 1017), (47, 1033)])
        self.assertEqual([(a['turn'], a['params']['promotion']) for a in development['actions'] if a['type'] == 'promote'],
                         [(48, 'PROMOTION_SHOCK_1')])

    def test_second_city_journal_must_resolve_its_own_observed_id(self):
        journal = [json.loads(line) for line in (self.directory / 'commands.jsonl').read_text().splitlines()]
        selected = next(c for c in journal if c['type'] == 'production' and c['params']['x'] == 6)
        self.assertEqual(selected['params']['city'], 43)
        selected['params']['city'] = 42
        write_lines(self.directory / 'commands.jsonl', journal)
        self.assertTrue(run.check_experiment_run(self.directory, self.exp))


@unittest.skipUnless(os.environ.get('CIV5_DEVELOPMENT_REAL') == '1', 'REAL ENGINE development requires CIV5_DEVELOPMENT_REAL=1')
class RealDevelopment(unittest.TestCase):
    """[REAL ENGINE] The observed fifty-turn script uses the established private-process harness."""

    @classmethod
    def setUpClass(cls):
        test_session.RealSession.setUpClass()

    def setUp(self):
        self.host = test_session.RealSession()
        self.addCleanup(self.host.doCleanups)
        self.exp = run.read_experiment(DEVELOPMENT_EXPERIMENT)
        self.host.map = str((DEVELOPMENT_EXPERIMENT.parent / self.exp['fixture']['path']).resolve())
        self.args = ['--experiment', str(DEVELOPMENT_EXPERIMENT), '--map', self.host.map]
        for key, value in self.host.inputs.items():
            self.args.extend(['--' + key.replace('_', '-'), value])
        run.prepare_experiment(run.parse(self.args))

    def test_rejections_preserve_state_and_both_city_choices_continue(self):
        host = self.host
        state = host.start('development-rejections', ['--intro-greeting', 'close', '--seed', str(self.exp['seed'])])
        seq, journal, rejected = 0, [], []

        def request(body, status):
            nonlocal seq, state
            seq += 1
            line = f'1 {seq} {body}'
            response = host.send(line)
            self.assertEqual((response['id'], response['status']), (seq, status), response)
            current = host.snapshot(response)
            if status == 'rejected':
                self.assertIsNotNone(response['error'])
                self.assertIsNone(snapdiff.first_diff(state, current), response)
                rejected.append(dict(request=line, response=response, unchanged=True))
            state = current

        for body in ('0 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_HONOR',
                     '0 human_active 0 1002 found -1 -1 -',
                     '0 human_active 0 2147483647 found -1 -1 -'):
            request(body, 'rejected')
        for action in self.exp['actions']:
            kind, params, turn = action['type'], action['params'], action['turn']
            city = run.production_city(state, action) if kind in ('production', 'train') else None
            if kind == 'policy_branch':
                self.assertEqual(snapdiff.get_path(state, 'diagnostics.economy.players[id=0].blocking_type'), 0)
                request(f'{turn} human_active 0 -1 end_turn -1 -1 -', 'rejected')
            if kind == 'found':
                request(f'{turn+1} human_active 0 {action["unit"]} found -1 -1 -', 'rejected')
                request(f'{turn} initial 0 {action["unit"]} found -1 -1 -', 'rejected')
            if kind == 'production' and params['x'] == 7:
                request(f'{turn} human_active 0 1007 production 7 3 {params["building"]}', 'rejected')
                request(f'{turn} human_active 0 {city} production 7 3 BUILDING_DOES_NOT_EXIST', 'rejected')
            if kind == 'attack':
                request(f'{turn} human_active 0 {action["unit"]} attack {params["x"]} {params["y"]} 63:2147483647', 'rejected')
            if kind == 'promote':
                request(f'{turn} human_active 0 {action["unit"]} promote -1 -1 PROMOTION_SHOCK_2', 'rejected')
            outgoing = dict(action, seq=seq+1, unit=city if city is not None else action['unit'])
            body = run.action_text([outgoing]).strip().split(' ', 1)[1]
            request(body, 'ok')
            if kind == 'checkpoint':
                named = snapdiff.load(Path(host.directory, f'snap_{params["name"]}.json'))
                self.assertIsNone(snapdiff.first_diff(named, state))
            canonical = dict(action, seq=len(journal)+1)
            if city is not None:
                canonical['params'] = dict(params, city=city)
            journal.append(canonical)
            if kind in ('found', 'train', 'production', 'policy_branch', 'attack', 'promote'):
                request(body, 'rejected')
        closed = host.send(f'1 {seq+1} close')
        self.assertEqual(closed['status'], 'closed')
        self.assertIsNone(snapdiff.first_diff(state, host.snapshot(closed)))
        self.assertEqual(host.proc.wait(timeout=10), 0)
        result = snapdiff.load(Path(host.directory, 'result.json'))
        self.assertEqual((result['status'], result['stages']['teardown']), ('pass', 'pass'))
        actual = [json.loads(line) for line in Path(host.directory, 'commands.jsonl').read_text().splitlines()]
        self.assertIsNone(snapdiff.first_diff(journal, actual))
        self.assertEqual(run.check_experiment_run(host.directory, self.exp), [])
        write(Path(host.directory, 'rejections.json'), rejected)


if __name__ == '__main__':
    unittest.main()
