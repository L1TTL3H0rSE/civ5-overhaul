"""Small synthetic snapshots exercise counting semantics independently of game data."""
import copy
import unittest

from host.cl1_surface import analyze


def pair():
    def entry(i, family, name, count, external=0, unknown=0):
        return dict(id=i, family=family, name=name, count=count,
                    external_count=external, unknown_origin_count=unknown)
    entries = [entry(0, 'cpp', 'CvDllUnit::GetX()', 10, 7, 1),
               entry(1, 'cpp', 'CvDllPlot::GetY()', 20, 20),
               entry(2, 'cpp_helper', 'CvDllUnit::helper()', 100),
               entry(3, 'lua', 'Unit.GetX', 30), entry(4, 'export', 'DllGetGameContext', 5, 5)]
    first = dict(build_id='test', pid=123, reason='turn_end', game_turn=129,
                 turn_end_sequence=1, snapshot_sequence=1, elapsed_ms=1000, entries=entries)
    second = copy.deepcopy(first)
    second.update(game_turn=130, turn_end_sequence=2, snapshot_sequence=2, elapsed_ms=3000)
    increments = [(9, 4, 2), (8, 8, 0), (50, 0, 0), (10, 0, 0), (3, 3, 0)]
    for e, delta in zip(second['entries'], increments):
        for key, value in zip(('count', 'external_count', 'unknown_origin_count'), delta):
            e[key] += value
    baseline = dict(exercised_entries=[entries[1], entries[4], dict(family='lua', name='Unseen')])
    return [first, second], baseline


class SurfaceTests(unittest.TestCase):
    def analyze(self, reports=None):
        source, baseline = pair()
        return analyze(reports or source, baseline, {'CvDllUnit': dict(interface='ICvUnit2')})

    def test_pair_uses_external_set_difference_and_manual_window(self):
        result = self.analyze()
        unit = result['entries'][0]
        self.assertEqual(unit['session'], [19, 11, 3])
        self.assertEqual(unit['initial'], [10, 7, 1])
        self.assertEqual(unit['turn_deltas'], [[9, 4, 2]])
        self.assertTrue(unit['client_only'])
        self.assertFalse(result['entries'][1]['client_only'])
        self.assertIsNone(result['entries'][2]['client_only'])
        self.assertEqual(result['client_only']['cpp']['entries'], 1)
        self.assertEqual(result['client_only']['cpp']['calls_per_turn'], 4)
        self.assertEqual(result['client_only']['cpp']['ten_turn_calls_per_second'], 2)
        self.assertEqual(result['client_only']['lua']['entries'], 1)  # not 1 minus baseline cardinality
        self.assertEqual(result['client_only']['lua']['calls_per_turn'], 10)
        self.assertEqual(result['totals']['cpp']['unknown_origin_count'], 3)
        self.assertEqual(result['intervals'][0]['kind'], 'load_and_automatic_AI_remainder')
        self.assertTrue(result['shutdown_status'].startswith('NOT RUN:'))

    def test_shutdown_is_separate_from_turn_rate_and_totals_reconcile(self):
        reports, _ = pair()
        shutdown = copy.deepcopy(reports[-1])
        shutdown.update(reason='shutdown', snapshot_sequence=3, elapsed_ms=9000)
        shutdown['entries'][0]['count'] += 100
        shutdown['entries'][0]['external_count'] += 100
        reports.append(shutdown)
        result = self.analyze(reports)
        self.assertEqual(result['client_only']['cpp']['calls'], 111)
        self.assertEqual(result['client_only']['cpp']['calls_per_turn'], 4)
        self.assertEqual(result['turn_window']['turns'], 1)
        for row in result['entries']:
            self.assertEqual(row['session'], [sum(v[i] for v in [row['initial'], *row['turn_deltas'], row['shutdown_delta']]) for i in range(3)])

    def test_rejects_changed_catalog_process_markers_and_counters(self):
        changes = [lambda r: r[-1].update(pid=456),
                   lambda r: r[-1].update(turn_end_sequence=3),
                   lambda r: r[-1].update(game_turn=131),
                   lambda r: r[-1].update(elapsed_ms=1000),
                   lambda r: r[-1]['entries'][0].update(name='changed'),
                   lambda r: r[-1]['entries'][0].update(external_count=100),
                   lambda r: r[-1]['entries'][0].update(unknown_origin_count=0),
                   lambda r: r[-1]['entries'].append(r[-1]['entries'][0])]
        for mutate in changes:
            reports, _ = pair()
            mutate(reports)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.analyze(reports)


if __name__ == '__main__':
    unittest.main()
