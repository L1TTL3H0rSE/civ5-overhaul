"""One native legal/refusal pair per fresh owner load; optional declared loaded-copy fixture."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from host.r12_probe import cl3, WORK


def request(command, sequence):
    parts=command['request'].split(); parts[1]=str(sequence)
    return ' '.join(parts)


def select(legal, case):
    kind='build' if case.startswith('build_') else case
    choices=[c for c in legal['commands'] if c['type']==kind]
    if case.startswith('build_'):
        symbol='BUILD_REMOVE_ROUTE' if case=='build_remove' else case.upper()
        choices=[c for c in choices if c['symbol']==symbol]
    if case=='move_to':
        choices=[c for c in choices if len(c['path']['plots'])>2]
    cl3.require(choices,'no legal '+case+' in this declared state')
    return choices[0]


def refusal(command, case, observation):
    parts=command['request'].split()
    if case in ('wake','attack_city','ranged_attack_city','city_ranged_attack','ranged_attack'):
        return parts  # Repeat after consuming the order/attack below.
    if case in ('fortify','alert','upgrade','found','pillage'):
        parts[5]='1628' # Original native worker: not a combat unit, settler or upgrade candidate.
    elif case=='sleep': parts[5]='1002'
    elif case=='heal': parts[5]='1758' # Uninjured original warrior.
    elif case.startswith('build_'):
        unit=next(u for u in observation['own']['units'] if u['id']==1758)
        parts[5]='1758'  # Awake laboratory warrior: same build type, native CanBuild=false.
        parts[7:9]=[str(unit['x']),str(unit['y'])]
    else: parts[7:9]=['1000000','1000000']
    return parts


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--case',required=True)
    parser.add_argument('--lab',action='store_true')
    parser.add_argument('--query-legal',action='store_true',help='compare the R12 standalone read-only legal query')
    parser.add_argument('--worker',action='store_true')
    parser.add_argument('--core-only',action='store_true',help='execute native core only; standalone parity must be qualified separately')
    args=parser.parse_args()
    out,bundle=args.out.resolve(),args.bundle.resolve()
    cl3.require(WORK.resolve() in out.parents,'private R12 output required')
    if not args.worker:
        cl3.require(not out.exists(),'fresh output required')
        started=time.perf_counter()
        child=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),*sys.argv[1:],'--worker'])
        code=child.wait()
        cl3.write(out/'process.json',dict(pid=child.pid,exit=code,seconds=time.perf_counter()-started))
        path=out/'run.json'
        if path.exists():
            report=cl3.read(path)
            if report['status']=='RUNNING':
                report.update(status='FAIL',error='worker exited without a completed report',worker_exit=code)
                cl3.write(path,report)
        return code
    out.mkdir(parents=True)
    shutil.copy2(Path(__file__).resolve(), out/'harness.py')
    save=cl3.WORK/'astra-cl0-20261010.Civ5Save'; mods=out/'mods.json'
    cl3.write(mods,cl3.registry(save))
    os.environ.update(cl3.ENVIRONMENT)
    fixture=ROOT/'host/fixtures/r12_unit_cases.lua'
    if args.lab:
        shutil.copy2(fixture,out/'setup.lua'); fixture=out/'setup.lua'
        os.environ.update(CIV5_R12_LAB_SCRIPT=str(fixture),CIV5_R12_LAB_CASE=args.case)
    else:
        os.environ.pop('CIV5_R12_LAB_SCRIPT',None); os.environ.pop('CIV5_R12_LAB_CASE',None)
    result=dict(status='RUNNING',commands=[],pending_dialogs=[])
    report=dict(status='RUNNING',case=args.case,scope='loaded-copy laboratory' if args.lab else 'unmodified owner save',
                input=cl3.info(save),fixture=cl3.info(fixture) if args.lab else None,core=result,harness=cl3.info(out/'harness.py'),
                binaries=[cl3.info(p) for p in [bundle/'civ5host64.exe',*sorted(bundle.glob('*.dll'))]])
    cl3.write(out/'run.json',report)
    core=cl3.Core(bundle,out)
    try:
        result['load']=core.open(out/'core',save,mods)
        observation=core.json('observe'); legal=core.json('legal_commands')
        cl3.write(out/'legal.json',legal)
        if args.query_legal: result['initial_legal']=cl3.info(out/'legal.json')
        command=select(legal,args.case)
        result['legal_command']=command
        illegal=refusal(command,args.case,observation)
        after=args.case in ('wake','attack_city','ranged_attack_city','city_ranged_attack','ranged_attack')
        plan=[('legal',command['request'].split()),('refusal',illegal)] if after else [('refusal',illegal),('legal',command['request'].split())]
        if args.case in ('attack_city','ranged_attack_city','city_ranged_attack'):
            invalid=command['request'].split(); invalid[9]='40:999999'
            plan.insert(0,('refusal',invalid))
        suffix='initial'
        for sequence,(kind,parts) in enumerate(plan,1):
            parts[1]=str(sequence); wire=' '.join(parts)
            before_snapshot,before_obs=cl3.boundary(out/'core',suffix,core.json('observe'))
            began=time.perf_counter(); reply=core.json('submit',wire.encode('ascii'))
            row=dict(kind=kind,request=wire,reply=reply,seconds=time.perf_counter()-began)
            result['commands'].append(row); cl3.write(out/'run.json',report)
            cl3.require(reply['status']==('rejected' if kind=='refusal' else 'ok'),'unexpected native result: '+json.dumps(reply))
            suffix=f'step_{reply["id"]}'
            snapshot,observation=cl3.boundary(out/'core',suffix,core.json('observe'))
            if kind=='refusal':
                row['unchanged']=cl3.compare_paths(before_snapshot,snapshot)
                cl3.require(before_obs==observation,'refusal changed observation')
                cl3.require(reply['error'],'refusal omitted engine reason')
        result['final_suffix']=suffix
        core.close(); result['status']='PASS'
        if not args.core_only:
            report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,result)
        else:
            report['standalone_parity']='NOT RUN'
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); print('FAIL',args.case,error,flush=True)
    finally:
        try:
            core.close()
        except Exception as error:
            report.update(status='FAIL',close_error=str(error))
        report['input_unchanged']=cl3.info(save)==report['input']
        if not report['input_unchanged']:
            report.update(status='FAIL',preservation_error='owner input copy changed')
        cl3.write(out/'run.json',report)
    return 0 if report['status']=='PASS' else 1


if __name__=='__main__':
    raise SystemExit(main())
