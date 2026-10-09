"""Frozen R5 turn-52 replay through Rust; a nested choice keeps all full-turn guards."""
import argparse,json,os,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stand.play import play
from stand.bench import run_episode as bench


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--host',required=True);p.add_argument('--out',required=True);p.add_argument('--choice',type=int,choices=[1,2],default=2)
    p.add_argument('--load');p.add_argument('--skip-commands',type=int,default=0);args=p.parse_args()
    assert args.skip_commands>=0 and (args.load or args.skip_commands==0)
    out=(ROOT/args.out).resolve();out.mkdir(parents=True)
    case=ROOT/'stand/evidence/r6-diplomacy52.json';fixture=json.loads(case.read_text())
    setup=SimpleNamespace(host=args.host,runtime=str(ROOT/'runtime/target/debug/civ5-runtime.exe'),load=args.load,dll=None,game=None,fixture='tiny_map.lua',db_source=str(ROOT/'host/work/modded.db'),text_source=str(ROOT/'host/work/localization.db'),timeout=3600)
    directory,cmd,native=play.prepare(setup,out);assert native
    report=dict(status='RUNNING',source=bench.stand.file_info(case),command=cmd,skipped_prefix=args.skip_commands)
    def save(): (out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    with (out/'host.log').open('wb') as log:
        proc=subprocess.Popen(cmd,cwd=directory,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,env=dict(os.environ,CIV5_R1_JOURNAL_SUMMARY='2'))
        transport=bench.Transport(proc,3600);reply=transport.receive();bench.audit_reply(directory,reply,0,'ready')
        commands=fixture['commands'][args.skip_commands:];assert commands
        for seq,line in enumerate(commands,1):
            fields=line.split();assert int(fields[0])==seq+args.skip_commands
            request=dict(op='action',version=1,id=seq,turn=int(fields[1]),phase=fields[2],player=int(fields[3]),unit=int(fields[4]),type=fields[5],x=int(fields[6]),y=int(fields[7]),symbol=fields[8])
            transport.send(request);reply=transport.receive();bench.audit_reply(directory,reply,seq,'pending' if seq==len(commands) else 'ok')
            if seq%10==0:print(seq,reply['observation']['turn'],flush=True)
        obs=reply['observation'];assert obs['turn']==52 and not obs['viewer']['can_issue_commands']
        dialog=obs['choices']['diplomacy'];assert len(dialog)==1 and dialog[0]['state']==28 and dialog[0]['from']==1
        report['pending']=dialog;save()
        # Close is refused while the turn is incomplete; this exercises recovery without dropping a guard.
        seq+=1;transport.send(dict(op='close',version=1,id=seq,player=0));reply=transport.receive();bench.audit_reply(directory,reply,seq,'rejected')
        assert reply['observation']==obs;report['refusal']=reply['step'];save()
        seq+=1;transport.send(dict(op='action',version=1,id=seq,turn=52,phase='diplomacy',player=0,unit=-1,type='diplomacy_choice',x=1,y=args.choice,symbol='-'))
        reply=transport.receive();bench.audit_reply(directory,reply,seq,'ok');assert reply['observation']['turn']==53
        assert not reply['observation']['choices']['diplomacy'];report['completed_turn']=53
        unit=next(u for u in reply['observation']['own']['units'] if u['moves']>0)
        seq+=1;transport.send(dict(op='action',version=1,id=seq,turn=53,phase='human_active',player=0,unit=unit['id'],type='skip',x=-1,y=-1,symbol='-'))
        bench.audit_reply(directory,transport.receive(),seq,'ok')
        seq+=1;transport.send(dict(op='close',version=1,id=seq,player=0));bench.audit_reply(directory,transport.receive(),seq,'closed')
        report.update(status='PASS',session=transport.finish(directory,[0,1]),save=bench.stand.file_info(directory/'checkpoint.c5rt'),acknowledgments=[json.loads(s) for s in (directory/'diplomacy.jsonl').read_text().splitlines()],audit='PASS')
        assert report['acknowledgments'][0]['choice']==args.choice
        from stand.play.check_scripted import inspect_save
        header=inspect_save((directory/'checkpoint.c5rt').read_bytes());assert header['numbers'][:2]==[53,0]
        report['save_header']=dict(numbers=header['numbers'],fields=header['fields'])
        assert not bench.stand.check_observation_run(directory,[0,1]);save()
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
