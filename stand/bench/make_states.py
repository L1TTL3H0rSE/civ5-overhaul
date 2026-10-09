"""B4 frozen states: scripted real x64 engine, independent audit, offline B3 load. No model calls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'host'))
from check_r2_save import inspect_save
from stand.bench import agent, probe, run_episode as bench
from stand.play import view

LIBRARY = ROOT / 'stand/bench/states'
WORK = ROOT / 'host/work/b4'
FILES = ('state.c5rt', 'observation.json', 'rendered.txt')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes(), object_pairs_hook=agent.unique_object)


def needs_orders(obs):
    orders = {row['id']: row for row in obs['own']['details']['units']}
    return sorted(u['id'] for u in obs['own']['units']
                  if view.order_text(orders[u['id']], u).endswith('needs_order=yes'))


def single_decision(obs, decision):
    """Reject all competing required choices, including those hidden by blocker priority."""
    agent.validate_observation(obs)
    if obs['version'] != 2 or 'details' not in obs['own'] or 'promotions' not in obs['choices']:
        raise ValueError('B4 needs current player_v1 v2 orders and promotion choices')
    if not obs['viewer']['can_issue_commands'] or obs['terminal']['state'] != 'alive':
        raise ValueError('state is inactive or terminal')
    required = obs['mandatory']
    economy = obs['own']['economy']['players'][0]
    pending = needs_orders(obs)
    if any(obs['choices'].get(key) for key in ('events', 'congress', 'diplomacy')):
        raise ValueError('competing event, congress or diplomacy choice')
    if any(u['promotion_ready'] for u in obs['own']['units']) or any(r['promotions'] for r in obs['choices']['promotions']):
        raise ValueError('competing promotion')
    kind = decision['kind']
    expected = dict(research=kind == 'research', production=[decision['city']] if kind == 'production' else [],
                    policy=kind == 'policy')
    if {key: required[key] for key in expected} != expected:
        raise ValueError(f'competing mandatory decisions: {required}')
    wanted = []
    if kind == 'unit':
        wanted = [u['id'] for u in obs['own']['units'] if
                  u['id'] == decision.get('unit') or u['type'] == decision.get('unit_type')]
        if len(wanted) != 1:
            raise ValueError('intended unit is missing or ambiguous')
    if pending != wanted:
        raise ValueError(f'needs_order={pending}; expected {wanted}')
    allowed = dict(unit=(-1, 3, 8), research=(-1, 1), production=(-1, 2), policy=(-1, 0, 11))
    if kind not in allowed or required['blocking_type'] not in allowed[kind]:
        raise ValueError(f'unsupported or competing blocking_type={required["blocking_type"]}')
    if economy['blocking_type'] != required['blocking_type']:
        raise ValueError('mandatory and economy blockers disagree')
    idle_cities = sorted(c['id'] for c in economy['cities'] if c['production']['kind'] == 'none')
    if idle_cities != sorted(expected['production']):
        raise ValueError(f'competing idle production: {idle_cities}')
    if bool(obs['own']['cities'] and economy['research']['id'] == -1) != expected['research']:
        raise ValueError('competing idle research')
    if kind != 'policy' and (obs['choices']['policy_branches'] or obs['choices']['policies']):
        raise ValueError('competing affordable policy')
    if kind == 'research' and len(obs['choices']['research']) < decision.get('min_choices', 2):
        raise ValueError('too few research choices')
    if kind == 'policy' and len(obs['choices']['policy_branches']) < decision.get('min_choices', 2):
        raise ValueError('too few policy branches')
    if kind == 'production':
        choices = view.production_choices(obs, decision['city'])
        if len(choices) < 2 or not set(decision.get('choices', [])).issubset(choices):
            raise ValueError('missing production choices')
    return dict(status='PASS', mandatory=required, mandatory_text=agent.mandatory(obs), needs_order=pending,
                promotion_ready=[], promotion_choices=[])


def check_design(name, obs):
    """Check designed features on the observation actually reloaded by B3."""
    units, cities = obs['own']['units'], obs['own']['cities']
    city = cities[0] if cities else None
    plots = {(p['x'], p['y']): p for p in obs['plots']}
    if name == 's1_settler':
        assert any(u['type'] == 'UNIT_SETTLER' and (u['x'], u['y']) == (2, 3) for u in units)
        assert plots[3, 3]['current']['plot_type'] == 1
        assert plots[3, 3]['current']['symbols']['resource'] == 'RESOURCE_GOLD'
        assert plots[0, 3]['current']['symbols']['terrain'] == 'TERRAIN_COAST'
        assert plots[2, 4]['current']['symbols']['terrain'] == 'TERRAIN_GRASS'
    elif name == 's2_explorer':
        scout = next(u for u in units if u['type'] == 'UNIT_SHOSHONE_PATHFINDER')
        assert scout['moves'] == 180
        # Fixture ground truth is grassland in every interior cell; omitted plots are unexplored.
        assert all(any((x, y) not in plots for x in xs for y in range(1, 9))
                   for xs in (range(1, scout['x']), range(scout['x'] + 1, 15)))
        warrior = next(u for u in units if u['type'] == 'UNIT_WARRIOR')
        assert next(o for o in obs['own']['details']['units'] if o['id'] == warrior['id'])['activity'] == 1
    elif name == 's3_barbarian':
        scout = next(u for u in units if u['type'] == 'UNIT_SHOSHONE_PATHFINDER')
        assert 0 < scout['damage'] < scout['max_hp'] and scout['moves'] > 0
        assert any(u['owner'] == 63 and u['type'] == 'UNIT_BARBARIAN_WARRIOR'
                   and u['max_hp'] == 100 and u['damage'] == 80 and agent.adjacent(scout, u)
                   for u in obs['visible_units'])
        occupied = {(u['x'], u['y']) for u in units + obs['visible_units']}
        assert any(agent.adjacent(scout, p) and p['current'] and p['current']['plot_type'] in (1, 2)
                   and (p['x'], p['y']) not in occupied for p in obs['plots'])
    elif name == 's4_worker':
        worker = next(u for u in units if u['type'] == 'UNIT_WORKER')
        assert city and (worker['x'], worker['y']) == (city['x'], city['y'])
        assert plots[4, 3]['current']['plot_type'] == 1 and plots[4, 3]['improvement'] == -1
        assert plots[3, 4]['current']['symbols']['resource'] == 'RESOURCE_COW'
        assert plots[2, 3]['current']['plot_type'] == 2 and plots[2, 3]['improvement'] == -1
        assert {'TECH_MINING', 'TECH_ANIMAL_HUSBANDRY'} <= set(obs['own']['economy']['players'][0]['known_techs'])
    elif name == 's5_production':
        assert city and city['pop'] == 4
        assert 'BUILDING_MONUMENT' in obs['own']['economy']['players'][0]['cities'][0]['built_buildings']
    elif name == 's6_unhappiness':
        economy = obs['own']['details']['economy']
        # Pinned VP GetExcessHappiness is a percentage; GetUnhappiness excludes citizen needs.
        assert city and 0 <= economy['excess_happiness'] < 50
    elif name == 's7_war':
        assert city and any(u['type'] == 'UNIT_WARRIOR' and (u['x'], u['y']) == (city['x'], city['y']) for u in units)
        assert any(c['player'] == 1 and c['at_war'] for c in obs['contacts'])
        assert sum(u['owner'] == 1 and agent.adjacent(city, u) for u in obs['visible_units']) == 2
    elif name.startswith('m'):
        assert 20 <= obs['turn'] <= 40
        if name == 'm1_second_settler':
            assert city and any(u['type'] == 'UNIT_SETTLER' for u in units)
        if name == 'm2_research':
            assert len(obs['choices']['research']) >= 5


def profile(args):
    if not bench.is_x64(args.host):
        raise ValueError('B4 forbids x86 hosts')
    paths = dict(host=args.host, dll=args.host.parent / 'CvGameCore_Expansion2.dll', runtime=args.runtime,
                 db=args.db_source, text=args.text_source,
                 **{name: args.host.parent / name for name in ('r1_lua.dll', 'r1_sqlite.dll', 'zlib1.dll')})
    return {key: dict(path=str(path.resolve()), sha256=digest(path), size=path.stat().st_size)
            for key, path in paths.items()}


def environment():
    return {k: v for k, v in os.environ.items() if k.upper() not in ('CLAUDE_API_KEY', 'ANTHROPIC_API_KEY')}


def fixture_session(args, recipe, out):
    """New fixtures use the existing Rust transport and the bench's complete per-step audit."""
    out.mkdir(parents=True)
    (out / 'agent-inputs').mkdir()
    for name in ('steps.jsonl', 'latency.jsonl'):
        (out / name).touch()
    fixture = (ROOT / recipe['fixture']).resolve()
    source = ROOT / 'stand/scenarios/tiny_map_policy_completion_plot_init.json'
    exp = bench.stand.read_experiment(str(source))
    setup = bench.stand.parse(['--scenario', 'new', '--host', str(args.host),
        '--dll', str(args.host.parent / 'CvGameCore_Expansion2.dll'), '--game', str(args.host.parent),
        '--db-source', str(args.db_source), '--text-source', str(args.text_source),
        '--session-client', str(args.runtime), '--runs-dir', str(out / 'sessions'),
        '--observe-players', '0,1', '--observation-version', '2', '--timeout', str(args.timeout)])
    for key, path in (('db_sha256', args.db_source), ('text_sha256', args.text_source)):
        if digest(path) != exp['environment'][key]:
            raise ValueError(f'pinned {key} input changed')
    setup.experiment = str(source)
    setup.experiment_data = dict(exp, name='b4', actions=[],
                                 fixture=dict(path=str(fixture), sha256=digest(fixture)))
    setup.map, setup.seed, setup.repeat = str(fixture), exp['seed'], 1
    directory, command = bench.stand.prepare_run(setup, 1, 'state', bench.stand.git_state(),
                                                 bench.stand.build_defines(), interactive=True)
    directory = Path(directory)
    command += ['--save-out', str(directory / 'checkpoint.c5rt')]
    manifest = read(directory / 'manifest.json')
    manifest['command_line'] = command
    manifest['b4_recipe'] = recipe
    bench.write_json(directory / 'manifest.json', manifest)
    proc = None
    try:
        with (directory / 'host.log').open('wb') as log:
            proc = subprocess.Popen(command, cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=log, env=dict(environment(), CIV5_R1_JOURNAL_SUMMARY='1'))
            transport = bench.Transport(proc, args.timeout)
            reply = transport.receive()
            obs_path = bench.audit_reply(directory, reply, 0, 'ready')
            for seq, step in enumerate(recipe['commands'], 1):
                obs = reply['observation']
                if step['turn'] != obs['turn']:
                    raise ValueError(f'script turn mismatch at command {seq}')
                response = dict(command=step['command'], reason=None)
                reply, obs_path = bench.dispatch(transport, out, directory, obs, obs_path, response,
                                                agent.request_bytes(obs), seq, 0, bench.audit_reply)
                if reply['step']['status'] != 'ok':
                    raise ValueError(f'command {seq} refused: {reply["step"]}')
            seq = len(recipe['commands']) + 1
            transport.send(dict(op='close', version=1, id=seq, player=0))
            bench.audit_reply(directory, transport.receive(), seq, 'closed')
            result = transport.finish(directory, [0, 1])
            problems = bench.stand.check_observation_run(directory, [0, 1])
            if problems:
                raise ValueError(f'final observation audit: {problems}')
            bench.write_json(out / 'result.json', dict(status='PASS', observation_audit='PASS', session=result))
    finally:
        if proc is not None:
            if proc.poll() is None:
                bench.stand.kill_tree(proc)
            for stream in (proc.stdin, proc.stdout):
                if stream and not stream.closed:
                    stream.close()
    return directory / 'checkpoint.c5rt'


