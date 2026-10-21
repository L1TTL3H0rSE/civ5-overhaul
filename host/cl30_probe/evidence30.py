"""Assemble the bounded CL30 evidence index: RG1 reconciliation and runner summary, the long-game path on cl30 (rows 70-79/83
censuses, TechPanel row 59 with HasReachedEra), the T139 event census (row 74), trade-gift at decision turns.
Usage: evidence30.py --long state30-01 [--event state30-02] [--extra json]."""
import argparse
import sys
import time
from pathlib import Path
from common import ROOT, WORK, cl3

sys.path.insert(0, str(ROOT/'stand/regress'))
import status as rg1_status

OUT = ROOT/'stand/evidence/cl30-longgame-runner.json'
DATA = Path('E:/civ5-cl30-20261021/regress')


def bounded(value):
    """Census rows without the trace bodies (labels, calls, outcome, refusals); state hashes stay."""
    if not isinstance(value, dict):
        return value
    out = {k: v for k, v in value.items() if k not in ('rows', 'contexts', 'delivery', 'trace')}
    if isinstance(value.get('rows'), list):
        out['rows'] = [{k: r.get(k) for k in ('label', 'call', 'expected', 'ok', 'value', 'pass', 'refused')} for r in value['rows']]
    if isinstance(value.get('rows'), dict):
        out['rows'] = {n: {k: r.get(k) for k in ('returned', 'error', 'statuses', 'pass')} | dict(requests=[s.get('request') for s in r.get('submitted', [])])
                       for n, r in value['rows'].items()}
    if isinstance(value.get('delivery'), dict):
        d = value['delivery']
        out['delivery'] = dict(ok=d.get('ok'), err=d.get('err'), refused=d.get('refused'),
                               contexts={n: dict(calls=r['calls'], natives=r['natives'], refused=r['refused']) for n, r in (d.get('contexts') or {}).items()})
    return out


def long_game(name):
    m4 = cl3.read(WORK/name/'m4.json')
    census = m4.get('cl24_requests') or {}
    value = dict(run=name, reached_turn=m4.get('reached_turn'), turns_completed=m4.get('turns_completed'), status=m4.get('status'),
                 decisions=[dict(turn=d.get('turn'), kind=d.get('kind'), blocking=d.get('blocking')) for d in m4.get('decisions', []) if isinstance(d, dict)],
                 t140=m4.get('cl29_t140'), saved=m4.get('saved'), reload_rule_equal=m4.get('reload_rule_equal'),
                 techpanel=dict(passed=census.get('passed'), total=census.get('total'), state_equal=census.get('state_equal'),
                                rows=[r for r in bounded(census).get('rows', []) if str(r.get('label', '')).startswith('TP')]),
                 popups=[bounded(p) for p in m4.get('cl29_popups', [])])
    for key in ('cl29_reads', 'cl29_routes', 'cl29_cityview', 'cl29_leader'):
        value[key] = bounded(m4.get(key))
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--long'); parser.add_argument('--event'); parser.add_argument('--extra', type=Path)
    args = parser.parse_args()
    report = dict(task='CL30', generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), branch='codex/CL30', launch_head='7aa8756',
                  rg1=dict(reconcile=cl3.read(WORK/'rg1-reconcile.json'), runner=rg1_status.summary(DATA),
                           data=str(DATA), ledger=cl3.info(DATA/'ledger.json')))
    if args.long: report['long_game'] = long_game(args.long)
    if args.event: report['event_t139'] = long_game(args.event)
    if (WORK/'trade-gift-compare.json').is_file(): report['trade_gift'] = cl3.read(WORK/'trade-gift-compare.json')
    if args.extra: report.update(cl3.read(args.extra))
    cl3.write(OUT, report); print('PASS', OUT, OUT.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
