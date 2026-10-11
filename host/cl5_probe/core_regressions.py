"""Execute the final R12 core and compare with actual byte-identical standalone runs."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3
from host import memory_gate


def verify(out,reference,bundle,old_bundle,tasks,proof_name='verification.json'):
    cl3.require(Path(proof_name).name==proof_name and proof_name.endswith('.json'),'proof must be a local JSON filename')
    binaries=[]
    for old in [old_bundle/'civ5host64.exe',*old_bundle.glob('*.dll')]:
        if old.name=='civ5core64.dll': continue
        a,b=cl3.info(old),cl3.info(bundle/old.name)
        cl3.require(a['sha256']==b['sha256'],'standalone bundle changed: '+old.name)
        binaries.append(dict(previous=a,final=b))
    result=dict(status='RUNNING',standalone_binaries=binaries,results=[])
    for task in tasks:
        name=task['name']; target=out.parent/(out.name+'-'+name)
        previous=reference.parent/(reference.name+'-'+name)
        row=dict(name=name,status='NOT RUN')
        try:
            completion=out/(name+'-receipt.json'); ref_completion=reference/(name+'-receipt.json')
            if not completion.exists() or not ref_completion.exists(): raise LookupError('native completion receipt pending')
            current_done,old_done=cl3.read(completion),cl3.read(ref_completion)
            if current_done['status']=='NOT RUN': raise LookupError(current_done.get('error','native execution not admitted'))
            cl3.require(current_done['status']==old_done['status']=='PASS','native execution failed')
            cl3.require(cl3.info(current_done['report']['path'])==current_done['report'],'new native receipt changed')
            cl3.require(cl3.info(old_done['report']['path'])==old_done['report'],'reference native receipt changed')
            current,old=cl3.read(target/'run.json'),cl3.read(previous/'run.json')
            cl3.require(current['status']==old['status']==old['host']['status']=='PASS','unfinished native report')
            cl3.require(current.get('input_unchanged') and old.get('input_unchanged'),'input preservation missing')
            for source,include_core in ((current,True),(old,False)):
                for binary in source['binaries']:
                    name_=Path(binary['path']).name
                    if name_=='civ5core64.dll' and not include_core: continue
                    cl3.require(binary['sha256']==cl3.info(bundle/name_)['sha256'],'executed bundle differs: '+name_)
            for field in ('commands','pending_dialogs'):
                a,b=current['core'][field],old['core'][field]
                cl3.require(len(a)==len(b),'ledger length differs')
                for x,y in zip(a,b):
                    cl3.require(x['request']==y['request'],'request ledger differs')
                    cl3.compare_reply(x['reply'],y['reply'])
                    if field=='pending_dialogs':
                        cl3.require(x['legal']==y['legal'],'pending legal description differs')
                        cl3.compare_reply(x['answer'],y['answer'])
            if 'initial_legal' in current['core']:
                cl3.require(cl3.read(Path(current['core']['initial_legal']['path']))==cl3.read(Path(old['core']['initial_legal']['path'])),'initial legal query differs')
            comparisons=[]
            for proof in old['host']['comparisons']:
                if proof.get('kind')=='pending':
                    index=proof['index']; a=current['core']['pending_dialogs'][index]['boundary']; b=old['core']['pending_dialogs'][index]['boundary']
                    for boundary in (a,b):
                        for field in ('snapshot','observation','audit'):
                            cl3.require(cl3.info(boundary[field]['path'])==boundary[field],'preserved pending artifact changed')
                    paths=cl3.compare_paths(cl3.read(Path(a['snapshot']['path'])),cl3.read(Path(b['snapshot']['path'])))
                    x,y=cl3.info(a['observation']['path']),cl3.info(b['observation']['path'])
                    cl3.require(x['sha256']==y['sha256'],'preserved pending observation differs')
                    comparisons.append(dict(kind='pending',index=index,status='PASS',paths=paths,observation_bytes_equal=True,left=x,right=y,actual_standalone_proof=proof))
                    continue
                original=Path(proof['observation_left']['path'])
                fresh=target/original.relative_to(previous)
                right=Path(proof['observation_right']['path'])
                cl3.require(cl3.info(right)==proof['observation_right'],'standalone observation artifact changed')
                comparison=cl3.compare_boundaries(fresh.parent,right.parent,proof['left'],proof['right'])
                cl3.require(comparison['observation_bytes_equal'],'observation bytes differ')
                comparisons.append(comparison)
            journals={}
            for name_,proof in old['host']['all_journal_identities'].items():
                if name_ in ('calls.jsonl','core_requests.jsonl'): continue
                left=target/Path(proof['left']['path']).relative_to(previous)
                a,b=cl3.info(left),cl3.info(proof['right']['path'])
                cl3.require(b==proof['right'],'standalone journal artifact changed')
                cl3.require(a['sha256']==b['sha256'] and a['bytes']==b['bytes'],'journal differs: '+name_)
                journals[name_]=dict(left=a,right=b,bytes_equal=True)
            row.update(status='PASS',core_execution=cl3.info(completion),standalone_execution=cl3.info(ref_completion),
                comparisons=comparisons,journals=journals,tolerance=0)
        except LookupError as error: row['error']=str(error)
        except Exception as error: row.update(status='FAIL',error=str(error))
        result['results'].append(row)
    result['status']='PASS' if all(r['status']=='PASS' for r in result['results']) else 'PARTIAL'
    cl3.write(out/proof_name,result)
    print('VERIFICATION',result['status'],{s:sum(r['status']==s for r in result['results']) for s in ('PASS','FAIL','NOT RUN')},flush=True)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('bundle','old-bundle','out','reference','tasks'): parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--verify-only',action='store_true')
    parser.add_argument('--proof-name',default='verification.json')
    parser.add_argument('--workers',type=int,choices=(1,2),default=2)
    args=parser.parse_args(); out=args.out.resolve(); bundle=args.bundle.resolve(); tasks=cl3.read(args.tasks)
    cl3.require((ROOT/'host/work/r12').resolve() in out.parents,'private R12 output required')
    if args.verify_only:
        return int(verify(out,args.reference.resolve(),bundle,args.old_bundle.resolve(),tasks,args.proof_name)['status']!='PASS')
    cl3.require(not out.exists(),'fresh output required'); out.mkdir()
    # Start the long trade cases first so the final unit cases can share the two slots.
    ranks={'trade-gift':0,'trade-edit-full':1,'trade-accept-hostile':2,'trade-t139-accept':3}
    tasks.sort(key=lambda t:(ranks.get(t['name'],4),t['name']))
    report=dict(status='RUNNING',jobs=args.workers,results=[],binaries=[cl3.info(bundle/name) for name in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')])
    cl3.write(out/'summary.json',report)
    def execute(task):
        name=task['name']; argv=list(task['argv']); argv=[a.replace('host/work/r12/integration/r12_with_cl4.py','host/r12_cl4_probe.py') for a in argv]
        target=out.parent/(out.name+'-'+name); cl3.require(not target.exists(),'fresh native output required')
        argv[argv.index('--bundle')+1]=str(bundle); argv[argv.index('--out')+1]=str(target); argv.append('--core-only')
        admission=out.parent/(out.name+'-admission.json')
        if admission.exists():
            policy=cl3.read(admission)
            remaining=(datetime.fromisoformat(policy['deadline_utc'])-datetime.now(timezone.utc)).total_seconds()
            required=policy['minimum_remaining_seconds'].get(name,policy['default_minimum_remaining_seconds'])
            if remaining<required:
                row=dict(name=name,argv=argv,status='NOT RUN',error='remaining task budget below declared native-run estimate',remaining_seconds=remaining,required_seconds=required,admission=cl3.info(admission),report=None)
                cl3.write(out/(name+'-receipt.json'),row); print(name,'NOT RUN: task budget',flush=True); return row
        env=dict(os.environ,CIV5_CL4_DISK_GATE_LOG=str(out/(name+'-disk.jsonl')),PYTHONIOENCODING='utf-8')
        env.pop('CIV5_CL5_LAB_CASE',None); env.pop('CIV5_R12_LAB_SCRIPT',None)
        memory_gate.disk_wait(name+'-core-writes',out/(name+'-disk.jsonl')); start=time.time()
        with (out/(name+'.log')).open('wb') as log: child=subprocess.run(argv,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        native=cl3.read(target/'run.json') if (target/'run.json').exists() else {}
        row=dict(name=name,argv=argv,exit=child.returncode,seconds=time.time()-start,status='PASS' if child.returncode==0 and native.get('status')=='PASS' else 'FAIL',error=native.get('error'),report=cl3.info(target/'run.json') if (target/'run.json').exists() else None)
        cl3.write(out/(name+'-receipt.json'),row); print(name,row['status'],round(row['seconds'],1),flush=True); return row
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(execute,t) for t in tasks]):
            report['results'].append(future.result()); cl3.write(out/'summary.json',report)
    report['status']='PASS' if all(r['status']=='PASS' for r in report['results']) else 'FAIL'; cl3.write(out/'summary.json',report)
    result=verify(out,args.reference.resolve(),bundle,args.old_bundle.resolve(),tasks)
    return int(report['status']!='PASS' or result['status']!='PASS')


if __name__=='__main__': raise SystemExit(main())