def play_session(args, recipe, out):
    """tiny_map and owner imports use the public human client's scripted stdin path."""
    command = [sys.executable, str(ROOT / 'stand/play/play.py'), '--host', str(args.host),
               '--runtime', str(args.runtime), '--db-source', str(args.db_source),
               '--text-source', str(args.text_source), '--out', str(out), '--timeout', str(args.timeout)]
    if recipe.get('load'):
        command += ['--load', str((ROOT / recipe['load']).resolve())]
    with out.with_suffix('.log').open('wb') as log:
        result = subprocess.run(command, input=('\n'.join(recipe['stdin']) + '\n').encode(),
                                stdout=log, stderr=subprocess.STDOUT, env=environment(), timeout=args.timeout + 60)
    record = read(out / 'result.json')
    if result.returncode or record['status'] != 'PASS' or record.get('observation_audit') != 'PASS':
        raise ValueError(f'play load/script failed: {record}')
    inputs = [json.loads(row) for row in (out / 'input.jsonl').read_bytes().splitlines()]
    if record['refused_commands'] or any(r['result']['status'] == 'not_sent' for r in inputs):
        raise ValueError('script contained a refused or locally unsent command')
    return Path(record['save']['path'])


def build_state(args, name, recipe, out):
    out.mkdir(parents=True)
    save = (play_session if 'stdin' in recipe else fixture_session)(args, recipe, out / 'build')
    frozen = out / 'frozen'
    frozen.mkdir()
    load_args = argparse.Namespace(**vars(args))
    load_args.state, load_args.step = save, None
    obs, origin = probe.frozen_observation(load_args, frozen)
    check = single_decision(obs, recipe['decision'])
    check_design(name, obs)
    envelope = inspect_save(save.read_bytes())
    (out / 'state.c5rt').write_bytes(save.read_bytes())
    (out / 'observation.json').write_bytes((frozen / 'observation.json').read_bytes())
    (out / 'rendered.txt').write_bytes((frozen / 'observation.txt').read_bytes())
    meta = dict(version=1, name=name, recipe=recipe, profile=profile(args),
                single_decision=check, probe_load=origin,
                save_v1=dict(fields=envelope['fields'], numbers=envelope['numbers']),
                sources={f: digest(ROOT / f) for f in ('stand/bench/make_states.py', 'stand/bench/probe.py',
                    'stand/bench/agent.py', 'stand/bench/llm_agent.py', 'stand/bench/run_episode.py',
                    'stand/play/view.py', 'stand/play/play.py', 'stand/play/commands.py', 'stand/run.py')},
                hashes={f: digest(out / f) for f in FILES},
                sizes={f: (out / f).stat().st_size for f in FILES})
    if recipe.get('fixture'):
        meta['fixture_sha256'] = digest(ROOT / recipe['fixture'])
    bench.write_json(out / 'meta.json', meta)
    return meta


