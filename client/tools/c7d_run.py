"""Run C7d controls in our client only; never call the core from Python."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity
from c7d_check import usage
from sv_gate import disk_gate
from sv_storage import copy_file, prepare_run, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('--scenario', default='save')
    parser.add_argument('--loadscreen', action='store_true')
    parser.add_argument('--storage-only', action='store_true', help='explicit diagnostic bypass of LoadScreen; never full load-flow acceptance')
    args = parser.parse_args()
    assert args.name.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c7d'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C7d'
    assert usage() + 2 * 1024**3 < 30 * 1024**3, 'private storage reserve exhausted'
    root, out, profile = prepare_run('m4-' + args.name, 'sv-profile.json')
    for name in ('client.exe', 'r1_lua.dll', 'build.json'):
        copy_file(OUT / name, out / name)
    core = out / 'run'
    core.mkdir()
    camera = out / 'camera.json'
    write(camera, json.loads((OUT / 'sv-camera.json').read_text()))
    command = [out / 'client.exe', '--m2', '--sv', '--sv-loaded', '--m4', args.scenario,
        '--profile', out / 'sv-profile.json', '--install', GAME, '--mods', MODS,
        '--physical', '3834x2120', '--m4-error-preview', '--save', profile['core']['save']['path'], '--core-output', core,
        '--sv-camera', camera]
    if args.loadscreen:
        command.append('--m4-screen')
    if args.storage_only:
        assert not args.loadscreen
        command.append('--m4-storage-only')
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')
    disk_gate('core')
    started = time.time()
    log = out / 'c7d-process.log'
    with log.open('w', encoding='utf-8') as stream:
        result = subprocess.run(list(map(str, command)), cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
    receipt = dict(name=args.name, scenario=args.scenario, command=list(map(str, command)), cwd=str(root),
        executable=identity(out / 'client.exe'), exit=result.returncode, seconds=time.time()-started,
        log=identity(log), storage_bytes=usage())
    write(OUT / ('c7d-run-' + args.name + '.json'), receipt)
    print(json.dumps(receipt, indent=2))
    assert result.returncode in (0, 2), str(log)


if __name__ == '__main__':
    main()
