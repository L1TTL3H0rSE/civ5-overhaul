"""Assemble the bounded CL26 evidence index: regressions (two batches), TechPanel census, C5u Q3, state26-01 M4."""
import json
import re
import sys
import time
from pathlib import Path
from common import ROOT,WORK,cl3

OUT=ROOT/'stand/evidence/cl26-regressions-techpanel.json'


def main():
    run=WORK/'state26-01';m4=cl3.read(run/'m4.json');text=(WORK/'state26-01.out').read_text(errors='replace')
    saved=re.search(r"^M4 saved (\{.*\})$",text,re.M)
    census=m4['cl24_requests']
    ledgers={name:cl3.read(WORK/(name+'.json')) for name in sys.argv[1:]}
    rows={}
    for name,ledger in ledgers.items():  # batch order: a later completed result replaces an earlier NOT RUN
        for row in ledger['results']:
            if row['name'] not in rows or row['status']!='NOT RUN':
                rows[row['name']]=dict(name=row['name'],status=row['status'],reason=row.get('reason'),ledger=name)
    counts={s:sum(r['status']==s for r in rows.values()) for s in ('PASS','FAIL','NOT RUN')}
    report=dict(task='CL26',generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),branch='codex/CL26',launch_head='b561335',
        bundle=dict(path='E:/civ5-cl26-20261020/host-out/cl26',sha256sums=(ROOT/'host/out/cl26/SHA256SUMS').read_text().splitlines()),
        regressions=dict(counts=counts,ledgers={n:dict(info=cl3.info(WORK/(n+'.json')),counts=l['counts'],binaries=l['binaries']) for n,l in ledgers.items()},
            rows=sorted(rows.values(),key=lambda r:r['name'])),
        techpanel=dict(run='state26-01',turn=130,census=dict(passed=census['passed'],total=census['total'],state_equal=census['state_equal'],
            rows=[r for r in census.get('rows',[]) if str(r.get('label','')).startswith('TP')]),listeners=census['listeners']),
        c5u_q3=dict(status='NOT RUN',implemented='UI.SelectCity staged in the returned-choice response (row 60); UI.LookAtSelectionPlot in the window',
            reason='state26-01 T138 production choice: no other own city with an empty queue on the probe path; the run was then '
                   'stopped by the 90-min background limit after the T140 save, before the reload',
            decisions=[dict(turn=d['turn'],kind=d['kind'],command=d.get('command')) for d in m4['decisions']]),
        m4=dict(run='state26-01',start=m4.get('start_turn'),target=m4.get('target_turn'),techtree=[t.get('status') for t in m4.get('cl24_techtree',[])],
            saved=json.loads(saved.group(1).replace("'",'"')) if saved else None,reload='NOT RUN (run stopped after the save)'))
    cl3.write(OUT,report);print('PASS',OUT,OUT.stat().st_size,'bytes',counts)


if __name__=='__main__':main()
