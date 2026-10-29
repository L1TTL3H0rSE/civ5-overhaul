"""Exercise the real private header export without opening a gamecore session."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import struct


def string(value):
    return struct.pack('<I', len(value)) + value


def original(value, version=b'1.0.3.279', build=b'403694'):
    prefix = b'CIV5' + struct.pack('<I', 8) + string(version) + string(build) + struct.pack('<I', 128)
    fields = b''.join(string(v) for v in (b'CIVILIZATION_ROME', b'HANDICAP_PRINCE', b'ERA_ANCIENT',
                                        b'ERA_CLASSICAL', b'GAMESPEED_STANDARD', b'WORLDSIZE_HUGE', b'map.lua'))
    lists = struct.pack('<II', 0, 0)
    tail = struct.pack('<II', 0, 0) + string(b'PLAYERCOLOR_ROME') + bytes(16) + string(b'1.0.0') + bytes(16) + struct.pack('<I', 0)
    return prefix + bytes([value]) + fields + lists + tail, len(prefix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True, help='fresh private directory on E:')
    parser.add_argument('--owner-save', type=Path, required=True)
    args = parser.parse_args()
    bundle, out = args.bundle.resolve(), args.out.resolve()
    assert out.drive.upper() == 'E:' and not out.exists() and bundle.drive.upper() == 'E:'
    checksums = {}
    for line in (bundle / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split(None, 1); name = name.lstrip('*')
        assert Path(name).name == name and len(digest) == 64
        assert hashlib.sha256((bundle / name).read_bytes()).hexdigest() == digest
        checksums[name] = digest
    assert 'civ5core64.dll' in checksums
    out.mkdir(parents=True)
    report = dict(bundle=str(bundle), checksums=checksums, core_open=False, cases=[], status='RUNNING')
    # The caller must pass the repository's memory/disk gates before starting this bounded native service probe.
    with os.add_dll_directory(str(bundle)):
        dll = ctypes.CDLL(str(bundle / 'civ5core64.dll'))
        dll.civ5core_read_save_header.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        dll.civ5core_read_save_header.restype = ctypes.c_char_p
        dll.civ5core_last_error.restype = ctypes.c_char_p
        def check(name, data, expected=None, path=None):
            path = path or out / (name + '.Civ5Save')
            if data is not None:
                with path.open('xb') as stream: stream.write(data)
            raw = dll.civ5core_read_save_header(os.fsencode(str(out)), os.fsencode(str(path)))
            row = dict(case=name, accepted=bool(raw))
            if expected is None:
                row['error'] = (dll.civ5core_last_error() or b'').decode('utf-8')
                assert not raw and row['error'], row
            else:
                assert raw, (name, dll.civ5core_last_error())
                header = json.loads(raw)
                row['game_type'] = header['metadata']['GameType']
                assert row['game_type'] == str(expected) and header['metadata_status'] == 'embedded_header', row
                assert header['layout'] == 8 and header['turn'] == 128
                assert header['checkpoint_sha256'] == hashlib.sha256(data).hexdigest()
            report['cases'].append(row)
        try:
            for value, expected in ((0, 0), (1, 1), (2, 2), (3, 3), (127, 127), (128, -128), (255, -1)):
                for label, version, build in (('normal', b'1.0.3.279', b'403694'), ('short', b'', b'x'),
                                              ('long', b'v' * 137, b'b' * 257)):
                    data, _ = original(value, version, build)
                    check('%s-%02x' % (label, value), data, expected)
            data, offset = original(0)
            for length in range(len(data)):
                check('truncated-%03d' % length, data[:length])
            check('unsupported-layout', data[:4] + struct.pack('<I', 7) + data[8:])
            check('oversized-string', data[:8] + struct.pack('<I', 4097) + data[12:])
            check('invalid-utf8', original(0, b'\xff')[0])
            check('embedded-nul', original(0, b'a\x00b')[0])
            check('turn-overflow', data[:offset - 4] + struct.pack('<I', 0x80000000) + data[offset:])
            lists = offset + 1
            for _ in range(7):
                lists += 4 + struct.unpack_from('<I', data, lists)[0]
            tail = data[lists + 8:]
            check('dlc-count-bound', data[:lists] + struct.pack('<II', 256, 0) + tail)
            check('mod-count-bound', data[:lists] + struct.pack('<II', 0, 256) + tail)
            check('dlc-enabled-invalid', data[:lists] + struct.pack('<I', 1) + bytes(16) + struct.pack('<I', 2) +
                  string(b'DLC') + struct.pack('<I', 0) + tail)
            check('mod-version-invalid', data[:lists] + struct.pack('<II', 0, 1) + string(b'id') + struct.pack('<I', 0) + string(b'mod') + tail)
            check('missing-file', None)
            check('outside-private-root', None, path=out.parent / 'not-a-private-save.Civ5Save')
            owner = args.owner_save.read_bytes()
            assert hashlib.sha256(owner).hexdigest() == '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'
            check('owner-copy', owner, 0)
            report['status'] = 'PASS'
        finally:
            if report['status'] == 'RUNNING': report['status'] = 'FAIL'
            (out / 'header-service.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(report['status'], len(report['cases']), out / 'header-service.json')


if __name__ == '__main__':
    main()
