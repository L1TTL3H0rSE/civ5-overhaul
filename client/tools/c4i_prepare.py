"""Preserve C4h DATA/profile inputs and deploy the immutable CL6 bundle for C4i."""
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity, write
from sv_gate import disk_gate
from sv_storage import copy_file, relocate

SOURCE = REPO.parent / 'civ5-c4h/client/out'
BUNDLE = Path('D:/civ5-cl6-20261011/out/cl6')
SAVE = 'AutoSave_Post_0128 BC-0800.Civ5Save'
SAVE_SHA = '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'


def main():
    assert REPO.name == 'civ5-c4i', 'C4i worktree only'
    OUT.mkdir(exist_ok=True)
    disk_gate('C4i immutable input deployment')
    evidence = json.loads((REPO / 'stand/evidence/cl6-hud-providers.json').read_text())
    expected = {Path(r['path']).name: r['sha256'] for r in evidence['binaries']}
    names = ['civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'r1_sqlite.dll', 'zlib1.dll',
             'r1_lua.lib', 'civ5core64.lib', 'host-amd64.manifest']
    # Verify the whole DLL set before copying any member; mismatch stops deployment.
    before_bundle = {name: identity(BUNDLE / name) for name in names}
    for name, row in before_bundle.items():
        if name in expected:
            assert row['sha256'] == expected[name], 'STOP: CL6 bundle mismatch: ' + name
    inherited = json.loads((REPO / 'stand/evidence/c4h-m2.json').read_text())
    assert before_bundle['r1_lua.lib']['sha256'] == inherited['lua_import_library']['linked']['sha256']
    records = []

    def copy(source, target, digest=None):
        before = identity(source)
        assert digest is None or before['sha256'] == digest, 'input identity mismatch: ' + str(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert identity(target)['sha256'] == before['sha256'], 'retained copy differs: ' + str(target)
        else:
            copy_file(source, target)
        after = identity(target)
        assert after['sha256'] == before['sha256'] and identity(source) == before
        records.append(dict(source=before, copy=after))

    for name in names:
        copy(BUNDLE / name, OUT / 'core' / name, before_bundle[name]['sha256'])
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
        digest = next((r['sha256'] for r in inherited['artifacts'] if Path(r['path']).name == name), None)
        copy(SOURCE / name, OUT / name, digest)
    profiles = []
    for name in ('c3c-profile.json', 'm2-profile.json', 'sv-profile.json'):
        source = SOURCE / name
        before = identity(source)
        profile = relocate(json.loads(source.read_text()), SOURCE, OUT)
        if 'core' in profile:
            profile['core']['bundle_files'] = {n: identity(OUT / 'core' / n) for n in names}
            profile['core']['abi'] = 'CL6 final 399c2bb6; C4i preserves C4h declared UI source profile'
            for key in ('database', 'localization', 'registry_identity', 'save'):
                old = profile['core'][key]
                actual = identity(Path(old['path']))
                assert actual['sha256'] == old['sha256'] and actual['bytes'] == old['bytes']
        write(OUT / name, profile)
        assert identity(source) == before
        profiles.append(dict(source=before, copy=identity(OUT / name)))
    write(OUT / 'm2-deployment.json', records)
    write(OUT / 'c4i-preparation.json', dict(profiles=profiles, copies=records,
        source_profile='Preserved C4h inputs; only path relocation and CL6 binary identities changed',
        activation_order='CL6-03 UNKNOWN; no new source winner selected'))
    assert {name: identity(BUNDLE / name) for name in names} == before_bundle
    print('PASS: CL6 DLL hashes, matching Lua import library, copied inputs and preserved C4h profiles')


if __name__ == '__main__':
    assert relocate({'x': [str(SOURCE / 'core/a'), 'unchanged']}, SOURCE, OUT) == {
        'x': [str(OUT / 'core/a'), 'unchanged']}
    main()
