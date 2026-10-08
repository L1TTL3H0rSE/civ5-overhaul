"""Pure checks for V1 source inventory, bounded build and process gate (no engine)."""
from contextlib import nullcontext
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from host import vp_state_audit as audit
from host import vp_state_build as build
from host import vp_state_regression as regression


class Audit(unittest.TestCase):
    def test_parser_self_check(self):
        audit.self_check()

    def test_serialized_missing_member_and_reset_negative_control(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            core = source / 'CvGameCoreDLL_Expansion2'
            core.mkdir()
            path = core / 'Test.cpp'
            before = '''void Test::reset() { m_ok = 0; /* m_bad = 0; */ }
            void Test::Serialize(T& obj, V& visitor) { visitor(obj.m_ok); visitor(obj.m_bad); }
            void Test::Write(Stream& s) { s << m_streamOnly; }'''
            path.write_text(before)
            found = audit.audit(source)
            self.assertEqual({r['member'] for r in found['candidates']}, {'m_bad', 'm_streamOnly'})
            path.write_text(before.replace('m_ok = 0;', 'm_ok = 0; m_bad = 0; m_streamOnly = 0;'))
            self.assertEqual(audit.audit(source)['candidates'], [])

    def test_build_cap_preserves_reference_flags_and_rejects_drift(self):
        recipe = """def build():
    build_tasks = TaskMan()
    for cpp in CPP:
        if True:
            build_tasks.spawn(command, log=cpp_log)
    build_results = build_tasks.wait()
args += ['/OPT:REF', '/OPT:ICF']
flags = ['-m32', '/DMOD_GLOBAL_MAX_MAJOR_CIVS=43', '-flto']
"""
        fixed = build.bounded_recipe(recipe)
        self.assertIn('pending.qsize() >= 4', fixed)
        self.assertIn('/opt:lldltojobs=4', fixed)
        self.assertIn("flags = ['-m32', '/DMOD_GLOBAL_MAX_MAJOR_CIVS=43', '-flto']", fixed)
        with self.assertRaises(ValueError):
            build.bounded_recipe('changed recipe')

    def test_reserved_array_tail_is_not_mistaken_for_full_initialization(self):
        header = 'Firaxis::Array<bool, REALLY_MAX_TEAMS> m_peace;'
        method = dict(name='reset', file='Test.cpp', line=1,
                      body='void reset() { for(int i = 0; i < MAX_TEAMS; i++) { m_peace[i] = false; } }')
        self.assertEqual(audit.array_tail_sites(header, [method])[0]['member'], 'm_peace')
        method['body'] = method['body'].replace('< MAX_TEAMS;', '< REALLY_MAX_TEAMS;')
        self.assertEqual(audit.array_tail_sites(header, [method]), [])

    def guard(self, inventories):
        calls = []
        def original(self, args, *pos, **kw):
            calls.append(args)
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(regression.subprocess.Popen, '__init__', original), \
                mock.patch.object(regression, 'WORK', Path(directory)), \
                mock.patch.object(regression, 'x86_slot', return_value=nullcontext()), \
                mock.patch.object(regression.subprocess, 'run', side_effect=[mock.Mock(stdout=s) for s in inventories]), \
                mock.patch.object(regression.time, 'sleep') as sleep:
            regression.install_guard()
            regression.subprocess.Popen.__init__(object(), ['civ5host.exe'])
            return calls, sleep.call_count

    def test_gate_waits_for_tablet_game_then_launches_with_x64_host(self):
        calls, sleeps = self.guard(['"CivilizationV_Tablet.exe","1"\n', '"civ5host64.exe","2"\n'])
        self.assertEqual((calls, sleeps), ([['civ5host.exe']], 1))

    def test_gate_waits_for_runtime(self):
        self.assertEqual(self.guard(['"civ5-runtime.exe","1"\n', '"python.exe","2"\n'])[1], 1)

    def test_gate_fails_closed_on_invalid_tasklist(self):
        with self.assertRaises(RuntimeError):
            self.guard(['invalid inventory'])


if __name__ == '__main__':
    unittest.main()
