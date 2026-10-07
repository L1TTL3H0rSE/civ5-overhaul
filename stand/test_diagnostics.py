"""Pure snapshot checks: python -m unittest stand.test_diagnostics -v (no host/game runs)."""
import copy
import unittest

from stand import snapdiff


def snapshot():
    return {
        'version': 2,
        'turn': 0,
        'diagnostics': {
            'rng': {'sync': {'seed': '23745766', 'call_count': 0, 'reset_count': 1}, 'map': None},
            'ai': {'players': [{'id': 26, 'observer': False, 'grand_strategy': [0, 0], 'units': [{'id': 4, 'mission': []}]}]},
            'options': {'game': {'GAMEOPTION_NEW_RANDOM_SEED': 0}},
            'debug_mode': False,
            'map': {'grid_size': [2, 1], 'team_ids': [26],
                    'plots': [[0, False, False, True, [True]], [1, True, False, False, [False]]]},
            'teams': [{'id': 26, 'at_war': [False, True]}],
            'coverage': {'observed': ['diagnostics.rng.sync'], 'missing': {'diagnostics.rng.map': 'no getter'}},
        },
        'volatile': {'state_hash_game': 'one', 'state_hash_teams': 'one', 'state_hash_players': 'one'},
        'state_hash': {'map': 'map-one'},
    }


