"""Ten real x64 turns through CLI + loopback B1 replies, replay and text-size estimates."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from stand.bench import agent, llm_agent as llm, run_episode as runner
from stand.bench.test_llm import fake_server, message
from stand.play.view import Names, render, select_default


def text_size(text):
    size = len(text.encode('utf-8'))
    # shortcut: offline bytes/4 proxy, replace with provider usage for owner runs.
    return dict(utf8_bytes=size, estimated_tokens=(size + 3) // 4)


def prompt_size(raw):
    body = json.loads(raw)
    parts = [*(text_size(b['text']) for b in body['system']), *(text_size(m['content']) for m in body['messages'])]
    return {key: sum(part[key] for part in parts) for key in parts[0]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='b2-native-10')
    args = parser.parse_args()
    if not re.fullmatch('[a-z0-9_-]+', args.name):
        parser.error('--name must use lowercase letters, digits, underscores or hyphens')
    if (ROOT / 'host/work/b2' / (args.name + '.json')).exists() or any(
            (ROOT / 'stand/bench' / (args.name + '-' + suffix)).exists() for suffix in ('b1', 'fake', 'replay')):
        parser.error('use a fresh --name; previous evidence will not be overwritten')
    host = ROOT / 'host/out/x64-final-trace/civ5host64.exe'
    assert runner.is_x64(host), 'x64 profile required'
    key = 'canary-' + uuid.uuid4().hex
    env = {k: v for k, v in os.environ.items() if k.upper() not in ('CLAUDE_API_KEY', 'ANTHROPIC_API_KEY')}
    env.update(CLAUDE_API_KEY=key, CIV5_R1_JOURNAL_SUMMARY='1')
    work = ROOT / 'host/work/b2'
    work.mkdir(parents=True, exist_ok=True)
    summary = dict(status='FAIL', scope='real x64 engine + local fake HTTP; no provider',
                   actual_provider_spend_usd=0, episodes={}, commands=[], per_step=[])

    def run(suffix, options):
        name = args.name + '-' + suffix
        command = [sys.executable, 'stand/bench/run_episode.py', name, '--turns', '10', '--host', str(host), *options]
        summary['commands'].append(command)
        with (work / (name + '.log')).open('wb') as log:
            process = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        out = ROOT / 'stand/bench' / name
        result = json.loads((out / 'result.json').read_bytes())
        summary['episodes'][suffix] = dict(directory=out.relative_to(ROOT).as_posix(), result=result)
        assert (process.returncode, result['turns_completed'], result['observation_audit']) == (0, 10, 'PASS'), result
        for path in out.rglob('*'):
            if path.is_file():
                with path.open('rb') as stream:
                    tail = b''
                    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                        assert key.encode() not in tail + chunk, path
                        tail = chunk[-len(key):]
        return out

    try:
        baseline = run('b1', [])
        rows = [json.loads(line) for line in (baseline / 'steps.jsonl').read_bytes().splitlines()]

        def reply(row, raw):
            payload = (baseline / 'agent-inputs' / f"{row['step']}.json").read_bytes()
            assert llm.digest(payload) == row['agent_input_sha256']
            obs = json.loads(payload)['observation']
            assert obs == json.loads((baseline / row['observation']['path']).read_bytes())
            agent.request_bytes(obs)  # Retain Rust's canonical key order for the renderer's plot dict.
            view = render(obs, select_default(obs), Names())
            body = json.loads(raw)
            assert body['messages'][-1]['content'].startswith(view + '\nPrevious command result: ')
            assert body['system'] == llm.system_blocks()
            assert len(body['messages']) <= 2 * llm.HISTORY - 1
            text = json.dumps(dict(command=row['agent_response']['command'],
                                   why=(row['agent_response']['reason'] or 'B1 deterministic command')[:200]))
            llm.parse_response(text, obs)
            sizes = dict(renderer=text_size(view), prompt=prompt_size(raw), reply=text_size(text))
            usage = dict(input_tokens=0, cache_creation_input_tokens=sizes['prompt']['estimated_tokens'],
                         cache_read_input_tokens=0, output_tokens=sizes['reply']['estimated_tokens'])
            summary['per_step'].append(dict(step=row['step'], turn=obs['turn'],
                observation_sha256=row['observation']['sha256'], request_sha256=llm.digest(raw), **sizes, usage=usage))
            return message(text, usage)

        canned = [(200, lambda raw, row=row: reply(row, raw)) for row in rows]
        options = ['--agent', 'llm', '--model', 'claude-haiku-5-5', '--effort', 'medium', '--max-usd', '2']
        with fake_server(canned, key, count=lambda raw: prompt_size(raw)['estimated_tokens']) as (base, requests, pending):
            recorded = run('fake', [*options, '--api-base', base])
            assert not pending and len(requests) == 2 * len(rows)
        # Server is closed; replay must also succeed with no usable credentials.
        env.pop('CLAUDE_API_KEY')
        replay = run('replay', [*options, '--api-base', base, '--replay', str(recorded)])
        assert (recorded / 'steps.jsonl').read_bytes() == (replay / 'steps.jsonl').read_bytes()
        live_rows = [json.loads(line) for line in (recorded / 'steps.jsonl').read_bytes().splitlines()]
        assert len(live_rows) == len(rows)
        for expected, actual, measured in zip(rows, live_rows, summary['per_step']):
            assert actual['parsed_command'] == expected['agent_response']['command']
            assert actual['observation']['sha256'] == expected['observation']['sha256']
            assert actual['request_body_sha256'] == measured['request_sha256']
            assert actual['usage'] == measured['usage']
        totals = {k: sum(step['usage'][k] for step in summary['per_step']) * 3 for k in llm.TOKEN_KEYS}
        rates = {m: r for m, r in llm.prices()['models'].items() if m != 'claude-fable-5-1'}
        maximum = dict(totals, output_tokens=len(rows) * 3 * llm.MAX_TOKENS)
        summary.update(status='PASS', replay_byte_equal=True, canary_scan='PASS: all three episode directories',
            journal_sha256=runner.stand.sha256(recorded / 'steps.jsonl'),
            estimate=dict(method='ceil(UTF-8 bytes / 4) per system/message/reply text; actual renderer and K=4 request history; 10-turn totals times 3',
                scope='Measured real-engine text sizes; offline token proxy, NOT Claude tokenization or provider usage. No framing/thinking tokens measured; no cache hits assumed, all input charged at cache-write rate. Linear 30-turn extrapolation, not a price ceiling.',
                estimated_30_turn_tokens=totals,
                estimated_30_turn_usd={m: llm.usd(llm.cost(totals, r)) for m, r in rates.items()},
                max_output_30_turn_usd={m: llm.usd(llm.cost(maximum, r)) for m, r in rates.items()}))
    finally:
        runner.write_json(work / (args.name + '.json'), summary)
    print(json.dumps({k: v for k, v in summary.items() if k not in ('episodes', 'per_step', 'commands')}, indent=2))


assert text_size('abcde') == dict(utf8_bytes=5, estimated_tokens=2)
assert text_size('\u00e9') == dict(utf8_bytes=2, estimated_tokens=1)
assert prompt_size(b'{"system":[{"type":"text","text":"abcd"}],"messages":[{"content":"e"}]}') == dict(utf8_bytes=5, estimated_tokens=2)

if __name__ == '__main__':
    main()
