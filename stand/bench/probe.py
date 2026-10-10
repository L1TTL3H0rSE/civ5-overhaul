"""Repeated, independent model decisions from one frozen player observation; no actions."""
import argparse
from collections import Counter
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from stand.bench import agent, llm_agent as llm, run_episode as bench

PROBES = Path(__file__).resolve().parent / 'probes'


def frozen_observation(args, out):
    source = args.state.resolve()
    if source.is_dir():
        if args.step is None or args.step < 1:
            raise ValueError('episode state requires --step N (the observation before that decision)')
        rows = [json.loads(line) for line in (source / 'steps.jsonl').read_bytes().splitlines()]
        matches = [r['observation'] for r in rows if r['step'] == args.step]
        if len(matches) != 1:
            raise ValueError('episode step missing or duplicated')
        record = matches[0]
        path = (source / record['path']).resolve()
        if not path.is_relative_to(source):
            raise ValueError('episode observation escapes its directory')
        data = path.read_bytes()
        if llm.digest(data) != record['sha256']:
            raise ValueError('episode observation hash mismatch')
        origin = dict(kind='episode', path=str(source), step=args.step, observation_sha256=record['sha256'])
    else:
        if args.step is not None:
            raise ValueError('--step is only valid with an episode directory')
        with source.open('rb') as stream:
            prefix = stream.read(12)
            if prefix not in (b'C5RTSAVE\x01\x00\x00\x00', b'C5RTSAVE\x02\x00\x00\x00'):
                raise ValueError('probe requires a v1 or v2 C5RTSAVE file')
        version = prefix[8]
        if not bench.is_x64(args.host):
            raise ValueError('probe requires an x64 host')
        copied = out / 'input.c5rt'
        shutil.copyfile(source, copied)
        origin = dict(kind=f'save_v{version}', path=str(source), sha256=bench.stand.sha256(copied))
        # Reuse the human client's guarded load/audit/close path; stdin contains no game command.
        loaded = out / 'state-load'
        command = [sys.executable, str(ROOT / 'stand/play/play.py'), '--host', str(args.host),
                   '--load', str(copied), '--out', str(loaded), '--runtime', str(args.runtime),
                   '--db-source', str(args.db_source), '--text-source', str(args.text_source),
                   '--timeout', str(args.timeout)]
        env = {k: v for k, v in os.environ.items() if k.upper() not in ('CLAUDE_API_KEY', 'ANTHROPIC_API_KEY')}
        with (out / 'state-load.log').open('wb') as log:
            completed = subprocess.run(command, input=b'quit\n', stdout=log, stderr=subprocess.STDOUT,
                                       env=env, timeout=args.timeout + 60)
        result = json.loads((loaded / 'result.json').read_bytes())
        if (completed.returncode or result['status'] != 'PASS' or result['commands'] != 0
                or result.get('observation_audit') != 'PASS' or (loaded / 'steps.jsonl').read_bytes()):
            raise ValueError('frozen state load/audit/close failed; see state-load artifacts')
        directory = loaded / 'sessions/episode-interactive-1'
        data = (directory / 'obs_initial_p0.json').read_bytes()
        if json.loads(data) != json.loads((directory / 'obs_final_p0.json').read_bytes()):
            raise ValueError('observation changed during read-only state load')
        origin['environment'] = 'state-load/environment.json'
    obs = json.loads(data, object_pairs_hook=agent.unique_object)
    agent.request_bytes(obs)
    (out / 'observation.json').write_bytes(data)
    view = llm.render_observation(obs).encode('utf-8')
    (out / 'observation.txt').write_bytes(view)
    return obs, dict(source=origin, observation_sha256=llm.digest(data), rendered_sha256=llm.digest(view),
                     system_sha256=llm.digest(llm.system_prompt().encode('utf-8')), prompt_version=llm.PROMPT_VERSION)


def model_table(rows):
    commands = Counter(llm.encoded(row['command']).decode() for row in rows if isinstance(row['command'], dict))
    valid = sum(row['legal'] for row in rows)
    responses = sum(row['response_received'] for row in rows)
    return dict(samples=len(rows), responses=responses, distinct_commands=len(commands),
                commands=[dict(command=json.loads(command), count=count) for command, count in sorted(commands.items())],
                legality_rate=valid / responses if responses else None,
                agreement=max(commands.values(), default=0) / responses if responses else None)