def regenerate(args, name, recipe):
    # v1 binds the absolute command-journal path. Reuse that path, preserving each complete run.
    active = WORK / 'regenerate' / name
    first, second = active.with_name(name + '-first'), active.with_name(name + '-second')
    if not re.fullmatch('[a-z][a-z0-9_]*', name):
        raise ValueError('invalid state name')
    if any(not p.resolve().is_relative_to(WORK) for p in (active, first, second)):
        raise ValueError('regeneration path escapes B4 workspace')
    if any(p.exists() for p in (active, first, second)):
        raise ValueError(f'existing regeneration artifacts for {name}; preserve them before rerunning')
    one = build_state(args, name, recipe, active)
    active.rename(first)
    two = build_state(args, name, recipe, active)
    active.rename(second)
    equality = {f: one['hashes'][f] == two['hashes'][f] for f in FILES}
    equality['meta.json'] = digest(first / 'meta.json') == digest(second / 'meta.json')
    two['repeatability'] = dict(status='PASS' if all(equality.values()) else 'FAIL', same_bytes=equality,
                                first=one['hashes'], second=two['hashes'])
    dest = args.output / name
    dest.mkdir(parents=True, exist_ok=False)
    for f in FILES:
        if two['sizes'][f] <= 1024 * 1024:
            shutil.copyfile(second / f, dest / f)
        else:
            two.setdefault('oversize', {})[f] = str(second / f)
    bench.write_json(dest / 'meta.json', two)
    return two


