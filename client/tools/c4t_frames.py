"""Preserve all six P2 captures, half-size previews and actually drawn HUD values."""
import argparse
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageChops

from c4b_profile import OUT, REPO, identity
from sv_gate import disk_gate


def write(path, value):
    root = (REPO / 'host/work/astra/20261016-c4t').resolve()
    assert root.drive.upper() == 'E:' and path.resolve().is_relative_to(root)
    data = json.dumps(value, indent=2, ensure_ascii=False) + '\n'
    assert len(data.encode()) < 1 << 20
    path.write_text(data, encoding='utf-8')


def visible(row):
    rect = row.get('physical_draw_rect') or row['physical_rect']
    clip = row['physical_clip']
    return (row['included'] and row['draw_status'] == 'DRAWN' and row['effective_alpha'] > 0
        and min(rect[0]+rect[2], clip[0]+clip[2], 3834) > max(rect[0], clip[0], 0)
        and min(rect[1]+rect[3], clip[1]+clip[3], 2120) > max(rect[1], clip[1], 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint')
    parser.add_argument('sv_checkpoint', nargs='?')
    args = parser.parse_args()
    evidence_path = REPO / 'stand/evidence/c4t-m2.json'
    evidence = json.loads(evidence_path.read_text())
    check = next(c for c in evidence['checkpoints'] if c['step'] == args.checkpoint)
    out = Path(check['runtime_root']) / 'client/out'
    assert identity(out / 'client.exe')['sha256'] == check['executable']['sha256']
    link = REPO / 'host/work/astra/20261016-c4t'
    target = link.resolve()
    assert target.drive.upper() == 'E:'
    disk_gate('C4t six frame previews')
    target.mkdir(parents=True, exist_ok=True)
    phases = {}
    for phase, directory in [('T128', out / ('m2-' + args.checkpoint))] + ([('SV-T128', out / 'sv-runs' / args.sv_checkpoint)] if args.sv_checkpoint else []):
        render = json.loads((directory / 'm2-render.json').read_text())
        assert len(render['frames']) == 3
        frames, first = [], None
        for i, frame in enumerate(render['frames'], 1):
            source = directory / Path(frame['path']).name
            before = identity(source)
            assert before['sha256'] == frame['sha256']
            with Image.open(source) as full:
                assert full.size == (3834, 2120)
                pixels = full.convert('RGB')
                if first is None:
                    first = pixels.copy()
                difference = ImageChops.difference(first, pixels).getbbox()
                preview = full.resize((1917, 1060), Image.Resampling.LANCZOS)
                encoded = BytesIO()
                preview.save(encoded, format='PNG')
            destination = target / f'{args.checkpoint}-{phase}-{i}-1917x1060.png'
            disk_gate('C4t preview ' + phase + '-' + str(i))
            data = encoded.getvalue()
            if destination.exists():
                assert destination.read_bytes() == data, 'earlier preview differs; preserve it'
            else:
                destination.write_bytes(data)
            assert identity(source) == before
            with Image.open(destination) as image:
                assert image.size == (1917, 1060)
                image.verify()
            controls_file = directory / f'm2-controls-frame-{i}.json'
            assert identity(controls_file)['sha256'] == frame['controls_sha256']
            controls = [{k: r.get(k) for k in ('ordinal', 'context', 'id', 'type', 'caption', 'text', 'display_text',
                'value', 'checked', 'percent', 'next_percent', 'texturebar', 'texture', 'rect', 'physical_draw_rect', 'effective_alpha')}
                for r in json.loads(controls_file.read_text()) if visible(r)]
            controls_target = target / f'{args.checkpoint}-{phase}-{i}-visible-controls.json'
            write(controls_target, controls)
            frames.append(dict(source=before, preview=identity(destination), visible_controls=identity(controls_target),
                visible_count=len(controls), pixel_equal_first=difference is None, difference_bbox=difference))
        phases[phase] = dict(frames=frames, stable_png=len({r['source']['sha256'] for r in frames}) == 1,
            stable_pixels=all(r['pixel_equal_first'] for r in frames), last_frame_visible_controls=controls)
        values = [r for r in controls if r['context'] == 'InGame/TopPanel' and (r['display_text'] or '').strip()]
        intersections = []
        for index, a in enumerate(values):
            x, y, w, h = a['rect']
            for b in values[index+1:]:
                bx, by, bw, bh = b['rect']
                if min(x+w,bx+bw)>max(x,bx) and min(y+h,by+bh)>max(y,by):
                    intersections.append([a['ordinal'], b['ordinal']])
        phases[phase]['top_panel_value_rectangles'] = [dict(ordinal=r['ordinal'], id=r['id'],
            value=r['display_text'], rect=r['rect']) for r in values]
        phases[phase]['top_panel_value_intersections'] = intersections
        phases[phase]['ige_caption'] = [dict(id=r['id'], value=r['display_text'], rect=r['rect'])
            for r in controls if 'TXT_KEY_IGE_IGE' in (r['text'] or '')]
        geometry = {}
        ids = {'TopPanelInfoStack','TopPanelDiploStack','TopPanelBarL','TopPanelBarR',
               'MenuButton','CivilopediaButton','CurrentDate','CurrentTurn','CurrentTime'}

        def visit(node):
            if node.get('instance') == 'InGame/TopPanel' and node.get('id') in ids:
                geometry[node['id']] = {k:node[k] for k in ('rect','offset','anchor','text')}
            for kind in ('children','chrome'):
                for child in node.get(kind,[]):
                    visit(child)

        visit(json.loads((directory / 'm2-tree.json').read_text()))
        assert len(geometry) == len(ids)
        assert geometry['MenuButton']['rect'] == [1879,0,28,28]
        assert geometry['CivilopediaButton']['rect'] == [1841,0,28,28]
        assert geometry['TopPanelBarL']['rect'][2] == geometry['TopPanelInfoStack']['rect'][2]+15
        assert geometry['TopPanelBarR']['rect'][2] == geometry['TopPanelDiploStack']['rect'][2]+15
        phases[phase]['top_panel_geometry'] = geometry
    evidence['frame_deliverables'] = dict(physical=[3834, 2120], preview_size=[1917, 1060],
        preview_directory=str(link), phases=phases, visual_inspection='PENDING')
    # Full current values occur once; historical captures retain their hashed value files.
    history = evidence.setdefault('frame_checkpoints', {})
    history[args.checkpoint] = json.loads(json.dumps(evidence['frame_deliverables']))
    for checkpoint in history.values():
        for phase in checkpoint['phases'].values():
            phase.pop('last_frame_visible_controls', None)
    data = json.dumps(evidence, indent=2) + '\n'
    assert len(data.encode()) <= 1 << 20
    evidence_path.write_text(data, encoding='utf-8')
    write(target / 'c4t-frames.json', evidence['frame_deliverables'])
    print('PASS', 3 * len(phases), 'immutable captures/previews and visible control values; visual inspection still required')


if __name__ == '__main__':
    main()
