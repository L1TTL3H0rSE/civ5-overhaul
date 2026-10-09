"""Native event refusals, observed legality, continuation and save on the copied B1 load."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/'host'))
from stand.bench import agent, run_episode as bench
from check_r2_save import inspect_save


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host',type=Path,required=True); p.add_argument('--load',type=Path,required=True); p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(); host=args.host.resolve(); out=args.out.resolve(); out.mkdir(parents=True)
    assert bench.is_x64(host)
    for a,b in [('modded.db','gameplay.db'),('localization.db','localization.db')]: bench.stand.sqlite_copy(str(ROOT/'host/work'/a),str(out/b))
    shutil.copyfile(args.load,out/'input.Civ5Save')
    assert bench.stand.sha256(out/'input.Civ5Save') == '664f41202db575b76d6e03fc523b5a574f394858f1a1ae267fa259d97b67020d'
    cmd=[str(host),'--dll',str(host.parent/'CvGameCore_Expansion2.dll'),'--out',str(out),'--db',str(out/'gameplay.db'),
         '--text',str(out/'localization.db'),'--game',str(host.parent),'--mode','load','--save',str(out/'input.Civ5Save'),
         '--command','none','--session','stdio','--intro-greeting','close','--observe-players','0,1','--observation-version','2','--save-out',str(out/'checkpoint.c5rt')]
    report=dict(status='RUNNING',command=cmd,steps=[])
    with (out/'host.log').open('wb') as log:
        proc=subprocess.Popen(cmd,cwd=out,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,env=dict(os.environ,CIV5_R1_JOURNAL_SUMMARY='2'))
        reply=json.loads(proc.stdout.readline()); assert reply['status']=='ready'; seq=0
        def view(reply,player=0):
            suffix=Path(reply['snapshot']).stem.removeprefix('snap_')
            return json.loads((out/f'obs_{suffix}_p{player}.json').read_text())
        obs=view(reply)
        def action(command,expected):
            nonlocal reply,obs,seq
            before=reply; seq+=1; wire=bench.wire_command(command,seq,obs)
            if command['type'] in ('production','train','project','process'):
                wire['unit']=next(c['id'] for c in obs['own']['cities'] if (c['x'],c['y'])==(wire['x'],wire['y']))
            request=' '.join(str(v) for v in [1,seq,wire['turn'],wire['phase'],wire['player'],wire['unit'],wire['type'],wire['x'],wire['y'],wire['symbol']])
            proc.stdin.write((request+'\n').encode());proc.stdin.flush()
            reply=json.loads(proc.stdout.readline());assert reply['status']==expected,(request,reply)
            if expected=='rejected':
                assert all(view(before,p)==view(reply,p) for p in (0,1))
            obs=view(reply);agent.validate_observation(obs)
            report['steps'].append(dict(request=request,reply=reply));(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
        def choice(event,option):return dict(type='event_choice',unit=-1,params=dict(event=event,choice=option))
        action(choice(0,1),'rejected')
        action(dict(type='league_enact',unit=-1,params=dict(resolution=999999,choice=-1)),'rejected')
        action(dict(type='league_repeal',unit=-1,params=dict(resolution=999999)),'rejected')
        while obs['turn']<5:
            c=agent.decide(obs)['command'];assert c;action(c,'ok')
        assert obs['mandatory']['blocking_type']==26
        report['event_observation']=obs['choices']['events']
        event=obs['choices']['events'][0];assert event['id']==0 and [o['id'] for o in event['options']]==[1,2]
        action(choice(0,3),'rejected')  # Real parent, but faith choice's native preconditions are false.
        action(choice(0,1),'ok');assert not obs['choices']['events']
        action(choice(0,1),'rejected')
        unit=next(u for u in obs['own']['units'] if u['moves']>0)
        action(dict(type='skip',unit=unit['id'],params={}), 'ok')
        seq+=1;proc.stdin.write(f'1 {seq} close\n'.encode());proc.stdin.flush();assert json.loads(proc.stdout.readline())['status']=='closed'
        proc.stdin.close();code=proc.wait();assert code==0
    assert not bench.stand.check_observation_run(str(out),[0,1])
    saved=inspect_save((out/'checkpoint.c5rt').read_bytes());assert saved['numbers'][:2]==[5,0]
    report.update(status='PASS',exit=code,audit='PASS',save=bench.stand.file_info(out/'checkpoint.c5rt'),save_header=dict(numbers=saved['numbers'],fields=saved['fields']))
    (out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
