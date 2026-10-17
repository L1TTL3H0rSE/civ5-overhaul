"""Freeze the priority selection before launching the one-slot regression ledger."""
import os
import argparse
from pathlib import Path
import subprocess
import sys
from common import ROOT,WORK,cl3,configure


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',default='cl12-final-01')
    parser.add_argument('--completed-batch',type=Path)
    args=parser.parse_args();assert args.name.replace('-','').isalnum()
    configure();prior=cl3.read(ROOT/'stand/evidence/cl11-case-opinion.json')['regressions']['rows']
    names=[r['name'] for r in prior if r['status']=='PASS'];assert len(names)==78
    preserved=[]
    if args.completed_batch:
        from host.cl8_probe import ledger
        from host.cl10_probe.regressions import result
        ledger.result=result
        checked=ledger.combine([args.completed_batch.resolve()],WORK/'final-source-manifest.json')
        preserved=[r['name'] for r in checked['results'] if r['status']=='PASS']
        names=[name for name in names if name not in preserved]
    target=ROOT/'host/work/cl8'/args.name
    command=[sys.executable,'-B',str(ROOT/'host/cl12_probe/regressions.py'),
        '--out',str(target),'--workers','1','--deadline-utc','2026-10-17T10:20:00+00:00',
        '--bundle',str(ROOT/'host/out/cl12'),'--only',*names]
    receipt=WORK/('regression-priority.json' if args.name=='cl12-final-01' else args.name+'-priority.json')
    assert not receipt.exists()
    cl3.write(receipt,dict(command=command,prior_pass=names,preserved_final_bundle_pass=preserved,
        reason='Preserve the 78 accepted CL11 rows first within the five-hour task; other named rows stay NOT RUN unless separately admitted'))
    env=dict(os.environ,CIV5_CL12_BUNDLE=str(ROOT/'host/out/cl12'))
    child=subprocess.run(command,cwd=ROOT,env=env)
    report=cl3.read(target/'summary.json')
    print('QUEUE COMPLETE',child.returncode,report['counts'],flush=True)


if __name__=='__main__':main()
