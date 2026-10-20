"""C5t: per-frame world rows (layers, snapshot turn, anchors, drawn banners) and the map click of one run -> client/out/c5t-world-NAME.json.

python client/tools/c5t_world_summary.py RUN_OUT_DIR NAME
"""
import json
from pathlib import Path
import sys

from c4b_profile import OUT, identity
from sv_storage import write


def main():
    out, name = Path(sys.argv[1]), sys.argv[2]
    run = json.loads((out / 'm3-ui-run.json').read_text(encoding='utf-8'))
    frames, turns = {}, {}
    for phase, row in (run.get('frames') or {}).items():
        world = row.get('world')
        if not world:
            continue
        drawn = (row.get('banners_drawn') or {}).get('count')
        frames[phase] = dict(sha256=row.get('sha256'), snapshot_turn=world.get('snapshot_turn'), commands=world.get('snapshot_commands'),
                             stale_in_decision=world.get('stale_in_decision'), render_mode=world.get('render_mode'),
                             layers={k: v for k, v in (world.get('layers') or {}).items() if v}, snapshot_counts=world.get('snapshot_counts'),
                             anchors=world.get('anchors'), banners_drawn=drawn, snapshot_error=world.get('snapshot_error'))
        t = turns.setdefault(str(world.get('snapshot_turn')), dict(frames=0, snapshots=set(), max_banners=0, layers={}))
        t['frames'] += 1; t['snapshots'].add(world.get('snapshot_commands')); t['max_banners'] = max(t['max_banners'], drawn or 0)
        for k, v in (world.get('layers') or {}).items():
            t['layers'][k] = max(t['layers'].get(k, 0), v)
    for t in turns.values():
        t['snapshots'] = len(t['snapshots']); t['nonzero_layers'] = sum(1 for v in t['layers'].values() if v)
    click = out / 'c5t-map-click.json'
    m2 = out / 'm2-render.json'
    l128 = [f.get('world') for f in json.loads(m2.read_text()).get('frames', [])] if m2.exists() else []
    summary = dict(name=name, status=run.get('status'), reason=run.get('reason'), turns=turns, frames=frames,
                   l128=[dict(turn=w.get('snapshot_turn'), layers={k: v for k, v in (w.get('layers') or {}).items() if v}) for w in l128 if w],
                   map_click=json.loads(click.read_text()) if click.exists() else 'NOT RUN', report=identity(out / 'm3-ui-run.json'))
    if isinstance(summary['map_click'], dict):
        for c in summary['map_click'].get('clicks', []):
            c.pop('callbacks', None)
    write(OUT / ('c5t-world-' + name + '.json'), summary)
    print(name, {k: (v['frames'], v['nonzero_layers'], v['max_banners']) for k, v in turns.items()},
          summary['map_click'] if isinstance(summary['map_click'], str) else summary['map_click'].get('status'))


if __name__ == '__main__':
    main()
