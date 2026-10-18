"""One native slot, prepared inputs. CL16 order (cheapest first inside each tier): CL14's 20 PASS rows
that CL15 never reached, then CL15's 48 PASS rows, then the NOT RUN remainder."""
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


def tasks(bundle,out,original):
    rows=previous.tasks(bundle,out,original)
    assert {r['name'] for r in rows}=={r['name'] for r in prior}
    for row in rows:
        row['argv']=[a.replace('host/cl10_probe/inherited.py','host/cl16_probe/inherited.py') for a in row['argv']]
        if row['name'] in ('cl8-pending','cl8-original-handlers','cl8-ai-progress','cl8-refusals'):
            row['argv']+=['--cl11','--cl12']
    return rows


def priority(row):
    name=row['name']
    tier=0 if name in cl14_pass else 1 if name in cl15_pass else 2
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
