"""Check actual C6k C++ grid/cube provider outputs against the public table."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from c6k_table_check import check, f32
from sv_gate import commit_gate, disk_gate


def main():
    live_mode = sys.argv[1:] == ['--live-lua']
    lua_receipt = sys.argv[2] if len(sys.argv) == 3 and sys.argv[1] == '--lua-dispatch' else None
    assert lua_receipt or len(sys.argv) <= 2, 'optional receipt JSON, or --lua-dispatch receipt JSON'
    repo = Path(__file__).resolve().parents[2]
    out = repo / 'client/out'
    prefix = 'c6y-live' if live_mode else 'c6y-lua' if lua_receipt else 'c6y-provider'
    harness_source = repo / ('client/tools/c6y_live_lua_test.cpp' if live_mode else 'client/tools/c6y_lua_test.cpp' if lua_receipt else 'client/tools/c6y_snapshot_test.cpp')
    attempt = 1
    while (out / ('%s-%02d' % (prefix, attempt))).exists():
        attempt += 1
    run = out / ('%s-%02d' % (prefix, attempt))
    assert out.resolve().drive.upper() == 'E:'
    run.mkdir(exist_ok=True)
    build_bytes = (out / 'build.json').read_bytes()
    (run / 'build.json').write_bytes(build_bytes)
    build = json.loads(build_bytes)
    assert build['completed']
    if live_mode:
        assert hashlib.sha256((repo / 'client/src/m2.cpp').read_bytes()).hexdigest() == build['objects']['m2']['source_sha256']
    for name, digest in build['inputs'].items():
        if name.endswith('.h'):
            assert hashlib.sha256((repo / 'client' / name).read_bytes()).hexdigest() == digest
    objects = []
    excluded = ('main','m2') if live_mode else ('main',)
    names = sorted(n for n in build['objects'] if n not in excluded) if lua_receipt or live_mode else ('common', 'sv_gate', 'sv_geometry', 'c6_world')
    for name in names:
        row = build['objects'][name]
        obj = out / (name + '.obj')
        assert hashlib.sha256(obj.read_bytes()).hexdigest() == row['sha256']
        assert hashlib.sha256((repo / 'client/src' / (name + '.cpp')).read_bytes()).hexdigest() == row['source_sha256']
        objects.append(str(obj))
    env = dict(os.environ, INCLUDE=build['objects']['c6_world']['include'])
    commands = []

    def run_checked(name, command, cwd=repo):
        disk_gate('C6y ' + name)
        gate = commit_gate(6144)
        assert not gate['wait_seconds'], 'C6y compiler memory gate not ready'
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)
        (run / (name + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append(dict(name=name, argv=command, gate=gate, exit=result.returncode))
        (run / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == 0, (name, 'see ' + str(run / (name + '.log')), result.stderr[-1000:])

    compile_command = list(build['objects']['c6_world']['argv'])
    compile_command[-2:] = [str(harness_source), '/Fo' + str(run / 'harness.obj')]
    run_checked('compile', compile_command)
    original_link = next(c['argv'] for c in build['commands'] if c['name'] == 'link')
    link = [a for a in original_link if not a.lower().endswith('.obj') and not a.startswith('/OUT:')]
    link += ['/OUT:' + str(run / 'harness.exe'), *objects, str(run / 'harness.obj')]
    run_checked('link', link)
    if lua_receipt or live_mode:
        from asset_inventory import GAME, MODS
        shutil.copy2(out / 'r1_lua.dll', run / 'r1_lua.dll')
        lua_hash = hashlib.sha256((out / 'r1_lua.dll').read_bytes()).hexdigest()
        assert hashlib.sha256((run / 'r1_lua.dll').read_bytes()).hexdigest() == lua_hash
        if live_mode:
            import sv_gate
            from sv_storage import prepare_run
            sv_gate.C5H = sv_gate.C5I = sv_gate.C7D = True
            sv_gate.STORAGE_ROOT = str(out.resolve().parent)
            root, runtime, profile = prepare_run(run.name, 'm2-profile.json')
            core_out = runtime / 'run'
            core_out.mkdir()
            shutil.copy2(run / 'harness.exe', run / 'client.exe')
            env.update(CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0', CIV5_STATE_DUMP='1')
            disk_gate('core')
            run_checked('live', [str((run / 'client.exe').resolve()), str(runtime / 'm2-profile.json'), str(GAME), str(MODS), profile['core']['save']['path'], str(core_out)], root)
            shutil.copy2(runtime / 'c6y-live-lua.json', run / 'native.json')
        else:
            run_checked('dispatch', [str((run / 'harness.exe').resolve()), str(out / 'm2-profile.json'), str(GAME), str(MODS), lua_receipt, str(run / 'native.json')])
        report = json.loads((run / 'native.json').read_text())
        assert report['status'] == 'PASS'
        report.update(build_manifest_sha256=hashlib.sha256(build_bytes).hexdigest(), lua_sha256=lua_hash,
                      harness_sha256=hashlib.sha256((run / 'harness.exe').read_bytes()).hexdigest(),
                      sources={str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), harness_source)})
        if live_mode:
            core = json.loads((runtime / 'm2-core.json').read_text())
            assert core['save_before'] == core['save_after'] == report['binding']['source_save_sha256']
            assert core['close_success']
            report.update(runtime_root=str(root), production_m2_source_sha256=hashlib.sha256((repo / 'client/src/m2.cpp').read_bytes()).hexdigest(),
                          excluded_objects=list(excluded), core_receipt_sha256=hashlib.sha256((runtime / 'm2-core.json').read_bytes()).hexdigest(),
                          save_before=core['save_before'], save_after=core['save_after'], close_success=core['close_success'])
        else:
            report['receipt_sha256'] = hashlib.sha256(Path(lua_receipt).read_bytes()).hexdigest()
        (run / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
        print('PASS C6y actual Lua dispatch: %d %s cases' % (report['cases'], 'live explicit stimulus' if live_mode else 'no-core'))
        return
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
