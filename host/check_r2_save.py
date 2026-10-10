"""Check an actual runtime save and the native decoder/publisher, without loading VP.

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
    assert (version == 1 and count in (13, 14)) or (version == 2 and count == 15)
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
    engine_end = len(raw)
    history = dict(status='absent', combat=0, city_damage=0)
    if version == 2:
        assert fields['native_state'] == 'vp-r10-v2'
    if count >= 14:
        assert fields['diagnostic_history'] == ('host-events-v2' if version == 2 else 'host-events-v1')
        history_size, = struct.unpack_from('<I', raw, len(raw)-4)
        engine_end = len(raw)-4-history_size
        framing = 16 if version == 2 else 8
        assert pre_size < engine_end and framing <= history_size <= (16 << 20)+framing
        at = engine_end
        history['status'] = 'present'
        for kind in ('combat', 'city_damage'):
            count, = struct.unpack_from('<I', raw, at); at += 4
            assert count <= 100000
            history[kind] = count
            for _ in range(count):
                size, = struct.unpack_from('<I', raw, at); at += 4
                assert 0 < size <= 4096 and at+size <= len(raw)-4
                json.loads(raw[at:at+size]); at += size
        if version == 2:
            player, unit = struct.unpack_from('<ii', raw, at); at += 8
            assert (player == -1 and unit == -1) or (0 <= player < 64 and unit >= 0)
            history['selection'] = dict(player=player, unit=unit)
        assert at == len(raw)-4
    return dict(version=version, fields=fields, numbers=numbers, payload=payload, raw=raw, payload_offset=offset,
                engine_end=engine_end, history=history)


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
    identity = {k: v for k, v in fields.items() if k not in ('commands_path', 'commands_sha256', 'parent_save_sha256', 'checkpoint', 'diagnostic_history', 'native_state')}
    source = check_r2_import.SOURCE.split('int main(int argc, char** argv)')[0]
    # These two functions are unused by this decoder-only probe.
    source = source.replace('// R2_PATH_SERIALIZERS', '')
    source += 'RuntimeSaveHistory captureRuntimeSaveHistory() { abort(); }\n'
    source += 'void restoreRuntimeSaveHistory(const RuntimeSaveHistory&) { abort(); }\n'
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
    if (!strcmp(argv[1], "validate-publish")) {
        validateRuntimeSavePublication(bytes);
        writeNewRuntimeSave((std::string(argv[2])+".published").c_str(), bytes);
    }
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
    def encoded(fields, numbers, payload, version=None):
        return encode(fields, numbers, payload, saved['version'] if version is None else version)
    cases = {'valid': (data, 0, 'SAVE_OK'), 'truncated': (data[:90], 2, 'invalid runtime save header'),
             'checksum': (data[:-1] + (b'0' if data[-1:] != b'0' else b'1'), 2, 'SHA256 mismatch'),
             'version': (encoded(list(fields.items()), numbers, payload, 3 if saved['version'] == 2 else 2), 2, 'format version')}
    for key in identity:
        changed = dict(fields)
        changed[key] = '1' * 64 if key.endswith('_sha256') else fields[key] + '-different'
        if key != 'fixture_sha256':
            cases[key] = (encoded(list(changed.items()), numbers, payload), 2, 'incompatible runtime save ' + key)
    bad = dict(fields, fixture_sha256='x' * 64)
    cases['bad_hash'] = (encoded(list(bad.items()), numbers, payload), 2, 'identity hash')
    pairs = list(fields.items())
    cases['duplicate'] = (encoded([pairs[1]] + pairs[1:], numbers, payload), 2, 'duplicate')
    cases['unknown'] = (encoded([('unknown', pairs[0][1])] + pairs[1:], numbers, payload), 2, 'missing runtime save field')
    cases['field_count'] = (encoded(pairs[:12], numbers, payload), 2, 'format version layout' if saved['version'] == 2 else 'field count')
    if 'diagnostic_history' in fields:
        cases['history_version'] = (encoded(list(dict(fields, diagnostic_history='unknown').items()), numbers, payload), 2, 'diagnostic history')
        def history_case(name, changed_raw, expected):
            changed_payload = zlib.compress(changed_raw)
            changed_numbers = numbers.copy(); changed_numbers[3:] = [len(changed_raw), len(changed_payload)]
            cases[name] = (encoded(pairs, changed_numbers, changed_payload), 2, expected)
        changed_raw = bytearray(saved['raw']); struct.pack_into('<I', changed_raw, len(changed_raw)-4, 0)
        history_case('history_length', changed_raw, 'history lengths')
        changed_raw = bytearray(saved['raw']); struct.pack_into('<I', changed_raw, saved['engine_end'], 100001)
        history_case('history_count', changed_raw, 'history count')
        if saved['history']['combat']:
            changed_raw = bytearray(saved['raw']); changed_raw[saved['engine_end']+8+7] = ord('2')
            history_case('history_sequence', changed_raw, 'sequence/turn')
            changed_raw = bytearray(saved['raw']); changed_raw[saved['engine_end']+8] = ord('[')
            history_case('history_json', changed_raw, 'history JSON')
        legacy_raw = saved['raw'][:saved['engine_end']]; legacy_payload = zlib.compress(legacy_raw)
        legacy_numbers = numbers.copy(); legacy_numbers[3:] = [len(legacy_raw), len(legacy_payload)]
        if saved['version'] == 1:
            cases['history_absent_declared'] = (encoded([(k,v) for k,v in pairs if k != 'diagnostic_history'], legacy_numbers, legacy_payload), 0, 'SAVE_OK')
        else:
            cases['history_absent_declared'] = (encoded([(k,v) for k,v in pairs if k != 'diagnostic_history'], legacy_numbers, legacy_payload), 2, 'format version layout')
            cases['native_state'] = (encoded(list(dict(fields, native_state='unknown').items()), numbers, payload), 2, 'native state')
            changed_raw = bytearray(saved['raw']); struct.pack_into('<ii', changed_raw, len(changed_raw)-12, 64, 1)
            history_case('selection_player', changed_raw, 'UI selection')
            changed_raw = bytearray(saved['raw']); struct.pack_into('<ii', changed_raw, len(changed_raw)-12, -1, 1)
            history_case('selection_pair', changed_raw, 'UI selection')
    for index, value in [(0, 0xffffffff), (1, 64), (2, numbers[3]), (3, 256 * 1024 * 1024 + 1), (4, numbers[4] - 1)]:
        changed = numbers.copy(); changed[index] = value
        cases[f'length_or_checkpoint_{index}'] = (encoded(pairs, changed, payload), 2, 'lengths or checkpoint')
    changed = numbers.copy(); changed[4] += 1
    cases['zlib_trailing'] = (encoded(pairs, changed, payload + b'X'), 2, 'corrupt zlib')
    cases['zlib_corrupt'] = (encoded(pairs, numbers, b'X' + payload[1:]), 2, 'corrupt zlib')
    bad = bytearray(data[:-64]); struct.pack_into('<I', bad, 16, 0xffffffff)
    cases['string_length'] = (bytes(bad) + sha(bad).encode(), 2, 'invalid or duplicate')
    rows = []
    for name, (content, expected, message) in cases.items():
        path = out / (name + '.c5rt'); path.write_bytes(content)
        result = call(name, [out / 'probe.exe', 'decode', path], required=False)
        output = (result.stdout + result.stderr).decode()
        assert result.returncode == expected and message in output, (name, result.returncode, output)
        if not expected:
            accepted = inspect_save(content)
            assert result.stdout.decode().strip() == 'SAVE_OK ' + ' '.join(map(str, accepted['numbers'][:4])) + ' ' + sha(accepted['raw'])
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
    call('validate-publish', [out / 'probe.exe', 'validate-publish', out / 'valid.c5rt'])
    assert (out / 'valid.c5rt.published').read_bytes() == data
    assert call('invalid-publish', [out / 'probe.exe', 'validate-publish', out / 'checksum.c5rt'], required=False).returncode == 2
    assert not (out / 'checksum.c5rt.published').exists() and not (out / 'checksum.c5rt.published.tmp').exists()
    report = dict(status='PASS', artifact=str(args.save.resolve()), sha256=sha(data), header=fields, checkpoint=numbers[:2],
                  raw_sha256=sha(saved['raw']), history=saved['history'], decoder_cases=rows, publication=['new file', 'overwrite refused', 'reserved temp retained', 'missing parent refused', 'validated artifact', 'invalid artifact not published'],
                  commands=commands, engine_loaded=False)
    (out / 'checks.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'PASS: {len(rows)} native decoder cases, 6 publication checks; {out / "checks.json"}')


if __name__ == '__main__':
    main()
