"""C5y: start the client with one command on the latest bundle and the owner's save.

python client/tools/play.py [--bundle clNN] [--data E:\\civ5-play] [--mode game|measure] [--memory-cap-mb 8192]

game:    original LoadMenu (front end) -> the newest private manual save -> LoadScreen -> world under the
         original HUD in the strategic view. The first launch on a data root seeds that save once from the
         owner's save copy through the original GameMenu -> SaveMenu.
measure: the C5u/C5v measurement path (--m2 --m2-resume --m3 --sv-camera) on the owner's save copy.
Everything is written under DATA\\BUNDLE (E:); client/out of this checkout becomes a junction to DATA\\BUNDLE\\out.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[2]
BUNDLES = Path('E:/civ5-bundles')
# The client accepts only its built-in private-save roots (client/src/m4_save.cpp privateRoot); without a task
# variable that is this one. C5y Q1 asks the client to take the root from the profile.
SAVES = Path('E:/civ5-c7d-20261016/saves')
KEEP = 2  # finished run directories kept per data root; the new run makes it three


def latest_bundle():
    tags = [p.name for p in BUNDLES.iterdir() if re.fullmatch(r'cl\d+', p.name) and (p / 'SHA256SUMS').is_file()]
    assert tags, 'STOP no clNN bundle with SHA256SUMS in ' + str(BUNDLES)
    return max(tags, key=lambda t: int(t[2:]))


def verify(bundle):
    rows = [line.split(None, 1) for line in (bundle / 'SHA256SUMS').read_text().splitlines() if line.strip()]
    assert rows and all(len(row) == 2 for row in rows), 'STOP empty or malformed ' + str(bundle / 'SHA256SUMS')
    for digest, name in rows:
        actual = hashlib.sha256((bundle / name.lstrip('*')).read_bytes()).hexdigest()
        assert actual == digest, 'STOP bundle file differs from SHA256SUMS: ' + str(bundle / name)
    return len(rows)


def junction(out):
    link = REPO / 'client/out'
    if link.is_junction():  # another bundle or data root: re-point; the old target keeps its data
        if link.resolve() == out.resolve():
            return
        print('client/out re-pointed from', link.resolve(), flush=True)
        os.rmdir(link)  # the junction only
    else:
        assert not link.exists(), 'STOP client/out is a real directory; rename or remove it once (play keeps its data on E:)'
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(out)], check=True, capture_output=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--bundle', help='engine bundle tag in E:\\civ5-bundles (default: the highest clNN)')
    parser.add_argument('--data', type=Path, default=Path('E:/civ5-play'), help='data root on E: (default E:\\civ5-play)')
    parser.add_argument('--mode', choices=('game', 'measure'), default='game')
    parser.add_argument('--memory-cap-mb', type=int, default=8192, help='client process memory cap (decision 166)')
    args = parser.parse_args()
    started = time.time()
    tag = args.bundle or latest_bundle()
    bundle = BUNDLES / tag
    root = (args.data / tag).resolve()
    assert root.drive.upper() == 'E:', 'data root belongs on E: (decision 99)'
    out = root / 'out'
    print('bundle  ', bundle, flush=True)
    print('data    ', root, flush=True)
    print('saves   ', SAVES, '(newest manual save; first launch seeds it from the owner save copy)', flush=True)
    print('mode    ', args.mode, '| memory cap', args.memory_cap_mb, 'MB', flush=True)
    print('verified', verify(bundle), 'files of', bundle / 'SHA256SUMS', flush=True)
    junction(out)
    # Read by sv_gate/c5h_prepare/c7d_fonts at import, so set before importing them.
    os.environ.update(CIV5_PLAY_ROOT=str(root), CIV5_C5H_BUNDLE=tag, CIV5_PRIVATE_SAVES=str(SAVES),
                      CIV5_CLIENT_MEMORY_CAP_MB=str(args.memory_cap_mb))
    sys.path[:0] = [str(REPO / 'client/tools'), str(REPO)]
    from asset_inventory import GAME, MODS
    from host import memory_gate
    from sv_gate import disk_gate
    from sv_storage import copy_file, prepare_run, write

    log = root / ('play-' + time.strftime('%Y%m%d-%H%M%S') + '.log')
    tools = REPO / 'client/tools'

    def step(name, argv, cwd=REPO, allowed=(0,)):
        print('>', name, flush=True)
        with log.open('a', encoding='utf-8') as stream:
            stream.write('\n> ' + name + ': ' + ' '.join(map(str, argv)) + '\n')
            stream.flush()
            began = time.time()
            result = subprocess.run(list(map(str, argv)), cwd=cwd, stdout=stream, stderr=subprocess.STDOUT)
            stream.write('< %s exit %d, %.0f s\n' % (name, result.returncode, time.time() - began))
        assert result.returncode in allowed, name + ' failed (exit %d); see %s' % (result.returncode, log)
        return result.returncode

    if not (out / ('c5h-preparation-' + tag + '.json')).exists():  # c4p_paks keeps one receipt per root
        step('prepare ' + tag, [sys.executable, '-B', tools / 'c5h_prepare.py'])
    if not (out / 'client.exe').exists():
        step('build client', [sys.executable, '-B', REPO / 'client/build.py', '--lua-dir', out / 'core'])

    def client(name, extra, profile_name):
        run, run_out, profile = prepare_run(name, profile_name)
        for item in ('client.exe', 'r1_lua.dll', 'build.json'):
            copy_file(out / item, run_out / item)
        camera = run_out / 'camera.json'
        copy_file(out / 'sv-camera.json', camera)
        (run_out / 'run').mkdir()
        disk_gate('core')  # decision 99 disk + one native core at a time (waits, never ends another process)
        memory_gate.disk_wait('play ' + name, out / 'disk-gates.jsonl')
        memory_gate.wait('play ' + name, out / 'memory-gates.jsonl')
        env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')
        command = [run_out / 'client.exe', '--m2', '--profile', run_out / profile_name, '--install', GAME, '--mods', MODS,
                   '--physical', '3834x2120', '--save', profile['core']['save']['path'], '--core-output', run_out / 'run',
                   '--sv-camera', camera] + extra
        os.environ.update(env)
        code = step('client ' + name, command, cwd=run, allowed=(0, 2))
        write(out / ('play-' + name + '.json'), dict(command=list(map(str, command)), cwd=str(run), exit=code,
                                                     seconds_from_command=time.time() - started))
        return run_out, code

    # Decision 99: a run is ~1.2 GB; keep the newest KEEP runs of this root (only play's own run directories).
    links = sorted((p for p in (out / 'core/runs').glob('*-20*') if p.is_junction() and p.resolve().is_relative_to(root / 'runs')),
                   key=lambda p: p.name.split('-', 1)[1])
    for link in links[:max(0, len(links) - KEEP)]:
        target = link.resolve()
        os.rmdir(link)  # the junction only
        shutil.rmtree(target)
        print('removed old run', target, flush=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    if args.mode == 'measure':
        run_out, code = client('measure-' + stamp, ['--m2-resume', '--m3'], 'm2-profile.json')
    else:
        if not any((SAVES / 'manual').glob('*.c5rt')):
            client('seed-' + stamp, ['--sv', '--sv-loaded', '--m4', 'save'], 'sv-profile.json')
        run_out, code = client('game-' + stamp, ['--sv', '--sv-loaded', '--m4', 'fresh'], 'sv-profile.json')
    frames = sorted(run_out.glob('m4-frame-*.png')) + sorted(run_out.glob('m3-frame-*.png'))
    print('exit %d after %.0f s; %d frames in %s; log %s' % (code, time.time() - started, len(frames), run_out, log), flush=True)
    if args.mode == 'game':  # the client exits 2 after a completed M4 scenario too; its UI receipt carries the result
        receipt = run_out / 'm4-ui.json'
        ui = (json.loads(receipt.read_text(encoding='utf-8')) if receipt.exists()
              else dict(status='FAIL', error='no %s (client exit %d)' % (receipt, code)))
        print('LoadMenu -> save -> world:', ui.get('status'), ui.get('error') or '', flush=True)
        return 0 if ui.get('status') == 'PASS' else 1
    return code


if __name__ == '__main__':
    sys.exit(main())
