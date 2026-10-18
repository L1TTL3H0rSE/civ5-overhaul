"""CL19: compare two state19 runs (commands, delivered events, flushes, states, refusals, raw pair deltas, final state)."""
import hashlib
import json
import sys
from common import WORK


def digest(name):
    run = WORK/name
    tail = json.loads((run/'r129.json').read_text(encoding='utf-8')); c = tail['cl18']
    states = {k: c.get(k) for k in ('r129_state', 'after_resume', 'before_end_turn', 'end_turn', 'h130', 'unit_order')}
    rows = [dict(step=d['step'], delivered=d.get('delivered'), flush=(d.get('flush') or {}).get('events'),
                 cycle=d.get('cycle_tick'), refused=(d.get('natives') or {}).get('refused'),
                 natives=(d.get('natives') or {}).get('count'), bytes=d['changed_bytes']) for d in c['deliveries']]
    requests = [json.loads(l)['request'] for l in (run/'core/core_requests.jsonl').read_text().splitlines()]
    steps = sorted((run/'core').glob('state_step_*.bin'), key=lambda p: int(p.stem.split('_')[-1]))
    final = hashlib.sha256(steps[-1].read_bytes()).hexdigest() if steps else None
    return dict(states=states, rows=rows, requests=requests, units=c.get('units'), final_step=steps[-1].name if steps else None,
                final_sha256=final, pairs=[(s['step'], s['changed_bytes']) for s in tail['steps']])


if __name__ == '__main__':
    a, b = digest(sys.argv[1]), digest(sys.argv[2])
    diff = [k for k in a if a[k] != b[k]]
    out = dict(first=sys.argv[1], second=sys.argv[2], equal=not diff, differing=diff, final_step=a['final_step'],
               final_sha256=a['final_sha256'], requests=a['requests'])
    (WORK/f'repeat-{sys.argv[1]}-{sys.argv[2]}.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('EQUAL' if not diff else 'DIFFERENT', diff)
