"""One C3g checkpoint: gated build, 707 outcomes, self-test and fresh P2 closure."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from asset_inventory import GAME, MODS
from c3e_report import identity, ledger, vector_accounting
from c3c_report import load, write
from sv_gate import disk_gate
from sv_storage import large_directory, copy_file

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'client/out'
BASELINE = '8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d'


def check(step, build=True):
    disk_gate('M1 checkpoint ' + step)
    directory = OUT / 'c3g' / step
    large_directory(directory)
    commands = []
    profile = identity(OUT / 'c3c-profile.json')

    def run(name, argv, allowed=(0,)):
        disk_gate(name)
        assert identity(OUT / 'c3c-profile.json') == profile, 'profile changed during checkpoint'
        started = time.time()
        with (directory / (name + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(list(map(str, argv)), cwd=REPO, stdout=log, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, argv=list(map(str, argv)), started=started,
                             seconds=time.time()-started, exit=result.returncode))
        write(directory / 'commands.json', commands)
        print(name, result.returncode, flush=True)
        if result.returncode not in allowed:
            raise RuntimeError(f'{name} failed; see {directory}')
        return started

    if build:
        run('build', [sys.executable, 'client/build.py'])
    shutil.copy2(OUT / 'build.json', directory / 'build.json')
    vector_start = run('vectors', [sys.executable, 'client/tools/run_vectors.py'], (0, 1))
    for source in (REPO / 'client/spec/contract-vectors').glob('C2-*.json'):
        assert (OUT / 'vectors' / (source.stem + '.result.json')).stat().st_mtime >= vector_start, 'stale vector family'
    assert (OUT / 'vectors/summary.json').stat().st_mtime >= vector_start, 'stale vector summary'
    shutil.copytree(OUT / 'vectors', directory / 'vectors', copy_function=copy_file)
    vectors = vector_accounting(REPO / 'client/spec/contract-vectors', directory / 'vectors', 707)
    write(directory / 'vector-accounting.json', vectors)
    run('self-test', [OUT / 'client.exe', '--self-test', '--profile', OUT / 'c3c-profile.json',
                      '--install', GAME, '--mods', MODS], (0, 1))
    started = run('capture', [OUT / 'client.exe', '--install', GAME, '--mods', MODS,
        '--profile', OUT / 'c3c-profile.json', '--physical', '3834x2120', '--m1',
        '--screenshot', directory / 'menu.png'], (0, 2))
    for name in ('lua', 'tree', 'tooltip-tree', 'providers', 'missing', 'profile'):
        assert (OUT / f'm1-{name}.json').stat().st_mtime >= started, 'stale closure: ' + name
    manifest = load(REPO / 'client/spec/m1-main-menu-assets.json')
    contexts = ledger(load(OUT / 'm1-lua.json'), load(OUT / 'm1-tree.json'),
        load(OUT / 'm1-tooltip-tree.json'), load(OUT / 'm1-providers.json'), load(OUT / 'm1-missing.json'),
        [row['instance_path'] for row in manifest['startup_postorder_conditional']])
    write(OUT / 'm1-contexts.json', contexts)
    closure = directory / 'closure'
    closure.mkdir()
    for path in OUT.glob('m1-*.json'):
        if path.stat().st_mtime >= started:
            copy_file(path, closure / path.name)
    capture = load(OUT / 'm1-profile.json')
    assert capture['physical_client'] == [3834, 2120]
    frames = capture['capture_frames']
    assert frames and all(identity(REPO / f['file'])['sha256'] == f['sha256'] for f in frames)
    assert len({f['sha256'] for f in frames}) == 1, 'unstable own frames'
    self_test_exit = next(c['exit'] for c in commands if c['name'] == 'self-test')
    result = dict(step=step, executable=identity(OUT / 'client.exe'), profile=profile, self_test_exit=self_test_exit,
        vectors={k:vectors[k] for k in ('total', 'actual_outcomes', 'PASS', 'FAIL')},
        contexts=contexts['counts'], frames=frames, matches_c3f=frames[0]['sha256'] == BASELINE)
    write(directory / 'checkpoint.json', result)
    print(json.dumps(result), flush=True)
    assert self_test_exit == 0, 'self-test failed; full checkpoint retained'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--no-build', action='store_true')
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum(), 'simple checkpoint directory name required'
    check(args.step, not args.no_build)
