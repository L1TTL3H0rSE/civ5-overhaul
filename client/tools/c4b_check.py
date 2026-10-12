"""Gate each M2 build on all M1 outcomes and the unchanged P2 frame before core load."""
import argparse
import json
from pathlib import Path
import os
import subprocess
import sys
import time

from asset_inventory import GAME, MODS
from c3g_check import BASELINE
from c4b_profile import identity, OUT, REPO
from sv_gate import disk_gate
from sv_storage import large_directory, prepare_run, write, copy_file, archive_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--no-build', action='store_true')
    parser.add_argument('--core-only', action='store_true')
    parser.add_argument('--core-date-probe', action='store_true', help='isolated actual Game.GetTurnString audit on this core bundle')
    parser.add_argument('--cl5-command-check', action='store_true', help='isolated actual guarded Lua commands after T129 resume')
    parser.add_argument('--cl6-provider-check', action='store_true', help='isolated actual PreGame/combat/city/popup checks')
    parser.add_argument('--no-core', action='store_true')
    parser.add_argument('--resume', action='store_true', help='resume the qualified T128 remainder, then capture M2 HUD at T129')
    parser.add_argument('--m3', action='store_true', help='drive original controls through messages to the client window after R129 capture')
    parser.add_argument('--legend', action='store_true', help='explicit T128 MiniMapPanel unit-combat legend stimulus; no world overlay')
    parser.add_argument('--reuse-m1', help='reuse a completed M1 checkpoint for this exact executable; requires --no-build')
    args = parser.parse_args()
    assert not args.legend or not (args.resume or args.m3 or args.core_only)
    assert not args.m3 or (args.resume and not args.core_only and not args.cl5_command_check and not args.cl6_provider_check)
    assert args.step.replace('-', '').isalnum(), 'simple unique checkpoint name required'
    if args.reuse_m1:
        assert args.no_build and args.reuse_m1.replace('-', '').isalnum(), 'M1 reuse requires an existing build and simple checkpoint name'
    disk_gate('C4 checkpoint ' + args.step)
    directory = OUT / ('m2-' + args.step)
    large_directory(directory)
    commands = []
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')
    if args.cl6_provider_check:
        env['CIV5_CL6_SELECTION_LAB'] = '1'

    def run(name, command, allowed=(0,), cwd=REPO):
        disk_gate(name)
        start = time.time()
        with (directory / (name + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(list(map(str, command)), cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, command=list(map(str, command)), cwd=str(cwd), started=start,
                             seconds=time.time()-start, exit=result.returncode))
        write(directory / 'commands.json', commands)
        print(name, result.returncode, flush=True)
        if result.returncode not in allowed:
            raise RuntimeError(name + ' failed; see ' + str(directory))

    if not args.no_build:
        run('build', [sys.executable, 'client/build.py', '--lua-dir', OUT / 'core'])
    executable = identity(OUT / 'client.exe')
    assert identity(OUT / 'r1_lua.dll')['sha256'] == identity(OUT / 'core/r1_lua.dll')['sha256']
    checkpoint = OUT / 'c3g' / ('c4b-' + (args.reuse_m1 or args.step)) / 'checkpoint.json'
    if args.reuse_m1:
        commands.append(dict(name='m1 reuse', source=identity(checkpoint), executable=executable))
        write(directory / 'commands.json', commands)
    else:
        run('m1', [sys.executable, 'client/tools/c3g_check.py', 'c4b-' + args.step, '--no-build'])
    m1 = json.loads(checkpoint.read_text())
    assert all(m1['executable'][k] == executable[k] for k in ('sha256', 'bytes')), 'M1 checkpoint belongs to another executable'
    assert m1['vectors']['PASS'] == 707 and m1['vectors']['FAIL'] == 0 and m1['self_test_exit'] == 0
    assert len(m1['frames']) == 3 and all(f['sha256'] == BASELINE for f in m1['frames'])
    assert identity(OUT / 'client.exe') == executable
    write(directory / 'm1.json', m1)
    if args.no_core:
        return
    root, runtime_out, profile = prepare_run(args.step, 'm2-profile.json')
    core_out = runtime_out / 'run'
    core_out.mkdir(parents=True)
    before = identity(Path(profile['core']['save']['path']))
    for name in ('m2-profile.json', 'm2-source-freeze.json', 'm2-deployment.json'):
        copy_file((runtime_out if name == 'm2-profile.json' else OUT) / name, directory / name)
    copy_file(runtime_out / 'sv-storage.json', directory / 'sv-storage.json')
    command = [OUT / 'client.exe', '--m2', '--profile', runtime_out / 'm2-profile.json',
               '--install', GAME, '--mods', MODS, '--physical', '3834x2120',
               '--save', before['path'], '--core-output', core_out]
    if args.core_only:
        command.append('--core-only')
    if args.core_date_probe:
        assert args.core_only, 'date audit is an isolated core-only run'
        command.append('--core-date-probe')
    if args.resume:
        command.append('--m2-resume')
    if args.m3:
        command.append('--m3')
    if args.legend:
        command += ['--hud-legend', '7']
    if args.cl5_command_check:
        assert args.core_only and args.resume, 'command audit requires its own resumed core-only copy'
        command.append('--cl5-command-check')
    if args.cl6_provider_check:
        assert args.core_only, 'CL6 provider check requires its own core-only copy'
        command.append('--cl6-provider-check')
    core_started = time.time()
    try:
        run('core', command, (0, 2), root)
    finally:
        disk_gate('C4 evidence archive')
        after = identity(Path(before['path']))
        write(directory / 'save-identity.json', dict(before=before, after=after, unchanged=before == after))
        write(directory / 'core-artifacts.json', [identity(p) for p in core_out.iterdir() if p.is_file()])
        for pattern in ('m2-*.json', 'm2-*.jsonl', 'm2-frame-*.png', 'm3-*.json', 'm3-*.jsonl', 'm3-frame-*.png', 'sv-*.json', 'sv-*.jsonl', 'memory-gates.jsonl', 'disk-gates.jsonl'):
            for path in runtime_out.glob(pattern):
                if path.stat().st_mtime >= core_started:
                    archive_file(path, directory / path.name)
        assert before == after, 'input save copy changed'


if __name__ == '__main__':
    main()
