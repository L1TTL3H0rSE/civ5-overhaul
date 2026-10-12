"""C6b checkpoint: required M1 regression gate, fresh CL3 copies and actual outcomes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from asset_inventory import GAME, MODS
from c4b_profile import identity, OUT, REPO, write as write_profile
from sv_gate import disk_gate
from sv_storage import large_directory, prepare_run, write, copy_file, archive_file


def current_hud_profile(m2, strategic):
    assert m2['core'] == strategic['core'], 'strategic and M2 core identities differ'
    assert 'c4j_vfs' in m2, 'qualified M2 source profile required'
    result = dict(m2, schema='C4m-CL6-SV-profile-1')
    for key in ('sv', 'sv_assets', 'sv_source_profile_sha256'):
        result[key] = strategic[key]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--no-build', action='store_true')
    parser.add_argument('--already-checked', action='store_true')
    parser.add_argument('--core-only', action='store_true')
    parser.add_argument('--read-check', action='store_true')
    parser.add_argument('--commands', action='store_true')
    parser.add_argument('--click-test', action='store_true')
    parser.add_argument('--loaded', action='store_true', help='read-only T128 capture without automatic turn continuation')
    parser.add_argument('--physical', default='3834x2120')
    parser.add_argument('--camera', type=Path)
    args = parser.parse_args()
    assert not args.loaded or not (args.commands or args.click_test)
    assert args.step.replace('-', '').isalnum()
    if args.commands and not args.core_only:
        parser.error('--commands requires --core-only; never issue orders in a base capture')
    if args.click_test and args.core_only:
        parser.error('--click-test needs a renderer and actual window input')
    disk_gate('C6 checkpoint ' + args.step)
    directory = OUT / 'sv-runs' / args.step
    large_directory(directory)
    commands = []
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')

    def run(name, argv, allowed=(0,), cwd=REPO):
        disk_gate(name)
        start = time.time()
        with (directory / (name+'.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, argv=list(map(str, argv)), cwd=str(cwd), start=start, seconds=time.time()-start, exit=result.returncode))
        write(directory / 'commands.json', commands)
        print(name, result.returncode, flush=True)
        if result.returncode not in allowed:
            raise RuntimeError(f'{name} failed: {directory}')

    if not args.already_checked:
        argv = [sys.executable, 'client/tools/c4b_check.py', 'sv-'+args.step, '--no-core']
        if args.no_build:
            argv.append('--no-build')
        run('regressions', argv)
    else:
        build = identity(OUT / 'client.exe')['sha256']
        checked = [json.loads(p.read_text()) for p in (OUT / 'c3g').glob('*/checkpoint.json')]
        assert any(p['executable']['sha256'] == build and p['vectors']['PASS'] == 707 and
                   p['self_test_exit'] == 0 and p['matches_c3f'] for p in checked), 'no matching M1 checkpoint'
    if REPO.name == 'civ5-c4m':
        profile = current_hud_profile(json.loads((OUT / 'm2-profile.json').read_text()),
                                      json.loads((OUT / 'sv-profile.json').read_text()))
        write_profile(OUT / 'sv-profile.json', profile)
    run('c6-vectors', [sys.executable, 'client/tools/run_sv_vectors.py'], (0, 1))
    root, runtime_out, profile = prepare_run('sv-'+args.step, 'sv-profile.json')
    for name in ('sv-profile.json', 'sv-storage.json'):
        copy_file(runtime_out / name, directory / name)
    before = identity(Path(profile['core']['save']['path']))
    frozen = list(profile['core']['bundle_files'].values()) + [profile['core'][k]
        for k in ('database', 'localization', 'registry_identity', 'save')]
    for entry in frozen:
        assert identity(Path(entry['path'])) == entry, 'frozen core input drift before run'
    core_out = runtime_out / 'run'
    core_out.mkdir(parents=True, exist_ok=False)
    argv = [OUT / 'client.exe', '--sv', '--profile', runtime_out / 'sv-profile.json', '--install', GAME,
            '--mods', MODS, '--physical', args.physical, '--save', before['path'], '--core-output', core_out]
    if args.core_only:
        argv.append('--core-only')
    if args.read_check:
        argv.append('--sv-read-check')
    if args.commands:
        argv.append('--sv-command-check')
    if args.click_test:
        argv.append('--sv-click-test')
    if args.loaded:
        argv.append('--sv-loaded')
    if args.camera:
        argv += ['--sv-camera', args.camera.resolve()]
    start = time.time()
    try:
        run('core', argv, (0, 2), root)
    finally:
        disk_gate('C6 evidence archive')
        after = identity(Path(before['path']))
        write(directory / 'save-identity.json', dict(before=before, after=after, unchanged=before == after))
        protected = [dict(before=p, after=identity(Path(p['path']))) for p in frozen]
        write(directory / 'protected-inputs.json', protected)
        for pattern in ('sv-*.json', 'sv-*.jsonl', 'sv-frame-*.png', 'm2-*.json', 'm2-*.jsonl', 'm2-frame-*.png', 'memory-gates.jsonl', 'disk-gates.jsonl'):
            for path in runtime_out.glob(pattern):
                if path.stat().st_mtime >= start:
                    archive_file(path, directory / path.name)
        copy_file(OUT / 'sv-vectors.json', directory / 'sv-vectors.json')
        write(directory / 'identity.json', dict(executable=identity(OUT / 'client.exe'),
            profile=identity(runtime_out / 'sv-profile.json'), source_profile=identity(OUT / 'sv-profile.json'),
            artifacts=[identity(p) for p in directory.iterdir() if p.is_file()]))
        assert before == after, 'save input changed'
        assert all(p['before'] == p['after'] for p in protected), 'frozen core input changed'


if __name__ == '__main__':
    base = dict(core={'sha': 'same'}, c4j_vfs={'winner': 'qualified'}, source_conflicts=[])
    old = dict(core={'sha': 'same'}, source_conflicts=['stale'], sv=True,
               sv_assets={'terrain': 'preserved'}, sv_source_profile_sha256='source')
    combined = current_hud_profile(base, old)
    assert combined['source_conflicts'] == [] and combined['c4j_vfs'] == base['c4j_vfs']
    assert combined['sv_assets'] == old['sv_assets'] and old['source_conflicts'] == ['stale'] and 'sv' not in base
    main()