def run_probe(args):
    if not re.fullmatch('[a-z0-9_-]+', args.name) or args.samples < 1 or args.timeout <= 0:
        raise ValueError('probe name and positive samples/timeout required')
    if len(set(args.models)) != len(args.models) or any(m not in llm.prices()['models'] for m in args.models):
        raise ValueError('models must be distinct known IDs')
    limit = Decimal(args.max_usd)
    if not limit.is_finite() or limit < 0:
        raise ValueError('--max-usd must be finite and nonnegative')
    out = PROBES / args.name
    out.mkdir(parents=True)
    result = dict(version=1, status='PARTIAL', end_reason='error', read_only=True,
                  engine_commands_dispatched=0, samples_per_model=args.samples, max_usd=llm.usd(limit),
                  total_usd=llm.usd(Decimal(0)), models={}, samples=[])
    sessions = []
    try:
        obs, frozen = frozen_observation(args, out)
        result.update(frozen)
        stop = None
        for model in args.models:
            model_out = out / model
            model_out.mkdir()
            path = model_out / 'observation.json'
            path.write_bytes((out / 'observation.json').read_bytes())
            (model_out / 'steps.jsonl').touch()
            total = sum((s.total for s in sessions), Decimal(0))
            session = llm.Session(model_out, model=model, effort=args.effort, max_usd=llm.usd(limit - total),
                                  env_file=args.env_file, base=args.api_base)
            sessions.append(session)
            for sample in range(1, args.samples + 1):
                session.history, session.previous, session.refused = [], None, set()
                session.plan = ''
                answer, row, reason, detail = session.choose(obs, path, retry_invalid=False)
                if row is not None:
                    row['host_result'] = dict(status='not_dispatched', error=None)
                    session.record(row)
                else:
                    row = json.loads((model_out / 'steps.jsonl').read_bytes().splitlines()[-1])
                entry = dict(model=model, sample=sample, command=row['parsed_command'],
                             why=row['why'], legal=answer is not None,
                             response_received=row['model_response'] is not None,
                             reason=detail, usage=row['usage'], usd=row['usd'], latency_seconds=row['latency_seconds'],
                             observation_sha256=frozen['observation_sha256'], rendered_sha256=frozen['rendered_sha256'],
                             prompt_version=frozen['prompt_version'],
                             request_body_sha256=row['request_body_sha256'])
                result['samples'].append(entry)
                if reason not in (None, 'stuck'):
                    stop = reason
                    break
            if stop:
                break
        result.update(status='PARTIAL' if stop else 'PASS', end_reason=stop or 'samples_complete')
    except (Exception, KeyboardInterrupt) as error:
        detail = f'{type(error).__name__}: {error}'
        for session in sessions:
            detail = detail.replace(session.key, '[credential omitted]') if session.key else detail
        result['error'] = detail
    finally:
        result['total_usd'] = llm.usd(sum((s.total for s in sessions), Decimal(0)))
        for session in sessions:
            samples = [r for r in result['samples'] if r['model'] == session.model]
            result['models'][session.model] = dict(model_table(samples), **session.summary(obs))
        bench.write_json(out / 'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS' else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('--state', type=Path, required=True)
    parser.add_argument('--step', type=int)
    parser.add_argument('--models', nargs='+', required=True)
    parser.add_argument('--effort', choices=llm.EFFORTS)
    parser.add_argument('--samples', type=int, default=3)
    parser.add_argument('--max-usd', required=True)
    parser.add_argument('--env-file', type=Path, default=ROOT / '.env')
    parser.add_argument('--api-base', default=llm.API_BASE)
    parser.add_argument('--host', type=Path, default=ROOT / 'host/out/x64/civ5host64.exe')
    parser.add_argument('--runtime', type=Path, default=ROOT / 'runtime/target/debug/civ5-runtime.exe')
    parser.add_argument('--db-source', type=Path, default=ROOT / 'host/work/modded.db')
    parser.add_argument('--text-source', type=Path, default=ROOT / 'host/work/localization.db')
    parser.add_argument('--timeout', type=float, default=600)
    args = parser.parse_args(argv)
    try:
        return run_probe(args)
    except (ValueError, OSError, ArithmeticError) as error:
        print(f'probe: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
