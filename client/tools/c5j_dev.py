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


def memory_summary(out):
    """C5w: peak private/commit of the client from its c5w-memory.jsonl; the cap stop (exit 86) with its reason."""
    rows = [json.loads(line) for line in (out / 'c5w-memory.jsonl').read_text().splitlines()] if (out / 'c5w-memory.jsonl').exists() else []
    if not rows:
        return dict(status='NO JOURNAL')
    gate = next((r['gate'] for r in rows if 'gate' in r), None)
    return dict(peak_private_mb=max(r['private_mb'] for r in rows), peak_commit_mb=max(r['peak_commit_mb'] for r in rows),
                cap_mb=next((r['cap_mb'] for r in rows if 'cap_mb' in r), None), samples=len(rows), gate=gate)


def main():
    # C5o: optional profile (e.g. the scale-1 m2-profile-scale1.json) and physical size.
    name = sys.argv[1]
    profile_name = sys.argv[2] if len(sys.argv) > 2 else 'm2-profile.json'
    physical = sys.argv[3] if len(sys.argv) > 3 else '3834x2120'
    assert name.replace('-', '').isalnum() and usage() + 2 * 1024**3 < 30 * 1024**3
    root, out, profile = prepare_run(name, profile_name)
    for item in ('client.exe', 'r1_lua.dll', 'build.json'):
        copy_file(OUT / item, out / item)
    core = out / 'run'
    core.mkdir()
    world = []
    if 'world' in sys.argv[4:]:
        # C5t: the declared C6c test camera with an explicit strategic banner flag (native producer UNKNOWN).
        camera = json.loads((OUT / 'sv-camera.json').read_text())
        camera['show_city_banners'] = True
        write(out / 'c5t-camera.json', camera)
        world = ['--sv-camera', out / 'c5t-camera.json']
    save = identity(Path(profile['core']['save']['path']))
    command = [out / 'client.exe', '--m2', '--profile', out / profile_name, '--install', GAME, '--mods', MODS,
               '--physical', physical, '--save', save['path'], '--core-output', core] + (
               [] if 'hud' in sys.argv[4:] else ['--m2-resume'] if 'resume' in sys.argv[4:] else ['--m2-resume', '--m3'] + world)
    # C5o: 'hud' = T128 HUD frames only (H08); C5s: 'resume' = the static T129 resume (C6y's qualified snapshot, stage 3)
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0', CIV5_STATE_DUMP='1')
    disk_gate('core')
    started = time.time()
    with (out / 'c5j-dev.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(list(map(str, command)), cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
    assert identity(Path(save['path'])) == save, 'input save copy changed'
    receipt = dict(name=name, bundle=os.environ.get('CIV5_C5H_BUNDLE', 'cl23'), executable=identity(out / 'client.exe'), exit=result.returncode, seconds=time.time() - started,
                   root=str(root), scope='M3-only iteration run; M1/SV/suites gates are separate')
    receipt['memory'] = memory_summary(out)
    report = out / 'm3-ui-run.json'
    if report.exists():
        run = json.loads(report.read_text())
        receipt.update(status=run.get('status'), reason=run.get('reason'), decisions=run.get('decisions_completed'),
                       actions=run.get('actions_completed'), report=identity(report))
    write(OUT / ('c5j-dev-' + name + '.json'), receipt)
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
