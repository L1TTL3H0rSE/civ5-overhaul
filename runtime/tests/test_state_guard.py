"""Real Rust executable, fake protocol only; no game and no observation fallback.

Run: python runtime/tests/test_state_guard.py <civ5-runtime.exe>
Set CIV5_GUARD_EVIDENCE to a fresh directory to retain inputs and exact outcomes.
"""
import hashlib
import json
import os
from pathlib import Path
import unittest

import test_session as session


CHECKPOINTS = '''1 0 initial 0 -1 checkpoint -1 -1 unchanged
2 0 human_active 0 -1 checkpoint -1 -1 still_unchanged
'''
TURN = '''1 0 human_active 0 -1 end_turn -1 -1 -
2 1 human_active 0 -1 checkpoint -1 -1 after_turn
'''
TWO_TURNS = '''1 0 human_active 0 -1 end_turn -1 -1 -
2 1 human_active 0 -1 end_turn -1 -1 -
3 2 human_active 0 -1 checkpoint -1 -1 after_turns
'''
ATTACK = '''1 0 human_active 0 1002 attack 4 4 63:1012
2 0 human_active 0 -1 checkpoint -1 -1 after_attack
'''
EVENT = ("dict(seq=1, turn=data['turn'], phase='engine_callback', type='combat', "
         "attacker=dict(kind='unit',player=63,id=1012), defender=dict(kind='unit',player=0,id=1001), "
         "plot=dict(x=3,y=4), ranged=True, attacker_advances=False, defender_retaliates=False, "
         "attacker_inflicts=40, defender_inflicts=0, attacker_before_damage=0, defender_before_damage=0, "
         "attacker_final_damage=0, defender_final_damage=40)")
MATCHED_HIT = ("data['players'][0]['units'][0]['damage'] = 40; "
               f"data['diagnostics']['combat']['events'] = [{EVENT}]; "
               "data['diagnostics']['combat']['last_event'] = data['diagnostics']['combat']['events'][-1]")


