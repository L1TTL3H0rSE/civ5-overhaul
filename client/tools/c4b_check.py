"""Gate each M2 build on all M1 outcomes and the unchanged P2 frame before core load."""
import argparse
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import time

from asset_inventory import GAME, MODS
from c3g_check import BASELINE
from c4b_profile import identity, write, OUT, REPO


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--no-build', action='store_true')
    parser.add_argument('--core-only', action='store_true')
    parser.add_argument('--no-core', action='store_true')
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum(), 'simple unique checkpoint name required'
    directory = OUT / ('m2-' + args.step)
    directory.mkdir(exist_ok=False)
    commands = []
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')

    def run(name, command, allowed=(0,)):
        start = time.time()
        with (directory / (name + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(list(map(str, command)), cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, command=list(map(str, command)), started=start,
                             seconds=time.time()-start, exit=result.returncode))
        write(directory / 'commands.json', commands)
        print(name, result.returncode, flush=True)
        if result.returncode not in allowed:
            raise RuntimeError(name + ' failed; see ' + str(directory))

    if not args.no_build:
        run('build', [sys.executable, 'client/build.py', '--lua-dir', OUT / 'core'])
    executable = identity(OUT / 'client.exe')
    assert identity(OUT / 'r1_lua.dll')['sha256'] == identity(OUT / 'core/r1_lua.dll')['sha256']
    run('m1', [sys.executable, 'client/tools/c3g_check.py', 'c4b-' + args.step, '--no-build'])
    m1 = json.loads((OUT / 'c3g' / ('c4b-' + args.step) / 'checkpoint.json').read_text())
    assert m1['vectors']['PASS'] == 707 and m1['vectors']['FAIL'] == 0 and m1['self_test_exit'] == 0
    assert len(m1['frames']) == 3 and all(f['sha256'] == BASELINE for f in m1['frames'])
    assert identity(OUT / 'client.exe') == executable
    write(directory / 'm1.json', m1)
    if args.no_core:
        return
    core_out = OUT / 'core/runs' / args.step
    core_out.mkdir(parents=True)
    profile = json.loads((OUT / 'm2-profile.json').read_text())
    before = identity(Path(profile['core']['save']['path']))
    for name in ('m2-profile.json', 'm2-source-freeze.json', 'm2-deployment.json'):
        shutil.copy2(OUT / name, directory / name)
    command = [OUT / 'client.exe', '--m2', '--profile', OUT / 'm2-profile.json',
               '--install', GAME, '--mods', MODS, '--physical', '3834x2120',
               '--save', before['path'], '--core-output', core_out]
    if args.core_only:
        command.append('--core-only')
    core_started = time.time()
    try:
        run('core', command, (0, 2))
    finally:
        after = identity(Path(before['path']))
        write(directory / 'save-identity.json', dict(before=before, after=after, unchanged=before == after))
        write(directory / 'core-artifacts.json', [identity(p) for p in core_out.iterdir() if p.is_file()])
        for pattern in ('m2-*.json', 'm2-*.jsonl', 'm2-frame-*.png'):
            for path in OUT.glob(pattern):
                if path.stat().st_mtime >= core_started:
                    shutil.copy2(path, directory / path.name)
        assert before == after, 'input save copy changed'


if __name__ == '__main__':
    main()
