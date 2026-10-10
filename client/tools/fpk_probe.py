"""C1 measurement only: inspect installed FPK data; never extract to disk.

python client/tools/fpk_probe.py PACKAGE
The reader rejects layouts outside the measured contract. C3 owns production I/O.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import struct


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def exact(stream, count):
    data = stream.read(count)
    if len(data) != count:
        raise ValueError('truncated FPK')
    return data


def inspect(path):
    """Return table measurements, with absolute byte offsets into the package."""
    path = Path(path)
    length = path.stat().st_size
    entries = []
    with path.open('rb') as stream:
        header = exact(stream, 14)
        if header[:10] != bytes.fromhex('0600000046504b5f0000'):
            raise ValueError('unmeasured FPK header')
        count = struct.unpack_from('<I', header, 10)[0]
        if count > (length - 14) // 20:
            raise ValueError('impossible FPK entry count')
        for index in range(count):
            table_offset = stream.tell()
            name_length, = struct.unpack('<I', exact(stream, 4))
            if not 0 < name_length <= length - stream.tell() - 16:
                raise ValueError('invalid FPK name length')
            name = exact(stream, name_length).decode('latin-1')
            pad_length = -name_length % 4
            pad = exact(stream, pad_length)
            if pad != (bytes([pad_length]) + bytes(pad_length - 1) if pad_length else b''):
                raise ValueError('unmeasured FPK name padding')
            opaque_low, opaque_high, size, offset = struct.unpack('<4I', exact(stream, 16))
            if offset % 4 or offset + size > length:
                raise ValueError('FPK entry outside file or unaligned')
            entries.append(dict(index=index, name=name, name_length=name_length,
                                table_offset=table_offset, opaque_low=opaque_low,
                                opaque_high=opaque_high, size=size, offset=offset))
        table_end = stream.tell()
        cursor = table_end
        for entry in entries:
            aligned = (cursor + 3) & ~3
            if entry['offset'] != aligned:
                raise ValueError('unmeasured FPK gap/overlap/order')
            stream.seek(cursor)
            if exact(stream, aligned - cursor) != bytes(aligned - cursor):
                raise ValueError('nonzero FPK payload alignment bytes')
            cursor = entry['offset'] + entry['size']
        if length != (cursor + 3) & ~3:
            raise ValueError('unmeasured FPK trailing bytes')
        stream.seek(cursor)
        if exact(stream, length - cursor) != bytes(length - cursor):
            raise ValueError('nonzero FPK final alignment bytes')
    return dict(size=length, header_hex=header[:10].hex(), entry_count=count,
                table_end=table_end, entries=entries)


def payload(path, entry, limit=None):
    """Read a bounded entry or its prefix into memory only."""
    size = entry['size'] if limit is None else min(entry['size'], limit)
    if entry['offset'] < 0 or size < 0 or entry['offset'] + entry['size'] > Path(path).stat().st_size:
        raise ValueError('FPK payload outside file')
    with Path(path).open('rb') as stream:
        stream.seek(entry['offset'])
        return exact(stream, size)


def measure(path, table=None):
    table = table or inspect(path)
    entries = table['entries']
    # First, middle and last exercise table boundaries; a font pair exercises UI data.
    indices = {0, len(entries) // 2, len(entries) - 1} if entries else set()
    indices.update(e['index'] for e in entries if e['name'].lower() in
                   ('twcenmt14.dds', 'twcenmt14-index.dds', 'civilzationvatlas.dds'))
    vectors = []
    for index in sorted(indices):
        entry = entries[index]
        vectors.append(dict(entry, sha256=hashlib.sha256(payload(path, entry)).hexdigest()))
    return dict(size=table['size'], sha256=sha256(path), entry_count=len(entries),
                table_end=table['table_end'],
                names=dict(min_length=min((e['name_length'] for e in entries), default=0),
                           max_length=max((e['name_length'] for e in entries), default=0),
                           non_ascii=sum(not e['name'].isascii() for e in entries),
                           not_lowercase=sum(e['name'] != e['name'].lower() for e in entries),
                           contains_path_separator=sum('/' in e['name'] or '\\' in e['name'] for e in entries),
                           duplicate_names=len(entries) - len({e['name'] for e in entries})),
                entry_bytes=sum(e['size'] for e in entries),
                extensions=dict(sorted(collections.Counter(Path(e['name']).suffix.lower() for e in entries).items())),
                name_padding_counts=dict(sorted(collections.Counter(str(-e['name_length'] % 4) for e in entries).items())),
                opaque_words=dict(sorted(collections.Counter(f"{e['opaque_low']}:{e['opaque_high']}" for e in entries).items())),
                vectors=vectors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.package), indent=2))


if __name__ == '__main__':
    main()
