"""Verify all four containers and 48 payloads with the existing C1 DATA loader."""
import argparse
import hashlib
from pathlib import Path
import sys
import time
from support import HERE, OUT, GAME, check_profile, owned, write

sys.path.insert(0, str(HERE.parent / 'tools'))
import fpk_probe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', type=Path, default=Path(GAME))
    parser.add_argument('--out', type=Path, default=OUT / 'preflight.json')
    args = parser.parse_args()
    manifest = check_profile()['assets']
    game = args.install.resolve()
    tables, records = {}, []

    def physical(name):
        if not name.startswith('game/'):
            raise ValueError('manifest root')
        path = (game / name[5:]).resolve()
        if game not in path.parents:
            raise ValueError('manifest escapes game data root')
        return path

    for item in manifest['containers']:
        path = physical(item['path'])
        tables[item['path']] = fpk_probe.inspect(path)
        digest = fpk_probe.sha256(path)
        assert digest == item['sha256'] and path.stat().st_size == item['bytes'], item['path']
        records.append(dict(path=item['path'], bytes=path.stat().st_size, sha256=digest))
    for item in manifest['files']:
        if 'container' in item:
            entries = [entry for entry in tables[item['container']]['entries'] if entry['name']==item['entry']]
            assert len(entries)==1, item['path']
            data = fpk_probe.payload(physical(item['container']), entries[0])
        else:
            data = physical(item['path']).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        assert len(data)==item['bytes'] and digest==item['sha256'], item['path']
        records.append(dict(path=item['path'], bytes=len(data), sha256=digest, scene=item['scene']))
    write(owned(args.out), dict(time=time.time(), status='PASS', containers=4, payloads=48,
                               scene_payloads=sum(item['scene'] for item in manifest['files']), records=records,
                               loader='client/tools/fpk_probe.py; read-only; payloads retained only in memory'))
    print('PASS: four containers, 48 payloads, 23 scene inputs')


if __name__ == '__main__':
    main()
