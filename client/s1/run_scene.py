"""Gated scene acceptance captures; all timings are NOT VALID - interference."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import zlib
from support import HERE, ROOT, OUT, GAME, owned, check_profile, sha, write


def png_bytes(width, height, rgba):
    if len(rgba) != width * height * 4:
        raise ValueError('RGBA extent')
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    rows = b''.join(b'\0' + rgba[y*width*4:(y+1)*width*4] for y in range(height))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=OUT / 'build/s1.exe')
    parser.add_argument('--install', default=GAME)
    parser.add_argument('--out', type=Path, default=OUT / 'scene')
    parser.add_argument('--workload', choices=['small', 'heavy'], default='small')
    parser.add_argument('--physical', choices=['3834x2120', '1920x1080'], default='3834x2120')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        data = png_bytes(1, 1, b'\x12\x34\x56\xff')
        assert data[:8] == b'\x89PNG\r\n\x1a\n'
        offset, chunks = 8, {}
        while offset < len(data):
            size = struct.unpack_from('>I', data, offset)[0]
            kind = data[offset+4:offset+8]; payload = data[offset+8:offset+8+size]
            assert struct.unpack_from('>I', data, offset+8+size)[0] == zlib.crc32(kind+payload)
            chunks[kind] = payload; offset += size+12
        assert zlib.decompress(chunks[b'IDAT']) == b'\0\x12\x34\x56\xff'
        print('PASS PNG chunk, CRC and lossless row round trip')
        return
    check_profile()
    out = owned(args.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'run.json').exists():
        raise ValueError('use a fresh scene output directory to preserve prior evidence')
    command = [str(args.exe.resolve()), '--install', args.install, '--scene', args.workload,
               '--physical', args.physical, '--out', str(out)]
    with (out / 'native.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'native exit {result.returncode:#x}: ' + (out / 'native.log').read_text()[-8000:])
    report = json.loads((out / 'run.json').read_text())
    width, height = map(int, args.physical.split('x'))
    captures = []
    for capture in report['captures']:
        stem = out / f"frame-{capture['frame']}"
        rgba = stem.with_suffix('.rgba'); image = stem.with_suffix('.png'); audit = stem.with_suffix('.audit.json')
        pixels = rgba.read_bytes(); image.write_bytes(png_bytes(width, height, pixels))
        captures.append(dict(frame=capture['frame'], png=str(image.relative_to(ROOT)), png_sha256=sha(image),
                             rgba_sha256=sha(rgba), audit=str(audit.relative_to(ROOT)), audit_sha256=sha(audit),
                             gpu_skin_check=capture['gpu_skin_check']))
    result = dict(command=command, implementation_revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  executable_sha256=sha(args.exe), source_build=json.loads((args.exe.parent / 'build.json').read_text()),
                  shader_sha256=sha(HERE / 'scene.hlsl'), workload=args.workload, physical=[width, height],
                  captures=captures, timing_status='NOT VALID - interference; acceptance only', run_sha256=sha(out / 'run.json'))
    write(out / 'capture-summary.json', result)
    print(f'CAPTURED {args.workload} {args.physical}: {len(captures)} frames; semantic/visual audit pending')


if __name__ == '__main__':
    main()
