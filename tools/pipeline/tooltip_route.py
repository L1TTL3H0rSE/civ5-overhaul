"""The fixed tooltip P/B/GP/CPU/selftest/vectors/M1/SV/M2 route, not a task engine."""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import stat
import subprocess
import sys

HOST = Path('D:/civ5-remote-20261101')
PHASES = ('prep', 'build', 'gate-prep', 'play3dcpu', 'selftest', 'vectors', 'm1', 'sv', 'm2')
DEADLINES = dict(zip(PHASES, (600, 600, 600, 60, 60, 600, 600, 600, 600)))
HERE = Path(__file__).resolve().parent
SOURCE_BASE = 'c0c9f9a692ccafeb131ddb7c9526e0c7cfc74538'
SAVE_SHA = '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'
PUBLISHED_BUNDLE_SHA = 'd40c77abdb33af30f657ff48b43bc764c1fb93a6fe972e5bed934f8b2b435116'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def load(path):
    return json.loads(Path(path).read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def write_new(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write('\n')


def identity(path):
    path = Path(path).absolute()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha(path))


def match(row):
    path = Path(row['path'])
    require(path.is_file() and path.stat().st_size == row['bytes'] and sha(path) == row['sha256'],
            'Changed/missing immutable input: ' + str(path))


def source_files(root):
    root = Path(root)
    rows = []
    for current, dirs, files in os.walk(root):
        current = Path(current)
        dirs[:] = [name for name in dirs if (current / name).relative_to(root).as_posix() not in ('.git', 'client/out')]
        for name in dirs + files:
            path = current / name
            if path.relative_to(root).as_posix() == '.git':
                continue
            require(not path.is_symlink() and not getattr(path.lstat(), 'st_file_attributes', 0) & 0x400,
                    'Redirected source: ' + str(path))
        rows.extend(identity(current / name) for name in files if name != '.git')
    return sorted(rows, key=lambda row: row['path'])


def verify_source_review(source_doc, inventory_path, review_path, historical_plan):
    review = load(review_path)
    require(str(review.get('status', '')).startswith('PASS') and not review.get('findings'),
            'Independent source review has unresolved findings')
    if review.get('source_inventory_sha256') == sha(inventory_path):
        return
    # The retained pilot has an existing one-file static review, predating its copied inventory.
    # Bind that reviewed byte change to the exact prior frozen inventory, not mutable P admission.
    candidate = review.get('candidate', {})
    require(review['status'] == 'PASS_STATIC_FIX_REVIEW_SELFTEST_REMAINS_FAILED' and
            Path(candidate.get('path', '')).as_posix().endswith('client/src/tooltip.cpp'),
            'Source review must bind the exact inventory')
    prior_path = historical_plan['protected_tooltip_inventory_path']
    require(sha(prior_path) == historical_plan['protected_tooltip_inventory_sha256'], 'Prior frozen tooltip input changed')
    prior = load(prior_path)
    old = {Path(row['path']).relative_to(prior['source_root']).as_posix():row['sha256'] for row in prior['source_files']}
    new = {Path(row['path']).relative_to(source_doc['source_root']).as_posix():row['sha256'] for row in source_doc['source_files']}
    require(old.keys() == new.keys() and [key for key in old if old[key] != new[key]] == ['client/src/tooltip.cpp'] and
            new['client/src/tooltip.cpp'] == candidate['sha256'] and
            old['client/src/tooltip.cpp'] == candidate['retained_failed_source_sha256'],
            'Candidate differs outside the independently reviewed tooltip fixture correction')


def bundle_inputs(bundle_dir, tag='cl30-r1', expected_sha=None):
    require(re.fullmatch(r'cl\d+(?:-[a-z0-9]+)*', tag), 'Invalid bundle tag')
    require(tag != 'cl12', 'Legacy CL12 preparation is outside this qualified route')
    if tag == 'cl30-r1':
        require(expected_sha in (None, PUBLISHED_BUNDLE_SHA), 'Published cl30-r1 manifest identity cannot change')
        expected_sha = PUBLISHED_BUNDLE_SHA
    else:
        require(isinstance(expected_sha, str) and re.fullmatch('[0-9a-f]{64}', expected_sha),
                'New bundle requires an independently approved exact manifest SHA256')
        require(Path(bundle_dir).name == tag, 'Bundle directory name must match its actual tag')
    pin = identity(Path(bundle_dir)/'SHA256SUMS')
    require(pin['sha256'] == expected_sha, 'Bundle manifest differs from independently expected SHA256')
    return dict(bundle_tag=tag, bundle=pin)


def generate(source_inventory, source_review, run, name, retained=False, bundle_dir='D:/civ5-bundles/cl30-r1', powershell=None,
             bundle_tag='cl30-r1', bundle_manifest_sha256=None):
    """Read actual qualified inputs once; never repair pins during execution."""
    require(name.startswith('tooltip-') and name.replace('-', '').isalnum(), 'Expected tooltip candidate name')
    run = Path(run).absolute()
    source_doc = load(source_inventory)
    source = Path(source_doc['source_root'])
    source_commit = source_doc['commit']
    require(len(source_commit) == 40 and all(c in '0123456789abcdef' for c in source_commit),
            'Expected exact source commit')
    source_count = source_doc.get('source_file_count', 2638)
    actual = source_files(source)
    require(actual == sorted(source_doc['source_files'], key=lambda row: row['path']) and len(actual) == source_count,
            'Reviewed source inventory differs from actual source')
    require(not run.exists(), 'Run directory must be fresh')
    require(not retained or (bundle_tag == 'cl30-r1' and bundle_manifest_sha256 is None),
            'New bundle approval is supported only by fresh qualification')
    preparation_inputs = {} if retained else bundle_inputs(bundle_dir, bundle_tag, bundle_manifest_sha256)
    play = HOST / 'play-cycle-20261101' / name / bundle_tag
    saves = HOST / 'play-cycle-20261101' / (name + '-saves')
    p = HOST / 'astra-focus-fixture-preparation-20261102'
    gp = HOST / 'astra-focus-fixture-gate-preparation-20261102'
    gates = HOST / 'astra-focus-fixture-gates-20261102'
    reference_plan = load(p / 'prep-plan.json')
    imports = {}
    if retained:
        build_plan = load(HOST/'astra-focus-fixture-build-20261102/build-plan.json')
        cpu_plan = load(gates/'play3dcpu-plan.json')
        play = Path(build_plan['environment']['CIV5_PLAY_ROOT'])
        saves = Path(build_plan['environment']['CIV5_PRIVATE_SAVES'])
        require(play == HOST/'play-cycle-20261101'/name/'cl30-r1' and
                (source/'client/out').is_junction() and (source/'client/out').resolve() == play/'out',
                'Retained source/output identity mismatch')
        require(cpu_plan['source_inventory_sha256'] == sha(source_inventory), 'Retained CPU belongs to another source')
        accepted_build = Path(cpu_plan['build_review_path'])
        require(sha(accepted_build) == cpu_plan['build_review_sha256'], 'Retained build review changed')
        accepted = load(accepted_build)
        require(accepted['status'] == 'BUILD_PASS_NATIVE_GATES_PENDING' and
                sha(accepted['independent_review_path']) == accepted['independent_review_sha256'] and
                sha(cpu_plan['build_receipt']) == accepted['terminal_sha256'], 'Retained build acceptance incomplete')
        require(accepted['source_inventory_sha256'] == sha(source_inventory), 'Accepted build names another source inventory')
        require(set(accepted['outputs']) == {'client.exe','build.json','r1_lua.dll'}, 'Accepted build output set incomplete')
        for output_name, row in accepted['outputs'].items():
            require(Path(row['path']) == play/'out'/output_name, 'Accepted output path differs from retained candidate')
            match(row)
        historical_name = name.removesuffix('-01')
        for phase, directory in [('prep', HOST/(historical_name+'-prep-evidence-01')),
                                 ('build', Path(cpu_plan['build_receipt']).parent),
                                 ('gate-prep', HOST/(historical_name+'-gate-prep-evidence-01')),
                                 ('play3dcpu', Path(cpu_plan['evidence']))]:
            imports[phase] = {file: identity(directory/file) for file in ('receipt.json','resources.csv','stdout.txt','stderr.txt')}
        imports['prep']['prepared'] = identity(p/('prepared-'+historical_name+'-receipt.json'))
        imports['gate-prep']['inventory'] = identity(cpu_plan['inventory_path'])
        imports['gate-prep']['prepared'] = identity(cpu_plan['prepared_gate_receipt_path'])
        imports['build']['review'] = identity(accepted_build)
        imports['build']['independent_review'] = identity(accepted['independent_review_path'])
        imports['build'].update(accepted['outputs'])
        require(imports['gate-prep']['inventory']['sha256'] == cpu_plan['inventory_sha256'], 'Retained inventory changed')
        require(imports['gate-prep']['prepared']['sha256'] == cpu_plan['prepared_gate_receipt_sha256'], 'Retained preparation changed')
    else:
        require(not play.parent.exists() and not saves.exists() and not (source / 'client/out').exists(),
                'Fresh source output/data/save paths required; use --retained for explicit import')
    if not retained:
        shell = powershell or shutil.which('pwsh')
        require(shell, 'PowerShell 7 is required for fresh preparation')
        preparation_inputs['powershell'] = identity(shell)
    verify_source_review(source_doc, source_inventory, source_review, reference_plan)
    storage_reference = load(reference_plan['storage_admission_path'])
    require(sha(reference_plan['storage_admission_path']) == reference_plan['storage_admission_sha256'] and
            storage_reference['budget_gib'] == 100, 'Storage scope provenance changed')
    run.mkdir()
    snapshots = run / 'inputs'
    snapshots.mkdir()
    refs = {}
    for key, path in {
        'historical_helper': p / 'prep-supervisor-candidate.py', 'historical_plan': p / 'prep-plan.json',
        'base_helper': HOST / 'playable-3d-da0f7ab-build-01/build-supervisor-candidate.py',
        'gp_worker': gp / 'prepare-gate.DISABLED.py', 'copy_inputs': p / 'c5z-preparation-inputs-cl11.json',
        'source_inventory': Path(source_inventory), 'source_review': Path(source_review),
    }.items():
        target = snapshots / (key + path.suffix)
        shutil.copyfile(path, target)
        refs[key] = identity(target)
    # Take the existing mandatory comparison set, including inherited FAIL/NOT RUN identities.
    baselines = {}
    baseline_pins = {}
    for phase in PHASES[3:]:
        plan = load(gates / (phase + '-plan.json'))
        baseline = plan['comparison_baseline']
        require('display-init' in baseline['runtime_out'], 'Only the accepted full-six display-init baseline is supported')
        baselines[phase] = baseline
        if phase in ('vectors', 'sv'):
            output = Path(baseline['runtime_out'])
            raw = output/('vectors' if phase == 'vectors' else 'sv-vectors')
            known = {row['path'] for row in baseline['evidence']}
            for file in sorted(raw.iterdir()):
                if file.is_file() and file.name.endswith(('.json', '.log')) and str(file) not in known:
                    baseline['evidence'].append(identity(file))
        for key, value in plan.items():
            if 'baseline' in key and isinstance(value, dict):
                for row in value.get('evidence', []):
                    require(sha(row['path']) == row['sha256'], 'Baseline pin changed')
                    baseline_pins[row['path']] = identity(row['path'])
    module_pins = [identity(HERE / name) for name in ('tooltip_delivery.py', 'tooltip_route.py',
                                                   'tooltip_results.py', 'tooltip_job.py', 'tooltip_prepare.ps1')]
    manifest = dict(version=1, route='tooltip-first-six', source=str(source), run=str(run), name=name,
                    play=str(play), saves=str(saves), root=str(play / 'runs/core/runs' / ('gates-' + name)),
                    storage_roots=sorted(set(storage_reference['scope_roots'] + [str(source), str(run), str(play.parent), str(saves)])),
                    imports=imports, source_files=actual, source_commit=source_commit, source_branch=source_doc['branch'],
                    git_status=source_doc['approved_git_status'], source_review=identity(source_review),
                    refs=refs, baselines=baselines, baseline_pins=list(baseline_pins.values()), modules=module_pins,
                    python=identity(sys.executable), limits=dict(process_bytes=8*1024**3, headroom_bytes=6*1024**3,
                    c_free_bytes=30*1024**3, d_free_bytes=100*1024**3, retained_bytes=100*1024**3,
                    reserve_bytes=5*1024**3), phases=list(PHASES))
    manifest.update(preparation_inputs)
    manifest['candidate_id'] = digest(manifest)
    write_new(run / 'manifest.json', manifest)
    return run / 'manifest.json'


def validate_manifest(manifest):
    expected = dict(manifest)
    candidate = expected.pop('candidate_id')
    require(digest(expected) == candidate, 'Manifest changed')
    require(manifest['route'] == 'tooltip-first-six' and tuple(manifest['phases']) == PHASES, 'Unsupported route')
    for row in [*manifest['modules'], manifest['python'], *manifest['refs'].values(), *manifest['baseline_pins']]:
        match(row)
    for key in ('powershell', 'bundle'):
        if key in manifest:
            match(manifest[key])
    for phase in manifest.get('imports', {}).values():
        for row in phase.values():
            match(row)
    require(manifest['limits'] == dict(process_bytes=8*1024**3, headroom_bytes=6*1024**3,
            c_free_bytes=30*1024**3, d_free_bytes=100*1024**3, retained_bytes=100*1024**3, reserve_bytes=5*1024**3),
            'Resource limits changed')


def verify_inputs(manifest):
    validate_manifest(manifest)
    require(source_files(manifest['source']) == manifest['source_files'], 'Source changed; new candidate required')
    for args, expected in [(['rev-parse', 'HEAD'], manifest['source_commit']),
                           (['branch', '--show-current'], manifest['source_branch'])]:
        actual = subprocess.check_output(['git', *args], cwd=manifest['source'], text=True).strip()
        require(actual == expected, 'Source Git identity changed')
    status = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=manifest['source'], text=True)
    require(sorted(status.splitlines()) == sorted(manifest['git_status']), 'Source Git delta changed')
    refs = manifest['refs']
    helper = runpy.run_path(refs['historical_helper']['path'])
    plan = load(refs['historical_plan']['path'])
    # Existing historical protections remain intact, without current per-phase admission rituals.
    names = ('window', 'startup', 'stream', 'input', 'map_controls', 'fd8', 'fa8', 'fixture',
             'map_root', 'display', 'display_init', 'tooltip')
    for name in names:
        helper['verify_' + name](plan)
    base = runpy.run_path(refs['base_helper']['path'])
    result = base['verify_frozen'](base['INVENTORY'], base['INVENTORY_SHA256'], base['WORK'], base['COMMIT'], base['FROZEN_DIRS'])
    require(result['status'] == 'PASS', 'Historical/toolchain frozen input check failed: ' + str(result))
    shared = load(HOST / 'gates-primary-b-04-preflight-01/gate-input-inventory.json')['shared_game_mods_inputs']
    require(len(shared) == 2104, 'Shared input count changed')
    for row in shared:
        match(row)


