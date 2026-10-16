"""C4s stimuli through client controls/submission/GPU; analyst expectations stay in Python."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity
from run_vectors import differences
from sv_storage import write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client', type=Path, default=OUT / 'client.exe')
    parser.add_argument('--label', default='c4t-vectors')
    args = parser.parse_args()
    destination = OUT / args.label
    destination.mkdir(exist_ok=True)
    resources = destination / 'resources'
    resources.mkdir(exist_ok=True)
    report = dict(executable=identity(args.client), vectors=[])
    for family in ('texturebar', 'bar', 'progress'):
        document = json.loads((REPO / f'client/spec/contract-vectors/c4s-{family}.json').read_text())
        vectors = []
        for vector in document['vectors']:
            value = dict(vector['input'])
            if 'scope' in value:
                # The analyst's named DATA envelope is the inventory stimulus, not its counts.
                data = json.loads((REPO / 'client/spec/c4s-data.json').read_text())
                value['inventory_sources'] = [r for r in data['files'] if r['path'].lower().endswith('.xml')]
            width, height = value.get('texture_logical_extent', [64, 256])
            name = f'{width}x{height}.dds'
            target = resources / name
            if not target.exists():
                data = bytearray(128 + width * height * 4)
                data[:4] = b'DDS '
                for offset, number in {4:124, 12:height, 16:width, 76:32, 80:0x41, 88:32,
                                       92:0xff0000, 96:0xff00, 100:0xff, 104:0xff000000}.items():
                    struct.pack_into('<I', data, offset, number)
                for i in range(width * height):
                    data[128+4*i:132+4*i] = bytes((i // width % 256, i % width % 256, 255, 255))
                target.write_bytes(data)
            value['prepared_texture'] = dict(root=str(resources), name=name,
                sha256=hashlib.sha256(target.read_bytes()).hexdigest())
            vectors.append(dict(id=vector['id'], input=value))
        stimulus = destination / f'{family}.input.json'
        write(stimulus, dict(family=document['family'], vectors=vectors))
        result = subprocess.run([str(args.client), '--c4-vectors', str(stimulus), '--install', GAME,
            '--mods', MODS, '--profile', str(OUT / 'm2-profile.json')], cwd=REPO,
            capture_output=True, text=True, encoding='utf-8')
        (destination / f'{family}.stderr.log').write_text(result.stderr, encoding='utf-8')
        (destination / f'{family}.stdout.log').write_text(result.stdout, encoding='utf-8')
        assert result.returncode == 0, result.stderr
        received = json.loads(result.stdout.splitlines()[-1])
        write(destination / f'{family}.actual.json', received)
        actual = {r['id']: r for r in received['results']}
        assert set(actual) == {v['id'] for v in document['vectors']}
        for vector in document['vectors']:
            row = actual[vector['id']]
            errors = [row['error']] if 'error' in row else differences(row.get('actual'), vector['expected'])
            status = 'NOT RUN' if 'not_run' in row else 'FAIL' if errors else 'PASS'
            report['vectors'].append(dict(id=vector['id'], status=status,
                errors=[row['not_run']] if status == 'NOT RUN' else errors))
            if status != 'PASS':
                print(status, vector['id'], report['vectors'][-1]['errors'])
    for status in ('PASS', 'FAIL', 'NOT RUN'):
        report[status] = sum(r['status'] == status for r in report['vectors'])
    # Independent DDS levels distinguish implicit native LOD from explicit smooth mip zero.
    mip = bytearray(128)
    mip[:4] = b'DDS '
    for offset, number in {4:124, 12:8, 16:8, 28:4, 76:32, 80:0x41, 88:32,
                           92:0xff0000, 96:0xff00, 100:0xff, 104:0xff000000}.items():
        struct.pack_into('<I', mip, offset, number)
    for edge, rgba in [(8,(255,0,0,255)), (4,(0,255,0,255)), (2,(0,0,255,255)), (1,(255,255,255,255))]:
        mip += bytes((rgba[2],rgba[1],rgba[0],rgba[3])) * (edge*edge)
    texture = resources / 'mips.dds'
    texture.write_bytes(mip)
    vectors = [dict(id='C4t.regular-mip-' + ('smooth' if smooth else 'native'), input=dict(
        mip_chain=True, mip_smooth=smooth, prepared_texture=dict(root=str(resources), name=texture.name,
        sha256=hashlib.sha256(mip).hexdigest()))) for smooth in (False,True)]
    stimulus = destination / 'mips.input.json'
    write(stimulus, dict(family='C4-STEXTUREBAR', vectors=vectors))
    result = subprocess.run([str(args.client), '--c4-vectors', str(stimulus), '--install', GAME,
        '--mods', MODS, '--profile', str(OUT / 'm2-profile.json')], cwd=REPO,
        capture_output=True, text=True, encoding='utf-8')
    (destination / 'mips.stdout.log').write_text(result.stdout, encoding='utf-8')
    (destination / 'mips.stderr.log').write_text(result.stderr, encoding='utf-8')
    assert result.returncode == 0, result.stderr
    actual = json.loads(result.stdout.splitlines()[-1])
    write(destination / 'mips.actual.json', actual)
    report['regular_mip_checks'] = []
    for row, rgba in zip(actual['results'], ([1,1,1,1],[1,0,0,1])):
        errors = [row['error']] if 'error' in row else differences(row.get('actual'), dict(uploaded_levels=4,gpu_rgba=rgba))
        report['regular_mip_checks'].append(dict(id=row['id'], status='FAIL' if errors else 'PASS', errors=errors))
    write(destination / 'summary.json', report)
    print({k:report[k] for k in ('PASS', 'FAIL', 'NOT RUN')})
    print(report['regular_mip_checks'])
    return int(report['FAIL'] != 0 or any(r['status'] != 'PASS' for r in report['regular_mip_checks']))


if __name__ == '__main__':
    raise SystemExit(main())
