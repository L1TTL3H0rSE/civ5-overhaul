"""Run the unchanged R12 integration matrix with explicitly bounded native slots."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe.run import info,write,read,require
from host import memory_gate


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tasks',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--workers',type=int,choices=(1,2),default=2)
    args=parser.parse_args(); out=args.out.resolve()
    require((ROOT/'host/work/r12').resolve() in out.parents and not out.exists(),'new private R12 integration output required')
    out.mkdir(parents=True); tasks=read(args.tasks)
    require(len({t['name'] for t in tasks})==len(tasks),'duplicate regression names')
    bundle=args.bundle.resolve()
    binaries=[info(bundle/name) for name in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
    report=dict(status='RUNNING',tasks_source=info(args.tasks),binaries=binaries,jobs=args.workers,results=[])
    write(out/'summary.json',report)
    def execute(task):
        argv=list(task['argv']); name=task['name']
        argv=[a.replace('host/work/r12/integration/r12_with_cl4.py','host/r12_cl4_probe.py') for a in argv]
        argv[argv.index('--bundle')+1]=str(bundle)
        target=ROOT/('host/work/cl3' if name=='cl2' or name.startswith('cl3-') else 'host/work/cl4' if name.startswith('cl4-') else 'host/work/r12')/(out.name+'-'+name)
        require(not target.exists(),'regression output already exists: '+str(target))
        argv[argv.index('--out')+1]=str(target)
        env=dict(os.environ,CIV5_CL4_DISK_GATE_LOG=str(out/(name+'-disk.jsonl')),PYTHONIOENCODING='utf-8')
        env.pop('CIV5_CL5_LAB_CASE',None); env.pop('CIV5_R12_LAB_SCRIPT',None)
        memory_gate.disk_wait(name+'-run-writes',out/(name+'-disk.jsonl'))
        start=time.time()
        with (out/(name+'.log')).open('wb') as log:
            child=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            code=child.wait()
        path=target/('regression.json' if name=='cl2' else 'run.json')
        native=read(path) if path.exists() else {}
        result=dict(name=name,argv=argv,pid=child.pid,exit=code,started_utc=datetime.fromtimestamp(start,timezone.utc).isoformat(),seconds=time.time()-start,
            report=info(path) if path.exists() else None,status='PASS' if code==0 and native.get('status')=='PASS' else 'FAIL',error=native.get('error'))
        write(out/(name+'-receipt.json'),result)
        print(name,result['status'],round(result['seconds'],1),result['error'],flush=True)
        return result
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(execute,t) for t in tasks]
        for future in futures:
            report['results'].append(future.result()); write(out/'summary.json',report)
    report['binaries_after']=[info(row['path']) for row in binaries]
    report['status']='PASS' if report['binaries_after']==binaries and all(r['status']=='PASS' for r in report['results']) else 'FAIL'
    write(out/'summary.json',report)
    return int(report['status']!='PASS')


if __name__=='__main__': raise SystemExit(main())