def storage(manifest):
    """Measured retained envelope, no cleanup and no traversal through junctions."""
    roots = [Path(p) for p in manifest['storage_roots']]
    # Count each physical path once, with no junction duplication.
    roots = [p for p in roots if not any(p != q and p.is_relative_to(q) for q in roots)]
    total = 0
    for root in roots:
        if not root.exists():
            continue  # explicitly reserved fresh candidate output
        for current, dirs, files in os.walk(root):
            current = Path(current)
            present_dirs = []
            for name in dirs:
                try:
                    info = (current/name).lstat()
                except FileNotFoundError:
                    continue
                if not getattr(info, 'st_file_attributes', 0) & 0x400:
                    present_dirs.append(name)
            dirs[:] = present_dirs
            for name in files:
                p = current/name
                try:
                    info = p.lstat()
                except FileNotFoundError:
                    continue  # Compiler temporary outputs may disappear during this live census.
                require(not stat.S_ISLNK(info.st_mode), 'Redirected storage input')
                total += info.st_size
    return dict(bytes=total, budget_gib=100, forecast_reserve_gib=5, scope_roots=list(map(str, roots)))


def environment(manifest):
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith(('CIV5_', 'FAKE_'))}
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', CIV5_PLAY_ROOT=manifest['play'],
               CIV5_PRIVATE_SAVES=manifest['saves'], CIV5_CLIENT_RUNS_ROOT=str(Path(manifest['play'])/'runs'),
               CIV5_GAME_ROOT=str(HOST/'play-cycle-20261101/primary-b/cl30-r1/runs/core/runs/gates-primary-b-04/game'),
               CIV5_MODS_ROOT=str(HOST/'m2-runtime-cl30r1/mods'), CIV5_CLIENT_MEMORY_CAP_MB='8192',
               CIV5_CLIENT_DISK_POLICY='C4p-D', CIV5_C4T_SINGLE_CORE='1', CIV5_C7D='1',
               CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')
    return env