@unittest.skipUnless(os.name == 'nt', 'Windows process-containment checks')
class StateGuardTests(unittest.TestCase):
    command = session.SessionTests.command

    def setUp(self):
        evidence = os.environ.get('CIV5_GUARD_EVIDENCE')
        if evidence:
            self.root = Path(evidence).resolve() / self._testMethodName
            self.root.mkdir(parents=True)
        else:
            session.SessionTests.setUp(self)

    def invoke(self, name, actions=CHECKPOINTS, condition='False', mutation='pass', fault='pass'):
        run = session.SessionTests.invoke_mutation(self, name, actions, condition, mutation, fault)
        out, completed, record = run
        requests = (out / 'received.jsonl').read_text().splitlines() if (out / 'received.jsonl').exists() else []
        outcome = dict(case=name, returncode=completed.returncode, status=record['status'], error=record['error'],
                       sent=len(requests), child_gone=not session.alive(record['host_pid']))
        if os.environ.get('CIV5_GUARD_EVIDENCE'):
            outcome['sha256'] = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in (
                ('exe', session.EXE), ('fixture', out / 'mutated_host.py'), ('actions', out / 'actions.txt'))}
            (out / 'outcome.json').write_text(json.dumps(outcome, indent=2) + '\n', encoding='utf-8')
        self.assertEqual(record['observation_mode'], 'debug_control')
        self.assertEqual(record['observe_players'], [])
        self.assertFalse((out / 'received_observe_players.txt').exists())
        return run, outcome

    def passed(self, *args, **kwargs):
        run, outcome = self.invoke(*args, **kwargs)
        self.assertEqual(outcome['returncode'], 0, run[2])
        self.assertEqual(outcome['status'], 'pass')
        self.assertTrue(outcome['child_gone'])
        return run

    def refused(self, *args, sent, reason, **kwargs):
        run, outcome = self.invoke(*args, **kwargs)
        self.assertEqual(outcome['returncode'], 2, run[2])
        self.assertEqual(outcome['status'], 'fail')
        self.assertRegex(outcome['error'], reason)
        self.assertEqual(outcome['sent'], sent, 'sent another request after the damaged acknowledgment')
        self.assertTrue(outcome['child_gone'], 'owned host survived validation failure')
        return run

    def test_checkpoint_and_close_compare_untracked_state(self):
        self.passed('unchanged', fault='city_second')
        changes = {
            'untouched_unit': ("data['players'][0]['units'][0]['x'] += 1", r'players\[0\]\.units\[0\]\.x'),
            'city': ("data['players'][0]['cities'][0]['pop'] += 1", r'players\[0\]\.cities\[0\]\.pop'),
            'economy': ("p['blocking_type'] = 0", r'diagnostics\.economy'),
            'sync_rng': ("data['diagnostics']['rng']['sync']['call_count'] += 1", r'diagnostics\.rng\.sync\.call_count'),
        }
        for stage, condition, sent in (('checkpoint', 'seq == 1', 1), ('close', "status == 'closed'", 3)):
            for name, (mutation, path) in changes.items():
                with self.subTest(stage=stage, name=name):
                    self.refused(f'{stage}_{name}', condition=condition, mutation=mutation, fault='city_second',
                                 sent=sent, reason=stage + '.*' + path)
        self.passed('volatile_only', condition='seq > 0', mutation=
                    "data['volatile']['state_hash_game'] = str(seq); data['state_hash']['map'] = str(seq)")
        gap = ("p['cities'][0]['production'] = None; "
               "data['diagnostics']['coverage']['missing']['diagnostics.economy.players[id=0].cities[id=8191].production'] = 'unavailable'")
        self.passed('unchanged_optional_economy_gap', condition='True', fault='city_second', mutation=gap)
        self.refused('economy_action_needs_production', actions='1 0 human_active 0 -1 production 6 4 BUILDING_MONUMENT\n',
                     condition='True', fault='city_second', mutation=gap, sent=0, reason='economy.*coverage gap')

    def test_required_root_fields_exist_and_have_real_host_types(self):
        self.passed('complete_root')
        fields = (('game_state', "data", '0.5'), ('players', "data", '{}'),
                  ('map', "data", '[]'), ('diagnostics', "data", '[]'),
                  ('w', "data['map']", "'16'"), ('h', "data['map']", 'None'),
                  ('land', "data['map']", 'True'), ('owned', "data['map']", '[]'),
                  ('plots_hash', "data['map']", '7'))
        for stage, condition, sent in (('ready', 'seq == 0', 0), ('checkpoint', 'seq == 1', 1),
                                        ('close', "status == 'closed'", 3)):
            for field, owner, bad in fields:
                for form, mutation in (('missing', f'del {owner}[{field!r}]'),
                                       ('type', f'{owner}[{field!r}] = {bad}')):
                    with self.subTest(stage=stage, field=field, form=form):
                        self.refused(f'{stage}_{field}_{form}', condition=condition, mutation=mutation,
                                     sent=sent, reason=field)

    def test_combat_and_city_health_are_required_without_combat_actions(self):
        self.passed('complete_diagnostics')
        # The old opt-in branch bypassed all combat validation if both were absent at ready.
        with self.subTest(case='both_absent_at_ready'):
            self.refused('both_absent_at_ready', condition='True',
                         mutation="del data['diagnostics']['combat']; del data['diagnostics']['city_health']",
                         sent=0, reason='combat')
        for stage, condition, sent in (('ready', 'seq == 0', 0), ('checkpoint', 'seq == 1', 1),
                                        ('close', "status == 'closed'", 3)):
            for field in ('combat', 'city_health'):
                target = f"data['diagnostics'][{field!r}]"
                changes = {
                    'missing': f'del {target}',
                    'null': f'{target} = None',
                    'corrupt': f"{target}['version'] = 2",
                    'coverage_missing': f"data['diagnostics']['coverage']['missing']['diagnostics.{field}'] = 'unavailable'",
                    'not_observed': f"data['diagnostics']['coverage']['observed'].remove('diagnostics.{field}')",
                }
                for form, mutation in changes.items():
                    with self.subTest(stage=stage, field=field, form=form):
                        self.refused(f'{stage}_{field}_{form}', condition=condition, mutation=mutation,
                                     sent=sent, reason='combat' if field == 'combat' else 'city[ _]health')

    def test_end_turn_damage_needs_an_event_for_that_unit(self):
        self.passed('peaceful_turn', actions=TURN)
        with self.subTest(case='own_damage_without_event'):
            self.refused('own_damage_without_event', actions=TURN, condition='seq >= 1',
                         mutation="data['players'][0]['units'][1]['damage'] += 40", sent=1,
                         reason='damage.*(event|combat|unexplained)|unexplained.*damage')
        self.passed('matched_other_unit_hit', actions=TURN, condition='seq >= 1', mutation=MATCHED_HIT, fault='combat_pass')
        self.refused('other_unit_event_cannot_explain_damage', actions=TURN, condition='seq >= 1',
                     mutation=MATCHED_HIT + "; data['players'][0]['units'][1]['damage'] += 40", fault='combat_pass',
                     sent=1, reason='damage.*(event|combat|unexplained)|unexplained.*damage')

    def test_valid_attack_cannot_hide_bystander_damage(self):
        self.passed('valid_attack', actions=ATTACK, fault='combat_pass')
        self.refused('attack_bystander_damage', actions=ATTACK, condition='seq >= 1', fault='combat_pass',
                     mutation="data['players'][0]['units'][0]['damage'] += 50", sent=1,
                     reason='damage|HP')

    def test_end_turn_rejects_stale_future_and_missing_chain_events(self):
        self.passed('current_turn_event', actions=TWO_TURNS, condition='seq >= 2', mutation=MATCHED_HIT, fault='combat_pass')
        for name, turn, reason in (('stale', 0, 'stale combat event'), ('future', 3, 'combat event.*(turn|identity)')):
            with self.subTest(name=name):
                self.refused(name + '_event', actions=TWO_TURNS, condition='seq >= 2', fault='combat_pass',
                             mutation=MATCHED_HIT + f"; data['diagnostics']['combat']['last_event']['turn'] = {turn}",
                             sent=2, reason=reason)
        self.passed('complete_chain_with_initial_healing', actions=session.COMBAT_ACTIONS, fault='combat_multi_survives')
        # Repair sequence numbers and last_event so only the missing damage link can reject this.
        self.refused('omitted_chain_link', actions=session.COMBAT_ACTIONS, condition='seq >= 6', fault='combat_multi_survives',
                     mutation="c = data['diagnostics']['combat']; c['events'].pop(2); "
                              "[e.update(seq=i+1) for i,e in enumerate(c['events'])]; c['last_event'] = c['events'][-1]",
                     sent=6, reason='chain.*unobserved damage')

    def test_legal_promotion_deaths_and_settler_founding_remain_valid(self):
        for fault, actions in (('combat_pass', session.COMBAT_ACTIONS),
                               ('combat_defender_dies', session.COMBAT_ACTIONS),
                               ('combat_multi_death', session.COMBAT_ACTIONS),
                               ('combat_multi_ranged_death', session.COMBAT_ACTIONS),
                               ('combat_city_pass', session.CITY_COMBAT_ACTIONS),
                               ('settler_cities', session.SETTLER_ACTIONS)):
            with self.subTest(fault=fault):
                self.passed(fault, actions=actions, fault=fault)


if __name__ == '__main__':
    unittest.main(verbosity=2)
