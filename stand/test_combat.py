"""P2.4 strict synthetic checks; the real fixture must come from an observed engine probe."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

from stand.test_city import write, write_lines
from stand.test_work import EXPERIMENT as WORK_EXPERIMENT
from stand.test_stand import pins, run, snapdiff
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

    def test_city_health_requires_all_living_cities_complete_hp_and_observed_coverage(self):
        before = snapdiff.load(self.directory / 'snap_before_attack.json')
        for player in before['players']:
            player['cities'] = []
        before['players'][0]['cities'] = [dict(id=42, x=3, y=3, pop=1)]
        before['diagnostics']['city_health'] = dict(version=1, cities=[dict(player=0, id=42, damage=30, max_hp=200)], changes=[])
        before['diagnostics']['coverage']['observed'].append('diagnostics.city_health')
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

    def test_every_combat_event_remains_in_repeatability_even_before_last_event(self):
        with tempfile.TemporaryDirectory(prefix='combat-other-') as other:
            events = pins.read_journal(self.directory / 'combat.jsonl')
            write_lines(Path(other, 'combat.jsonl'), events)
            self.assertEqual(run.compare_combat_journals([self.directory, other]), [])
            events[0]['attacker_inflicts'] += 1
            write_lines(Path(other, 'combat.jsonl'), events)
            differences = {}
            self.assertTrue(run.compare_combat_journals([self.directory, other], differences))
            self.assertEqual(differences[other]['path'], '[0].attacker_inflicts')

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
                    city = run.production_city(state, action) if action['type'] in ('production', 'train') else None
                    outgoing = dict(action, unit=city if city is not None else action['unit'])
                    response = host.send('1 ' + run.action_text([outgoing]).strip())
                    self.assertEqual((response['id'], response['status']), (action['seq'], 'ok'), response)
                    state = host.snapshot(response)
                    run.validate_combat(state)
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
                self.assertEqual(pins.read_journal(os.path.join(host.directory, 'combat.jsonl')), combat['events'])
                write(Path(host.directory, 'rejections.json'), rejected)


if __name__ == '__main__':
    unittest.main()
