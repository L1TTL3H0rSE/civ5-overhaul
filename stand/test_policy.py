"""P2.2 pure evidence checks. Synthetic state is never real-engine proof."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from stand.test_city import EXPERIMENT as CITY_EXPERIMENT, fake_evidence as city_evidence, write, write_lines
from stand.test_stand import HERE, run, snapdiff
from stand import test_session


EXPERIMENT = Path(HERE, 'scenarios', 'tiny_map_policy_completion.json')


def policies():
    return dict(version=1, culture100=0, next_cost=25, free=0, owned=[], branches=[
        dict(id=0, type='POLICY_BRANCH_TRADITION', opener='POLICY_TRADITION', unlocked=False),
        dict(id=1, type='POLICY_BRANCH_LIBERTY', opener='POLICY_LIBERTY', unlocked=False),
        dict(id=2, type='POLICY_BRANCH_FREEDOM', opener=None, unlocked=False)])


def fake_evidence(directory, exp):
    """Adapt the city harness with synthetic completion/budget values, not engine observations."""
    city_evidence(directory, exp)
    choice, = [c for c in exp['actions'] if c['type'] == 'policy_branch']
    researches = [c for c in exp['actions'] if c['type'] == 'research']
    productions = [c for c in exp['actions'] if c['type'] == 'production']
    final_turn = max(c['turn'] + (c['type'] == 'end_turn') for c in exp['actions'])
    research_completions = [(c['params']['tech'], researches[i + 1]['turn'] if i + 1 < len(researches)
                            else final_turn if c['turn'] < final_turn else None) for i, c in enumerate(researches)]
    production_completions = [(c['params']['building'], productions[i + 1]['turn'] if i + 1 < len(productions)
                              else final_turn if i == 0 else None) for i, c in enumerate(productions)]
    checkpoints = {f'snap_{c["params"]["name"]}.json': c['seq']
                   for c in exp['actions'] if c['type'] == 'checkpoint'}
    for path in Path(directory).glob('snap_*.json'):
        state = snapdiff.load(path)
        seq = (0 if path.name == 'snap_initial.json' else len(exp['actions']) + 1
               if path.name == 'snap_final.json' else int(path.stem[10:])
               if path.name.startswith('snap_step_') else checkpoints[path.name])
        player = state['diagnostics']['economy']['players'][0]
        player['policies'] = budget = policies()
        adopted = seq >= choice['seq']
        budget['culture100'] = state['turn'] * 2500 // choice['turn'] - (2500 if adopted else 0)
        player['blocking_type'] = 0 if state['turn'] == choice['turn'] and not adopted else -1
        if adopted:
            budget.update(next_cost=45, owned=['POLICY_TRADITION'])
            budget['branches'][0]['unlocked'] = True
        player['known_techs'] = [symbol for symbol, turn in research_completions if turn is not None and state['turn'] >= turn]
        if player['research']['type'] in player['known_techs']:
            player['research'] = dict(id=-1, type=None, progress100=None, cost=None)
        for city in player['cities']:
            city['built_buildings'] = [symbol for symbol, turn in production_completions if turn is not None and state['turn'] >= turn]
            if city['production']['type'] in city['built_buildings']:
                city['production'] = dict(kind='none', id=-1, type=None, progress100=None, cost=None)
        write(path, state)


class PolicySchema(unittest.TestCase):
    """[PURE] Strict action grammar and additive policy diagnostics."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='policy-schema-')
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.exp = run.read_experiment(CITY_EXPERIMENT)
        city_evidence(self.directory, self.exp)

    def test_fixed_timeline_preserves_pins_and_requires_completed_evidence(self):
        exp = run.read_experiment(EXPERIMENT)
        for key in ('fixture', 'environment', 'intro_greeting', 'seed', 'repeat'):
            self.assertEqual(exp[key], self.exp[key])
        self.assertFalse(exp['conformance']['required'])
        self.assertEqual(len(exp['actions']), 130)
        self.assertEqual([c['turn'] for c in exp['actions'] if c['type'] == 'end_turn'], list(range(29)))
        self.assertEqual([c['unit'] for c in exp['actions'] if c['type'] == 'skip'], [1002, 1003] * 29)
        self.assertEqual([(c['turn'], c['params']) for c in exp['actions'] if c['type'] == 'research'],
                         [(0, {'tech': 'TECH_POTTERY'}), (10, {'tech': 'TECH_MINING'}),
                          (20, {'tech': 'TECH_ANIMAL_HUSBANDRY'})])
        self.assertEqual([(c['turn'], c['params']) for c in exp['actions'] if c['type'] == 'production'],
                         [(0, {'x': 3, 'y': 3, 'building': 'BUILDING_MONUMENT'}),
                          (17, {'x': 3, 'y': 3, 'building': 'BUILDING_GRANARY'})])
        self.assertEqual([(c['turn'], c['params']) for c in exp['actions'] if c['type'] == 'policy_branch'],
                         [(28, {'branch': 'POLICY_BRANCH_TRADITION'})])
        self.assertTrue(all(len(line.split()) == 9 for line in run.action_text(exp['actions']).splitlines()))
        fake_evidence(self.directory, exp)
        self.assertEqual(run.check_experiment_run(self.directory, exp), [])
        self.assertEqual(run.check_session_run(self.directory, exp['actions'], 1234), [])
        (self.directory / 'snap_after_policy.json').unlink()
        self.assertTrue(run.check_experiment_run(self.directory, exp))

    def test_every_followup_progresses_and_all_completion_proofs_persist(self):
        exp = run.read_experiment(EXPERIMENT)
        cases = ['replace_unfinished_mining', 'idle_research_after_21', 'idle_production_after_21',
                 'mining_disappears_after_21', 'ah_disappears_at_29', 'granary_stalls_at_18',
                 'granary_id_changes_at_18', 'mining_progress_regresses_at_12', 'completed_granary_disappears']
        for case in cases:
            with self.subTest(case=case):
                fake_evidence(self.directory, exp)
                for path in self.directory.glob('snap_*.json'):
                    state = snapdiff.load(path)
                    turn = state['turn']
                    player = state['diagnostics']['economy']['players'][0]
                    if case == 'replace_unfinished_mining' and turn >= 20:
                        player['known_techs'] = [t for t in player['known_techs'] if t != 'TECH_MINING']
                        if turn == 20 and player['research']['type'] is None:
                            player['research'] = dict(id=7, type='TECH_MINING', progress100=1000, cost=35)
                    elif case == 'idle_research_after_21' and turn >= 21:
                        player['research'] = dict(id=-1, type=None, progress100=None, cost=None)
                        player['known_techs'] = [t for t in player['known_techs'] if t != 'TECH_ANIMAL_HUSBANDRY']
                    elif case == 'idle_production_after_21' and turn >= 21:
                        player['cities'][0]['production'] = dict(kind='none', id=-1, type=None, progress100=None, cost=None)
                    elif case == 'mining_disappears_after_21' and turn >= 21:
                        player['known_techs'] = [t for t in player['known_techs'] if t != 'TECH_MINING']
                    elif case == 'ah_disappears_at_29' and turn == 29:
                        player['known_techs'] = [t for t in player['known_techs'] if t != 'TECH_ANIMAL_HUSBANDRY']
                    elif case == 'granary_stalls_at_18' and turn == 18:
                        player['cities'][0]['production']['progress100'] = 0
                    elif case == 'granary_id_changes_at_18' and turn == 18:
                        player['cities'][0]['production']['id'] += 1
                    elif case == 'mining_progress_regresses_at_12' and turn == 12:
                        player['research']['progress100'] = 1
                    elif case == 'completed_granary_disappears' and turn == 20:
                        player['cities'][0]['built_buildings'].append('BUILDING_GRANARY')
                        player['cities'][0]['production'] = dict(kind='none', id=-1, type=None, progress100=None, cost=None)
                    write(path, state)
                problems = run.check_experiment_run(self.directory, exp)
                self.assertTrue(problems, case)
                self.assertTrue(any('city effects:' in problem for problem in problems), problems)
        fake_evidence(self.directory, exp)
        for name, techs in [('turn_20', ['TECH_POTTERY', 'TECH_MINING']),
                            ('turn_29', ['TECH_POTTERY', 'TECH_MINING', 'TECH_ANIMAL_HUSBANDRY'])]:
            player = snapdiff.load(self.directory / f'snap_{name}.json')['diagnostics']['economy']['players'][0]
            self.assertEqual(player['known_techs'], techs)
        self.assertEqual(run.check_experiment_run(self.directory, exp), [])

    def test_action_uses_exact_json_and_nine_wire_tokens(self):
        action = dict(seq=26, turn=5, phase='human_active', player=0, unit=-1,
                      type='policy_branch', params=dict(branch='POLICY_BRANCH_TRADITION'))
        self.exp['actions'].append(action)
        path = self.directory / 'policy.json'
        write(path, self.exp)
        parsed = run.read_experiment(path)['actions'][-1]
        self.assertEqual(run.action_text([parsed]),
                         '26 5 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION\n')
        for key, value in [('unit', 0), ('unit', True), ('phase', 'initial'), ('player', 64),
                           ('params', {}), ('params', {'branch': 0}),
                           ('params', {'branch': 'POLICY_TRADITION'}),
                           ('params', {'branch': 'POLICY_BRANCH_'}),
                           ('params', {'branch': 'POLICY_BRANCH_TRADITION extra'}),
                           ('params', {'branch': 'POLICY_BRANCH_TRADITION', 'free': True})]:
            with self.subTest(key=key, value=value):
                bad = copy.deepcopy(self.exp)
                bad['actions'][-1][key] = value
                write(path, bad)
                with self.assertRaises(run.Refused):
                    run.read_experiment(path)
        path.write_text(json.dumps(self.exp).replace('"branch": "POLICY_BRANCH_TRADITION"',
                        '"branch": "POLICY_BRANCH_TRADITION", "branch": "POLICY_BRANCH_LIBERTY"'))
        with self.assertRaises(run.Refused):
            run.read_experiment(path)

    def test_all_symbol_types_obey_the_shared_96_byte_limit(self):
        for kind, key, prefix, params in [('research', 'tech', 'TECH_', {}),
                                        ('production', 'building', 'BUILDING_', {'x': 3, 'y': 3}),
                                        ('policy_branch', 'branch', 'POLICY_BRANCH_', {})]:
            for size in (96, 97, 98):
                with self.subTest(kind=kind, size=size):
                    exp = copy.deepcopy(self.exp)
                    exp['actions'].append(dict(seq=26, turn=5, phase='human_active', player=0,
                        unit=-1, type=kind, params=dict(params, **{key: prefix + 'A' * (size - len(prefix))})))
                    path = self.directory / 'symbol.json'
                    write(path, exp)
                    if size == 96:
                        run.read_experiment(path)
                    else:
                        with self.assertRaises(run.Refused):
                            run.read_experiment(path)

    def test_policy_schema_is_additive_and_nullable_opener_is_valid(self):
        snapshot = snapdiff.load(self.directory / 'snap_initial.json')
        run.validate_economy(snapshot)
        with self.assertRaises(run.Refused):
            run.validate_economy(snapshot, require_policies=True)
        snapshot['diagnostics']['economy']['players'][0]['policies'] = policies()
        run.validate_economy(snapshot)
        run.validate_economy(snapshot, require_policies=True)

    def test_invalid_policy_diagnostics_and_missing_coverage_fail(self):
        base = snapdiff.load(self.directory / 'snap_initial.json')
        base['diagnostics']['economy']['players'][0]['policies'] = policies()
        changes = [
            lambda p: p.pop('culture100'),
            lambda p: p.update(version=True),
            lambda p: p.update(culture100=None),
            lambda p: p.update(culture100=-1),
            lambda p: p.update(next_cost=True),
            lambda p: p.update(free=1.0),
            lambda p: p.update(owned=['POLICY_TRADITION', 'POLICY_TRADITION']),
            lambda p: p.update(owned=['TECH_POTTERY']),
            lambda p: p.update(branches=None),
            lambda p: p['branches'].append(dict(p['branches'][0])),
            lambda p: p['branches'][0].update(id=True),
            lambda p: p['branches'][0].update(type='POLICY_TRADITION'),
            lambda p: p['branches'][1].update(type='POLICY_BRANCH_TRADITION'),
            lambda p: p['branches'][0].update(unlocked=1),
            lambda p: p['branches'][0].update(opener='TECH_POTTERY'),
            lambda p: p['branches'][0].update(extra=True),
        ]
        for index, mutate in enumerate(changes):
            with self.subTest(case=index):
                snapshot = copy.deepcopy(base)
                mutate(snapshot['diagnostics']['economy']['players'][0]['policies'])
                with self.assertRaises(run.Refused):
                    run.validate_economy(snapshot, require_policies=True)
        for gap in ('diagnostics', 'diagnostics.economy',
                    'diagnostics.economy.players[id=0].policies',
                    'diagnostics.economy.players[0].policies.culture100'):
            snapshot = copy.deepcopy(base)
            snapshot['diagnostics']['coverage']['missing'][gap] = 'getter unavailable'
            with self.assertRaises(run.Refused):
                run.validate_economy(snapshot, require_policies=True)
        del base['diagnostics']['coverage']
        with self.assertRaises(run.Refused):
            run.validate_economy(base, require_policies=True)