def owner_saves(args):
    results = []
    for index, source in enumerate(read(WORK / 'owner-copies.json'), 1):
        out = WORK / f'owner-{index}'
        row = dict(source, load='NOT RUN', audit='NOT RUN', single_decision='NOT RUN')
        try:
            copied = ROOT / source['copy']
            if digest(copied) != source['sha256']:
                raise ValueError('owner copy changed')
            recipe = dict(load=source['copy'], stdin=['quit'])
            row['load'] = 'REFUSED'
            save = play_session(args, recipe, out)
            row.update(load='PASS', audit='PASS', imported_save_sha256=digest(save))
            obs = read(out / 'sessions/episode-interactive-1/obs_initial_p0.json')
            required, pending = obs['mandatory'], needs_orders(obs)
            row.update(mandatory=required, needs_order=pending)
            row['single_decision'] = 'REFUSED'
            if required['research']:
                decision = dict(kind='research')
            elif required['production']:
                decision = dict(kind='production', city=required['production'][0])
            elif required['policy']:
                decision = dict(kind='policy')
            elif len(pending) == 1:
                decision = dict(kind='unit', unit=pending[0])
            else:
                raise ValueError('no supported single decision')
            recipe['decision'] = decision
            row['single_decision'] = single_decision(obs, decision)
            row['library'] = regenerate(args, f'owner_{index}', recipe)
        except Exception as error:
            row['blocker'] = f'{type(error).__name__}: {error}'
            if (out / 'result.json').exists():
                row['result'] = read(out / 'result.json')
        row['copy_unchanged'] = digest(ROOT / source['copy']) == source['sha256']
        results.append(row)
        bench.write_json(WORK / 'owner-results.json', results)
        print(source['copy'], row['load'], row.get('blocker', ''), flush=True)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recipes', type=Path, default=LIBRARY / 'recipes.json')
    parser.add_argument('--state', action='append', help='only named recipes; default all')
    parser.add_argument('--owner-saves', action='store_true', help='load the four hashed copies instead of fixture recipes')
    parser.add_argument('--output', type=Path, default=LIBRARY)
    parser.add_argument('--host', type=Path, default=ROOT / 'host/out/x64/civ5host64.exe')
    parser.add_argument('--runtime', type=Path, default=ROOT / 'runtime/target/debug/civ5-runtime.exe')
    parser.add_argument('--db-source', type=Path, default=ROOT / 'host/work/modded.db')
    parser.add_argument('--text-source', type=Path, default=ROOT / 'host/work/localization.db')
    parser.add_argument('--timeout', type=float, default=600)
    args = parser.parse_args(argv)
    for key in ('host', 'runtime', 'db_source', 'text_source', 'output'):
        setattr(args, key, getattr(args, key).resolve())
    if args.timeout <= 0 or not args.output.resolve().is_relative_to(ROOT):
        parser.error('positive timeout and output inside this checkout required')
    recipes = read(args.recipes)
    profile(args)
    if args.owner_saves:
        owner_saves(args)
        return 0
    results = {}
    for name in args.state or recipes:
        try:
            if recipes[name].get('skip'):
                results[name] = dict(status='SKIPPED', detail=recipes[name]['skip'])
            else:
                results[name] = regenerate(args, name, recipes[name])
        except Exception as error:
            results[name] = dict(status='BLOCKED', detail=f'{type(error).__name__}: {error}')
        bench.write_json(WORK / 'regeneration.json', results)
        print(name, results[name].get('repeatability', results[name]), flush=True)
    return 0 if all(r.get('status') == 'SKIPPED' or r.get('repeatability', {}).get('status') == 'PASS'
                    for r in results.values()) else 2


if __name__ == '__main__':
    raise SystemExit(main())
