"""Pure H1 checks; recorded observation fixtures come from stand/evidence."""
import copy
from contextlib import closing
import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from stand.bench import agent, run_episode as bench
from stand.play import play
from stand.play.commands import parse
from stand.play.view import Names, render, select_default

ROOT = Path(__file__).resolve().parents[2]


def observation(label='initial'):
    return json.loads((ROOT / 'stand/evidence/h1-observations.json').read_text())[label]['observation']


class RenderAndCommands(unittest.TestCase):
    def test_recorded_views_render_without_mutating_or_hidden_input(self):
        for label in ('initial', 'city', 'turn10'):
            obs = observation(label)
            before = copy.deepcopy(obs)
            text = render(obs, select_default(obs), Names())
            self.assertEqual(obs, before)
            for required in ('Legend:', 'Own units', 'Own cities:', 'Economy:', 'Research:', 'Mandatory:',
                             'research choices', 'Met players:', 'Visible foreign units:', 'orders unavailable'):
                self.assertIn(required, text)
            obs['diagnostics'] = {'gold': 123456789}
            with self.assertRaises(ValueError):
                render(obs, select_default(obs), Names())

    def test_fog_is_unknown_and_own_details_stay_observed(self):
        obs = observation()
        u = obs['own']['units'][0]
        p = next(p for p in obs['plots'] if (p['x'], p['y']) == (u['x'], u['y']))
        p.update(visible=False, current=None)
        text = render(obs, ('units', u['id']), Names())
        self.assertIn('~~~', text)
        self.assertIn(f"{u['moves']}/60", text)
        self.assertIn(f"HP={u['max_hp']-u['damage']}/{u['max_hp']}", text)
        self.assertNotIn('growth=0', text)

    def test_selection_movement_and_found(self):
        obs = observation()
        selected = select_default(obs)
        u = next(u for u in obs['own']['units'] if u['id'] == selected[1])
        self.assertEqual(parse('found', obs, selected)[1]['command']['unit'], u['id'])
        self.assertEqual(parse(f'select {u["id"]}', obs, selected), ('select', selected))
        with self.assertRaisesRegex(ValueError, 'R-H1-05'):
            parse('move 3 4', obs, selected)
        obs['own']['units'] = [u]
        for direction in ('e', 'w', 'ne', 'nw', 'se', 'sw'):
            result = parse('move ' + direction, obs, selected)[1]['command']
            self.assertTrue(agent.adjacent(u, result['params']))
        for bad in ('move 999 999', 'move 12 6', 'select 999999', 'skip extra', 'found extra', 'quit extra'):
            with self.assertRaises(ValueError, msg=bad):
                parse(bad, obs, selected)
        obs['own']['units'][0]['moves'] = 0
        with self.assertRaisesRegex(ValueError, 'no movement'):
            parse('move e', obs, selected)

    def test_legal_research_production_policy_and_unsupported_choices(self):
        obs = observation('city')
        selected = select_default(obs)
        response = parse('research 1', obs, selected)[1]
        self.assertEqual(response['command']['params']['tech'], min(obs['choices']['research']))
        city = obs['own']['cities'][0]['id']
        response = parse(f'production {city} 1', obs, selected)[1]
        self.assertIn(response['command']['params']['building'], obs['choices']['production'][0]['buildings'])
        for bad in ('research 0', 'research TECH_FAKE', 'end_turn', f'production {city} BUILDING_FAKE'):
            with self.assertRaises(ValueError):
                parse(bad, obs, selected)
        obs['choices']['policies'] = ['POLICY_LEGAL_BUT_UNSUPPORTED']
        with self.assertRaisesRegex(ValueError, 'R-H1-04'):
            parse('policy POLICY_LEGAL_BUT_UNSUPPORTED', obs, selected)
        obs['own']['economy']['players'][0]['research']['id'] = 1
        with self.assertRaisesRegex(ValueError, 'R-H1-03'):
            parse('research 1', obs, selected)

    def test_attack_identity_war_and_promotion_readiness(self):
        self.assertTrue({'attack', 'promote'} <= {c['type'] for c in agent.COMMANDS})
        obs = observation()
        u = obs['own']['units'][0]
        u['type'] = 'UNIT_WARRIOR'
        selection = 'units', u['id']
        obs['contacts'] = [dict(player=63, team=63, at_war=True)]
        obs['visible_units'] = [dict(id=99, owner=63, type='UNIT_WARRIOR', x=u['x']+1, y=u['y'], damage=0, max_hp=100)]
        self.assertEqual(parse('attack 63:99', obs, selection)[1]['command']['params']['target_unit'], 99)
        obs['contacts'][0]['at_war'] = False
        with self.assertRaises(ValueError):
            parse('attack 63:99', obs, selection)
        with self.assertRaises(ValueError):
            parse('promote shock', obs, selection)
        u['promotion_ready'] = True
        self.assertEqual(parse('promote shock', obs, selection)[1]['command']['params']['promotion'], 'PROMOTION_SHOCK_1')

    def test_localization_private_database_is_read_only_and_not_formatter(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'localization.db'
            with closing(sqlite3.connect(p)) as db:
                db.execute('CREATE TABLE Language_en_US (Tag TEXT, Text TEXT)')
                db.executemany('INSERT INTO Language_en_US VALUES (?,?)', [
                    ('TXT_KEY_CITY_NAME_ROME', 'Rome'), ('TXT_KEY_UNIT_SETTLER', 'Settler'),
                    ('TXT_KEY_TECH_AGRICULTURE_TITLE', 'Agriculture'),
                    ('TXT_KEY_BUILDING_MONUMENT_DESC', '[COLOR_RED]Monument[ENDCOLOR]'),
                    ('TXT_KEY_MONUMENT', '[COLOR_RED]Monument[ENDCOLOR]'), ('TXT_KEY_ARG', '{1_Number} cities'),
                    ('TXT_KEY_UNTRUSTED', '\x1b[2Jbad\ntext')])
                db.commit()
            before = p.read_bytes()
            names = Names(p)
            self.assertEqual(names('TXT_KEY_CITY_NAME_ROME'), 'Rome')
            self.assertEqual(names('UNIT_SETTLER'), 'Settler')
            self.assertEqual(names('TECH_AGRICULTURE'), 'Agriculture')
            self.assertEqual(names('BUILDING_MONUMENT').strip(), 'Monument')
            self.assertEqual(names('TXT_KEY_ARG'), '{1_Number} cities')
            self.assertNotIn('\x1b', names('TXT_KEY_UNTRUSTED'))
            self.assertEqual(names('TXT_KEY_MISSING'), 'TXT_KEY_MISSING')
            self.assertEqual(p.read_bytes(), before)

    def test_x86_gate_includes_x64_for_human_play(self):
        self.assertEqual(bench.process_blockers([['civ5host64.exe', '99']], all_hosts=True), [['civ5host64.exe', '99']])


class ClientLoop(unittest.TestCase):
    def test_refusal_shown_journaled_not_retried_and_eof_closes(self):
        obs = observation()
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'play'
            directory = out / 'sessions/episode-interactive-1'
            fake = Path(temp) / 'fake.py'
            fake.write_text('''import json,sys,os
from pathlib import Path
obs=json.loads(sys.argv[1])
def reply(i,status):
 suffix='initial' if i==0 else 'final' if status=='closed' else f'step_{i}'
 Path(f'obs_{suffix}_p0.json').write_text(json.dumps(obs))
 print(json.dumps(dict(version=1,step=dict(id=i,status=status,error='occupied tile' if status=='rejected' else None),observation=obs)),flush=True)
reply(0,'ready')
for line in sys.stdin:
 r=json.loads(line)
 if r['op']=='close':
  Path('session_result.json').write_text(json.dumps(dict(version=1,status='pass',error=None,host_exit_code=0,host_pid=os.getpid(),observation_mode='player_v1',observe_players=[0,1])))
  reply(r['id'],'closed');break
 reply(r['id'],'rejected' if r['id']==1 else 'ok')
''')
            def prepare(args, out):
                directory.mkdir(parents=True)
                return directory, [sys.executable, str(fake), json.dumps(obs)], False
            args = SimpleNamespace(out=str(out), timeout=10)
            output = io.StringIO()
            with patch.object(play, 'prepare', side_effect=prepare), patch.object(play, 'Names', return_value=Names()), \
                 patch.object(bench, 'x86_slot', return_value=play.nullcontext()):
                code = play.play(args, io.StringIO('move e\nmove e\nskip\n'), output)
            self.assertEqual(code, 0)
            self.assertIn('Host: rejected: occupied tile', output.getvalue())
            self.assertIn('same host-refused command', output.getvalue())
            rows = [json.loads(line) for line in (out / 'steps.jsonl').read_text().splitlines()]
            self.assertEqual([r['host_result']['status'] for r in rows], ['rejected', 'ok'])
            self.assertEqual(len((out / 'latency.jsonl').read_text().splitlines()), 2)
            self.assertEqual(json.loads((out / 'result.json').read_text())['end_reason'], 'quit')

    def test_load_refuses_before_host_or_fixture_access(self):
        with self.assertRaisesRegex(ValueError, 'R-H1-01'):
            play.prepare(SimpleNamespace(load='Austria.Civ5Save'), Path('unused'))


if __name__ == '__main__':
    unittest.main()