def command(manifest, phase):
    source, run, root = (Path(manifest[key]) for key in ('source', 'run', 'root'))
    out = root/'client/out'
    py = manifest['python']['path']
    env = environment(manifest)
    common = ['--install', env['CIV5_GAME_ROOT'], '--mods', env['CIV5_MODS_ROOT']]
    client = str(out/'client.exe')
    if phase == 'prep':
        if phase in manifest.get('imports', {}):
            receipt = manifest['imports'][phase]['receipt.json']
            match(receipt)
            return load(receipt['path'])['command'], str(source), env
        return [manifest['powershell']['path'], '-NoProfile', '-NonInteractive', '-File',
                str(HERE/'tooltip_prepare.ps1'), '-Manifest', str(run/'manifest.json'), '-EnablePreparation'], str(source), env
    commands = {
        'build': [py, '-B', str(source/'client/build.py'), '--toolchain', str(HOST/'overlay/toolchain'),
                  '--lua-dir', str(HOST/'overlay/lua'), '--lua-include', str(HOST/'overlay/vp-src/ThirdPartyLibs/Lua51/include')],
        'gate-prep': [py, '-B', str(HERE/'tooltip_route.py'), '_gate-prep', str(run/'manifest.json')],
        'play3dcpu': [client, '--play3d-self-test'],
        'selftest': [client, '--self-test', '--profile', str(out/'c3c-profile.json'), *common],
        'vectors': [py, '-B', str(root/'client/tools/run_vectors.py'), '--client', client,
                    '--profile', str(out/'c3c-profile.json'), *common],
        'm1': [client, *common, '--profile', str(out/'c3c-profile.json'), '--physical', '3834x2120',
               '--m1', '--screenshot', str(out/'menu.png')],
        'sv': [py, '-B', str(root/'client/tools/run_sv_vectors.py')],
        'm2': [client, '--m2', '--profile', str(out/'m2-profile.json'), *common, '--physical', '3834x2120',
               '--save', str(out/'core/AutoSave_Post_0128 BC-0800.Civ5Save'), '--core-output', str(out/'run')],
    }
    return commands[phase], str(source if phase in PHASES[:3] else root), env


