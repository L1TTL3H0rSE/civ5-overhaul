"""CL7 legal/refused actions, owned-state invariants and exact standalone replay."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core
from host.cl5_probe.run import submit

CASES=['city_management','gold_unit','gold_building','faith_unit','faith_religious_unit','faith_building','tile_purchase',
       'great_work','golden_age','discover','hurry','academy','customs_house','manufactory','holy_site','citadel','culture_bomb',
       'religion_spread','religion_remove','trade_land','trade_sea','trade_home','trade_mission',
       'city_annex','city_puppet','city_raze','city_liberate','minor_gift_gold','minor_gift_unit','minor_bully_gold','minor_bully_unit','espionage']


class Unreachable(ValueError):
    pass


def exercise(core,out,report,case):
    def offered(kind,predicate=lambda a:True):
        legal=core.json('legal_commands')
        rows=[a for a in legal['commands'] if a['type']==kind and predicate(a)]
        if not rows: raise Unreachable('no native legal '+kind+' matching '+case)
        return rows[0]
    def send(action,expected):
        legal=core.json('legal_commands'); before=core.json('player_state');before_ui=core.json('ui_state')['native']
        action=dict(action,request=f'1 {legal["next_sequence"]} {legal["turn"]} human_active {legal["player"]} {action["unit"]} {action["type"]} {action["x"]} {action["y"]} {action["symbol"]}')
        reply=submit(core,out,report,action,expected); suffix='step_'+str(reply['id'])
        after=core.json('player_state'); report['core']['player_states'][suffix]=after
        report['core']['final_suffix']=suffix
        if expected=='rejected': cl3.require(before==after,'CL7 refusal changed native player state')
        else: cl3.require(before!=after or report['core']['commands'][-1]['ui_changed'],'CL7 accepted action has no measured native effect')
        if expected=='ok':
            kind=action['type']
            if kind=='city_purchase':
                balance='gold_times100' if action['y']==2 else 'faith_times100'
                cl3.require(after[balance]<before[balance],'native purchase did not debit its currency')
                with sqlite3.connect((cl3.WORK/'modded.db').resolve().as_uri()+'?mode=ro',uri=True) as db:
                    if action['x']==0:
                        unit_type=db.execute('SELECT ID FROM Units WHERE Type=?',(action['symbol'],)).fetchone()[0]
                        old={u['id'] for u in before['units']}
                        cl3.require(any(u['id'] not in old and u['type']==unit_type for u in after['units']),'purchased native unit absent')
                    else:
                        building,building_class=db.execute('SELECT b.ID,c.ID FROM Buildings b JOIN BuildingClasses c ON c.Type=b.BuildingClass WHERE b.Type=?',(action['symbol'],)).fetchone()
                        prior=next(c for c in before['cities'] if c['id']==action['unit']);current=next(c for c in after['cities'] if c['id']==action['unit'])
                        old_count=sum(b[1] for b in prior['buildings'] if b[0]==building);new_count=sum(b[1] for b in current['buildings'] if b[0]==building)
                        cl3.require(new_count>old_count or building_class in set(current['building_investments'])-set(prior['building_investments']),'neither purchased building nor native investment appeared')
            elif kind=='great_work':cl3.require(after['great_works']>before['great_works'],'great work count did not increase')
            elif kind=='golden_age':cl3.require(after['golden_age_turns']>before['golden_age_turns'] or after['golden_age_progress_times100']>before['golden_age_progress_times100'],'neither golden age duration nor native progress increased')
            elif kind=='discover':cl3.require(after['technologies']!=before['technologies'] or after['overflow_research_times100']>before['overflow_research_times100'] or core.json('ui_state')['native']['free_techs']>before_ui['free_techs'],'native science or technology state did not change')
            elif kind=='hurry':
                after_ui=core.json('ui_state')['native']
                cl3.require(after_ui['cities']!=before_ui['cities'],'native city production did not change')
            elif kind in ('religion_spread','religion_remove'):
                cl3.require([c['religions'] for c in before['cities']]!=[c['religions'] for c in after['cities']],'native religious followers or pressure did not change')
                if kind=='religion_spread' and any(u['id']==action['unit'] and not u['dead'] for u in after['units']):
                    reset=[e for e in report['core']['commands'][-1].get('callbacks',[]) if e['name']=='engine.GameplayUnitResetAnimationState']
                    cl3.require(len(reset)==1 and reset[0]['payload']==[dict(name='pThisUnit',type='ICvUnit1*',value=dict(player=after['player'],id=action['unit']))],'live religious unit did not publish its exact animation-reset request')
            elif kind=='trade_route':
                fresh=[r for r in after['routes'] if r['id'] not in {a['id'] for a in before['routes']}]
                route=['INTERNATIONAL','FOOD','PRODUCTION','WONDER_RESOURCE','INTERNAL_GOLD'].index(action['symbol'])
                cl3.require(any(r['target']==[action['x'],action['y']] and r['type']==route for r in fresh),'chosen native route absent')
            elif kind=='city_liberate':cl3.require(not any(c['id']==action['unit'] for c in after['cities']),'liberated city still owned')
            elif kind in ('tile_purchase','city_focus','city_avoid_growth','specialist_auto','city_raze'):
                city=next((c for c in after['cities'] if c['id']==action['unit']),None)
                if kind=='tile_purchase':cl3.require(city and any(p[1:3]==[action['x'],action['y']] and p[3]==after['player'] for p in city['plots']),'purchased plot not owned')
                elif kind=='city_raze':cl3.require(city is None or city['razing'],'native razing state absent')
                else:
                    key={'city_focus':'focus','city_avoid_growth':'avoid_growth','specialist_auto':'no_auto_specialists'}[kind]
                    cl3.require(city and city[key]==(1-action['x'] if kind=='specialist_auto' else action['x']),'city management value differs')
            elif kind in ('city_annex','city_puppet'):
                city=next(c for c in after['cities'] if c['id']==action['unit'])
                cl3.require(not city['capture_pending'] and city['puppet']==(kind=='city_puppet'),'native capture choice not applied')
            elif kind=='minor_gift_gold':cl3.require(after['gold_times100']==before['gold_times100']-100*action['y'],'gold gift debit differs')
            elif kind=='minor_bully_gold':cl3.require(after['gold_times100']>before['gold_times100'],'tribute did not credit gold')
            elif kind in ('spy_move','spy_recall'):
                spy=next(s for s in after['spies'] if s['id']==action['unit'])
                if kind=='spy_recall':cl3.require([spy['x'],spy['y']]==[-1,-1],'spy was not recalled')
                else:cl3.require(spy['x']>=0 and spy['y']>=0 and spy['diplomat']==(action['symbol']=='DIPLOMAT'),'spy mode or placement differs')
            report['core']['commands'][-1]['player_fields_changed']=[key for key in before if before[key]!=after[key]]
        return reply
    def pair(action,bad=None,label=None):
        bad=bad or dict(action,unit=2147483647)
        refused=send(bad,'rejected'); legal=send(action,'ok')
        report['groups'].append(dict(name=label or case,status='PASS',legal=legal['id'],refused=refused['id'],refusal_unchanged=True))
    if case=='city_management':
        for kind in ('city_focus','city_avoid_growth','specialist_auto','specialist_add','specialist_remove'):
            action=offered(kind,lambda a:a['unit']==1174)
            city=next(c for c in core.json('player_state')['cities'] if c['id']==1174)
            if kind=='city_focus': bad=dict(action,x=city['focus'])
            elif kind=='city_avoid_growth': bad=dict(action,x=city['avoid_growth'])
            elif kind=='specialist_auto': bad=dict(action,x=1-city['no_auto_specialists'])
            else: bad=dict(action,symbol='BUILDING_GRANARY')
            pair(action,bad,label=kind)
        action=offered('worked_tile',lambda a:a['unit']==1174 and a['x']>0)
        pair(action,label='worked_tile')
    elif case in ('gold_unit','gold_building','faith_unit','faith_religious_unit','faith_building'):
        currency=2 if case.startswith('gold') else 5
        order=0 if case.endswith('unit') else 1
        religious={'UNIT_MISSIONARY','UNIT_INQUISITOR','UNIT_SPAIN_INQUISITOR','UNIT_PROPHET'}
        action=offered('city_purchase',lambda a:a['x']==order and a['y']==currency and a['unit']==1174
            and (case!='faith_unit' or a['symbol'] not in religious)
            and (case!='faith_religious_unit' or a['symbol'] in religious))
        pair(action,dict(action,symbol='UNIT_GREAT_GENERAL' if order==0 else 'BUILDING_PALACE'))
    elif case in ('academy','customs_house','manufactory','holy_site','citadel'):
        action=offered('build',lambda a:a['symbol']=='BUILD_'+case.upper())
        pair(action,dict(action,symbol='BUILD_NOT_IN_DATABASE'))
    elif case in ('trade_land','trade_sea'):
        wanted=132 if case=='trade_land' else 131
        units={u['id'] for u in core.json('player_state')['units'] if u['type']==wanted}
        action=offered('trade_route',lambda a:a['unit'] in units)
        origin=next(u for u in core.json('player_state')['units'] if u['id']==action['unit'])
        pair(action,dict(action,x=origin['x'],y=origin['y']))
    elif case=='espionage':
        action=offered('spy_move',lambda a:a['symbol']=='SPY' and a['x']!=0)
        pair(action,label='spy_place')
        action=offered('spy_move',lambda a:a['symbol']=='SPY' and a['x']!=0)
        pair(action,label='spy_move')
        pair(offered('spy_recall'),label='spy_recall')
        pair(offered('spy_move',lambda a:a['symbol']=='DIPLOMAT'),label='spy_diplomat')
    else:
        try:
            action=offered(case,lambda a:case!='minor_gift_gold' or a['y']==100)
        except Unreachable:
            if case in ('city_raze','culture_bomb'):
                state=core.json('player_state')
                entity=next(c['id'] for c in state['cities'] if c['capture_pending']) if case=='city_raze' else state['units'][0]['id']
                refused=send(dict(type=case,unit=entity,x=-1,y=-1,symbol='-'),'rejected')
                report['groups'].append(dict(name=case,status='NOT RUN',legal=None,refused=refused['id'],refusal_unchanged=True))
                # A real existing command gives both hosts a nonempty journal; the missing action stays NOT RUN.
                control=send(offered('production_pop'),'ok')
                report['unreachable_replay_control']=dict(type='production_pop',id=control['id'],counts_as_legal_missing_action=False)
            raise
        if case in ('great_work','golden_age','discover','hurry','trade_mission','religion_spread','religion_remove','culture_bomb'):
            bad=dict(action,unit=1002)
        elif case.startswith('minor_'): bad=dict(action,x=0)
        elif case.startswith('city_'): bad=dict(action,unit=1174)
        else: bad=dict(action,x=2147483647)
        pair(action,bad)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--case',choices=CASES)
    parser.add_argument('--only',nargs='+',choices=CASES)
    parser.add_argument('--worker',action='store_true')
    parser.add_argument('--stop-on-failure',action='store_true')
    parser.add_argument('--resume',type=Path,help='Completed prior qualification on exactly these binaries; retain only PASS rows')
    parser.add_argument('--resume-sources',type=Path,help='Pre-edit archive manifest of the prior five probe sources')
    args=parser.parse_args();out=args.out.resolve();bundle=args.bundle.resolve()
    cl3.require((ROOT/'host/work/cl7').resolve() in out.parents and not out.exists(),'fresh private CL7 output required')
    out.mkdir(parents=True)
    os.environ.update(cl3.ENVIRONMENT,CIV5_CL7_ROOT='D:/civ5-cl7-20261012',CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    if not args.worker:
        reports=[];binaries=[cl3.info(bundle/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        sources=[cl3.info(ROOT/name) for name in ('host/cl7_probe/cases.py','host/cl7_probe/lab.cpp','host/cl3_probe/run.py','host/cl5_probe/run.py','host/cl5_probe/interactive.py')]
        summary=dict(status='RUNNING',completed=False,binaries=binaries,probe_sources=sources,results=reports)
        if args.resume:
            from host.cl7_probe.regressions import retained_cl7
            cl3.require(args.resume_sources is not None,'resume requires a sealed source archive')
            previous=cl3.read(args.resume/'summary.json')
            cl3.require(not previous.get('retained_qualifications'),'one resume generation only')
            accepted=retained_cl7(args.resume,None,binaries,cl3.read(args.resume_sources))
            reports.extend(row for row in previous['results'] if accepted['cl7-case-'+row['case']]['status']=='PASS')
            summary['retained_qualifications']=[dict(parent=cl3.info(args.resume/'summary.json'),sources=cl3.info(args.resume_sources),cases=[r['case'] for r in reports])]
        cl3.write(out/'summary.json',summary)
        for case in (args.only or ([args.case] if args.case else CASES)):
            if any(row['case']==case for row in reports):continue
            target=out/case;start=time.perf_counter()
            with (out/(case+'.log')).open('wb') as log:
                child=subprocess.Popen([sys.executable,__file__,'--bundle',str(bundle),'--out',str(target),'--case',case,'--worker'],stdout=log,stderr=subprocess.STDOUT)
                code=child.wait()
            report=cl3.read(target/'run.json') if (target/'run.json').exists() else dict(status='FAIL',error='no worker report')
            if code or report['status']=='RUNNING': report.update(status='FAIL',error=report.get('error') or 'worker did not finalize with exit 0')
            report.update(exit=code,seconds=time.perf_counter()-start);cl3.write(target/'run.json',report)
            reports.append(dict(case=case,status=report['status'],exit=code,seconds=report['seconds'],groups=report.get('groups',[]),error=report.get('error'),report=cl3.info(target/'run.json')))
            cl3.write(out/'summary.json',summary);print(case,report['status'],report.get('error'),flush=True)
            if args.stop_on_failure and report['status']=='FAIL':break
        cl3.require([cl3.info(r['path']) for r in binaries]==binaries,'bundle changed during probe')
        cl3.require([cl3.info(r['path']) for r in sources]==sources,'probe sources changed during qualification')
        summary.update(completed=True,status='FAIL' if any(r['status']=='FAIL' for r in reports) else 'PARTIAL' if any(r['status']=='NOT RUN' for r in reports) else 'PASS')
        cl3.write(out/'summary.json',summary)
        return int(any(r['status']=='FAIL' for r in reports))
    for key in ('CIV5_CL5_LAB_CASE','CIV5_R12_LAB_SCRIPT','CIV5_R12_LAB_CASE','CIV5_CL6_SELECTION_LAB'): os.environ.pop(key,None)
    os.environ['CIV5_CL7_LAB_CASE']=args.case
    extra_setup=None
    if args.case=='faith_unit':
        script=out/'holy-city-setup.lua'
        script.write_text('local c=Players[0]:GetCapitalCity(); local r=c:GetReligiousMajority(); assert(r>0); Game.SetHolyCity(r,c); assert(Game.GetHolyCityForReligion(r,0):GetID()==c:GetID())\n',encoding='utf-8')
        os.environ['CIV5_R12_LAB_SCRIPT']=str(script);extra_setup=cl3.info(script)
    save=cl3.WORK/'astra-cl0-20261010.Civ5Save';mods=out/'mods.json';cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',case=args.case,scope='explicit native setup on loaded owner T139 copy',input=cl3.info(save),
        lab_setup=cl3.info(ROOT/'host/cl7_probe/lab.cpp'),extra_setup=extra_setup,groups=[],core=dict(commands=[],pending_dialogs=[],ui_states={},player_states={},capture_ui_callback_names=['engine.GameplayUnitResetAnimationState']))
    if args.case in ('faith_unit','faith_building'):
        report['setup_note']='Loaded-copy only: if no existing belief domain permits the purchase, add the loaded '+('BELIEF_HEATHEN_CONVERSION' if args.case=='faith_unit' else 'BELIEF_CATHEDRALS')+' to an existing full religion in memory; input save and rules database remain unchanged.'
        if args.case=='faith_unit':report['setup_note']+=' Set that religion holy city to the copied human capital through the existing native Lua setter, to satisfy the enhancer ownership predicate.'
    cl3.write(out/'run.json',report);core=None
    try:
        core=Core(bundle,out);cl3.signature(core.dll,'civ5core_player_state',c.c_char_p,[c.c_uint64])
        report['core']['load']=core.open(out/'core',save,mods)
        report['core']['ui_states']['initial']=core.json('ui_state');report['core']['player_states']['initial']=core.json('player_state')
        cl3.write(out/'initial-legal.json',core.json('legal_commands'));report['initial_legal']=cl3.info(out/'initial-legal.json');cl3.write(out/'run.json',report)
        exercise(core,out,report,args.case)
        core.close();report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,report['core'])
        if args.case=='religion_spread':
            paths=[out/family/'animation_resets.jsonl' for family in ('core','host')]
            cl3.require(all(p.exists() for p in paths) and paths[0].read_bytes()==paths[1].read_bytes(),'animation-reset request journals differ or are absent')
            report['animation_reset_requests']=dict(status='PASS',rendering='NOT RUN',receipts=[cl3.info(p) for p in paths])
        if args.case=='minor_bully_gold':
            paths=[out/family/'steam_stat_unavailable.jsonl' for family in ('core','host')]
            cl3.require(all(p.exists() for p in paths) and paths[0].read_bytes()==paths[1].read_bytes(),'unavailable Steam statistic journals differ or are absent')
            rows=[json.loads(line) for line in paths[0].read_text().splitlines()]
            cl3.require(len(rows)==2 and [r['operation'] for r in rows]==['get','set'] and all(r['available'] is False and r['returned'] is False and r['persisted'] is False for r in rows),'Steam statistic provider failure was not explicit')
            cl3.require(rows[0]['requested_value'] is None and rows[1]['requested_value']>0,'Steam statistic failure journal fabricated a read or omitted tribute')
            report['unavailable_steam_stat']=dict(id='CL7-42',status='UNAVAILABLE',receipts=[cl3.info(p) for p in paths])
        report['status']='PASS'
    except Unreachable as error:
        report.update(status='NOT RUN',error=str(error),measured_state=core.json('player_state'))
        candidates=core.json('legal_commands')['commands']
        report['offered_counts']={kind:sum(a['type']==kind for a in candidates) for kind in sorted({a['type'] for a in candidates})}
        if args.case=='culture_bomb':
            with sqlite3.connect((cl3.WORK/'modded.db').resolve().as_uri()+'?mode=ro',uri=True) as db:
                report['rule_measurement']=dict(units_with_culture_bomb_radius=db.execute('SELECT COUNT(*) FROM Units WHERE CultureBombRadius>0').fetchone()[0],
                    maximum_culture_bomb_radius=db.execute('SELECT MAX(CultureBombRadius) FROM Units').fetchone()[0])
        if report['core']['commands']:
            try:
                core.close();report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,report['core'])
            except Exception as replay_error:
                report.update(status='FAIL',error='Unreachable-case refusal replay: '+str(replay_error))
    except Exception as error:
        report.update(status='FAIL',error=str(error));print('FAIL',error,flush=True)
    finally:
        if core: core.close()
        report['input_unchanged']=cl3.info(save)==report['input']
        if not report['input_unchanged']: report.update(status='FAIL',error='input changed')
        cl3.write(out/'run.json',report)
    return int(report['status']=='FAIL')


if __name__=='__main__': raise SystemExit(main())
