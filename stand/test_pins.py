"""Pins: make/check round trip on synthetic run directories; no engine."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

from stand import pins, snapdiff

EXP = dict(name='synthetic', fixture=dict(sha256='f' * 64), environment=dict(dll_sha256='d' * 64, db_sha256='b' * 64),
           actions=[dict(type='move', params={}), dict(type='checkpoint', params=dict(name='after_move')), dict(type='end_turn', params={})])


def snapshot(turn, moves):
    return dict(version=2, turn=turn, active_player=0, players=[dict(id=0, units=[dict(id=1002, x=4, y=4, moves=moves)])],
                map=dict(w=16, h=10, owned=0, plots_hash='00'), diagnostics=dict(
                    rng=dict(sync=dict(seed='1', call_count='0', reset_count='1')), economy=dict(version=1, players=[]),
                    work=dict(version=1, plots=[]), combat=dict(version=1, events=[]), city_health=dict(version=1, cities=[], changes=[])))


def write_run(directory, turn_moves):
    Path(directory, 'manifest.json').write_text(json.dumps(dict(git=dict(head='abc', dirty=False), host=dict(sha256='h' * 64),
        inputs=dict(dll=dict(sha256='d' * 64), db=dict(source=dict(sha256='b' * 64))))), encoding='utf-8')
    for name, (turn, moves) in zip(('initial', 'after_move', 'final'), turn_moves):
        Path(directory, f'snap_{name}.json').write_text(json.dumps(snapshot(turn, moves)), encoding='utf-8')
    Path(directory, 'events.jsonl').write_text('{"seq": 1, "type": "intro_greeting"}\n', encoding='utf-8')


class Pins(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.run = Path(self.tmp.name, 'run')
        self.run.mkdir()
        write_run(self.run, [(0, 120), (0, 60), (1, 120)])
        self.pin = pins.make(self.run, EXP, 'test')

    def test_round_trip_and_provenance(self):
        self.assertEqual(self.pin['provenance']['kind'], pins.KIND)
        self.assertEqual(list(self.pin['checkpoints']), ['initial', 'after_move', 'final'])
        self.assertEqual(self.pin['journals'], {'events.jsonl': [{'seq': 1, 'type': 'intro_greeting'}]})
        self.assertEqual(pins.check(self.run, EXP, self.pin), [])
        path = Path(self.tmp.name, 'synthetic.json')
        Path(pins.path_for(path)).write_text(json.dumps(self.pin), encoding='utf-8')
        self.assertEqual(pins.read(str(path)), self.pin)
        self.assertIsNone(pins.read(str(Path(self.tmp.name, 'other.json'))))

    def test_changed_value_missing_snapshot_and_journal_fail(self):
        other = Path(self.tmp.name, 'other')
        other.mkdir()
        write_run(other, [(0, 120), (0, 60), (1, 90)])             # moves not restored on the final turn
        problems = pins.check(other, EXP, self.pin)
        self.assertEqual(len(problems), 1)
        self.assertIn('snap_final.json: players[0].units[0].moves: 90 != 120', problems[0])
        os.remove(Path(other, 'snap_after_move.json'))
        self.assertTrue(any('snap_after_move.json' in p for p in pins.check(other, EXP, self.pin)))
        Path(other, 'events.jsonl').write_text('{"seq": 1, "type": "intro_greeting"}\n{"seq": 2}\n', encoding='utf-8')
        self.assertTrue(any(p.startswith('events.jsonl[1]') for p in pins.check(other, EXP, self.pin)))
        os.remove(Path(other, 'events.jsonl'))
        self.assertTrue(any('journals present' in p for p in pins.check(other, EXP, self.pin)))

    def test_wrong_inputs_and_checkpoints_fail(self):
        exp = copy.deepcopy(EXP)
        exp['environment']['dll_sha256'] = 'e' * 64
        self.assertTrue(any('dll_sha256' in p for p in pins.check(self.run, exp, self.pin)))
        exp = copy.deepcopy(EXP)
        exp['actions'][1]['params']['name'] = 'renamed'
        self.assertEqual(pins.check(self.run, exp, self.pin), ['pinned checkpoints differ from the experiment checkpoints'])

    def test_registry_identity_cannot_be_added_omitted_or_changed(self):
        exp = copy.deepcopy(EXP)
        exp['environment']['mods_sha256'] = 'a'*64
        manifest = json.loads((self.run/'manifest.json').read_text())
        manifest['inputs']['mods'] = {'source': {'sha256': 'a'*64}}
        (self.run/'manifest.json').write_text(json.dumps(manifest))
        pin = pins.make(self.run, exp, 'test')
        self.assertEqual(pins.check(self.run, exp, pin), [])
        for declared, expected in [(EXP, pin), (exp, self.pin)]:
            self.assertTrue(any('mods_sha256' in p for p in pins.check(self.run, declared, expected)))
        exp['environment']['mods_sha256'] = 'b'*64
        self.assertTrue(any('mods_sha256' in p for p in pins.check(self.run, exp, pin)))

    def test_unobserved_values_cannot_be_pinned(self):
        state = snapshot(1, 120)
        del state['diagnostics']['work']
        Path(self.run, 'snap_final.json').write_text(json.dumps(state), encoding='utf-8')
        with self.assertRaises(ValueError):
            pins.make(self.run, EXP, 'test')

    def test_raw_hashes_are_never_pinned(self):
        self.assertFalse(any(p.startswith('state_hash') or p.startswith('volatile') for p in pins.PATHS))
        self.assertTrue(all(not snapdiff._overlap(p, noise) for p in pins.PATHS for noise in snapdiff.NOISE_PATHS))


if __name__ == '__main__':
    unittest.main()
