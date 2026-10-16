"""R12 B1 continuation, attached original mandatory answers and standalone replay."""
import argparse
import json
import os
import sqlite3
import time
from datetime import datetime, timezone
from common import ROOT,WORK,BUNDLE,cl3,configure,gate
from choices import Client,original_answer
from host.cl5_probe.interactive import turn
from host.cl5_probe.run import choose_mandatory,submit
from stand.bench import agent
from stand.bench.run_episode import wire_command


def research_action(rows,symbol):
    candidates=[a for a in rows if a['type']=='research_choice' and a['symbol']==symbol
                and a['unit']==0 and a['y']==-1]
    # TechSelected sends the native free count. Prefer that exact tuple when
    # a free award occurs, while preserving B1's selected technology.
    return max(candidates,key=lambda a:a['x']) if candidates else None


def original_action(command,legal,obs):
    kind=command['type'];params=command.get('params',{});rows=legal['commands']
    if kind=='research':
        symbol=params.get('tech') or params.get('symbol')
        # The original B1 wire contract determines the registry symbol.
        wire=wire_command(command,legal['next_sequence'],obs);symbol=wire['symbol']
        return research_action(rows,symbol)
    if kind in ('production','train','project','process'):
        wire=wire_command(command,legal['next_sequence'],obs)
        city=next(c['id'] for c in obs['own']['cities'] if (c['x'],c['y'])==(wire['x'],wire['y']))
        return next(a for a in rows if a['type']=='production_push' and a['symbol']==wire['symbol'] and a['unit']==city and a['y']==4)
    wire=wire_command(command,legal['next_sequence'],obs)
    expected=' '.join(str(wire[k]) for k in ('version','id','turn','phase','player','unit','type','x','y','symbol'))
    return next((a for a in rows if a['request']==expected),None)


def answer(core,out,report,legal,observation):
    selected=agent.decide(observation)['command']
    action=original_action(selected,legal,observation) if selected else None
    if not action:action=choose_mandatory(legal,observation)
    assert action,'No reachable mandatory answer: '+str(observation['mandatory'])
    if action['type']=='research':
        action=research_action(legal['commands'],action['symbol'])
        assert action,'No original research answer tuple'
    db=sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro',uri=True)
    try:source,proof=original_answer(action,db)
    finally:db.close()
    if action['type'] in ('league_enact','league_repeal'):
        source='local CL9LeagueId=Game.GetActiveLeague():GetID();'+source.replace('LeagueId=0,','LeagueId=CL9LeagueId,')
    began=time.perf_counter();reply,error=core.answer(source)
    assert reply and reply['status']=='ok',error or reply
    assert len(reply['choice_commands'])==1 and reply['choice_commands'][0]['request']==action['request'],reply
    row=dict(kind=action['type'],request=action['request'],reply=reply,seconds=time.perf_counter()-began)
    report['core']['commands'].append(row)
    report['core'].setdefault('original_choices',[]).append(dict(turn=observation['turn'],blocking=observation['mandatory']['blocking_type'],
        action=action,source=proof,reply=reply))
    cl3.boundary(out/'core',f'step_{reply["id"]}',core.json('observe'))
    cl3.write(out/'run.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--to-turn',type=int,default=189);parser.add_argument('--core-only',action='store_true')
    args=parser.parse_args();configure();cl3.WORK=WORK/'snapshot-04'
    for key in ('CIV5_CL5_LAB_CASE','CIV5_CL7_LAB_CASE','CIV5_CL9_LAB_CASE','CIV5_R12_LAB_SCRIPT'):os.environ.pop(key,None)
    out=WORK/args.name;out.mkdir();save=WORK/'inputs/astra-cl0-20261010.Civ5Save'
    mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),marked=False,policy='R12 B1 native-filtered moves; original popup answer mappings',
        started_utc=datetime.now(timezone.utc).isoformat(),
        binaries=[cl3.info(BUNDLE/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')],
        sources=[cl3.info(p) for p in (__file__,ROOT/'host/cl9_probe/choices.py',ROOT/'stand/bench/agent.py')],
        core=dict(commands=[],pending_dialogs=[],ui_states={},turns=[]))
    began=time.perf_counter()
    core=Client(BUNDLE,out)
    try:
        report['core']['load']=core.open(out/'core',save,mods)
        while True:
            obs=core.json('observe');legal=core.json('legal_commands')
            if not report['core']['turns'] or report['core']['turns'][-1]['turn']!=obs['turn']:
                report['core']['turns'].append(dict(turn=obs['turn'],private_bytes=cl3.private_bytes()))
                print('HUMAN',obs['turn'],flush=True);cl3.write(out/'run.json',report)
            if obs['turn']>=args.to_turn:break
            command=agent.decide(obs)['command'];assert command,'B1 has no command'
            if command['type']=='move':
                command=agent.decide(obs,legal_moves={(a['unit'],a['x'],a['y']) for a in legal['commands'] if a['type']=='move'})['command']
            if command['type']=='end_turn':
                turn(core,out,report,mandatory=lambda c,l,o:answer(c,out,report,l,o))
            elif obs['mandatory']['blocking_type'] not in (-1,3,7,8,10):
                reply=core.json('begin_mandatory_choice')
                while reply['status']=='pending_decision':
                    assert reply['decision_kind']=='mandatory_choice'
                    answer(core,out,report,core.json('legal_commands'),core.json('observe'))
                    reply=core.json('end_turn_interactive',90000)
            else:
                wire=wire_command(command,legal['next_sequence'],obs)
                if wire['type'] in ('production','train','project','process') and wire['unit']==-1:
                    wire['unit']=next(c['id'] for c in obs['own']['cities'] if (c['x'],c['y'])==(wire['x'],wire['y']))
                request=' '.join(str(wire[k]) for k in ('version','id','turn','phase','player','unit','type','x','y','symbol'))
                submit(core,out,report,dict(type=wire['type'],request=request))
        report['core']['final_suffix']='step_'+str(core.json('legal_commands')['next_sequence']-1)
        gate('CL9 organic final checkpoint')
        checkpoint=out/'checkpoint.c5rt';core.checked(core.dll.civ5core_save(core.handle,cl3.encoded(checkpoint)))
        report['checkpoint']=cl3.info(checkpoint);core.close()
        if not args.core_only:report['host']=cl3.replay(BUNDLE/'civ5host64.exe',out,save,mods,report['core'])
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        core.close();report['input_after']=cl3.info(save)
        assert report['input_after']==report['input']
        report['seconds']=time.perf_counter()-began
        cl3.write(out/'run.json',report)


if __name__=='__main__':main()
