"""CL5 command pairs on fresh owner T139 copies, with explicit native laboratory setup."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl5_probe.interactive import Core
from host.cl5_probe.run import submit
from host.cl3_probe import run as cl3

CASES=['notifications','research_queue','research_free','research_steal','production','units',
       'policy','policy_branch','promotion','ideology','ideology_switch','pantheon','religion_found','religion_enhance',
       'reformation','league_proposal','league_proposal_repeal','league_vote','league_repeal','group_move_to','build_append','skip_append','mission_cancel','mission_cancel_all',
       'production_project','production_process']


def exercise(core,out,report,case):
    def offered(kind,predicate=lambda a:True):
        legal=core.json('legal_commands')
        rows=[a for a in legal['commands'] if a['type']==kind and predicate(a)]
        cl3.require(rows,'no native legal '+kind+' for '+case)
        return rows[0]
    def wire(kind,entity=-1,x=-1,y=-1,symbol='-'):
        legal=core.json('legal_commands'); observation=core.json('observe')
        return dict(type=kind,unit=entity,x=x,y=y,symbol=symbol,
            request=f'1 {legal["next_sequence"]} {observation["turn"]} human_active {observation["viewer"]["player"]} {entity} {kind} {x} {y} {symbol}')
    def send(action,expected='ok'):
        action=wire(action['type'],action['unit'],action['x'],action['y'],action['symbol'])
        reply=submit(core,out,report,action,expected)
        report['core']['final_suffix']='step_'+str(reply['id'])
        return reply
    def pair(action,bad=None):
        bad=bad or dict(action,x=2147483647)
        send(bad,'rejected'); send(action)
    if case=='notifications':
        a=offered('notification_dismiss')
        pair(dict(a,type='notification_activate'))
        send(a); send(a,'rejected')
    elif case=='research_queue':
        a=offered('research_choice',lambda a:a['unit']==0 and a['x']==0 and a['y']==-1)
        pair(a,dict(a,symbol='TECH_NOT_IN_DATABASE'))
        a=offered('research_choice',lambda a:a['unit']==1 and a['x']==0 and a['y']==-1)
        pair(a,dict(a,unit=2))
        pair(wire('research_choice',0,0,-1,'NO_TECH'),wire('research_choice',0,1,-1,'NO_TECH'))
    elif case in ('research_free','research_steal'):
        a=offered('research_choice',lambda a:a['x']>0 if case=='research_free' else a['y']>=0)
        pair(a,dict(a,x=a['x']+1) if case=='research_free' else dict(a,y=0))
    elif case=='production':
        a=offered('production_push',lambda a:a['x']==0)
        for flags in range(8): pair(dict(a,y=flags),dict(a,y=8))
        # An append after the eight flag variants guarantees two real queue entries.
        send(dict(a,y=4))
        b=offered('production_push',lambda b:b['x']==0 and b['unit']==a['unit'] and b['symbol']!=a['symbol'])
        send(dict(b,y=4))
        pair(offered('production_swap'))
        pair(offered('production_pop'))
    elif case in ('production_project','production_process'):
        order=2 if case=='production_project' else 3
        a=offered('production_push',lambda a:a['x']==order)
        pair(a,dict(a,symbol='PROJECT_APOLLO_PROGRAM' if order==2 else 'PROCESS_RESEARCH'))
    elif case=='units':
        pair(offered('unit_cycle'),wire('unit_cycle',-1,2,0))
        a=offered('unit_link'); pair(a,dict(a,unit=999999))
        a=offered('unit_unlink'); send(a); send(a,'rejected')
        for symbol in ('AUTOMATE_BUILD','AUTOMATE_EXPLORE'):
            a=offered('automate',lambda a:a['symbol']==symbol)
            pair(a,dict(a,symbol='AUTOMATE_NOT_IN_DATABASE'))
            stop=wire('automation_stop',a['unit'])
            send(stop); send(stop,'rejected')
        pair(offered('end_ready_units'),wire('end_ready_units',-1,2))
    elif case in ('group_move_to','build_append','skip_append','mission_cancel','mission_cancel_all'):
        if case in ('mission_cancel','mission_cancel_all'): send(offered('build_append'))
        a=offered(case)
        pair(a,dict(a,unit=999999))
    else:
        kind={'ideology':'ideology_choice','league_proposal':'league_enact','league_proposal_repeal':'league_repeal','league_vote':'league_vote_enact','league_repeal':'league_vote_repeal'}.get(case,case)
        a=offered(kind)
        if case=='religion_found': a=dict(a,symbol=a['symbol']+'@'+ 'CL5 Faith'.encode().hex().upper())
        if kind in ('league_enact','league_repeal','league_vote_enact','league_vote_repeal'): bad=dict(a,y=2147483647)
        elif kind in ('religion_found','religion_enhance'): bad=dict(a,symbol='-1:-1:-1:-1' if kind=='religion_found' else '-1:-1')
        elif kind=='promotion': bad=dict(a,unit=1628)
        else: bad=dict(a,symbol='UNKNOWN_LOADED_SYMBOL')
        pair(a,bad)
        if case in ('policy','policy_branch','promotion','ideology','ideology_switch','pantheon','reformation','religion_found','religion_enhance'):
            send(a,'rejected')  # A consumed, previously legal native tuple must now be unavailable.
        if case=='league_vote':
            a=offered('league_vote_abstain'); pair(a,dict(a,y=2147483647))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--case',choices=CASES)
    parser.add_argument('--only',nargs='+',choices=CASES)
    parser.add_argument('--worker',action='store_true')
    args=parser.parse_args(); out=args.out.resolve(); bundle=args.bundle.resolve()
    cl3.require((ROOT/'host/work/cl5').resolve() in out.parents and not out.exists(),'new private CL5 output required')
    if not args.worker:
        out.mkdir(parents=True); reports=[]
        for case in (args.only or ([args.case] if args.case else CASES)):
            target=out/case; start=time.perf_counter()
            with (out/(case+'.log')).open('wb') as log:
                child=subprocess.run([sys.executable,__file__,'--bundle',str(bundle),'--out',str(target),'--case',case,'--worker'],stdout=log,stderr=subprocess.STDOUT)
            report=cl3.read(target/'run.json') if (target/'run.json').exists() else dict(status='FAIL',error='no worker report')
            if report['status']=='RUNNING': report.update(status='FAIL',error='native exit before finalization')
            report.update(exit=child.returncode,seconds=time.perf_counter()-start)
            cl3.write(target/'run.json',report); reports.append(dict(case=case,status=report['status'],exit=child.returncode,seconds=report['seconds'],error=report.get('error')))
            cl3.write(out/'summary.json',reports); print(case,report['status'],report.get('error',''),flush=True)
        return int(any(row['status']!='PASS' for row in reports))
    out.mkdir(parents=True); os.environ.update(cl3.ENVIRONMENT)
    os.environ['CIV5_CL4_DISK_GATE_LOG']=str(out/'disk-gates.jsonl')
    lab=args.case not in ('notifications','research_queue','production','production_process')
    if lab and args.case!='production_project': os.environ['CIV5_CL5_LAB_CASE']='units' if args.case in ('build_append','skip_append','mission_cancel','mission_cancel_all') else args.case
    else: os.environ.pop('CIV5_CL5_LAB_CASE',None)
    os.environ.pop('CIV5_R12_LAB_SCRIPT',None)
    setup=ROOT/'host/cl5_lab.cpp' if lab else None
    if args.case=='production_project':
        setup=out/'setup.lua'
        setup.write_text('Teams[Players[0]:GetTeam()]:GetTeamTechs():SetHasTech(GameInfoTypes.TECH_ENGINEERING, true)\n',encoding='utf-8')
        os.environ['CIV5_R12_LAB_SCRIPT']=str(setup)
    save=cl3.WORK/'astra-cl0-20261010.Civ5Save'; mods=out/'mods.json'; cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',case=args.case,scope='explicit loaded-copy laboratory' if lab else 'unmodified owner T139 copy',
        lab_setup=cl3.info(setup) if setup else None,input=cl3.info(save),core=dict(commands=[],pending_dialogs=[],ui_states={}))
    cl3.write(out/'run.json',report); core=Core(bundle,out)
    try:
        report['core']['load']=core.open(out/'core',save,mods)
        report['core']['ui_states']['initial']=core.json('ui_state')
        cl3.write(out/'initial-legal.json',core.json('legal_commands'))
        exercise(core,out,report,args.case)
        report['changed']=any(row.get('ui_changed') for row in report['core']['commands'])
        cl3.require(report['changed'],'legal command sequence had no measurable native/UI effect')
        core.close()
        report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,report['core'])
        report['status']='PASS'
    except Exception as error: report.update(status='FAIL',error=str(error)); print('FAIL',error,flush=True)
    finally:
        core.close(); report['input_unchanged']=cl3.info(save)==report['input']; cl3.write(out/'run.json',report)
    return int(report['status']!='PASS')


if __name__=='__main__': raise SystemExit(main())
