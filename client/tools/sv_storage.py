"""Private run workspaces, reached through ignored worktree junctions.

Run from the resolved path so the unchanged client/out database guard still
rejects every reparse point on a writable path. Only hashed copies enter it.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess

from c4b_profile import identity, OUT, REPO
from sv_gate import C4P, PLAY, disk_gate

STORAGE = Path(str(OUT) if C4P
               else 'D:/civ5-c6b-20261011-relaunch/runs' if REPO.name == 'civ5-c6b'
               else 'D:/civ5-c4i-20261012/runs' if REPO.name == 'civ5-c4i'
               else 'D:/civ5-c5b-20261012/runs' if REPO.name == 'civ5-c5b'
               else 'D:/civ5-c4m-20261012/runs' if REPO.name == 'civ5-c4m'
               else str(OUT / 'c5d-r3/runs') if REPO.name == 'civ5-c5d'
               else 'D:/' + REPO.name + '-20261011/runs')
C4P_RUNS = Path(os.environ.get('CIV5_CLIENT_RUNS_ROOT', 'E:/civ5-c4p-20261016/runs'))
if C4P:
    assert C4P_RUNS.resolve().drive.upper() in (('D:', 'E:') if PLAY else ('E:',)), 'private runs require the qualified storage drive'


def private_path(path):
    return path.is_relative_to(STORAGE.resolve()) or (C4P and path.is_relative_to(C4P_RUNS))


def write(path, value):
    path = path.resolve()
    assert private_path(path), 'private run evidence only'
    data = json.dumps(value, indent=2) + '\n'
    if len(data.encode('utf-8')) >= 1 << 20:
        disk_gate('write ' + path.name)
    path.write_text(data, encoding='utf-8')


def copy_file(source, target):
    if Path(source).stat().st_size >= 1 << 20:
        disk_gate('copy ' + Path(source).name)
    return shutil.copy2(source, target)


def archive_file(source, target):
    """Hard-link finished private run output; writable inputs still use copies."""
    source, target = Path(source).resolve(), Path(target).resolve()
    if not C4P and REPO.name not in ('civ5-c4m', 'civ5-c5d'):
        return copy_file(source, target)
    assert private_path(source) and private_path(target)
    assert source.is_file() and not target.exists()
    os.link(source, target)
    assert source.samefile(target)


def large_directory(path):
    relative = path.relative_to(OUT)
    assert '..' not in relative.parts and relative.parts, 'private output path required'
    if C4P:
        assert path.resolve().drive.upper() in (('D:', 'E:') if PLAY else ('E:',))
        if OUT == OUT.resolve():
            assert not path.exists(), 'fresh run directory required'
            disk_gate('prepare resolved private run: ' + str(relative))
            path.mkdir(parents=True)
            return path
        target = C4P_RUNS / relative
    else:
        target = STORAGE / relative
    if path.parent.resolve() == target.parent.resolve():
        target = STORAGE / 'isolated' / relative
    assert not path.exists() and not target.exists(), 'fresh run directory required'
    disk_gate('prepare private run: ' + str(relative))
    target.mkdir(parents=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    quote = lambda p: "'" + str(p).replace("'", "''") + "'"
    subprocess.run(['powershell', '-NoProfile', '-Command',
        'New-Item -ItemType Junction -Path ' + quote(path) + ' -Target ' + quote(target) + ' | Out-Null'], check=True)
    assert path.resolve() == target.resolve(), 'junction target mismatch'
    return target.resolve()


def relocate(value, old, new):
    if isinstance(value, dict):
        moved = {relocate(k, old, new): relocate(v, old, new) for k, v in value.items()}
        if len(moved) != len(value):
            raise ValueError("path relocation creates duplicate dictionary keys")
        return moved
    if isinstance(value, list):
        return [relocate(v, old, new) for v in value]
    if isinstance(value, str) and (value == str(old) or value.startswith(str(old) + '\\')):
        return str(new) + value[len(str(old)):]
    return value


def prepare_run(name, profile_name, extra_profiles=()):
    root = large_directory(OUT / 'core/runs' / name)
    out = root / 'client/out'
    out.mkdir(parents=True)
    source_profile = OUT / profile_name
    profiles = {n: json.loads((OUT / n).read_text()) for n in (profile_name, *extra_profiles)}
    profile = profiles[profile_name]
    paths = set()

    def collect(value):
        if isinstance(value, dict):
            for v in value.values(): collect(v)
        elif isinstance(value, list):
            for v in value: collect(v)
        elif isinstance(value, str) and (value == str(OUT) or value.startswith(str(OUT) + '\\')):
            paths.add(Path(value))

    for item in profiles.values():
        collect(item)
    records = []
    for source in sorted(paths):
        target = out / source.relative_to(OUT)
        if source.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            before = identity(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            copy_file(source, target)
            after = identity(target)
            assert before['sha256'] == after['sha256'] and identity(source) == before
            records.append(dict(source=before, copy=after))
    shutil.copytree(REPO / 'client/spec', root / 'client/spec')
    (root / 'client/src').mkdir()
    snapshot = REPO / 'client/src/sv_snapshot.lua'
    shutil.copy2(snapshot, root / 'client/src/sv_snapshot.lua')
    assert identity(snapshot)['sha256'] == identity(root / 'client/src/sv_snapshot.lua')['sha256']
    profile = relocate(profile, OUT, out)
    for n, item in profiles.items():
        write(out / n, relocate(item, OUT, out))
    write(out / 'sv-storage.json', dict(source_profile=identity(source_profile),
        profile=identity(out / profile_name), copies=records, snapshot=identity(snapshot),
        boundary='resolved private cwd; unchanged writable-DB guard; private copies only'))
    return root, out, profile
