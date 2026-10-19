"""One native slot, prepared inputs. CL19 order (cheapest first inside each tier): the 110 rows CL18 did not run
(rows that passed in an earlier stage first), then CL18's 50 PASS rows."""
import argparse
import sys
from common import ROOT,WORK,BUNDLE,cl3,configure
from host.cl10_probe import regressions as previous

ledger=previous.ledger
prior=cl3.read(ROOT/'stand/evidence/cl13-response-window.json')['regressions']['rows']
passed={r['name'] for r in prior if r['status']=='PASS'}
assert len(prior)==160 and len(passed)==66
cl14=cl3.read(ROOT/'stand/evidence/cl14-refuse-chain.json')['regressions']['rows']
cl14_pass={r['name'] for r in cl14 if r['status']=='PASS'}
harness={r['name'] for r in cl14 if r['reason'].startswith('Harness bundle-path')}
assert len(cl14_pass)==20 and len(harness)==15
cl15=cl3.read(ROOT/'stand/evidence/cl15-r129-chains.json')['regressions']['rows']
cl15_pass={r['name'] for r in cl15 if r['status']=='PASS'}
assert len(cl15_pass)==48 and not cl14_pass&cl15_pass
cl16=cl3.read(ROOT/'stand/evidence/cl16-r129-window.json')['regressions']['rows']
cl16_pass={r['name'] for r in cl16 if r['status']=='PASS'}
assert len(cl16)==160 and len(cl16_pass)==47
cl17=cl3.read(ROOT/'stand/evidence/cl17-cityview-list.json')['regressions']['rows']
cl17_pass={r['name'] for r in cl17 if r['status']=='PASS'};cl17_fail={r['name'] for r in cl17 if r['status']=='FAIL'}
assert len(cl17)==160 and len(cl17_pass)==64 and len(cl17_fail)==3
cl18=cl3.read(ROOT/'stand/evidence/cl18-resume-callbacks.json')['regressions']['rows']
cl18_pass={r['name'] for r in cl18 if r['status']=='PASS'};cl18_not_run={r['name'] for r in cl18 if r['status']=='NOT RUN'}
assert len(cl18)==160 and len(cl18_pass)==50 and len(cl18_not_run)==110


def tasks(bundle,out,original):
    rows=previous.tasks(bundle,out,original)
    assert {r['name'] for r in rows}=={r['name'] for r in prior}
    for row in rows:
        row['argv']=[a.replace('host/cl10_probe/inherited.py','host/cl19_probe/inherited.py') for a in row['argv']]
        if row['name'] in ('cl8-pending','cl8-original-handlers','cl8-ai-progress','cl8-refusals'):
            row['argv']+=['--cl11','--cl12']
    return rows


def priority(row):
    name=row['name']
    # CL18 not run first (earlier-stage PASS first); CL18's PASS rows last.
    tier=2 if name in cl18_pass else 0 if name in passed|cl14_pass|cl15_pass|cl16_pass|cl17_pass else 1
    return (tier,previous.priority(row),name)


if __name__=='__main__':
    configure()
    ledger.tasks=tasks;ledger.inputs=previous.inputs;ledger.priority=priority;ledger.result=previous.result
    if '--preflight' in sys.argv:
        rows=tasks(BUNDLE,WORK,cl3.read(ROOT/'host/work/cl8/r12-integration-tasks.json'))
        result=[dict(name=r['name'],prior_pass=r['name'] in passed,
            inputs=[str(p) for p in previous.inputs(r)],missing=ledger.missing_inputs(previous.inputs(r))) for r in rows]
        cl3.write(WORK/'regression-preflight.json',result)
        print('Rows',len(result),'missing inputs',sum(bool(r['missing']) for r in result),
            'prior PASS missing',sum(bool(r['missing']) and r['prior_pass'] for r in result))
    else:
        if '--only' not in sys.argv:sys.argv+=['--only',*[r['name'] for r in prior if r['name']!='cl2']]
        raise SystemExit(ledger.main())
