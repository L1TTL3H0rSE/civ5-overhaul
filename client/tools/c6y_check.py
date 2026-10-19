"""Check actual C6k C++ grid/cube provider outputs against the public table."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

from c6k_table_check import check, f32
from sv_gate import commit_gate, disk_gate


def main():
    repo = Path(__file__).resolve().parents[2]
    out = repo / 'client/out'
    attempt = 1
    while (out / ('c6y-provider-%02d' % attempt)).exists():
        attempt += 1
    run = out / ('c6y-provider-%02d' % attempt)
    assert out.resolve().drive.upper() == 'E:'
    run.mkdir(exist_ok=True)
    build_bytes = (out / 'build.json').read_bytes()
    (run / 'build.json').write_bytes(build_bytes)
    build = json.loads(build_bytes)
    assert build['completed']
    for name, digest in build['inputs'].items():
        if name.endswith('.h'):
            assert hashlib.sha256((repo / 'client' / name).read_bytes()).hexdigest() == digest
    objects = []
    for name in ('common', 'sv_gate', 'sv_geometry', 'c6_world'):
        row = build['objects'][name]
        obj = out / (name + '.obj')
        assert hashlib.sha256(obj.read_bytes()).hexdigest() == row['sha256']
        assert hashlib.sha256((repo / 'client/src' / (name + '.cpp')).read_bytes()).hexdigest() == row['source_sha256']
        objects.append(str(obj))
    env = dict(os.environ, INCLUDE=build['objects']['c6_world']['include'])
    commands = []

    def run_checked(name, command):
        disk_gate('C6y ' + name)
        gate = commit_gate(6144)
        assert not gate['wait_seconds'], 'C6y compiler memory gate not ready'
        result = subprocess.run(command, cwd=repo, env=env, capture_output=True, text=True)
        (run / (name + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append(dict(name=name, argv=command, gate=gate, exit=result.returncode))
        (run / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == 0, (name, result.stdout, result.stderr)

    compile_command = list(build['objects']['c6_world']['argv'])
    compile_command[-2:] = [str(repo / 'client/tools/c6y_snapshot_test.cpp'), '/Fo' + str(run / 'harness.obj')]
    run_checked('compile', compile_command)
    original_link = next(c['argv'] for c in build['commands'] if c['name'] == 'link')
    link = [a for a in original_link if not a.lower().endswith('.obj') and not a.startswith('/OUT:')]
    link += ['/OUT:' + str(run / 'harness.exe'), *objects, str(run / 'harness.obj')]
    run_checked('link', link)
    assert len(sys.argv) <= 2, 'optional live receipt JSON only'
    run_checked('provider', [str(run / 'harness.exe'), str(repo / 'client/spec/c6k-height-table.json'), str(run), *sys.argv[1:]])
    table = json.loads((repo / 'client/spec/c6k-height-table.json').read_text())
    check(table)
    import base64
    raw = struct.unpack('<19588H', base64.b64decode(table['raw16_le_base64'], validate=True))
    x = struct.unpack('<19588f', base64.b64decode(table['world_x_f32_le_base64'], validate=True))
    y = struct.unpack('<19588f', base64.b64decode(table['world_y_f32_le_base64'], validate=True))
    expected = b''.join(struct.pack('<4f', x[i], y[i], f32(f32(raw[i] * f32(1 / 255)) * f32(.2)), 1) for i in range(19588))
    for name in ('grid', 'cube'):
        actual = (run / (name + '.f32')).read_bytes()
        assert actual == expected, name + ' exact XYZ/W bytes differ'
    named = []
    for row in table['named_plots']:
        at = (row['y'] * 166 + row['x']) * 16
        bits = ['0x%08x' % n for n in struct.unpack('<4I', expected[at:at + 16])]
        assert bits[:3] == [row[k + '_bits'] for k in ('world_x', 'world_y', 'z')]
        named.append(dict(x=row['x'], y=row['y'], bits=bits))
    report = json.loads((run / 'native.json').read_text())
    report.update(named_plots=named, independent_byte_comparison='PASS',
                  build_manifest_sha256=hashlib.sha256(build_bytes).hexdigest(),
                  check_sources={str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest() for p in
                                 (repo / 'client/tools/c6y_check.py', repo / 'client/tools/c6y_snapshot_test.cpp', repo / 'client/tools/c6k_table_check.py')},
                  table_sha256=hashlib.sha256((repo / 'client/spec/c6k-height-table.json').read_bytes()).hexdigest(),
                  harness_sha256=hashlib.sha256((run / 'harness.exe').read_bytes()).hexdigest())
    (run / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print('PASS C6y: 19588 exact grid + 19588 exact cube tuples; seven named bit patterns; %d refusals' % report['rejections'])


if __name__ == '__main__':
    main()
