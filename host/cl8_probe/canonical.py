"""Byte comparison with the retained CL5 canonical journal slice at first R129."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attached',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();attached=args.attached.resolve();out=args.out.resolve()
    assert (ROOT/'host/work/cl8').resolve() in attached.parents
    assert (ROOT/'host/work/cl8').resolve() in out.parents and not out.exists()
    canonical=Path('D:/civ5-cl5-20261011/work/guarded-canonical/core')
    run=cl3.read(attached/'run.json');assert run['status']=='PASS'
    names=set(run['host']['all_journal_identities'])-{'calls.jsonl','core_requests.jsonl'}
    report=dict(status='RUNNING',attached=cl3.info(attached/'run.json'),journals=[],
        boundary='Before the first R129 human command: turn<129; production_refunds includes the native R129 turn-start refund. Undated mod_queries can only be checked as an exact prefix of the longer canonical run. The fresh standalone replay separately compares its entire file. Raw retained lines are unchanged; no hash normalization.')
    for name in sorted(names):
        source=canonical/name; data=source.read_bytes(); before=cl3.info(source)
        current=attached/'core'/name; actual=current.read_bytes()
        if name=='mod_queries.jsonl': expected=data[:len(actual)]
        else:
            ceiling=130 if name=='production_refunds.jsonl' else 129
            expected=b''.join(line for line in data.splitlines(keepends=True) if json.loads(line)['turn']<ceiling)
        assert actual==expected,name
        assert data.startswith(actual),name
        assert cl3.info(source)==before
        report['journals'].append(dict(name=name,status='PASS',attached=cl3.info(current),canonical=before,
            scope='undated exact prefix only' if name=='mod_queries.jsonl' else 'dated R129 boundary',
            canonical_boundary_bytes=len(expected),canonical_boundary_sha256=hashlib.sha256(expected).hexdigest(),bytes_equal=True))
    left=attached/'core/obs_step_3_p0.json';right=canonical/'obs_step_3_p0.json'
    assert left.read_bytes()==right.read_bytes()
    report['observation']=dict(left=cl3.info(left),right=cl3.info(right),bytes_equal=True)
    report['status']='PASS';cl3.write(out,report)
    print('PASS',len(report['journals']),'CL5 canonical journals and R129 observation',flush=True)


if __name__=='__main__': main()
