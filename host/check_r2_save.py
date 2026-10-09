"""Check an actual save-v1 artifact and the native decoder/publisher, without loading VP.

python host/check_r2_save.py --build-dir host/out/x64-save-v1 --save <checkpoint.c5rt> --out <new-directory>
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import zlib

import build
import check_r2_import
import r1_stubs


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect_save(data):
    assert data[:8] == b'C5RTSAVE' and sha(data[:-64]).encode() == data[-64:]
    offset = 8

    def u32():
        nonlocal offset
        value, = struct.unpack_from('<I', data, offset)
        offset += 4
        return value

    def string():
        nonlocal offset
        size = u32()
        assert 0 < size <= 4096 and offset + size <= len(data)
        value = data[offset:offset + size].decode('mbcs' if os.name == 'nt' else 'utf-8')
        offset += size
        return value

    version, count = u32(), u32()
    assert version == 1 and count == 13
    pairs = [(string(), string()) for _ in range(count)]
    fields = dict(pairs)
    assert len(fields) == count
    numbers = [u32() for _ in range(5)]
    turn, player, pre_size, raw_size, compressed_size = numbers
    payload = data[offset:-64]
    inflater = zlib.decompressobj()
    raw = inflater.decompress(payload) + inflater.flush()
    assert inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail
    assert len(payload) == compressed_size and len(raw) == raw_size and 0 < pre_size < raw_size
    assert player < 64 and turn < 2**31
    return dict(version=version, fields=fields, numbers=numbers, payload=payload, raw=raw, payload_offset=offset)


def encode(fields, numbers, payload, version=1):
    data = b'C5RTSAVE' + struct.pack('<II', version, len(fields))
    for pair in fields:
        for value in pair:
            value = value.encode('mbcs' if os.name == 'nt' else 'utf-8')
            data += struct.pack('<I', len(value)) + value
    data += struct.pack('<IIIII', *numbers) + payload
    return data + sha(data).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-dir', type=Path, required=True)
    parser.add_argument('--save', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    data = args.save.read_bytes()
    saved = inspect_save(data)
    fields, numbers, payload = saved['fields'], saved['numbers'], saved['payload']
    assert fields['commands_sha256'] == sha(Path(fields['commands_path']).read_bytes())
    for key, file in [('host_sha256', 'civ5host64.exe'), ('dll_sha256', 'CvGameCore_Expansion2.dll')]:
        assert fields[key] == sha((args.build_dir / file).read_bytes()), key
    identity = {k: v for k, v in fields.items() if k not in ('commands_path', 'commands_sha256', 'parent_save_sha256', 'checkpoint')}
    source = check_r2_import.SOURCE.split('int main(int argc, char** argv)')[0]
    # These two functions are unused by this decoder-only probe.
    source = source.replace('// R2_PATH_SERIALIZERS', '')
    source += 'int main(int argc, char** argv) {\ntry {\n'
    for key, value in identity.items():
        source += f'runtimeSaveIdentity[{json.dumps(key)}] = {json.dumps(value)};\n'
    source += r'''
    if (argc != 3) return 3;
    if (!strcmp(argv[1], "publish")) {
        const unsigned char literal[] = {1,2,3,4};
        std::vector<unsigned char> bytes(literal, literal+4);
        writeNewRuntimeSave(argv[2], bytes); return 0;
    }
    FILE* f = fopen(argv[2], "rb"); if (!f) return 3;
    fseek(f,0,SEEK_END); long n=ftell(f); rewind(f);
    if (n<0 || n>64*1024*1024) { fclose(f); return 3; }
    std::vector<unsigned char> bytes(n);
    size_t got=n ? fread(&bytes[0],1,n,f) : 0; fclose(f); if (got!=(size_t)n) return 3;
    RuntimeSaveHeader h=decodeRuntimeSave(bytes);
    printf("SAVE_OK %u %u %u %u %s\n",h.turn,h.player,h.preSize,(unsigned)h.raw.size(),saveBytesHash(&h.raw[0],h.raw.size()).c_str());
    return 0;
} catch (const std::exception& e) { fprintf(stderr,"%s\n",e.what()); return 2; }
}
'''
    (out / 'probe.cpp').write_text(source)
    metadata = json.loads((args.build_dir / 'build.json').read_text())
    recipe = next(c.get('argv', c.get('command')) for c in metadata['commands'] if c['name'] == 'save')
    command = [str(out / 'probe.cpp') if x.endswith('host\\save.cpp') else
               '/Fo' + str(out / 'probe.obj') if x.startswith('/Fo') else x for x in recipe]
    tc, vc, sdk = Path(build.TC), Path(build.VC), Path(build.SDK)
    env = dict(os.environ, INCLUDE=str(sdk / 'Include') + ';' + str(vc / 'include'), CIV5_R1_JOURNAL=str(out / 'calls.jsonl'))
    commands = []

    def call(name, command, required=True):
        command = list(map(str, command))
        result = subprocess.run(command, env=env, capture_output=True, timeout=120)
        (out / (name + '.log')).write_bytes(result.stdout + result.stderr)
        commands.append(dict(name=name, argv=command, exit=result.returncode))
        if required:
            assert result.returncode == 0, (name, (result.stdout + result.stderr).decode(errors='replace')[-4000:])
        return result

    call('compile', command)
    link = [tc / 'llvm19/bin/lld-link.exe', '/MACHINE:x64', '/SUBSYSTEM:CONSOLE', '/OPT:REF', '/ERRORLIMIT:0', '/demangle:no',
            '/OUT:' + str(out / 'probe.exe'), '/MANIFEST:EMBED',
            '/MANIFESTINPUT:' + str(Path(build.HERE) / 'out/x64/host-amd64.manifest'),
            '/LIBPATH:' + str(vc / 'lib/amd64'), '/LIBPATH:' + str(sdk / 'Lib/x64'),
            'msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', 'advapi32.lib', out / 'probe.obj', Path(build.HERE) / 'out/x64/r1_journal.obj']
    result = call('link', link, required=False)
    if result.returncode:
        # Unused engine functions remain abort-only and are never called by this probe.
        r1_stubs.generate(r1_stubs.unresolved((result.stdout + result.stderr).decode()), out / 'abort.s')
        call('abort', [tc / 'llvm19/bin/clang.exe', '-target', 'x86_64-pc-windows-msvc', '-c', out / 'abort.s', '-o', out / 'abort.obj'])
        call('link-final', link + [out / 'abort.obj'])
    shutil.copyfile(args.build_dir / 'zlib1.dll', out / 'zlib1.dll')
    cases = {'valid': (data, 0, 'SAVE_OK'), 'truncated': (data[:90], 2, 'invalid runtime save header'),
             'checksum': (data[:-1] + (b'0' if data[-1:] != b'0' else b'1'), 2, 'SHA256 mismatch'),
             'version': (encode(list(fields.items()), numbers, payload, 2), 2, 'format version')}
    for key in identity:
        changed = dict(fields)
        changed[key] = '1' * 64 if key.endswith('_sha256') else fields[key] + '-different'
        if key != 'fixture_sha256':
            cases[key] = (encode(list(changed.items()), numbers, payload), 2, 'incompatible runtime save ' + key)
    bad = dict(fields, fixture_sha256='x' * 64)
    cases['bad_hash'] = (encode(list(bad.items()), numbers, payload), 2, 'identity hash')
    pairs = list(fields.items())
    cases['duplicate'] = (encode([pairs[1]] + pairs[1:], numbers, payload), 2, 'duplicate')
    cases['unknown'] = (encode([('unknown', pairs[0][1])] + pairs[1:], numbers, payload), 2, 'missing runtime save field')
    cases['field_count'] = (encode(pairs[:-1], numbers, payload), 2, 'field count')
    for index, value in [(0, 0xffffffff), (1, 64), (2, numbers[3]), (3, 256 * 1024 * 1024 + 1), (4, numbers[4] - 1)]:
        changed = numbers.copy(); changed[index] = value
        cases[f'length_or_checkpoint_{index}'] = (encode(pairs, changed, payload), 2, 'lengths or checkpoint')
    changed = numbers.copy(); changed[4] += 1
    cases['zlib_trailing'] = (encode(pairs, changed, payload + b'X'), 2, 'corrupt zlib')
    cases['zlib_corrupt'] = (encode(pairs, numbers, b'X' + payload[1:]), 2, 'corrupt zlib')
    bad = bytearray(data[:-64]); struct.pack_into('<I', bad, 16, 0xffffffff)
    cases['string_length'] = (bytes(bad) + sha(bad).encode(), 2, 'invalid or duplicate')
    rows = []
    for name, (content, expected, message) in cases.items():
        path = out / (name + '.c5rt'); path.write_bytes(content)
        result = call(name, [out / 'probe.exe', 'decode', path], required=False)
        output = (result.stdout + result.stderr).decode()
        assert result.returncode == expected and message in output, (name, result.returncode, output)
        if not expected:
            assert result.stdout.decode().strip() == 'SAVE_OK ' + ' '.join(map(str, numbers[:4])) + ' ' + sha(saved['raw'])
        rows.append(dict(case=name, exit=result.returncode, output=output.strip()))
    path = out / 'published.c5rt'
    assert call('publish', [out / 'probe.exe', 'publish', path]).returncode == 0
    before = path.read_bytes()
    assert call('overwrite', [out / 'probe.exe', 'publish', path], required=False).returncode == 2
    assert path.read_bytes() == before and not path.with_suffix('.c5rt.tmp').exists()
    reserved = out / 'reserved.c5rt'; temporary = Path(str(reserved) + '.tmp'); temporary.write_bytes(b'keep')
    assert call('reserved-temp', [out / 'probe.exe', 'publish', reserved], required=False).returncode == 2
    assert temporary.read_bytes() == b'keep' and not reserved.exists()
    assert call('missing-parent', [out / 'probe.exe', 'publish', out / 'missing/save.c5rt'], required=False).returncode == 2
    report = dict(status='PASS', artifact=str(args.save.resolve()), sha256=sha(data), header=fields, checkpoint=numbers[:2],
                  raw_sha256=sha(saved['raw']), decoder_cases=rows, publication=['new file', 'overwrite refused', 'reserved temp retained', 'missing parent refused'],
                  commands=commands, engine_loaded=False)
    (out / 'checks.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'PASS: {len(rows)} native decoder cases, 4 publication checks; {out / "checks.json"}')


if __name__ == '__main__':
    main()
