"""C3f step checks: own build, all vectors, self-test and fixed P2 measurements.

The three reference inputs repeat the owner's authorized measurement frame;
they are not three new reference captures or a new native stability claim.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from asset_inventory import GAME, MODS
from c3e_report import ledger, vector_accounting


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'client/out'
ROOT = REPO / 'host/work/astra/20261010-c3f'
REFERENCE = REPO.parent / 'civ5-a4b/host/work/astra/20261010-a4b/ref-1.png'
REFERENCE_SHA = 'a331d009d2b4586247a4aa9f1ed415bd4df64326cbaf5e630e067e86010fdc2a'


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def check(step, build=True, resume=False):
    directory = ROOT / step
    directory.mkdir(parents=True, exist_ok=resume)
    commands = load(directory / 'commands.json') if resume else []
    profile_copy = directory / 'input-profile.json'
    if not resume:
        shutil.copy2(OUT / 'c3c-profile.json', profile_copy)
    if profile_copy.exists():
        assert sha(profile_copy) == sha(OUT / 'c3c-profile.json'), 'profile changed across checks'

    def run(name, argv, allowed=(0,)):
        if profile_copy.exists():
            assert sha(profile_copy) == sha(OUT / 'c3c-profile.json'), 'profile changed across checks'
        if resume and any(c['name'] == name and c['exit'] in allowed for c in commands):
            assert sha(OUT / 'client.exe') == load(directory / 'build.json')['executable_sha256']
            return
        started = time.time()
        with (directory / (name + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(list(map(str, argv)), cwd=REPO, stdout=log, stderr=subprocess.STDOUT)
        commands.append(dict(name=name, argv=list(map(str, argv)), started=started,
                             seconds=time.time()-started, exit=result.returncode))
        write(directory / 'commands.json', commands)
        print(name, result.returncode, flush=True)
        if result.returncode not in allowed:
            raise RuntimeError(f'{name} failed; see {directory}')

    if build:
        run('build', [sys.executable, 'client/build.py'])
    shutil.copy2(OUT / 'build.json', directory / 'build.json')
    run('vectors', [sys.executable, 'client/tools/run_vectors.py'], (0, 1))
    shutil.copytree(OUT / 'vectors', directory / 'vectors', dirs_exist_ok=resume)
    summary = load(directory / 'vectors/summary.json')
    assert summary['PASS'] + summary['FAIL'] == 650 and len(summary['vectors']) == 650
    write(directory / 'vector-accounting.json', vector_accounting(REPO / 'client/spec/contract-vectors', directory / 'vectors', 650))
    run('self-test', [OUT / 'client.exe', '--self-test', '--profile', OUT / 'c3c-profile.json'])
    run('capture', [OUT / 'client.exe', '--install', GAME, '--mods', MODS,
        '--profile', OUT / 'c3c-profile.json', '--physical', '3834x2120', '--m1',
        '--screenshot', directory / 'capture.png'], (0, 2))
    started = next(c['started'] for c in reversed(commands) if c['name'] == 'capture')
    closure = directory / 'closure'
    closure.mkdir(exist_ok=resume)
    for path in OUT.glob('m1-*.json'):
        if path.stat().st_mtime >= started:
            shutil.copy2(path, closure / path.name)
    profile = load(closure / 'm1-profile.json')
    assert profile['physical_client'] == [3834, 2120]
    assert len(profile['capture_frames']) == 3
    for i, frame in enumerate(profile['capture_frames'], 1):
        path = REPO / frame['file']
        assert sha(path) == frame['sha256']
        shutil.copy2(path, directory / f'own-p2-{i}.png')
    assert sha(REFERENCE) == REFERENCE_SHA
    for i in range(1, 4):
        shutil.copy2(REFERENCE, directory / f'ref-{i}.png')
    shutil.copy2(closure / 'm1-tree.json', directory / 'own-p2-tree.json')
    manifest = load(REPO / 'client/spec/m1-main-menu-assets.json')
    contexts = ledger(load(closure / 'm1-lua.json'), load(closure / 'm1-tree.json'),
        load(closure / 'm1-tooltip-tree.json'), load(closure / 'm1-providers.json'),
        load(closure / 'm1-missing.json'),
        [row['instance_path'] for row in manifest['startup_postorder_conditional']])
    write(directory / 'contexts.json', contexts)
    shutil.copy2(OUT / 'c3c-profile.json', directory / 'input-profile.json')
    run('measure', [sys.executable, 'client/tools/c3d_measure.py', '--dir', directory])
    comparison = load(directory / 'comparison.json')
    assert len(comparison['regions']) == 45 and comparison['own_stability']['status'] == 'STABLE'
    progress = OUT / 'c3f-progress.md'
    with progress.open('a', encoding='utf-8') as report:
        report.write(f'\n## {step}\n\nVectors: {summary["PASS"]} PASS / {summary["FAIL"]} FAIL / 0 NOT RUN. '
                     f'Contexts: {contexts["counts"]}.\n\n')
        report.write((directory / 'measurements.md').read_text(encoding='utf-8'))
    print(step, summary['PASS'], summary['FAIL'], contexts['counts'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step')
    parser.add_argument('--no-build', action='store_true')
    parser.add_argument('--resume', action='store_true', help='resume interrupted checks for the unchanged executable')
    args = parser.parse_args()
    assert args.step.replace('-', '').isalnum(), 'step must be a simple directory name'
    check(args.step, not args.no_build, args.resume)
