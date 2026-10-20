"""Run C5g controls in our client only; never call the core from Python."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity
from c5g_check import BRANCH, TASK, memory_summary, usage
from sv_gate import disk_gate
from sv_storage import copy_file, prepare_run, write


def owner_listing():
    # Metadata only; never open an owner's save or follow a directory junction.
    rows = {}
    for name in ('Saves', 'ModdedSaves'):
        root = MODS.parent / name
        for directory, folders, files in os.walk(root, followlinks=False):
            folders[:] = [n for n in folders if not Path(directory, n).is_junction() and not Path(directory, n).is_symlink()]
            for filename in files:
                path = Path(directory, filename)
                stat = path.stat(follow_symlinks=False)
                rows[str(path.relative_to(MODS.parent))] = dict(bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)
    return rows


def ui_result(out, scenario):
    history = json.loads((out / 'c7d-generations.json').read_text())
    final = json.loads((out / 'm4-ui.json').read_text())
    generations = [dict(generation=r['generation'], status=r.get('ui', {}).get('status'),
                        failure=r.get('failure'), closed=r['core'].get('close_success')) for r in history]
    complete = bool(generations) and final.get('status') == 'PASS' and all(
        r['status'] == 'PASS' and not r['failure'] and r['closed'] for r in generations)
    expected = {'accept': 3, 'fresh': 1, 'fresh-reload': 2}.get(scenario)
    complete = complete and (expected is None or len(generations) == expected)
    return dict(status='PASS' if complete else 'FAIL', generations=generations,
                final_status=final.get('status'), error=final.get('error'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('--scenario', default='save')
    parser.add_argument('--loadscreen', action='store_true')
    parser.add_argument('--storage-only', action='store_true', help='explicit diagnostic bypass of LoadScreen; never full load-flow acceptance')
    args = parser.parse_args()
    assert args.name.replace('-', '').isalnum()
    assert REPO.name == 'civ5-' + TASK
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == BRANCH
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
    protected = owner_listing()
    write(out / 'owner-listing-before.json', protected)
    started = time.time()
    log = out / 'c5g-m4-process.log'
    with log.open('w', encoding='utf-8') as stream:
        result = subprocess.run(list(map(str, command)), cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
    receipt = dict(name=args.name, scenario=args.scenario, command=list(map(str, command)), cwd=str(root),
        executable=identity(out / 'client.exe'), exit=result.returncode, seconds=time.time()-started,
        log=identity(log), storage_bytes=usage())
    after = owner_listing()
    write(out / 'owner-listing-after.json', after)
    receipt['owner_listing'] = dict(equal=protected == after, before=identity(out / 'owner-listing-before.json'),
        after=identity(out / 'owner-listing-after.json'),
        scope='Metadata-only Saves/ModdedSaves audit; concurrent A6 changes are not attributed to this client.')
    try:
        receipt['ui_result'] = ui_result(out, args.scenario)
    except (OSError, ValueError, KeyError) as error:
        receipt['ui_result'] = dict(status='FAIL', error=str(error))
    receipt['memory'] = memory_summary(out)  # C5w: client peak memory / cap stop
    write(OUT / (TASK + '-m4-run-' + args.name + '.json'), receipt)
    print(json.dumps(receipt, indent=2))
    assert result.returncode in (0, 2), str(log)
    assert receipt['ui_result']['status'] == 'PASS', receipt['ui_result']


if __name__ == '__main__':
    main()
