"""Capture the final own C3e P2 frame with the explicitly named runtime profile."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

from asset_inventory import GAME, MODS


def main():
    repo = Path(__file__).resolve().parents[2]
    out = repo / 'client/out'
    destination = out / 'c3e/step8'
    destination.mkdir(parents=True, exist_ok=True)
    executable, profile = out / 'client.exe', out / 'c3c-profile.json'
    command = [str(executable), '--install', str(GAME), '--mods', str(MODS),
               '--profile', str(profile), '--physical', '3834x2120', '--m1',
               '--screenshot', str(destination / 'menu.png')]
    record = dict(command=command, executable_sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
                  profile_sha256=hashlib.sha256(profile.read_bytes()).hexdigest(), started=time.time())
    with (destination / 'm1.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(command, cwd=repo, stdout=log, stderr=subprocess.STDOUT)
    record.update(exit=result.returncode, seconds=time.time() - record['started'])
    (destination / 'm1-command.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    if result.returncode not in (0, 2):
        raise RuntimeError('capture failed; previous outputs are not current evidence')
    archive = destination / 'closure'
    archive.mkdir(exist_ok=True)
    for path in out.glob('m1-*.json'):
        if path.stat().st_mtime >= record['started']:
            shutil.copy2(path, archive / path.name)
    print(json.dumps(record))


if __name__ == '__main__':
    main()
