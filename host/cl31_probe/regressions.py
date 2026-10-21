"""One native slot, prepared inputs. CL30 (RG1 runner on cl27): all 159 rows except cl2 in CL27's order, CL26's 13 PASS rows and
then CL27's 11 PASS rows last. CL27: CL26's order without CL26's PASS rows. CL26 order (decision 158; cheapest first inside each tier): CL25's interrupted row
(trade-embassy-duplicate), then the rows not run since CL21 or earlier (rows that passed in an earlier stage first), then
the PASS rows of CL22, CL23, CL24 and CL25 (oldest PASS first). All 159 rows except cl2 are queued."""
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
cl19=cl3.read(ROOT/'stand/evidence/cl19-resume-stream.json')['regressions']['rows']
cl19_pass={r['name'] for r in cl19 if r['status']=='PASS'};cl19_not_run={r['name'] for r in cl19 if r['status']=='NOT RUN'}
assert len(cl19)==160 and len(cl19_pass)==49 and len(cl19_not_run)==111
cl20=cl3.read(ROOT/'stand/evidence/cl20-m3-m4.json')['regressions']['rows']
cl20_pass={r['name'] for r in cl20 if r['status']=='PASS'};cl20_not_run={r['name'] for r in cl20 if r['status']=='NOT RUN'}
assert len(cl20)==160 and len(cl20_pass)==43 and len(cl20_not_run)==117
cl21=cl3.read(ROOT/'stand/evidence/cl21-engine-requests.json')['regressions']['rows']
cl21_pass={r['name'] for r in cl21 if r['status']=='PASS'};cl21_not_run={r['name'] for r in cl21 if r['status']=='NOT RUN'}
assert len(cl21)==160 and len(cl21_pass)==32 and len(cl21_not_run)==128
cl22=cl3.read(ROOT/'stand/evidence/cl22-leader-reply.json')['regressions']['rows']
cl22_pass={r['name'] for r in cl22 if r['status']=='PASS'};cl22_not_run={r['name'] for r in cl22 if r['status']=='NOT RUN'}
assert len(cl22)==160 and len(cl22_pass)==52 and len(cl22_not_run)==108
cl23=cl3.read(ROOT/'stand/evidence/cl23-repeat-turnyear.json')['regressions']['rows']
cl23_pass={r['name'] for r in cl23 if r['status']=='PASS'};cl23_not_run={r['name'] for r in cl23 if r['status']=='NOT RUN'}
assert len(cl23)==160 and len(cl23_pass)==29 and len(cl23_not_run)==131 and cl22_pass<=cl23_not_run
cl24=cl3.read(ROOT/'stand/evidence/cl24-techtree-requests.json')['regressions']['rows']
cl24_pass={r['name'] for r in cl24 if r['status']=='PASS'};cl24_not_run={r['name'] for r in cl24 if r['status']=='NOT RUN'}
assert len(cl24)==160 and len(cl24_pass)==9 and len(cl24_not_run)==151
cl25=cl3.read(ROOT/'stand/evidence/cl25-moves-snapshot.json')['regressions']['rows']
cl25_pass={r['name'] for r in cl25 if r['status']=='PASS'};cl25_fail={r['name'] for r in cl25 if r['status']=='FAIL'}
assert len(cl25)==160 and cl25_pass=={'trade-edit-full','trade-embassy'} and cl25_fail=={'trade-embassy-duplicate'}
recent_pass=cl22_pass|cl23_pass|cl24_pass|cl25_pass
cl26=cl3.read(ROOT/'stand/evidence/cl26-regressions-techpanel.json')['regressions']['rows']
cl26_pass={r['name'] for r in cl26 if r['status']=='PASS'}
assert len(cl26)==160 and len(cl26_pass)==13
cl27=cl3.read(ROOT/'stand/evidence/cl27-regressions-reload-techpanel.json')['regressions']['rows']
cl27_pass={r['name'] for r in cl27 if r['status']=='PASS'}
assert len(cl27)==160 and len(cl27_pass)==11 and not cl26_pass&cl27_pass


def tasks(bundle,out,original):
    rows=previous.tasks(bundle,out,original)
    assert {r['name'] for r in rows}=={r['name'] for r in prior}
    for row in rows:
        row['argv']=[a.replace('host/cl10_probe/inherited.py','host/cl31_probe/inherited.py') for a in row['argv']]
        if row['name'] in ('cl8-pending','cl8-original-handlers','cl8-ai-progress','cl8-refusals'):
            row['argv']+=['--cl11','--cl12']
        # CL30 (decision 170 (b)): trade-gift takes its pending copy/audit and legal query only at the deal decision and
        # audits boundaries only after those turns and the last one (the persistence check reads the final state).
        if row['name']=='trade-gift':row['argv']+=['--evidence-at-decisions']
    return rows


def priority(row):
    name=row['name']
    # CL26: the interrupted row, the rows not run since CL21 or earlier (earlier-stage PASS first), then CL22..CL25 PASS rows.
    if name in cl25_fail:tier=0
    elif name not in recent_pass:
        tier=1 if name in passed|cl14_pass|cl15_pass|cl16_pass|cl17_pass|cl18_pass|cl19_pass|cl20_pass|cl21_pass else 2
    else:tier=3 if name in cl22_pass else 4 if name in cl23_pass else 5 if name in cl24_pass else 6
    # CL30: rows that passed in CL26 or CL27 go last (CL27's batch was the most recent).
    if name in cl27_pass:tier=8
    elif name in cl26_pass:tier=7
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
        # CL30: every row but cl2 (the RG1 runner passes --only per row).
        if '--only' not in sys.argv:sys.argv+=['--only',*[r['name'] for r in prior if r['name']!='cl2']]
        raise SystemExit(ledger.main())
