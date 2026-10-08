"""Strict player-boundary tests. Fake protocol only; never loads the game."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import test_session as session


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='civ5-observation-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.counter = 0

    def invoke(self, actions=session.ACTIONS, mutation='', condition='seq == 0 and viewer == 0',
               flags=None, fault='pass', stale=None):
        self.counter += 1
        out = self.root / str(self.counter)
        out.mkdir()
        (out / 'actions.txt').write_text(actions, encoding='ascii')
        source = (session.HERE / 'fake_host.py').read_text()
        if mutation:
            source = source.replace('            # Observation mutation point for tests; private debug state remains unchanged.',
                                    f'            if {condition}:\n                {mutation}')
        wrapper = out / 'host.py'
        wrapper.write_text(source, encoding='utf-8')
        if stale:
            (out / stale).write_text('{}')
        cmd = [str(session.EXE), 'session', '--host', sys.executable, '--actions', str(out / 'actions.txt'),
               '--out', str(out), '--timeout-ms', '4000', '--', str(wrapper), '--out', str(out), '--command', 'none']
        cmd += ['--mode', 'new', '--observe-players', '0,1'] if flags is None else flags
        result = subprocess.run(cmd, env={**os.environ, 'SESSION_FAULT': fault}, capture_output=True,
                                text=True, timeout=9)
        record = json.loads((out / 'session_result.json').read_text())
        received = [json.loads(line) for line in (out / 'received.jsonl').read_text().splitlines()] if (out / 'received.jsonl').exists() else []
        return out, result, record, received

    def passed(self, run):
        self.assertEqual(run[1].returncode, 0, run[2])
        self.assertEqual(run[2]['status'], 'pass')

    def refused(self, run, sent=0):
        self.assertEqual(run[1].returncode, 2, run[2])
        self.assertEqual(run[2]['status'], 'fail')
        self.assertEqual(len(run[3]), sent, run[3])

    def test_distinct_views_ordered_forwarding_and_legacy_mode(self):
        run = self.invoke(flags=['--mode', 'new', '--observe-players', '1,0'])
        self.passed(run)
        self.assertEqual(run[2]['observation_mode'], 'player_v1')
        self.assertEqual(run[2]['observe_players'], [1, 0])
        self.assertEqual((run[0] / 'received_observe_players.txt').read_text(), '1,0')
        a, b = (json.loads((run[0] / f'obs_initial_p{i}.json').read_text()) for i in (0, 1))
        self.assertNotEqual(a['own']['units'], b['own']['units'])
        self.assertFalse(b['viewer']['can_issue_commands'])
        legacy = self.invoke(flags=[])
        self.passed(legacy)
        self.assertEqual(legacy[2]['observation_mode'], 'debug_control')
        self.assertEqual(legacy[2]['observe_players'], [])

    def test_invalid_flags_and_unobserved_actor_fail_before_host(self):
        for flags in (['--mode', 'load', '--observe-players', '0'], ['--observe-players', '0'],
                      ['--mode', 'new', '--observe-players', '0,0'], ['--mode', 'new', '--observe-players', '64'],
                      ['--mode', 'new', '--observe-players', '00,1'],
                      ['--mode', 'new', '--observe-players', '0,'], ['--mode', 'new', '--observe-players', '1'],
                      ['--mode', 'new', '--observe-players=0'],
                      ['--mode', 'new', '--observe-players', '0', '--observe-players', '1']):
            with self.subTest(flags=flags):
                run = self.invoke(flags=flags)
                self.refused(run)
                self.assertIsNone(run[2]['host_pid'])

    def test_missing_sidecars_all_requested_viewers_and_stale_artifacts(self):
        for condition, sent in [('seq == 0 and viewer == 0', 0), ('seq == 0 and viewer == 1', 0),
                                ('seq == 2 and viewer == 1', 2), ('status == "closed" and viewer == 0', 7)]:
            with self.subTest(condition=condition):
                self.refused(self.invoke(mutation='continue', condition=condition), sent)
        self.refused(self.invoke(stale='obs_step_2_p1.json'))

    def test_strict_identity_types_and_private_fields(self):
        for mutation in ("obs['version'] = 2", "obs['viewer']['player'] = 1", "obs['turn'] = 1",
                         "obs['viewer']['can_issue_commands'] = 1", "obs['debug'] = {}",
                         "obs['rng'] = {}", "obs['own']['units'][0]['mission'] = []",
                         "obs['own']['economy']['players'].append(dict(obs['own']['economy']['players'][0]))",
                         "del obs['plots'][-1]['owner']", "del obs['plots'][-1]['current']",
                         "del obs['own']['economy']['players'][0]['research']['cost']",
                         "obs['own']['units'][0]['damage'] = -1",
                         "obs['own']['units'].append(dict(obs['own']['units'][0]))"):
            with self.subTest(mutation=mutation):
                self.refused(self.invoke(mutation=mutation))

    def test_visible_foreign_data_cannot_claim_fog_or_unmet_identity(self):
        unit = "dict(owner=None,id=88,type='UNIT_SCOUT',x=0,y=0,damage=0,max_hp=100)"
        self.refused(self.invoke(mutation=f"obs['visible_units'].append({unit})"))
        self.refused(self.invoke(mutation="obs['plots'][0]['owner'] = 1"))
        self.refused(self.invoke(mutation="obs['plots'][-1]['current'] = dict(obs['plots'][0]['current'])"))
        self.refused(self.invoke(mutation="obs['visible_units'].append(dict(owner=1,id=88,type='UNIT_SCOUT',x=3,y=4,damage=0,max_hp=100))"))
        for owner in ('None', '63'):
            self.refused(self.invoke(fault='combat_pass', mutation=f"obs['visible_units'] = [dict(owner={owner},id=88,type='UNIT_SCOUT',x=x,y=4,damage=0,max_hp=100) for x in (3,4)]"))
            self.refused(self.invoke(fault='combat_pass', mutation=f"obs['visible_cities'] = [dict(owner={owner},id=88,name='Duplicate',pop=1,x=x,y=4,damage=0,max_hp=258) for x in (3,4)]"))

    def test_observed_actor_and_permission_have_no_debug_fallback(self):
        actions = '1 0 human_active 0 1002 move 4 4 -\n'
        self.refused(self.invoke(actions, mutation="obs['own']['units'].pop()"))
        self.refused(self.invoke(actions, mutation="obs['viewer']['can_issue_commands'] = False"))
        self.refused(self.invoke(actions, mutation="obs['own']['units'][1]['moves'] = 0"))

    def test_research_policy_and_city_resolution_use_observations(self):
        self.passed(self.invoke(session.FOLLOWUP_ACTIONS, fault='followup_complete'))
        self.passed(self.invoke(session.SETTLER_ACTIONS, fault='settler_cities'))
        self.passed(self.invoke(session.POLICY_ACTIONS))
        self.refused(self.invoke('1 0 human_active 0 -1 research -1 -1 TECH_POTTERY\n',
                                mutation="obs['own']['economy']['players'][0]['known_techs'] = ['TECH_POTTERY']"))
        self.refused(self.invoke(session.POLICY_ACTIONS, mutation="obs['own']['economy']['players'][0]['policies']['culture100'] = 0"))
        actions = '1 0 human_active 0 1001 found -1 -1 -\n2 0 human_active 0 -1 production 3 4 BUILDING_MONUMENT\n'
        self.refused(self.invoke(actions, condition='seq == 1 and viewer == 0',
                                mutation="obs['own']['cities'] = []; obs['own']['economy']['players'][0]['cities'] = []"), 1)
        self.refused(self.invoke(actions, condition='seq == 1 and viewer == 0',
                                mutation="obs['own']['cities'][0]['id'] = 99; obs['own']['economy']['players'][0]['cities'][0]['id'] = 99"), 1)

    def test_attack_and_promotion_reject_private_only_evidence(self):
        self.passed(self.invoke(session.COMBAT_ACTIONS, fault='combat_pass'))
        actions = '1 0 human_active 0 1002 attack 4 4 63:1012\n'
        for mutation in ("obs['visible_units'] = []", "obs['visible_units'][0]['owner'] = None",
                         "obs['contacts'][0]['at_war'] = False"):
            with self.subTest(mutation=mutation):
                self.refused(self.invoke(actions, fault='combat_pass', mutation=mutation))
        actions = ('1 0 human_active 0 1002 attack 4 4 63:1012\n'
                   '2 0 human_active 0 1002 promote -1 -1 PROMOTION_SHOCK_1\n')
        self.refused(self.invoke(actions, fault='combat_pass', condition='seq == 1 and viewer == 0',
                                mutation="obs['own']['units'][1]['promotion_ready'] = False"), 1)

    def test_worker_preflight_uses_observed_position_and_type(self):
        self.passed(self.invoke(session.WORKER_ACTIONS, fault='worker_pass'))
        for mutation in ("obs['own']['units'][-1]['type'] = 'UNIT_SCOUT'",
                         "obs['own']['units'][-1]['x'] = 3",
                         "obs['plots'][2]['owner'] = -1"):
            with self.subTest(mutation=mutation):
                self.refused(self.invoke(session.WORKER_ACTIONS, fault='worker_pass',
                                         condition='seq == 7 and viewer == 0', mutation=mutation), 7)

    def test_checkpoint_and_close_cannot_change_observation(self):
        self.refused(self.invoke(mutation="obs['own']['units'][0]['experience100'] += 1", condition='seq == 1 and viewer == 0'), 1)
        self.refused(self.invoke(mutation="obs['own']['units'][0]['experience100'] += 1", condition='status == "closed" and viewer == 1'), 7)


if __name__ == '__main__':
    unittest.main()
