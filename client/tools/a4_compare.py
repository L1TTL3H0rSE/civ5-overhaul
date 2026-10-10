"""M1 RGB comparison, stdlib only; never registers, scales or masks inputs.

python client/tools/a4_compare.py --dir host/work/astra/20261010-a4
Missing reference is NOT VERIFIED. Numbers alone never establish M1 PASS.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
from pathlib import Path
import struct
import zlib

from a4_capture import png_bytes


def decode_png(blob):
    if blob[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('not PNG')
    pos, packed, header, ended = 8, bytearray(), None, False
    while pos < len(blob):
        if pos + 12 > len(blob):
            raise ValueError('truncated PNG chunk')
        size = struct.unpack_from('>I', blob, pos)[0]
        if pos + size + 12 > len(blob):
            raise ValueError('truncated PNG payload')
        kind, data = blob[pos+4:pos+8], blob[pos+8:pos+8+size]
        if zlib.crc32(kind + data) != struct.unpack_from('>I', blob, pos+8+size)[0]:
            raise ValueError('PNG CRC mismatch')
        if kind == b'IHDR':
            if header is not None or pos != 8 or size != 13:
                raise ValueError('invalid IHDR')
            header = struct.unpack('>IIBBBBB', data)
        elif kind == b'IDAT':
            packed.extend(data)
        elif kind == b'IEND':
            ended = size == 0
            pos += size + 12
            break
        elif kind[0] & 32 == 0:
            raise ValueError('unsupported critical PNG chunk')
        pos += size + 12
    if header is None or not ended or pos != len(blob):
        raise ValueError('incomplete PNG')
    width, height, depth, color, compression, filtering, interlace = header
    if (depth != 8 or color not in (2, 6) or compression or filtering or interlace
            or not 0 < width * height <= 100_000_000):
        raise ValueError('only bounded, noninterlaced 8-bit RGB/RGBA PNG supported')
    channels = 3 if color == 2 else 4
    stride = width * channels
    expected = (stride + 1) * height
    inflater = zlib.decompressobj()
    raw = inflater.decompress(packed, expected + 1)
    if len(raw) != expected or not inflater.eof or inflater.unused_data:
        raise ValueError('PNG inflated length/end mismatch')
    rgb, previous = bytearray(), bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        method = raw[start]
        row = bytearray(raw[start+1:start+1+stride])
        if method not in range(5):
            raise ValueError('unknown PNG filter')
        if method:
            for i in range(stride):
                a, b, c = (row[i-channels] if i >= channels else 0), previous[i], (previous[i-channels] if i >= channels else 0)
                if method == 1: prediction = a
                elif method == 2: prediction = b
                elif method == 3: prediction = (a + b) // 2
                else:
                    p = a + b - c
                    da, db, dc = abs(p-a), abs(p-b), abs(p-c)
                    prediction = a if da <= db and da <= dc else b if db <= dc else c
                row[i] = (row[i] + prediction) & 255
        if channels == 3:
            rgb.extend(row)
        else:
            # RGB is the contract metric; alpha is not composited against a new background.
            part = bytearray(width * 3)
            part[0::3], part[1::3], part[2::3] = row[0::4], row[1::4], row[2::4]
            rgb.extend(part)
        previous = row
    return width, height, rgb


def rect_checked(rect, width, height):
    if len(rect) != 4 or any(int(n) != n for n in rect):
        raise ValueError('rect must contain four physical integers')
    x, y, w, h = map(int, rect)
    if x < 0 or y < 0 or w <= 0 or h <= 0 or x+w > width or y+h > height:
        raise ValueError(f'rect outside image: {rect}')
    return x, y, w, h


def metrics(diff, width, height, rect):
    x, y, w, h = rect_checked(rect, width, height)
    maximum, squared, over, changed = 0, 0, 0, 0
    left, top, right, bottom = width, height, -1, -1
    for yy in range(y, y+h):
        row = diff[(yy*width+x)*3:(yy*width+x+w)*3]
        for xx, (r, g, b) in enumerate(zip(row[0::3], row[1::3], row[2::3]), x):
            value = max(r, g, b)
            maximum = max(maximum, value)
            squared += r*r + g*g + b*b
            over += value > 2
            if value:
                changed += 1
                left, top, right, bottom = min(left, xx), min(top, yy), max(right, xx), max(bottom, yy)
    return dict(max_channel_diff=maximum, rgb_rmse=math.sqrt(squared/(w*h*3)),
                pixels_over_2=over, changed_pixels=changed, pixels=w*h,
                changed_bbox=None if not changed else [left, top, right-left+1, bottom-top+1])


def difference(a, b):
    if a[:2] != b[:2]:
        raise ValueError('profile size mismatch; no crop or resampling allowed')
    return bytearray(abs(x-y) for x, y in zip(a[2], b[2]))


def stability(frames):
    result = []
    for (name_a, a), (name_b, b) in itertools.combinations(frames, 2):
        if a[:2] != b[:2]:
            result.append(dict(pair=[name_a, name_b], stable=False, error='different dimensions'))
            continue
        if a[2] == b[2]:
            values = dict(max_channel_diff=0, rgb_rmse=0, pixels_over_2=0, changed_pixels=0,
                          pixels=a[0]*a[1], changed_bbox=None)
        else:
            values = metrics(difference(a, b), *a[:2], [0, 0, *a[:2]])
        result.append(dict(pair=[name_a, name_b], stable=values['changed_pixels'] == 0, **values))
    return dict(frames=len(frames), status='STABLE' if len(frames) == 3 and all(r['stable'] for r in result)
                else 'NOT VERIFIED' if len(frames) < 3 else 'UNSTABLE', pairs=result)


def nodes(root):
    yield root
    for child in root.get('children', []) + root.get('chrome', []):
        yield from nodes(child)


def regions(tree):
    visible = [n for n in nodes(tree) if n.get('visible')]
    menu = [n for n in visible if n['instance'] == 'FrontEnd/MainMenu']
    def unique(candidates):
        if len(candidates) != 1:
            raise ValueError(f'expected one region control, found {len(candidates)}')
        return candidates[0]
    background = unique([n for n in visible if str(n.get('texture', '')).lower().endswith('civilzationvatlas.dds')])
    logo = unique([n for n in menu if n['id'] == 'Civ5Logo'])
    frame = unique([n for n in menu if n['type'] == 'Grid' and str(n.get('texture', '')).lower().endswith('grid9detail162.dds')])
    result = [dict(name=name, rect=n['physical_rect'], kind='image') for name, n in
              [('background', background), ('logo', logo), ('frame', frame)]]
    for name in ['SinglePlayerButton', 'MultiplayerButton', 'ModsButton', 'OptionsButton', 'OtherButton', 'ExpansionRulesSwitch', 'ExitButton', 'VersionNumber']:
        n = unique([n for n in menu if n['id'] == name])
        if name != 'VersionNumber':
            result.append(dict(name=name, rect=n['physical_rect'], kind='button'))
        # GridButton text has no separate glyph rect in this dump. Report its full control rect.
        result.append(dict(name=name + '.label', rect=n['physical_rect'], kind='label', text=n['text'],
                           font=n['font'], font_style=n['font_style'], label_rect_basis='own-tree physical control rect; not glyph coverage'))
    return result


def text_bbox(frame, rect, reject_border_components=False):
    width, height, rgb = frame
    x, y, w, h = rect_checked(rect, width, height)
    # Diagnostic label search only: keep side trims out; comparison metrics still use the entire control.
    if reject_border_components:
        x, w = x + w // 4, w - 2 * (w // 4)
    points = set()
    for yy in range(y, y+h):
        for xx in range(x, x+w):
            i = (yy*width+xx)*3
            r, g, b = rgb[i:i+3]
            # Predeclared diagnostic threshold, not a glyph mask or geometry assertion.
            if min(r, g, b) >= 145 and max(r, g, b)-min(r, g, b) <= 80:
                points.add((xx, yy))
    if reject_border_components:
        kept = set()
        while points:
            seed = points.pop()
            component, pending = {seed}, [seed]
            while pending:
                xx, yy = pending.pop()
                for dx, dy in itertools.product((-1, 0, 1), repeat=2):
                    neighbor = xx+dx, yy+dy
                    if neighbor in points:
                        points.remove(neighbor); component.add(neighbor); pending.append(neighbor)
            if len(component) >= 3 and not any(xx in (x, x+w-1) or yy in (y, y+h-1) for xx, yy in component):
                kept.update(component)
        points = kept
    bbox = None
    if points:
        xs, ys = zip(*points)
        bbox = [min(xs), min(ys), max(xs)-min(xs)+1, max(ys)-min(ys)+1]
    return dict(bbox=bbox, pixels=len(points), search_rect=[x, y, w, h],
                search_basis='central half of button control' if reject_border_components else 'full label control',
                border_components_rejected=reject_border_components,
                threshold='min(R,G,B)>=145 and max(R,G,B)-min(R,G,B)<=80; 8-connected components',
                qualification='diagnostic threshold bounds; glyph identity and shadows NOT VERIFIED')


def compare(directory, physical=(3840, 2160), own_prefix='own', region_definitions=None):
    report = dict(utc=datetime.now(timezone.utc).isoformat(), verdict='NOT VERIFIED',
                  units='RGB byte values 0..255; RMSE over all three channels',
                  alignment='none; exact same client rectangle; no resampling, registration or masks',
                  font_aa_rim='NOT APPLIED: own-tree has control rectangles but no glyph/layer coverage; plain numbers only',
                  thresholds=dict(ordinary_channel_max=2, font_rim_channel_max=16, font_rim_rgb_rmse_max=4),
                  geometry_assertions='NOT VERIFIED: screenshot threshold bounds are not original logical/hit rectangles',
                  source_provider_reload_assertions='NOT VERIFIED: original-client trace must be supplied separately',
                  declared_physical=list(physical), own_prefix=own_prefix,
                  hashes={}, regions=[], label_offsets=[])
    groups = {}
    for group in ('ref', 'own'):
        frames = []
        for i in range(1, 4):
            prefix = own_prefix if group == 'own' else group
            path = directory/f'{prefix}-{i}.png'
            if path.exists():
                blob = path.read_bytes()
                report['hashes'][path.name] = hashlib.sha256(blob).hexdigest()
                frames.append((path.name, decode_png(blob)))
        groups[group] = frames
        report[group+'_stability'] = stability(frames)
    tree_path = directory/f'{own_prefix}-tree.json'
    if tree_path.exists():
        report['hashes'][tree_path.name] = hashlib.sha256(tree_path.read_bytes()).hexdigest()
        # C3f handoff: fixed A4c regions survive a different selected UI source.
        if region_definitions is None:
            report['regions'] = regions(json.loads(tree_path.read_text(encoding='utf-8-sig')))
    if region_definitions is not None:
        report['regions'] = json.loads(json.dumps(region_definitions))
    for row in report['regions']:
        row['metrics'] = None
        row['status'] = 'NOT VERIFIED: reference unavailable'
        if row['kind'] == 'label':
            report['label_offsets'].append(dict(name=row['name'], reference=None,
                                                own=text_bbox(groups['own'][0][1], row['rect'], row['name'] != 'VersionNumber.label') if groups['own'] else None,
                                                own_minus_reference_xywh=None, status='NOT VERIFIED: reference unavailable'))
    if not groups['ref'] or not groups['own']:
        report['reason'] = 'missing reference or own capture; no diff.png can be produced'
        return report
    if not report['regions']:
        report['reason'] = 'own-tree.json missing; required region and label assertions unavailable'
        return report
    ref, own = groups['ref'][0][1], groups['own'][0][1]
    report['dimensions'] = dict(ref=list(ref[:2]), own=list(own[:2]))
    if ref[:2] != tuple(physical) or own[:2] != ref[:2]:
        for row in report['regions']:
            row['status'] = 'NOT VERIFIED: client viewport gate failed'
        for row in report['label_offsets']:
            row['status'] = 'NOT VERIFIED: client viewport gate failed'
        report['reason'] = 'separate profile: viewport gate failed; comparison stopped'
        return report
    if any(report[g+'_stability']['status'] != 'STABLE' for g in ('ref', 'own')):
        for row in report['regions']:
            row['status'] = 'NOT VERIFIED: stability gate failed'
        report['reason'] = 'three stable frames required; comparison stopped; inspect changed_bbox and recapture once'
        return report
    diff = difference(ref, own)
    report['label_offsets'] = []
    path = directory/'diff.png'
    path.write_bytes(png_bytes(*ref[:2], diff))
    report['hashes'][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    for row in report['regions']:
        row['metrics'] = metrics(diff, *ref[:2], row['rect'])
        row['status'] = 'PLAIN METRICS; AA rim NOT APPLIED'
        if row['kind'] == 'label':
            reject_border = row['name'] != 'VersionNumber.label'
            a, b = text_bbox(ref, row['rect'], reject_border), text_bbox(own, row['rect'], reject_border)
            offsets = None if a['bbox'] is None or b['bbox'] is None else [b['bbox'][j]-a['bbox'][j] for j in range(4)]
            report['label_offsets'].append(dict(name=row['name'], reference=a, own=b,
                                                own_minus_reference_xywh=offsets, units='physical pixels'))
    maximum = max(diff)
    text_rects = [rect_checked(r['rect'], *ref[:2]) for r in report['regions'] if r['kind'] == 'label']
    outside_text = 0
    for y in range(ref[1]):
        spans = [(x, x+w) for x, yy, w, h in text_rects if yy <= y < yy+h]
        row = diff[y*ref[0]*3:(y+1)*ref[0]*3]
        outside_text += sum(max(r, g, b) > 2 and not any(left <= x < right for left, right in spans)
                            for x, (r, g, b) in enumerate(zip(row[0::3], row[1::3], row[2::3])))
    report['pixels_over_2_outside_all_text_control_rects'] = outside_text
    report['reason'] = ('measured difference violates channel limit outside text, or exceeds even the font-rim limit' if maximum > 16 or outside_text
                        else 'plain pixel metrics do not establish source/provider/geometry/vector and AA-rim gates')
    if maximum > 16 or outside_text:
        report['verdict'] = 'FAIL'
    return report


def self_test():
    rgb = bytes([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])
    assert decode_png(png_bytes(2, 2, rgb)) == (2, 2, rgb)
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind+data))
    first, second = bytes([10, 20, 30, 40, 50, 60]), bytes([15, 25, 35, 45, 55, 65])
    for method, encoded in enumerate([second, bytes([15, 25, 35, 30, 30, 30]), bytes([5]*6), bytes([10, 15, 20, 18, 18, 18]), bytes([5]*6)]):
        blob = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 2, 2, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(b'\0'+first+bytes([method])+encoded)) + chunk(b'IEND', b''))
        assert decode_png(blob) == (2, 2, first+second), method
    rgba = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes([0, 1, 2, 3, 255]))) + chunk(b'IEND', b''))
    assert decode_png(rgba) == (1, 1, bytes([1, 2, 3]))
    corrupt = bytearray(png_bytes(2, 2, rgb)); corrupt[-5] ^= 1
    try: decode_png(corrupt)
    except ValueError: pass
    else: raise AssertionError('corrupt CRC accepted')
    a = (2, 1, bytes(6)); b = (2, 1, bytes([0, 2, 3, 0, 0, 0]))
    values = metrics(difference(a, b), 2, 1, [0, 0, 2, 1])
    assert values['max_channel_diff'] == 3 and values['pixels_over_2'] == 1
    assert values['changed_bbox'] == [0, 0, 1, 1] and math.isclose(values['rgb_rmse'], math.sqrt(13/6))
    assert stability([('a', a), ('b', a), ('c', a)])['status'] == 'STABLE'
    assert stability([('a', a), ('b', b), ('c', a)])['status'] == 'UNSTABLE'
    assert stability([])['status'] == 'NOT VERIFIED'
    try: difference(a, (1, 2, bytes(6)))
    except ValueError: pass
    else: raise AssertionError('shape mismatch accepted')
    assert text_bbox((2, 1, bytes([0, 0, 0, 200, 200, 200])), [0, 0, 2, 1])['bbox'] == [1, 0, 1, 1]
    test_rgb = bytearray(7*5*3)
    for x, y in [(0, 0), (0, 1), (0, 2), (3, 2), (4, 2), (3, 3), (4, 3)]:
        test_rgb[(y*7+x)*3:(y*7+x)*3+3] = bytes([200]*3)
    assert text_bbox((7, 5, test_rgb), [0, 0, 7, 5], True)['bbox'] == [3, 2, 2, 2]
    # Bright trim detached from the control edge must not become a text offset.
    trim = bytearray(20*8*3)
    for xx in [2, 8, 9]:
        for yy in [2, 3, 4]:
            trim[(yy*20+xx)*3:(yy*20+xx)*3+3] = bytes([200]*3)
    assert text_bbox((20, 8, trim), [0, 0, 20, 8], True)['bbox'] == [8, 2, 2, 3]
    # A4b supplied a real reference at a different viewport; it was not missing.
    import tempfile
    from unittest.mock import patch
    out = Path(__file__).resolve().parents[1] / 'out'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temporary:
        directory = Path(temporary)
        for group in ('ref', 'own'):
            for i in range(1, 4):
                (directory / f'{group}-{i}.png').write_bytes(png_bytes(2, 1, bytes(6)))
        (directory / 'own-tree.json').write_text('{}', encoding='utf-8')
        with patch(__name__ + '.regions', return_value=[dict(name='test.label', rect=[0, 0, 2, 1], kind='label')]):
            gated = compare(directory)
        assert gated['ref_stability']['status'] == gated['own_stability']['status'] == 'STABLE'
        assert gated['verdict'] == 'NOT VERIFIED' and not (directory / 'diff.png').exists()
        assert gated['label_offsets'][0]['status'] == 'NOT VERIFIED: client viewport gate failed'
        assert gated['label_offsets'][0]['own_minus_reference_xywh'] is None
        with patch(__name__ + '.regions', return_value=[dict(name='test.label', rect=[0, 0, 2, 1], kind='label')]):
            declared = compare(directory, (2, 1))
        assert declared['verdict'] == 'NOT VERIFIED' and (directory / 'diff.png').exists()
        assert declared['regions'][0]['metrics']['max_channel_diff'] == 0
        for i in range(1, 4):
            (directory / f'own-{i}.png').rename(directory / f'own-p2-{i}.png')
            (directory / f'own-p2-{i}.png').write_bytes(png_bytes(2, 1, bytes([17, 0, 0, 0, 0, 0])))
        (directory / 'own-tree.json').rename(directory / 'own-p2-tree.json')
        with patch(__name__ + '.regions', return_value=[dict(name='test', rect=[0, 0, 2, 1], kind='image')]):
            failed = compare(directory, (2, 1), 'own-p2')
        assert failed['verdict'] == 'FAIL' and failed['regions'][0]['metrics']['pixels_over_2'] == 1
        fixed = [dict(name='frozen', rect=[1, 0, 1, 1], kind='image')]
        with patch(__name__ + '.regions', side_effect=AssertionError('fixed regions must bypass source-tree discovery')):
            frozen = compare(directory, (2, 1), 'own-p2', fixed)
        assert frozen['regions'][0]['metrics']['pixels_over_2'] == 0
        assert 'metrics' not in fixed[0] and frozen['regions'][0]['rect'] == [1, 0, 1, 1]
    print('PASS compare PNG/CRC/RGB metrics/strict threshold/bounds/stability checks')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir', type=Path)
    parser.add_argument('--physical', choices=['3840x2160', '3834x2120'], default='3840x2160',
                        help='explicit default or owner decision 41 P2 viewport; never resizes inputs')
    parser.add_argument('--own-prefix', choices=['own', 'own-p2'], default='own')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.dir is None:
        parser.error('--dir is required')
    report = compare(args.dir, tuple(map(int, args.physical.split('x'))), args.own_prefix)
    (args.dir/'comparison.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(report['verdict'] + ': ' + report['reason'])
    print('reference:', report['ref_stability']['status'], '/ own:', report['own_stability']['status'])


if __name__ == '__main__':
    main()
