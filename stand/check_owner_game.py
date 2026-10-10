"""Strict R11 repeat/reload comparisons; raw evidence stays in the run junction."""
import argparse
import json
from pathlib import Path
import sys

sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parent)]
from stand import pins, snapdiff, run as stand
from stand.owner_game import write


def compare(left, right, reload=False):
    assert left.resolve()!=right.resolve(), 'two different fresh run directories required'
    a=json.loads((left/'measurement.json').read_text(encoding='utf-8'))
    b=json.loads((right/'measurement.json').read_text(encoding='utf-8'))
    assert a['status']==b['status']=='PASS', 'both executions must pass first'
    assert a['session']['host_pid']!=b['session']['host_pid'], 'two recorded native process IDs required'
    for report in (a,b):
        if 'run_dir' not in report: raise AssertionError('missing native run directory')
        directory=Path(report['run_dir'])
        result=json.loads((directory/'result.json').read_text(encoding='utf-8'))
        commands=[json.loads(line) for line in (directory/'commands.jsonl').read_text(encoding='utf-8').splitlines()]
        verdict,reasons=stand.judge(result,report['session']['host_exit_code'],False,'load',
                                   actions=commands,run_dir=str(directory))
        assert verdict=='PASS' and not result.get('unsupported_calls'), f'native stage check: {verdict} {reasons}'
        with (directory/'calls.jsonl').open(encoding='utf-8') as calls:
            for line in calls:
                assert '"event":"unsupported"' not in line, 'unsupported native callback in journal'
    aa={r['turn']:r for r in a['turns']}; bb={r['turn']:r for r in b['turns']}
    turns=sorted(bb) if reload else sorted(aa)
    assert (set(bb)<=set(aa) if reload else set(aa)==set(bb)), 'turn coverage differs'
    rows=[]
    for turn in turns:
        x,y=aa[turn],bb[turn]
        assert set(x['paths'])==set(y['paths'])==set(pins.PATHS), 'nine PATHS required'
        sx=json.loads(Path(x['snapshot']['path']).read_text(encoding='utf-8'))
        sy=json.loads(Path(y['snapshot']['path']).read_text(encoding='utf-8'))
        assert all(snapdiff.get_path(s,p) is not snapdiff.MISSING and snapdiff.get_path(s,p) is not None
                   for s in (sx,sy) for p in pins.PATHS), 'missing semantic PATH'
        mismatches=[p for p in pins.PATHS if snapdiff.get_path(sx,p)!=snapdiff.get_path(sy,p)]
        assert not mismatches, f'T{turn}: {mismatches}'
        if not reload:
            assert x['journal_prefixes']==y['journal_prefixes'], f'T{turn}: journal prefix differs'
        rows.append(dict(turn=turn,paths=x['paths'],journal_prefixes='not comparable across load' if reload else x['journal_prefixes']))
    journals={}
    if not reload:
        aj={k:v for k,v in a['journals'].items() if k!='protocol.jsonl'}
        bj={k:v for k,v in b['journals'].items() if k!='protocol.jsonl'}
        assert set(aj)==set(bj), 'journal set differs'
        for name,x in aj.items():
            y=bj[name]
            assert (x['sha256'],x['size'])==(y['sha256'],y['size']), f'{name}: bytes differ'
            journals[name]=dict(bytes=x['size'],sha256=x['sha256'])
    return dict(status='PASS',left=str(left),right=str(right),pids=[a['session']['host_pid'],b['session']['host_pid']],reload=reload,turns=rows,journals=journals,
                limits=['protocol.jsonl contains process PIDs and is not claimed byte-identical',
                        'Reload checks exact nine PATHS; initialization and command sequence differ across a load.'] if reload else
                       ['protocol.jsonl contains process PIDs and is not claimed byte-identical'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left',type=Path);p.add_argument('right',type=Path)
    p.add_argument('--reload',action='store_true');p.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    try: result=compare(a.left,a.right,a.reload)
    except (AssertionError,KeyError,ValueError,OSError) as error:
        result=dict(status='FAIL',left=str(a.left),right=str(a.right),reload=a.reload,error=str(error))
    write(a.output,result);print(result['status'],result.get('error',''))
    return 0 if result['status']=='PASS' else 1


if __name__=='__main__':sys.exit(main())
