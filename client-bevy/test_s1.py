"""Runner boundary checks; these tests never launch Cargo, a scene or the game."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import s1_build
from s1_vectors import compare


class S1Tests(unittest.TestCase):
    def test_link_wrapper_preserves_gnu_crt_and_stable_lld_arguments(self):
        with tempfile.TemporaryDirectory(dir=s1_build.OUT) as directory:
            with patch.object(s1_build, 'OUT', Path(directory)):
                env = s1_build.env(Path(directory)/'target')
                self.assertEqual(env['CARGO_BUILD_JOBS'], '2')
                self.assertIn('-C linker-flavor=ld.lld -C link-self-contained=yes', env['RUSTFLAGS'])
                self.assertIn('link %*', Path(env['CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER']).read_text())

    def test_gate_rechecks_and_uses_distinct_build_and_scene_limits(self):
        with tempfile.TemporaryDirectory(dir=s1_build.OUT) as directory:
            with patch.object(s1_build, 'OUT', Path(directory)), patch.object(s1_build.subprocess, 'check_output', side_effect=['8191', '8192', '6143', '6144']), patch.object(s1_build.time, 'sleep') as sleep:
                s1_build.gate('synthetic build', 8192)
                s1_build.gate('synthetic scene', 6144)
                self.assertEqual(sleep.call_args_list, [((60,),), ((60,),)])
                rows = [json.loads(line) for p in Path(directory).glob('*.jsonl') for line in p.read_text().splitlines()]
                self.assertEqual([r['wait_seconds'] for r in rows], [60, 0, 60, 0])

    def test_channel_matrix_and_skin_tolerances_are_distinct(self):
        expected = dict(pelvis_translation=[1.0], world_matrices=[[[1.0]]], vertex0=[1.0],
                        channel_absolute_tolerance=2e-5, matrix_absolute_tolerance=2e-4,
                        skinned_position_absolute_tolerance=.002)
        self.assertFalse(compare(dict(pelvis_translation=[1.00001], world_matrices=[[[1.0001]]], vertex0=[1.001]), expected)[0])
        self.assertTrue(compare(dict(pelvis_translation=[1.0001], world_matrices=[[[1.0001]]], vertex0=[1.001]), expected)[0])
        self.assertTrue(compare(dict(pelvis_translation=[1.00001], world_matrices=[[[1.001]]], vertex0=[1.001]), expected)[0])
        self.assertTrue(compare(dict(pelvis_translation=[1.00001], world_matrices=[[[1.0001]]], vertex0=[float('nan')]), expected)[0])

    def test_exact_observables_never_inherit_float_tolerance(self):
        for actual in (dict(count=4.0, hash='aa'), dict(count=5, hash='aa'), dict(count=4, hash='ab')):
            self.assertTrue(compare(actual, dict(count=4, hash='aa', absolute_tolerance=100))[0])


if __name__=='__main__':
    unittest.main()
