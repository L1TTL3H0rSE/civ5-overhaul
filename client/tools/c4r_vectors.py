"""Run C4q stimuli through client controls/Lua; keep expectations outside the client."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import struct
import hashlib

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity
from run_vectors import differences
from sv_storage import write


def texture_fixture(value, destination, serial):
    if not any(key in value for key in ('base_source', 'base_size', 'cached_resource')):
        return
    root = destination / ('texture-fixture-' + str(serial))
    root.mkdir(exist_ok=True)
    name = value.get('name', 'base.dds')
    base_source = value.get('base_source', 'mod-A')
    tile = value.get('marker_tile', value.get('bc_tile_size', 1))
    size = value.get('base_size', [1, 1])
    files = {}

    def dds(dimensions, index=False):
        width, height = dimensions
        data = bytearray(128 + width * height * (1 if index else 4))
        data[:4] = b'DDS '
        for offset, number in {4: 124, 12: height, 16: width, 76: 32, 80: 0x20000 if index else 0x41,
                               88: 8 if index else 32, 92: 255 if index else 0xff0000,
                               96: 0 if index else 0xff00, 100: 0 if index else 0xff,
                               104: 0 if index else 0xff000000}.items():
            struct.pack_into('<I', data, offset, number)
        data[116:121] = f'BC{tile:03X}'.encode()
        return data

    files[base_source + '/' + name] = dds(size)
    companion = str(Path(name).with_name(Path(name).stem + '-index' + Path(name).suffix)).replace('\\', '/')
    if value.get('companion_result') != 'absent' and 'cached_resource' not in value:
        source = value.get('companion_winner_source', base_source)
        files[source + '/' + companion] = (b'invalid DDS' if value.get('companion_result') == 'creation-failed'
                                           else dds(value.get('index_size') or [1, 1], True))
    for path, data in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    value['prepared_sources'] = dict(root=str(root), name=name,
        identities={path: hashlib.sha256(data).hexdigest() for path, data in files.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--families', nargs='+', default=['stack', 'bar', 'text', 'scroll', 'texture', 'network', 'locale'])
    parser.add_argument('--client', type=Path, default=OUT / 'client.exe')
    parser.add_argument('--label', default='c4r-vectors')
    args = parser.parse_args()
    assert args.label.replace('-', '').isalnum()
    destination = OUT / args.label
    destination.mkdir(exist_ok=True)
    report = dict(executable=identity(args.client), vectors=[])
    for family in args.families:
        document = json.loads((REPO / f'client/spec/contract-vectors/c4q-{family}.json').read_text())
        vectors = []
        for vector in document['vectors']:
            value = copy.deepcopy(vector['input'])
            if family == 'stack' and 'control' in value:
                control = value['control']
                value = copy.deepcopy(next(v['input'] for v in document['vectors']
                                           if v['id'] == 'C4-QSTACK.TopPanelDiploStack'))
                value['retained_control'] = control
            # Analyst scenarios carry retained/expected rectangles alongside stimulus.
            for child in value.get('children', []):
                if isinstance(child, dict):
                    for key in ('flow', 'expected_rect', 'c4p_rect'):
                        child.pop(key, None)
            value.pop('measured_layout', None)
            if family == 'text' and 'new_text' in value:
                value['font'] = next(v['input']['font'] for v in document['vectors']
                                     if v['input'].get('text') == value['new_text'])
            if family == 'text' and 'glyph' in value:
                value['font'] = vector['id'].split('.ink-')[1]
            if family == 'texture':
                texture_fixture(value, destination, len(vectors))
            vectors.append(dict(id=vector['id'], input=value))
        stimulus = destination / f'{family}.input.json'
        write(stimulus, dict(family=document['family'], vectors=vectors))
        command = [str(args.client), '--c4-vectors', str(stimulus), '--install', GAME,
                   '--mods', MODS, '--profile', str(OUT / 'm2-profile.json')]
        result = subprocess.run(command, cwd=REPO, capture_output=True, text=True, encoding='utf-8')
        (destination / f'{family}.stderr.log').write_text(result.stderr, encoding='utf-8')
        assert result.returncode == 0, result.stderr
        received = json.loads(result.stdout)
        write(destination / f'{family}.actual.json', received)
        actual = {v['id']: v for v in received['results']}
        assert len(actual) == len(vectors)
        for vector in document['vectors']:
            row = actual[vector['id']]
            expected = dict(vector['expected'])
            old_rect = expected.pop('c4p_rect_is_not_expected', None)
            errors = [row['error']] if 'error' in row else differences(row.get('actual'), expected)
            if old_rect is not None and row.get('actual', {}).get('rect') == old_rect:
                errors.append('retained incorrect C4p rectangle')
            if 'scenario' in vector['input'] and 'children' in vector['input'] and 'actual' in row:
                errors += differences(row['actual'].get('child_rects'),
                                      [c['expected_rect'] for c in vector['input']['children']], 'child_rects')
            status = 'NOT RUN' if 'not_run' in row else 'FAIL' if errors else 'PASS'
            report['vectors'].append(dict(id=vector['id'], status=status,
                                         errors=[row['not_run']] if status == 'NOT RUN' else errors))
            if status != 'PASS':
                print(status, vector['id'], report['vectors'][-1]['errors'])
    for status in ('PASS', 'FAIL', 'NOT RUN'):
        report[status] = sum(v['status'] == status for v in report['vectors'])
    write(destination / 'summary.json', report)
    print({k: report[k] for k in ('PASS', 'FAIL', 'NOT RUN')})
    return int(report['FAIL'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