class MultiplePolicyEffects(unittest.TestCase):
    """[PURE] Synthetic independent budgets for two bracketed, cumulative branch choices."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='policies-fake-')
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.exp = run.read_experiment(CITY_EXPERIMENT)
        self.exp['name'] = 'synthetic_multiple_policies'
        declarations = [(1, 'checkpoint', dict(name='before_tradition')),
                        (1, 'policy_branch', dict(branch='POLICY_BRANCH_TRADITION')),
                        (1, 'checkpoint', dict(name='after_tradition')),
                        (1, 'end_turn', {}),
                        (2, 'checkpoint', dict(name='before_honor')),
                        (2, 'policy_branch', dict(branch='POLICY_BRANCH_HONOR')),
                        (2, 'checkpoint', dict(name='after_honor')),
                        (2, 'checkpoint', dict(name='retained'))]
        self.exp['actions'] = [dict(seq=seq, turn=turn, type=kind, params=params, phase='human_active', player=0, unit=-1)
                               for seq, (turn, kind, params) in enumerate(declarations, 1)]
        self.exp['conformance']['checkpoints'] = [c['params']['name'] for c in self.exp['actions'] if c['type'] == 'checkpoint']
        idle = dict(id=-1, type=None, progress100=None, cost=None)
        self.states = {}
        for name, turn, count, culture in [('initial', 0, 0, 0), ('before_tradition', 1, 0, 2500),
                                          ('after_tradition', 1, 1, 0), ('before_honor', 2, 1, 4500),
                                          ('after_honor', 2, 2, 0), ('retained', 2, 2, 0), ('final', 2, 2, 0)]:
            budget = policies()
            budget['branches'][1].update(type='POLICY_BRANCH_HONOR', opener='POLICY_HONOR')
            budget.update(culture100=culture, next_cost=[25, 45, 70][count], owned=['POLICY_TRADITION', 'POLICY_HONOR'][:count])
            for branch in budget['branches'][:count]:
                branch['unlocked'] = True
            self.states[name] = dict(version=2, turn=turn, active_player=0, diagnostics=dict(
                economy=dict(version=1, players=[dict(id=0, blocking_type=0 if name.startswith('before_') else -1,
                    known_techs=[], research=dict(idle), cities=[], policies=budget)]),
                coverage=dict(observed=['diagnostics.economy'], missing={})))
        self.write_states()

    def write_states(self):
        for name, state in self.states.items():
            write(self.directory / f'snap_{name}.json', state)

    def effects(self):
        run.check_policy_effects(self.directory, self.exp)

    def change(self, name, mutate):
        state = copy.deepcopy(self.states[name])
        mutate(state['diagnostics']['economy']['players'][0])
        write(self.directory / f'snap_{name}.json', state)

    def test_each_choice_spends_its_own_budget_and_preserves_both_openers(self):
        write(self.directory / 'experiment.json', self.exp)
        run.read_experiment(self.directory / 'experiment.json')
        self.effects()

    def test_second_choice_rejects_wrong_budget_blocker_identity_and_extra_effects(self):
        cases = [('before_honor', lambda p: p['policies'].update(culture100=4499)),
                 ('before_honor', lambda p: p['policies'].update(next_cost=25)),
                 ('before_honor', lambda p: p.update(blocking_type=-1)),
                 ('after_honor', lambda p: p.update(blocking_type=0)),
                 ('after_honor', lambda p: p['policies'].update(culture100=1)),
                 ('after_honor', lambda p: p['policies'].update(next_cost=45)),
                 ('after_honor', lambda p: p['policies'].update(free=1)),
                 ('after_honor', lambda p: p['policies']['branches'][1].update(id=99)),
                 ('after_honor', lambda p: p['policies']['branches'][2].update(unlocked=True)),
                 ('after_honor', lambda p: p['policies'].update(owned=['POLICY_TRADITION']))]
        for name, mutate in cases:
            with self.subTest(name=name, index=cases.index((name, mutate))):
                self.write_states()
                self.change(name, mutate)
                with self.assertRaises(run.Refused):
                    self.effects()

    def test_first_effect_cannot_disappear_or_be_recovered_only_at_a_later_checkpoint(self):
        for name in ('after_tradition', 'before_honor', 'after_honor', 'retained', 'final'):
            self.write_states()
            self.change(name, lambda p: p['policies']['owned'].remove('POLICY_TRADITION'))
            with self.assertRaises(run.Refused):
                self.effects()
        self.write_states()
        def drop_tradition(player):
            player['policies']['owned'].remove('POLICY_TRADITION')
            player['policies']['branches'][0].update(unlocked=False)
        for name in ('before_honor', 'after_honor', 'retained', 'final'):
            self.change(name, drop_tradition)
        with self.assertRaisesRegex(run.Refused, 'outside the declared choice'):
            self.effects()

    def test_second_choice_needs_adjacent_context_and_a_new_branch_with_an_opener(self):
        baseline = copy.deepcopy(self.exp)
        for key, value in [('type', 'skip'), ('turn', 3), ('player', 1)]:
            self.exp = copy.deepcopy(baseline)
            self.exp['actions'][4][key] = value
            with self.assertRaises(run.Refused):
                self.effects()
        for branch in ('POLICY_BRANCH_TRADITION', 'POLICY_BRANCH_FREEDOM', 'POLICY_BRANCH_UNKNOWN'):
            self.exp = copy.deepcopy(baseline)
            self.exp['actions'][5]['params']['branch'] = branch
            with self.assertRaises(run.Refused):
                self.effects()

    def test_historical_policy_fixture_cannot_expand_to_a_second_choice(self):
        self.exp['name'] = 'tiny_map_policy_completion'
        with self.assertRaisesRegex(run.Refused, 'exactly one Tradition'):
            self.effects()


class PolicyEffects(unittest.TestCase):
    """[FAKE] Deliberately synthetic seven-turn timeline tests evidence validation only."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='policy-effects-')
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.exp = run.read_experiment(CITY_EXPERIMENT)
        self.exp['name'] = 'synthetic_policy_effects'

        def add(turn, type, params=None, unit=-1):
            self.exp['actions'].append(dict(seq=len(self.exp['actions']) + 1, turn=turn,
                phase='human_active', player=0, unit=unit, type=type, params=params or {}))

        add(5, 'checkpoint', dict(name='before_policy'))
        add(5, 'policy_branch', dict(branch='POLICY_BRANCH_TRADITION'))
        add(5, 'checkpoint', dict(name='after_policy'))
        for turn in (5, 6):
            if turn == 6:
                add(turn, 'research', dict(tech='TECH_MINING'))
                add(turn, 'checkpoint', dict(name='after_research'))
            for unit in (1002, 1003):
                add(turn, 'skip', unit=unit)
            add(turn, 'end_turn')
            add(turn + 1, 'checkpoint', dict(name=f'turn_{turn + 1}'))
        fake_evidence(self.directory, self.exp)

    def effects(self):
        run.check_city_effects(self.directory, self.exp, turns=7, require_completed=True)
        run.check_policy_effects(self.directory, self.exp)

    def test_exact_policy_effect_completion_journal_and_acknowledgments(self):
        self.effects()
        self.assertEqual(run.check_experiment_run(self.directory, self.exp), [])
        self.assertEqual(run.check_session_run(self.directory, self.exp['actions'], 1234), [])

    def test_policy_noop_wrong_owner_extra_effect_and_budget_fail(self):
        changes = [
            ('before_policy', lambda p: p.update(blocking_type=-1)),
            ('before_policy', lambda p: p['policies'].update(culture100=2499)),
            ('before_policy', lambda p: p['policies'].update(free=1)),
            ('after_policy', lambda p: p.update(blocking_type=0)),
            ('after_policy', lambda p: p['policies'].update(culture100=1)),
            ('after_policy', lambda p: p['policies'].update(free=1)),
            ('after_policy', lambda p: p['policies'].update(next_cost=25)),
            ('after_policy', lambda p: p['policies'].update(owned=[])),
            ('after_policy', lambda p: p['policies'].update(owned=['POLICY_LIBERTY'])),
            ('after_policy', lambda p: p['policies'].update(owned=['POLICY_TRADITION', 'POLICY_LIBERTY'])),
            ('after_policy', lambda p: p['policies']['branches'][0].update(unlocked=False)),
            ('after_policy', lambda p: p['policies']['branches'][1].update(unlocked=True)),
            ('after_policy', lambda p: p['policies']['branches'][0].update(id=9)),
            ('turn_6', lambda p: p['policies'].update(owned=[])),
            ('turn_4', lambda p: p['policies']['branches'][0].update(unlocked=True)),
        ]
        for name, mutate in changes:
            with self.subTest(name=name, change=changes.index((name, mutate))):
                fake_evidence(self.directory, self.exp)
                path = self.directory / f'snap_{name}.json'
                state = snapdiff.load(path)
                mutate(state['diagnostics']['economy']['players'][0])
                write(path, state)
                with self.assertRaises(run.Refused):
                    self.effects()

    def test_progress_without_completion_and_unapplied_followup_fail(self):
        for label in ('research', 'production', 'followup'):
            with self.subTest(label=label):
                fake_evidence(self.directory, self.exp)
                for path in self.directory.glob('snap_*.json'):
                    state = snapdiff.load(path)
                    player = state['diagnostics']['economy']['players'][0]
                    if label == 'research' and state['turn'] >= 6:
                        player['known_techs'] = []
                        player['research'] = dict(id=7, type='TECH_POTTERY', progress100=state['turn'] * 100, cost=35)
                    elif label == 'production' and state['turn'] == 7:
                        player['cities'][0]['built_buildings'] = []
                        player['cities'][0]['production'] = dict(kind='building', id=15,
                            type='BUILDING_MONUMENT', progress100=state['turn'] * 200, cost=65)
                    elif label == 'followup' and path.name == 'snap_after_research.json':
                        player['research'] = dict(id=-1, type=None, progress100=None, cost=None)
                    write(path, state)
                with self.assertRaisesRegex(run.Refused, 'did not complete|explicit research|has not completed'):
                    self.effects()

    def test_explicit_followups_use_their_adjacent_unique_checkpoints(self):
        actions = self.exp['actions']
        index = next(i for i, c in enumerate(actions) if c['params'].get('name') == 'after_research') + 1
        actions[index:index] = [
            dict(seq=0, turn=6, phase='human_active', player=0, unit=-1, type='production',
                 params=dict(x=3, y=3, building='BUILDING_GRANARY')),
            dict(seq=0, turn=6, phase='human_active', player=0, unit=-1, type='checkpoint',
                 params=dict(name='after_production_1'))]
        actions.extend([
            dict(seq=0, turn=7, phase='human_active', player=0, unit=-1, type='research',
                 params=dict(tech='TECH_ANIMAL_HUSBANDRY')),
            dict(seq=0, turn=7, phase='human_active', player=0, unit=-1, type='checkpoint',
                 params=dict(name='after_research_2'))])
        for seq, action in enumerate(actions, 1):
            action['seq'] = seq
        fake_evidence(self.directory, self.exp)
        self.effects()
        self.assertEqual(run.check_experiment_run(self.directory, self.exp), [])
        self.assertEqual(run.check_session_run(self.directory, actions, 1234), [])
        path = self.directory / 'snap_after_production_1.json'
        state = snapdiff.load(path)
        state['diagnostics']['economy']['players'][0]['cities'][0]['production']['type'] = 'BUILDING_MONUMENT'
        write(path, state)
        with self.assertRaisesRegex(run.Refused, 'explicit production'):
            self.effects()

    def test_journal_policy_type_params_and_truncation_are_not_ignored(self):
        path = self.directory / 'commands.jsonl'
        original = path.read_text()
        journal = [json.loads(line) for line in original.splitlines()]
        index = next(i for i, c in enumerate(journal) if c['type'] == 'policy_branch')
        for key, value in [('type', 'research'), ('unit', 0), ('params', {'branch': 'POLICY_BRANCH_LIBERTY'}),
                           ('params', {'branch': 'POLICY_BRANCH_TRADITION', 'free': True})]:
            changed = copy.deepcopy(journal)
            changed[index][key] = value
            write_lines(path, changed)
            self.assertTrue(run.check_experiment_run(self.directory, self.exp))
        path.write_text(original.rstrip('\n'))
        self.assertTrue(run.check_experiment_run(self.directory, self.exp))

    def test_missing_policy_coverage_and_different_named_ack_fail(self):
        for missing in ('policies', 'coverage'):
            fake_evidence(self.directory, self.exp)
            path = self.directory / 'snap_after_policy.json'
            state = snapdiff.load(path)
            if missing == 'policies':
                del state['diagnostics']['economy']['players'][0]['policies']
            else:
                state['diagnostics']['coverage']['missing']['diagnostics.economy.players[id=0].policies'] = 'unavailable'
            write(path, state)
            with self.assertRaises(run.Refused):
                self.effects()
        fake_evidence(self.directory, self.exp)
        checkpoint = next(c for c in self.exp['actions'] if c['params'].get('name') == 'after_policy')
        path = self.directory / f'snap_step_{checkpoint["seq"]}.json'
        state = snapdiff.load(path)
        state['diagnostics']['economy']['players'][0]['policies']['culture100'] += 1
        write(path, state)
        self.assertTrue(any('differs from acknowledgment' in problem for problem in
                            run.check_session_run(self.directory, self.exp['actions'], 1234)))

    def test_policy_rng_and_completion_fields_remain_in_exact_comparisons(self):
        base = snapdiff.load(self.directory / 'snap_final.json')
        base['diagnostics']['rng'] = dict(sync=dict(seed='12345', call_count=29, reset_count=1))
        changes = [lambda d: d['economy']['players'][0]['policies'].update(culture100=999),
                   lambda d: d['economy']['players'][0]['policies'].update(owned=[]),
                   lambda d: d['economy']['players'][0]['policies']['branches'][0].update(id=99),
                   lambda d: d['rng']['sync'].update(seed='54321'),
                   lambda d: d['rng']['sync'].update(call_count=30),
                   lambda d: d['economy']['players'][0].update(known_techs=[]),
                   lambda d: d['economy']['players'][0]['cities'][0].update(built_buildings=[])]
        for mutate in changes:
            other = copy.deepcopy(base)
            mutate(other['diagnostics'])
            self.assertIsNotNone(snapdiff.first_diff(base, other))


