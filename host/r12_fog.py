"""Compare native visible-path projections in paired, explicitly modified owner copies."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sqlite3
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from host.r12_probe import cl3, WORK


def projection(legal, kinds):
    return [row for row in legal['commands'] if row['type'] in kinds]


def query_control(core, out, legal):
    command=next(row for row in legal['commands'] if row['type']=='move_to')
    parts=command['request'].split();parts[1]='1';parts[5]='999999'
    wire=' '.join(parts)
    before,obs=cl3.boundary(out/'core','initial',core.json('observe'))
    reply=core.json('submit',wire.encode('ascii'))
    cl3.require(reply['status']=='rejected' and reply.get('error'),'missing foreign-unit refusal')
    suffix='step_'+str(reply['id'])
    after,next_obs=cl3.boundary(out/'core',suffix,core.json('observe'))
    unchanged=cl3.compare_paths(before,after)
    cl3.require(obs==next_obs,'query-control refusal changed observation')
    commands=[dict(kind='refusal',request=wire,reply=reply,unchanged=unchanged)]
    parts=next(row for row in legal['commands'] if row['type']=='skip')['request'].split()
    parts[1]='2';wire=' '.join(parts)
    reply=core.json('submit',wire.encode('ascii'))
    cl3.require(reply['status']=='ok','native Skip control failed')
    commands.append(dict(kind='skip',request=wire,reply=reply))
    suffix='step_'+str(reply['id'])
    cl3.boundary(out/'core',suffix,core.json('observe'))
    return dict(commands=commands,pending_dialogs=[],final_suffix=suffix,
        initial_legal=cl3.info(out/'legal.json'))



def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--case',choices=('baseline','hidden','unrevealed','city'))
    parser.add_argument('--city-control',action='store_true')
    args=parser.parse_args()
    cases=('baseline','city') if args.city_control else ('baseline','hidden','unrevealed')
    cl3.require(args.case is None or args.case in cases,'case does not match control')
    if args.city_control:
        copy_databases=cl3.copy_databases
        def laboratory_databases(directory):
            copy_databases(directory)
            with sqlite3.connect(directory/'gameplay.db') as db:
                changed=db.execute("UPDATE CustomModOptions SET Value=0 WHERE Name='CORE_DELAYED_VISIBILITY'").rowcount
                cl3.require(changed==1,'delayed visibility control option missing')
        cl3.copy_databases=laboratory_databases
    out,bundle=args.out.resolve(),args.bundle.resolve()
    cl3.require(WORK.resolve() in out.parents and not out.exists(),'fresh private output required')
    out.mkdir(parents=True)
    if not args.case:
        report=dict(status='RUNNING',cases={})
        for case in cases:
            command=[sys.executable,__file__,'--bundle',str(bundle),'--out',str(out/case),'--case',case]
            if args.city_control:command.append('--city-control')
            with (out/(case+'.log')).open('wb') as log:
                child=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
                code=child.wait()
            report['cases'][case]=dict(pid=child.pid,exit=code)
            cl3.write(out/'run.json',report)
        try:
            cl3.require(all(row['exit']==0 for row in report['cases'].values()),'a paired native case failed')
            baseline=cl3.read(out/'baseline/legal.json')
            paths=projection(baseline,('move_to','embark','disembark'))
            cl3.require(paths,'no native path controls')
            if args.city_control:
                city=cl3.read(out/'city/legal.json')
                report['controls']={case:cl3.read(out/case/'core/r12-fog-city-control.json') for case in ('baseline','city')}
                c=report['controls']['baseline'];target=c['target'];unit=c['unit']
                def target_path(legal):
                    matches=[x for x in projection(legal,('move_to',)) if x['unit']==unit and [x['x'],x['y']]==target]
                    cl3.require(len(matches)==1,'control destination missing')
                    return matches[0]['path']
                report['paths']={name:target_path(legal) for name,legal in [('baseline',baseline),('city',city)]}
                report['paths_equal']=report['paths']['baseline']==report['paths']['city']
                cl3.require(report['paths_equal'],'unrevealed enemy city changes preview')
            else:
                report['comparisons']={}
                for case in ('hidden','unrevealed'):
                    legal=cl3.read(out/case/'legal.json')
                    same=paths==projection(legal,('move_to','embark','disembark'))
                    report['comparisons'][case]=dict(paths_equal=same,tolerance=0,
                        legacy_move_equal=projection(baseline,('move',))==projection(legal,('move',)))
                    cl3.require(same,'native preview reveals '+case+' control')
                    cl3.require(report['comparisons'][case]['legacy_move_equal'], 'adjacent move query reveals '+case+' control')
                report['native_controls']={case:cl3.read(out/case/'core/r12-fog-control.json') for case in report['cases']}
                cl3.require(report['native_controls']['baseline']['ordinary_destination_allowed']
                    and not report['native_controls']['hidden']['ordinary_destination_allowed']
                    and report['native_controls']['hidden']['hidden_invisible'], 'ordinary native stacking control was not exercised')
            report['status']='PASS'
        except Exception as error:
            report.update(status='FAIL',error=str(error))
        cl3.write(out/'run.json',report)
        return 0 if report['status']=='PASS' else 1
    fixture=ROOT/('host/fixtures/r12_fog_city.lua' if args.city_control else 'host/fixtures/r12_fog.lua')
    shutil.copy2(fixture,out/'setup.lua');fixture=out/'setup.lua'
    os.environ.update(cl3.ENVIRONMENT,CIV5_R12_LAB_SCRIPT=str(fixture),CIV5_R12_LAB_CASE=args.case)
    save=cl3.WORK/'astra-cl0-20261010.Civ5Save';mods=out/'mods.json'
    cl3.write(mods,cl3.registry(save))
    report=dict(status='RUNNING',scope='paired loaded-copy laboratory; CORE_DELAYED_VISIBILITY=0 in copied DB' if args.city_control else 'paired loaded-copy laboratory',input=cl3.info(save),fixture=cl3.info(fixture),
        binaries=[cl3.info(p) for p in [bundle/'civ5host64.exe',*sorted(bundle.glob('*.dll'))]])
    core=cl3.Core(bundle,out)
    try:
        report['load']=core.open(out/'core',save,mods)
        obs=core.json('observe');legal=core.json('legal_commands')
        cl3.write(out/'legal.json',legal)
        cl3.require(core.json('observe')==obs and core.json('legal_commands')==legal,'query changed state or legal list')
        visible={(row['x'],row['y']) for row in obs['plots'] if row.get('visible')}
        for command in projection(legal,('move_to','embark','disembark')):
            cl3.require(all(tuple(plot[:2]) in visible for plot in command['path']['plots']),'path contains an invisible plot')
        result=query_control(core,out,legal)
        report['refusal']=result['commands'][0]
        core.close()
        report['laboratory_database']=cl3.info(out/'core/gameplay.db')
        report['host']=cl3.replay(bundle/'civ5host64.exe',out,save,mods,result)
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error))
    finally:
        core.close();cl3.write(out/'run.json',report)
    return 0 if report['status']=='PASS' else 1


if __name__=='__main__':
    raise SystemExit(main())
