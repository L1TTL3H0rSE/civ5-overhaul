"""Verify retained M1 artifacts without reading game data or changing acceptance criteria."""
import collections
import json
from pathlib import Path
import struct
import zlib

from build import OUT, ROOT, save, sha


def png(path):
    data = path.read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'PNG signature'
    pos, payload, size, channels = 8, bytearray(), None, None
    while pos < len(data):
        length, kind = struct.unpack_from('>I4s', data, pos)
        block = data[pos+8:pos+8+length]
        crc = struct.unpack_from('>I', data, pos+8+length)[0]
        assert zlib.crc32(kind + block) == crc, 'PNG CRC'
        if kind == b'IHDR':
            w, h, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', block)
            assert (w, h) == (3840, 2160) and depth == 8 and color in (2, 6)
            assert (compression, filtering, interlace) == (0, 0, 0)
            size, channels = (w, h), 3 if color == 2 else 4
        elif kind == b'IDAT':
            payload.extend(block)
        pos += length + 12
        if kind == b'IEND':
            break
    assert pos == len(data) and size is not None, 'PNG chunk boundaries'
    pixels = zlib.decompress(payload)
    stride = size[0] * channels + 1
    assert len(pixels) == stride * size[1], 'PNG decompressed size'
    assert all(pixels[y*stride] <= 4 for y in range(size[1])), 'PNG filters'
    return dict(status='PASS', dimensions=list(size), bytes=len(data), sha256=sha(path),
                checked='signature, every chunk CRC, dimensions, decompression length and filter IDs; no pixel equivalence claim')


def main():
    def read(path):
        return json.loads(Path(path).read_text(encoding='utf-8'))
    left, right = read(OUT/'m1-tree.json'), read(OUT/'c3-tree.json')
    # Python numeric equality intentionally equates JSON 0 and 0.0.
    assert left == right, 'retained BV1/C3 control trees differ'
    def nodes(node):
        yield node
        for child in node['children']:
            yield from nodes(child)
    tree = list(nodes(left))
    missing = read(OUT/'m1-missing.json')
    c3_missing = read(ROOT/'client/out/m1-missing.json')
    api_counts = collections.Counter(row['api'] for row in missing)
    assert api_counts == collections.Counter(row['api'] for row in c3_missing), 'diagnostic API counts differ'
    lua = read(OUT/'m1-lua.json')
    assert lua == read(ROOT/'client/out/m1-lua.json'), 'Lua source/order/completion trace differs'
    report = dict(tree_parity='PASS: exact parsed JSON tree equality against read-only C3 spike output',
                  tree_nodes=len(tree), eager_contexts=sum(n['type']=='Context' and not n['deferred'] for n in tree),
                  lua_chunks=len(lua), lua_completed=sum(r['completed'] for r in lua),
                  lua_failed=sum(not r['completed'] for r in lua), lua_trace_parity='PASS',
                  missing_count=len(missing), missing_labels=len(api_counts), diagnostic_api_counts=api_counts,
                  provider_blockers=['UI.GetVersionInfo', 'UI.CheckForCommandLineInvitation'],
                  screenshots={name:png(OUT/name) for name in ('m1.png','c3-m1.png')},
                  source_scope='C3 is another partial spike, not the original-client reference; full M1/reference acceptance NOT RUN')
    save(OUT/'artifact-verification.json', report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
