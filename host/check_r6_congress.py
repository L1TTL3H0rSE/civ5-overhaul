"""Reproduce R5's Industrial-start Congress blocker, submit a native proposal and save."""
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
    parser.add_argument('--runtime', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--repeal', action='store_true', help='Require an observed legal repeal in a prepared native scenario')
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True)
    (out/'agent-inputs').mkdir()
    for name in ('steps.jsonl', 'latency.jsonl'): (out/name).touch()
    setup = SimpleNamespace(host=args.host, runtime=args.runtime, load=None, dll=None, game=None,
        fixture='tiny_map.lua', db_source=str(ROOT/'host/work/modded.db'),
        text_source=str(ROOT/'host/work/localization.db'), timeout=3600)
    directory, cmd, native = play.prepare(setup, out)
    assert native
    report = dict(status='PARTIAL', setup='ICvPreGame1::setEra(ERA_INDUSTRIAL)', command=cmd)
    with (out/'host.log').open('wb') as log:
        proc = subprocess.Popen(cmd, cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
            env=dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='1'))
        transport = bench.Transport(proc, 3600)
        reply = transport.receive(); seq = 0
        path = bench.audit_reply(directory, reply, 0, 'ready'); obs = reply['observation']
        start = obs['turn']

        def action(kind, unit=-1, **params):
            nonlocal seq, obs, path
            seq += 1
            response = dict(command=dict(type=kind, unit=unit, params=params), reason=None)
            ack, path = bench.dispatch(transport, out, directory, obs, path, response,
                agent.request_bytes(obs), seq, 0, bench.audit_reply)
            assert ack['step']['status'] == 'ok', ack['step']
            obs = ack['observation']
            print(seq, obs['turn'], kind, params, flush=True)
            report.update(turn=obs['turn'], steps=seq)
            (out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')

        settler = next(u for u in obs['own']['units'] if u['type']=='UNIT_SETTLER')
        action('found', settler['id'])
        city = obs['own']['cities'][0]; xy = dict(x=city['x'], y=city['y'])
        options = obs['choices']['production'][0]
        assert 'PROJECT_PUBLIC_WORKS' in options['projects']
        action('project', **xy, project='PROJECT_PUBLIC_WORKS')
        assert obs['own']['economy']['players'][0]['cities'][0]['production']['type']=='PROJECT_PUBLIC_WORKS'
        report['project'] = 'PASS'
        ranged = next((s for s in ('UNIT_EXPLORER', 'UNIT_GATLINGGUN', 'UNIT_CROSSBOWMAN', 'UNIT_COMPOSITE_BOWMAN', 'UNIT_ARCHER', 'UNIT_INCAN_SLINGER') if s in options['units']), None)
        assert ranged, options
        action('train', **xy, unit_type=ranged)
        while obs['turn'] < start + 30:
            if obs['mandatory']['blocking_type'] == 20:
                report['congress'] = obs
                league = obs['choices']['congress'][0]
                legal = league['options']; assert legal, 'No legal native proposals'
                # NONE resolutions have no choice list in the getter but remain legal proposals in the real UI.
                option = next(o for o in legal if (not o['enact'] if args.repeal else o['enact'] and o['choice']==-1))
                report['selected'] = option
                if args.repeal: action('league_repeal', resolution=option['id'])
                else: action('league_enact', resolution=option['id'], choice=option['choice'])
                assert obs['choices']['congress'][0]['remaining'] == league['remaining'] - 1
                report['after_proposal'] = obs
                assert obs['mandatory']['blocking_type'] != 20
                for unit in list(obs['own']['units']):
                    if unit['moves'] > 0:
                        action('skip', unit['id']); break
                report.update(status='PASS'); break
            legal = [(row['unit'], p) for row in obs['choices']['promotions'] for p in row['promotions']
                     if p not in ('PROMOTION_SHOCK_1', 'PROMOTION_DRILL_1', 'PROMOTION_INSTA_HEAL')]
            if legal:
                report.update(status='PASS', promotion_ready=dict(unit=legal[0][0], promotion=legal[0][1])); break
            choices = obs['choices']; e = obs['own']['economy']['players'][0]
            if obs['mandatory']['research']: action('research', tech=min(choices['research'])); continue
            if obs['mandatory']['policy']:
                if choices['policies']: action('policy', policy=min(choices['policies'])); continue
                if choices['policy_branches']: action('policy_branch', branch=min(choices['policy_branches'])); continue
            if obs['mandatory']['production']:
                action('process', **xy, process=min(choices['production'][0]['processes'])); continue
            for unit in list(obs['own']['units']):
                if unit['moves']>0: action('skip', unit['id'])
            action('end_turn')
        assert report.get('after_proposal') and report['status']=='PASS', report
        transport.send(dict(op='close', version=1, id=seq+1, player=0))
        bench.audit_reply(directory, transport.receive(), seq+1, 'closed')
        report.update(session=transport.finish(directory, [0,1]), audit='PASS',
            directory=str(directory), save=bench.stand.file_info(directory/'checkpoint.c5rt'))
        (out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
