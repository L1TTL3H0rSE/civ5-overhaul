"""Verify the retained P2 frames and publish own previews and actual HUD values."""
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image
from c4b_profile import OUT, REPO, identity, write
from c4f_report import pixels
from sv_gate import disk_gate

STORAGE = Path('D:/civ5-c4i-20261012')
PANELS = ('TopPanel', 'NotificationPanel', 'UnitPanel', 'MiniMapPanel')


def nodes(node):
    yield node
    for child in node.get('children', []) + node.get('chrome', []):
        yield from nodes(child)


def capture(checkpoint, label, previews):
    directory = OUT / ('m2-' + checkpoint)
    run = json.loads((directory / 'c4h-observed.json').read_text(encoding='utf-8'))
    tree = json.loads((directory / 'm2-tree.json').read_text(encoding='utf-8'))
    assert run['core']['close_success'] and len(run['frames']) == 3
    assert run['core']['state']['turn'] == (129 if label == 't129' else 128)
    result = dict(checkpoint=checkpoint, executable=json.loads((directory / 'm1.json').read_text())['executable'],
                  frames=[], within_run=run['frame_stability'], intervals=run['frame_intervals'],
                  visible_hud_controls=run['visible_hud_controls'], panels={}, core=run['core'])
    for serial, frame in enumerate(run['frames'], 1):
        source = directory / Path(frame['path']).name
        source_identity = identity(source)
        assert source_identity['sha256'] == frame['sha256']
        disk_gate('C4i preview ' + label + ' ' + str(serial))
        destination = previews / (label + '-' + str(serial) + '-1917x1060.png')
        with Image.open(source) as image:
            assert image.size == (3834, 2120)
            image.resize((1917, 1060), Image.Resampling.LANCZOS).save(destination)
        with Image.open(destination) as image:
            assert image.size == (1917, 1060)
        result['frames'].append(dict(source=source_identity, preview=identity(destination), qpc_seconds=frame['qpc_seconds']))
    for panel in PANELS:
        matches = [r['instance'] for r in run['contexts']['ledger']
                   if r['instance'].endswith('/' + panel) and (panel != 'TopPanel' or r['instance'] == 'InGame/TopPanel')]
        assert len(matches) == 1, (panel, matches)
        prefix = matches[0]
        visible = [r for r in run['visible_hud_controls'] if r['context'] == prefix]
        values = [{k: n.get(k) for k in ('id', 'type', 'text', 'value', 'visible', 'hidden', 'physical_rect')}
                  for n in nodes(tree) if n.get('instance') == prefix and n.get('id')]
        result['panels'][panel] = dict(context=prefix, visible_draw_controls=visible, stored_controls=values,
            status='NOT VERIFIED: stored/default labels and DRAWN do not establish readable, initialized HUD content')
    result['within_run_pixels'] = [dict(pair=[i, i+1], **pixels(result['frames'][i-1]['source']['path'],
        result['frames'][i]['source']['path'])) for i in (1, 2)]
    result['unsupported_animation_branches'] = [{k: n.get(k) for k in ('instance', 'id', 'type', 'animation', 'render_observation')}
        for n in nodes(tree) if n.get('render_observation', {}).get('draw_status', {}).get('branch') == 'NOT RUN: unsupported animation']
    result['date_boundary'] = 'The real core date is recorded separately; an unset CurrentDate control remains null.'
    result['values_snapshot'] = 'Retained tree/draw ownership after the third frame; not a per-frame value event log.'
    result['minimap_boundary'] = 'XML frame/image is not a live map texture or a completed legend; C6 renderer provider remains unsupported.'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('t128')
    parser.add_argument('t129')
    parser.add_argument('--repeat')
    args = parser.parse_args()
    assert all(name.replace('-', '').isalnum() for name in (args.t128, args.t129, args.repeat or 'none'))
    target = STORAGE / 'previews'
    link = REPO / 'host/work/astra/20261012-c4i'
    disk_gate('C4i preview junction')
    if not link.exists():
        target.mkdir(parents=True, exist_ok=True)
        link.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['powershell', '-NoProfile', '-Command',
            "New-Item -ItemType Junction -Path '" + str(link) + "' -Target '" + str(target) + "' | Out-Null"], check=True)
    assert link.resolve() == target.resolve() and target.resolve().is_relative_to(STORAGE.resolve())
    captures = dict(t128=capture(args.t128, 't128', link), t129=capture(args.t129, 't129', link))
    if args.repeat:
        captures['repeat'] = capture(args.repeat, 't128-repeat', link)
        captures['repeat_pixel_comparisons'] = [dict(frame=i+1, **pixels(
            captures['t128']['frames'][i]['source']['path'], captures['repeat']['frames'][i]['source']['path']))
            for i in range(3)]
    captures['owner_pixels'] = 'NOT VERIFIED until the Astra M2 reference'
    write(OUT / 'c4i-captures.json', captures)
    print('PASS retained frame dimensions, hashes and previews;', link)


if __name__ == '__main__':
    assert [n['id'] for n in nodes(dict(id='a', children=[dict(id='b')], chrome=[dict(id='c')]))] == ['a', 'b', 'c']
    main()
