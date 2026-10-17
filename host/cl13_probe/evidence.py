"""Assemble the bounded CL13 evidence index (<= 1 MiB); raw runs stay in the E area."""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path
from common import ROOT,WORK,STORAGE,cl3,configure,usage

OUT=ROOT/'stand/evidence/cl13-response-window.json'


def jsonl(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()] if Path(path).is_file() else []


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def pair(row):
    return dict(changed_bytes=row['changed_bytes'],span_count=row['span_count'],before=row['before'],after=row['after'])


def native(name):
    run=cl3.read(WORK/name/'run.json')
    decisions=[]
    for row in run['decisions']:
        rr=row['response_reads']
        decisions.append(dict(speaker=row['speaker'],state=row['state'],pending_id=row['pending']['id'],
            window_reads=[dict(operation=r['operation'],value_sha256=digest(r['value']),**pair(r)) for r in row['reads']],
            response_reads=dict(response_refused_without_answer=rr['response_refused_without_answer'],error=rr['error'],
                after_staged_clear=rr['after_staged_clear'],values_equal_outside_response=rr['values_equal_outside_response'],
                values_sha256=digest(rr['values']),**pair(rr)),
            atomic_refusals=row['atomic_ui_refusals'],argument_refusals=len(row['argument_refusals']),
            unlisted_native_refusals=row['unlisted_refusals']['count'],
            answer_request=row['answer_request'],answer_chain_completed=bool(row['answer_chain_values']),
            discussion_source={k:v for k,v in row.get('discussion_source',{}).items() if k!='body'} or None))
    final=run['final']
    return dict(run=cl3.info(WORK/name/'run.json'),status=run['status'],binaries=run['binaries'],input=run['input'],
        operations={k:run['operations'][k] for k in ('response_reads','after_staged_clear','callback_reads','callback_effects')},
        decisions=decisions,final=dict(turn=final['turn'],status=final['status'],decision_kind=final.get('decision_kind'),
            blocking_type=final.get('blocking_type')),standalone_replay={k:run['replay'][k] for k in ('status','final_raw_bytes_equal','seconds')})


def client(name):
    bounded=cl3.read(WORK/(name+'-bounded.json'));out=Path(bounded['native']['out'])
    calls=cl3.read(out/'m2-calls.json');seen={}
    for r in calls:
        if r.get('event')=='Events.AILeaderMessage' and r.get('api')=='Lua.callback':
            seen.setdefault('%d,%d'%tuple(r['args'][:2]),r['args'][2])
    vectors=cl3.read(ROOT/'stand/evidence/cl12-localization-vectors.json')['vectors']
    original=next(v['expected']['result'] for v in vectors if v['id']=='CL12-NESTED-TEXT.01')
    return dict(receipt=cl3.info(WORK/(name+'-bounded.json')),client_exe=cl3.read(WORK/'cl13-deploy-01-deployment.json')['client'],
        deployment=cl3.info(WORK/'cl13-deploy-01-deployment.json'),build=cl3.info(WORK/'cl13-client-build-client.json'),
        exit=bounded['native']['exit'],physical=bounded['native']['physical'],status=bounded['status'],reason=bounded['reason'],
        decisions_completed=bounded['decisions_completed'],actions_completed=bounded['actions_completed'],
        checkpoints=bounded['checkpoints'],responses=bounded['responses'],
        leader_callbacks=[dict(args=r['args'][:2],context=r['context'],completed=r.get('completed')) for r in bounded['callbacks']],
        pending_callback_failures=bounded['pending_callback_failures'],last_control_query=bounded['last_control_query'],
        ai_progress_failure_count=bounded['ai_progress_failure_count'],
        delivered_text=seen,france=dict(delivered=seen.get('9,12'),original=original,equal=seen.get('9,12')==original,
            original_source='CL12-NESTED-TEXT.01 (retained A5 displayed text)'),
        frame_leader_2=cl3.info(out/'m3-frame-T128-leader-2.png'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ledger');parser.add_argument('--status',required=True)
    args=parser.parse_args();configure()
    build=cl3.read(WORK/'build-01.json')
    gates=jsonl(WORK/'memory-gates.jsonl');waits={}
    for g in gates:
        if g['wait_seconds']:waits.setdefault(g['command'],dict(waits=0,minimum_mb=g['minimum_mb'],min_free_mb=1e9))
        if g['wait_seconds']:
            w=waits[g['command']];w['waits']+=1;w['min_free_mb']=min(w['min_free_mb'],g['free_commit_mb'])
    disk=jsonl(WORK/'disk-gates.jsonl')
    report=dict(task='CL13',status=args.status,generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        branch='codex/CL13',launch_head='7d5a173',
        head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        native=native('state13-03'),client=client('cl13-m3-01'),
        client_font_rerun=dict(client('cl13-m3-02'),font_tier=cl3.info(WORK/'font-tier.json'),
            scope='Same unchanged client after the existing C7d x2 font selection in private CL13 profiles only'),
        localization=dict(run=cl3.info(WORK/'localization-01/run.json'),**{k:cl3.read(WORK/'localization-01/run.json')[k] for k in ('status','rows')}),
        build=dict(receipt=cl3.info(WORK/'build-01.json'),status=build['status'],
            commands=[dict(name=c['name'],exit=c['exit'],seconds=round(c['seconds'],1)) for c in build['commands']],
            sources=len(build['sources']),prepare=cl3.info(WORK/'prepare.json'),refresh_aborts=cl3.info(WORK/'refresh-aborts.json'),
            commit_limit=jsonl(WORK/'commit-limit.jsonl')),
        bundle=dict(path='E:/civ5-cl13-20261017/host-out/cl13',sha256sums=(ROOT/'host/out/cl13/SHA256SUMS').read_text().splitlines()),
        gates=dict(memory_waits=waits,memory_rows=len(gates),engine_memory_gates=jsonl(WORK/'engine-memory-gates.jsonl'),
            disk_rows=len(disk),disk_waits=sum(1 for d in disk if d.get('wait_seconds')),
            min_c_free_gb=min(d.get('c_free_gb',1e9) for d in disk),min_e_free_gb=min(d.get('e_free_gb',1e9) for d in disk),
            rules='compile/link 6144 MB; 43-civ link 6144 MB (CL13 brief); native start/open/load 4096 MB; in-process 1024 MB; C>=30 GiB, E>=100 GiB, task<40 GiB; 60 s waits'),
        disk_usage_bytes=usage())
    if args.ledger:
        ledger=cl3.read(Path(args.ledger))
        report['regressions']=dict(receipt=cl3.info(Path(args.ledger)),counts=ledger['counts'],
            cl11_prior_pass=ledger['cl11_prior_pass'],rows=[dict(name=r['name'],status=r['status'],
                reason=(r.get('reason') or '')[:240]) for r in ledger['results']])
    cl3.write(OUT,report);size=OUT.stat().st_size;assert size<=1024*1024,size
    print('PASS evidence',size,'bytes')


if __name__=='__main__':main()
