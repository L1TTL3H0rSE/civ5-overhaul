"""Rebuild the launch baseline on E:, changing only resource gates for relaunch r2."""
import json
from pathlib import Path
import subprocess
import sys

from c4b_profile import OUT, REPO, identity
from sv_gate import disk_gate
from sv_storage import copy_file, large_directory, write


def main():
    ref = '59047bbddb41cd13b8207860e056a400c972808f'
    disk_gate('C4p baseline sources/build')
    root = large_directory(OUT / 'c4p-r2-baseline-build')
    files = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', ref, '--',
        'client/src', 'client/build.py', 'host/core/civ5core64.h'], cwd=REPO, text=True).splitlines()
    sources = []
    for name in files:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        original = subprocess.check_output(['git', 'show', ref + ':' + name], cwd=REPO)
        target.write_bytes(original)
        sources.append(identity(target))
    # The only baseline source replacement implements the owner's new disk policy.
    copy_file(REPO / 'client/src/sv_gate.cpp', root / 'client/src/sv_gate.cpp')
    (root / 'client/tools').mkdir()
    (root / 'client/out').mkdir()
    copy_file(REPO / 'client/tools/sv_gate.py', root / 'client/tools/sv_gate.py')
    write(OUT / 'c4p-r2-baseline-source.json', dict(ref=ref, original_sources=sources,
        resource_gate=identity(root / 'client/src/sv_gate.cpp')))
    result = subprocess.run([sys.executable, '-B', root / 'client/build.py',
        '--toolchain', REPO.parent / 'civ5/toolchain', '--lua-include',
        REPO.parent / 'civ5/vp-src/ThirdPartyLibs/Lua51/include', '--lua-dir', OUT / 'core'], cwd=root)
    if result.returncode:
        raise SystemExit(result.returncode)
    for name in ('client.exe', 'build.json', 'r1_lua.dll'):
        copy_file(root / 'client/out' / name, OUT / name)
    print('PASS baseline code ' + ref + '; only disk gates adapted; deployment on E:', flush=True)


if __name__ == '__main__':
    main()
