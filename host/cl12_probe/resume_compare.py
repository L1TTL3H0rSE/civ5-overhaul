"""Compare retained raw boundaries and native button/event counts, not just observations."""
import argparse
from collections import Counter
from common import WORK,cl3,configure


def counts(path):
    result=Counter()
    for line in path.read_text().splitlines():
        row=__import__('json').loads(line)
        if row.get('symbol')=='r1.library_calls':result.update(row['args']['counts'])
        elif row.get('event')=='call':result[row['symbol']]+=1
    return {k:result[k] for k in ('engine.sendTurnComplete','ui.setInterfaceMode',
        'ui.PublishActivePlayerTurnEnd','ui.PublishActivePlayerTurnStart')}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ordinary',required=True);parser.add_argument('--frames',required=True)
    parser.add_argument('--name',required=True);args=parser.parse_args();configure()
    ordinary=WORK/args.ordinary;frames=WORK/args.frames
    a=cl3.read(ordinary/'run.json');b=cl3.read(frames/'run.json')
    assert a['status']==b['status']=='PASS' and not a['frames_only'] and b['frames_only']
    assert a['input']==b['input'] and a['spy_fixture']==b['spy_fixture']
    rows=[]
    for scope in ('core','host'):
        for path in sorted((frames/scope).glob('state_*.bin')):
            other=ordinary/scope/path.name
            assert other.is_file(),other
            left,right=cl3.info(other),cl3.info(path)
            assert left['sha256']==right['sha256'],path.name
            rows.append(dict(scope=scope,ordinary=left,frames_only=right,bytes_equal=True))
    cl3.write(WORK/(args.name+'.json'),dict(status='PASS',ordinary=cl3.info(ordinary/'run.json'),
        frames_only=cl3.info(frames/'run.json'),raw_boundaries=rows,
        native_counts={scope:dict(ordinary=counts(ordinary/scope/'calls.jsonl'),frames_only=counts(frames/scope/'calls.jsonl'))
            for scope in ('core','host')},
        qualification='Owner Post-turn T128 only: identical serialized continuation and native turn events, not identical adapter traces or a general mid-turn auto-end policy'))


if __name__=='__main__':main()
