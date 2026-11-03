"""Fail-closed classification of this route's actual artifacts."""
import json
from pathlib import Path
import re
import runpy
import shutil
import struct
import sys
import csv
import hashlib

from tooltip_route import PHASES, HOST, SAVE_SHA, command, identity, load, match, require, sha


def normalized(data, path, out):
    if path.suffix.lower() == '.png':
        return data
    text = data.decode('utf8').replace('\r\n', '\n')
    # Only location and the already qualified resource diagnostic are variable.
    text = text.replace(str(out), '<OUT>').replace(str(out).replace('\\', '\\\\'), '<OUT>')
    runtime = out.parent.parent
    text = text.replace(str(runtime), '<RUNTIME>').replace(str(runtime).replace('\\', '\\\\'), '<RUNTIME>')
    if path.name == 'stderr.txt':
        text = re.sub(r'(?m)^(DISK client/out/c5x-writejson-selftest\.json: C )\d+\.\d+(, D )\d+\.\d+( GB; PASS)$',
                      r'\1<free>\2<free>\3', text)
    if path.suffix == '.json':
        value = json.loads(text)  # malformed/partial artifacts cannot enter review
        if path.name == 'C2-MOD-menu.result.json':
            for row in value['results']:
                if row['id'] == 'C2-MOD-menu.nocreate-failed-open':
                    for call in row['actual']['provider_calls']:
                        if call['api'] == 'Modding.OpenUserData':
                            call['diagnostic'] = re.sub(r'^SQLite open failed: client/out/vectors/store-\d+-2/civ5_uiscale-1\.db rc=14$',
                                                       'SQLite open failed: client/out/vectors/store-<PID>-2/civ5_uiscale-1.db rc=14', call['diagnostic'])
        if path.name == 'sv-vectors.json':
            # Preserve every result, diagnostic and FAIL/NOT RUN identity.
            value.pop('started', None)
            value.pop('completed', None)
            value.pop('executable', None)  # separately checked against this candidate's built EXE
        return value
    return text


def baseline_outputs(manifest, phase):
    baseline = manifest['baselines'][phase]
    out = Path(baseline['runtime_out'])
    result = {}
    for row in baseline['evidence']:
        path = Path(row['path'])
        if path.is_relative_to(out) and path.name not in {'client.exe', 'build.json'}:
            result[path.relative_to(out).as_posix()] = path
        elif path.name in {'stdout.txt', 'stderr.txt'}:
            result['@' + path.name] = path
    require({'@stdout.txt', '@stderr.txt'} <= result.keys(), 'Incomplete accepted baseline')
    return result


