"""C5j M3-only iteration run of the current client.exe (no M1/SV gates; never acceptance evidence by itself)."""
import json
import os
from pathlib import Path
import sys
import subprocess
import time

from asset_inventory import GAME, MODS
from c4b_profile import OUT, identity
from c5g_check import usage
from sv_gate import disk_gate
from sv_storage import copy_file, prepare_run, write


def main():
    name = sys.argv[1]
    assert name.replace('-', '').isalnum() and usage() + 2 * 1024**3 < 30 * 1024**3
    root, out, profile = prepare_run(name, 'm2-profile.json')
    for item in ('client.exe', 'r1_lua.dll', 'build.json'):
        copy_file(OUT / item, out / item)
    core = out / 'run'
    core.mkdir()
    save = identity(Path(profile['core']['save']['path']))
    command = [out / 'client.exe', '--m2', '--profile', out / 'm2-profile.json', '--install', GAME, '--mods', MODS,
               '--physical', '3834x2120', '--save', save['path'], '--core-output', core, '--m2-resume', '--m3']
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0', CIV5_STATE_DUMP='1')
    disk_gate('core')
    started = time.time()
    with (out / 'c5j-dev.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(list(map(str, command)), cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
    assert identity(Path(save['path'])) == save, 'input save copy changed'
    receipt = dict(name=name, executable=identity(out / 'client.exe'), exit=result.returncode, seconds=time.time() - started,
                   root=str(root), scope='M3-only iteration run; M1/SV/suites gates are separate')
    report = out / 'm3-ui-run.json'
    if report.exists():
        run = json.loads(report.read_text())
        receipt.update(status=run.get('status'), reason=run.get('reason'), decisions=run.get('decisions_completed'),
                       actions=run.get('actions_completed'), report=identity(report))
    write(OUT / ('c5j-dev-' + name + '.json'), receipt)
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
