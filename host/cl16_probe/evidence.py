"""Assemble the bounded CL16 evidence index (<= 1 MiB); raw runs stay in the E area."""
import argparse
from collections import Counter
import json
import time
from common import ROOT,WORK,cl3

OUT=ROOT/'stand/evidence/cl16-r129-window.json'


def step(row):
    natives=row.get('natives')
    result=dict(step=row['step'],ok=row['ok'],changed_bytes=row['changed_bytes'],span_count=row.get('span_count'),
        before_sha256=row['before']['sha256'],after_sha256=row['after']['sha256'],value=json.dumps(row['value'])[:400])
    if natives is not None:
        result.update(native_calls=len(natives),distinct=len({n['name'] for n in natives}),
            by_name=dict(Counter(n['name'] for n in natives).most_common()),refused=row['refused'])
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--probe',default='state16-04')
    parser.add_argument('--client',default='cl16-m3-01');parser.add_argument('--ledger');parser.add_argument('--status',required=True)
    args=parser.parse_args()
    run=cl3.read(WORK/args.probe/'run.json');tail=cl3.read(WORK/args.probe/'r129.json')
    requests=[json.loads(l)['request'] for l in (WORK/args.probe/'core/core_requests.jsonl').read_text().splitlines()]
    native=cl3.read(WORK/(args.client+'-native.json'))
    from pathlib import Path
    m3=Path(native['out'])/'m3-ui-run.json'
    m3=cl3.read(m3) if m3.is_file() else {}
    report=dict(task='CL16',status=args.status,generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        branch='codex/CL16',launch_head='bb75d2c',
        probe=dict(name=args.probe,status=run['status'],receipt=cl3.info(WORK/args.probe/'run.json'),
            r129_receipt=cl3.info(WORK/args.probe/'r129.json'),binaries=run['binaries'],input=run['input'],
            t128_answers=[d['answer_request'] for d in run['decisions']],
            commands=requests,setup={k:v for k,v in tail['setup'].items() if k!='load_refused'},
            harness=tail['setup']['harness'],sources=dict(notification=tail['notification_source'] and {k:v for k,v in tail['notification_source'].items() if k!='body'},
                cityview=tail['setup']['cityview_source'],goodbye={k:v for k,v in tail['goodbye_source'].items() if k!='body'}),
            production_notification=tail['production_notification'],popup=tail['popup'],
            notification_click={k:v for k,v in tail['notification_click'].items()},
            library_click=dict({k:v for k,v in tail['library_click'].items() if k!='natives'},
                natives=[n['name'] for n in tail['library_click']['natives']]),
            continuation=tail['continuation'],idle=tail['idle'],end_turn=tail['end_turn'],h130=tail['h130'],
            goodbye=step(tail['goodbye'])|dict(commands=tail['goodbye']['commands']),
            steps=[step(s) for s in tail['steps']],cityview_refused_names=tail['cityview_refused_names'],
            missing_globals=tail['missing_globals']),
        cl16=dict(rows=[step(r)|dict(commands=r.get('commands')) for r in tail['cl16']],
            refused_names=tail['cl16_refused_names'],read_names=tail['cl16_read_names'],listener_errors=tail['cl16_listener_errors'],
            load_active_player=dict({k:v for k,v in tail['setup']['active_player_event'].items() if k!='rows'},
                pair=step(tail['setup']['active_player_event']['rows'][0])),
            context_sources=tail['setup']['context_sources'],init_listener_errors=tail['setup']['init_listener_errors'],
            ai_progress=run.get('cl16_progress'),
            progress_equality='state_step_1..10.bin byte-equal between state16-02 (no progress callback) and state16-03 (TopPanel ticks in progress)'),
        client=dict(run=args.client,receipt=cl3.info(WORK/(args.client+'-native.json')),exit=native['exit'],
            client_exe=cl3.read(WORK/'cl16-deploy-01-deployment.json')['client'],
            m3_status=m3.get('status'),m3_reason=m3.get('reason'),decisions_completed=m3.get('decisions_completed'),
            actions_completed=m3.get('actions_completed'),attempts=[dict(step=a['step'],status=a.get('status'),
                commands=[c.get('request') for c in a.get('commands',[])]) for a in m3.get('attempts',[])]),
        bundle=dict(path='E:/civ5-cl16-20261018/host-out/cl16',sha256sums=(ROOT/'host/out/cl16/SHA256SUMS').read_text().splitlines()))
    if args.ledger:
        ledger=cl3.read(WORK/args.ledger)
        report['regressions']=dict(receipt=cl3.info(WORK/args.ledger),counts=ledger['counts'],tiers={k:ledger.get(k) for k in ('cl14_pass_cl15_not_reached','cl15_pass','remainder')},
            
            rows=[dict(name=r['name'],status=r['status'],reason=(r.get('reason') or '')[:200]) for r in ledger['results']])
    text=json.dumps(report,indent=1,sort_keys=True)+'\n';assert len(text.encode())<1024*1024,len(text)
    OUT.write_text(text,encoding='utf-8');print('PASS',OUT,len(text))


if __name__=='__main__':main()
