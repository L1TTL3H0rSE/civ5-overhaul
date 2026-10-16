"""Three identical owner rounds: legacy/opt-in journal modes and separate profiling."""
import argparse
import ctypes as c
import os
import subprocess
import sys
import time
from collections import defaultdict
from common import ROOT, WORK, BUNDLE, cl3, configure
from save_reload import SaveClient, trace, answer, play_round, journal_offsets, journal_tail, compare_journals
from host.cl5_probe.interactive import turn
from host.cl5_probe.run import submit


def worker(name, fast, profile):
    configure(); cl3.WORK=WORK/'snapshot-04'
    os.environ.update(CIV5_CL9_FAST_JOURNAL=str(fast),CIV5_R7_PERF=str(profile))
    for key in ('CIV5_CL5_LAB_CASE','CIV5_CL7_LAB_CASE','CIV5_CL9_LAB_CASE','CIV5_R12_LAB_SCRIPT'):
        os.environ.pop(key,None)
    out=WORK/name;out.mkdir();save=WORK/'inputs'/cl3.SAVE
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),harness=cl3.info(__file__),fast=fast,profile=profile,summary=2,
        core=trace(),rounds=[],binaries=[cl3.info(BUNDLE/n) for n in
        ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')])
    core=SaveClient(BUNDLE,out)
    cl3.signature(core.dll,'civ5core_performance',c.c_char_p,[c.c_uint64,c.c_int])
    calls=[]
    # Time inside the C ABI, excluding disk admission waits and Python policy work.
    for operation in ('end_turn_interactive','begin_mandatory_choice','submit','observe','legal_commands',
                      'lua_choice_response','lua_pending_response','lua_dispatch_pending'):
        original=getattr(core.dll,'civ5core_'+operation)
        def measured(*args,_call=original,_name=operation):
            wall=time.perf_counter();cpu=time.process_time()
            try:return _call(*args)
            finally:calls.append(dict(operation=_name,seconds=time.perf_counter()-wall,cpu_seconds=time.process_time()-cpu))
        setattr(core.dll,'civ5core_'+operation,measured)
    try:
        report['core']['load']=core.open(out/'core',save,mods)
        turn(core,out,report,mandatory=lambda q,l,o:answer(q,out,report,l,o,canonical=True))
        assert core.json('observe')['turn']==129
        for unit in (1002,1003,1758):
            submit(core,out,report,next(a for a in core.json('legal_commands')['commands']
                if a['type']=='fortify' and a['unit']==unit))
        for target in (130,131,132):
            offsets=journal_offsets(out/'core');calls.clear();core.json('performance',1)
            wall=time.perf_counter();cpu=time.process_time()
            play_round(core,out,report,target)
            # Phase counters stay idle-only. Finish the returned human choices
            # before sampling; their distinct ABI costs remain visible below.
            while core.pending_choice:
                answer(core,out,report,core.json('legal_commands'),core.json('observe'))
                reply=core.json('end_turn_interactive',90000)
                assert reply['status'] in ('ok','pending_decision')
                if reply['status']=='pending_decision':assert reply['decision_kind']=='mandatory_choice'
                report['core']['final_suffix']=f'step_{reply["id"]}'
            assert core.json('observe')['turn']==target
            elapsed=time.perf_counter()-wall;cpu_elapsed=time.process_time()-cpu
            phases=core.json('performance',0)
            grouped=defaultdict(lambda:dict(calls=0,seconds=0,cpu_seconds=0))
            for row in calls:
                value=grouped[row['operation']];value['calls']+=1
                value['seconds']+=row['seconds'];value['cpu_seconds']+=row['cpu_seconds']
            journals=journal_tail(out/'core',offsets,out/f'journals-{target}')
            row=dict(from_turn=target-1,to_turn=target,wall_seconds=elapsed,cpu_seconds=cpu_elapsed,
                native_abi=dict(grouped),phases=phases,journals=journals,
                suffix=report['core']['final_suffix'])
            if profile:
                covered=sum(value['self_seconds'] for value in phases['phases'].values())
                api_seconds=sum(value['seconds'] for value in grouped.values())
                row['attribution']=dict(instrumented_api_seconds=api_seconds,accounted_self_seconds=covered,
                    unattributed_api_seconds=api_seconds-covered)
            report['rounds'].append(row);cl3.write(out/'run.json',report)
            print(target,round(grouped['end_turn_interactive']['seconds'],3),'native ABI seconds',flush=True)
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_after']=cl3.info(save)
        assert report['input']==report['input_after'];cl3.write(out/'run.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--worker',action='store_true');parser.add_argument('--fast',type=int,choices=(0,1),default=0)
    parser.add_argument('--profile',type=int,choices=(0,1),default=0);args=parser.parse_args()
    if args.worker:return worker(args.name,args.fast,args.profile)
    configure();out=WORK/args.name;out.mkdir()
    report=dict(status='RUNNING',workers=1,runs=[],comparisons=[],
        scope='Three H129-H132 owner rounds per run. Wall comparisons use PERF=0; instrumented attribution is separate.',
        limits=['native_update self includes DLL work and uncovered adapter work; it is not pure-DLL CPU time',
                'Synthetic journal controls cover SUMMARY=0/1/2 and persistent=0/1; owner rounds use required SUMMARY=2',
                'External owner workload can affect wall time; process CPU and individual rounds are retained',
                'Each measured boundary finishes mandatory answers before idle-only phase reads; answer/read ABI costs are listed separately'])
    try:
        for label,fast,profile in (('before',0,0),('after',1,0),('profile-before',0,1),('profile-after',1,1)):
            name=args.name+'-'+label
            with (out/(label+'.log')).open('wb') as stream:
                child=subprocess.run([sys.executable,__file__,'--name',name,'--worker','--fast',str(fast),'--profile',str(profile)],
                    cwd=ROOT,env=os.environ,stdout=stream,stderr=subprocess.STDOUT)
            receipt=WORK/name/'run.json'
            result=cl3.read(receipt) if receipt.exists() else dict(status='NOT RUN',error='No finalized receipt')
            report['runs'].append(dict(name=label,exit=child.returncode,status=result['status'],
                receipt=cl3.info(receipt) if receipt.exists() else None,error=result.get('error')))
            cl3.write(out/'run.json',report)
            if not profile:
                assert child.returncode==0 and result['status']=='PASS',label+': '+str(result.get('error'))
        before=cl3.read(WORK/(args.name+'-before')/'run.json')
        after=cl3.read(WORK/(args.name+'-after')/'run.json')
        assert before['binaries']==after['binaries']
        compared=[('after',after)]
        report['profiles']={}
        for label in ('profile-before','profile-after'):
            row=next(r for r in report['runs'] if r['name']==label)
            if row['status']!='PASS':continue
            profiled=cl3.read(WORK/(args.name+'-'+label)/'run.json')
            assert before['binaries']==profiled['binaries']
            compared.append((label,profiled))
            report['profiles'][label]=[dict(turn=r['to_turn'],abi=r['native_abi'],attribution=r['attribution'],**r['phases']) for r in profiled['rounds']]
        for label,actual in compared:
            assert [r['request'] for r in before['core']['commands']]==[r['request'] for r in actual['core']['commands']]
            for left,right in zip(before['rounds'],actual['rounds']):
                comparison=cl3.compare_boundaries(WORK/(args.name+'-before')/'core',WORK/(args.name+'-'+label)/'core',
                    left['suffix'],right['suffix'])
                assert comparison['observation_bytes_equal'], 'Observation bytes differ: '+label
                journals=compare_journals(left['journals'],right['journals'])
                report['comparisons'].append(dict(run=label,turn=left['to_turn'],boundary=comparison,journals=journals))
        def times(run):return [r['native_abi']['end_turn_interactive']['seconds'] for r in run['rounds']]
        report['before_seconds']=times(before);report['after_seconds']=times(after)
        report['before_mean_seconds']=sum(times(before))/3;report['after_mean_seconds']=sum(times(after))/3
        report['status']='PASS' if all(r['status']=='PASS' and r['exit']==0 for r in report['runs']) else 'PARTIAL'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:cl3.write(out/'run.json',report)


if __name__=='__main__':main()
