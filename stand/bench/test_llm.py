"""B2 stdlib qualification: loopback HTTP, isolated worker, no real credentials/API."""
from contextlib import contextmanager, redirect_stdout
import copy
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import uuid

from stand.bench import agent, llm_agent as llm, run_episode as runner
from stand.bench.compare import table
from stand.bench.test_bench import observation, with_city
from stand.play.view import Names, render, select_default

USAGE = dict(input_tokens=1000, cache_creation_input_tokens=200, cache_read_input_tokens=300, output_tokens=80)


def obs_v2():
    obs = with_city(observation())
    obs['own']['units'] = observation()['own']['units']
    obs.update(version=2, choices=dict(research=['TECH_POTTERY'], policy_branches=['POLICY_BRANCH_TRADITION'], policies=[],
        production=[dict(city=8192, buildings=['BUILDING_MONUMENT'], units=['UNIT_WORKER'], projects=[], processes=[])]),
        mandatory=dict(research=False, production=[], policy=False, blocking_type=-1),
        terminal=dict(state='alive', reason=dict(alive=True, observer=False, game_state=0, winner_team=-1, victory=None)))
    obs['contacts'] = [dict(player=63, team=63, at_war=True)]
    obs['visible_units'] = [dict(id=123, owner=63, type='UNIT_WARRIOR', x=3, y=3, damage=0, max_hp=100)]
    return obs


def response(kind='end_turn', unit=-1, **params):
    return json.dumps(dict(command=dict(type=kind, unit=unit, params=params), why='canned local test'))


def message(text, usage=None):
    return dict(id='msg_local_fake', type='message', role='assistant', model='claude-haiku-5-5',
        content=[dict(type='text', text=text)], stop_reason='end_turn', usage=usage or USAGE)


@contextmanager
def fake_server(responses, key, count=1500):
    requests, errors = [], []
    pending = list(responses)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            try:
                if self.headers.get('x-api-key') != key or self.headers.get('anthropic-version') != '2023-06-01':
                    raise AssertionError('wrong auth/version header')
                raw = self.rfile.read(int(self.headers['Content-Length']))
                if key.encode() in raw:
                    raise AssertionError('key in body')
                requests.append((self.path, raw))
                if self.path == '/v1/messages/count_tokens':
                    code, value = count if isinstance(count, tuple) else (200, dict(input_tokens=count(raw) if callable(count) else count))
                elif self.path == '/v1/messages':
                    code, value = pending.pop(0)
                    if callable(value):
                        value = value(raw)
                else:
                    raise AssertionError('unexpected endpoint')
                data = json.dumps(value).encode()
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except Exception as error:
                errors.append(type(error).__name__)
                self.send_error(500)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}', requests, pending
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
        if errors:
            raise AssertionError('fake server failures: ' + ', '.join(errors))


FAKE_RUNTIME = '''import json,os,sys
from pathlib import Path
out=Path.cwd()
obs=json.loads(sys.argv[1])
def reply(seq,status):
    suffix='initial' if status=='ready' else 'final' if status=='closed' else f'step_{seq}'
    (out/f'obs_{suffix}_p0.json').write_text(json.dumps(obs))
    error='synthetic host refusal: impassable destination' if status=='rejected' else None
    with (out/'protocol.jsonl').open('a') as log:
        log.write(json.dumps(dict(direction='response',line=json.dumps(dict(status=status,error=error))))+'\\n')
    print(json.dumps(dict(version=1,step=dict(id=seq,status=status,error=error),observation=obs)),flush=True)
reply(0,'ready')
for line in sys.stdin:
    request=json.loads(line)
    assert request.get('turn',obs['turn'])==obs['turn']
    if request['op']=='close':
        (out/'session_result.json').write_text(json.dumps(dict(version=1,status='pass',error=None,host_exit_code=0,
            host_pid=os.getpid(),observation_mode='player_v1',observe_players=[0,1])))
        reply(request['id'],'closed')
        break
    if request['type']=='end_turn': obs['turn']+=1
    reply(request['id'],'rejected' if request['type']=='move' else 'ok')
'''


