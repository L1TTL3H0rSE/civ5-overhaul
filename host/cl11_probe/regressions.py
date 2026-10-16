"""Final CL11 ledger: all 87 prior NOT RUN rows first, one native slot."""
import argparse
import json
import sys
from common import ROOT,BUNDLE,WORK,cl3,configure
from host.cl10_probe import regressions as previous

ledger=previous.ledger
prior=cl3.read(ROOT/'stand/evidence/cl10-pending-reads.json')['regressions']['rows']
not_run={r['name'] for r in prior if r['status']=='NOT RUN'}
assert len(prior)==160 and len(not_run)==87


def tasks(bundle,out,original):
    rows=previous.tasks(bundle,out,original)
    assert {r['name'] for r in rows}=={r['name'] for r in prior}
    for row in rows:
        row['argv']=[a.replace('host/cl10_probe/inherited.py','host/cl11_probe/inherited.py') for a in row['argv']]
        if row['name'] in ('cl8-pending','cl8-original-handlers','cl8-ai-progress','cl8-refusals'):
            row['argv']+=['--cl11']
    return rows


def priority(row):
    return (0 if row['name'] in not_run else 1,previous.priority(row))


def main():
    configure()
    ledger.tasks=tasks;ledger.inputs=previous.inputs;ledger.priority=priority;ledger.result=previous.result
    # Frozen CL2 fails inherited per-load disk admission, so remains explicitly NOT RUN.
    if '--only' not in sys.argv:
        sys.argv+=['--only',*[r['name'] for r in prior if r['name']!='cl2']]
    return ledger.main()


if __name__=='__main__':raise SystemExit(main())
