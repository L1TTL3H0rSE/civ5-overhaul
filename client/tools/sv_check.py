"""C6b checkpoint: required M1 regression gate, fresh CL3 copies and actual outcomes."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from asset_inventory import GAME, MODS
from c4b_profile import identity, write, OUT, REPO


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--no-build', action='store_true')
    parser.add_argument('--already-checked', action='store_true')
    parser.add_argument('--core-only', action='store_true')
    parser.add_argument('--camera', type=Path)
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum()
    directory = OUT / 'sv-runs' / args.step
    directory.mkdir(parents=True, exist_ok=False)
    commands = []
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')

    def run(name, argv, allowed=(0,)):
        start = time.time()
        with (directory / (name+'.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(list(map(str, argv)), cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, argv=list(map(str, argv)), start=start, seconds=time.time()-start, exit=result.returncode))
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
    run('c6-vectors', [sys.executable, 'client/tools/run_sv_vectors.py'], (0, 1))
    profile = json.loads((OUT / 'sv-profile.json').read_text())
    before = identity(Path(profile['core']['save']['path']))
    core_out = OUT / 'core/runs' / ('sv-'+args.step)
    core_out.mkdir(parents=True, exist_ok=False)
    argv = [OUT / 'client.exe', '--sv', '--profile', OUT / 'sv-profile.json', '--install', GAME,
            '--mods', MODS, '--physical', '3834x2120', '--save', before['path'], '--core-output', core_out]
    if args.core_only:
        argv.append('--core-only')
    if args.camera:
        argv += ['--sv-camera', args.camera.resolve()]
    start = time.time()
    try:
        run('core', argv, (0, 2))
    finally:
        after = identity(Path(before['path']))
        write(directory / 'save-identity.json', dict(before=before, after=after, unchanged=before == after))
        for pattern in ('sv-*.json', 'sv-*.jsonl', 'sv-frame-*.png', 'm2-*.json', 'm2-*.jsonl', 'm2-frame-*.png'):
            for path in OUT.glob(pattern):
                if path.stat().st_mtime >= start:
                    shutil.copy2(path, directory / path.name)
        shutil.copy2(OUT / 'sv-vectors.json', directory / 'sv-vectors.json')
        write(directory / 'identity.json', dict(executable=identity(OUT / 'client.exe'),
            profile=identity(OUT / 'sv-profile.json'), artifacts=[identity(p) for p in directory.iterdir() if p.is_file()]))
        assert before == after, 'save input changed'


if __name__ == '__main__':
    main()