class B2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='civ5-b2-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.key = 'canary-' + uuid.uuid4().hex
        self.env = patch.dict(os.environ, {'CLAUDE_API_KEY': self.key})
        self.env.start()
        self.addCleanup(self.env.stop)

    def session(self, name='session', **kwargs):
        out = self.root / name
        out.mkdir()
        (out / 'steps.jsonl').touch()
        path = out / 'obs.json'
        obs = obs_v2()
        path.write_bytes(llm.encoded(obs))
        return llm.Session(out, model='claude-haiku-5-5', **kwargs), obs, path

    def run_fake(self, name, responses=(), max_usd='2', replay=None, count=1500, preflight=False):
        fake = self.root / 'fake_runtime.py'
        fake.write_text(FAKE_RUNTIME)
        obs = obs_v2()

        def prepare_args(args):
            args.experiment_data, args.seed, args.map = {}, 12345, str(fake)

        def prepare_run(args, *pos, **kw):
            self.assertTrue(kw['interactive'])
            directory = Path(args.runs_dir) / 'episode-interactive-1'
            directory.mkdir(parents=True)
            return str(directory), [runner.sys.executable, str(fake), json.dumps(obs)]

        with fake_server(responses, self.key, count) as (base, requests, pending), \
                patch.object(runner, 'HERE', self.root), patch.object(runner, 'is_x64', return_value=True), \
                patch.object(runner, 'x86_slot', return_value=runner.nullcontext()), \
                patch.object(runner.stand, 'prepare_experiment', side_effect=prepare_args), \
                patch.object(runner.stand, 'prepare_run', side_effect=prepare_run), \
                patch.object(runner.stand, 'check_observation_run', return_value=[]), \
                patch.object(runner, 'audit_reply', side_effect=runner.observation_reply), redirect_stdout(io.StringIO()):
            code = runner.run_episode(name, 3, 12, llm_options=dict(model='claude-haiku-5-5', effort='medium',
                max_usd=max_usd, base=base, replay=replay), preflight=preflight)
        out = self.root / name
        result = json.loads((out / 'result.json').read_bytes())
        result['qualification_scope'] = 'synthetic runtime + loopback HTTP only; Rust/engine NOT RUN'
        result['observation_audit'] = 'NOT RUN: synthetic runtime'
        runner.write_json(out / 'result.json', result)
        for path in out.rglob('*'):
            if path.is_file():
                self.assertNotIn(self.key.encode(), path.read_bytes(), str(path.relative_to(out)))
        return code, out, result, requests

    def test_end_to_end_three_turns_invalid_choices_refusal_429_and_replay(self):
        canned = [(429, dict(error=dict(type='rate_limit_error'))), (200, message('{')),
            (200, message(response())), (200, message(response('research', tech='TECH_SECRET'))),
            (200, message(response('move', 1001, x=4, y=3))), (200, message(response('research', tech='TECH_POTTERY'))),
            (200, message(response())), (200, message(response()))]
        code, out, result, requests = self.run_fake('first', canned)
        self.assertEqual((code, result['end_reason'], result['turns_completed']), (0, 'turn_limit', 3))
        self.assertEqual((result['invalid'], result['refusals'], result['steps']), (2, 1, 7))
        self.assertEqual(result['total_usd'], llm.usd(llm.cost(USAGE, llm.prices()['models'][result['model']]) * 7))
        self.assertEqual(result['final_score'], dict(turn=3, cities=1, total_pop=1, known_techs=1, own_units=1))
        bodies = [json.loads(raw) for path, raw in requests if path == '/v1/messages']
        self.assertTrue(any('synthetic host refusal' in b['messages'][-1]['content'] for b in bodies))
        self.assertTrue(any('Validation error:' in b['messages'][-1]['content'] for b in bodies))
        expected_view = render(obs_v2(), select_default(obs_v2()), Names())
        self.assertTrue(bodies[0]['messages'][0]['content'].startswith(expected_view))
        for body in bodies:
            self.assertLessEqual(len(body['messages']), 7)
            self.assertNotIn('cache_control', body)
            self.assertEqual(body['system'][-1]['cache_control'], dict(type='ephemeral'))
            self.assertEqual(body['output_config']['effort'], 'medium')
            self.assertEqual(body['output_config']['format']['type'], 'json_schema')
            self.assertEqual(body['output_config']['format']['schema'], llm.command_schema())
            self.assertEqual(body['max_tokens'], 2048)
            self.assertNotIn('temperature', body)
            self.assertEqual(body['system'], llm.system_blocks())
        with patch.object(llm, 'call_http', side_effect=AssertionError('network during replay')), \
                patch.object(llm, 'read_key', side_effect=AssertionError('key read during replay')):
            code, replay, repeated, requests = self.run_fake('replay', replay=out)
        self.assertEqual((code, requests), (0, []))
        self.assertEqual((out / 'steps.jsonl').read_bytes(), (replay / 'steps.jsonl').read_bytes())
        self.assertIn('byte-identical', repeated['replay'])
        self.assertIn('claude-haiku-5-5', table([out, replay]))
        path = out / 'llm/0001-message-request.json'
        path.write_bytes(path.read_bytes() + b' ')
        code, _, result, requests = self.run_fake('diverged', replay=out)
        self.assertEqual(code, 2)
        self.assertIn('replay divergence', result['detail'])
        self.assertEqual(requests, [])

    def test_budget_stops_before_generation_and_replays(self):
        _, out, result, requests = self.run_fake('budget', max_usd='0.00001')
        self.assertEqual(result['end_reason'], 'budget')
        self.assertEqual(result['agent_commands_dispatched'], 0)
        self.assertEqual(result['total_usd'], '0.000000000000')
        self.assertEqual([p for p, _ in requests], ['/v1/messages/count_tokens'])
        _, replay, result, _ = self.run_fake('budget-replay', max_usd='0.00001', replay=out)
        self.assertEqual(result['end_reason'], 'budget')
        self.assertEqual((out / 'steps.jsonl').read_bytes(), (replay / 'steps.jsonl').read_bytes())

    def test_static_cache_prefix_bytes_and_input_billing(self):
        _, _, result, requests = self.run_fake('cache', [(200, message(response()))] * 3)
        bodies = [json.loads(raw) for path, raw in requests if path == '/v1/messages']
        self.assertEqual(len({llm.encoded(b['system']) for b in bodies}), 1)
        self.assertEqual(len({llm.encoded(b['messages']) for b in bodies}), 3)
        for body in bodies:
            self.assertNotIn('tools', body)
            self.assertNotIn('cache_control', body)
            self.assertEqual(body['system'], llm.system_blocks())
            self.assertNotIn('cache_control', json.dumps(body['messages']))
        billing = result['input_billing']
        self.assertEqual([billing[k]['tokens'] for k in ('plain', 'cache_write', 'cache_read')], [3000, 600, 900])
        self.assertAlmostEqual(billing['cache_write']['token_share'], 200 / 1500)
        self.assertAlmostEqual(billing['cache_read']['usd_share'], .003 / .128)
        self.assertAlmostEqual(sum(b['usd_share'] for b in billing.values()), 1)
        self.assertEqual(llm.input_billing(dict.fromkeys(llm.TOKEN_KEYS, 0), llm.prices()['models']['claude-haiku-5-5'])['plain']['token_share'], 0)

    def test_plan_round_trip_absence_and_truncation_keep_static_prefix_and_k(self):
        replies = [json.dumps(dict(json.loads(response()), plan=plan)) for plan in ('Scout east', '\u03bb' * 350)]
        replies += [response('research', tech='TECH_POTTERY'), response()]
        _, out, result, requests = self.run_fake('plans', [(200, message(t)) for t in replies])
        self.assertEqual(result['invalid'], 0)
        rows = [json.loads(line) for line in (out / 'steps.jsonl').read_bytes().splitlines()]
        self.assertEqual([r['plan'] for r in rows], ['Scout east', '\u03bb' * 300, '', ''])
        bodies = [json.loads(raw) for path, raw in requests if path == '/v1/messages']
        self.assertNotIn('Your plan:', bodies[0]['messages'][-1]['content'])
        self.assertIn('Your plan: Scout east', bodies[1]['messages'][-1]['content'])
        self.assertIn('Your plan: ' + '\u03bb' * 300, bodies[2]['messages'][-1]['content'])
        self.assertNotIn('\u03bb' * 301, json.dumps(bodies[2]['messages'], ensure_ascii=False))
        self.assertNotIn('Your plan:', bodies[3]['messages'][-1]['content'])
        self.assertEqual(len({llm.encoded(b['system']) for b in bodies}), 1)
        self.assertEqual(llm.HISTORY, 4)
        self.assertNotIn('plan', llm.command_schema()['required'])
        self.assertEqual(llm.parse_response(response(), obs_v2())['plan'], '')
        with patch.object(llm, 'call_http', side_effect=AssertionError('replay network')):
            code, replay, _, _ = self.run_fake('plans-replay', replay=out)
        self.assertEqual(code, 0)
        self.assertEqual((out / 'steps.jsonl').read_bytes(), (replay / 'steps.jsonl').read_bytes())

    def test_budget_after_paid_responses_includes_invalid_usage(self):
        reserve = llm.cost(dict(input_tokens=0, cache_creation_input_tokens=1500, cache_read_input_tokens=0,
                                output_tokens=2048), llm.prices()['models']['claude-haiku-5-5'])
        _, _, result, requests = self.run_fake('paid-budget', [(200, message('{'))], max_usd=str(reserve))
        self.assertEqual((result['end_reason'], result['invalid']), ('budget', 1))
        self.assertEqual(sum(p == '/v1/messages' for p, _ in requests), 1)
        self.assertGreater(Decimal(result['total_usd']), 0)

    def test_second_invalid_stuck_mandatory_is_not_submitted(self):
        with fake_server([(200, message('{')), (200, message('[]'))], self.key) as (base, _, _):
            session, obs, path = self.session(base=base)
            self.assertEqual(session.choose(obs, path)[2], 'stuck')
            self.assertEqual((session.steps, session.invalid), (2, 2))
        obs['mandatory']['research'] = True
        with self.assertRaisesRegex(ValueError, 'mandatory'):
            llm.parse_response(response(), obs)

    def test_three_consecutive_refusals_and_repetition_never_sent(self):
        canned = [(200, message(response('move', 1001, x=x, y=y))) for x, y in ((4, 3), (3, 4), (3, 2))]
        _, _, result, _ = self.run_fake('refused', canned)
        self.assertEqual((result['end_reason'], result['refusals']), ('refused', 3))
        canned = [(200, message(response('move', 1001, x=4, y=3)))] * 3
        _, out, result, _ = self.run_fake('repeat', canned)
        self.assertEqual((result['end_reason'], result['refusals'], result['invalid']), ('stuck', 1, 2))
        self.assertEqual(result['agent_commands_dispatched'], 1)

    def test_refusal_classes_keep_raw_reasons_and_observed_choice_context(self):
        cases = [
            ('schema', '{', None, None, 'model'),
            ('adjacency', response('move', 1001, x=6, y=3), None, None, 'model'),
            ('outside', response('research', tech='BAD'), None, None, 'model'),
            ('required', response(), dict(research=True, blocking_type=1), None, 'model'),
            ('empty', response('research', tech='BAD'), dict(research=True, blocking_type=1), dict(research=[]), 'boundary'),
            ('event', response(), dict(blocking_type=26), None, 'boundary'),
            ('unsupported', response('skip', 1001), None, None, 'boundary'),
            ('host-exit', response('skip', 1001), None, None, 'boundary'),
            ('inapplicable', response('research', tech='TECH_POTTERY'), None, None, 'boundary'),
            ('unknown', response('skip', 1001), None, None, None),
        ]
        for name, text, mandatory, choices, expected in cases:
            with self.subTest(name=name), fake_server([(200, message(text))], self.key) as (base, _, _):
                session, obs, path = self.session(name, base=base)
                obs['mandatory'].update(mandatory or {})
                obs['choices'].update(choices or {})
                path.write_bytes(llm.encoded(obs))
                answer, row, reason, _ = session.choose(obs, path, retry_invalid=False)
                if row is not None:
                    errors = {'unsupported': 'unsupported action: test', 'host-exit': 'host exit 2',
                              'inapplicable': 'research/production/policy branch command not applicable',
                              'unknown': 'unmapped refusal'}
                    row['host_result'] = dict(status='error' if name == 'host-exit' else 'rejected', error=errors[name])
                    session.record(row)
                recorded = json.loads((session.out / 'steps.jsonl').read_bytes())
                self.assertEqual(recorded['refusal_class'], expected)
                summary = session.summary(obs)
                self.assertEqual(summary['refusal_classes'][expected or 'unclassified'], 1)
                self.assertIn(recorded['host_result']['error'], summary['refusal_reasons'][expected or 'unclassified'])
        _, out, result, _ = self.run_fake('classes-table', [(200, message('{')), (200, message(response()))] + [(200, message(response()))] * 2)
        self.assertEqual(result['refusal_classes'], dict(model=1, boundary=0, unclassified=0))
        self.assertIn('model/boundary/?', table([out]))

    def test_loop_metrics_from_fake_journal_and_bounded_observed_movement(self):
        canned = [(200, message(response('move', 1001, x=4, y=3)))] * 3
        _, out, result, _ = self.run_fake('loop-metrics', canned)
        metrics = llm.loop_metrics(out)
        self.assertEqual(metrics, result['loop_metrics'])
        self.assertEqual(metrics['identical_unit_commands'], dict(count=2, opportunities=2, share=1))
        self.assertEqual(metrics['repeated_refused_commands'], dict(count=2, opportunities=3, share=2 / 3))
        self.assertIsNone(metrics['unit_back_and_forth']['share'])  # refused targets never became positions
        self.assertIn('A-B-A', table([out]))
        rows = []
        def move(step, unit, before, after, status='ok'):
            rows.append(dict(step=step, parsed_command=dict(type='move', unit=unit,
                params=dict(x=after[0], y=after[1])), unit_position=before, next_unit_position=after,
                host_result=dict(status=status)))
        move(1, 1, [3, 3], [4, 3])
        move(2, 2, [8, 3], [9, 3])  # another unit does not count as a return
        move(4, 1, [4, 3], [3, 3])  # inclusive three-step window
        move(8, 1, [3, 3], [4, 3])  # four steps is outside the window
        move(9, 1, [4, 3], [3, 3], 'rejected')
        folder = self.root / 'offline'
        folder.mkdir()
        (folder / 'steps.jsonl').write_bytes(b'\n'.join(llm.encoded(r) for r in rows) + b'\n')
        self.assertEqual(llm.loop_metrics(folder)['unit_back_and_forth'], dict(count=1, opportunities=4, share=.25))

    def test_operating_point_records_request_and_comparison_requires_mixed(self):
        _, first, result, requests = self.run_fake('operating', [(200, message(response()))] * 3)
        config = json.loads((first / 'llm/config.json').read_bytes())
        body = json.loads(next(raw for path, raw in requests if path == '/v1/messages'))
        self.assertEqual(config['response_format_version'], llm.digest(llm.encoded(body['output_config']['format']['schema'])))
        self.assertEqual(config['effort'], body['output_config']['effort'])
        self.assertEqual(config['max_tokens'], body['max_tokens'])
        self.assertEqual((config['version'], config['prompt_version'], config['cache_mode']), (2, llm.PROMPT_VERSION, llm.CACHE_MODE))
        self.assertEqual(result['operating_point'], llm.operating_point(config))
        second = self.root / 'different'
        (second / 'llm').mkdir(parents=True)
        (second / 'result.json').write_bytes((first / 'result.json').read_bytes())
        for field, value in dict(effort='low', max_tokens=4096, cache_mode='other', prompt_version='other',
                                 response_format_version='0' * 64, system_sha256='0' * 64, history_steps=5).items():
            (second / 'llm/config.json').write_bytes(llm.encoded(dict(config, **{field: value})))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, '--mixed'):
                table([first, second])
            self.assertIn('operating point', table([first, second], mixed=True))
        (second / 'llm/config.json').write_bytes(llm.encoded(dict(config, version=1)))
        with self.assertRaisesRegex(ValueError, 'version 2'):
            table([first, second], mixed=True)

    def test_preflight_exact_production_body_once_then_clean_close_no_dispatch(self):
        _, _, _, production = self.run_fake('production-body', [(200, message(response()))] * 3)
        code, out, result, requests = self.run_fake('preflight', [(200, message(response()))], preflight=True)
        self.assertEqual((code, result['end_reason'], result['steps'], result['agent_commands_dispatched']), (0, 'preflight', 1, 0))
        self.assertEqual(requests, production[:2])
        count, body = [json.loads(raw) for _, raw in requests]
        self.assertEqual(count, {k: v for k, v in body.items() if k != 'max_tokens'})
        self.assertEqual(result['session']['host_exit_code'], 0)
        self.assertEqual((result['turns_completed'], result['acceptance_30_turns']), (0, False))
        measured = result['preflight']
        self.assertEqual((measured['parsed_command'], measured['usage']), (json.loads(response())['command'], USAGE))
        self.assertGreater(float(measured['usd']), 0)
        self.assertGreater(measured['latency_seconds'], 0)
        rows = [json.loads(line) for line in (out / 'steps.jsonl').read_bytes().splitlines()]
        self.assertEqual((rows[0]['command'], rows[0]['host_result']['status']), (None, 'not_dispatched'))
        with patch.object(llm, 'call_http', side_effect=AssertionError('replay network')):
            code, replay, _, _ = self.run_fake('preflight-replay', replay=out, preflight=True)
        self.assertEqual(code, 0)
        self.assertEqual((out / 'steps.jsonl').read_bytes(), (replay / 'steps.jsonl').read_bytes())

    def test_preflight_api_and_schema_errors_never_retry_and_close(self):
        for name, canned, count in (
                ('schema-error', [(200, message('{'))], 1500),
                ('schema-refusal', [(200, dict(message(response()), stop_reason='refusal'))], 1500),
                ('api-error', [(400, dict(error=dict(type='invalid_request_error')))], 1500),
                ('rate-limit', [(429, dict(error=dict(type='rate_limit_error')))], 1500),
                ('count-error', [], (400, dict(error=dict(type='invalid_request_error'))))):
            with self.subTest(name=name):
                code, out, result, requests = self.run_fake('preflight-' + name, canned, count=count, preflight=True)
                self.assertEqual((code, result['steps'], result['agent_commands_dispatched']), (2, 1, 0))
                self.assertEqual(len(requests), 1 if name == 'count-error' else 2)
                self.assertEqual(result['session']['host_exit_code'], 0)
                self.assertEqual(result['end_reason'], 'stuck' if name.startswith('schema-') else 'api_error')

    def test_over_100k_never_generates(self):
        _, _, result, requests = self.run_fake('large', count=100001)
        self.assertEqual(result['end_reason'], 'prompt_limit')
        self.assertEqual([p for p, _ in requests], ['/v1/messages/count_tokens'])

    def test_other_api_errors_are_terminal_and_recorded(self):
        _, out, result, requests = self.run_fake('api-error', [(400, dict(error=dict(type='invalid_request_error')))])
        self.assertEqual(result['end_reason'], 'api_error')
        self.assertFalse(result['usage_complete'])
        record = json.loads((out / 'llm/0001-message-response.json').read_bytes())
        self.assertEqual([r['status'] for r in record['attempts']], [400])
        self.assertEqual(len(requests), 2)

    def test_backoff_five_tries_429_529_no_redirect_and_no_key_echo(self):
        errors = [(code, dict(error=dict(type='overloaded_error'))) for code in (529, 429, 529, 429, 529)]
        with fake_server(errors, self.key) as (base, requests, _), patch.object(llm.time, 'sleep') as sleep:
            record = llm.http_exchange(base, '/v1/messages', b'{}', self.key)
        self.assertEqual(len(requests), 5)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2, 4, 8])
        self.assertEqual(record['attempts'][-1]['status'], 529)
        with fake_server([(200, dict(echo=self.key))], self.key) as (base, _, _):
            record = llm.call_http(base, '/v1/messages', b'{}', self.key)
        self.assertNotIn(self.key, json.dumps(record))
        self.assertIsNone(record['attempts'][-1]['status'])
        self.assertIsNone(llm.NoRedirect().redirect_request(None, None, 302, '', {}, 'http://example.com'))
        for url in ('http://api.anthropic.com', 'https://api.anthropic.com.evil', 'https://example.com',
                    'http://key@localhost', 'http://localhost/?key=secret', 'http://localhost/other'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                llm.api_base(url)

    def test_price_arithmetic_and_key_precedence_without_reading_any_env_file(self):
        rates = llm.prices()['models']
        usage = dict(input_tokens=1000000, cache_creation_input_tokens=250000, cache_read_input_tokens=3125000,
                     output_tokens=1000000)
        # Independent exact arithmetic for all four token buckets.
        expected = [Decimal('10') + Decimal('3.125') + Decimal('.78125') + 50,
                    Decimal('4') + Decimal('1.25') + Decimal('.625') + 20,
                    Decimal('2') + Decimal('.625') + Decimal('.3125') + 10,
                    Decimal('.1') + Decimal('.03125') + Decimal('.03125') + Decimal('.5')]
        for rate, amount in zip(rates.values(), expected):
            self.assertEqual(llm.cost(usage, rate), amount)
        with patch.object(Path, 'read_text', side_effect=AssertionError('must not read file')):
            self.assertEqual(llm.read_key(dict(CLAUDE_API_KEY='first', ANTHROPIC_API_KEY='second'), 'unused'), 'first')
            self.assertEqual(llm.read_key(dict(ANTHROPIC_API_KEY='second'), 'unused'), 'second')
        with patch.object(Path, 'read_text', return_value='# comment\nIGNORED=x\nCLAUDE_API_KEY="fake-value"\n'):
            self.assertEqual(llm.read_key({}, 'in-memory-only'), 'fake-value')

    def test_exact_allowlist_runs_before_render_and_network(self):
        session, obs, path = self.session()
        def objects(value):
            if isinstance(value, dict):
                yield value
                for child in value.values():
                    yield from objects(child)
            elif isinstance(value, list):
                for child in value:
                    yield from objects(child)
        for value in list(objects(obs)):
            value['diagnostics'] = {'hidden': 1234}
            with patch('stand.play.view.render') as renderer, patch.object(llm, 'call_http') as network:
                with self.assertRaises(ValueError):
                    session.choose(obs, path)
                renderer.assert_not_called()
                network.assert_not_called()
            del value['diagnostics']

    def test_schema_types_choices_why_and_duplicate_keys(self):
        obs = obs_v2()
        bad = [response('load'), response('research', tech='TECH_SECRET'), response('skip', 999),
            response('production', x=3, y=3, building='BUILDING_SECRET'),
            response('train', x=3, y=3, unit_type='UNIT_SECRET'), response('policy_branch', branch='SECRET'),
            response('promote', 1001, promotion='PROMOTION_SECRET'),
            response('attack', 1001, x=3, y=3, target_player=63, target_unit=999),
            response('move', 1001, x=True, y=3), response('move', 1001, x=999, y=3),
            response('move', 1001, x=5, y=3),
            response('end_turn', 1001), response('end_turn', extra='x'),
            '{"command":{"type":"move","unit":1001,"params":{"x":NaN,"y":3}},"why":"bad"}',
            '{"command":{},"command":{},"why":"x"}']
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                llm.parse_response(text, obs)
        # An overlong why is truncated for humans, never a refused step (probe round 2 lesson).
        self.assertEqual(len(llm.parse_response(response().replace('canned local test', 'x' * 201), obs)['why']), 200)
        self.assertEqual(llm.parse_response(response('research', tech='TECH_POTTERY'), obs)['command']['type'], 'research')

    def test_worker_isolated_empty_directory_minimal_env_key_only_in_env(self):
        real_run = llm.subprocess.run
        seen = []
        def inspect(argv, **kw):
            self.assertEqual(argv[1], '-I')
            self.assertEqual(list(Path(kw['cwd']).iterdir()), [])
            self.assertEqual(set(kw['env']) - {'CLAUDE_API_KEY'},
                             {k for k in os.environ if k.upper() in ('SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP')})
            self.assertNotIn(self.key, str(argv))
            self.assertNotIn(self.key.encode(), kw['input'])
            seen.append(True)
            return real_run(argv, **kw)
        with fake_server([(200, message(response()))], self.key) as (base, _, _), patch.object(llm.subprocess, 'run', side_effect=inspect):
            session, obs, path = self.session(base=base)
            answer, row, reason, _ = session.choose(obs, path)
        self.assertIsNone(reason)
        self.assertEqual(answer['command']['type'], 'end_turn')
        self.assertEqual(seen, [True, True])
        body = json.loads((session.out / row['request']).read_bytes())
        self.assertNotIn('effort', body['output_config'])  # structured output is always on; effort only when set
        self.assertEqual(body['output_config']['format']['type'], 'json_schema')

    def test_cli_defaults_to_local_x64_and_keeps_host_overridable(self):
        with patch.object(runner, 'run_episode', return_value=0) as run:
            self.assertEqual(runner.main(['cli-test', '--agent', 'llm', '--effort', 'max', '--turns', '30',
                '--max-usd', '2', '--api-base', 'http://127.0.0.1:12345', '--replay', 'recorded']), 0)
            name, turns, limit, overrides, options = run.call_args.args
            self.assertEqual((name, turns, limit), ('cli-test', 30, 12))
            self.assertEqual(Path(overrides[1]), runner.ROOT / 'host/out/x64-final-trace/civ5host64.exe')
            self.assertEqual((options['model'], options['effort']), ('claude-haiku-5-5', 'max'))
            self.assertEqual(options['replay'], Path('recorded'))
            runner.main(['cli-other', '--agent', 'llm', '--host', str(self.root / 'civ5host64.exe')])
            self.assertEqual(Path(run.call_args.args[3][1]), self.root / 'civ5host64.exe')


if __name__ == '__main__':
    unittest.main()
