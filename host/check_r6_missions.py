import argparse, json, os, subprocess, sys
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from stand.play import play
from stand.bench import run_episode as bench

def main():
    p=argparse.ArgumentParser(); p.add_argument('--out',required=True); p.add_argument('--host',default='host/out/x64/civ5host64.exe'); p.add_argument('--expect-error',action='store_true'); args=p.parse_args()
    out=(ROOT/args.out).resolve(); out.mkdir(parents=True)
    source=ROOT/'stand/evidence/r6-sonnet80.json'
    case=json.loads(source.read_text()); rows=case['commands']
    setup=SimpleNamespace(host=str((ROOT/args.host).resolve()),runtime=str(ROOT/'runtime/target/debug/civ5-runtime.exe'),
        load=None,dll=None,game=None,fixture='tiny_map.lua', db_source=str(ROOT/'host/work/modded.db'),text_source=str(ROOT/'host/work/localization.db'),timeout=3600)
    directory,cmd,native=play.prepare(setup,out); assert native
    report=dict(source=bench.stand.file_info(source), command=cmd, status='RUNNING',steps=[])
    def save(): (out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    with (out/'host.log').open('wb') as log:
        proc=subprocess.Popen(cmd,cwd=directory,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,env=dict(os.environ,CIV5_R1_JOURNAL_SUMMARY='2'))
        transport=bench.Transport(proc,3600)
        reply=transport.receive(); bench.audit_reply(directory,reply,0,'ready'); seq=0
        for row in rows:
            if row.get('command') is None: continue
            command=row['command']; seq=command['id']
            if row['step']==80:
                unit=next(u for u in reply['observation']['own']['units'] if u['id']==1003)
                expected=case['unit']
                assert unit==expected,(unit,expected)
                assert (unit['x'],unit['y'],unit['damage'],unit['promotion_ready'])==(9,3,28,True)
                report['exact_step80_unit']=unit; save()
            transport.send(command)
            try: reply=transport.receive()
            except RuntimeError:
                assert args.expect_error and row['step']==80
                proc.wait()
                report.update(status='REPRODUCED',session=json.loads((directory/'session_result.json').read_text()))
                assert 'move did not reach requested plot and spend moves' in report['session']['error']
                save(); return
            bench.audit_reply(directory,reply,seq)
            report['steps'].append(reply['step']); save()
            expected_status='rejected' if row['step']==80 else row['expected']
            assert reply['step']['status']==expected_status,(row['step'],reply['step'],expected_status)
            print('step',row['step'],reply['step'],flush=True)
        assert not args.expect_error
        seq+=1; transport.send(dict(version=1,op='action',id=seq,turn=10,phase='human_active',player=0,unit=1003,type='skip',x=-1,y=-1,symbol='-'))
        reply=transport.receive(); bench.audit_reply(directory,reply,seq,'ok')
        seq+=1; transport.send(dict(version=1,op='close',id=seq,player=0)); bench.audit_reply(directory,transport.receive(),seq,'closed')
        report.update(status='PASS',session=transport.finish(directory,[0,1]),save=bench.stand.file_info(directory/'checkpoint.c5rt'))
        from stand.play.check_scripted import inspect_save
        saved=inspect_save((directory/'checkpoint.c5rt').read_bytes())
        assert saved['numbers'][:2] == [10,0]
        assert saved['fields']['commands_sha256'] == bench.stand.sha256(saved['fields']['commands_path'])
        report['save_header']=dict(numbers=saved['numbers'],fields=saved['fields'])
        save()

if __name__=='__main__': main()
