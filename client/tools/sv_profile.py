"""Freeze CL3 copies for C6b; reuse C4b's unchanged DATA/source qualification."""
import hashlib
import json
from pathlib import Path
import shutil

import c4b_profile as m2
from sv_gate import disk_gate


def deploy():
    evidence = json.loads((m2.REPO / 'stand/evidence/cl3-turn-in-process.json').read_text())
    source = m2.REPO.parent / 'civ5-cl3/host/out/x64-43'
    target = m2.OUT / 'core'
    target.mkdir(parents=True, exist_ok=True)
    expected = {Path(r['path']).name: r['sha256'] for r in evidence['binaries']}
    assert expected['r1_lua.dll'] == 'b40e1ed6b8f03a4e461dfd27cb33439341620ec6b6e1bbd3aa89c73b78b6a11f'
    inputs = [(source / n, expected.get(n)) for n in (
        'civ5core64.dll', 'civ5core64.lib', 'CvGameCore_Expansion2.dll',
        'r1_lua.dll', 'r1_lua.lib', 'r1_sqlite.dll', 'zlib1.dll', 'host-amd64.manifest')]
    inputs += [(Path(r['copy']), r['sha256']) for r in evidence['inputs']
               if Path(r['copy']).name in ('modded.db', 'localization.db')]
    inputs += [(source.parents[1] / 'work/cl3/probe-4-resume/mods.json',
                '681e8818e7473dd22ea81584f67f7472466041780c7bc96fdf017020c3b43577')]
    inputs += [(m2.REPO.parent / 'civ5/host/work/pipeline/CL0/game-session/AutoSave_Post_0128 BC-0800.Civ5Save',
                '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff')]
    records = []
    for path, digest in inputs:
        before = m2.identity(path)
        if digest and before['sha256'] != digest:
            raise ValueError('CL3 identity mismatch; stop: ' + str(path))
        copy = target / ('probe-mods.json' if path.name == 'mods.json' else path.name)
        if copy.exists() and m2.identity(copy)['sha256'] != before['sha256']:
            raise ValueError('retained private copy differs; stop: ' + str(copy))
        if not copy.exists():
            shutil.copy2(path, copy)
        assert m2.identity(copy)['sha256'] == before['sha256'] and m2.identity(path) == before
        records.append(dict(source=before, copy=m2.identity(copy)))
    m2.write(m2.OUT / 'm2-deployment.json', records)
    m2.write(m2.OUT / 'sv-deployment.json', records)
    return target


def main():
    disk_gate('CL3 profile and input copies')
    # C4b's profile creation remains one implementation; this invocation selects CL3.
    m2.deploy = deploy
    m2.freeze()
    profile = json.loads((m2.OUT / 'm2-profile.json').read_text())
    profile['core']['abi'] = 'CL3; header/README unchanged from b798d5e7'
    profile['database']['role'] = 'CL3 owner-load DATA copy'
    m2.write(m2.OUT / 'm2-profile.json', profile)
    profile['schema'] = 'C6b-CL3-profile-1'
    profile['sv'] = True
    evidence = json.loads((m2.REPO / 'stand/evidence/cl3-turn-in-process.json').read_text())
    dialogs = evidence['native']['probe-4-resume']['result']['core']['pending_dialogs']
    profile['sv_resume_choices'] = [dict(diplomacy=d['legal']['diplomacy'],
        choice={k: d['legal']['commands'][0][k] for k in ('type', 'unit', 'x', 'y', 'symbol')},
        provenance='owner instruction: repeat recorded CL3 probe resume; request ID comes from live legal list')
        for d in dialogs]
    assert len(dialogs) == 2
    assets = json.loads((m2.REPO / 'client/spec/sv-assets.json').read_text())
    profile['sv_assets'] = assets
    profile['sv_source_profile_sha256'] = hashlib.sha256((m2.REPO / 'client/spec/sv-source-profile.json').read_bytes()).hexdigest()
    m2.write(m2.OUT / 'sv-profile.json', profile)


if __name__ == '__main__':
    main()
