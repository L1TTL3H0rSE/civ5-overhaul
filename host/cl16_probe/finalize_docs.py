"""Fill the CL14 regression/status placeholders from the verified ledger (docs only)."""
import json
import sys
from pathlib import Path
from common import ROOT,WORK

ledger=json.loads((WORK/sys.argv[1]).read_text())
status=sys.argv[2]
c=ledger['counts'];p13=ledger['cl13_prior_pass']['counts'];n13=ledger['cl13_prior_not_run']['counts']
fails=[r['name'] for r in ledger['results'] if r['status']=='FAIL']
text=(f"Regressions on the final bundle (one native slot): **{c['PASS']} PASS / {c['FAIL']} FAIL / {c['NOT RUN']} NOT RUN**"
      f" (CL13's 66 PASS rows: {p13['PASS']} PASS, {p13['FAIL']} FAIL, {p13['NOT RUN']} NOT RUN; CL13's 94 NOT RUN rows:"
      f" {n13['PASS']} PASS, {n13['FAIL']} FAIL, {n13['NOT RUN']} NOT RUN)"
      +(f"; FAIL: {', '.join(fails)}" if fails else '')+'.')
for name in ('host/REPORT.md','HANDOFF.md'):
    path=ROOT/name;data=path.read_bytes().decode('utf-8')
    data=data.replace('REGRESSIONS_PLACEHOLDER',text).replace('STATUS_PLACEHOLDER',status)
    path.write_bytes(data.encode('utf-8'))
print(text)
