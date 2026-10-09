"""Real x64 action qualification using player observations and the shared Rust/audit path."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stand.play import play
from stand.bench import agent, run_episode as bench


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--turns', type=int, default=120)
    parser.add_argument('--load')
    parser.add_argument('--runtime', default=str(ROOT / 'runtime/target/debug/civ5-runtime.exe'))
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True)
    (out / 'agent-inputs').mkdir()
    for name in ('steps.jsonl', 'latency.jsonl'): (out / name).touch()
    setup = SimpleNamespace(host=args.host, load=args.load, dll=None, game=None, fixture='tiny_map.lua',
        db_source=str(ROOT / 'host/work/modded.db'), text_source=str(ROOT / 'host/work/localization.db'),
        runtime=args.runtime, timeout=7200)
    directory, cmd, native = play.prepare(setup, out)
    assert native
    log = (out / 'host.log').open('wb')
    proc = subprocess.Popen(cmd, cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
        env=dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='1'))
    transport = bench.Transport(proc, 7200)
    reply = transport.receive(); seq = 0
    obs_path = bench.audit_reply(directory, reply, 0, 'ready'); obs = reply['observation']
    exercised, refused = set(), set()
    report = dict(status='PARTIAL', commands=cmd, directory=str(directory))

    def action(kind, unit=-1, **params):
        nonlocal seq, obs, obs_path
        before = obs
        seq += 1
        response = dict(command=dict(type=kind, unit=unit, params=params), reason=None)
        ack, path = bench.dispatch(transport, out, directory, obs, obs_path, response, agent.request_bytes(obs), seq, 0, bench.audit_reply)
        status = ack['step']['status']
        (exercised if status == 'ok' else refused).add(kind)
        obs, obs_path = ack['observation'], path
        if status == 'rejected': assert before == obs
        report.update(turn=obs['turn'], exercised=sorted(exercised), refused=sorted(refused), steps=seq)
        (out / 'checks.json').write_text(json.dumps(report, indent=2)+'\n')
        print(seq, obs['turn'], kind, params, status, flush=True)
        return status

    try:
        if not obs['own']['cities']:
            settler = next(u for u in obs['own']['units'] if u['type'] == 'UNIT_SETTLER')
            assert action('found', settler['id']) == 'ok'
        city = obs['own']['cities'][0]
        xy = dict(x=city['x'], y=city['y'])
        for kind, params in ([] if args.load else [('policy', dict(policy='POLICY_LEGALISM')), ('project', dict(xy, project='PROJECT_APOLLO_PROGRAM')),
                             ('process', dict(xy, process='PROCESS_RESEARCH')), ('research', dict(tech='TECH_ROBOTICS'))]):
            assert action(kind, **params) == 'rejected'
        priorities = ['TECH_POTTERY', 'TECH_MINING', 'TECH_TRAPPING', 'TECH_THE_WHEEL', 'TECH_ANIMAL_HUSBANDRY',
            'TECH_CALENDAR', 'TECH_MASONRY', 'TECH_ARCHERY', 'TECH_BRONZE_WORKING', 'TECH_MATHEMATICS',
            'TECH_CONSTRUCTION', 'TECH_IRON_WORKING', 'TECH_ENGINEERING']
        attempts = set()
        while obs['turn'] < args.turns:
            if (out / 'stop').exists(): break
            e = obs['own']['economy']['players'][0]
            choices = obs['choices']; production = e['cities'][0]['production']
            options = choices['production'][0]
            if choices['policies'] and 'policy' not in exercised:
                action('policy', policy=sorted(choices['policies'])[0]); continue
            if choices['policy_branches'] and not e['policies']['owned']:
                branch = 'POLICY_BRANCH_TRADITION' if 'POLICY_BRANCH_TRADITION' in choices['policy_branches'] else min(choices['policy_branches'])
                action('policy_branch', branch=branch); continue
            if obs['mandatory']['policy']:
                if choices['policies']: action('policy', policy=min(choices['policies'])); continue
                if choices['policy_branches']: action('policy_branch', branch=min(choices['policy_branches'])); continue
            for row in choices['promotions']:
                available = sorted(set(row['promotions']) - {'PROMOTION_SHOCK_1', 'PROMOTION_DRILL_1', 'PROMOTION_INSTA_HEAL'})
                if available:
                    action('promotion', row['unit'], promotion=available[0]); break
            else:
                if e['research']['id'] == -1 and choices['research']:
                    tech = next((t for t in priorities if t in choices['research']), min(choices['research']))
                    action('research', tech=tech); continue
                if options['projects'] and 'project' not in exercised:
                    action('project', **xy, project=min(options['projects'])); continue
                if 'PROCESS_FOOD' in options['processes'] and 'process' not in exercised:
                    action('process', **xy, process='PROCESS_FOOD'); continue
                ranged = [u for u in obs['own']['units'] if u['type'] in ('UNIT_INCAN_SLINGER', 'UNIT_ARCHER', 'UNIT_COMPOSITE_BOWMAN')]
                if not ranged and production['type'] != 'UNIT_INCAN_SLINGER' and 'UNIT_INCAN_SLINGER' in options['units']:
                    action('train', **xy, unit_type='UNIT_INCAN_SLINGER'); continue
                if production['kind'] in ('none', 'process'):
                    wanted = next((b for b in ('BUILDING_MONUMENT', 'BUILDING_SHRINE', 'BUILDING_GRANARY', 'BUILDING_LIBRARY') if b in options['buildings']), None)
                    if wanted: action('production', **xy, building=wanted); continue
                    if production['kind'] == 'none':
                        action('train', **xy, unit_type='UNIT_WARRIOR'); continue
                attacked = False
                for unit in ranged:
                    if unit['moves'] <= 0: continue
                    for target in obs['visible_units']:
                        key = (obs['turn'], unit['id'], target['owner'], target['id'])
                        if key in attempts or target['owner'] is None: continue
                        if not any(c['player'] == target['owner'] and c['at_war'] for c in obs['contacts']): continue
                        if abs(unit['x']-target['x']) > 2 or abs(unit['y']-target['y']) > 2: continue
                        attempts.add(key)
                        action('ranged_attack', unit['id'], x=target['x'], y=target['y'], target_player=target['owner'], target_unit=target['id'])
                        attacked = True; break
                    if attacked: break
                if attacked: continue
                if 'ranged_attack' not in exercised:
                    positioned = False
                    for unit in ranged:
                        if unit['moves'] <= 0 or (unit['x'], unit['y']) == (4,4): continue
                        destination = dict(x=4, y=3 if (unit['x'], unit['y']) == (3,3) else 4)
                        key = (obs['turn'], unit['id'], 'move', destination['x'], destination['y'])
                        occupied = obs['own']['units'] + obs['visible_units']
                        if key not in attempts and agent.adjacent(unit, destination) and not any((u['x'],u['y']) == (destination['x'],destination['y']) for u in occupied):
                            attempts.add(key); action('move', unit['id'], **destination); positioned = True; break
                    if positioned: continue
                if {'policy', 'project', 'process', 'promotion', 'ranged_attack'} <= exercised:
                    report['status'] = 'PASS'; break
                for unit in list(obs['own']['units']):
                    if unit['moves'] > 0: assert action('skip', unit['id']) == 'ok'
                assert action('end_turn') == 'ok'
        transport.send(dict(op='close', version=1, id=seq+1, player=0))
        bench.audit_reply(directory, transport.receive(), seq+1, 'closed')
        report.update(session=transport.finish(directory, [0,1]), audit='PASS', turn=obs['turn'],
                      exercised=sorted(exercised), refused=sorted(refused), save=bench.stand.file_info(directory/'checkpoint.c5rt'))
    except Exception as error:
        report['error'] = str(error)
        if proc.poll() is None:
            try:
                transport.send(dict(op='close', version=1, id=seq+1, player=0))
                report['close'] = transport.receive()
            except Exception as close_error: report['close_error'] = str(close_error)
        raise
    finally:
        (out / 'checks.json').write_text(json.dumps(report, indent=2)+'\n')
        log.close()
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
