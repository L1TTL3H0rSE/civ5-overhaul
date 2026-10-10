"""Frozen probe qualification: fake HTTP only; optional one-load x64 check."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid

from stand.bench import llm_agent as llm, probe
from stand.bench.test_llm import fake_server, message, obs_v2, response


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='civ5-b3-probe-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.key = 'canary-' + uuid.uuid4().hex
        self.env = patch.dict(os.environ, {'CLAUDE_API_KEY': self.key})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.source = self.root / 'episode'
        self.source.mkdir()
        data = llm.encoded(obs_v2())
        (self.source / 'obs.json').write_bytes(data)
        (self.source / 'steps.jsonl').write_bytes(llm.encoded(dict(step=2,
            observation=dict(path='obs.json', sha256=llm.digest(data)))) + b'\n')

    def run_probe(self, canned, extra=()):
        with fake_server(canned, self.key) as (base, requests, pending), \
                patch.object(probe, 'PROBES', self.root / 'probes'), \
                patch.object(probe.subprocess, 'Popen', wraps=probe.subprocess.Popen) as processes, \
                redirect_stdout(io.StringIO()):
            code = probe.main(['frozen', '--state', str(self.source), '--step', '2',
                '--models', 'claude-haiku-5-5', 'claude-sonnet-5-5', '--effort', 'medium',
                '--max-usd', '2', '--api-base', base, *extra])
        result = json.loads((self.root / 'probes/frozen/result.json').read_bytes())
        for call in processes.call_args_list:
            self.assertIn('--http', call.args[0])  # only the isolated HTTP worker, no engine
        for path in (self.root / 'probes').rglob('*'):
            if path.is_file():
                self.assertNotIn(self.key.encode(), path.read_bytes())
        return code, result, requests, pending

    def test_independent_samples_identical_bytes_and_local_table(self):
        canned = [(200, message(response()))] * 2 + [(200, message(response('research', tech='BAD')))]
        canned += [(200, message(json.dumps(dict(json.loads(response('skip', 1001)), plan='Do not leak to the next sample'))))] * 3
        code, result, requests, pending = self.run_probe(canned)
        self.assertEqual((code, pending, result['engine_commands_dispatched']), (0, [], 0))
        self.assertEqual(result['observation_sha256'], llm.digest((self.source / 'obs.json').read_bytes()))
        bodies = [json.loads(raw) for path, raw in requests if path == '/v1/messages']
        self.assertEqual(len(bodies), 6)
        self.assertTrue(all(len(b['messages']) == 1 for b in bodies))
        self.assertEqual(len({llm.encoded(b['messages']) for b in bodies}), 1)
        self.assertEqual(len({llm.encoded(b['system']) for b in bodies}), 1)
        table = result['models']['claude-haiku-5-5']
        self.assertEqual((table['samples'], table['distinct_commands']), (3, 2))
        self.assertEqual((table['legality_rate'], table['agreement']), (2 / 3, 2 / 3))
        self.assertEqual(result['models']['claude-sonnet-5-5']['legality_rate'], 1)
        self.assertEqual(len({s['rendered_sha256'] for s in result['samples']}), 1)
        self.assertEqual(result['samples'][0]['why'], 'canned local test')
        self.assertEqual(result['samples'][2]['why'], 'canned local test')
        self.assertGreater(float(result['total_usd']), 0)

    def test_budget_is_global_and_does_not_generate_when_empty(self):
        code, result, requests, _ = self.run_probe([], ['--max-usd', '0'])
        self.assertEqual((code, result['end_reason']), (2, 'budget'))
        self.assertEqual([p for p, _ in requests], ['/v1/messages/count_tokens'])
        self.assertEqual(float(result['total_usd']), 0)
        self.assertEqual(result['models']['claude-haiku-5-5']['responses'], 0)
        self.assertIsNone(result['models']['claude-haiku-5-5']['legality_rate'])

    def test_shared_budget_after_first_model_and_partial_api_accounting(self):
        code, result, requests, _ = self.run_probe([(200, message(response()))], ['--samples', '1', '--max-usd', '.002'])
        self.assertEqual((code, result['end_reason']), (2, 'budget'))
        self.assertEqual(sum(p == '/v1/messages' for p, _ in requests), 1)
        self.assertEqual(result['total_usd'], llm.usd(llm.cost(result['samples'][0]['usage'], llm.prices()['models']['claude-haiku-5-5'])))
        self.assertIsNone(result['models']['claude-sonnet-5-5']['legality_rate'])

    def test_interrupted_probe_retains_already_paid_usage(self):
        original = llm.Session.choose
        calls = 0
        def interrupted(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise KeyboardInterrupt()
            return original(*args, **kwargs)
        with patch.object(llm.Session, 'choose', side_effect=interrupted, autospec=True):
            code, result, _, _ = self.run_probe([(200, message(response()))])
        self.assertEqual((code, result['status']), (2, 'PARTIAL'))
        self.assertGreater(float(result['total_usd']), 0)
        self.assertEqual(result['models']['claude-haiku-5-5']['responses'], 1)

    def test_modified_state_fails_before_http(self):
        (self.source / 'obs.json').write_bytes(b'{}')
        code, result, requests, _ = self.run_probe([])
        self.assertEqual((code, result['status'], requests), (2, 'PARTIAL', []))

    def test_x86_and_original_saves_rejected_without_start(self):
        from types import SimpleNamespace
        path = self.root / 'save.c5rt'
        args = SimpleNamespace(state=path, step=None, host='never-start.exe')
        path.write_bytes(b'CIV5')
        with patch.object(probe.subprocess, 'run') as run, self.assertRaisesRegex(ValueError, 'v1'):
            probe.frozen_observation(args, self.root)
        run.assert_not_called()
        path.write_bytes(b'C5RTSAVE\x01\0\0\0')
        with patch.object(probe.bench, 'is_x64', return_value=False), \
                patch.object(probe.subprocess, 'run') as run, self.assertRaisesRegex(ValueError, 'x64'):
            probe.frozen_observation(args, self.root)
        run.assert_not_called()

    def test_v2_keeps_architecture_and_version_guards(self):
        from types import SimpleNamespace
        path = self.root / 'v2.c5rt'
        args = SimpleNamespace(state=path, step=None, host='never-start.exe')
        for version, message in ((2, 'x64'), (3, 'v1 or v2')):
            path.write_bytes(b'C5RTSAVE' + version.to_bytes(4, 'little'))
            with self.subTest(version=version), \
                    patch.object(probe.bench, 'is_x64', return_value=False), \
                    patch.object(probe.subprocess, 'run') as run, self.assertRaisesRegex(ValueError, message):
                probe.frozen_observation(args, self.root)
            run.assert_not_called()


@unittest.skipUnless(os.environ.get('CIV5_B3_NATIVE_STATE') == '1', 'NOT RUN: opt-in x64 v1 load')
class NativeFrozenState(unittest.TestCase):
    def test_one_x64_load_close_and_fake_samples(self):
        name = 'b3-native-' + uuid.uuid4().hex[:8]
        source = probe.ROOT / 'host/work/b3/frozen.c5rt'
        before = llm.digest(source.read_bytes())
        key = 'canary-' + uuid.uuid4().hex
        def reply(_):
            obs = json.loads((probe.PROBES / name / 'observation.json').read_bytes())
            return message(response('skip', obs['own']['units'][0]['id']))
        with fake_server([(200, reply)] * 3, key) as (base, requests, pending), \
                patch.dict(os.environ, {'CLAUDE_API_KEY': key}), redirect_stdout(io.StringIO()):
            code = probe.main([name, '--state', str(source), '--models', 'claude-haiku-5-5',
                               '--effort', 'medium', '--samples', '3', '--max-usd', '1', '--api-base', base])
        out = probe.PROBES / name
        result = json.loads((out / 'result.json').read_bytes())
        self.assertEqual(code, 0, result)
        self.assertEqual((len(requests), pending), (6, []))
        self.assertEqual(before, llm.digest(source.read_bytes()))
        loaded = json.loads((out / 'state-load/result.json').read_bytes())
        self.assertEqual((loaded['commands'], loaded['session']['host_exit_code'], loaded['observation_audit']), (0, 0, 'PASS'))
        self.assertEqual((out / 'state-load/steps.jsonl').read_bytes(), b'')
        probe.bench.write_json(probe.ROOT / 'host/work/b3/native-state.json', dict(status='PASS',
            real_models='NOT RUN', actual_provider_spend_usd=0, probe=str(out), source_sha256=before, result=result))


if __name__ == '__main__':
    unittest.main()
