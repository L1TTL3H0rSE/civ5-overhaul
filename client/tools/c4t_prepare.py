"""Recover private C4t inputs after cleanup, with CL8 identities fixed by C4r/C5d receipts."""
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity, write
from c5d_prepare import BUNDLE
from sv_storage import copy_file, relocate


def main():
    assert REPO.name == 'civ5-c4t' and OUT.resolve().drive.upper() == 'E:'
    source = REPO.parent / 'civ5-cl10/client/out'
    old = json.loads((REPO / 'stand/evidence/c4r-m2.json').read_text())
    expected = {Path(r['copy']['path']).name: r['copy']['sha256'] for r in old['prepared_inputs']['copies']}
    records = []

    def copy(path, target, digest=None):
        before = identity(path)
        assert digest is None or before['sha256'] == digest, 'STOP input mismatch: ' + str(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert identity(target)['sha256'] == before['sha256']
        else:
            copy_file(path, target)
        assert identity(path) == before and identity(target)['sha256'] == before['sha256']
        records.append(dict(source=before, copy=identity(target),
            c4r_hash_match=before['sha256'] == expected.get(target.name)))

    names = ['civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'r1_sqlite.dll',
             'zlib1.dll', 'r1_lua.lib', 'civ5core64.lib', 'host-amd64.manifest']
    for name in names:
        assert identity(BUNDLE / name)['sha256'] == expected[name], 'STOP CL8 bundle mismatch: ' + name
    for name in names:
        copy(BUNDLE / name, OUT / 'core' / name, expected[name])
    for folder in ('data', 'userdata', 'core/userdata'):
        for path in sorted((source / folder).glob('*.db')):
            copy(path, OUT / folder / path.name)
    for name in ('modded.db', 'localization.db'):
        copy(Path('D:/civ5-c5d-20261015/reference-inputs') / name, OUT / 'core' / name, expected[name])
    for name in ('mods-input.db', 'session-mods.db'):
        copy(source / 'core' / name, OUT / 'core' / name)
    name = 'AutoSave_Post_0128 BC-0800.Civ5Save'
    copy(REPO.parent / 'civ5/host/work/pipeline/CL0/game-session' / name, OUT / 'core' / name, expected[name])
    # The preserved registry differs only in newline spelling. Require the old full hash.
    registry = (source / 'core/probe-mods.json').read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    import hashlib
    assert hashlib.sha256(registry).hexdigest() == expected['probe-mods.json']
    (OUT / 'core/probe-mods.json').write_bytes(registry)
    copy(source / 'm2-source-freeze.json', OUT / 'm2-source-freeze.json')
    profiles = []
    for name in ('c3c-profile.json', 'm2-profile.json'):
        before = identity(source / name)
        profile = json.loads((source / name).read_text())
        profile = relocate(relocate(profile, source, OUT), source.resolve(), OUT)
        if 'core' in profile:
            profile['core']['bundle_files'] = {n: identity(OUT / 'core' / n) for n in names}
            for key, filename in (('database', 'modded.db'), ('localization', 'localization.db'),
                                  ('registry_identity', 'probe-mods.json')):
                profile['core'][key] = identity(OUT / 'core' / filename)
            for key in ('database', 'localization'):
                profile[key]['file'] = profile['core'][key]['path']
                profile[key]['sha256'] = profile['core'][key]['sha256']
        # All per-run writable inputs use the workspace prefix consumed by prepare_run.
        profile = relocate(profile, OUT.resolve(), OUT)
        write(OUT / name, profile)
        assert identity(source / name) == before
        profiles.append(dict(source=before, copy=identity(OUT / name)))
    profile['sv'] = True
    profile['sv_assets'] = str(REPO / 'client/spec/sv-assets.json')
    profile['sv_source_profile_sha256'] = identity(OUT / 'm2-profile.json')['sha256']
    write(OUT / 'sv-profile.json', profile)
    for name in ('sv-camera.json', 'sv-c4f-camera.json'):
        write(OUT / name, old['strategic_capture']['world']['camera'])
    write(OUT / 'm2-deployment.json', records)
    write(OUT / 'c4t-preparation.json', dict(profiles=profiles, copies=records,
        registry_recovery='LF to CRLF; exact C4r hash recovered',
        boundary='Deleted C4r/C4p profiles unavailable. Preserved CL10 client DATA/profile relocated; CL8 bundle and C5d gameplay/localization/save restored by original hashes. Registry/userdata drift listed, never repinned. Camera recovered from C4r evidence.'))


if __name__ == '__main__':
    main()
