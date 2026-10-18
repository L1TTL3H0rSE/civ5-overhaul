"""Assemble the bounded CL17 evidence index (<= 1 MiB); raw runs stay in the E area."""
import argparse
from collections import Counter
import json
import time
from common import ROOT,WORK,cl3

OUT=ROOT/'stand/evidence/cl17-cityview-list.json'


def step(row):
    natives=row.get('natives')
    result=dict(step=row['step'],ok=row['ok'],changed_bytes=row['changed_bytes'],span_count=row.get('span_count'),
        before_sha256=row['before']['sha256'],after_sha256=row['after']['sha256'],value=json.dumps(row['value'])[:400])
    if natives is not None:
        result.update(native_calls=len(natives),distinct=len({n['name'] for n in natives}),
            by_name=dict(Counter(n['name'] for n in natives).most_common()),refused=row['refused'])
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--probe',default='state17-08')
    parser.add_argument('--client',default='cl17-m3-01');parser.add_argument('--ledger');parser.add_argument('--status',required=True)
    args=parser.parse_args()
    run=cl3.read(WORK/args.probe/'run.json');tail=cl3.read(WORK/args.probe/'r129.json')
    requests=[json.loads(l)['request'] for l in (WORK/args.probe/'core/core_requests.jsonl').read_text().splitlines()]
    steps={s['step']:s for s in tail['steps']}
    lists=[steps[n] for n in ('cityview_screen_dirty','cityview_screen_dirty_census')]
    report=dict(task='CL17',status=args.status,generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        branch='codex/CL17',launch_head='0a43279',
        probe=dict(name=args.probe,status=run['status'],receipt=cl3.info(WORK/args.probe/'run.json'),
            r129_receipt=cl3.info(WORK/args.probe/'r129.json'),binaries=run['binaries'],input=run['input'],
            t128_answers=[d['answer_request'] for d in run['decisions']],commands=requests,
            harness=tail['setup']['harness'],context_sources=tail['setup']['context_sources'],
            popup=tail['popup'],popup_info=tail['popup_info'],
            city_select_requests=tail['city_requests'],
            city_select_callbacks=tail['callbacks_after_city_select'],
            selection_list=dict(steps=[step(r) for r in lists],refused_names=tail['cityview_refused_names'],
                reached_names=tail['cityview_reached_names'],listener_errors=tail['cl17_listener_errors']),
            library_click=dict({k:v for k,v in tail['library_click'].items() if k!='natives'},
                natives=[n['name']+('' if n['ok'] else ' REFUSED: '+str(n.get('error'))) for n in tail['library_click']['natives']]),
            continuation=tail['continuation'],idle=tail['idle'],end_turn=tail['end_turn'],h130=tail['h130'],
            toppanel_t129=tail['cl17_toppanel'],
            cl16_window_rows=[step(r)|dict(commands=r.get('commands')) for r in tail['cl16']],
            steps=[step(s) for s in tail['steps']],missing_globals=tail['missing_globals'],
            earlier_runs={n:cl3.read(WORK/n/'r129.json').get('library_click',{}).get('error') for n in
                ('state17-01','state17-02','state17-03','state17-04','state17-05','state17-06','state17-07')},
            pruned=cl3.info(WORK/'pruned-state17-01-07.json')),
        bundle=dict(path='E:/civ5-cl17-20261018/host-out/cl17',sha256sums=(ROOT/'host/out/cl17/SHA256SUMS').read_text().splitlines()))
    native=WORK/(args.client+'-native.json')
    if native.is_file():
        native=cl3.read(native);from pathlib import Path
        m3=Path(native['out'])/'m3-ui-run.json';m3=cl3.read(m3) if m3.is_file() else {}
        report['client']=dict(run=args.client,receipt=cl3.info(WORK/(args.client+'-native.json')),exit=native['exit'],
            m3_status=m3.get('status'),m3_reason=m3.get('reason'),decisions_completed=m3.get('decisions_completed'),
            actions_completed=m3.get('actions_completed'),attempts=[dict(step=a.get('step'),status=a.get('status'),
                commands=[c.get('request') for c in a.get('commands',[])]) for a in m3.get('attempts',[])])
    if args.ledger:
        ledger=cl3.read(WORK/args.ledger)
        report['regressions']=dict(receipt=cl3.info(WORK/args.ledger),counts=ledger['counts'],tiers={k:ledger.get(k) for k in ('cl16_not_reached','cl16_pass')},
            rows=[dict(name=r['name'],status=r['status'],reason=(r.get('reason') or '')[:200]) for r in ledger['results']])
    text=json.dumps(report,indent=1,sort_keys=True)+'\n';assert len(text.encode())<1024*1024,len(text)
    OUT.write_text(text,encoding='utf-8');print('PASS',OUT,len(text))


if __name__=='__main__':main()
