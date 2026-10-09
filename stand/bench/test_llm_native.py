"""Opt-in x64 integration: CIV5_B2_NATIVE_TESTS=1; loopback Claude fake only.

Uses run_episode for every engine start, never a second engine runner. Persisted
qualification summary: host/work/b2-native-tests.json. Real models are NOT RUN.
"""
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid

from stand.bench import agent, llm_agent as llm, run_episode as runner
from stand.bench.test_llm import fake_server, message, response, USAGE


@unittest.skipUnless(os.environ.get('CIV5_B2_NATIVE_TESTS') == '1', 'NOT RUN: opt-in rebuilt x64 profile required')
class NativeEpisode(unittest.TestCase):
    def test_three_turns_with_faults_budget_and_exact_replay(self):
        host = runner.ROOT / 'host/out/x64-final-trace/civ5host64.exe'
        self.assertTrue(runner.is_x64(host))
        prefix = 'b2-' + uuid.uuid4().hex[:8]
        key = 'canary-' + uuid.uuid4().hex
        overrides = ['--host', str(host), '--dll', str(host.parent / 'CvGameCore_Expansion2.dll'), '--game', str(host.parent)]
        summary = dict(status='FAIL', scope='real x64 engine + local fake HTTP only', real_models='NOT RUN', episodes={})

        def run(suffix, options=None):
            name = prefix + '-' + suffix
            out = runner.HERE / name
            log = runner.ROOT / 'host/work' / (name + '.log')
            with log.open('w', encoding='utf-8') as stream, redirect_stdout(stream):
                code = runner.run_episode(name, 3, 12, overrides, options)
            result = json.loads((out / 'result.json').read_bytes())
            summary['episodes'][suffix] = dict(directory=out.relative_to(runner.ROOT).as_posix(), result=result)
            for path in out.rglob('*'):
                if path.is_file():
                    # Stream large private DB/run artifacts without materializing them in memory.
                    with path.open('rb') as data:
                        tail = b''
                        for chunk in iter(lambda: data.read(1024 * 1024), b''):
                            self.assertNotIn(key.encode(), tail + chunk, str(path.relative_to(out)))
                            tail = chunk[-len(key):]
            return code, out, result

        try:
            # Generate the canned legal decisions through B1 on this same rebuilt engine.
            with patch.dict(os.environ, {'CIV5_R1_JOURNAL_SUMMARY': '1'}):
                code, baseline, result = run('b1')
            self.assertEqual((code, result['turns_completed']), (0, 3), result)
            rows = [json.loads(line) for line in (baseline / 'steps.jsonl').read_bytes().splitlines()]
            first = json.loads((baseline / rows[0]['observation']['path']).read_bytes())
            unit = first['own']['units'][0]
            # A nonadjacent observed destination is schema-valid but refused by host preflight.
            target = next(p for p in first['plots'] if p['visible']
                          and (p['x'], p['y']) != (unit['x'], unit['y']) and not agent.adjacent(unit, p))
            canned = [(429, dict(error=dict(type='rate_limit_error'))), (200, message('{')),
                (200, message(response('move', unit['id'], x=target['x'], y=target['y']))),
                (200, message(response('research', tech='TECH_NOT_A_CHOICE')))]
            canned += [(200, message(json.dumps(dict(command=row['agent_response']['command'], why='recorded B1 command')))) for row in rows]
            with patch.dict(os.environ, {'CLAUDE_API_KEY': key}), fake_server(canned, key) as (base, requests, pending):
                options = dict(model='claude-haiku-5-5', effort='medium', max_usd='2', base=base)
                code, recorded, result = run('fake', options)
                self.assertEqual((code, result['turns_completed'], result['invalid'], result['refusals']), (0, 3, 2, 1), result)
                self.assertEqual(pending, [])
            with patch.object(llm, 'call_http', side_effect=AssertionError('network in replay')), \
                    patch.object(llm, 'read_key', side_effect=AssertionError('credential in replay')):
                code, replay, result = run('replay', dict(options, replay=recorded))
            self.assertEqual(code, 0, result)
            self.assertEqual((recorded / 'steps.jsonl').read_bytes(), (replay / 'steps.jsonl').read_bytes())
            with patch.dict(os.environ, {'CLAUDE_API_KEY': key}), fake_server([], key) as (base, requests, pending):
                code, budget, result = run('budget', dict(options, base=base, max_usd='0'))
            self.assertEqual((code, result['end_reason'], result['agent_commands_dispatched']), (2, 'budget', 0), result)
            self.assertEqual([p for p, _ in requests], ['/v1/messages/count_tokens'])
            result = summary['episodes']['fake']['result']
            usage30 = {k: v * 10 for k, v in result['usage_tokens'].items()}
            summary.update(status='PASS', byte_equal_replay=True, canary_scan='PASS: all episode files',
                fake_usage_per_message=USAGE, estimated_30_turn_tokens=usage30,
                estimated_30_turn_usd={model: llm.usd(llm.cost(usage30, rates)) for model, rates in llm.prices()['models'].items()},
                estimate_scope='synthetic usage of the 3-turn fake run times 10, not measured real-model tokenization or quality')
        finally:
            runner.write_json(runner.ROOT / 'host/work/b2-native-tests.json', summary)


if __name__ == '__main__':
    unittest.main()
