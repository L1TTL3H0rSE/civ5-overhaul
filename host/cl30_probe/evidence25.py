"""Assemble the bounded CL25 evidence index (<= 1 MiB): C5t Q4 move offers, the snapshot in returned decisions, TechPanel reads, the T140 pair, regressions.
Raw runs stay in the E area; every value below is read from a run receipt (hashed)."""
import argparse
import time
from collections import Counter
from common import ROOT,WORK,cl3

OUT=ROOT/'stand/evidence/cl25-moves-snapshot.json'


def trace(name):
    path=WORK/name/'core/save_trace_sym.txt'
    return dict(receipt=cl3.info(path),rows=path.read_text().splitlines()[:6]) if path.is_file() else None


def unitpanel(m4):
    value=m4.get('cl21_unitpanel') or {}
    rows={k:dict(ok=v.get('ok'),err=(v.get('err') or '')[:300],head=v.get('head'),natives=len(v.get('natives') or []),
        native_names=dict(Counter(v.get('natives') or []).most_common(60)),refused=dict(Counter(v.get('refused') or [])),
        selected_unit=v.get('selected_unit'),select_refused=v.get('select_refused')) for k,v in (value.get('rows') or {}).items()}
    return dict(rows=rows,state_equal=value.get('state_equal'),before=value.get('before'),after=value.get('after'))


QUEUE={'Events.ActivePlayerTurnStart':0,'Events.SerialEventScoreDirty':0,'Events.AIProcessingStartedForPlayer':1,
    'Events.AIProcessingEndedForPlayer':1,'Events.InterfaceModeChanged':2}  # C6Q-ROUTE-01..03, C6O-QUEUE-01 (serial)


def pump(delivered):
    """Delivered events of one frame against the C6O-QUEUE-01 local pump (gameplay, intermediate, serial): classified
    events only; an inversion is an earlier event of a later queue (it would follow the later event in that pump)."""
    seq=[(i,e,QUEUE[e]) for i,e in enumerate(delivered or []) if e in QUEUE]
    counts=Counter(('gameplay','intermediate','serial')[q] for _,_,q in seq)
    inversions=0;first=None;later=Counter()
    for _,e,q in reversed(seq):
        smaller=sum(n for k,n in later.items() if k<q);inversions+=smaller
        if smaller and first is None:first=e
        later[q]+=1
    return dict(classified=dict(counts),unclassified=len(delivered or [])-len(seq),inversions=inversions,
        last_inverted_event=first)


def chains(value):
    return {name:dict(calls=row.get('calls'),natives=row.get('natives'),refused=row.get('refused') or {},
        names=dict(sorted((row.get('names') or {}).items(),key=lambda kv:-kv[1])[:40]),errors=row.get('errors') or [])
        for name,row in (value or {}).items()}


def run(name):
    report=cl3.read(WORK/name/'run.json');tail=cl3.read(WORK/name/'r129.json');m4=report.get('m4') or {}
    deliveries=(tail.get('cl18') or {}).get('deliveries') or []
    return dict(name=name,status=report['status'],receipt=cl3.info(WORK/name/'run.json'),binaries=report['binaries'],
        context_load=tail['setup']['context_load'],
        reload=dict(saved=m4.get('saved'),reload=m4.get('reload'),reload_state_equal=m4.get('reload_state_equal'),
            reload_observation_equal=m4.get('reload_observation_equal'),reload_rule_equal=m4.get('reload_rule_equal'),reload_state_diff=m4.get('reload_state_diff'),
            static_yield_differences=m4.get('static_yield_differences'),post_load_step=m4.get('post_load_step'),
            trace_continuing=trace(name),trace_reload=trace(name+'-reload')),
        m4=dict(status=m4.get('status'),start_turn=m4.get('start_turn'),reached_turn=m4.get('reached_turn'),stop=m4.get('stop'),
            commands=[r['request'] for r in m4.get('commands') or []]),
        unitpanel_t130=unitpanel(m4),
        q1_selection=dict(queries=m4.get('selection_queries'),r129_selection_cleared=tail.get('cl20_selection_cleared')),
        q2_busy=dict(ai_progress=[{k:s.get(k) for k in ('label','calls','busy_true','update_ticks','update_refusals')} for s in report.get('cl20_progress') or []],
            returned=[dict(turn=d.get('turn'),kind=d.get('kind'),state=d.get('state'),busy=d.get('busy')) for d in m4.get('decisions') or []],
            idle=m4.get('idle_busy'),arity=m4.get('cl21_busy_arity')),
        q3_dirty=[dict(step=r.get('step'),changed_bytes=r.get('changed_bytes'),dirty=r.get('cl21_dirty'),pump=pump(r.get('delivered')),
            refused=len((r.get('natives') or {}).get('refused') or []),natives=(r.get('natives') or {}).get('count')) for r in deliveries],
        chains_r129=chains(tail.get('cl21_chains_r129')),chains_run=chains(report.get('cl21_chains')),
        cl22_decisions=[{k:d.get(k) for k in ('turn','kind','state','speaker','message','control','command','dispatch','response','reply_window','stop')}
            for d in m4.get('decisions') or [] if d.get('kind')!='mandatory_choice'],
        cl22_infoaddict=m4.get('cl22_infoaddict'),cl24_techtree=m4.get('cl24_techtree'),cl24_requests=m4.get('cl24_requests'),
        cl25_q4=m4.get('cl25_q4'),cl25_snapshot_choice=m4.get('cl25_snapshot_choice'),cl25_snapshot_diplomacy=m4.get('cl25_snapshot_diplomacy'),
        m4_decisions=[{k:d.get(k) for k in ('turn','kind','blocking','state','speaker','control','command')} for d in m4.get('decisions') or []],cl22_selected_units=m4.get('cl22_selected_units'),
        m4_turns=m4.get('turns'),m4_reached_turn=m4.get('reached_turn'),m4_save=dict(status=m4.get('status'),save_unchanged=m4.get('save_unchanged'),
            reload_rule_equal=m4.get('reload_rule_equal')))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--status',required=True);parser.add_argument('--run',action='append',required=True)
    parser.add_argument('--ledger');parser.add_argument('--repeat',action='append',default=[])
    args=parser.parse_args()
    report=dict(task='CL25',status=args.status,generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        branch='codex/CL25',launch_head='72351fa',
        bundle=dict(path='E:/civ5-cl26-20261020/host-out/cl25',sha256sums=(ROOT/'host/out/cl25/SHA256SUMS').read_text().splitlines()),
        runs=[run(n) for n in args.run],
        repeat=[dict(cl3.read(WORK/r),receipt=cl3.info(WORK/r)) for r in args.repeat])
    if args.ledger:
        ledger=cl3.read(WORK/args.ledger)
        report['regressions']=dict(counts=ledger['counts'],receipt=cl3.info(WORK/args.ledger),
            rows=[dict(name=r['name'],status=r['status'],reason=r.get('reason','')) for r in ledger['results']])
    cl3.write(OUT,report);size=OUT.stat().st_size;assert size<=1024*1024,size
    print('PASS',OUT,size)


if __name__=='__main__':main()
