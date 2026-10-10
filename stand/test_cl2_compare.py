"""Pure comparison controls: missing or altered evidence never becomes PASS."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from stand.cl2_compare import FIELDS, RUNS, cell, compare, extract


class CoreComparison(unittest.TestCase):
    def setUp(self):
        work = Path(__file__).resolve().parents[1] / 'host/work/cl2/tests'
        work.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=work)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.summary = dict(items={'1': {'runs': []}, '2': {'runs': {}}})
        self.probe = dict(cycles=[])
        for turn, run in RUNS.items():
            directory = self.root / str(turn)
            directory.mkdir()
            snapshot = dict(turn=turn, active_player=0, players=[dict(id=0, civ='CIVILIZATION_ROME',
                gold=62, num_cities=1, cities=[dict(id=1174, name='TXT_KEY_CITY_NAME_ROME', pop=6)],
                units=[dict(id=1002, type='UNIT_WARRIOR', x=68, y=32)])],
                diagnostics=dict(ai=dict(players=[dict(id=0, team=0)]), teams=[dict(id=0, techs=[0, 1])]))
            observation = dict(version=2, turn=turn, viewer=dict(player=0, team=0),
                own=dict(details=dict(economy=dict(treasury100=6290, happiness=26, excess_happiness=96))))
            snap = self.write(directory / 'snap_initial.json', snapshot)
            obs = self.write(directory / 'obs_initial_p0.json', observation)
            values = dict(extract(snapshot, observation), player_name='Augustus',
                          civilization_short='Rome', science=16, city_name='Rome')
            self.write(directory / 'cl2-values.json', values)
            self.probe['cycles'].append(dict(turn=turn, values=values))
            measurement = self.write(directory / 'measurement.json', dict(status='PASS',
                input=dict(sha256='input'), boundaries=[dict(turn=turn, step=0, observation=obs)]))
            self.summary['items']['1']['runs'].append(dict(turn=turn, status='PASS',
                snapshot=snap, input=dict(sha256='input')))
            self.summary['items']['2']['runs'][run] = dict(measurement=measurement)
        self.write(self.root / 'summary.json', self.summary)
        self.write(self.root / 'probe.json', self.probe)

    def write(self, path, value):
        data = json.dumps(value).encode()
        path.write_bytes(data)
        return dict(path=str(path), sha256=hashlib.sha256(data).hexdigest(), size=len(data))

    def compare(self):
        return compare(self.root / 'probe.json', self.root / '128', self.root / '139',
                       self.root / 'summary.json')

    def test_recorded_values_pass_but_r11_gaps_remain_explicit(self):
        result = self.compare()
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertEqual(result['host_status'], 'PASS')
        rows = result['cycles'][0]['comparisons']
        self.assertEqual(set(rows), set(FIELDS))
        self.assertEqual(rows['gold']['r11']['status'], 'PASS')
        self.assertEqual(rows['city_name_key']['r11']['status'], 'PASS')
        self.assertEqual(rows['city_name']['r11']['status'], 'NOT RECORDED')
        self.assertEqual(rows['science']['r11']['status'], 'NOT RECORDED')
        self.assertTrue(all('sha256' in artifact for artifact in result['artifacts']))

    def test_mismatch_and_missing_probe_are_failures(self):
        self.probe['cycles'][0]['values']['gold'] += 1
        del self.probe['cycles'][1]['values']['science']
        self.write(self.root / 'probe.json', self.probe)
        result = self.compare()
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['cycles'][0]['comparisons']['gold']['r11']['status'], 'FAIL')
        self.assertEqual(result['cycles'][1]['comparisons']['science']['host']['status'], 'FAIL')
        self.assertEqual(cell({'gold': True}, {'gold': 1}, 'gold')['status'], 'FAIL')

    def test_missing_supplemental_evidence_never_passes(self):
        (self.root / '128/cl2-values.json').unlink()
        result = self.compare()
        self.assertEqual(result['host_status'], 'PARTIAL')
        self.assertEqual(result['cycles'][0]['comparisons']['science']['host']['status'], 'NOT RECORDED')

    def test_tampered_snapshot_or_observation_rejected(self):
        for filename in ('snap_initial.json', 'obs_initial_p0.json'):
            path = self.root / '128' / filename
            original = path.read_bytes()
            path.write_bytes(original + b' ')
            with self.assertRaisesRegex(ValueError, 'SHA256 mismatch'):
                self.compare()
            path.write_bytes(original)

    def test_conflicting_supplemental_value_rejected(self):
        self.write(self.root / '128/cl2-values.json', dict(gold=999))
        with self.assertRaisesRegex(ValueError, 'conflicts'):
            self.compare()

    def test_both_turns_required(self):
        self.probe['cycles'].pop()
        self.write(self.root / 'probe.json', self.probe)
        with self.assertRaisesRegex(ValueError, 'T128 and T139'):
            self.compare()


if __name__ == '__main__':
    unittest.main()