def snapshot_native(manifest, phase, evidence):
    """Copy exact phase artifacts before a later phase can overwrite runtime reports."""
    out = Path(manifest['root'])/'client/out'
    snapshot = evidence/'artifacts'
    snapshot.mkdir()
    differences, artifacts = [], []
    expected = baseline_outputs(manifest, phase)
    if phase == 'm1':
        actual = {p.name for p in out.glob('m1-*.json')} | {p.name for p in out.glob('menu*.png')}
        require(actual == {key for key in expected if not key.startswith('@')}, 'Missing/extra M1 artifacts')
    if phase == 'm2':
        actual = {p.name for p in out.glob('m2-*.json')} | {p.name for p in out.glob('m2-frame-*.png')}
        require(actual == {key for key in expected if not key.startswith('@')}, 'Missing/extra M2 artifacts')
    for relative, reference in expected.items():
        actual = evidence/relative[1:] if relative.startswith('@') else out/relative
        require(actual.is_file(), 'Missing required result: ' + str(actual))
        target = snapshot/(relative[1:] if relative.startswith('@') else relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(actual, target)
        artifacts.append(identity(target))
        reference_bytes = reference.read_bytes()
        pin = next(row for row in manifest['baselines'][phase]['evidence'] if Path(row['path']) == reference)
        require(hashlib.sha256(reference_bytes).hexdigest() == pin['sha256'], 'Baseline bytes changed while comparing')
        if normalized(target.read_bytes(), actual, out) != normalized(reference_bytes, reference, Path(manifest['baselines'][phase]['runtime_out'])):
            differences.append(relative)
    return artifacts, differences


def validate_build(manifest):
    source = Path(manifest['source'])
    out = Path(manifest['play'])/'out'
    report = load(out/'build.json')
    sources = sorted((source/'client/src').glob('*.cpp'))
    require(report['completed'] is True and len(report['commands']) == len(sources)+1, 'Incomplete fresh build')
    require(all(row['exit'] == 0 and 'reused_object_sha256' not in row for row in report['commands']), 'Failed/reused build command')
    require(set(report['objects']) == {p.stem for p in sources}, 'Missing build objects')
    require([row['name'] for row in report['commands']] == [p.stem for p in sources]+['link'],
            'Incomplete/reordered compile/link commands')
    expected_inputs = {str(path.relative_to(source/'client')) for path in [*sources, *(source/'client/src').glob('*.h')]}
    expected_inputs.update(('r1_lua.lib','r1_lua.dll'))
    require(set(report['inputs']) == expected_inputs, 'Incomplete/extra source/header/library build input set')
    tc = HOST/'overlay/toolchain'
    sdk = tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
    vc = tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
    source_out = source/'client/out'
    include = ';'.join(map(str, (sdk/'Include',vc/'include',HOST/'overlay/vp-src/ThirdPartyLibs/Lua51/include')))
    flags = ['-m64','/c','/MD','/EHsc','/O2','/Zc:wchar_t','/Zc:sizedDealloc-', '/Zc:threadSafeInit-',
             '/D_SECURE_SCL=0','/D_HAS_ITERATOR_DEBUGGING=0','/D_CRT_SECURE_NO_WARNINGS','/DNOMINMAX',
             '/DWINVER=0x0601','/D_WIN32_WINNT=0x0601','-Wno-deprecated-declarations']
    for path in sources:
        row = report['objects'][path.stem]
        require(sha(path) == row['source_sha256'] and sha(out/(path.stem+'.obj')) == row['sha256'], 'Build/source mismatch')
        command = next(item for item in report['commands'] if item['name'] == path.stem)
        expected = [str(tc/'llvm19/bin/clang-cl.exe'),*flags,str(path),'/Fo'+str(source_out/(path.stem+'.obj'))]
        require(row['argv'] == command['argv'] == expected and row['include'] == include, 'Build argv/include mismatch')
    link = [str(tc/'llvm19/bin/lld-link.exe'),'/MACHINE:x64','/SUBSYSTEM:CONSOLE','/OPT:REF','/OPT:ICF',
            '/INCREMENTAL:NO','/NODEFAULTLIB:libcmt.lib','/NODEFAULTLIB:libcpmt.lib','/MANIFEST:EMBED',
            '/MANIFESTINPUT:'+str(source_out/'client.manifest'),'/OUT:'+str(source_out/'client.exe'),
            '/LIBPATH:'+str(vc/'lib/amd64'),'/LIBPATH:'+str(sdk/'Lib/x64'),
            *[name+'.lib' for name in ('msvcrt','msvcprt','kernel32','user32','gdi32','advapi32','ole32','d3d11','dxgi')],
            *[str(source_out/(path.stem+'.obj')) for path in sources],str(HOST/'overlay/lua/r1_lua.lib')]
    require(report['commands'][-1]['argv'] == link, 'Final link identity changed/incomplete')
    for relative, digest in report['inputs'].items():
        path = out/relative if relative == 'r1_lua.dll' else HOST/'overlay/lua'/relative if relative == 'r1_lua.lib' else source/'client'/relative
        require(sha(path) == digest, 'Build input changed: ' + str(path))
    data = (out/'client.exe').read_bytes()
    require(hashlib.sha256(data).hexdigest() == report['executable_sha256'], 'EXE does not match build report')
    require(data[:2] == b'MZ' and len(data) > 64, 'Not an executable')
    offset = struct.unpack_from('<I', data, 0x3c)[0]
    require(data[offset:offset+4] == b'PE\0\0' and struct.unpack_from('<H', data, offset+4)[0] == 0x8664
            and struct.unpack_from('<H', data, offset+24)[0] == 0x20b, 'Expected AMD64 PE32+')
    return [identity(out/name) for name in ('client.exe', 'build.json', 'r1_lua.dll')]


def classify(manifest, phase, evidence, terminal):
    require(terminal['stop_reason'] is None and terminal['owned_children_gone'] and terminal['samples'] > 0,
            'Execution/resource/ownership failed')
    result = dict(status='ACCEPTED', differences=[], immutable_outputs=[], artifacts=[], inherited=None)
    out = Path(manifest['play'])/'out'
    run = Path(manifest['run'])
    if phase == 'prep':
        require(terminal['exit'] == 0, 'Preparation failed')
        receipt = load(run/'config/prepared.json')
        require(receipt['status'] == 'prepared-inputs-only-no-client-build' and
                receipt['source_inventory_sha256'] == manifest['refs']['source_inventory']['sha256'] and
                Path(receipt['preparation_source']) == Path(manifest['source']) and
                Path(receipt['play_root']) == Path(manifest['play']) and Path(receipt['saves']) == Path(manifest['saves']),
                'Prepared identity mismatch')
        require({Path(row['path']).name for row in receipt['profiles']} == {'c3c-profile.json', 'm2-profile.json', 'sv-profile.json'}, 'Incomplete profiles')
        for row in receipt['profiles']:
            match(row)
            require(Path(row['path']).parent.resolve() == out.resolve(), 'Profile outside private output')
        if 'prep' not in manifest.get('imports', {}):
            require(not any((out/name).exists() for name in ('client.exe', 'build.json', 'r1_lua.dll')), 'Preparation produced unexpected build')
        result['immutable_outputs'] = [identity(run/'config/prepared.json'), *receipt['profiles']]
    elif phase == 'build':
        require(terminal['exit'] == 0, 'Build failed')
        result['immutable_outputs'] = validate_build(manifest)
    elif phase == 'gate-prep':
        require(terminal['exit'] == 0, 'Gate preparation failed')
        doc = load(run/'gate-inventory.json')
        require(Path(doc['gate_root']) == Path(manifest['root']), 'Wrong staged root')
        require([len(doc[key]) for key in ('immutable_gate_inputs', 'private_writable_db_baseline', 'shared_game_mods_inputs', 'source_copy_inputs')]
                == [912, 17, 2104, 927], 'Staging incomplete')
        for key in ('immutable_gate_inputs', 'private_writable_db_baseline', 'shared_game_mods_inputs', 'source_copy_inputs'):
            for row in doc[key]:
                match(row)
        result['immutable_outputs'] = [identity(run/'gate-inventory.json'), *doc['immutable_gate_inputs']]
    else:
        expected_exit = {'play3dcpu': 0, 'selftest': 0, 'vectors': 0, 'm1': 2, 'sv': 1, 'm2': 2}[phase]
        require(terminal['exit'] == expected_exit, 'Unexpected gate exit')
        if phase == 'play3dcpu':
            require((evidence/'stdout.txt').read_text() == 'PASS Play3D CPU self-test\n' and not (evidence/'stderr.txt').read_bytes(), 'CPU semantic failure')
        if phase == 'vectors':
            tools = Path(manifest['root'])/'client/tools'
            sys.path.insert(0, str(tools))
            try:
                account = runpy.run_path(str(tools/'c3e_report.py'))['vector_accounting'](
                    Path(manifest['root'])/'client/spec/contract-vectors', Path(manifest['root'])/'client/out/vectors', 707)
            finally:
                sys.path.pop(0)
            require(account['PASS'] == 707 and account['FAIL'] == 0 and len(account['families']) == 27, 'Incomplete/failed vectors')
        if phase in {'m1', 'm2'}:
            actual_out = Path(manifest['root'])/'client/out'
            baseline_out = Path(manifest['baselines'][phase]['runtime_out'])
            # Review may explain visual/order differences, not waive a missing/failed required context.
            name = phase+'-lua.json'
            require(normalized((actual_out/name).read_bytes(), Path(name), actual_out) ==
                    normalized((baseline_out/name).read_bytes(), Path(name), baseline_out),
                    'Mandatory context completion/failure ledger changed')
            if phase == 'm2':
                core = load(actual_out/'m2-core.json')
                require(all(core.get(key) is True for key in ('attached', 'load_success', 'close_success')),
                        'M2 core attachment/load/close failed')
                actual_focus = load(actual_out/'m2-bridge-check.json')['focus_input']
                expected_focus = load(baseline_out/'m2-bridge-check.json')['focus_input']
                require(actual_focus == expected_focus and len(actual_focus) == 4, 'Mandatory M2 focus regression changed')
                require(load(actual_out/'m2-cl8-teardown.json')['explicit_disconnect'] is True, 'M2 teardown incomplete')
        if phase == 'sv':
            actual_out = Path(manifest['root'])/'client/out'
            value = load(actual_out/'sv-vectors.json')
            match(value['executable'])
            require(Path(value['executable']['path']) == actual_out/'client.exe', 'Wrong SV executable')
            baseline = load(Path(manifest['baselines'][phase]['runtime_out'])/'sv-vectors.json')
            ledger = lambda doc: [(row['id'], row['status']) for row in doc['vectors']]
            require(ledger(value) == ledger(baseline), 'SV required/inherited outcome identities changed')
            require(value['families'] == baseline['families'] and
                    all(value[key] == baseline[key] for key in ('PASS', 'FAIL', 'NOT RUN')), 'SV accounting changed')
            for family, pins in value['inputs'].items():
                for row in pins.values():
                    match(row)
                rows = load(actual_out/'sv-vectors'/(Path(family).stem+'.result.json'))
                require(rows == [row for row in value['vectors'] if row['id'] in {v['id'] for v in load(pins['contract']['path'])['vectors']}],
                        'SV summary disagrees with family outcomes')
        result['artifacts'], result['differences'] = snapshot_native(manifest, phase, evidence)
        if result['differences']:
            result['status'] = 'REVIEW_REQUIRED'
        if phase in {'sv', 'm2'}:
            result['inherited'] = {'baseline': manifest['baselines'][phase], 'exact': not result['differences'],
                                   'note': 'Known FAIL/NOT RUN remain visible in pinned raw artifacts; never converted to PASS.'}
    return result


def import_terminal(manifest, phase, evidence):
    """Import retained terminal bytes, never infer acceptance from process exit alone."""
    bindings = manifest['imports'][phase]
    for row in bindings.values():
        match(row)
    original = load(bindings['receipt.json']['path'])
    require(original['phase'] == phase and Path(original['cwd']) ==
            Path(manifest['root'] if phase == 'play3dcpu' else manifest['source']), 'Retained phase/cwd mismatch')
    require(original['status'] == 'PROCESS_COMPLETE_SEMANTIC_REVIEW_REQUIRED' and original['exit'] == 0
            and original['stop_reason'] is None, 'Retained phase did not complete successfully')
    require(original['primary_frozen_before'] == original['primary_frozen_after'] and
            original['primary_frozen_after']['status'] == 'PASS', 'Retained frozen guard failed')
    before, after = dict(original['input_before']), dict(original['input_after'])
    if phase == 'gate-prep':
        after.pop('staged', None)
    require(before == after and after['source_inventory_sha256'] == manifest['refs']['source_inventory']['sha256'],
            'Retained inputs changed or name another source')
    if phase in ('gate-prep', 'play3dcpu'):
        require(after['build_receipt_sha256'] == manifest['imports']['build']['receipt.json']['sha256'],
                'Retained gate names another build terminal')
    if phase == 'play3dcpu':
        expected, _, _ = command(manifest, phase)
        require(len(original['command']) == len(expected) and Path(original['command'][0]) == Path(expected[0]) and
                original['command'][1:] == expected[1:], 'Retained CPU command mismatch')
    if phase == 'build':
        accepted = load(bindings['review']['path'])
        require(original['built_outputs'] == accepted['outputs'], 'Retained terminal differs from accepted build outputs')
    with Path(bindings['resources.csv']['path']).open(newline='') as handle:
        samples = list(csv.DictReader(handle))
    require(len(samples) == original['sample_count'] and bool(samples), 'Retained resource rows missing')
    for row in samples:
        require(int(row['system_commit_limit_bytes'])-int(row['system_committed_bytes']) >= 6*1024**3 and
                int(row['c_free_bytes']) >= 30*1024**3 and int(row['d_free_bytes']) >= 100*1024**3 and
                int(row['peak_process_bytes_job']) <= 8*1024**3, 'Retained resource violation')
    for name in ('stdout.txt','stderr.txt','resources.csv'):
        shutil.copyfile(bindings[name]['path'], evidence/name)
    run = Path(manifest['run'])
    if phase == 'prep':
        (run/'config').mkdir()
        shutil.copyfile(bindings['prepared']['path'], run/'config/prepared.json')
    elif phase == 'gate-prep':
        shutil.copyfile(bindings['inventory']['path'], run/'gate-inventory.json')
    return dict(exit=0, stop_reason=None, owned_children_gone=True, samples=len(samples),
                elapsed_s=0, retained_elapsed_s=original['elapsed_s'], retained_receipt=bindings['receipt.json'])
