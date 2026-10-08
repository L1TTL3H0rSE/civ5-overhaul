"""P2.4 strict synthetic checks; the real fixture must come from an observed engine probe."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from stand.test_city import write, write_lines
from stand.test_work import EXPERIMENT as WORK_EXPERIMENT
from stand.test_stand import run, snapdiff
from stand import test_session

EXPERIMENT = Path(__file__).resolve().parent / 'scenarios' / 'tiny_map_combat_promotion.json'


def death_actions(exp, *, moved):
    """Two fixed observed continuations: second attack at 29, or move after promotion at 30."""
    if moved:
        actions = copy.deepcopy(exp['actions'])
        tail = [('move', 1002, dict(x=3, y=5))]
        turn = 30
    else:
        actions = copy.deepcopy(exp['actions'][:142])
        tail = [('checkpoint', -1, dict(name='before_attack_2')),
                ('attack', 1002, dict(x=3, y=7, target_player=63, target_unit=1010)),
                ('checkpoint', -1, dict(name='after_attack_2'))]
        turn = 29
    tail += [('skip', 1003, {}), ('skip', 1018, {}), ('end_turn', -1, {})]
    for kind, unit, params in tail:
        actions.append(dict(seq=len(actions)+1, turn=turn, phase='human_active', player=0,
                            unit=unit, type=kind, params=params))
    actions.append(dict(seq=len(actions)+1, turn=turn+1, phase='human_active', player=0,
                        unit=-1, type='checkpoint', params=dict(name=f'turn_{turn+1}')))
    return actions


def synthetic_experiment():
    exp = run.read_experiment(WORK_EXPERIMENT)
    exp['name'] = 'synthetic_combat_promotion'
    exp['actions'] = [
        dict(type='checkpoint', unit=-1, params=dict(name='before_attack')),
        dict(type='attack', unit=1002, params=dict(x=3, y=5, target_player=63, target_unit=1012)),
        dict(type='checkpoint', unit=-1, params=dict(name='after_attack')),
        dict(type='promote', unit=1002, params=dict(promotion='PROMOTION_SHOCK_1')),
        dict(type='checkpoint', unit=-1, params=dict(name='after_promote')),
    ]
    exp['actions'] = [dict(c, seq=i, turn=0, phase='human_active', player=0) for i, c in enumerate(exp['actions'], 1)]
    exp['conformance']['checkpoints'] = ['before_attack', 'after_attack', 'after_promote']
    return exp


def fake_evidence(directory, exp):
    def unit(player, identity, experience=0):
        return dict(player=player, id=identity, max_hp=100, experience100=experience, level=1,
                    promotion_ready=False, in_combat=False, promotions=[5])

    state = dict(version=2, turn=0, active_player=0,
        players=[dict(id=0, units=[dict(id=1002, type='UNIT_WARRIOR', x=3, y=4, moves=120, damage=0)]),
                 dict(id=63, units=[dict(id=1012, type='UNIT_BARBARIAN_WARRIOR', x=3, y=5, moves=120, damage=0)])],
        diagnostics=dict(combat=dict(version=1, promotion_types=[dict(id=11, type='PROMOTION_SHOCK_1'),
             dict(id=12, type='PROMOTION_DRILL_1')], units=[unit(0, 1002, 500), unit(63, 1012)], events=[], last_event=None),
             ai=dict(players=[dict(id=0, team=0), dict(id=63, team=63)]),
             teams=[dict(id=0, at_war=[False]*63+[True]), dict(id=63, at_war=[True]+[False]*63)],
             coverage=dict(observed=['diagnostics.combat'], missing={})))
    event = dict(seq=1, turn=0, phase='engine_callback', type='combat',
                 attacker=dict(kind='unit', player=0, id=1002), defender=dict(kind='unit', player=63, id=1012),
                 plot=dict(x=3, y=5), ranged=False, attacker_advances=False, defender_retaliates=True,
                 attacker_inflicts=40, defender_inflicts=20, attacker_before_damage=0, defender_before_damage=0,
                 attacker_final_damage=20, defender_final_damage=40)
    entries, journal = [], []

    def response(seq, status, name, phase='human_active'):
        write(Path(directory, name), state)
        entries.append(dict(direction='response', line=json.dumps(dict(version=1, id=seq, status=status,
            pid=1234, turn=state['turn'], active_player=0, phase=phase, snapshot=name, error=None))))

    response(0, 'ready', 'snap_initial.json', 'initial')
    for action in exp['actions']:
        entries.append(dict(direction='request', line='1 ' + run.action_text([action]).strip()))
        if action['type'] == 'attack':
            state['players'][0]['units'][0].update(moves=0, damage=20)
            state['players'][1]['units'][0].update(damage=40)
            state['diagnostics']['combat']['units'][0].update(experience100=1000, promotion_ready=True)
            state['diagnostics']['combat']['units'][1].update(experience100=400)
            state['diagnostics']['combat']['last_event'] = event
            state['diagnostics']['combat']['events'] = [event]
        elif action['type'] == 'promote':
            state['players'][0]['units'][0].update(damage=10)
            state['diagnostics']['combat']['units'][0].update(level=2, promotion_ready=False, promotions=[5, 11])
        elif action['type'] == 'checkpoint':
            write(Path(directory, 'snap_' + action['params']['name'] + '.json'), state)
        journal.append(action)
        response(action['seq'], 'ok', f'snap_step_{action["seq"]}.json')
    entries.append(dict(direction='request', line=f'1 {len(exp["actions"]) + 1} close'))
    response(len(exp['actions']) + 1, 'closed', 'snap_final.json')
    write_lines(Path(directory, 'commands.jsonl'), journal)
    write_lines(Path(directory, 'protocol.jsonl'), entries)
    write_lines(Path(directory, 'combat.jsonl'), [event])


class CombatRunner(unittest.TestCase):
    """[PURE/FAKE] These deliberately synthetic stats are not an engine fixture."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='combat-fake-')
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.exp = synthetic_experiment()
        fake_evidence(self.directory, self.exp)

    def effects(self):
        run.check_combat_effects(self.directory, self.exp, promotion_heal=10)

    def change(self, name, mutate):
        path = self.directory / f'snap_{name}.json'
        state = snapdiff.load(path)
        mutate(state)
        write(path, state)

    def change_event(self, mutate):
        path = self.directory / 'combat.jsonl'
        events = [json.loads(line) for line in path.read_text().splitlines()]
        mutate(events[0])
        write_lines(path, events)
        for path in self.directory.glob('snap_*.json'):
            state = snapdiff.load(path)
            if state['diagnostics']['combat']['last_event'] is not None:
                state['diagnostics']['combat']['last_event'] = copy.deepcopy(events[0])
                state['diagnostics']['combat']['events'] = copy.deepcopy(events)
                write(path, state)

    def test_exact_attack_event_promotion_journal_and_acknowledgments(self):
        self.effects()
        self.assertEqual(run.check_experiment_run(self.directory, self.exp), [])
        self.assertEqual(run.check_session_run(self.directory, self.exp['actions'], 1234), [])

    def test_generic_combat_checks_only_promotions_declared_by_the_scenario(self):
        self.exp['actions'] = self.exp['actions'][:3]
        write(self.directory / 'snap_final.json', snapdiff.load(self.directory / 'snap_after_attack.json'))
        self.effects()

    def test_fixed_fixture_retains_observed_worker_prefix_and_explicit_combat_choices(self):
        exp, worker = run.read_experiment(EXPERIMENT), run.read_experiment(WORK_EXPERIMENT)
        self.assertEqual(exp['actions'][:126], worker['actions'])
        self.assertEqual((exp['environment'], exp['fixture'], exp['seed']),
                         (worker['environment'], worker['fixture'], worker['seed']))
        self.assertEqual(len(exp['actions']), 150)
        self.assertEqual([(a['turn'], a['unit'], a['params']) for a in exp['actions'] if a['type'] == 'attack'],
                         [(27, 1002, dict(x=3, y=5, target_player=63, target_unit=1012))])
        self.assertEqual(exp['actions'][148]['params'], dict(promotion='PROMOTION_SHOCK_1'))
        self.assertEqual((exp['actions'][-1]['turn'], exp['actions'][140]['params']), (30, dict(tech='TECH_ARCHERY')))
        self.assertEqual((len(death_actions(exp, moved=False)), len(death_actions(exp, moved=True))), (149, 155))

    def test_attack_and_promotion_require_exact_json_and_wire(self):
        path = self.directory / 'experiment.json'
        write(path, self.exp)
        exp = run.read_experiment(path)
        self.assertEqual(run.action_text(exp['actions']).splitlines()[1], '2 0 human_active 0 1002 attack 3 5 63:1012')
        self.assertEqual(run.action_text(exp['actions']).splitlines()[3], '4 0 human_active 0 1002 promote -1 -1 PROMOTION_SHOCK_1')
        cases = [(1, 'unit', -1), (3, 'unit', -1), (1, 'phase', 'initial'), (3, 'phase', 'initial'),
                 (1, 'params', dict(x=3, y=5, target_player=True, target_unit=1012)),
                 (1, 'params', dict(x=3, y=5, target_player=0, target_unit=1012)),
                 (1, 'params', dict(x=3, y=5, target_player=64, target_unit=1012)),
                 (1, 'params', dict(x=3, y=5, target_player=63, target_unit=-1)),
                 (1, 'params', dict(x=3, y=True, target_player=63, target_unit=1012)),
                 (1, 'params', dict(x=3, y=5, target='63:1012')),
                 (3, 'params', dict(promotion='PROMOTION_SHOCK_2')),
                 (3, 'params', dict(promotion='PROMOTION_INSTA_HEAL')),
                 (3, 'params', dict(promotion='PROMOTION_SHOCK_1', x=-1, y=-1))]
        for index, key, value in cases:
            with self.subTest(index=index, key=key, value=value):
                bad = copy.deepcopy(exp)
                bad['actions'][index][key] = value
                write(path, bad)
                with self.assertRaises(run.Refused):
                    run.read_experiment(path)

    def test_combat_schema_rejects_missing_fields_types_and_unit_coverage(self):
        base = snapdiff.load(self.directory / 'snap_after_attack.json')
        cases = [lambda c: c.pop('units'), lambda c: c.pop('events'), lambda c: c.update(events=[]), lambda c: c.update(version=True),
                 lambda c: c['promotion_types'].pop(), lambda c: c['promotion_types'][0].update(type='PROMOTION_SHOCK_2'),
                 lambda c: c['units'].pop(), lambda c: c['units'].append(copy.deepcopy(c['units'][0])),
                 lambda c: c['units'][0].update(max_hp=0), lambda c: c['units'][0].update(level=0),
                 lambda c: c['units'][0].update(experience100=True), lambda c: c['units'][0].update(in_combat=0),
                 lambda c: c['units'][0].update(promotions=[5, 5]), lambda c: c['units'][0].update(promotions=[True]),
                 lambda c: c['last_event'].update(seq=0), lambda c: c['last_event'].update(ranged=0),
                 lambda c: c['last_event'].update(attacker_inflicts=-1), lambda c: c['last_event'].update(attacker_before_damage=None),
                 lambda c: c['last_event']['attacker'].update(kind='unknown'),
                 lambda c: c['last_event']['defender'].update(player=64), lambda c: c['last_event']['plot'].update(x=-1)]
        for mutate in cases:
            state = copy.deepcopy(base)
            mutate(state['diagnostics']['combat'])
            with self.assertRaises(run.Refused):
                run.validate_combat(state)
        for gap in ('diagnostics', 'diagnostics.combat', 'diagnostics.combat.units'):
            state = copy.deepcopy(base)
            state['diagnostics']['coverage']['missing'][gap] = 'unavailable'
            with self.assertRaises(run.Refused):
                run.validate_combat(state)
        for key in ('combat', 'coverage'):
            state = copy.deepcopy(base)
            del state['diagnostics'][key]
            with self.assertRaises(run.Refused):
                run.validate_combat(state)
        for observed in (None, [], [True]):
            state = copy.deepcopy(base)
            state['diagnostics']['coverage']['observed'] = observed
            with self.assertRaises(run.Refused):
                run.validate_combat(state)

    def test_turn_combat_uses_every_observed_hit_and_allows_only_first_hit_healing(self):
        before = snapdiff.load(self.directory / 'snap_before_attack.json')
        before['players'][0]['units'][0]['damage'] = 33
        after = copy.deepcopy(before)
        after['turn'] = 1
        event = run.read_combat_events(self.directory)[0]
        event.update(attacker=dict(kind='unit', player=63, id=1012), defender=dict(kind='unit', player=0, id=1002),
                     attacker_before_damage=0, defender_before_damage=23, attacker_inflicts=13,
                     defender_inflicts=0, attacker_final_damage=0, defender_final_damage=36,
                     ranged=True, defender_retaliates=False)
        second = dict(event, seq=2, defender_before_damage=36, attacker_inflicts=64, defender_final_damage=100)
        after['players'][0]['units'] = []
        after['diagnostics']['combat'].update(units=[after['diagnostics']['combat']['units'][1]],
                                              events=[event, second], last_event=second)
        run.check_combat_turn(before, after)
        for mutate in (lambda s: s['diagnostics']['combat']['events'][0].update(defender_before_damage=34),
                       lambda s: s['diagnostics']['combat']['events'][0].update(defender_final_damage=37),
                       lambda s: s['diagnostics']['combat']['events'][1].update(defender_before_damage=35),
                       lambda s: s['diagnostics']['combat'].update(events=[], last_event=None)):
            bad = copy.deepcopy(after)
            mutate(bad)
            with self.assertRaises(run.Refused):
                run.check_combat_turn(before, bad)
        survivor = copy.deepcopy(after)
        survivor['diagnostics']['combat'].update(events=[event], last_event=event)
        survivor['players'][0]['units'] = [dict(before['players'][0]['units'][0], damage=36)]
        survivor['diagnostics']['combat']['units'].append(before['diagnostics']['combat']['units'][0])
        run.check_combat_turn(before, survivor)
        survivor['players'][0]['units'][0]['damage'] = 35
        with self.assertRaises(run.Refused):
            run.check_combat_turn(before, survivor)

    def city_turn(self):
        """Synthetic city: heal30->20, hits20->35->45, then observed healing45->36 and population growth."""
        before = snapdiff.load(self.directory / 'snap_before_attack.json')
        for player in before['players']:
            player['cities'] = []
        before['players'][0]['cities'] = [dict(id=42, x=3, y=3, pop=1)]
        before['diagnostics']['city_health'] = dict(version=1, cities=[dict(player=0, id=42, damage=30, max_hp=200)], changes=[])
        before['diagnostics']['coverage']['observed'].append('diagnostics.city_health')
        after = copy.deepcopy(before)
        after['turn'] = 1
        after['diagnostics']['city_health']['cities'][0].update(damage=36, max_hp=208)
        after['diagnostics']['city_health']['changes'] = [
            dict(seq=seq, turn=turn, player=0, id=42, old_damage=old, new_damage=new, observed_damage=old)
            for seq, (turn, old, new) in enumerate([(0, 30, 20), (0, 20, 35), (0, 35, 45), (1, 45, 36)], 1)]
        event = run.read_combat_events(self.directory)[0]
        event.update(attacker=dict(kind='unit', player=63, id=1012), defender=dict(kind='city', player=0, id=42),
                     plot=dict(x=3, y=3), attacker_before_damage=0, defender_before_damage=20,
                     attacker_inflicts=15, defender_inflicts=0, attacker_final_damage=0, defender_final_damage=35,
                     ranged=True, defender_retaliates=False)
        second = dict(event, seq=2, defender_before_damage=35, attacker_inflicts=10, defender_final_damage=45)
        after['diagnostics']['combat'].update(events=[event, second], last_event=second)
        return before, after

    def test_city_health_requires_all_living_cities_complete_hp_and_observed_coverage(self):
        before, _ = self.city_turn()
        run.validate_city_health(before)
        changes = [lambda s: s['diagnostics'].pop('city_health'),
                   lambda s: s['diagnostics']['city_health'].pop('changes'),
                   lambda s: s['diagnostics']['city_health'].update(version=True),
                   lambda s: s['diagnostics']['city_health'].update(cities=[]),
                   lambda s: s['diagnostics']['city_health']['cities'][0].pop('damage'),
                   lambda s: s['diagnostics']['city_health']['cities'][0].update(damage=None),
                   lambda s: s['diagnostics']['city_health']['cities'][0].update(damage=True),
                   lambda s: s['diagnostics']['city_health']['cities'][0].update(damage=-1),
                   lambda s: s['diagnostics']['city_health']['cities'][0].update(max_hp=0),
                   lambda s: s['diagnostics']['city_health']['cities'][0].update(player=1),
                   lambda s: s['diagnostics']['city_health']['cities'].append(dict(s['diagnostics']['city_health']['cities'][0])),
                   lambda s: s['players'][0]['cities'].clear(),
                   lambda s: s['diagnostics']['coverage']['observed'].remove('diagnostics.city_health'),
                   lambda s: s['diagnostics']['coverage']['missing'].update({'diagnostics.city_health.cities': 'unavailable'})]
        for mutate in changes:
            state = copy.deepcopy(before)
            mutate(state)
            with self.assertRaises(run.Refused):
                run.validate_city_health(state)

    def test_human_city_turn_requires_actual_pre_hit_damage_full_chain_and_resolved_hp(self):
        before, after = self.city_turn()
        run.check_combat_turn(before, after)
        changes = [lambda s: s['diagnostics'].pop('city_health'),
                   lambda s: s['diagnostics']['city_health']['cities'][0].update(damage=0),
                   lambda s: s['diagnostics']['city_health']['cities'][0].update(damage=30),
                   lambda s: s['diagnostics']['city_health']['changes'].pop(),
                   lambda s: s['diagnostics']['city_health']['changes'][1].update(observed_damage=0),
                   lambda s: s['diagnostics']['city_health']['changes'][3].update(new_damage=35),
                   lambda s: s['diagnostics']['combat']['events'][0].update(defender_before_damage=None),
                   lambda s: s['diagnostics']['combat']['events'][0].update(defender_before_damage=31),
                   lambda s: s['diagnostics']['combat']['events'][0].update(defender_final_damage=34),
                   lambda s: s['diagnostics']['combat']['events'][1].update(defender_before_damage=34),
                   lambda s: s['diagnostics']['combat']['events'][1]['defender'].update(id=43),
                   lambda s: s['diagnostics']['combat'].update(events=[], last_event=None)]
        for mutate in changes:
            state = copy.deepcopy(after)
            mutate(state)
            with self.assertRaises(run.Refused):
                run.check_combat_turn(before, state)
        del before['diagnostics']['city_health']
        with self.assertRaises(run.Refused):
            run.check_combat_turn(before, after)

    def test_city_damage_journal_is_complete_strict_and_part_of_repeatability(self):
        _, after = self.city_turn()
        changes = after['diagnostics']['city_health']['changes']
        write_lines(self.directory / 'city_damage.jsonl', changes)
        self.assertEqual(run.read_city_damage(self.directory), changes)
        with tempfile.TemporaryDirectory(prefix='city-damage-other-') as other:
            write_lines(Path(other, 'combat.jsonl'), run.read_combat_events(self.directory))
            write_lines(Path(other, 'city_damage.jsonl'), changes)
            self.assertEqual(run.compare_combat_journals([self.directory, other]), [])
            write_lines(Path(other, 'city_damage.jsonl'), changes[:-1])
            self.assertTrue(run.compare_combat_journals([self.directory, other]))
            Path(other, 'city_damage.jsonl').unlink()
            self.assertTrue(run.compare_combat_journals([self.directory, other]))
        path = self.directory / 'city_damage.jsonl'
        original = path.read_text()
        for data in (original.rstrip('\n'), original + original):
            path.write_text(data)
            with self.assertRaises(run.Refused):
                run.read_city_damage(self.directory)

    def test_same_phase_city_health_retains_damage_and_maximum_except_policy_growth(self):
        before, _ = self.city_turn()
        after = copy.deepcopy(before)
        run.check_city_health_phase(before, after)
        after['diagnostics']['city_health']['cities'][0]['max_hp'] += 8
        run.check_city_health_phase(before, after, policy_opened=True)
        with self.assertRaises(run.Refused):
            run.check_city_health_phase(before, after)
        for mutate in (
                lambda s: s['diagnostics']['city_health']['cities'][0].update(damage=0),
                lambda s: s['players'][0]['cities'][0].update(x=4),
                lambda s: s['diagnostics']['city_health']['changes'].append(dict(
                    seq=1, turn=0, player=0, id=42, old_damage=30, new_damage=20, observed_damage=30))):
            after = copy.deepcopy(before)
            mutate(after)
            with self.assertRaises(run.Refused):
                run.check_city_health_phase(before, after, policy_opened=True)
        after = copy.deepcopy(before)
        after['players'][0]['cities'].append(dict(id=43, x=6, y=3, pop=1))
        after['diagnostics']['city_health']['cities'].append(dict(player=0, id=43, damage=0, max_hp=200))
        run.check_city_health_phase(before, after)
        after['diagnostics']['city_health']['cities'][1]['damage'] = 1
        with self.assertRaisesRegex(run.Refused, 'initial damage'):
            run.check_city_health_phase(before, after)

    def test_every_same_turn_checkpoint_preserves_city_health_before_later_recovery(self):
        for path in self.directory.glob('snap_*.json'):
            state = snapdiff.load(path)
            for player in state['players']:
                player['cities'] = []
            state['players'][0]['cities'] = [dict(id=42, x=3, y=3, pop=1)]
            state['diagnostics']['city_health'] = dict(version=1, cities=[
                dict(player=0, id=42, damage=30, max_hp=200)], changes=[])
            state['diagnostics']['coverage']['observed'].append('diagnostics.city_health')
            write(path, state)
        write_lines(self.directory / 'city_damage.jsonl', [])
        self.effects()
        for name, field, value in (('before_attack', 'damage', 0), ('after_attack', 'max_hp', 208)):
            path = self.directory / f'snap_{name}.json'
            original = snapdiff.load(path)
            self.change(name, lambda s: s['diagnostics']['city_health']['cities'][0].update({field: value}))
            with self.assertRaisesRegex(run.Refused, 'same-phase city health changed'):
                self.effects()
            write(path, original)

    def test_checkpoint_city_change_history_cannot_omit_a_journal_entry(self):
        for path in self.directory.glob('snap_*.json'):
            state = snapdiff.load(path)
            for player in state['players']:
                player['cities'] = []
            state['diagnostics']['city_health'] = dict(version=1, cities=[], changes=[])
            state['diagnostics']['coverage']['observed'].append('diagnostics.city_health')
            write(path, state)
        write_lines(self.directory / 'city_damage.jsonl', [])
        self.effects()
        change = dict(seq=1, turn=0, player=0, id=42, old_damage=10, new_damage=0, observed_damage=10)
        write_lines(self.directory / 'city_damage.jsonl', [change])
        with self.assertRaisesRegex(run.Refused, 'final city damage history omits'):
            self.effects()
        write_lines(self.directory / 'city_damage.jsonl', [])
        self.change('after_promote', lambda s: s['diagnostics']['city_health'].update(changes=[change]))
        with self.assertRaisesRegex(run.Refused, 'city damage history disagrees'):
            self.effects()

    def test_attack_requires_its_own_melee_event_and_consistent_damage(self):
        cases = [lambda e: e['attacker'].update(id=1003), lambda e: e['defender'].update(id=1013),
                 lambda e: e['defender'].update(kind='city'), lambda e: e['plot'].update(x=4),
                 lambda e: e.update(ranged=True), lambda e: e.update(attacker_inflicts=0),
                 lambda e: e.update(attacker_inflicts=41), lambda e: e.update(attacker_final_damage=21),
                 lambda e: e.update(attacker_before_damage=1, attacker_final_damage=21),
                 lambda e: e.update(defender_retaliates=False)]
        for mutate in cases:
            fake_evidence(self.directory, self.exp)
            self.change_event(mutate)
            with self.assertRaises(run.Refused):
                self.effects()
        fake_evidence(self.directory, self.exp)
        prior = snapdiff.load(self.directory / 'snap_after_attack.json')['diagnostics']['combat']['last_event']
        self.change('before_attack', lambda s: s['diagnostics']['combat'].update(last_event=prior, events=[prior]))
        with self.assertRaisesRegex(run.Refused, 'new exact melee'):
            self.effects()

    def test_damage_experience_positions_and_living_unit_identity_must_resolve(self):
        cases = [lambda s: s['players'][0]['units'][0].update(moves=120),
                 lambda s: s['players'][0]['units'][0].update(x=4),
                 lambda s: s['players'][1]['units'][0].update(damage=0),
                 lambda s: s['diagnostics']['combat']['units'][0].update(in_combat=True),
                 lambda s: s['diagnostics']['combat']['units'][0].update(experience100=400),
                 lambda s: s['diagnostics']['combat']['units'][0].update(level=2),
                 lambda s: s['diagnostics']['combat']['units'][0].update(promotions=[5, 11])]
        for mutate in cases:
            fake_evidence(self.directory, self.exp)
            self.change('after_attack', mutate)
            with self.assertRaises(run.Refused):
                self.effects()
        fake_evidence(self.directory, self.exp)
        self.change('after_attack', lambda s: s['players'][1].update(units=[]))
        self.change('after_attack', lambda s: s['diagnostics']['combat']['units'].pop())
        with self.assertRaisesRegex(run.Refused, 'surviving defender'):
            self.effects()
        fake_evidence(self.directory, self.exp)
        for name in ('after_attack', 'after_promote', 'final'):
            self.change(name, lambda s: s['diagnostics']['combat']['units'][0].update(experience100=500))
        with self.assertRaisesRegex(run.Refused, 'no observed attacker experience'):
            self.effects()

    def test_lethal_event_requires_removal_and_reported_attacker_advance(self):
        self.change_event(lambda e: e.update(attacker_inflicts=103, defender_final_damage=103, attacker_advances=True))
        for name in ('after_attack', 'after_promote', 'final'):
            self.change(name, lambda s: s['players'][1].update(units=[]))
            self.change(name, lambda s: s['diagnostics']['combat']['units'].pop())
            self.change(name, lambda s: s['players'][0]['units'][0].update(x=3, y=5))
        self.effects()
        self.change('after_attack', lambda s: s['players'][0]['units'][0].update(y=4))
        with self.assertRaisesRegex(run.Refused, 'reported position'):
            self.effects()

    def test_advance_flag_does_not_move_attacker_into_a_surviving_defender(self):
        self.change_event(lambda e: e.update(attacker_advances=True))
        self.effects()

    def test_attack_does_not_create_war_or_substitute_a_different_target(self):
        cases = [lambda s: s['players'][1]['units'][0].update(x=4),
                 lambda s: s['players'][0]['units'][0].update(moves=0),
                 lambda s: s['diagnostics']['teams'][0]['at_war'].__setitem__(63, False),
                 lambda s: s['diagnostics']['coverage']['missing'].update({'diagnostics.teams': 'unavailable'})]
        for mutate in cases:
            fake_evidence(self.directory, self.exp)
            self.change('before_attack', mutate)
            with self.assertRaises(run.Refused):
                self.effects()

    def test_promotion_requires_ready_earned_ownership_level_and_observed_heal(self):
        fake_evidence(self.directory, self.exp)
        self.change('after_attack', lambda s: s['diagnostics']['combat']['units'][0].update(promotion_ready=False))
        with self.assertRaisesRegex(run.Refused, 'earned ownership'):
            self.effects()
        cases = [lambda s: s['diagnostics']['combat']['units'][0].update(promotions=[5]),
                 lambda s: s['diagnostics']['combat']['units'][0].update(promotions=[5, 11, 12]),
                 lambda s: s['diagnostics']['combat']['units'][0].update(level=1),
                 lambda s: s['diagnostics']['combat']['units'][0].update(experience100=0),
                 lambda s: s['players'][0]['units'][0].update(damage=20),
                 lambda s: s['players'][0]['units'][0].update(moves=120)]
        for mutate in cases:
            fake_evidence(self.directory, self.exp)
            self.change('after_promote', mutate)
            self.change('final', mutate)
            with self.assertRaises(run.Refused):
                self.effects()

    def test_event_and_command_journals_and_named_ack_cannot_diverge(self):
        path = self.directory / 'combat.jsonl'
        original = path.read_text()
        for text in ('', original.rstrip('\n'), original + original):
            path.write_text(text)
            with self.assertRaises(run.Refused):
                self.effects()
        fake_evidence(self.directory, self.exp)
        self.change('step_3', lambda s: s['diagnostics']['combat']['units'][0].update(experience100=999))
        self.assertTrue(run.check_session_run(self.directory, self.exp['actions'], 1234))
        fake_evidence(self.directory, self.exp)
        journal = [json.loads(line) for line in (self.directory / 'commands.jsonl').read_text().splitlines()]
        journal[1]['params']['target_unit'] += 1
        write_lines(self.directory / 'commands.jsonl', journal)
        self.assertTrue(run.check_experiment_run(self.directory, self.exp))

    def test_every_combat_event_remains_in_repeatability_even_before_last_event(self):
        with tempfile.TemporaryDirectory(prefix='combat-other-') as other:
            events = run.read_combat_events(self.directory)
            write_lines(Path(other, 'combat.jsonl'), events)
            self.assertEqual(run.compare_combat_journals([self.directory, other]), [])
            events[0]['attacker_inflicts'] += 1
            write_lines(Path(other, 'combat.jsonl'), events)
            differences = {}
            self.assertTrue(run.compare_combat_journals([self.directory, other], differences))
            self.assertEqual(differences[other]['path'], '[0].attacker_inflicts')

    def test_checkpoint_cannot_omit_an_earlier_turns_combat_callback(self):
        events = run.read_combat_events(self.directory)
        older = copy.deepcopy(events[0])
        older['attacker']['player'] = 63
        current = dict(events[0], seq=2, turn=1)
        write_lines(self.directory / 'combat.jsonl', [older, current])
        for action in self.exp['actions']:
            action['turn'] = 1
        for name in ('before_attack', 'after_attack', 'after_promote', 'final'):
            self.change(name, lambda s: s.update(turn=1))
            self.change(name, lambda s: s['diagnostics']['combat'].update(last_event=older if name == 'before_attack' else current,
                                                                       events=[older] if name == 'before_attack' else [older, current]))
        self.effects()
        self.change('before_attack', lambda s: s['diagnostics']['combat'].update(last_event=None, events=[]))
        with self.assertRaisesRegex(run.Refused, 'earlier turn'):
            self.effects()

    def test_combat_and_unrecognized_fields_stay_in_snapshot_comparisons(self):
        base = snapdiff.load(self.directory / 'snap_final.json')
        cases = [lambda s: s['diagnostics']['combat']['units'][0].update(experience100=999),
                 lambda s: s['diagnostics']['combat']['units'][0].update(promotions=[5]),
                 lambda s: s['diagnostics']['combat']['last_event'].update(attacker_inflicts=0),
                 lambda s: s['diagnostics']['combat'].update(unknown_observed_field=1),
                 lambda s: s['diagnostics'].update(rng=dict(sync=dict(seed='12345', call_count=1)))]
        for mutate in cases:
            changed = copy.deepcopy(base)
            mutate(changed)
            self.assertIsNotNone(snapdiff.first_diff(base, changed))


