"""Canonical M3 Library/fortify prefix, M4-P1 rounds, exact host replay and v2 reload."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl5_probe.interactive import Core,turn
from host.cl3_probe import run as cl3


def choose_mandatory(legal,observation):
    m=observation['mandatory']; commands=legal['commands']
    if m['production']:
        order={'production_push':0,'production':0,'train':1,'project':2,'process':3}
        rows=[a for a in commands if a['type'] in order and a['unit'] in m['production']]
        return min(rows,key=lambda a:((1,0,2,3)[a['x']] if a['type']=='production_push' else order[a['type']],
            a['symbol'],a['unit'],a['type']!='production_push')) if rows else None
    types={0:('policy','policy_branch'),1:('research',),6:('research_choice',),9:('promotion',),11:('policy','policy_branch'),
           13:('pantheon',),16:('research_choice',),19:('reformation',),20:('league_enact','league_repeal'),
           22:('league_vote_enact','league_vote_repeal','league_vote_abstain'),23:('ideology_choice',),26:('event_choice','city_event_choice'),
           14:('religion_found',),15:('religion_enhance',)}
    rows=[a for a in commands if a['type'] in types.get(m['blocking_type'],())]
    choice_types={}
    if any(a['type']=='city_event_choice' for a in rows):
        db=sqlite3.connect((cl3.WORK/'modded.db').resolve().as_uri()+'?mode=ro',uri=True)
        try: choice_types=dict(db.execute('SELECT ID,Type FROM CityEventChoices'))
        finally: db.close()
    return min(rows,key=lambda a:(choice_types[a['y']] if a['type']=='city_event_choice' else a['symbol'],a['unit'],a['x'],a['y'])) if rows else None


def submit(core,out,report,action,expected='ok'):
    before=core.json('observe'); state=core.json('ui_state')
    began=time.perf_counter(); reply=core.json('submit',action['request'].encode('ascii'))
    row=dict(request=action['request'],kind=action['type'],reply=reply,seconds=time.perf_counter()-began)
    report['core']['commands'].append(row)
    cl3.write(out/'run.json',report)
    cl3.require(reply['status']==expected,'unexpected command outcome: '+json.dumps(reply))
    suffix=f'step_{reply["id"]}'
    after=core.json('ui_state'); report['core']['ui_states'][suffix]=after
    row['ui_changed']=after!=state
    if expected=='rejected':
        cl3.require(core.json('observe')==before and after==state,'refusal changed observation/UI state')
        row['refusal_unchanged']='PASS'
    cl3.boundary(out/'core',suffix,core.json('observe'))
    while core.json('drain_events'): pass
    while True:
        callbacks=core.json('ui_drain_callbacks')
        if not callbacks:break
        if report['core'].get('capture_ui_callback_names'):
            row.setdefault('callbacks',[]).extend(c for c in callbacks if c['name'] in report['core']['capture_ui_callback_names'])
    return reply


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--turns',type=int,default=10)
    args=parser.parse_args(); out=args.out.resolve(); bundle=args.bundle.resolve()
    cl3.require(0<=args.turns<=10 and (ROOT/'host/work/cl5').resolve() in out.parents and not out.exists(),'new private CL5 run and 0..10 rounds required')
    out.mkdir(parents=True); os.environ.update(cl3.ENVIRONMENT)
    os.environ['CIV5_CL4_DISK_GATE_LOG']=str(out/'disk-gates.jsonl')
    save=(cl3.WORK/cl3.SAVE).resolve(); mods=out/'mods.json'; cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',input=cl3.info(save),m3='NOT RUN',m4_turns=0,
        policy='M4-P1; canonical Library flags false,false,true; preserve persistent unit orders',
        core=dict(commands=[],pending_dialogs=[],ui_states={},turns=[]))
    cl3.write(out/'run.json',report); core=Core(bundle,out); started=time.perf_counter()
    try:
        result=report['core']; result['load']=core.open(out/'core',save,mods)
        result['ui_states']['initial']=core.json('ui_state'); report['timer']=core.json('turn_timer')
        def mandatory(core,legal,observation):
            if observation['turn']==130+args.turns and (report['m3']=='PASS' or args.turns==0): return False
            if observation['turn']==129 and not report.get('canonical_production'):
                state=core.json('ui_state')['native']; notification=state['blocking_notification']
                active=next(a for a in legal['commands'] if a['type']=='notification_activate' and a['x']==notification)
                bad=dict(active,type='notification_dismiss',request=active['request'].replace('notification_activate','notification_dismiss'))
                submit(core,out,report,bad,'rejected')
                legal=core.json('legal_commands'); active=next(a for a in legal['commands'] if a['type']=='notification_activate' and a['x']==notification)
                submit(core,out,report,active)
                legal=core.json('legal_commands')
                action=next(a for a in legal['commands'] if a['type']=='production_push' and a['symbol']=='BUILDING_LIBRARY' and a['x']==1 and a['y']==4)
                submit(core,out,report,action); report['canonical_production']=action
            else:
                action=choose_mandatory(legal,observation)
                cl3.require(action is not None,'unhandled native mandatory choice '+json.dumps(observation['mandatory']))
                if action['type']=='city_event_choice' and not report.get('city_event_refusal'):
                    bad=dict(action,request=action['request'].replace(' city_event_choice ', ' city_event_choice '))
                    fields=bad['request'].split(); fields[5]='999999'; bad['request']=' '.join(fields)
                    submit(core,out,report,bad,'rejected'); report['city_event_refusal']='PASS'
                    action=choose_mandatory(core.json('legal_commands'),core.json('observe'))
                submit(core,out,report,action)
        turn(core,out,report,mandatory=mandatory)
        cl3.require(core.json('observe')['turn']==129,'canonical R129 missing')
        report['canonical_fortify']=[]
        for unit in (1002,1003,1758):
            legal=core.json('legal_commands')
            action=next(a for a in legal['commands'] if a['type']=='fortify' and a['unit']==unit)
            submit(core,out,report,action); report['canonical_fortify'].append(action)
        turn(core,out,report,mandatory=mandatory)
        cl3.require(core.json('observe')['turn']==130,'canonical H130 missing')
        report['m3']='PASS'; cl3.write(out/'H130-ui.json',core.json('ui_state'))
        result['ui_states'][result['final_suffix']]=core.json('ui_state')
        for round_ in range(1,args.turns+1):
            for step in range(256):
                legal=core.json('legal_commands'); observation=core.json('observe')
                action=choose_mandatory(legal,observation)
                if action is None:
                    for unit in sorted(legal['units'],key=lambda u:u['id']):
                        if unit['can_continue_mission']:
                            action=next((a for a in legal['commands'] if a['type']=='continue_mission' and a['unit']==unit['id']),None)
                        elif unit['needs_order']:
                            for kind in ('fortify','sleep','skip'):
                                action=next((a for a in legal['commands'] if a['type']==kind and a['unit']==unit['id']),None)
                                if action: break
                        if action: break
                if action: submit(core,out,report,action)
                else:
                    cl3.require(any(a['type']=='end_turn' for a in legal['commands']),'M4 human checkpoint blocked without a qualified answer')
                    break
            else: raise ValueError('M4 exceeded 256 commands in one human turn')
            turn(core,out,report,mandatory=mandatory)
            observation=core.json('observe'); cl3.require(observation['turn']==130+round_,'M4 turn count differs')
            suffix=result['final_suffix']; result['ui_states'][suffix]=core.json('ui_state')
            result['turns'].append(dict(round=round_,turn=observation['turn'],boundary=suffix,private_bytes=cl3.private_bytes()))
            report['m4_turns']=round_; cl3.write(out/'run.json',report)
            print('M4',round_,observation['turn'],flush=True)
        state=core.json('ui_state'); checkpoint=out/'checkpoint.c5rt'
        if os.environ.get('CIV5_CL9_ROOT'):
            cl3.memory_gate.disk_wait('CL9 historical CL5 checkpoint writes',out/'disk-gates.jsonl')
        core.checked(core.dll.civ5core_save(core.handle,cl3.encoded(checkpoint)))
        report['save']=cl3.info(checkpoint); core.close()
        report['reload']=core.open(out/'reload',checkpoint,mods)
        core.json('observe')
        report['reload']['comparison']=cl3.compare_boundaries(out/'core',out/'reload',result['final_suffix'],'initial')
        actual=core.json('ui_state'); cl3.write(out/'before-save-ui.json',state); cl3.write(out/'reloaded-ui.json',actual)
        cl3.require(state==actual,'native UI state differs after v2 reload')
        report['reload']['ui_state']='PASS'; core.close()
        report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,result)
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); print('FAIL',error,flush=True)
    finally:
        core.close(); report['seconds']=time.perf_counter()-started; report['input_unchanged']=cl3.info(save)==report['input']
        cl3.write(out/'run.json',report)
    return 0 if report['status']=='PASS' else 1


if __name__=='__main__': raise SystemExit(main())
