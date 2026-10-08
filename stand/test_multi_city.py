"""P2.5 multiple-city evidence checks. Synthetic timings and IDs are never an engine fixture."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from stand.test_city import EXPERIMENT, write, write_lines
from stand.test_policy import policies
from stand.test_stand import run, snapdiff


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

    def effects(self):
        run.check_city_effects(self.directory, self.exp, turns=5, require_completed=True)

    def change(self, name, mutate):
        path = self.directory / f'snap_{name}.json'
        state = snapdiff.load(path)
        mutate(state)
        write(path, state)

    def test_two_city_queues_keep_separate_progress_and_completed_settler_birth(self):
        self.effects()
        self.assertEqual(run.check_experiment_run(self.directory, self.exp), [])
        self.assertEqual(run.check_session_run(self.directory, self.exp['actions'], 1234), [])
        state = snapdiff.load(self.directory / 'snap_final.json')
        cities = state['diagnostics']['economy']['players'][0]['cities']
        self.assertEqual(cities[0]['built_buildings'], ['BUILDING_MONUMENT', 'BUILDING_GRANARY'])
        self.assertEqual((cities[1]['production']['type'], cities[1]['production']['progress100']), ('BUILDING_MONUMENT', 200))

    def test_founding_requires_settler_consumption_exact_city_delta_and_matching_owner_position(self):
        cases = [lambda s: s['players'][0]['units'].append(dict(id=2000, type='UNIT_SETTLER', x=6, y=3)),
                 lambda s: s['players'][0]['cities'].pop(),
                 lambda s: s['players'][0]['cities'].pop(0),
                 lambda s: s['players'][0]['cities'].append(dict(id=44, x=7, y=3)),
                 lambda s: s['players'][0]['cities'][1].update(x=7),
                 lambda s: s['diagnostics']['economy']['players'][0]['cities'][1].update(owner=1),
                 lambda s: s['diagnostics']['economy']['players'][0]['cities'][1].update(x=7)]
        for mutate in cases:
            fake_evidence(self.directory, self.exp)
            self.change('after_found_2', mutate)
            with self.assertRaises(run.Refused):
                self.effects()

    def test_first_missing_city_or_birth_effect_fails_even_when_later_evidence_recovers(self):
        cases = [('turn_3', lambda s: s['players'][0].update(units=[])),
                 ('before_found_2', lambda s: s['players'][0]['units'][0].update(type='UNIT_WORKER')),
                 ('turn_4', lambda s: s['players'][0]['cities'].pop()),
                 ('turn_4', lambda s: s['players'][0]['units'].append(dict(id=2000, type='UNIT_SETTLER', x=6, y=3))),
                 ('turn_4', lambda s: s['diagnostics']['economy']['players'][0]['cities'][0]['built_buildings'].remove('BUILDING_MONUMENT'))]
        for name, mutate in cases:
            fake_evidence(self.directory, self.exp)
            self.change(name, mutate)
            with self.assertRaises(run.Refused):
                self.effects()

    def test_second_city_cannot_borrow_capital_completion_or_idle_before_completion(self):
        for name in ('after_production_2', 'turn_4'):
            for mutate in (lambda p: p.update(kind='none', id=-1, type=None, progress100=None, cost=None),
                           lambda p: p.update(type='BUILDING_GRANARY')):
                fake_evidence(self.directory, self.exp)
                self.change(name, lambda s: mutate(s['diagnostics']['economy']['players'][0]['cities'][1]['production']))
                with self.assertRaises(run.Refused):
                    self.effects()
        fake_evidence(self.directory, self.exp)
        self.change('turn_4', lambda s: s['diagnostics']['economy']['players'][0]['cities'][1]['production'].update(progress100=0))
        with self.assertRaises(run.Refused):
            self.effects()

    def test_second_city_journal_must_resolve_its_own_observed_id(self):
        journal = [json.loads(line) for line in (self.directory / 'commands.jsonl').read_text().splitlines()]
        selected = next(c for c in journal if c['type'] == 'production' and c['params']['x'] == 6)
        self.assertEqual(selected['params']['city'], 43)
        selected['params']['city'] = 42
        write_lines(self.directory / 'commands.jsonl', journal)
        self.assertTrue(run.check_experiment_run(self.directory, self.exp))

    def test_undeclared_or_untrained_settler_cannot_create_a_city(self):
        for kind in ('found', 'train'):
            self.exp = synthetic_experiment()
            self.exp['actions'] = [dict(c, type='skip', unit=2000, params={})
                                   if c['type'] == kind and c['unit'] != 1001 else c for c in self.exp['actions']]
            with self.assertRaises(run.Refused):
                self.effects()

    def test_each_new_city_requires_its_own_explicit_production_choice(self):
        self.exp['actions'] = [dict(c, type='skip', unit=1002, params={})
                               if c['type'] == 'production' and c['params']['x'] == 6 else c for c in self.exp['actions']]
        with self.assertRaisesRegex(run.Refused, 'every founded city'):
            self.effects()


if __name__ == '__main__':
    unittest.main()
