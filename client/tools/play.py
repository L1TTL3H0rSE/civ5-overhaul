"""C5y/C5z: start the client with one command on the latest bundle; play the owner's game in its window.

python client/tools/play.py [--save NAME|PATH.Civ5Save] [--saves DIR] [--bundle clNN] [--data E:\\civ5-play]
                            [--mode game|measure] [--memory-cap-mb 8192]

game (default): the client window opens at the original MainMenu (Single Player -> Load Game -> a save); the world then
         stays under the original HUD until the owner closes the window or uses GameMenu -> Exit. Saving and loading go
         through GameMenu -> SaveMenu / LoadMenu into the private save root (--saves, default DATA\\saves). --save NAME
         loads that published save directly; --save PATH.Civ5Save imports a Civ5 save once and loads it. The first
         preparation adds the owner's private import to Load Game. No frames are written.
measure: the C5u/C5v measurement path (--m2 --m2-resume --m3 --sv-camera) on the owner's save copy (frames, checkpoints).
Everything is written under DATA\\BUNDLE (D: or E:); client/out of this checkout becomes a junction to DATA\\BUNDLE\\out.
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
OWNER_SAVE = 'AutoSave_Post_0128 BC-0800.Civ5Save'  # c5h_prepare imports the owner's save copy (613bc25e...) under this name
KEEP = 2  # finished run directories kept per data root; the new run makes it three


def latest_bundle():
    tags = {}
    for path in BUNDLES.iterdir():
        match = re.fullmatch(r'cl(\d+)(?:-r(\d+))?', path.name)
        if match and (path / 'SHA256SUMS').is_file():
            tags[path.name] = (int(match[1]), int(match[2] or 0))
    assert tags, 'STOP no clNN bundle with SHA256SUMS in ' + str(BUNDLES)
    return max(tags, key=tags.get)


def verify(bundle):
    rows = [line.split(None, 1) for line in (bundle / 'SHA256SUMS').read_text().splitlines() if line.strip()]
    assert rows and all(len(row) == 2 for row in rows), 'STOP empty or malformed ' + str(bundle / 'SHA256SUMS')
    seen = set()
    for digest, name in rows:
        name = name.lstrip('*')
        assert re.fullmatch('[0-9a-f]{64}', digest), 'STOP malformed bundle digest'
        assert name == Path(name).name and name not in seen and ':' not in name, 'STOP unsafe or duplicate bundle filename'
        seen.add(name)
        path = bundle / name
        assert not path.is_symlink() and path.resolve().parent == bundle.resolve(), 'STOP bundle path escape'
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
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
        assert not link.exists(), 'STOP client/out is a real directory; preserve it before choosing a private play data root'
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(out)], check=True, capture_output=True)


def published(saves):
    """Names of the published private saves (manual, quick, auto) in the save root."""
    names = []
    for kind in ('manual', 'quick', 'auto'):
        index = saves / kind / 'list.json'
        if index.is_file():
            names += [row['name'] for row in json.loads(index.read_text(encoding='utf-8'))]
    return names


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--bundle', help='engine bundle tag in E:\\civ5-bundles (default: highest clNN, then highest -rN revision)')
    selection.add_argument('--bundle-dir', type=Path, help='explicit verified bundle directory on D: or E:')
    parser.add_argument('--data', type=Path, default=Path('E:/civ5-play'), help='data root on D: or E: (default E:\\civ5-play)')
    parser.add_argument('--source-runtime', type=Path, help='existing qualified preparation inputs (profiles, frozen sources and databases)')
    parser.add_argument('--owner-save', type=Path, help='existing qualified private T128 import copy for first preparation')
    parser.add_argument('--user-settings', type=Path, help='existing qualified UserSettings.ini copy (read-only)')
    parser.add_argument('--install', type=Path, help='existing game DATA root (read-only)')
    parser.add_argument('--mods', type=Path, help='existing MODS root (read-only)')
    parser.add_argument('--saves', type=Path, help='private save root (default DATA\\saves)')
    parser.add_argument('--save', help='load this save: a published save name, or a path to a .Civ5Save to import')
    parser.add_argument('--mode', choices=('game', 'measure'), default='game')
    parser.add_argument('--play-3d', action='store_true', help='opt in to the client playable 3D world')
    parser.add_argument('--memory-cap-mb', type=int, default=8192, help='client process memory cap (decision 166)')
    args = parser.parse_args(argv)
    if args.play_3d and args.mode != 'game':
        parser.error('--play-3d requires --mode game')
    started = time.time()
    tag = args.bundle_dir.name if args.bundle_dir else args.bundle or latest_bundle()
    assert re.fullmatch(r'cl\d+(?:-[a-z0-9]+)*', tag), 'STOP invalid bundle tag'
    bundle = args.bundle_dir.resolve() if args.bundle_dir else BUNDLES / tag
    assert bundle.resolve().drive.upper() in ('D:', 'E:'), 'bundle belongs on D: or E:'
    root = (args.data / tag).resolve()
    assert root.drive.upper() in ('D:', 'E:'), 'data root belongs on D: or E: (decision 99)'
    saves = (args.saves or args.data / 'saves').resolve()
    assert saves.drive.upper() in ('E:', 'Z:', 'D:') or saves.drive, 'private save root needs a drive'
    for kind in ('manual', 'quick', 'auto', 'imports'):
        (saves / kind).mkdir(parents=True, exist_ok=True)
    out = root / 'out'
    print('bundle  ', bundle, flush=True)
    print('data    ', root, flush=True)
    print('saves   ', saves, flush=True)
    print('mode    ', args.mode, '| memory cap', args.memory_cap_mb, 'MB', flush=True)
    print('verified', verify(bundle), 'files of', bundle / 'SHA256SUMS', flush=True)
    junction(out)
    # Read by sv_gate/c5h_prepare/c7d_fonts at import and by the client (private save root), so set before importing them.
    os.environ.update(CIV5_PLAY_ROOT=str(root), CIV5_C5H_BUNDLE=tag, CIV5_C5H_BUNDLE_DIR=str(bundle.resolve()), CIV5_PRIVATE_SAVES=str(saves),
                      CIV5_CLIENT_MEMORY_CAP_MB=str(args.memory_cap_mb))
    for value, variable in ((args.source_runtime, 'CIV5_C5H_SOURCE_RUNTIME'), (args.owner_save, 'CIV5_C5H_OWNER_SAVE'),
                            (args.user_settings, 'CIV5_C5H_USER_SETTINGS'),
                            (args.install, 'CIV5_GAME_ROOT'), (args.mods, 'CIV5_MODS_ROOT')):
        if value is not None:
            os.environ[variable] = str(value.resolve())
    sys.path[:0] = [str(REPO / 'client/tools'), str(REPO)]
    from asset_inventory import GAME, MODS
    from host import memory_gate
    from sv_gate import disk_gate
    from sv_storage import copy_file, prepare_run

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

    preparation = out / ('c5h-preparation-' + tag + '.json')
    if preparation.exists():
        assert json.loads(preparation.read_text())['sums']['sha256'] == hashlib.sha256((bundle / 'SHA256SUMS').read_bytes()).hexdigest(), \
            'STOP prepared bundle identity changed; use a fresh data root'
    else:  # c4p_paks keeps one receipt per root
        step('prepare ' + tag, [sys.executable, '-B', tools / 'c5h_prepare.py'])
    if not (out / 'client.exe').exists():
        step('build client', [sys.executable, '-B', REPO / 'client/build.py', '--lua-dir', out / 'core'])

    def client(name, extra, profile_name):
        run, run_out, profile = prepare_run(name, profile_name, extra_profiles=('c3c-profile.json',) if args.mode == 'game' else ())
        if 'private_saves' in profile:  # the client accepts only the root it is given (CIV5_PRIVATE_SAVES)
            profile['private_saves']['root'] = str(saves)
            imported = saves / 'imports' / OWNER_SAVE
            profile['private_saves']['imports'] = []
            if imported.exists():
                digest = hashlib.sha256(imported.read_bytes()).hexdigest()
                assert digest == profile['core']['save']['sha256'], 'STOP prepared owner import identity changed'
                profile['private_saves']['imports'].append(dict(path=imported.as_posix(), name=imported.stem, kind='import', sha256=digest))
            (run_out / profile_name).write_text(json.dumps(profile), encoding='utf-8')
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
                   '--sv-camera', camera] + (['--front-profile', run_out / 'c3c-profile.json'] if args.mode == 'game' else []) + extra
        os.environ.update(env)
        code = step('client ' + name, command, cwd=run, allowed=(0, 1, 2))
        print('client exit', code, flush=True)
        return run_out, code

    # Decision 99: a run is ~1.2 GB; keep the newest KEEP runs of this root (only play's own run directories).
    links = sorted((p for p in (out / 'core/runs').glob('*-20*') if p.is_junction() and p.resolve().is_relative_to(root / 'runs')),
                   key=lambda p: p.name.split('-', 1)[1])
    for link in links[:max(0, len(links) - KEEP)]:
        target = link.resolve()
        # Keep immutable identities before retiring this launcher's old private run.
        with (root / 'run-hashes.jsonl').open('a', encoding='utf-8') as ledger:
            for path in sorted(target.rglob('*')):
                if path.is_file():
                    with path.open('rb') as source:
                        digest = hashlib.file_digest(source, 'sha256').hexdigest()
                    ledger.write(json.dumps(dict(path=str(path), size=path.stat().st_size, sha256=digest)) + '\n')
        os.rmdir(link)  # the junction only
        shutil.rmtree(target)
        print('removed old run', target, flush=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    if args.mode == 'measure':
        run_out, code = client('measure-' + stamp, ['--m2-resume', '--m3'], 'm2-profile.json')
        return code
    choice = args.save
    print('load    ', choice or 'original MainMenu -> Single Player -> Load Game', flush=True)
    run_out, code = client('game-' + stamp, ['--m4', 'play'] + (['--play-save', choice] if choice else []) +
                           (['--play-3d'] if args.play_3d else []), 'sv-profile.json')
    journal = run_out / 'c5z-play-journal.jsonl'
    rows = [json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines()] if journal.exists() else []
    turns = [r['turn'] for r in rows if r.get('kind') == 'turn']
    exits = [r['reason'] for r in rows if r.get('kind') == 'exit']
    print('game over after %.0f s: exit %d, turns %s, last exit %s; journal %s; log %s' % (
        time.time() - started, code, turns[:1] + turns[-1:], exits[-1:] or 'none', journal, log), flush=True)
    return code


if __name__ == '__main__':
    sys.exit(main())
