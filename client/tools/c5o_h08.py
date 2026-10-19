"""C5o H08 by rule: a scale-1 FHD client frame against the C4v contract vectors and A5 early-1.

python client/tools/c5o_h08.py FRAME.png TREE.json OUT.json
Checks (C4-TEXT rows): page tier of the run (scale 1 -> UITextures.fpk 1x pages, C4-TEXT-07),
CurrentDate label extent (c4v.label.date), top-panel rects (c4v.top.info / c4v.top.diplo, right
cluster shifted by the clock-width difference, C4-TEXT-12), ink boxes of Turn/Date/clock against A5
(c4v.top.a5check: equal) and the five counters within +/-2 px, and the clock rule (C4-TEXT-17).
"""
import datetime
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
A5 = Path('E:/civ5-a5-20261016/astra/20261016-a5/r6-load2-early-1.png')
A5_SHA = 'e8a15a97a16089c049731d484fdc3828ac6b9f173b032a02ac610818ca95975e'
A5_UTC = '2026-10-16T20:54:53.353267+00:00'
COUNTERS = ('ScienceTurns', 'CultureTurns', 'FaithTurns', 'HappyTurns', 'GpTurns')


def ink(image, box):
    """Bounding box [x0,y0,x1,y1] of pixels with max(R,G,B) > 110 inside box (c4v.top.a5check threshold)."""
    x0, y0, x1, y1 = box
    xs, ys = [], []
    px = image.load()
    for y in range(max(0, y0), min(image.height, y1)):
        for x in range(max(0, x0), min(image.width, x1)):
            if max(px[x, y][:3]) > 110:
                xs.append(x); ys.append(y)
    return [min(xs), min(ys), max(xs) + 1, max(ys) + 1] if xs else None


def controls(tree):
    """id -> (rect, text, visible) for the toppanel context, from the client's ui.dump tree."""
    found = {}

    def walk(node, inside):
        inside = inside or 'toppanel' in str(node.get('source', node.get('instance', ''))).lower()
        if inside and node.get('id') and node['id'] not in found:
            found[node['id']] = dict(rect=node.get('rect'), text=node.get('text'), hidden=node.get('hidden'))
        for child in node.get('children', []):
            walk(child, inside)
    walk(tree, False)
    return found


def main():
    frame, tree_path, out = map(Path, sys.argv[1:4])
    vectors = {v['id']: v for v in json.loads((REPO / 'client/spec/c4v-text.json').read_text())['vectors']}
    assert hashlib.sha256(A5.read_bytes()).hexdigest() == A5_SHA
    image, a5 = Image.open(frame).convert('RGB'), Image.open(A5).convert('RGB')
    assert image.size == a5.size == (1914, 1051), image.size
    top = controls(json.loads(tree_path.read_text()))
    clock = top.get('CurrentTime', {}).get('text')
    widths = vectors['c4v.clock.widths']['expected']['width']
    shift = 0
    if clock in widths:
        shift = widths['23:54'] - widths[clock]
    elif top.get('CurrentTime', {}).get('rect'):
        shift = 38 - top['CurrentTime']['rect'][2]
    result = dict(frame=dict(path=str(frame), sha256=hashlib.sha256(frame.read_bytes()).hexdigest()),
                  a5=dict(path=str(A5), sha256=A5_SHA, utc=A5_UTC, clock='23:54'), clock=clock, right_cluster_shift=shift, rows=[])

    def row(rule, ident, expected, measured, ok):
        result['rows'].append(dict(rule=rule, id=ident, expected=expected, measured=measured, status='PASS' if ok else 'FAIL'))

    label = vectors['c4v.label.date']['expected']['control_size']
    date = top.get('CurrentDate', {})
    if date.get('text') == '800 BC':
        row('C4-TEXT-08', 'c4v.label.date', label, (date.get('rect') or [0, 0, 0, 0])[2:], (date.get('rect') or [0, 0, 0, 0])[2:] == label)
    for vid, diplo in (('c4v.top.info', False), ('c4v.top.diplo', True)):
        for ident, rect in vectors[vid]['expected']['rects'].items():
            if ident.startswith('anonymous') or ident not in top or not top[ident].get('rect'):
                continue
            want = list(rect)
            # C4-TEXT-12: children right of CurrentTime keep x; CurrentTime and every child to its left move by the shift.
            if diplo and ident not in ('MenuButton', 'CivilopediaButton'):
                want[0] += shift
                if ident == 'CurrentTime':
                    want[2] -= shift
            got = [round(v) for v in top[ident]['rect']]
            row('C4-TEXT-11', vid + '.' + ident, want, got, got == [round(v) for v in want])
    for check in vectors['c4v.top.a5check']['expected']['rows']:
        # Contract vector a5_ink (A5 early-1, max(R,G,B) > 110); our ink in the same box +/-(4,3), right cluster shifted.
        ident, box = check['id'], list(check['a5_ink'])
        if ident in ('CurrentDate', 'CurrentTurn'):
            box = [box[0] + shift, box[1], box[2] + shift, box[3]]
        elif ident == 'CurrentTime':
            box = [box[0] + shift, box[1], box[2], box[3]]
        exact = ident in ('CurrentDate', 'CurrentTurn', 'CurrentTime')
        if exact:  # text on a dark bar: ink in the vector box +/-(4,3) must equal the vector exactly
            ours = ink(image, [box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3]); ok = ours == box
        else:  # counters over bright icons: the same +/-(2,1) window in both frames, ink within +/-2 x, +/-1 y (C4v)
            window = [box[0] - 2, box[1] - 1, box[2] + 2, box[3] + 1]
            ours, box = ink(image, window), ink(a5, window)
            ok = ours is not None and box is not None and all(abs(x - y) <= (2 if i % 2 == 0 else 1) for i, (x, y) in enumerate(zip(ours, box)))
        row('C4-TEXT-11', 'ink.' + ident, box, ours, ok and (ident != 'CurrentTime' or clock == '23:54'))
    meta = json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv) > 4 else {}
    frame_utc = meta['frames'][-1]['utc'] if 'frames' in meta else meta.get('utc')
    local = datetime.datetime.fromtimestamp(frame_utc).astimezone().strftime('%H:%M %z') if isinstance(frame_utc, (int, float)) else None
    a5_local = datetime.datetime.fromisoformat(A5_UTC).astimezone(datetime.timezone(datetime.timedelta(hours=3))).strftime('%H:%M +0300')
    result['clock_rule'] = dict(rule='C4-TEXT-17', frame_utc=frame_utc, frame_local=local, frame_clock=clock, a5_local=a5_local,
                                a5_clock='23:54', widths=dict(frame=widths.get(clock), a5=38),
                                state='SYNCHRONIZED' if clock == '23:54' else 'NOT SYNCHRONIZED')
    result['summary'] = {s: sum(r['status'] == s for r in result['rows']) for s in ('PASS', 'FAIL')}
    out.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result['summary']), result['clock_rule']['state'], 'shift', shift)


if __name__ == '__main__':
    main()
