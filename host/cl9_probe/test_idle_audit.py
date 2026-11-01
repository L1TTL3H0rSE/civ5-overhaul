"""Pure acceptance-driver checks; never load native libraries."""
import copy
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('idle_audit', Path(__file__).with_name('idle_audit.py'))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


class DriverTests(unittest.TestCase):
    def test_noop_scenarios_do_not_read_core(self):
        def unexpected_read(*args):
            self.fail('no-op scenario queried core: ' + str(args))
        core = types.SimpleNamespace(json=unexpected_read)
        for scenario in ('default', 'deferred'):
            with self.subTest(scenario=scenario):
                report = {}
                a.exercise(None, core, None, scenario, report, None)
                self.assertEqual(report, {})

    def test_invalid_target_keeps_actual_envelope_and_changes_only_coordinate(self):
        legal = dict(next_sequence=7, commands=[dict(type='production', x=14,
                     request='1 7 129 human_active 0 1174 production 14 9 BUILDING_LIBRARY')])
        self.assertEqual(a.invalid_target(legal), '1 7 129 human_active 0 1174 production 15 9 BUILDING_LIBRARY')
        legal['next_sequence'] = 8
        with self.assertRaisesRegex(RuntimeError, 'ID mismatch'):
            a.invalid_target(legal)
        with self.assertRaisesRegex(RuntimeError, 'offered command'):
            a.invalid_target(dict(commands=[]))

    def test_setter_refusals_are_checked_and_default_remains_unconfigured(self):
        calls = []
        owner = a.threading.get_ident()
        def setter(handle, value):
            calls.append((a.threading.get_ident(), value))
            return int(a.threading.get_ident() == owner and value in (0, 1))
        core = types.SimpleNamespace(handle=1, dll=types.SimpleNamespace(civ5core_set_ui_idle_audit_deferred=setter),
                                     error=lambda: 'refused')
        report = {}
        a.policy(None, core, False, report)
        self.assertFalse(any(thread == owner and value in (0, 1) for thread, value in calls))
        a.policy(None, core, True, report)
        self.assertEqual([r['result'] for r in report['setter']], [1, 1, 0, 0, 0])
        core.dll.civ5core_set_ui_idle_audit_deferred = lambda *_: 1
        with self.assertRaisesRegex(RuntimeError, 'setter outcome'):
            a.policy(None, core, False, {})

    def test_policy_perf_counts_and_regressions(self):
        b = types.SimpleNamespace(perf_validate=lambda value: None)
        before = dict(phases={name: dict(calls=2, inclusive_seconds=1.0, self_seconds=1.0)
                             for name in ('snapshot', 'native_update')}, journal_groups={})
        after = copy.deepcopy(before)
        self.assertEqual(a.update_delta(b, before, after, 10, True)['phases']['snapshot']['calls'], 0)
        with self.assertRaisesRegex(RuntimeError, 'audit count'):
            a.update_delta(b, before, after, 10, False)
        after['phases']['snapshot']['calls'] += 1
        a.update_delta(b, before, after, 10, False)
        with self.assertRaisesRegex(RuntimeError, 'audit count'):
            a.update_delta(b, before, after, 10, True)
        after['phases']['native_update']['calls'] += 1
        with self.assertRaisesRegex(RuntimeError, 'turn Update'):
            a.update_delta(b, before, after, 10, False)
        after['phases']['native_update']['calls'] = 1
        with self.assertRaisesRegex(RuntimeError, 'regression'):
            a.update_delta(b, before, after, 10, False)

    def test_artifact_proof_requires_every_file_and_observation_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            b = types.SimpleNamespace(read=lambda p: json.loads(p.read_text()),
                                      identity=lambda p: dict(path=str(p), bytes=len(p.read_bytes())))
            for name in ('pre_command_4', 'step_4'):
                (directory / ('snap_' + name + '.json')).write_text('{"map":{"x":1}}')
                (directory / ('obs_' + name + '_p0.json')).write_text('{"turn":129}')
            with self.assertRaises(FileNotFoundError):
                a.artifacts(b, directory, 'pre_command_4')
            diff = types.SimpleNamespace(first_diff=lambda x, y: None if x == y else 'map')
            a.unchanged(b, diff, directory, 'pre_command_4', 'step_4')
            (directory / 'obs_step_4_p0.json').write_text('{ "turn":129}')
            with self.assertRaisesRegex(RuntimeError, 'observation bytes'):
                a.unchanged(b, diff, directory, 'pre_command_4', 'step_4')
            (directory / 'snap_step_4.json').write_text('{"map":{"x":2}}')
            with self.assertRaisesRegex(RuntimeError, 'full snapshot'):
                a.unchanged(b, diff, directory, 'pre_command_4', 'step_4')

    def test_fault_does_not_accept_success_wrong_failure_stage_or_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / 'snap_pre_command_4.json'
            current = {'error': 'cannot read core audit artifact', 'reply': None, 'journal': False}
            def submit(*args):
                path.write_text('{}')
                if current['journal']:
                    (directory / 'core_requests.jsonl').write_text('executed')
                return current['reply']
            def observe(*args):
                current['error'] = 'operation requires a healthy loaded core; close after an error'
                return None
            core = types.SimpleNamespace(handle=1, error=lambda: current['error'],
                dll=types.SimpleNamespace(civ5core_submit=submit, civ5core_observe=observe))
            b = types.SimpleNamespace(read=lambda p: json.loads(p.read_text()), identity=lambda p: dict(bytes=p.stat().st_size))
            @contextmanager
            def fake_fault(path, kind):
                yield
            with patch.object(a, 'fault', fake_fault):
                a.refusal(b, core, directory, {}, 'request', 'pre_command_4', 'read')
                for reply, error, journal in ((b'{}', 'cannot read core audit artifact', False),
                                              (None, 'fresh command observation/audit failed', False),
                                              (None, 'cannot read core audit artifact', True)):
                    path.unlink()
                    current.update(reply=reply, error=error, journal=journal)
                    with self.assertRaises(RuntimeError):
                        a.refusal(b, core, directory, {}, 'request', 'pre_command_4', 'read')

    def test_fault_rejects_execution_without_a_request_reply(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            requests = directory / 'core_requests.jsonl'
            commands = directory / 'commands.jsonl'
            requests.write_bytes(b'previous request\n')
            commands.write_bytes(b'previous execution\n')
            def submit(*args):
                with commands.open('ab') as stream:
                    stream.write(b'Library executed without post-audit/reply\n')
                return None
            core = types.SimpleNamespace(handle=1, error=lambda: 'null command request',
                                         dll=types.SimpleNamespace(civ5core_submit=submit))
            with self.assertRaisesRegex(RuntimeError, 'changed execution journal'):
                a.refusal(None, core, directory, {}, None, 'pre_command_4')
            self.assertEqual(requests.read_bytes(), b'previous request\n')

    def test_real_directory_collision_is_retained(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'checkpoint'
            with a.fault(path, 'write'):
                self.assertTrue(path.is_dir())
            self.assertTrue(path.is_dir())
            with self.assertRaisesRegex(RuntimeError, 'must be new'):
                with a.fault(path, 'write'):
                    pass

    def test_lua_callback_stack_cleared_on_failure_and_success(self):
        calls = []
        lua = types.SimpleNamespace(luaL_loadstring=lambda *_: 0, lua_pcall=lambda *_: 0,
                                    lua_settop=lambda *args: calls.append(args))
        core = types.SimpleNamespace(lua=lua, state=10, handle=1, error=lambda: 'refused',
                 dll=types.SimpleNamespace(civ5core_lua_choice_response=lambda *_: None))
        self.assertEqual(a.lua_answer(core, 'error("test")'), (None, 'refused'))
        self.assertEqual(calls, [(10, 0)])
        lua.luaL_loadstring = lambda *_: 1
        with self.assertRaisesRegex(RuntimeError, 'compilation'):
            a.lua_answer(core, 'bad source')
        self.assertEqual(calls, [(10, 0), (10, 0)])

    def test_unpinned_worker_never_imported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'probe.py'
            path.write_text('raise RuntimeError("executed wrong worker")')
            with self.assertRaisesRegex(RuntimeError, 'unqualified baseline worker'):
                a.load_worker(dict(path=str(path), sha256=a.WORKER_SHA))


if __name__ == '__main__':
    unittest.main()
