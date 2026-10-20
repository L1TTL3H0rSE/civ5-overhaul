"""Assemble the bounded CL27 evidence index: regressions (per-row durations), C5v watch, cl26 reload + repeat pair,
TechPanel census (row 59) on cl27. Usage: evidence27.py --ledger L... [--reload R] [--repeat A B] [--techpanel N]."""
import argparse
import json
import time
from pathlib import Path
from common import ROOT,WORK,cl3

OUT=ROOT/'stand/evidence/cl27-regressions-reload-techpanel.json'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ledger',action='append',default=[]);parser.add_argument('--reload')
    parser.add_argument('--repeat',nargs=2);parser.add_argument('--techpanel');parser.add_argument('--extra',type=Path)
    args=parser.parse_args()
    ledgers={n:cl3.read(WORK/(n+'.json')) for n in args.ledger}
    rows={}
    for name,ledger in ledgers.items():  # batch order: a later completed result replaces an earlier NOT RUN
        for row in ledger['results']:
            if row['name'] not in rows or row['status']!='NOT RUN':
                rows[row['name']]=dict(name=row['name'],status=row['status'],reason=row.get('reason'),seconds=row.get('seconds'),ledger=name)
    counts={s:sum(r['status']==s for r in rows.values()) for s in ('PASS','FAIL','NOT RUN')}
    report=dict(task='CL27',generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),branch='codex/CL27',launch_head='b69f87e',
        bundle=dict(path='E:/civ5-cl27-20261020/host-out/cl27',sha256sums=(ROOT/'host/out/cl27/SHA256SUMS').read_text().splitlines()),
        regressions=dict(counts=counts,ledgers={n:dict(info=cl3.info(WORK/(n+'.json')),counts=l['counts'],binaries=l['binaries']) for n,l in ledgers.items()},
            rows=sorted(rows.values(),key=lambda r:r['name'])),
        c5v_watch=(WORK/'watch/c5v-watch.log').read_text().splitlines())
    if args.reload:report['cl26_reload']=cl3.read(WORK/args.reload/'run.json')
    if args.techpanel:
        m4=cl3.read(WORK/args.techpanel/'m4.json');census=m4['cl24_requests']
        report['techpanel']=dict(run=args.techpanel,census=dict(passed=census['passed'],total=census['total'],state_equal=census['state_equal'],
            rows=[r for r in census.get('rows',[]) if str(r.get('label','')).startswith('TP')]),listeners=census.get('listeners'),
            m4=dict(saved=m4.get('saved'),reload=m4.get('reload'),reload_rule_equal=m4.get('reload_rule_equal'),
                select_city=m4.get('cl26_select_city'),select_city_attempts=m4.get('cl26_select_city_attempts')))
    if args.extra:report.update(cl3.read(args.extra))
    report.get('cl26_reload',{}).pop('observation',None)  # bounded: the hash stays
    cl3.write(OUT,report);print('PASS',OUT,OUT.stat().st_size,'bytes',counts)


if __name__=='__main__':main()
