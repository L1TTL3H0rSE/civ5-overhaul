"""Hash-preserve C4i DATA and profiles; deploy only the pinned CL6 bundle."""
import json
from pathlib import Path
import subprocess

from c4b_profile import OUT, REPO, identity, write
from c4i_prepare import BUNDLE, SAVE, SAVE_SHA
from sv_gate import disk_gate
from sv_storage import copy_file, relocate

SOURCE = REPO.parent / 'civ5-c4i/client/out'


def main():
    assert REPO.name == 'civ5-c5b'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C5b'
    OUT.mkdir(exist_ok=True)
    disk_gate('C5b immutable deployment')
    evidence = json.loads((REPO / 'stand/evidence/cl6-hud-providers.json').read_text())
    expected = {Path(r['path']).name: r['sha256'] for r in evidence['binaries']}
    names = ['civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'r1_sqlite.dll',
             'zlib1.dll', 'r1_lua.lib', 'civ5core64.lib', 'host-amd64.manifest']
    bundle = {n: identity(BUNDLE / n) for n in names}
    for name in ('civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll'):
        assert bundle[name]['sha256'] == expected[name], 'STOP: CL6 hash mismatch: ' + name
    old_import = identity(SOURCE / 'core/r1_lua.lib')
    assert old_import['sha256'] == bundle['r1_lua.lib']['sha256']
    records = []

    def copy(source, target, digest=None):
        before = identity(source)
        assert digest is None or before['sha256'] == digest, 'input hash mismatch: ' + str(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert identity(target)['sha256'] == before['sha256'], 'existing copy differs: ' + str(target)
        else:
            copy_file(source, target)
        after = identity(target)
        assert after['sha256'] == before['sha256'] and identity(source) == before
        records.append(dict(source=before, copy=after))

    for name in names:
        copy(BUNDLE / name, OUT / 'core' / name, bundle[name]['sha256'])
    for folder in ('data', 'userdata', 'core/userdata'):
        for path in sorted((SOURCE / folder).glob('*.db')):
            copy(path, OUT / folder / path.name)
    source_profile = json.loads((SOURCE / 'm2-profile.json').read_text())
    for key in ('database', 'localization', 'registry_identity'):
        row = source_profile['core'][key]
        copy(Path(row['path']), OUT / 'core' / Path(row['path']).name, row['sha256'])
    for name in ('mods-input.db', 'session-mods.db'):
        row = source_profile['m2_mod_registry']['persisted_input' if name == 'mods-input.db' else 'session']
        copy(SOURCE / 'core' / name, OUT / 'core' / name, row['sha256'])
    copy(REPO.parent / 'civ5/host/work/pipeline/CL0/game-session' / SAVE, OUT / 'core' / SAVE, SAVE_SHA)
    for name in ('m2-source-freeze.json', 'sv-camera.json', 'sv-c4f-camera.json'):
        copy(SOURCE / name, OUT / name)
    profiles = []
    for name in ('c3c-profile.json', 'm2-profile.json', 'sv-profile.json'):
        before = identity(SOURCE / name)
        source = json.loads((SOURCE / name).read_text())
        profile = relocate(source, SOURCE, OUT)
        if 'core' in profile:
            profile['core']['bundle_files'] = {n: identity(OUT / 'core' / n) for n in names}
            for key in ('database', 'localization', 'registry_identity', 'save'):
                row = profile['core'][key]
                assert identity(Path(row['path']))['sha256'] == row['sha256']
        write(OUT / name, profile)
        assert identity(SOURCE / name) == before
        profiles.append(dict(source=before, copy=identity(OUT / name)))
    write(OUT / 'm2-deployment.json', records)
    write(OUT / 'c5b-preparation.json', dict(profiles=profiles, copies=records,
        inherited_evidence=identity(REPO / 'stand/evidence/c4i-m2.json'),
        boundary='Preserved C4i sources, nine-mod profile and loaded DB. No VFS/source winner changes.'))
    assert {n: identity(BUNDLE / n) for n in names} == bundle
    print('PASS CL6 hashes, same-bundle Lua import, protected save and C4i DATA/profile copies')


if __name__ == '__main__':
    assert relocate({'p': [str(SOURCE / 'core/a'), 'same']}, SOURCE, OUT) == {'p': [str(OUT / 'core/a'), 'same']}
    main()