@unittest.skipUnless(os.environ.get('CIV5_POLICY_REAL') == '1', 'REAL ENGINE policy checks require CIV5_POLICY_REAL=1')
class RealPolicy(unittest.TestCase):
    """[REAL ENGINE] Opt in and run serially; reuse the existing private process harness."""

    @classmethod
    def setUpClass(cls):
        test_session.RealSession.setUpClass()

    def setUp(self):
        self.host = test_session.RealSession()
        self.addCleanup(self.host.doCleanups)
        experiment = Path(os.environ.get('CIV5_POLICY_EXPERIMENT', str(EXPERIMENT)))
        self.exp = run.read_experiment(experiment)
        self.args = ['--experiment', str(experiment), '--map', self.host.map]
        for key, value in self.host.inputs.items():
            self.args.extend(['--' + key.replace('_', '-'), value])
        run.prepare_experiment(run.parse(self.args))

    def test_completion_repeats_and_batch_session_match(self):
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

    def test_rejections_preserve_state_and_mandatory_choice_resumes(self):
        host = self.host
        previous = host.start('policy-rejections', ['--intro-greeting', 'close', '--seed', str(self.exp['seed'])])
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
            return current

        for body in ('0 initial 0 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION',
                     '1 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION',
                     '0 human_active 1 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION',
                     '0 human_active 0 1001 policy_branch -1 -1 POLICY_BRANCH_TRADITION',
                     '0 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_DOES_NOT_EXIST',
                     '0 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION'):
            request(body, 'rejected')
        for action in self.exp['actions']:
            if action['type'] == 'policy_branch':
                player = snapdiff.get_path(previous, 'diagnostics.economy.players[id=0]')
                self.assertEqual((previous['turn'], player['blocking_type']), (28, 0))
                self.assertEqual([player['policies'][k] for k in ('culture100', 'next_cost', 'free')], [5200, 52, 0])
                request('28 human_active 0 -1 end_turn -1 -1 -', 'rejected')
                request('28 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_RATIONALISM', 'rejected')
            city = run.production_city(previous, action) if action['type'] == 'production' else None
            outgoing = dict(action, seq=seq + 1, unit=city if city is not None else action['unit'])
            body = run.action_text([outgoing]).strip().split(' ', 1)[1]
            request(body, 'ok')
            canonical = dict(action, seq=len(journal) + 1)
            if city is not None:
                canonical['params'] = dict(action['params'], city=city)
            journal.append(canonical)
            if action['type'] == 'policy_branch':
                request('28 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION', 'rejected')
        closed = host.send(f'1 {seq + 1} close')
        self.assertEqual(closed['status'], 'closed')
        self.assertIsNone(snapdiff.first_diff(previous, host.snapshot(closed)))
        self.assertEqual(host.proc.wait(timeout=10), 0)
        result = snapdiff.load(Path(host.directory, 'result.json'))
        self.assertEqual((result['status'], result['stages']['teardown']), ('pass', 'pass'))
        actual = [json.loads(line) for line in Path(host.directory, 'commands.jsonl').read_text().splitlines()]
        self.assertIsNone(snapdiff.first_diff(journal, actual))
        run.check_city_effects(host.directory, self.exp, turns=29, require_completed=True)
        run.check_policy_effects(host.directory, self.exp)
        write(Path(host.directory, 'rejections.json'), rejected)

    def test_full_and_final_only_observation_preserve_gameplay(self):
        snapshots = []
        for mode in ('full', 'final'):
            directory, args = self.host.prepare('policy-observer-' + mode)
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
            self.assertEqual(snapshots[-1]['turn'], 29)
            if mode == 'final':
                self.assertEqual({p.name for p in Path(directory).glob('snap_*.json')}, {'snap_final.json'})
        self.assertIsNone(snapdiff.first_diff(*snapshots))


if __name__ == '__main__':
    unittest.main()