class Diagnostics(unittest.TestCase):
    def test_rng_state_and_each_counter_are_compared(self):
        for field, value in [('seed', '18446744073709551615'), ('call_count', 1), ('reset_count', 2)]:
            a, b = snapshot(), snapshot()
            b['diagnostics']['rng']['sync'][field] = value
            self.assertEqual(snapdiff.first_diff(a, b)[0], f'diagnostics.rng.sync.{field}')
            self.assertTrue(snapdiff.compare_required(a, b, ['diagnostics.rng.sync']))

    def test_ai_team_and_option_changes_are_meaningful(self):
        changes = [
            ('ai', lambda d: d['players'][0]['grand_strategy'].__setitem__(0, 2)),
            ('teams', lambda d: d[0]['at_war'].__setitem__(0, True)),
            ('options', lambda d: d['game'].__setitem__('GAMEOPTION_NEW_RANDOM_SEED', 1)),
        ]
        for key, mutate in changes:
            a, b = snapshot(), snapshot()
            mutate(b['diagnostics'][key])
            self.assertTrue(snapdiff.first_diff(a, b)[0].startswith(f'diagnostics.{key}'))

    def test_only_exact_confirmed_noise_hashes_are_ignored(self):
        a, b = snapshot(), snapshot()
        for key in b['volatile']:
            b['volatile'][key] = 'different-pointer-or-uninitialized-bytes'
        self.assertIsNone(snapdiff.first_diff(a, b))
        b['volatile']['rng_seed'] = 'changed'
        self.assertEqual(snapdiff.first_diff(a, b)[0], 'volatile.rng_seed')
        b = copy.deepcopy(a)
        b['state_hash']['map'] = 'unexplained-map-change'
        self.assertEqual(snapdiff.first_diff(a, b)[0], 'state_hash.map')

    def test_cached_water_flags_and_team_revelation_are_compared(self):
        for column in (1, 2, 3, 4):
            with self.subTest(column=column):
                a, b = snapshot(), snapshot()
                row = b['diagnostics']['map']['plots'][0]
                if column == 4:
                    row[column][0] = not row[column][0]
                else:
                    row[column] = not row[column]
                path = f'diagnostics.map.plots[0][{column}]' + ('[0]' if column == 4 else '')
                self.assertEqual(snapdiff.first_diff(a, b)[0], path)
                self.assertTrue(snapdiff.compare_required(a, b, ['diagnostics.map']))

    def test_false_map_flags_are_observed_but_unavailable_map_never_passes(self):
        a = snapshot()
        self.assertEqual(snapdiff.compare_required(a, a, ['diagnostics.map']), [])
        a['diagnostics']['map']['plots'] = None
        a['diagnostics']['coverage']['missing']['diagnostics.map.plots'] = 'Lua getter unavailable'
        self.assertTrue(snapdiff.compare_required(a, a, ['diagnostics.map']))

    def test_map_identity_debug_and_observer_changes_are_compared(self):
        changes = [
            lambda d: d['map']['grid_size'].__setitem__(0, 3),
            lambda d: d['map']['team_ids'].__setitem__(0, 1),
            lambda d: d.__setitem__('debug_mode', True),
            lambda d: d['ai']['players'][0].__setitem__('observer', True),
        ]
        for mutate in changes:
            a, b = snapshot(), snapshot()
            mutate(b['diagnostics'])
            self.assertIsNotNone(snapdiff.first_diff(a, b))

    def test_missing_or_null_required_value_never_passes(self):
        a = snapshot()
        self.assertTrue(snapdiff.compare_required(a, a, ['diagnostics.rng.map']))
        self.assertTrue(snapdiff.compare_required(a, a, ['not_present']))
        self.assertTrue(snapdiff.compare_required(a, a, []))
        a['diagnostics']['rng']['sync']['call_count'] = None
        self.assertTrue(snapdiff.compare_required(a, a, ['diagnostics.rng.sync']))

    def test_missing_coverage_invalidates_parent_even_if_values_match(self):
        a = snapshot()
        a['diagnostics']['coverage']['missing']['diagnostics.ai.players[id=26].grand_strategy'] = 'getter absent'
        self.assertTrue(snapdiff.compare_required(a, a, ['diagnostics.ai.players']))
        self.assertEqual(snapdiff.compare_required(a, a, ['diagnostics.options']), [])

    def test_selectors_are_exact_and_noise_cannot_be_required(self):
        a = snapshot()
        path = 'diagnostics.ai.players[id=26].units[id=4].mission'
        self.assertEqual(snapdiff.get_path(a, path), [])
        self.assertEqual(snapdiff.compare_required(a, a, [path]), [])
        self.assertIs(snapdiff.get_path(a, 'diagnostics.ai.players[id=99]'), snapdiff.MISSING)
        for bad in ('diagnostics..rng', 'diagnostics.ai.players[-1]', 'diagnostics.ai.players[id=x]'):
            with self.assertRaises(ValueError):
                snapdiff.get_path(a, bad)
        self.assertTrue(snapdiff.compare_required(a, a, ['volatile.state_hash_game']))

    def test_coverage_indices_and_ids_cannot_bypass_each_other(self):
        for required, gap in [('[0]', '[id=26]'), ('[id=26]', '[0]')]:
            a, b = snapshot(), snapshot()
            path = f'diagnostics.ai.players{required}.grand_strategy'
            b['diagnostics']['coverage']['missing'][f'diagnostics.ai.players{gap}.grand_strategy'] = 'getter absent'
            problems = snapdiff.compare_required(a, b, [path])
            self.assertTrue(any('reference coverage missing' in problem for problem in problems), problems)
            self.assertEqual(snapdiff.compare_required(a, b, ['diagnostics.options']), [])

    def test_coverage_selectors_resolve_separately_in_each_snapshot(self):
        a, b = snapshot(), snapshot()
        extra = copy.deepcopy(b['diagnostics']['ai']['players'][0])
        extra['id'] = 27
        b['diagnostics']['ai']['players'].insert(0, extra)
        path = 'diagnostics.ai.players[id=26].grand_strategy'
        b['diagnostics']['coverage']['missing']['diagnostics.ai.players[1].grand_strategy'] = 'getter absent'
        self.assertTrue(snapdiff.compare_required(a, b, [path]))
        del b['diagnostics']['coverage']['missing']['diagnostics.ai.players[1].grand_strategy']
        b['diagnostics']['coverage']['missing']['diagnostics.ai.players[0].grand_strategy'] = 'another player'
        self.assertEqual(snapdiff.compare_required(a, b, [path]), [])

    def test_malformed_coverage_paths_are_rejected_explicitly(self):
        for gap in ('diagnostics..rng', 'diagnostics.ai.players[id=26', 'diagnostics.ai.players[-1]', 3):
            a, b = snapshot(), snapshot()
            b['diagnostics']['coverage']['missing'][gap] = 'getter absent'
            problems = snapdiff.compare_required(a, b, ['diagnostics.options'])
            self.assertTrue(any('reference invalid coverage path' in problem for problem in problems), problems)


if __name__ == '__main__':
    unittest.main()