@unittest.skipUnless(os.environ.get('CIV5_COMBAT_REAL') == '1', 'REAL ENGINE combat checks require CIV5_COMBAT_REAL=1')
class RealCombat(unittest.TestCase):
    """[REAL ENGINE] Fixed observed combat, using the same private process/stand harness."""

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

    def test_combat_promotion_repeats_and_batch_session_match(self):
        if not os.path.isfile(self.host.client):
            self.skipTest(f'Rust client missing: {self.host.client}')
        batch_code, batch = run.main(self.args)
        session_code, sessions = run.main(self.args + ['--session-client', self.host.client])
        self.assertEqual((batch_code, session_code), (0, 0))
        self.assertEqual(len({record['pid'] for record in batch + sessions}), 6)
        journals = []
        for record in batch + sessions:
            for claim in ('execution', 'repeatability'):
                self.assertEqual(record[claim]['status'], 'PASS')
            self.assertEqual(record['conformance']['status'], 'NOT_CHECKED')
            self.assertEqual(run.check_experiment_run(record['run_dir'], self.exp), [])
            final = snapdiff.load(Path(record['run_dir'], 'snap_final.json'))
            warrior = run.player_entities(final, 0, 'units')[1002]
            combat = next(u for u in run.validate_combat(final)['units'] if (u['player'], u['id']) == (0, 1002))
            self.assertEqual((warrior['damage'], combat['experience100'], combat['level'], combat['promotion_ready']),
                             (79, 1900, 2, False))
            self.assertEqual(combat['promotions'], [36, 303])
            journals.append([json.loads(line) for line in
                             Path(record['run_dir'], 'commands.jsonl').read_text().splitlines()])
        for journal in journals[1:]:
            self.assertIsNone(snapdiff.first_diff(journals[0], journal))
        self.assertEqual(run.compare_combat_journals([r['run_dir'] for r in batch + sessions]), [])
        names = {p.name for p in Path(batch[0]['run_dir']).glob('snap_*.json')}
        names.update(run.snapshot_names(self.exp['actions']))
        self.assertEqual(run.compare_snapshots([batch[0]['run_dir'], sessions[0]['run_dir']], names, expected_only=True)[1], [])

    def test_rejections_preserve_accepted_state_and_valid_combat_continues(self):
        host = self.host
        previous = host.start('combat-rejections', ['--intro-greeting', 'close', '--seed', str(self.exp['seed'])])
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

        for body in ('0 human_active 0 1002 promote -1 -1 PROMOTION_SHOCK_1',
                     '0 human_active 0 2147483647 attack 3 5 63:1012',
                     '0 human_active 0 1005 attack 3 5 63:1012',
                     '0 human_active 0 1002 attack 3 4 0:1002',
                     '0 human_active 0 1002 attack 12 6 1:1005',
                     '0 human_active 0 -1 promote -1 -1 PROMOTION_SHOCK_1'):
            request(body, 'rejected')
        for action in self.exp['actions']:
            city = run.production_city(previous, action) if action['type'] in ('production', 'train') else None
            if action['type'] == 'attack':
                p = action['params']
                prefix = f'{action["turn"]} human_active {action["player"]} {action["unit"]} attack'
                target = f'{p["target_player"]}:{p["target_unit"]}'
                request(f'{prefix} {p["x"]} {p["y"]} {p["target_player"]}:2147483647', 'rejected')
                request(f'{prefix} 0 0 {target}', 'rejected')
                request(f'{action["turn"] + 1} human_active {action["player"]} {action["unit"]} attack {p["x"]} {p["y"]} {target}', 'rejected')
                request(f'{action["turn"]} initial {action["player"]} {action["unit"]} attack {p["x"]} {p["y"]} {target}', 'rejected')
                request(f'{action["turn"]} human_active {action["player"]} 1018 attack {p["x"]} {p["y"]} {target}', 'rejected')
            if action['type'] == 'promote':
                prefix = f'{action["turn"]} human_active {action["player"]} {action["unit"]} promote -1 -1'
                request(f'{prefix} PROMOTION_SHOCK_2', 'rejected')
                request(f'{prefix} PROMOTION_DOES_NOT_EXIST', 'rejected')
                request(f'{action["turn"] + 1} human_active {action["player"]} {action["unit"]} promote -1 -1 {action["params"]["promotion"]}', 'rejected')
                request(f'{action["turn"]} initial {action["player"]} {action["unit"]} promote -1 -1 {action["params"]["promotion"]}', 'rejected')
            outgoing = dict(action, seq=seq + 1, unit=city if city is not None else action['unit'])
            body = run.action_text([outgoing]).strip().split(' ', 1)[1]
            request(body, 'ok')
            canonical = dict(action, seq=len(journal) + 1)
            if city is not None:
                canonical['params'] = dict(action['params'], city=city)
            journal.append(canonical)
            if action['type'] in ('attack', 'promote'):
                request(body, 'rejected')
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

    def test_dead_unit_commands_preserve_state_after_melee_and_moved_ranged_deaths(self):
        for moved in (False, True):
            with self.subTest(moved=moved):
                host = test_session.RealSession()
                self.addCleanup(host.doCleanups)
                state = host.start('combat-death-moved' if moved else 'combat-death',
                                   ['--intro-greeting', 'close', '--seed', str(self.exp['seed'])])
                actions = death_actions(self.exp, moved=moved)
                journal = []
                for action in actions:
                    previous = state
                    city = run.production_city(state, action) if action['type'] in ('production', 'train') else None
                    outgoing = dict(action, unit=city if city is not None else action['unit'])
                    response = host.send('1 ' + run.action_text([outgoing]).strip())
                    self.assertEqual((response['id'], response['status']), (action['seq'], 'ok'), response)
                    state = host.snapshot(response)
                    run.validate_combat(state)
                    if action['type'] == 'end_turn':
                        run.check_combat_turn(previous, state)
                    if action['type'] == 'checkpoint':
                        named = snapdiff.load(Path(host.directory, f'snap_{action["params"]["name"]}.json'))
                        self.assertIsNone(snapdiff.first_diff(named, state))
                    journal.append(dict(action, params=dict(action['params'], city=city)) if city is not None else action)
                self.assertNotIn(1002, run.player_entities(state, 0, 'units'))
                combat = run.validate_combat(state)
                self.assertFalse(any((u['player'], u['id']) == (0, 1002) for u in combat['units']))
                hits = [e for e in combat['events'] if e['turn'] == (30 if moved else 29)
                        and e['defender'] == dict(kind='unit', player=0, id=1002)]
                self.assertEqual([(e['defender_before_damage'], e['defender_final_damage']) for e in hits],
                                 [(79, 92), (92, 100)] if moved else [(52, 67), (67, 79), (79, 103)])
                seq, rejected = len(actions), []
                for body in ('1002 attack 3 5 63:1012', '1002 promote -1 -1 PROMOTION_SHOCK_1'):
                    seq += 1
                    request = f'1 {seq} {state["turn"]} human_active 0 {body}'
                    response = host.send(request)
                    self.assertEqual((response['id'], response['status']), (seq, 'rejected'), response)
                    self.assertIsNotNone(response['error'])
                    self.assertIsNone(snapdiff.first_diff(state, host.snapshot(response)))
                    rejected.append(dict(request=request, response=response, unchanged=True))
                checkpoint = dict(seq=seq+1, turn=state['turn'], phase='human_active', player=0, unit=-1,
                                  type='checkpoint', params=dict(name='after_dead_rejections'))
                response = host.send('1 ' + run.action_text([checkpoint]).strip())
                self.assertEqual(response['status'], 'ok')
                self.assertIsNone(snapdiff.first_diff(state, host.snapshot(response)))
                journal.append(dict(checkpoint, seq=len(journal)+1))
                closed = host.send(f'1 {seq+2} close')
                self.assertEqual(closed['status'], 'closed')
                self.assertIsNone(snapdiff.first_diff(state, host.snapshot(closed)))
                self.assertEqual(host.proc.wait(timeout=10), 0)
                result = snapdiff.load(Path(host.directory, 'result.json'))
                self.assertEqual((result['status'], result['stages']['teardown']), ('pass', 'pass'))
                actual = [json.loads(line) for line in Path(host.directory, 'commands.jsonl').read_text().splitlines()]
                self.assertIsNone(snapdiff.first_diff(journal, actual))
                self.assertEqual(run.read_combat_events(host.directory), combat['events'])
                write(Path(host.directory, 'rejections.json'), rejected)

    def test_full_and_final_only_observation_preserve_gameplay_and_events(self):
        snapshots, directories = [], []
        for mode in ('full', 'final'):
            directory, args = self.host.prepare('combat-observer-' + mode)
            directories.append(directory)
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
        self.assertEqual(run.compare_combat_journals(directories), [])


if __name__ == '__main__':
    unittest.main()
