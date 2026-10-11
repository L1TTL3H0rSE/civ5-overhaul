"""Copy the accepted C6b inputs, never refresh DATA or a core pin from live state."""
import json
from pathlib import Path
import shutil

from c4b_profile import identity, OUT, REPO, write
from sv_gate import disk_gate
from sv_storage import relocate


def main():
    OUT.mkdir(exist_ok=True)
    disk_gate('C6d private accepted-input copies')
    source = REPO.parent / 'civ5-c6b/client/out'
    evidence = json.loads((REPO / 'stand/evidence/c6b-strategic-view.json').read_text())
    records = []

    def copy(path):
        before = identity(path)
        target = OUT / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert identity(target)['sha256'] == before['sha256'], 'retain differing private copy'
        else:
            if before['bytes'] >= 1024**2:
                disk_gate('copy ' + path.name)
            shutil.copy2(path, target)
        assert identity(path) == before and identity(target)['sha256'] == before['sha256']
        records.append(dict(source=before, copy=identity(target)))

    for entry in evidence['deployment']:
        path = Path(entry['copy']['path'])
        assert identity(path) == entry['copy'], 'accepted C6b input drift'
        copy(path)
    for folder in ('data', 'userdata', 'core/userdata'):
        for path in (source / folder).glob('*.db'):
            copy(path)
    for name in ('mods-input.db', 'session-mods.db'):
        copy(source / 'core' / name)
    for name in ('c3c-profile.json', 'sv-profile.json', 'm2-profile.json',
                 'm2-source-freeze.json', 'm2-deployment.json', 'sv-deployment.json'):
        doc = json.loads((source / name).read_text())
        write(OUT / name, relocate(doc, source, OUT))
    assert identity(OUT / 'core/r1_lua.dll')['sha256'] == 'b40e1ed6b8f03a4e461dfd27cb33439341620ec6b6e1bbd3aa89c73b78b6a11f'
    write(OUT / 'sv-c6d-inputs.json', records)
    camera = dict(evidence['camera'], name='C6c-declared-C6b-camera-v1',
                  label='declared test camera', phaseU=0, overlay='normal', grid=False,
                  target=dict(format='RGBA8 UNORM', samples=1))
    write(OUT / 'sv-camera.json', camera)
    print('C6d accepted input copies:', len(records))


if __name__ == '__main__':
    main()
