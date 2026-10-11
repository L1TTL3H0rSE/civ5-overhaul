"""Reuse C4b's accepted M1 DATA copies after live cache drift; never repin vectors."""
import json
import shutil

from c4b_profile import identity, write, OUT, REPO
from sv_gate import disk_gate


def main():
    disk_gate('preserved M1 input copies')
    source = REPO.parent / 'civ5-c4b/client/out'
    profile = json.loads((source / 'c3c-profile.json').read_text())
    records = []
    for folder in ('data', 'userdata'):
        (OUT / folder).mkdir(exist_ok=True)
        for path in (source / folder).glob('*.db'):
            before = identity(path)
            target = OUT / folder / path.name
            if target.exists() and identity(target)['sha256'] != before['sha256']:
                archive = OUT / 'sv-live-data'
                archive.mkdir(exist_ok=True)
                shutil.copy2(target, archive / (target.stem + '-' + identity(target)['sha256'][:12] + '.db'))
            shutil.copy2(path, target)
            assert identity(target)['sha256'] == before['sha256'] and identity(path) == before
            records.append(dict(source=before, copy=identity(target)))
    def remap(value):
        if isinstance(value, dict):
            return {k: remap(v) for k, v in value.items()}
        if isinstance(value, list):
            return [remap(v) for v in value]
        if isinstance(value, str):
            return value.replace(str(source), str(OUT))
        return value
    live = OUT / 'c3c-profile.json'
    if live.exists():
        shutil.copy2(live, OUT / ('sv-previous-m1-profile-' + identity(live)['sha256'][:12] + '.json'))
    write(live, remap(profile))
    write(OUT / 'sv-m1-inputs.json', dict(source_profile=identity(source / 'c3c-profile.json'),
                                       profile=identity(live), copies=records))


if __name__ == '__main__':
    main()