def configure_prep(manifest):
    config = Path(manifest['run'])/'config'
    config.mkdir()
    measured = storage(manifest)
    require(measured['bytes'] + 5*1024**3 <= 100*1024**3, 'Retained storage envelope exceeded')
    write_new(config/'storage.json', measured)
    plan = load(manifest['refs']['historical_plan']['path'])
    plan.update(source_inventory_sha256=manifest['refs']['source_inventory']['sha256'],
                approved_git_status=manifest['git_status'], approved_branch=manifest['source_branch'],
                source_review_path=manifest['refs']['source_review']['path'], source_review_sha256=manifest['refs']['source_review']['sha256'],
                storage_admission_path=str(config/'storage.json'), storage_admission_sha256=sha(config/'storage.json'))
    write_new(config/'prep-plan.json', plan)
    shutil.copyfile(manifest['refs']['copy_inputs']['path'], config/'c5z-preparation-inputs-cl11.json')


def gate_prepare(manifest):
    """Reuse the reviewed GP copy/relocation/DB isolation implementation, unchanged."""
    validate_manifest(manifest)
    run = Path(manifest['run'])
    namespace = runpy.run_path(manifest['refs']['gp_worker']['path'])
    scope = namespace['main'].__globals__
    source, play, root = (Path(manifest[key]) for key in ('source', 'play', 'root'))
    config = run/'gate-config'
    config.mkdir()
    write_new(config/'gate-prep-plan.json', {'environment': {key:value for key,value in environment(manifest).items()
                                                           if key.startswith(('CIV5_', 'PYTHON'))}})
    scope.update(SOURCE=source, ORIGIN=source/'client/out', PLAY=play, ROOT=root, OUT=root/'client/out',
                 INVENTORY=run/'gate-inventory.json', NAME='gates-'+manifest['name'], P=config)
    def inputs():
        verify_inputs(manifest)
        for row in load(run/'results/build.json')['immutable_outputs']:
            match(row)
        return {'source_inventory_sha256': manifest['refs']['source_inventory']['sha256']}
    scope['verify_inputs'] = inputs
    # The existing worker's receipt name is historical; its exact output is located by status afterward.
    sys.argv = [__file__, '--enable-preparation']
    namespace['main']()


if __name__ == '__main__':
    require(sys.argv[1:2] == ['_gate-prep'] and len(sys.argv) == 3, 'Internal fixed GP worker only')
    gate_prepare(load(sys.argv[2]))
