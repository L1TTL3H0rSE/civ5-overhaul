"""Final-bundle CL2/CL3/CL4/R12/CL5 regression ledger: one native slot, no termination or cleanup."""
import argparse
from datetime import datetime,timezone
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host import memory_gate
from host.cl3_probe import run as cl3
from host.cl5_probe.cases import CASES


def case_result(summary, native, case):
    """Both outer receipt and finalized worker must independently pass."""
    rows = [row for row in summary if row.get('case') == case] if isinstance(summary, list) else []
    if len(rows) != 1:
        return 'FAIL', 'missing or duplicate case summary row: ' + case
    for label, row in (('summary', rows[0]), ('worker', native)):
        if row.get('status') != 'PASS' or row.get('exit') != 0:
            return 'FAIL', row.get('error') or label + ' did not finish PASS with exit 0'
    if native.get('case') != case:
        return 'FAIL', 'worker case identity differs'
    return 'PASS', None


def read_result(name, target, code):
    if name.startswith('cl5-case-'):
        case = name[len('cl5-case-'):]
        paths = [target/'summary.json', target/case/'run.json']
        summary, native = [cl3.read(path) if path.exists() else {} for path in paths]
        status, error = case_result(summary, native, case)
    else:
        paths = [target/('regression.json' if name == 'cl2' else 'run.json')]
        native = cl3.read(paths[0]) if paths[0].exists() else {}
        status, error = native.get('status'), native.get('error')
    passed = code == 0 and status == 'PASS'
    return dict(status='PASS' if passed else 'FAIL',
                error=None if passed else error or 'process or report did not finish PASS',
                report=cl3.info(paths[0]) if paths[0].exists() else None,
                reports=[cl3.info(path) for path in paths if path.exists()])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,choices=[1],required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--deadline-utc',required=True)
    args=parser.parse_args();out=args.out.resolve();deadline=datetime.fromisoformat(args.deadline_utc).timestamp()
    assert (ROOT/'host/work/cl6').resolve() in out.parents and not out.exists()
    out.mkdir();bundle=(ROOT/'host/out/cl6').resolve()
    original=cl3.read(ROOT/'host/work/cl6/r12-integration-tasks.json')
    old=cl3.read(ROOT/'stand/evidence/cl5-interactive-turn.json')
    estimates={r['name']:r['seconds'] for r in old['regressions']['cases']}
    ordered=original[:5]+[t for t in original if t['name']=='trade-edit-full']
    cl5=[dict(name='cl5-canonical',argv=['python','host/cl5_probe/run.py','--bundle',str(bundle),'--out','replace','--turns','10']),
         dict(name='cl5-fresh-reload',argv=['python','host/cl5_probe/reload.py','--bundle',str(bundle),'--out','replace',
             '--source',str(ROOT/'host/work/cl5'/(out.name+'-cl5-canonical'))]),
         dict(name='cl5-interactive',argv=['python','host/cl5_probe/interactive.py','--bundle',str(bundle),'--out','replace','--delay','95']),
         dict(name='cl5-cancel',argv=['python','host/cl5_probe/interactive.py','--bundle',str(bundle),'--out','replace','--cancel'])]
    tasks=ordered+cl5+[t for t in original[5:] if t['name']!='trade-edit-full']
    tasks += [dict(name='cl5-case-'+name,argv=['python','host/cl5_probe/cases.py','--bundle',str(bundle),'--out','replace','--case',name]) for name in CASES]
    assert len(tasks)==82 and len({t['name'] for t in tasks})==82
    binaries=[cl3.info(bundle/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
    report=dict(status='RUNNING',workers=1,deadline_utc=args.deadline_utc,binaries=binaries,results=[])
    cl3.write(out/'summary.json',report)
    for task in tasks:
        name=task['name'];argv=[a.replace('host/work/r12/integration/r12_with_cl4.py','host/r12_cl4_probe.py') for a in task['argv']]
        family='cl3' if name=='cl2' or name.startswith('cl3-') else 'cl4' if name.startswith('cl4-') else 'cl5' if name.startswith('cl5-') else 'r12'
        target=ROOT/'host/work'/family/(out.name+'-'+name);assert not target.exists()
        argv[argv.index('--out')+1]=str(target);argv[argv.index('--bundle')+1]=str(bundle)
        reserve=max(600,estimates.get(name,1800 if name=='cl5-canonical' else 600)*1.5)
        row=dict(name=name,argv=argv,status='NOT RUN',admission_reserve_seconds=reserve)
        report['results'].append(row)
        if time.time()+reserve>deadline:
            row['reason']='Remaining user time budget below this run admission reserve; no process launched.'
            cl3.write(out/'summary.json',report);continue
        env=dict(os.environ,**cl3.ENVIRONMENT,CIV5_CL6_ROOT='D:/civ5-cl6-20261011',
            CIV5_CL4_DISK_GATE_LOG=str(out/(name+'-disk.jsonl')),PYTHONIOENCODING='utf-8')
        for key in ('CIV5_CL5_LAB_CASE','CIV5_R12_LAB_SCRIPT','CIV5_R12_LAB_CASE','CIV5_CL6_SELECTION_LAB'):env.pop(key,None)
        os.environ['CIV5_CL6_ROOT']=env['CIV5_CL6_ROOT']
        memory_gate.disk_wait(name+'-run-writes',out/(name+'-disk.jsonl'))
        start=time.time();row.update(status='RUNNING',started_utc=datetime.fromtimestamp(start,timezone.utc).isoformat())
        cl3.write(out/'summary.json',report)
        with (out/(name+'.log')).open('wb') as log:
            child=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            code=child.wait()
        row.update(exit=code,pid=child.pid,seconds=time.time()-start,**read_result(name,target,code))
        cl3.write(out/(name+'-receipt.json'),row);cl3.write(out/'summary.json',report)
        print(name,row['status'],round(row['seconds'],1),row['error'],flush=True)
    report['binaries_after']=[cl3.info(r['path']) for r in binaries]
    report['status']='PASS' if report['binaries_after']==binaries and all(r['status']=='PASS' for r in report['results']) else 'PARTIAL'
    cl3.write(out/'summary.json',report)
    return int(report['status']!='PASS')


if __name__=='__main__':raise SystemExit(main())
