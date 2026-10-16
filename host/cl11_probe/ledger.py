"""Freeze final native source identities, then verify sequential regression receipts."""
import argparse
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure
from host.cl8_probe import ledger
from host.cl10_probe.regressions import result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze',action='store_true')
    parser.add_argument('--batch',type=Path,action='append')
    parser.add_argument('--name',default='final-ledger-v2')
    args=parser.parse_args();configure()
    manifest=WORK/'final-source-manifest-v2.json'
    if args.freeze:
        assert not manifest.exists()
        receipt=WORK/'opinion-build-02.json';build=cl3.read(receipt)
        assert build['status']=='PASS'
        assert all(cl3.info(r['path'])==r for r in build['sources']+build['binaries'])
        cl3.write(manifest,dict(status='PASS',sources=build['sources'],binaries=build['binaries'],
            last_build=cl3.info(receipt),scope='Final native sources and binaries; each ledger row separately checks all declared inputs before and after'))
        print('PASS final native source manifest')
        return
    assert args.batch
    ledger.result=result
    report=ledger.combine([p.resolve() for p in args.batch],manifest)
    prior=cl3.read(ROOT/'stand/evidence/cl10-pending-reads.json')['regressions']['rows']
    first={r['name'] for r in prior if r['status']=='NOT RUN'}
    assert len(first)==87
    for path in args.batch:
        batch=cl3.read(path)
        names=[r['name'] for r in batch['results']]
        assert all(n in first for n in names[:87]), 'Prior NOT RUN rows must lead admission'
        for raw in batch['results']:
            row=next(r for r in report['results'] if r['name']==raw['name'])
            if (row['status']=='NOT RUN' and not row.get('attempts') and 'started_utc' not in raw
                and raw.get('reason') not in (None,'Not admitted yet','Outside this explicitly selected native batch')):
                row['reason']=raw['reason']
            if raw.get('missing_inputs'):
                row['missing_inputs']=raw['missing_inputs']
                if row['status']=='NOT RUN':
                    row['reason']='Missing prepared inputs: '+', '.join(raw['missing_inputs'])
                    if row['name']=='cl2':
                        row['reason']+='; frozen CL2 copier also lacks the required second-load disk admission'
    report['prior_not_run']=dict(total=87,counts={
        status:sum(r['name'] in first and r['status']==status for r in report['results'])
        for status in ('PASS','FAIL','NOT RUN')})
    target=WORK/(args.name+'.json');assert not target.exists()
    cl3.write(target,report)
    print(report['status'],report['counts'],'verified artifacts',report['verified_artifact_count'])


if __name__=='__main__':main()
