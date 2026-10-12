"""One native slot, the complete CL6 matrix and CL7 rows, with one deadline retry."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host import memory_gate
from host.cl3_probe import run as cl3
from host.cl5_probe.cases import CASES as CL5_CASES
from host.cl6_probe.regressions import read_result
from host.cl7_probe.cases import CASES as CL7_CASES


def verify_inputs(root):
    """Fail before scheduling native rows when a private input set is incomplete."""
    inventory=root/'host/work/cl4/ui-inventory.json'
    cl3.require(inventory.is_file(),'CL4 private ui-inventory.json is required before the regression queue')
    cl3.require(cl3.info(inventory)['sha256']==cl3.info(Path('D:/civ5-cl6-20261011/cl4/ui-inventory.json'))['sha256'],'CL4 inventory copy differs from frozen CL6')
    for name in ('astra-cl0-20261010.Civ5Save','AutoSave_Post_0128 BC-0800.Civ5Save','modded.db','localization.db'):
        source=root/'host/work/cl3'/name;copy=root/'host/work/r12/inputs'/name
        cl3.require(copy.is_file(),'R12 private input is required before the regression queue: '+str(copy))
        expected=cl3.info(source);actual=cl3.info(copy)
        cl3.require(all(actual[k]==expected[k] for k in ('bytes','sha256')),'R12 private input differs: '+name)


def tasks(bundle,out,original):
    result=original[:5]+[t for t in original if t['name']=='trade-edit-full']
    result += [dict(name='cl5-canonical',argv=['python','host/cl5_probe/run.py','--bundle',str(bundle),'--out','replace','--turns','10']),
        dict(name='cl5-fresh-reload',argv=['python','host/cl5_probe/reload.py','--bundle',str(bundle),'--out','replace','--source',str(ROOT/'host/work/cl5'/(out.name+'-cl5-canonical'))]),
        dict(name='cl5-interactive',argv=['python','host/cl5_probe/interactive.py','--bundle',str(bundle),'--out','replace','--delay','95']),
        dict(name='cl5-cancel',argv=['python','host/cl5_probe/interactive.py','--bundle',str(bundle),'--out','replace','--cancel'])]
    result += [t for t in original[5:] if t['name']!='trade-edit-full']
    result += [dict(name='cl5-case-'+case,argv=['python','host/cl5_probe/cases.py','--bundle',str(bundle),'--out','replace','--case',case]) for case in CL5_CASES]
    assert len(result)==82 and len({t['name'] for t in result})==82
    result += [dict(name='cl7-case-'+case,argv=['python','host/cl7_probe/cases.py','--bundle',str(bundle),'--out','replace','--case',case]) for case in CL7_CASES]
    result += [dict(name='cl7-localization',argv=['python','host/cl7_probe/localization.py','--bundle',str(bundle),'--out','replace'])]
    result += [dict(name='cl7-player-state',argv=['python','host/cl7_probe/player_state.py','--bundle',str(bundle),'--out','replace'])]
    result += [dict(name='cl6-'+case,argv=['python','host/cl6_probe/'+case+'.py','--bundle',str(bundle),'--out','replace'])
        for case in ('localization','pregame','data','mods','selection','diplomacy')]
    result += [dict(name='cl3-deadline-telemetry',argv=['python','host/cl3_probe/timeout.py','--bundle',str(bundle),'--out','replace'])]
    def priority(task):
        name=task['name']
        if name in ('cl2','cl7-player-state') or name.startswith(('cl3-','cl4-')):return 0
        if name.startswith('cl5-') and not name.startswith('cl5-case-'):return 1
        if name.startswith(('cl6-','cl7-')):return 2
        if name.startswith('cl5-case-'):return 3
        if name.startswith('unit-'):return 4
        return 6 if '--turns' in task['argv'] and int(task['argv'][task['argv'].index('--turns')+1])>1 else 5
    result.sort(key=priority)
    return result


def result(name,target,code):
    if name=='cl3-deadline-telemetry':
        path=target/'timeout.json';worker=cl3.read(path) if path.exists() else {}
        passed=code==0 and worker.get('status')=='PASS'
        return dict(status='PASS' if passed else 'FAIL',error=None if passed else worker.get('error','deadline probe did not finalize'),reports=[cl3.info(path)] if path.exists() else [])
    if not name.startswith('cl7-case-'): return read_result(name,target,code)
    case=name[len('cl7-case-'):]; paths=[target/'summary.json',target/case/'run.json']
    summary=cl3.read(paths[0]) if paths[0].exists() else {}
    rows=[r for r in summary.get('results',[]) if r['case']==case]
    worker=cl3.read(paths[1]) if paths[1].exists() else {}
    status='FAIL'; error=worker.get('error') or 'CL7 process/summary/worker did not finalize consistently'
    if code==0 and summary.get('completed') is True and len(rows)==1 and worker.get('case')==case and rows[0].get('exit')==worker.get('exit')==0 and rows[0].get('status')==worker.get('status'):
        if worker['status'] in ('PASS','NOT RUN'): status=worker['status']
    return dict(status=status,error=None if status=='PASS' else error,reports=[cl3.info(p) for p in paths if p.exists()])


def deadline_records(path):
    rows=[json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    for row in rows:
        cl3.require(row['elapsed_ms']>=row['limit_ms'] and row['limit_ms']<=90000,'invalid native deadline receipt')
        cl3.require(row['memory_measured'] and row['free_commit_mb']>=0,'deadline free commit was not measured')
        cl3.require(0<=row['cpu_busy_percent']<=100 and row['cpu_interval_ms']>=0,'deadline CPU sample missing')
    return rows


def retained_cl7(vocabulary,localization,binaries,source_archives=None):
    retained={}
    expected={Path(r['path']).name:r['sha256'] for r in binaries}
    if vocabulary:
        path=vocabulary/'summary.json';summary=cl3.read(path)
        cl3.require(summary.get('completed') is True,'vocabulary parent did not finalize')
        cl3.require({Path(r['path']).name:r['sha256'] for r in summary['binaries']}==expected,'vocabulary was not run on the final bundle')
        archives={r['original']['path']:r for r in (source_archives or [])}
        for source in summary.get('probe_sources',[]):
            if source['path'] in archives:
                archived=archives[source['path']]
                cl3.require(archived['original']==source and cl3.info(archived['archived']['path'])==archived['archived'],'qualified probe archive identity changed')
                cl3.require(all(archived['archived'][k]==source[k] for k in ('bytes','sha256')),'qualified probe archive content differs')
            else:cl3.require(cl3.info(source['path'])==source,'qualified vocabulary probe source changed')
        for prior in summary.get('retained_qualifications',[]):
            cl3.require(cl3.info(prior['parent']['path'])==prior['parent'] and cl3.info(prior['sources']['path'])==prior['sources'],'retained qualification receipt changed')
            parent=Path(prior['parent']['path'])
            old=cl3.read(parent)
            cl3.require(not old.get('retained_qualifications'),'only one explicit qualification-resume generation is supported')
            accepted=retained_cl7(parent.parent,None,binaries,cl3.read(Path(prior['sources']['path'])))
            old_rows={r['case']:r for r in old['results']};new_rows={r['case']:r for r in summary['results']}
            for case in prior['cases']:
                cl3.require(accepted['cl7-case-'+case]['status']=='PASS' and new_rows[case]['report']==old_rows[case]['report'],'retained case did not pass in its original parent')
        for row in summary['results']:
            cl3.require(cl3.info(row['report']['path'])==row['report'],'vocabulary worker receipt changed')
            worker=cl3.read(Path(row['report']['path']))
            cl3.require(worker.get('case')==row['case'],'vocabulary case identity differs')
            cl3.require(cl3.info(worker['input']['path'])==worker['input'],'vocabulary input changed')
            for name in ('extra_setup','initial_legal','lab_setup'):
                if worker.get(name):cl3.require(cl3.info(worker[name]['path'])==worker[name],'vocabulary setup/candidate receipt changed: '+name)
            cl3.require(row['status']==worker['status'] and row['exit']==worker['exit'],'vocabulary did not finalize consistently')
            cl3.require(row['status'] in ('PASS','FAIL','NOT RUN'),'vocabulary is not finalized')
            if row['status']!='FAIL':cl3.require(row['exit']==0 and worker['input_unchanged'],'successful vocabulary lacks preservation or exit 0')
            refusal_checks=[];previous='initial';directory=Path(row['report']['path']).parent/'core'
            if row['status']!='FAIL':
                for command in worker.get('core',{}).get('commands',[]):
                    suffix='step_'+str(command['reply']['id'])
                    if command['reply']['status']=='rejected':
                        before=directory/('snap_'+previous+'.json');after=directory/('snap_'+suffix+'.json')
                        equal=cl3.compare_paths(cl3.read(before),cl3.read(after),cl3.REFUSAL_PATHS)
                        refusal_checks.append(dict(id=command['reply']['id'],status='PASS',tolerance=0,sections=equal,receipts=[cl3.info(before),cl3.info(after)]))
                    previous=suffix
            retained['cl7-case-'+row['case']]=dict(status=row['status'],reason=row.get('error'),reports=[cl3.info(path),row['report']],
                refusal_state_checks=refusal_checks,
                execution='Same final bundle; completed native qualification receipt verified, not rerun')
    if localization:
        path=localization/'run.json';worker=cl3.read(path)
        cl3.require(worker['status'] in ('PASS','FAIL') and worker['input_unchanged'],'localization is not finalized with preserved input')
        cl3.require(all(expected[Path(r['path']).name]==r['sha256'] for r in worker['binaries']),'localization was not run on final binaries')
        cl3.require(cl3.info(worker['input']['path'])==worker['input'],'localization input changed')
        cl3.require(cl3.info(worker['audit']['path'])==worker['audit'],'localization source audit changed')
        retained['cl7-localization']=dict(status=worker['status'],reason=worker.get('error'),reports=[cl3.info(path)],execution='Same final bundle; completed native localization receipt verified, not rerun')
    return retained


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,choices=[1],required=True)
    parser.add_argument('--bundle',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--deadline-utc',required=True)
    parser.add_argument('--vocabulary',type=Path,help='Completed CL7 cases on exactly the final bundle')
    parser.add_argument('--localization',type=Path,help='Completed localization on exactly the final bundle')
    args=parser.parse_args();out=args.out.resolve();bundle=args.bundle.resolve()
    deadline=datetime.fromisoformat(args.deadline_utc).timestamp()
    assert (ROOT/'host/work/cl7').resolve() in out.parents and not out.exists()
    assert bundle==(ROOT/'host/out/cl7').resolve()
    verify_inputs(ROOT)
    out.mkdir(parents=True)
    original_path=Path('D:/civ5-cl6-20261011/cl6/r12-integration-tasks.json')
    original=cl3.read(original_path);matrix=tasks(bundle,out,original)
    completed=ROOT/'stand/evidence/cl6-ledger-completion.json'
    previous=cl3.read(completed)['retained']+cl3.read(completed)['results']
    estimates={r['name']:r.get('seconds',600) for r in previous}
    disk_estimates={}
    for previous_row in previous:
        argv=previous_row['argv'];target=Path(argv[argv.index('--out')+1]).resolve()
        cl3.require(any(root in target.parents for root in (Path('D:/civ5-cl6-20261011'),Path('D:/civ5-cl7-20261012'))),'historical run outside allowed evidence roots')
        disk_estimates[previous_row['name']]=sum(p.stat().st_size for p in target.rglob('*') if p.is_file())/1024**3
    binaries=[cl3.info(bundle/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
    retained=retained_cl7(args.vocabulary,args.localization,binaries)
    report=dict(status='RUNNING',workers=1,deadline_utc=args.deadline_utc,source=cl3.info(original_path),binaries=binaries,
                results=[dict(name=t['name'],status='NOT RUN',reason='Not admitted yet',attempts=[]) for t in matrix])
    for row in report['results']:
        if row['name'] in retained:row.update(retained[row['name']])
    cl3.write(out/'summary.json',report)
    for task,row in zip(matrix,report['results']):
        if task['name'] in retained:
            row.update(retained[task['name']]);cl3.write(out/'summary.json',report);continue
        name=task['name'];family='cl3' if name=='cl2' or name.startswith('cl3-') else 'cl4' if name.startswith('cl4-') else 'cl5' if name.startswith('cl5-') else 'cl7' if name.startswith('cl7-') else 'cl6' if name.startswith('cl6-') else 'r12'
        reserve=max(240,estimates.get(name,600)*1.2)
        row['admission_reserve_seconds']=2*reserve
        row['attempt_reserve_seconds']=reserve
        for attempt in range(2):
            if time.time()+reserve*(2 if attempt==0 else 1)>deadline:
                row.update(status='NOT RUN' if not attempt else 'FAIL',reason='User time budget below run plus mandatory retry reserve; no process launched'+(' for required retry' if attempt else ''))
                break
            if name=='cl5-fresh-reload' and next(r for r in report['results'] if r['name']=='cl5-canonical')['status']!='PASS':
                row.update(status='NOT RUN',reason='Required canonical checkpoint did not pass');break
            suffix='' if attempt==0 else '-retry'
            target=ROOT/'host/work'/family/(out.name+'-'+name+suffix);assert not target.exists()
            argv=[a.replace('host/work/r12/integration/r12_with_cl4.py','host/r12_cl4_probe.py') for a in task['argv']]
            argv[argv.index('--bundle')+1]=str(bundle);argv[argv.index('--out')+1]=str(target)
            if name=='cl5-fresh-reload':
                canonical=next(r for r in report['results'] if r['name']=='cl5-canonical')['attempts'][-1]['target']
                argv[argv.index('--source')+1]=canonical
            telemetry=out/(name+suffix+'-deadlines.jsonl')
            env=dict(os.environ,**cl3.ENVIRONMENT,CIV5_CL7_ROOT='D:/civ5-cl7-20261012',
                CIV5_CL4_DISK_GATE_LOG=str(out/(name+suffix+'-disk.jsonl')),CIV5_CL7_DEADLINE_LOG=str(telemetry),PYTHONIOENCODING='utf-8')
            for key in ('CIV5_CL6_ROOT','CIV5_CL7_LAB_CASE','CIV5_CL5_LAB_CASE','CIV5_R12_LAB_SCRIPT','CIV5_R12_LAB_CASE','CIV5_CL6_SELECTION_LAB'):env.pop(key,None)
            os.environ['CIV5_CL7_ROOT']=env['CIV5_CL7_ROOT']
            disk=memory_gate.disk_wait(name+' run writes',out/(name+suffix+'-disk.jsonl'))
            disk_reserve=max(0.6,disk_estimates.get(name,1.5)*1.35)
            row['admission_disk_reserve_gb']=disk_reserve
            if disk['task_used_gb']+disk_reserve>=59.5:
                row.update(status='NOT RUN' if not attempt else 'FAIL',reason='Projected run size exceeds private 60 GiB cap with 0.5 GiB reserve; no process launched')
                break
            start=time.time();record=dict(argv=argv,target=str(target),status='RUNNING',started_utc=datetime.fromtimestamp(start,timezone.utc).isoformat())
            row.update(status='RUNNING',reason=None);row['attempts'].append(record);cl3.write(out/'summary.json',report)
            with (out/(name+suffix+'.log')).open('wb') as log:
                child=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT);code=child.wait()
            record.update(exit=code,pid=child.pid,seconds=time.time()-start,**result(name,target,code))
            record['deadline_records']=deadline_records(telemetry)
            if name=='cl3-deadline-telemetry' and record['status']=='PASS':
                cl3.require(any(r['limit_ms']==1 for r in record['deadline_records']),'controlled deadline did not produce native telemetry')
            row['status']=record['status'];row['reason']=record.get('error')
            cl3.write(out/(name+suffix+'-receipt.json'),record);cl3.write(out/'summary.json',report)
            print(name,'attempt',attempt+1,row['status'],round(record['seconds'],1),row['reason'],flush=True)
            if not (record['status']=='FAIL' and any(r['limit_ms']==90000 for r in record['deadline_records']) and attempt==0):break
        cl3.write(out/'summary.json',report)
    report['binaries_after']=[cl3.info(r['path']) for r in binaries]
    report['counts']={status:sum(r['status']==status for r in report['results']) for status in ('PASS','FAIL','NOT RUN')}
    report['status']='PASS' if report['binaries_after']==binaries and report['counts']['PASS']==len(matrix) else 'PARTIAL'
    cl3.write(out/'summary.json',report)
    return int(report['status']!='PASS')


if __name__=='__main__':raise SystemExit(main())
