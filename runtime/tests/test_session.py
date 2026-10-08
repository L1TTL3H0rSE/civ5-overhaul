"""Run: python runtime/tests/test_session.py <path-to-civ5-runtime.exe>. Fake host only."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

EXE = Path(sys.argv.pop(1)).resolve()
HERE = Path(__file__).resolve().parent
ACTIONS = '''1 0 initial 0 -1 checkpoint -1 -1 before_human
2 0 human_active 0 1002 move 4 4 -
3 0 human_active 0 -1 checkpoint -1 -1 after_move
4 0 human_active 0 1001 skip -1 -1 -
5 0 human_active 0 1002 skip -1 -1 -
6 0 human_active 0 -1 end_turn -1 -1 -
'''
CITY_ACTIONS = '''1 0 human_active 0 1001 found -1 -1 -
2 0 human_active 0 -1 checkpoint -1 -1 after_found
3 0 human_active 0 -1 research -1 -1 TECH_POTTERY
4 0 human_active 0 -1 production 3 4 BUILDING_MONUMENT
5 0 human_active 0 -1 checkpoint -1 -1 after_choices
'''
for turn in range(5):
    seq = 6 + turn * 3
    CITY_ACTIONS += (f'{seq} {turn} human_active 0 1002 skip -1 -1 -\n'
                     f'{seq + 1} {turn} human_active 0 -1 end_turn -1 -1 -\n'
                     f'{seq + 2} {turn + 1} human_active 0 -1 checkpoint -1 -1 turn_{turn + 1}\n')
POLICY_ACTIONS = '''1 0 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION
2 0 human_active 0 -1 checkpoint -1 -1 after_policy
3 0 human_active 0 -1 end_turn -1 -1 -
4 1 human_active 0 -1 checkpoint -1 -1 after_turn
'''
FOLLOWUP_ACTIONS = '''1 0 human_active 0 1001 found -1 -1 -
2 0 human_active 0 -1 research -1 -1 TECH_POTTERY
3 0 human_active 0 -1 production 3 4 BUILDING_MONUMENT
4 0 human_active 0 -1 policy_branch -1 -1 POLICY_BRANCH_TRADITION
5 0 human_active 0 -1 end_turn -1 -1 -
6 1 human_active 0 -1 end_turn -1 -1 -
7 2 human_active 0 -1 research -1 -1 TECH_MINING
8 2 human_active 0 -1 end_turn -1 -1 -
9 3 human_active 0 -1 end_turn -1 -1 -
10 4 human_active 0 -1 research -1 -1 TECH_ANIMAL_HUSBANDRY
11 4 human_active 0 -1 end_turn -1 -1 -
12 5 human_active 0 -1 checkpoint -1 -1 completed
'''
WORKER_ACTIONS = '''1 0 human_active 0 1001 found -1 -1 -
2 0 human_active 0 -1 train 3 4 UNIT_WORKER
3 0 human_active 0 -1 checkpoint -1 -1 after_train
4 0 human_active 0 -1 end_turn -1 -1 -
5 1 human_active 0 -1 end_turn -1 -1 -
6 2 human_active 0 -1 checkpoint -1 -1 trained
7 2 human_active 0 2001 move 4 4 -
8 2 human_active 0 2001 build 4 4 BUILD_FARM
9 2 human_active 0 -1 checkpoint -1 -1 after_build
10 2 human_active 0 -1 end_turn -1 -1 -
11 3 human_active 0 -1 checkpoint -1 -1 building
12 3 human_active 0 -1 end_turn -1 -1 -
13 4 human_active 0 -1 checkpoint -1 -1 completed
'''
COMBAT_ACTIONS = '''1 0 human_active 0 1002 move 3 5 -
2 0 human_active 0 1002 attack 4 4 63:1012
3 0 human_active 0 -1 checkpoint -1 -1 after_attack
4 0 human_active 0 1002 promote -1 -1 PROMOTION_SHOCK_1
5 0 human_active 0 -1 checkpoint -1 -1 after_promotion
6 0 human_active 0 -1 end_turn -1 -1 -
7 1 human_active 0 -1 checkpoint -1 -1 after_combat_turn
'''
CITY_COMBAT_ACTIONS = COMBAT_ACTIONS.replace('1002 move 3 5 -', '1001 found -1 -1 -') + '''8 1 human_active 0 -1 end_turn -1 -1 -
9 2 human_active 0 -1 checkpoint -1 -1 healed_city
10 2 human_active 0 -1 end_turn -1 -1 -
11 3 human_active 0 -1 checkpoint -1 -1 repeated_city_hits
'''
SETTLER_ACTIONS = '''1 0 human_active 0 1001 found -1 -1 -
2 0 human_active 0 -1 train 3 4 UNIT_SETTLER
3 0 human_active 0 -1 end_turn -1 -1 -
4 1 human_active 0 -1 end_turn -1 -1 -
5 2 human_active 0 -1 checkpoint -1 -1 trained_settler
6 2 human_active 0 2001 move 6 4 -
7 2 human_active 0 2001 found -1 -1 -
8 2 human_active 0 -1 checkpoint -1 -1 second_city
9 2 human_active 0 -1 research -1 -1 TECH_POTTERY
10 2 human_active 0 -1 production 3 4 BUILDING_MONUMENT
11 2 human_active 0 -1 production 6 4 BUILDING_MONUMENT
12 2 human_active 0 -1 end_turn -1 -1 -
13 3 human_active 0 -1 end_turn -1 -1 -
14 4 human_active 0 -1 end_turn -1 -1 -
15 5 human_active 0 -1 end_turn -1 -1 -
16 6 human_active 0 -1 end_turn -1 -1 -
17 7 human_active 0 -1 checkpoint -1 -1 both_monuments
18 7 human_active 0 -1 research -1 -1 TECH_MINING
19 7 human_active 0 -1 train 6 4 UNIT_WORKER
20 7 human_active 0 -1 end_turn -1 -1 -
21 8 human_active 0 -1 end_turn -1 -1 -
22 9 human_active 0 -1 checkpoint -1 -1 second_city_worker
23 9 human_active 0 -1 end_turn -1 -1 -
24 10 human_active 0 -1 end_turn -1 -1 -
25 11 human_active 0 -1 end_turn -1 -1 -
26 12 human_active 0 -1 checkpoint -1 -1 two_city_completion
'''


def alive(pid):
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(0x100000, False, pid)
    if not handle:
        return False
    try:
        return kernel.WaitForSingleObject(handle, 0) == 258
    finally:
        kernel.CloseHandle(handle)


@unittest.skipUnless(os.name == 'nt', 'Windows process-containment checks')
class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='civ5-session-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def command(self, name, actions=ACTIONS, timeout=3000):
        out = self.root / name
        out.mkdir()
        path = out / 'actions.txt'
        path.write_text(actions, encoding='ascii')
        return out, [str(EXE), 'session', '--host', sys.executable, '--actions', str(path),
                     '--out', str(out), '--timeout-ms', str(timeout), '--',
                     str(HERE / 'fake_host.py'), '--out', str(out), '--command', 'none']

    def invoke(self, name, actions=ACTIONS, timeout=3000):
        out, cmd = self.command(name, actions, timeout)
        completed = subprocess.run(cmd, env={**os.environ, 'SESSION_FAULT': name},
                                   capture_output=True, text=True, timeout=timeout / 1000 + 5)
        record = json.loads((out / 'session_result.json').read_text())
        return out, completed, record

    def invoke_mutation(self, name, actions, condition, mutation, fault='pass'):
        out, cmd = self.command(name, actions)
        source = (HERE / 'fake_host.py').read_text()
        wrapper = out / 'mutated_host.py'
        wrapper.write_text(source.replace('    data = copy.deepcopy(state)\n',
            '    data = copy.deepcopy(state)\n'
            f'    if {condition}:\n'
            "        p = data['diagnostics']['economy']['players'][0]\n"
            f'        {mutation}\n'), encoding='utf-8')
        cmd[cmd.index(str(HERE / 'fake_host.py'))] = str(wrapper)
        completed = subprocess.run(cmd, env={**os.environ, 'SESSION_FAULT': fault},
                                   capture_output=True, text=True, timeout=8)
        return out, completed, json.loads((out / 'session_result.json').read_text())

    def test_city_combat_requires_actual_hit_and_healing_callbacks_and_accepts_hp_growth(self):
        out, result, record = self.invoke('combat_city_pass', CITY_COMBAT_ACTIONS)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')
        for seq, damage, hp in ((6, 29, 266), (8, 20, 274), (10, 44, 282)):
            health = json.loads((out / f'snap_step_{seq}.json').read_text())['diagnostics']['city_health']
            self.assertEqual(health['cities'][0], dict(player=0, id=8192, damage=damage, max_hp=hp))
        changes = json.loads((out / 'snap_final.json').read_text())['diagnostics']['city_health']['changes']
        self.assertEqual([(c['old_damage'], c['new_damage']) for c in changes],
                         [(0,17),(17,38),(38,29),(29,20),(20,15),(15,32),(32,53),(53,44)])
        # City attacks can arrive without any player-issued combat action.
        peaceful = '''1 0 human_active 0 1001 found -1 -1 -
2 0 human_active 0 -1 end_turn -1 -1 -
3 1 human_active 0 -1 checkpoint -1 -1 city_attacked
'''
        _, result, record = self.invoke_mutation('city_without_attack', peaceful, 'False', 'pass', 'combat_city_pass')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')
        for name, condition, mutation in (
                ('no_health', 'True', "del data['diagnostics']['city_health']"),
                ('no_initial', 'seq == 0', "del data['diagnostics']['city_health']; del data['diagnostics']['combat']")):
            _, result, record = self.invoke_mutation('city_without_attack_' + name, peaceful, condition, mutation, 'combat_city_pass')
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(record['status'], 'fail')

    def test_city_health_schema_and_coverage_cannot_be_missing_or_malformed(self):
        mutations = {
            'absent': "del data['diagnostics']['city_health']",
            'null': "data['diagnostics']['city_health'] = None",
            'version': "data['diagnostics']['city_health']['version'] = 2",
            'cities_absent': "del data['diagnostics']['city_health']['cities']",
            'missing_city': "data['diagnostics']['city_health']['cities'] = []",
            'duplicate': "data['diagnostics']['city_health']['cities'] *= 2",
            'owner': "data['diagnostics']['city_health']['cities'][0]['player'] = 1",
            'identity': "data['diagnostics']['city_health']['cities'][0]['id'] = 7",
            'damage_null': "data['diagnostics']['city_health']['cities'][0]['damage'] = None",
            'damage_negative': "data['diagnostics']['city_health']['cities'][0]['damage'] = -1",
            'damage_excess': "data['diagnostics']['city_health']['cities'][0]['damage'] = 999",
            'hp': "data['diagnostics']['city_health']['cities'][0]['max_hp'] = 0",
            'new_damage': "data['diagnostics']['city_health']['cities'][0]['damage'] = 1",
            'changes_absent': "del data['diagnostics']['city_health']['changes']",
            'changes_null': "data['diagnostics']['city_health']['changes'] = None",
            'coverage': "data['diagnostics']['coverage']['missing']['diagnostics.city_health.cities'] = 'unavailable'",
            'ancestor': "data['diagnostics']['coverage']['missing']['diagnostics'] = 'unavailable'",
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                _, result, record = self.invoke_mutation('city_health_' + name, CITY_COMBAT_ACTIONS,
                                                        'seq == 1', mutation, 'combat_city_pass')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(record['status'], 'fail')

    def test_authority_kill_science_retains_identity_and_completed_research(self):
        actions = '''1 0 human_active 0 1001 found -1 -1 -
2 0 human_active 0 -1 research -1 -1 TECH_POTTERY
3 0 human_active 0 1002 attack 4 4 63:1012
4 0 human_active 0 -1 checkpoint -1 -1 after_kill
'''
        for fault in ('combat_honor_kill', 'combat_honor_complete'):
            out, result, record = self.invoke(fault, actions)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(record['status'], 'pass')
            economy = json.loads((out / 'snap_final.json').read_text())['diagnostics']['economy']['players'][0]
            self.assertEqual(economy['known_techs'], ['TECH_POTTERY'] if fault.endswith('complete') else [])
        for fault in ('combat_honor_survivor_bonus', 'combat_bonus_no_policy'):
            _, result, record = self.invoke(fault, actions)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(record['status'], 'fail')
        for index, (seq, mutation, fault) in enumerate((
                (3, "p['research']['progress100'] = 50", 'combat_honor_kill'),
                (3, "p['research']['id'] += 1", 'combat_honor_kill'),
                (4, "p['research']['progress100'] += 100", 'combat_honor_kill'),
                (4, "p['known_techs'] = []", 'combat_honor_complete'))):
            _, result, record = self.invoke_mutation('kill_science_' + str(index), actions, f'seq == {seq}', mutation, fault)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(record['status'], 'fail')

    def test_city_hits_and_healing_require_complete_ordered_matching_evidence(self):
        mutations = {
            'hp_mismatch': "data['diagnostics']['city_health']['cities'][0]['damage'] += 1",
            'city_moved': "data['players'][0]['cities'][0]['x'] += 1",
            'raw_before_null': "data['diagnostics']['combat']['last_event']['defender_before_damage'] = None",
            'raw_before_missing': "del data['diagnostics']['combat']['last_event']['defender_before_damage']",
            'raw_before_changed': "data['diagnostics']['combat']['last_event']['defender_before_damage'] += 1",
            'event_owner': "data['diagnostics']['combat']['last_event']['defender']['player'] = 1",
            'event_city': "data['diagnostics']['combat']['last_event']['defender']['id'] = 5",
            'event_xy': "data['diagnostics']['combat']['last_event']['plot']['x'] += 1",
            'no_changes': "data['diagnostics']['city_health']['changes'] = []",
            'healing_omitted': "data['diagnostics']['city_health']['changes'].pop()",
            'hit_omitted': "data['diagnostics']['city_health']['changes'].pop(0); [c.update(seq=i+1) for i,c in enumerate(data['diagnostics']['city_health']['changes'])]",
            'reordered': "data['diagnostics']['city_health']['changes'].reverse(); [c.update(seq=i+1) for i,c in enumerate(data['diagnostics']['city_health']['changes'])]",
            'seq_gap': "data['diagnostics']['city_health']['changes'][1]['seq'] += 1",
            'future_turn': "data['diagnostics']['city_health']['changes'][1]['turn'] = 99",
            'wrong_turn': "data['diagnostics']['city_health']['changes'][0]['turn'] = 0",
            'old_damage': "data['diagnostics']['city_health']['changes'][1]['old_damage'] += 1",
            'observed_damage': "data['diagnostics']['city_health']['changes'][1]['observed_damage'] += 1",
            'new_damage': "data['diagnostics']['city_health']['changes'][1]['new_damage'] += 1",
            'missing_observed': "del data['diagnostics']['city_health']['changes'][1]['observed_damage']",
            'null_observed': "data['diagnostics']['city_health']['changes'][1]['observed_damage'] = None",
            'unrelated_city': "data['diagnostics']['city_health']['changes'].append(dict(seq=4,turn=1,player=0,id=999,old_damage=0,new_damage=0,observed_damage=0))",
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                _, result, record = self.invoke_mutation('city_hit_' + name, CITY_COMBAT_ACTIONS,
                                                        'seq == 6', mutation, 'combat_city_pass')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(record['status'], 'fail')
        for index, (seq, mutation) in enumerate(((7, "data['diagnostics']['city_health']['changes'][0]['new_damage'] += 1"),
                              (8, "data['diagnostics']['city_health']['changes'].pop()"),
                              (11, "data['diagnostics']['city_health']['cities'][0]['damage'] -= 1"),
                              (12, "data['diagnostics']['city_health']['cities'][0]['max_hp'] += 8"),
                              (12, "del data['diagnostics']['city_health']"))):
            _, result, record = self.invoke_mutation('city_retained_' + str(index), CITY_COMBAT_ACTIONS,
                                                    f'seq == {seq}', mutation, 'combat_city_pass')
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(record['status'], 'fail')
        _, result, record = self.invoke_mutation('city_never_observed', CITY_COMBAT_ACTIONS,
            'True', "del data['diagnostics']['city_health']", 'combat_city_pass')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('city_health', record['error'])

    def test_trained_settler_becomes_retained_city_with_independent_choices(self):
        for combat in (False, True):
            actions = SETTLER_ACTIONS
            if combat:
                actions += '''27 12 human_active 0 1002 attack 4 4 63:1012
28 12 human_active 0 1002 promote -1 -1 PROMOTION_SHOCK_1
29 12 human_active 0 -1 checkpoint -1 -1 combat_and_cities_retained
'''
            with self.subTest(combat=combat):
                out, result, record = self.invoke('combat_settler_cities' if combat else 'settler_cities', actions)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(record['status'], 'pass')
                trained = json.loads((out / 'snap_step_5.json').read_text())
                self.assertEqual(next(u['type'] for u in trained['players'][0]['units'] if u['id'] == 2001), 'UNIT_SETTLER')
                final = json.loads((out / 'snap_final.json').read_text())
                self.assertEqual([(c['id'],c['x'],c['y']) for c in final['players'][0]['cities']], [(8192,3,4),(8193,6,4)])
                self.assertNotIn(2001, [u['id'] for u in final['players'][0]['units']])
                self.assertEqual(next(u['type'] for u in final['players'][0]['units'] if u['id'] == 2002), 'UNIT_WORKER')
                economy = final['diagnostics']['economy']['players'][0]
                self.assertEqual(economy['known_techs'], ['TECH_POTTERY','TECH_MINING'])
                self.assertTrue(all(c['built_buildings'] == ['BUILDING_MONUMENT'] for c in economy['cities']))
                requests = [json.loads(s) for s in (out / 'received.jsonl').read_text().splitlines()]
                self.assertEqual(requests[9], '1 10 2 human_active 0 8192 production 3 4 BUILDING_MONUMENT')
                self.assertEqual(requests[10], '1 11 2 human_active 0 8193 production 6 4 BUILDING_MONUMENT')
                self.assertEqual(requests[18], '1 19 7 human_active 0 8193 train 6 4 UNIT_WORKER')

    def test_trained_settler_requires_exact_found_effect_then_retains_that_city(self):
        cases = (
            ('missing_before_found', 5, "data['players'][0]['units'].pop()"),
            ('no_new_city', 7, "data['players'][0]['cities'].pop(); p['cities'].pop()"),
            ('wrong_new_tile', 7, "data['players'][0]['cities'][1]['x']=7; p['cities'][1]['x']=7"),
            ('settler_survived', 7, "data['players'][0]['units'].append(dict(id=2001,type='UNIT_SETTLER',x=6,y=4,moves=60))"),
            ('missing_city', 8, "data['players'][0]['cities'].pop(); p['cities'].pop()"),
            ('replaced_city', 8, "data['players'][0]['cities'][1]['id']=9000; p['cities'][1]['id']=9000"),
            ('changed_coordinates', 8, "data['players'][0]['cities'][1]['x']=7; p['cities'][1]['x']=7"),
            ('changed_owner', 8, "p['cities'][1]['owner']=1"),
            ('settler_reappeared', 8, "data['players'][0]['units'].append(dict(id=2001,type='UNIT_SETTLER',x=6,y=4,moves=60))"),
            ('settler_id_reused', 8, "data['players'][0]['units'].append(dict(id=2001,type='UNIT_WORKER',x=6,y=4,moves=60))"),
            ('lost_city_at_close', 27, "data['players'][0]['cities'].pop(); p['cities'].pop()"),
            ('replaced_city_at_close', 27, "data['players'][0]['cities'][1]['id']=9000; p['cities'][1]['id']=9000"),
        )
        for name, seq, mutation in cases:
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('settler_' + name, SETTLER_ACTIONS, f'seq == {seq}', mutation, 'settler_cities')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)
        out, result, record = self.invoke('settler_cities', SETTLER_ACTIONS.replace('UNIT_SETTLER', 'UNIT_WORKER'))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('only an unconsumed trained Settler', record['error'])
        self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 7)

    def test_two_city_selectors_ignore_order_and_keep_every_completion(self):
        # Keep this ordering across every acknowledgment; checkpoints cannot introduce a reorder.
        out, result, _ = self.invoke_mutation('settler_reordered_cities', SETTLER_ACTIONS, 'True',
            "data['players'][0]['cities'].reverse(); p['cities'].reverse()", 'settler_cities')
        self.assertEqual(result.returncode, 0, result.stderr)
        for name, mutation in (
            ('capital_building', "p['cities'][0]['built_buildings']=[]"),
            ('second_building', "p['cities'][1]['built_buildings']=[]"),
            ('prior_research', "p['known_techs'].remove('TECH_POTTERY')"),
            ('new_worker', "data['players'][0]['units']=[u for u in data['players'][0]['units'] if u['id'] != 2002]"),
        ):
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('settler_lost_' + name, SETTLER_ACTIONS, 'seq == 27', mutation, 'settler_cities')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 27)

    def test_combat_and_promotion_exact_effects(self):
        for fault in ('combat_pass', 'combat_defender_dies', 'combat_end_death'):
            for promotion in ('PROMOTION_SHOCK_1', 'PROMOTION_DRILL_1'):
                with self.subTest(fault=fault, promotion=promotion):
                    out, result, record = self.invoke_mutation(
                        f'{fault}_{promotion}', COMBAT_ACTIONS.replace('PROMOTION_SHOCK_1', promotion), 'False', 'pass', fault)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(record['status'], 'pass')
                    attacked = json.loads((out / 'snap_step_2.json').read_text())
                    event = attacked['diagnostics']['combat']['last_event']
                    self.assertEqual((event['attacker']['id'], event['defender']['id'], event['seq']), (1002, 1012, 1))
                    promoted = json.loads((out / 'snap_step_4.json').read_text())
                    warrior = next(u for u in promoted['diagnostics']['combat']['units'] if u['id'] == 1002)
                    self.assertEqual(warrior['level'], 2)
                    self.assertIn(10 if promotion.endswith('SHOCK_1') else 20, warrior['promotions'])
                    requests = [json.loads(line) for line in (out / 'received.jsonl').read_text().splitlines()]
                    self.assertEqual(requests[1], '1 2 0 human_active 0 1002 attack 4 4 63:1012')

    def test_combat_death_retains_training_and_clears_move_requirement(self):
        actions = '''1 0 human_active 0 1001 found -1 -1 -
2 0 human_active 0 -1 train 3 4 UNIT_WARRIOR
3 0 human_active 0 -1 end_turn -1 -1 -
4 1 human_active 0 -1 end_turn -1 -1 -
5 2 human_active 0 2001 move 4 5 -
6 2 human_active 0 2001 attack 4 4 63:1012
7 2 human_active 0 -1 checkpoint -1 -1 after_death
8 2 human_active 0 -1 end_turn -1 -1 -
9 3 human_active 0 -1 checkpoint -1 -1 still_completed
'''
        out, result, record = self.invoke('combat_attacker_dies', actions)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')
        trained = json.loads((out / 'snap_step_4.json').read_text())
        self.assertIn(2001, [u['id'] for u in trained['players'][0]['units']])
        final = json.loads((out / 'snap_final.json').read_text())
        self.assertNotIn(2001, [u['id'] for u in final['players'][0]['units']])
        for name, seq, mutation in (
            ('nonlethal', 6, "data['diagnostics']['combat']['last_event'].update(defender_inflicts=20, attacker_final_damage=20)"),
            ('resurrected', 7, "data['players'][0]['units'].append(dict(id=2001,type='UNIT_WARRIOR',x=4,y=5,moves=0,damage=0)); data['diagnostics']['combat']['units'].append(dict(player=0,id=2001,max_hp=100,experience100=500,level=1,promotion_ready=True,in_combat=False,promotions=[99]))"),
        ):
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('death_' + name, actions, f'seq == {seq}', mutation, 'combat_attacker_dies')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)

    def test_ordered_hits_prove_damage_death_and_observed_initial_healing(self):
        for fault in ('combat_multi_death', 'combat_multi_survives'):
            with self.subTest(fault=fault):
                out, result, record = self.invoke(fault, COMBAT_ACTIONS)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(record['status'], 'pass')
                data = json.loads((out / 'snap_step_6.json').read_text())
                events = data['diagnostics']['combat']['events']
                self.assertEqual([e['seq'] for e in events], [1,2,3,4])
                self.assertEqual([(e['defender_before_damage'],e['defender_final_damage']) for e in events[1:]],
                                 [(5,20),(20,32),(32,132 if fault.endswith('death') else 62)])
                self.assertEqual(data['diagnostics']['combat']['last_event'], events[-1])

    def test_ordered_combat_history_rejects_omitted_reordered_or_altered_hits(self):
        cases = {
            'omitted': "data['diagnostics']['combat']['events'].pop(1)",
            'reordered': "data['diagnostics']['combat']['events'][1:3] = reversed(data['diagnostics']['combat']['events'][1:3])",
            'reordered_renumbered': "data['diagnostics']['combat']['events'][1:3] = reversed(data['diagnostics']['combat']['events'][1:3]); data['diagnostics']['combat']['events'][1]['seq']=2; data['diagnostics']['combat']['events'][2]['seq']=3",
            'old_prefix_altered': "data['diagnostics']['combat']['events'][0]['attacker_inflicts'] += 1",
            'hit_altered': "data['diagnostics']['combat']['events'][1]['attacker_inflicts'] += 1",
            'before_absent': "del data['diagnostics']['combat']['events'][1]['defender_before_damage']",
            'before_null': "data['diagnostics']['combat']['events'][1]['defender_before_damage'] = None",
            'interhit_heal': "data['diagnostics']['combat']['events'][2]['defender_before_damage'] -= 5; data['diagnostics']['combat']['events'][2]['defender_final_damage'] -= 5",
            'interhit_extra_damage': "data['diagnostics']['combat']['events'][2]['defender_before_damage'] += 5; data['diagnostics']['combat']['events'][2]['defender_final_damage'] += 5",
            'invented_initial_damage': "data['diagnostics']['combat']['events'][1]['defender_before_damage'] += 10; data['diagnostics']['combat']['events'][1]['defender_final_damage'] += 10",
            'ranged_attacker_final': "data['diagnostics']['combat']['events'][1]['attacker_final_damage'] = 1",
            'melee_no_retaliation': "data['diagnostics']['combat']['events'][3]['defender_retaliates'] = False",
            'counterpart_wrong_hp': "data['players'][1]['units'][0]['damage'] += 1",
            'counterpart_missing': "data['players'][1]['units'].pop(0); data['diagnostics']['combat']['units'] = [u for u in data['diagnostics']['combat']['units'] if (u['player'],u['id']) != (63,1012)]",
            'wrong_death_target': "data['diagnostics']['combat']['events'][3]['defender']['id'] = 1001",
            'wrong_death_plot': "data['diagnostics']['combat']['events'][3]['plot']['x'] = 9",
            'last_disagrees': "data['diagnostics']['combat']['last_event'] = data['diagnostics']['combat']['events'][2]",
            'history_absent': "del data['diagnostics']['combat']['events']",
        }
        for name, mutation in cases.items():
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('combat_history_' + name, COMBAT_ACTIONS, 'seq == 6', mutation, 'combat_multi_death')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 6)

    def test_ranged_end_turn_death_retains_promotion_and_clears_movement(self):
        out, result, record = self.invoke('combat_multi_ranged_death', COMBAT_ACTIONS)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')
        data = json.loads((out / 'snap_final.json').read_text())
        self.assertNotIn(1002, [u['id'] for u in data['players'][0]['units']])
        event = data['diagnostics']['combat']['last_event']
        self.assertEqual((event['seq'],event['ranged'],event['defender_retaliates'],event['defender_final_damage']), (3,True,False,120))

    def test_combat_schema_requires_available_complete_identity(self):
        cases = {
            'absent': "del data['diagnostics']['combat']",
            'coverage_absent': "del data['diagnostics']['coverage']['missing']",
            'coverage_ancestor': "data['diagnostics']['coverage']['missing']['diagnostics'] = 'unavailable'",
            'coverage_field': "data['diagnostics']['coverage']['missing']['diagnostics.combat.units'] = 'unavailable'",
            'version': "data['diagnostics']['combat']['version'] = 2",
            'types_absent': "del data['diagnostics']['combat']['promotion_types']",
            'type_missing': "data['diagnostics']['combat']['promotion_types'].pop()",
            'type_ambiguous': "data['diagnostics']['combat']['promotion_types'][1]['id'] = 10",
            'type_unknown': "data['diagnostics']['combat']['promotion_types'][1]['type'] = 'PROMOTION_MEDIC'",
            'unit_missing': "data['diagnostics']['combat']['units'].pop()",
            'unit_duplicate': "data['diagnostics']['combat']['units'].append(data['diagnostics']['combat']['units'][0])",
            'unit_owner': "data['diagnostics']['combat']['units'][1]['player'] = 1",
            'unit_hp': "data['diagnostics']['combat']['units'][1]['max_hp'] = 0",
            'unit_xp': "data['diagnostics']['combat']['units'][1]['experience100'] = -1",
            'unit_level': "data['diagnostics']['combat']['units'][1]['level'] = 0",
            'unit_ready': "data['diagnostics']['combat']['units'][1]['promotion_ready'] = 1",
            'unit_combat': "data['diagnostics']['combat']['units'][1]['in_combat'] = True",
            'unit_promotions': "data['diagnostics']['combat']['units'][1]['promotions'] = [99,99]",
            'unit_damage_absent': "del data['players'][0]['units'][1]['damage']",
            'unit_damage_negative': "data['players'][0]['units'][1]['damage'] = -1",
            'unit_dead_still_living': "data['players'][0]['units'][1]['damage'] = 100",
            'event_absent': "del data['diagnostics']['combat']['last_event']",
            'history_absent': "del data['diagnostics']['combat']['events']",
        }
        for name, mutation in cases.items():
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('combat_schema_' + name, COMBAT_ACTIONS, 'seq == 0', mutation, 'combat_pass')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertFalse((out / 'received.jsonl').exists())

    def test_attack_requires_exact_new_event_and_resolved_hp(self):
        cases = {
            'event_none': "data['diagnostics']['combat']['last_event'] = None",
            'event_seq': "data['diagnostics']['combat']['last_event']['seq'] = 0",
            'event_turn': "data['diagnostics']['combat']['last_event']['turn'] = 1",
            'event_phase': "data['diagnostics']['combat']['last_event']['phase'] = 'after_combat'",
            'event_actor': "data['diagnostics']['combat']['last_event']['attacker']['id'] = 1001",
            'event_target': "data['diagnostics']['combat']['last_event']['defender']['id'] = 1001",
            'event_owner': "data['diagnostics']['combat']['last_event']['defender']['player'] = 0",
            'event_city': "data['diagnostics']['combat']['last_event']['attacker']['kind'] = 'city'",
            'event_xy': "data['diagnostics']['combat']['last_event']['plot']['x'] = 5",
            'event_ranged': "data['diagnostics']['combat']['last_event']['ranged'] = True",
            'event_retaliates': "data['diagnostics']['combat']['last_event']['defender_retaliates'] = False",
            'event_inflicts': "data['diagnostics']['combat']['last_event']['attacker_inflicts'] += 1",
            'event_final': "data['diagnostics']['combat']['last_event']['attacker_final_damage'] += 1",
            'event_before': "data['diagnostics']['combat']['last_event']['attacker_before_damage'] = 1",
            'event_before_absent': "del data['diagnostics']['combat']['last_event']['defender_before_damage']",
            'extra_event': "data['diagnostics']['combat']['events'].append(copy.deepcopy(data['diagnostics']['combat']['last_event'])); data['diagnostics']['combat']['events'][-1]['seq']=2; data['diagnostics']['combat']['last_event']=data['diagnostics']['combat']['events'][-1]",
            'noop': "data['diagnostics']['combat']['last_event'].update(attacker_inflicts=0,defender_inflicts=0,attacker_final_damage=0,defender_final_damage=0); data['players'][0]['units'][1]['damage']=0; data['players'][1]['units'][0]['damage']=0",
            'wrong_hp': "data['players'][0]['units'][1]['damage'] = 1",
            'no_spend': "data['players'][0]['units'][1]['moves'] = 60",
            'wrong_position': "data['players'][0]['units'][1]['x'] = 9",
            'xp_lost': "data['diagnostics']['combat']['units'][1]['experience100'] = -1",
            'stuck': "data['diagnostics']['combat']['units'][1]['in_combat'] = True",
            'false_death': "data['players'][0]['units'].pop(); data['diagnostics']['combat']['units'].pop(1)",
            'other_death': "data['players'][0]['units'].pop(0); data['diagnostics']['combat']['units'].pop(0)",
        }
        for name, mutation in cases.items():
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('combat_effect_' + name, COMBAT_ACTIONS, 'seq == 2', mutation, 'combat_pass')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 2)

    def test_combat_event_and_hp_evidence_survives_checkpoints_and_close(self):
        cases = (
            ('lost_event', 3, "data['diagnostics']['combat']['last_event'] = None"),
            ('changed_event', 3, "data['diagnostics']['combat']['last_event']['attacker_inflicts'] += 1"),
            ('invented_event', 3, "data['diagnostics']['combat']['last_event']['seq'] += 1"),
            ('lost_hp', 3, "data['players'][0]['units'][1]['damage'] = 0"),
            ('lost_defender_hp', 3, "data['players'][1]['units'][0]['damage'] = 0"),
            ('close_event', 8, "data['diagnostics']['combat']['last_event'] = None"),
            ('close_identity', 8, "data['players'][0]['units'][1]['type'] = 'UNIT_SCOUT'"),
        )
        for name, seq, mutation in cases:
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('combat_retained_' + name, COMBAT_ACTIONS, f'seq == {seq}', mutation, 'combat_pass')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)

    def test_promotion_requires_exact_effect_and_retains_ownership(self):
        cases = (
            ('no_owned', 4, "data['diagnostics']['combat']['units'][1]['promotions'] = [99]"),
            ('wrong_owned', 4, "data['diagnostics']['combat']['units'][1]['promotions'] = [99,20]"),
            ('extra_owned', 4, "data['diagnostics']['combat']['units'][1]['promotions'].append(20)"),
            ('old_lost', 4, "data['diagnostics']['combat']['units'][1]['promotions'] = [10]"),
            ('no_level', 4, "data['diagnostics']['combat']['units'][1]['level'] = 1"),
            ('extra_level', 4, "data['diagnostics']['combat']['units'][1]['level'] = 3"),
            ('xp_changed', 4, "data['diagnostics']['combat']['units'][1]['experience100'] += 1"),
            ('damage_increased', 4, "data['players'][0]['units'][1]['damage'] = 21"),
            ('position_changed', 4, "data['players'][0]['units'][1]['x'] = 4"),
            ('movement_changed', 4, "data['players'][0]['units'][1]['moves'] = 1"),
            ('descriptor_changed', 4, "data['diagnostics']['combat']['promotion_types'][0]['id'] = 11"),
            ('lost_later', 5, "data['diagnostics']['combat']['units'][1]['promotions'] = [99]"),
            ('lost_close', 8, "data['diagnostics']['combat']['units'][1]['promotions'] = [99]"),
            ('level_close', 8, "data['diagnostics']['combat']['units'][1]['level'] = 1"),
        )
        for name, seq, mutation in cases:
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('promotion_' + name, COMBAT_ACTIONS, f'seq == {seq}', mutation, 'combat_pass')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)

    def test_combat_and_promotion_preflight(self):
        for name, actions, count in (
            ('not_ready', '1 0 human_active 0 1002 promote -1 -1 PROMOTION_SHOCK_1\n', 0),
            ('target_absent', '1 0 human_active 0 1002 attack 4 4 63:777\n', 0),
            ('target_wrong_xy', '1 0 human_active 0 1002 attack 5 4 63:1012\n', 0),
            ('actor_absent', '1 0 human_active 0 777 attack 4 4 63:1012\n', 0),
            ('no_moves', '1 0 human_active 0 1002 skip -1 -1 -\n2 0 human_active 0 1002 attack 4 4 63:1012\n', 1),
            ('already_owned', COMBAT_ACTIONS[:COMBAT_ACTIONS.index('5 0')] + '5 0 human_active 0 1002 promote -1 -1 PROMOTION_SHOCK_1\n', 4),
        ):
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('combat_preflight_' + name, actions, 'False', 'pass', 'combat_pass')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                received = out / 'received.jsonl'
                self.assertEqual(len(received.read_text().splitlines()) if received.exists() else 0, count)

    def test_combat_wire_rejects_ambiguous_or_unsupported_selectors(self):
        actions = ['1 0 human_active 0 1002 attack 4 4 ' + target + '\n'
                   for target in ('63', '63:1:2', '64:1012', '-1:1012', '0:1001', '63:-1', '63:2147483648', '63:+1012')]
        actions += ['1 0 human_active 0 1002 promote -1 -1 ' + symbol + '\n'
                    for symbol in ('PROMOTION_SHOCK_2', 'PROMOTION_MEDIC', '-', 'promotion_shock_1')]
        for index, action in enumerate(actions):
            with self.subTest(action=action):
                out, result, record = self.invoke('invalid_combat_wire_' + str(index), action)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertFalse((out / 'received.jsonl').exists())

    def test_worker_training_and_farm_completion(self):
        for fault in ('worker_pass', 'worker_existing', 'worker_instant', 'worker_zero_time', 'city_second'):
            with self.subTest(fault=fault):
                out, result, record = self.invoke(fault, WORKER_ACTIONS)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(record['status'], 'pass')
                trained = json.loads((out / 'snap_step_5.json').read_text())
                worker = next(u for u in trained['players'][0]['units'] if u['id'] == 2001)
                self.assertEqual((worker['type'], worker['x'], worker['y']), ('UNIT_WORKER', 5, 4))
                final = json.loads((out / 'snap_final.json').read_text())
                plot = final['diagnostics']['work']['plots'][0]
                self.assertEqual((plot['progress'], plot['improvement_type'], plot['pillaged']), (0, 'IMPROVEMENT_FARM', False))
                requests = [json.loads(line) for line in (out / 'received.jsonl').read_text().splitlines()]
                self.assertEqual(requests[1], '1 2 0 human_active 0 8192 train 3 4 UNIT_WORKER')
                self.assertEqual(requests[7], '1 8 2 human_active 0 2001 build 4 4 BUILD_FARM')

    def test_training_rejects_noop_ambiguous_or_lost_unit_completion(self):
        cases = {
            'noop': (2, "p['cities'][0]['production'] = dict(kind='none', id=-1, type=None, progress100=None, cost=None)"),
            'kind': (2, "p['cities'][0]['production']['kind'] = 'building'"),
            'symbol': (2, "p['cities'][0]['production']['type'] = 'UNIT_SCOUT'"),
            'missing_progress': (2, "del p['cities'][0]['production']['progress100']"),
            'missing_units': (2, "del data['players'][0]['units']"),
            'duplicate_unit': (2, "data['players'][0]['units'].append(data['players'][0]['units'][0])"),
            'early_spawn': (2, "data['players'][0]['units'].append(dict(id=2001,type='UNIT_WORKER',x=5,y=4,moves=120))"),
            'stalled': (4, "p['cities'][0]['production']['progress100'] = 0"),
            'selection_id': (4, "p['cities'][0]['production']['id'] = 2"),
            'city_id': (4, "data['players'][0]['cities'][0]['id'] = 123"),
            'no_spawn': (5, "data['players'][0]['units'] = [u for u in data['players'][0]['units'] if u['id'] != 2001]"),
            'wrong_spawn': (5, "data['players'][0]['units'][-1]['type'] = 'UNIT_SCOUT'"),
            'missing_spawn_position': (5, "del data['players'][0]['units'][-1]['x']"),
            'two_spawns': (5, "data['players'][0]['units'].append(dict(id=2002,type='UNIT_WORKER',x=6,y=4,moves=120))"),
            'queue_not_finished': (5, "p['cities'][0]['production'] = dict(kind='unit',id=1,type='UNIT_WORKER',progress100=1600,cost=16)"),
            'lost_later': (6, "data['players'][0]['units'].pop()"),
            'identity_later': (6, "data['players'][0]['units'][-1]['id'] = 2002"),
            'type_later': (6, "data['players'][0]['units'][-1]['type'] = 'UNIT_SCOUT'"),
            'lost_at_close': (14, "data['players'][0]['units'].pop()"),
        }
        for name, (seq, mutation) in cases.items():
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('train_' + name, WORKER_ACTIONS, f'seq == {seq}', mutation)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)

    def test_build_requires_complete_available_plot_feedback_before_dispatch(self):
        cases = {
            'missing': "del data['diagnostics']['work']",
            'version': "data['diagnostics']['work']['version'] = 2",
            'descriptor': "data['diagnostics']['work']['build']['type'] = 'BUILD_MINE'",
            'missing_plot': "data['diagnostics']['work']['plots'] = []",
            'duplicate_plot': "data['diagnostics']['work']['plots'] *= 2",
            'owner': "data['diagnostics']['work']['plots'][0]['owner'] = 1",
            'position': "data['diagnostics']['work']['plots'][0]['x'] = 5",
            'missing_progress': "del data['diagnostics']['work']['plots'][0]['progress']",
            'null_progress': "data['diagnostics']['work']['plots'][0]['progress'] = None",
            'negative_progress': "data['diagnostics']['work']['plots'][0]['progress'] = -1",
            'missing_improvement': "del data['diagnostics']['work']['plots'][0]['improvement_type']",
            'improvement_mismatch': "data['diagnostics']['work']['plots'][0]['improvement_type'] = 'IMPROVEMENT_FARM'",
            'pillaged': "data['diagnostics']['work']['plots'][0]['pillaged'] = 0",
            'yields': "data['diagnostics']['work']['plots'][0]['yields'] = [1, 2]",
            'missing_time': "data['diagnostics']['work']['plots'][0]['build_time'] = []",
            'negative_time': "data['diagnostics']['work']['plots'][0]['build_time'][0]['value'] = -1",
            'duplicate_time': "data['diagnostics']['work']['plots'][0]['build_time'] *= 2",
            'pillaged_without_improvement': "data['diagnostics']['work']['plots'][0]['pillaged'] = True",
            'unavailable': "data['diagnostics']['coverage'] = {'missing': {'diagnostics.work.plots': 'unavailable'}}",
            'no_moves': "data['players'][0]['units'][-1]['moves'] = 0",
        }
        for name, mutation in cases.items():
            with self.subTest(name=name):
                out, result, _ = self.invoke_mutation('build_preflight_' + name, WORKER_ACTIONS, 'seq == 7', mutation)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 7)

    def test_build_requires_progress_and_retains_exact_farm(self):
        cases = {
            'noop': (8, "data['diagnostics']['work']['plots'][0]['progress'] = 0"),
            'no_spend': (8, "data['players'][0]['units'][-1]['moves'] = 60"),
            'unit_type': (8, "data['players'][0]['units'][-1]['type'] = 'UNIT_SCOUT'"),
            'plot_id': (8, "data['diagnostics']['work']['plots'][0]['index'] += 1"),
            'build_id': (8, "data['diagnostics']['work']['build']['id'] += 1"),
            'regression': (9, "data['diagnostics']['work']['plots'][0]['progress'] = 0"),
            'checkpoint_change': (9, "data['diagnostics']['work']['plots'][0]['progress'] += 1"),
            'stalled': (10, "data['diagnostics']['work']['plots'][0]['progress'] = 100"),
            'overrun': (10, "data['diagnostics']['work']['plots'][0]['progress'] = 300"),
            'lost_builder': (10, "data['players'][0]['units'].pop()"),
            'builder_moved': (10, "data['players'][0]['units'][-1]['x'] = 5"),
            'false_complete': (12, "data['diagnostics']['work']['plots'][0].update(improvement_id=-1, improvement_type=None)"),
            'wrong_improvement': (12, "data['diagnostics']['work']['plots'][0].update(improvement_id=4, improvement_type='IMPROVEMENT_MINE')"),
            'pillaged_complete': (12, "data['diagnostics']['work']['plots'][0]['pillaged'] = True"),
            'retained_progress': (12, "data['diagnostics']['work']['plots'][0]['progress'] = 300"),
            'lost_farm': (13, "data['diagnostics']['work']['plots'][0].update(improvement_id=-1, improvement_type=None)"),
            'owner_lost': (13, "data['diagnostics']['work']['plots'][0]['owner'] = 1"),
            'missing_close': (14, "del data['diagnostics']['work']"),
        }
        for name, (seq, mutation) in cases.items():
            with self.subTest(name=name):
                out, result, _ = self.invoke_mutation('build_' + name, WORKER_ACTIONS, f'seq == {seq}', mutation)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)

    def test_build_requires_explicit_coverage_without_ancestor_gaps(self):
        cases = {
            'absent_coverage': "del data['diagnostics']['coverage']",
            'absent_missing': "del data['diagnostics']['coverage']['missing']",
            'null_missing': "data['diagnostics']['coverage']['missing'] = None",
            'absent_observed': "del data['diagnostics']['coverage']['observed']",
            'invalid_observed': "data['diagnostics']['coverage']['observed'] = [None]",
            'invalid_reason': "data['diagnostics']['coverage']['missing']['diagnostics.rng.map'] = None",
            'ancestor_gap': "data['diagnostics']['coverage']['missing']['diagnostics'] = 'unavailable'",
        }
        for name, mutation in cases.items():
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('work_coverage_' + name, WORKER_ACTIONS, 'seq >= 7', mutation)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn('coverage', record['error'])
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 7)
        out, result, _ = self.invoke_mutation('work_coverage_close', WORKER_ACTIONS, 'seq == 14',
            "data['diagnostics']['coverage']['missing']['diagnostics'] = 'unavailable'")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 14)

    def test_starting_build_cannot_change_pending_improvement_or_pillage(self):
        for name, (condition, mutation) in {
            'improvement': ('8 <= seq < 12', "data['diagnostics']['work']['plots'][0].update(improvement_id=4, improvement_type='IMPROVEMENT_MINE')"),
            'pillage': ('seq < 12', "data['diagnostics']['work']['plots'][0].update(improvement_id=4, improvement_type='IMPROVEMENT_MINE', pillaged=seq >= 8)"),
        }.items():
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('pending_' + name, WORKER_ACTIONS, condition, mutation)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn('improvement changed', record['error'])
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 8)

    def test_build_requires_worker_before_dispatch(self):
        actions = '''1 0 human_active 0 1002 move 4 4 -
2 0 human_active 0 1002 build 4 4 BUILD_FARM
'''
        out, result, record = self.invoke('warrior_cannot_build', actions)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('UNIT_WORKER', record['error'])
        self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 1)

    def test_unrelated_plot_with_zero_build_time_is_valid(self):
        _, result, _ = self.invoke_mutation('unrelated_zero_time', WORKER_ACTIONS, 'True',
            "data['diagnostics']['work']['plots'].append(dict(index=69, x=5, y=4, owner=0, "
            "improvement_id=-1, improvement_type=None, pillaged=False, yields=[2,0,0], progress=0, "
            "build_time=[dict(player=0,value=0)]))")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_first_build_boundary_can_restore_moves_once_with_same_mission(self):
        actions = WORKER_ACTIONS + '''14 4 human_active 0 -1 end_turn -1 -1 -
15 5 human_active 0 -1 checkpoint -1 -1 farm_after_restoration
'''
        out, result, _ = self.invoke('worker_restore', actions)
        self.assertEqual(result.returncode, 0, result.stderr)
        for seq, progress, moves in ((8, 100, 0), (10, 100, 120), (12, 200, 0), (14, 0, 0)):
            state = json.loads((out / f'snap_step_{seq}.json').read_text())
            self.assertEqual(state['diagnostics']['work']['plots'][0]['progress'], progress)
            self.assertEqual(state['players'][0]['units'][-1]['moves'], moves)
        cases = {
            'without_moves': (10, "data['players'][0]['units'][-1]['moves'] = 0"),
            'without_mission': (10, "data['diagnostics']['ai']['players'][0]['units'][0]['mission'] = []"),
            'changed_type': (10, "data['diagnostics']['ai']['players'][0]['units'][0]['mission']['type'] = 34"),
            'changed_build': (10, "data['diagnostics']['ai']['players'][0]['units'][0]['mission']['data1'] = 3"),
            'changed_push': (10, "data['diagnostics']['ai']['players'][0]['units'][0]['mission']['push_turn'] = 3"),
            'missing_mission_coverage': (10, "data['diagnostics']['coverage']['missing']['diagnostics.ai'] = 'unavailable'"),
            'second_stall': (12, "data['diagnostics']['work']['plots'][0]['progress'] = 100; data['players'][0]['units'][-1]['moves'] = 120"),
        }
        for name, (seq, mutation) in cases.items():
            with self.subTest(name=name):
                out, result, _ = self.invoke_mutation('restore_' + name, actions, f'seq == {seq}', mutation, fault='worker_restore')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)
        out, result, _ = self.invoke_mutation('no_mission_at_build', actions, 'seq == 8',
            "del data['diagnostics']['ai']", fault='worker_restore')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 8)

    def test_worker_actions_strict_preflight_and_no_unfinished_replacement(self):
        invalid = [WORKER_ACTIONS.replace('-1 train', '8192 train'),
                   WORKER_ACTIONS.replace('UNIT_WORKER', 'UNIT_'),
                   WORKER_ACTIONS.replace('UNIT_WORKER', 'UNIT_' + 'A' * 92),
                   WORKER_ACTIONS.replace('train 3 4', 'train -1 4'),
                   WORKER_ACTIONS.replace('2001 build', '-1 build'),
                   WORKER_ACTIONS.replace('BUILD_FARM', 'BUILD_MINE')]
        for i, actions in enumerate(invalid):
            out, result, _ = self.invoke(f'worker_invalid_{i}', actions)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse((out / 'received.jsonl').exists())
        for replacement in ('train 3 4 UNIT_WORKER', 'production 3 4 BUILDING_MONUMENT'):
            actions = '\n'.join(WORKER_ACTIONS.splitlines()[:2]) + f'\n3 0 human_active 0 -1 {replacement}\n'
            out, result, _ = self.invoke('unfinished_' + replacement.split()[0], actions)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 2)

    def test_repeated_training_preserves_every_produced_id(self):
        actions = '\n'.join(WORKER_ACTIONS.splitlines()[:6]) + '''
7 2 human_active 0 -1 train 3 4 UNIT_WORKER
8 2 human_active 0 -1 end_turn -1 -1 -
9 3 human_active 0 -1 end_turn -1 -1 -
10 4 human_active 0 -1 checkpoint -1 -1 both_workers
'''
        _, result, _ = self.invoke('two_workers', actions)
        self.assertEqual(result.returncode, 0, result.stderr)
        out, result, _ = self.invoke_mutation('lost_first_worker', actions, 'seq == 10',
            "data['players'][0]['units'] = [u for u in data['players'][0]['units'] if u['id'] != 2001]")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), 10)

    def test_policy_effect_and_persistence(self):
        for fault in ('policy_pass', 'policy_free', 'policy_null_opener'):
            with self.subTest(fault=fault):
                out, result, record = self.invoke(fault, POLICY_ACTIONS)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(record['status'], 'pass')
                final = json.loads((out / 'snap_final.json').read_text())
                policies = final['diagnostics']['economy']['players'][0]['policies']
                self.assertTrue(policies['branches'][0]['unlocked'])
                self.assertEqual(policies['owned'], [] if fault == 'policy_null_opener' else ['POLICY_TRADITION'])
                self.assertEqual(policies['free'], 0)
                requests = [json.loads(line) for line in (out / 'received.jsonl').read_text().splitlines()]
                self.assertEqual(requests, ['1 ' + line for line in POLICY_ACTIONS.splitlines()] + ['1 5 close'])
        _, result, _ = self.invoke('policy_other_branch', POLICY_ACTIONS.replace('TRADITION', 'LIBERTY'))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_policy_malformed_or_unavailable_before_dispatch(self):
        cases = {
            'missing': "del p['policies']",
            'null': "p['policies'] = None",
            'version': "p['policies']['version'] = 2",
            'culture_missing': "del p['policies']['culture100']",
            'culture_null': "p['policies']['culture100'] = None",
            'culture_negative': "p['policies']['culture100'] = -1",
            'culture_fractional': "p['policies']['culture100'] = 25.5",
            'cost_missing': "del p['policies']['next_cost']",
            'cost_boolean': "p['policies']['next_cost'] = False",
            'free_missing': "del p['policies']['free']",
            'free_negative': "p['policies']['free'] = -1",
            'owned_missing': "del p['policies']['owned']",
            'owned_invalid': "p['policies']['owned'] = ['TECH_POTTERY']",
            'owned_duplicate': "p['policies']['owned'] = ['POLICY_TRADITION'] * 2",
            'branches_missing': "del p['policies']['branches']",
            'branches_duplicate': "p['policies']['branches'].append(p['policies']['branches'][0])",
            'branch_type_duplicate': "p['policies']['branches'][1]['type'] = 'POLICY_BRANCH_TRADITION'",
            'branch_type_invalid': "p['policies']['branches'][0]['type'] = 'POLICY_TRADITION'",
            'branch_id_negative': "p['policies']['branches'][0]['id'] = -1",
            'opener_missing': "del p['policies']['branches'][0]['opener']",
            'opener_invalid': "p['policies']['branches'][0]['opener'] = 'TECH_POTTERY'",
            'unlocked_missing': "del p['policies']['branches'][0]['unlocked']",
            'unlocked_invalid': "p['policies']['branches'][0]['unlocked'] = 0",
            'budget': "p['policies']['culture100'] = 2499",
            'already_unlocked': "p['policies']['branches'][0]['unlocked'] = True",
            'absent_identity': "p['policies']['branches'].pop(0)",
            'unavailable': "data['diagnostics']['coverage'] = {'missing': {'diagnostics.economy.players[id=0].policies': 'getter unavailable'}}",
        }
        for name, mutation in cases.items():
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('policy_' + name, POLICY_ACTIONS, 'seq == 0', mutation)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertFalse((out / 'received.jsonl').exists(), 'dispatched with missing policy prerequisites')

    def test_policy_ack_requires_exact_effect_and_retains_it(self):
        cases = {
            'noop': (1, "p['policies']['branches'][0]['unlocked'] = False; p['policies']['owned'] = []"),
            'no_opener': (1, "p['policies']['owned'] = []"),
            'wrong_branch': (1, "p['policies']['branches'][0]['unlocked'] = False; p['policies']['branches'][1]['unlocked'] = True"),
            'extra_branch': (1, "p['policies']['branches'][1]['unlocked'] = True"),
            'extra_policy': (1, "p['policies']['owned'].append('POLICY_LIBERTY')"),
            'identity': (1, "p['policies']['branches'][0]['id'] = 9"),
            'opener_identity': (1, "p['policies']['branches'][0]['opener'] = 'POLICY_LIBERTY'"),
            'missing_at_ack': (1, "del p['policies']"),
            'lost_on_checkpoint': (2, "p['policies']['branches'][0]['unlocked'] = False"),
            'lost_on_turn': (3, "p['policies']['owned'] = []"),
            'lost_on_close': (5, "p['policies']['owned'] = []"),
            'unavailable_after': (2, "data['diagnostics']['coverage'] = {'missing': {'diagnostics.economy.players[id=0].policies.branches': 'getter unavailable'}}"),
        }
        for name, (seq, mutation) in cases.items():
            with self.subTest(name=name):
                out, result, record = self.invoke_mutation('policy_' + name, POLICY_ACTIONS, f'seq == {seq}', mutation)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq,
                                 'sent actions after invalid policy acknowledgment')

    def test_policy_action_preflight(self):
        cases = {
            'unit': POLICY_ACTIONS.replace('-1 policy_branch', '0 policy_branch'),
            'coords': POLICY_ACTIONS.replace('policy_branch -1 -1', 'policy_branch 0 -1'),
            'phase': POLICY_ACTIONS.replace('1 0 human_active', '1 0 initial'),
            'prefix': POLICY_ACTIONS.replace('POLICY_BRANCH_TRADITION', 'POLICY_TRADITION'),
            'empty': POLICY_ACTIONS.replace('POLICY_BRANCH_TRADITION', 'POLICY_BRANCH_'),
            'case': POLICY_ACTIONS.replace('TRADITION', 'Tradition'),
            'long': POLICY_ACTIONS.replace('POLICY_BRANCH_TRADITION', 'POLICY_BRANCH_' + 'A' * 84),
        }
        for name, actions in cases.items():
            with self.subTest(name=name):
                out, result, record = self.invoke('policy_preflight_' + name, actions)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIsNone(record['host_pid'])
                self.assertFalse((out / 'received.jsonl').exists())

    def test_followup_research_keeps_completion_until_building_finishes(self):
        out, result, record = self.invoke('followup_complete', FOLLOWUP_ACTIONS)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')
        final = json.loads((out / 'snap_final.json').read_text())['diagnostics']['economy']['players'][0]
        self.assertEqual(final['known_techs'], ['TECH_POTTERY', 'TECH_MINING'])
        self.assertEqual(final['research']['type'], 'TECH_ANIMAL_HUSBANDRY')
        self.assertEqual(final['cities'][0]['built_buildings'], ['BUILDING_MONUMENT'])
        for seq in (7, 8, 13):
            with self.subTest(seq=seq):
                out, result, record = self.invoke_mutation('lost_prior_' + str(seq), FOLLOWUP_ACTIONS,
                    f'seq == {seq}', "p['known_techs'].remove('TECH_POTTERY')", 'followup_complete')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)

    def test_reselection_requires_completed_previous_item(self):
        research = '1 0 human_active 0 -1 research -1 -1 TECH_POTTERY\n2 0 human_active 0 -1 research -1 -1 TECH_MINING\n'
        production = ('1 0 human_active 0 1001 found -1 -1 -\n'
                      '2 0 human_active 0 -1 production 3 4 BUILDING_MONUMENT\n'
                      '3 0 human_active 0 -1 production 3 4 BUILDING_SHRINE\n')
        for name, actions, sent in [('research', research, 1), ('building', production, 2)]:
            with self.subTest(name=name):
                out, result, record = self.invoke('reselection_' + name, actions)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn('has not completed', record['error'])
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), sent)

    def test_followup_building_retains_prior_completion(self):
        actions = (CITY_ACTIONS + '21 5 human_active 0 -1 production 3 4 BUILDING_SHRINE\n'
                   '22 5 human_active 0 -1 end_turn -1 -1 -\n')
        out, result, record = self.invoke_mutation('building_followup', actions, 'False', 'pass', 'city_complete')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')
        city = json.loads((out / 'snap_final.json').read_text())['diagnostics']['economy']['players'][0]['cities'][0]
        self.assertEqual(city['built_buildings'], ['BUILDING_MONUMENT'])
        self.assertEqual(city['production']['type'], 'BUILDING_SHRINE')
        self.assertGreater(city['production']['progress100'], 0)
        for seq in (21, 23):
            with self.subTest(seq=seq):
                out, result, record = self.invoke_mutation('lost_building_' + str(seq), actions,
                    f'seq == {seq}', "p['cities'][0]['built_buildings'] = []", 'city_complete')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertEqual(len((out / 'received.jsonl').read_text().splitlines()), seq)

    def test_incremental_success_and_run_wrapper(self):
        out, result, record = self.invoke('pass')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')
        self.assertEqual(record['host_exit_code'], 0)
        self.assertIsNone(record['error'])
        self.assertFalse(alive(record['host_pid']))
        protocol = [json.loads(line) for line in (out / 'protocol.jsonl').read_text().splitlines()]
        self.assertEqual([p['direction'] for p in protocol], ['response'] + ['request', 'response'] * 7)
        self.assertEqual([p['line'] for p in protocol if p['direction'] == 'request'],
                         ['1 ' + line for line in ACTIONS.splitlines()] + ['1 7 close'])
        stand = self.root / 'stand.py'
        stand.write_text('import json,sys\nfrom pathlib import Path\n'
                         'Path(sys.argv[-1]).write_text(json.dumps(sys.argv[1:]))\n'
                         'sys.exit(1)\n')
        output = self.root / 'wrapper_args.json'
        wrapped = subprocess.run([str(EXE), 'run', '--stand', str(stand), '--', 'argument with spaces', str(output)],
                                 capture_output=True, text=True, timeout=5)
        self.assertEqual(wrapped.returncode, 1, wrapped.stderr)
        self.assertEqual(json.loads(output.read_text()),
                         ['--session-client', str(EXE), 'argument with spaces', str(output)])

    def test_protocol_and_state_fail_closed(self):
        faults = ['wrong_id', 'wrong_pid', 'wrong_version', 'unknown_status', 'unknown_field',
                  'missing_field', 'duplicate_field', 'wrong_path', 'wrong_phase', 'invalid_json',
                  'oversized', 'truncated', 'missing_snapshot', 'snapshot_version', 'snapshot_turn',
                  'snapshot_player', 'inactive', 'missing_unit', 'unit_disappeared', 'rejected',
                  'startup_error', 'crash', 'no_move', 'no_spend', 'no_turn', 'double_turn',
                  'no_restore', 'bad_result', 'missing_result', 'exit_nonzero', 'extra_response']
        for fault in faults:
            with self.subTest(fault=fault):
                out, result, record = self.invoke(fault)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertTrue(record['error'])
                self.assertFalse(alive(record['host_pid']))
                if fault in ('rejected', 'no_move', 'no_spend', 'unit_disappeared'):
                    requests = [json.loads(line) for line in (out / 'received.jsonl').read_text().splitlines()]
                    self.assertLessEqual(len(requests), 2, 'sent actions after failed acknowledgment')

    def test_city_five_turns_and_completion(self):
        for name in ('city_pass', 'city_complete', 'city_second'):
            with self.subTest(name=name):
                out, result, record = self.invoke(name, CITY_ACTIONS)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(record['status'], 'pass')
                self.assertFalse(alive(record['host_pid']))
                protocol = [json.loads(line) for line in (out / 'protocol.jsonl').read_text().splitlines()]
                requests = [p['line'] for p in protocol if p['direction'] == 'request']
                expected = ['1 ' + line for line in CITY_ACTIONS.splitlines()] + ['1 21 close']
                expected[3] = '1 4 0 human_active 0 8192 production 3 4 BUILDING_MONUMENT'
                self.assertEqual(requests, expected)
                responses = [json.loads(p['line']) for p in protocol if p['direction'] == 'response']
                self.assertEqual({r['pid'] for r in responses}, {record['host_pid']})
                final = json.loads((out / 'snap_final.json').read_text())
                self.assertEqual(final['turn'], 5)
                self.assertNotIn(1001, [u['id'] for u in final['players'][0]['units']])
                economy = final['diagnostics']['economy']['players'][0]
                if name == 'city_complete':
                    self.assertIn('TECH_POTTERY', economy['known_techs'])
                    self.assertIn('BUILDING_MONUMENT', economy['cities'][0]['built_buildings'])
                else:
                    self.assertEqual(economy['research']['progress100'], 3000)
                    city = next(c for c in economy['cities'] if c['id'] == 8192)
                    self.assertEqual(city['production']['progress100'], 4000)

    def test_legacy_without_diagnostics_fails_before_dispatch(self):
        out, result, record = self.invoke('legacy_no_economy')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(record['status'], 'fail')
        self.assertIn('diagnostics', record['error'])
        self.assertFalse((out / 'received.jsonl').exists())
        self.assertFalse(alive(record['host_pid']))

    def test_completed_selection_requires_observed_nullable_state(self):
        source = (HERE / 'fake_host.py').read_text()
        cases = {
            'valid_idle': 'pass',
            'missing_research': "del p['research']",
            'null_research': "p['research'] = None",
            'incomplete_research': "del p['research']['id']",
            'invalid_idle_research': "p['research']['progress100'] = 0",
            'missing_production': "del p['cities'][0]['production']",
            'null_production': "p['cities'][0]['production'] = None",
            'incomplete_production': "del p['cities'][0]['production']['cost']",
            'invalid_idle_production': "p['cities'][0]['production']['kind'] = 'building'",
            'unavailable_research': "data['diagnostics']['coverage'] = {'missing': {'diagnostics.economy.players[id=0].research': 'getter unavailable'}}",
            'unavailable_production': "data['diagnostics']['coverage'] = {'missing': {'diagnostics.economy.players[id=0].cities[id=8192].production': 'getter unavailable'}}",
            'missing_at_close': "del p['research']",
        }
        for name, mutation in cases.items():
            with self.subTest(name=name):
                out, cmd = self.command('completed_' + name, CITY_ACTIONS)
                condition = "name == 'snap_final.json'" if name == 'missing_at_close' else "state['turn'] >= 2"
                wrapper = out / 'completed_host.py'
                wrapper.write_text(source.replace('    data = copy.deepcopy(state)\n',
                    '    data = copy.deepcopy(state)\n'
                    f'    if {condition}:\n'
                    "        p = data['diagnostics']['economy']['players'][0]\n"
                    f'        {mutation}\n'), encoding='utf-8')
                cmd[cmd.index(str(HERE / 'fake_host.py'))] = str(wrapper)
                result = subprocess.run(cmd, env={**os.environ, 'SESSION_FAULT': 'city_complete'},
                                        capture_output=True, text=True, timeout=8)
                record = json.loads((out / 'session_result.json').read_text())
                valid = name == 'valid_idle'
                self.assertEqual(result.returncode, 0 if valid else 2, result.stderr)
                self.assertEqual(record['status'], 'pass' if valid else 'fail')
                self.assertFalse(alive(record['host_pid']))
                requests = (out / 'received.jsonl').read_text().splitlines()
                self.assertEqual(len(requests), 21 if valid or name == 'missing_at_close' else 10,
                                 'sent actions after unavailable completion feedback')

    def test_found_after_move_does_not_require_consumed_unit_movement(self):
        actions = '''1 0 human_active 0 1001 move 4 4 -
2 0 human_active 0 1001 found -1 -1 -
3 0 human_active 0 1002 skip -1 -1 -
4 0 human_active 0 -1 end_turn -1 -1 -
'''
        _, result, record = self.invoke('city_move_found', actions)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(record['status'], 'pass')

    def test_city_feedback_stops_at_first_failed_effect(self):
        faults = {
            'city_settler_survives': (1, 'consume'), 'city_no_found': (1, 'exactly one'),
            'city_two_founded': (1, 'exactly one'), 'city_wrong_tile': (1, 'unit tile'),
            'city_missing_units': (1, 'missing units'), 'city_found_identity': (1, 'identity mismatch'),
            'city_missing_economy': (1, 'diagnostics.economy'),
            'city_wrong_research': (3, 'selection'), 'city_research_missing_progress': (3, 'progress100'),
            'city_research_null_progress': (3, 'progress100'), 'city_research_negative_progress': (3, 'progress/cost'),
            'city_research_missing_cost': (3, 'cost'), 'city_research_missing_known': (3, 'known_techs'),
            'city_research_immediate': (3, 'immediate completion'),
            'city_selector_absent': (3, 'human city disappeared'), 'city_selector_ambiguous': (3, 'ambiguous'),
            'city_duplicate_id': (3, 'duplicate city'), 'city_selector_owner': (3, 'identity mismatch'),
            'city_selector_coords': (3, 'identity mismatch'), 'city_selector_identity': (3, 'missing city economy'),
            'city_selector_duplicate': (3, 'identity mismatch'), 'city_building_already_built': (3, 'already built'),
            'city_wrong_building': (4, 'selection'), 'city_wrong_kind': (4, 'building production'),
            'city_building_missing_progress': (4, 'progress100'), 'city_building_null_progress': (4, 'progress100'),
            'city_building_missing_cost': (4, 'cost'), 'city_building_missing_built': (4, 'built_buildings'),
            'city_building_immediate': (4, 'immediate completion'), 'city_production_identity': (4, 'human city disappeared'),
            'city_checkpoint_research_change': (5, 'diagnostics.economy.players[0].research.type'),
            'city_checkpoint_progress': (5, 'diagnostics.economy.players[0].research.progress100'),
            'city_checkpoint_building_change': (5, 'diagnostics.economy.players[0].cities[0].production.type'),
            'city_no_research_progress': (7, 'failed to advance'), 'city_no_building_progress': (7, 'failed to advance'),
            'city_research_changed': (7, 'selection'), 'city_research_id_changed': (7, 'changed identity'),
            'city_progress_missing_on_turn': (7, 'progress100'), 'city_regression': (7, 'progress/cost'),
            'city_building_changed': (7, 'selection'), 'city_building_id_changed': (7, 'changed identity'),
            'city_lost_city': (7, 'human city disappeared'), 'city_owner_changed': (7, 'identity mismatch'),
            'city_lost_completion': (13, 'selection'),
        }
        for fault, (last_request, error) in faults.items():
            with self.subTest(fault=fault):
                out, result, record = self.invoke(fault, CITY_ACTIONS)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertIn(error, record['error'])
                self.assertFalse(alive(record['host_pid']))
                requests = (out / 'received.jsonl').read_text().splitlines()
                self.assertEqual(len(requests), last_request, 'sent actions after failed acknowledgment')

    def test_city_preflight(self):
        cases = {
            'city_bad_symbol': CITY_ACTIONS.replace('TECH_POTTERY', 'TECH_pottery'),
            'city_empty_symbol': CITY_ACTIONS.replace('TECH_POTTERY', 'TECH_'),
            'city_long_symbol': CITY_ACTIONS.replace('TECH_POTTERY', 'TECH_' + 'A' * 92),
            'city_bad_found_id': CITY_ACTIONS.replace('1001 found', '-1 found'),
            'city_file_city_id': CITY_ACTIONS.replace('-1 production', '8192 production'),
            'city_bad_coords': CITY_ACTIONS.replace('production 3 4', 'production -1 -1'),
            'city_bad_building': CITY_ACTIONS.replace('BUILDING_MONUMENT', 'UNIT_WARRIOR'),
            'city_bad_research_id': CITY_ACTIONS.replace('-1 research', '0 research'),
            'city_missing_found_unit': CITY_ACTIONS,
            'city_found_no_moves': CITY_ACTIONS,
        }
        for name, actions in cases.items():
            with self.subTest(name=name):
                out, completed, record = self.invoke(name, actions)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertFalse((out / 'received.jsonl').exists())

    def test_preflight_and_current_state_stop_before_dispatch(self):
        cases = {
            'bad_type': ACTIONS.replace('move 4 4', 'teleport 4 4'),
            'bad_phase': ACTIONS.replace('initial', 'ai_active'),
            'duplicate_id': ACTIONS.replace('2 0 human_active', '1 0 human_active'),
            'truncated_actions': ACTIONS.rstrip(),
            'reserved_checkpoint': ACTIONS.replace('before_human', 'step_1'),
            'wrong_turn': ACTIONS.replace(' 0 ', ' 1 ', 1),
            'actual_wrong_turn': ACTIONS.replace(' 0 initial', ' 2 initial').replace(' 0 human_active', ' 2 human_active'),
            'wrong_player': ACTIONS.replace('initial 0 ', 'initial 1 '),
        }
        for name, actions in cases.items():
            with self.subTest(case=name):
                out, completed, record = self.invoke(name, actions)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertEqual(record['status'], 'fail')
                self.assertFalse((out / 'received.jsonl').exists())

    def test_timeouts_kill_only_owned_tree(self):
        unrelated = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])
        try:
            for fault in ('hang', 'step_timeout'):
                with self.subTest(fault=fault):
                    out, result, record = self.invoke(fault, timeout=800)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    stage = 'ready' if fault == 'hang' else 'checkpoint 1'
                    self.assertEqual(record['error'], stage + ': timeout: session deadline exceeded')
                    self.assertFalse(alive(record['host_pid']))
                    if (out / 'fake_pids.json').exists():
                        self.assertTrue(all(not alive(pid) for pid in json.loads((out / 'fake_pids.json').read_text())))
                    self.assertIsNone(unrelated.poll())
        finally:
            unrelated.kill()
            unrelated.wait()

    def test_write_timeout(self):
        actions = ''.join(f'{i} 0 initial 0 -1 checkpoint -1 -1 c{i}\n' for i in range(1, 10001))
        _, result, record = self.invoke('write_blocked', actions, timeout=1500)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertTrue(record['error'].startswith('timeout:'), record)
        self.assertFalse(alive(record['host_pid']))

    def test_console_cancellation(self):
        out, cmd = self.command('cancel', timeout=10000)
        startup = subprocess.STARTUPINFO()
        startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        driver = subprocess.Popen(cmd, env={**os.environ, 'SESSION_FAULT': 'hang'},
                                  creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            until = time.monotonic() + 5
            while not (out / 'fake_pids.json').exists() and time.monotonic() < until:
                time.sleep(.02)
            self.assertTrue((out / 'fake_pids.json').exists(), 'host did not start')
            # An isolated helper attaches to the hidden driver's console and sends Ctrl+Break.
            helper = '''import ctypes,sys,time
k=ctypes.windll.kernel32
k.FreeConsole()
assert k.AttachConsole(int(sys.argv[1]))
handler=ctypes.WINFUNCTYPE(ctypes.c_int,ctypes.c_ulong)(lambda event: 1)
assert k.SetConsoleCtrlHandler(handler,True)
assert k.GenerateConsoleCtrlEvent(1,0)
time.sleep(.2)
k.FreeConsole()
'''
            subprocess.run([sys.executable, '-c', helper, str(driver.pid)], check=True, timeout=3)
            _, stderr = driver.communicate(timeout=5)
            self.assertEqual(driver.returncode, 2, stderr)
            record = json.loads((out / 'session_result.json').read_text())
            self.assertEqual(record['error'], 'ready: cancelled')
            self.assertTrue(all(not alive(pid) for pid in json.loads((out / 'fake_pids.json').read_text())))
        finally:
            if driver.poll() is None:
                driver.kill()
                driver.communicate(timeout=5)

    def test_driver_death_kills_host_and_descendant(self):
        out, cmd = self.command('parent_death', timeout=10000)
        driver = subprocess.Popen(cmd, env={**os.environ, 'SESSION_FAULT': 'parent_death'},
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            until = time.monotonic() + 5
            while not (out / 'fake_pids.json').exists() and time.monotonic() < until:
                time.sleep(.02)
            self.assertTrue((out / 'fake_pids.json').exists(), 'host did not start')
            pids = json.loads((out / 'fake_pids.json').read_text())
            self.assertTrue(all(alive(pid) for pid in pids))
            driver.kill()
            driver.communicate(timeout=5)
            until = time.monotonic() + 3
            while any(alive(pid) for pid in pids) and time.monotonic() < until:
                time.sleep(.02)
            self.assertTrue(all(not alive(pid) for pid in pids))
            self.assertNotEqual(json.loads((out / 'session_result.json').read_text())['status'], 'pass')
        finally:
            if driver.poll() is None:
                driver.kill()
                driver.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main(verbosity=2)
