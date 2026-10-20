"""Assemble the bounded CL20 evidence index (<= 1 MiB); raw runs stay in the E area."""
import argparse
import json
from pathlib import Path
import time
from common import ROOT,WORK,cl3
from contract_table import table

OUT=ROOT/'stand/evidence/cl20-m3-m4.json'


def delivery(row):
    natives=row.get('natives') or {}
    values=row['value'] if isinstance(row['value'],list) else [row['value']]
    return dict(step=row['step'],ok=row['ok'],changed_bytes=row['changed_bytes'],
        before_sha256=row['before']['sha256'],after_sha256=row['after']['sha256'],
        stream=row.get('stream'),stream_counts=row.get('stream_counts'),delivered=row.get('delivered'),
        retained=sorted({(r['name'],r['reason']) for r in row.get('retained',[])}),
        results=[v for v in values if isinstance(v,dict)][:60],failed=[str(v)[:600] for v in values if isinstance(v,dict) and not v.get('ok')],
        listener_errors=row.get('listener_errors'),cycle_tick=row.get('cycle_tick'),flush=row.get('flush'),delivered_args=row.get('delivered_args'),mapped_calls=row.get('mapped_calls'),
        command=row.get('command'),native_calls=natives.get('count'),refused=natives.get('refused'),
        native_names=dict(sorted((natives.get('names') or {}).items(),key=lambda kv:-kv[1])[:40]))


def m4summary(name):
    path=WORK/name/'m4.json'
    if not path.is_file():return None
    m=cl3.read(path)
    return dict(receipt=cl3.info(path),**{k:m.get(k) for k in ('status','start_turn','target_turn','reached_turn','turns_completed','stop','decisions','commands',
        'turns','selection_queries','save','save_unchanged','saved','reload','reload_state_equal','reload_observation_equal','observation_differences','reload_state_diff','error')})


def probe(name):
    run=cl3.read(WORK/name/'run.json');tail=cl3.read(WORK/name/'r129.json');cl18=tail.get('cl18',{})
    requests=[json.loads(l)['request'] for l in (WORK/name/'core/core_requests.jsonl').read_text().splitlines()]
    library=tail.get('library_click',{})
    setup=tail['setup']
    return dict(name=name,status=run['status'],load_flush=setup.get('cl19_load_flush'),city_select=tail.get('cl19_city_select'),popup_info=tail.get('popup_info'),cl17_toppanel=tail.get('cl17_toppanel'),last_selected=run.get('last_selected'),receipt=cl3.info(WORK/name/'run.json'),
        r129_receipt=cl3.info(WORK/name/'r129.json'),binaries=run['binaries'],input=run['input'],
        t128_answers=[d['answer_request'] for d in run['decisions']],commands=requests,
        harness=tail['setup']['harness'],context_sources=tail['setup']['context_sources'],
        context_load=tail['setup']['context_load'],auto_unit_cycle=tail['setup'].get('auto_unit_cycle'),
        last_selected_fixture=tail['setup'].get('last_selected_fixture'),
        library_click=dict({k:v for k,v in library.items() if k!='natives'},
            natives=[n['name']+('' if n['ok'] else ' REFUSED: '+str(n.get('error'))) for n in library.get('natives',[])]),
        library_exit=tail.get('library_exit'),continuation=tail.get('continuation'),
        r129_record_count=tail.get('cl18_r129_record_count'),r129_state=cl18.get('r129_state'),
        after_resume=cl18.get('after_resume'),unit_order=cl18.get('unit_order'),units=cl18.get('units'),
        before_end_turn=cl18.get('before_end_turn'),end_turn_control=cl18.get('end_turn_control'),
        end_turn=cl18.get('end_turn'),h130=cl18.get('h130'),probe_commands=cl18.get('commands'),
        deliveries=[delivery(r) for r in cl18.get('deliveries',[])],
        status_steps=[dict(step=s['step'],ok=s['ok'],changed_bytes=s['changed_bytes']) for s in tail['steps']],
        error=tail.get('error'),
        cl20=dict(core_busy=setup.get('cl20_core_busy'),progress=run.get('cl20_progress'),citizens=tail.get('cl20_citizens'),
            selection_cleared=tail.get('cl20_selection_cleared'),dim_members=tail.get('cl20_dim_members'),
            r129_unit_reads={k:(cl18.get('deliveries') or [{}])[0].get('natives',{}).get('names',{}).get(k) for k in ('Player.GetUnitByID','Unit.IsDead','Unit.GetID')},
            refusals_total=sum(len((d.get('natives') or {}).get('refused') or []) for d in cl18.get('deliveries',[]))),
        m4=m4summary(name))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--probe',required=True)
    parser.add_argument('--repeat');parser.add_argument('--variant');parser.add_argument('--client',default='cl20-m3-01');parser.add_argument('--baseline')
    parser.add_argument('--ledger');parser.add_argument('--status',required=True)
    args=parser.parse_args()
    report=dict(task='CL20',status=args.status,generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        branch='codex/CL20',launch_head='abc7833',contract_dirty_table=table(),probe=probe(args.probe),
        bundle=dict(path='E:/civ5-cl20-20261019/host-out/cl20',sha256sums=(ROOT/'host/out/cl20/SHA256SUMS').read_text().splitlines()) if (ROOT/'host/out/cl20/SHA256SUMS').is_file() else None,
        dev_runs={n:cl3.info(WORK/n/'run.json') if (WORK/n/'run.json').is_file() else 'no run.json (process ended in an unsupported engine stub)'
            for n in sorted(p.name for p in WORK.glob('state20-*') if p.is_dir() and not p.name.endswith('-reload') if p.name not in (args.probe,args.repeat,args.variant))})
    if args.repeat:report['repeat']=probe(args.repeat)
    if args.repeat:report['repeat_comparison']=cl3.read(WORK/f'repeat-{args.probe}-{args.repeat}.json')
    if args.variant:report['q7_variant']=probe(args.variant)
    if args.baseline:report['harness_busy_baseline']=dict(name=args.baseline,progress=cl3.read(WORK/args.baseline/'run.json').get('cl20_progress'),receipt=cl3.info(WORK/args.baseline/'run.json'))
    native=WORK/(args.client+'-native.json')
    if native.is_file():
        native=cl3.read(native)
        m3=Path(native['out'])/'m3-ui-run.json';m3=cl3.read(m3) if m3.is_file() else {}
        report['client']=dict(run=args.client,receipt=cl3.info(WORK/(args.client+'-native.json')),exit=native['exit'],
            m3_status=m3.get('status'),m3_reason=m3.get('reason'),decisions_completed=m3.get('decisions_completed'),
            actions_completed=m3.get('actions_completed'),attempts=[dict(step=a.get('step'),status=a.get('status'),
                commands=[c.get('request') for c in a.get('commands',[])]) for a in m3.get('attempts',[])])
    if args.ledger:
        ledger=cl3.read(WORK/args.ledger)
        report['regressions']=dict(receipt=cl3.info(WORK/args.ledger),counts=ledger['counts'],
            tiers={k:ledger.get(k) for k in ('cl19_not_run','cl19_pass')},
            rows=[dict(name=r['name'],status=r['status'],reason=(r.get('reason') or '')[:200]) for r in ledger['results']])
    text=json.dumps(report,indent=1,sort_keys=True)+'\n';assert len(text.encode())<1024*1024,len(text)
    OUT.write_text(text,encoding='utf-8');print('PASS',OUT,len(text))


if __name__=='__main__':main()
