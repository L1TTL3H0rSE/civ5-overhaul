"""Deploy the qualified CL4 bundle and reuse the existing M1/M2 source loaders."""
import json
from pathlib import Path
import shutil

import c4b_profile as m2
from sv_gate import disk_gate

LUA = '71bec27634187bc4ae754d79f3f2091a537496bee293b40c7a0b70a13162fbc2'


def deploy():
    evidence = json.loads((m2.REPO / 'stand/evidence/cl4-core-bridges.json').read_text())
    source = m2.REPO.parent / 'civ5-cl4/host/work/cl4/qualified-bin-4'
    target = m2.OUT / 'core'
    target.mkdir(parents=True, exist_ok=True)
    expected = {Path(r['path']).name: r['sha256'] for r in evidence['binaries']}
    assert expected['r1_lua.dll'] == LUA and m2.identity(source / 'r1_lua.dll')['sha256'] == LUA, 'STOP: CL4 Lua differs'
    inputs = [(source / n, expected.get(n)) for n in (
        'civ5core64.dll', 'civ5core64.lib', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'r1_sqlite.dll', 'zlib1.dll')]
    build = m2.REPO.parent / 'civ5-cl4/host/out/x64-43'
    assert m2.identity(build / 'r1_lua.dll')['sha256'] == LUA, 'CL4 import library build identity differs'
    inputs += [(build / n, None) for n in ('r1_lua.lib', 'host-amd64.manifest')]
    inputs += [(Path(r['copy']['path']), r['copy']['sha256']) for r in evidence['inputs']
               if Path(r['copy']['path']).name in ('modded.db', 'localization.db')]
    inputs += [(source.parent / 'resume/final/probe-a/mods.json', None),
        (m2.REPO.parent / 'civ5/host/work/pipeline/CL0/game-session/AutoSave_Post_0128 BC-0800.Civ5Save',
         '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff')]
    records = []
    for path, digest in inputs:
        before = m2.identity(path)
        if digest and before['sha256'] != digest:
            raise ValueError('CL4 identity mismatch; stop: ' + str(path))
        copy = target / ('probe-mods.json' if path.name == 'mods.json' else path.name)
        if copy.exists() and m2.identity(copy)['sha256'] != before['sha256']:
            raise ValueError('retained private copy differs; stop: ' + str(copy))
        if not copy.exists():
            if before['bytes'] >= 1 << 20:
                disk_gate('CL4 copy ' + path.name)
            shutil.copy2(path, copy)
        assert m2.identity(copy)['sha256'] == before['sha256'] and m2.identity(path) == before
        records.append(dict(source=before, copy=m2.identity(copy)))
    m2.write(m2.OUT / 'm2-deployment.json', records)
    return target


def main():
    disk_gate('CL4 profile and input copies')
    m2.deploy = deploy
    m2.freeze()
    profile = json.loads((m2.OUT / 'm2-profile.json').read_text())
    profile['core']['abi'] = 'CL4 qualified-bin-4; opt-in UI enabled before callback drain'
    profile['database']['role'] = 'CL4 owner-load DATA copy'
    m2.write(m2.OUT / 'm2-profile.json', profile)
    # Keep C6b's explicit resume choices/camera provenance; only the shared core changes.
    previous = json.loads((m2.REPO.parent / 'civ5-c6b/client/out/sv-profile.json').read_text())
    profile['schema'] = 'C4d-CL4-SV-profile-1'
    for key in ('sv', 'sv_resume_choices', 'sv_assets', 'sv_source_profile_sha256'):
        profile[key] = previous[key]
    m2.write(m2.OUT / 'sv-profile.json', profile)
    camera = m2.REPO.parent / 'civ5-c6b/client/out/sv-camera.json'
    shutil.copy2(camera, m2.OUT / 'sv-camera.json')
    m2.write(m2.OUT / 'm2-sv-inputs.json', dict(profile=m2.identity(m2.REPO.parent / 'civ5-c6b/client/out/sv-profile.json'),
        camera_source=m2.identity(camera), camera_copy=m2.identity(m2.OUT / 'sv-camera.json')))


if __name__ == '__main__':
    main()
