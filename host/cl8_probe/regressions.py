"""Final CL8 regression ledger: one native process, explicit input admission, no cleanup."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host import memory_gate
from host.cl3_probe import run as cl3
from host.cl7_probe.regressions import tasks, result, deadline_records


def inputs(task, root=ROOT):
    name=task['name']
    family='r12/inputs' if name.startswith(('unit-','trade-')) else 'cl4' if name.startswith('cl4-') else 'cl3'
    paths=[root/'host/work'/family/n for n in (cl3.SAVE,'modded.db','localization.db')]
    if name=='cl2' or name.startswith(('unit-','trade-','cl7-case-')):
        paths.append(root/'host/work'/family/'astra-cl0-20261010.Civ5Save')
    if name=='cl2':
        paths += [root/'host/work/cl3/cl2-baseline'/n for n in
                  ('cl2_probe.exe','civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll')]
    if name.startswith('cl4-'):
        inventory=root/'host/work/cl4/ui-inventory.json'; paths.append(inventory)
        if inventory.is_file():
            ui=json.loads(inventory.read_text())
            paths += [Path(row[key]) for row in ui['vpui_sources']+ui['probe_sources'] for key in ('source','copy')]
            paths += [Path(values[0]) for values in ui['context_paths'].values()]
    if name=='cl7-localization': paths += [root/'host/work/cl6/localization-audit.json',root/'host/work/cl7/localization.db']
    if name.startswith('unit-'): paths.append(root/'host/fixtures/r12_unit_cases.lua')
    if name.startswith('cl7-case-'): paths.append(root/'host/cl7_probe/lab.cpp')
    if name.startswith('cl5-case-'): paths.append(root/'host/cl5_lab.cpp')
    if name.startswith('cl4-'):
        paths += [root/'host/cl4_probe'/n for n in ('objects.lua','selection.lua','actions.lua','framework.lua','notifications.lua')]
    if name=='cl2':
        paths += [root/'stand/evidence/cl2-core-in-process.json',root/'host/cl2_probe/hud.lua']
    if name=='cl6-diplomacy': paths.append(root/'host/cl6_probe/two_introductions.lua')
    mods=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS"
    if name=='cl6-localization': paths.append(mods/'(3a) VP - EUI Compatibility Files/ImprovedTopPanel/TopPanel.lua')
    if name=='cl6-mods':
        profile=root/'client/spec/m2-source-profile.json';paths += [profile,mods.parent/'cache/Civ5ModsDatabase.db']
        if profile.is_file():
            for mod in json.loads(profile.read_text())['mods']:
                descriptor=mods/Path(mod['path']).relative_to('mods');paths.append(descriptor)
                if descriptor.is_file():
                    xml=ET.parse(descriptor).getroot()
                    # The inherited catalogue records absent optional mod files as null, without reading them.
                    optional=[descriptor.parent/e.attrib['file'] for e in xml.findall('EntryPoints/EntryPoint')]
                    optional += [descriptor.parent/e.text for e in xml.findall('Files/File')
                                 if e.attrib.get('import')=='1' and Path(e.text).suffix.lower()=='.lua']
                    paths += [p for p in optional if p.is_file()]
    for value in task.get('argv',[]):
        if value.endswith('.py'):
            paths.append(root/value.replace('host/work/r12/integration/r12_with_cl4.py','host/r12_cl4_probe.py'))
    return list(dict.fromkeys(paths))


def missing_inputs(paths):
    return [str(p) for p in paths if not p.is_file()]


def priority(task):
    name=task['name']
    if name.startswith('cl5-') and not name.startswith('cl5-case-'): return 0
    if name in ('cl6-selection','cl6-diplomacy'): return 1
    if name.startswith('cl7-'): return 2
    if name.startswith('unit-'): return 3
    if name.startswith(('cl2','cl3-','cl4-','cl6-')): return 4
    if name.startswith('cl5-case-'): return 5
    return 6


def timing_estimates(*reports):
    estimates={}
    def visit(value):
        if isinstance(value,dict):
            if 'name' in value and isinstance(value.get('seconds'),(int,float)):
                estimates[value['name']]=max(30,value['seconds'],estimates.get(value['name'],0))
            for child in value.values(): visit(child)
        elif isinstance(value,list):
            for child in value: visit(child)
    for report in reports: visit(report)
    return estimates


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--workers',type=int,choices=[1],required=True)
    parser.add_argument('--deadline-utc',required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/cl8')
    parser.add_argument('--only',nargs='*')
    args=parser.parse_args();out=args.out.resolve();bundle=args.bundle.resolve()
    deadline=datetime.fromisoformat(args.deadline_utc).timestamp()
    assert (ROOT/'host/work/cl8').resolve() in out.parents and not out.exists()
    out.mkdir()
    os.environ.update(cl3.ENVIRONMENT,CIV5_CL8_ROOT='D:/civ5-cl8-20261012',
                      CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    source=ROOT/'host/work/cl8/r12-integration-tasks.json'
    matrix=sorted(tasks(bundle,out,cl3.read(source)),key=priority)
    binaries=[cl3.info(bundle/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    estimates=timing_estimates(*[cl3.read(ROOT/'stand/evidence'/name) for name in
        ('cl7-vocabulary.json','cl6-ledger-completion.json')])
    report=dict(status='RUNNING',workers=1,deadline_utc=args.deadline_utc,binaries=binaries,
                results=[dict(name=t['name'],status='NOT RUN',reason='Not admitted yet') for t in matrix])
    # Preparation errors are visible for every row, before the first native load.
    for task,row in zip(matrix,report['results']):
        row['missing_inputs']=missing_inputs(inputs(task))
        if row['missing_inputs']: row['reason']='Preparation error: missing '+', '.join(row['missing_inputs'])
    cl3.write(out/'summary.json',report)
    for task,row in zip(matrix,report['results']):
        name=task['name']
        if args.only and name not in args.only:
            row['reason']='Outside this explicitly selected native batch'; continue
        missing=missing_inputs(inputs(task))
        if missing:
            row.update(status='NOT RUN',reason='Preparation error: missing '+', '.join(missing),missing_inputs=missing)
            cl3.write(out/'summary.json',report); continue
        reserve=max(150,estimates.get(name,300)*1.25)
        if name=='cl5-canonical': reserve=max(reserve,1000)
        if time.time()+reserve>deadline:
            row['reason']='Remaining user budget below run admission reserve'; continue
        if name=='cl5-fresh-reload':
            canonical=next(r for r in report['results'] if r['name']=='cl5-canonical')
            if canonical['status']!='PASS':
                row['reason']='Canonical checkpoint did not pass in this batch'; continue
        family='cl3' if name=='cl2' or name.startswith('cl3-') else 'cl4' if name.startswith('cl4-') else 'cl5' if name.startswith('cl5-') else 'cl6' if name.startswith('cl6-') else 'cl7' if name.startswith('cl7-') else 'cl8' if name.startswith('cl8-') else 'r12'
        target=ROOT/'host/work'/family/(out.name+'-'+name)
        assert not target.exists()
        argv=[a.replace('host/work/r12/integration/r12_with_cl4.py','host/r12_cl4_probe.py') for a in task['argv']]
        argv[argv.index('--bundle')+1]=str(bundle); argv[argv.index('--out')+1]=str(target)
        if name=='cl5-fresh-reload': argv[argv.index('--source')+1]=canonical['target']
        row['input_before']=[cl3.info(p) for p in inputs(task)]
        expired=out/(name+'-admission-expired.json')
        os.environ.update(CIV5_CL8_ADMISSION_DEADLINE=str(deadline),CIV5_CL8_ADMISSION_EXPIRED=str(expired))
        try:
            disk=memory_gate.disk_wait(name+' writes',out/'disk-gates.jsonl')
        except TimeoutError:
            row.update(reason='Admission budget expired before row launch',admission_expired=cl3.info(expired))
            break
        if disk['task_used_gb']+2>=disk.get('task_limit_gb',60)-0.5:
            row['reason']='Private task usage plus conservative run reserve reaches cap'; continue
        env=dict(os.environ,**cl3.ENVIRONMENT,PYTHONIOENCODING='utf-8',CIV5_CL7_DEADLINE_LOG=str(out/(name+'-deadlines.jsonl')))
        env.update(CIV5_CL8_ADMISSION_DEADLINE=str(deadline),CIV5_CL8_ADMISSION_EXPIRED=str(expired))
        for key in ('CIV5_CL7_LAB_CASE','CIV5_CL5_LAB_CASE','CIV5_R12_LAB_SCRIPT','CIV5_R12_LAB_CASE','CIV5_CL6_SELECTION_LAB','CIV5_CL8_HOOK_LAB','CIV5_STATE_DUMP','CIV5_STATE_TRACE'):
            env.pop(key,None)
        began=time.time()
        row.update(status='RUNNING',reason=None,argv=argv,target=str(target),started_utc=datetime.now(timezone.utc).isoformat())
        cl3.write(out/'summary.json',report)
        with (out/(name+'.log')).open('wb') as log:
            child=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            code=child.wait()
        row.update(exit=code,pid=child.pid,seconds=time.time()-began,**result(name,target,code))
        if expired.is_file():
            row.update(incomplete_result=dict(status=row['status'],error=row.get('error')),
                       status='NOT RUN',reason='Admission budget expired before this row completed',
                       admission_expired=cl3.info(expired))
        row['input_after']=[cl3.info(p) for p in inputs(task)]
        row['deadline_records']=deadline_records(out/(name+'-deadlines.jsonl'))
        if row['input_before']!=row['input_after']: row.update(status='FAIL',reason='Regression input changed')
        cl3.write(out/(name+'-receipt.json'),row); cl3.write(out/'summary.json',report)
        print(name,row['status'],round(row['seconds'],1),row.get('error'),flush=True)
    report['binaries_after']=[cl3.info(r['path']) for r in binaries]
    report['counts']={s:sum(r['status']==s for r in report['results']) for s in ('PASS','FAIL','NOT RUN')}
    report['status']='PASS' if report['counts']['PASS']==len(matrix) and report['binaries_after']==binaries else 'PARTIAL'
    cl3.write(out/'summary.json',report)
    return int(report['status']!='PASS')


if __name__=='__main__': raise SystemExit(main())
