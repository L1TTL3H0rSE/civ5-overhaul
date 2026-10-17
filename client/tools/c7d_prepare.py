"""Prepare private CL10 client inputs, preserving source identities and owner DATA."""
import json
from pathlib import Path
import subprocess
import sys

from asset_inventory import Corpus, MODS
from c4b_profile import OUT, REPO, identity, write
from sv_gate import disk_gate
from sv_storage import copy_file, relocate
from c7d_packages import augment

BUNDLE = Path('E:/civ5-cl10-20261016/host-out/cl10')
SOURCE = Path('E:/civ5-cl10-20261016/client-runtime/client/out')
OLD = Path('C:/Dev/_Personal/_Mods/civ5-cl10/client/out')


def main():
    assert REPO.name == 'civ5-c7d' and OUT.resolve().drive.upper() == 'E:'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C7d'
    disk_gate('C7d immutable CL10 deployment')
    evidence = json.loads((REPO / 'stand/evidence/cl10-pending-reads.json').read_text())
    profile = json.loads((SOURCE / 'm2-profile.json').read_text())
    expected = {Path(r['path']).name: r['sha256'] for r in evidence['binaries']}
    expected.update({n: r['sha256'] for n, r in profile['core']['bundle_files'].items() if n not in expected})
    # Check the complete bundle before making any deployment copy.
    for name, digest in expected.items():
        assert identity(BUNDLE / name)['sha256'] == digest, 'STOP CL10 bundle mismatch: ' + name
    records = []

    def copy(source, target, digest=None):
        before = identity(source)
        assert digest is None or before['sha256'] == digest, 'STOP input mismatch: ' + str(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert identity(target)['sha256'] == before['sha256'], 'existing copy differs: ' + str(target)
        else:
            copy_file(source, target)
        assert identity(source) == before and identity(target)['sha256'] == before['sha256']
        records.append(dict(source=before, copy=identity(target)))

    private = Path('E:/civ5-c7d-20261016/saves')
    for name in ('manual', 'quick', 'auto', 'imports'):
        (private / name).mkdir(parents=True, exist_ok=True)
    for name, digest in expected.items():
        copy(BUNDLE / name, OUT / 'core' / name, digest)
    for folder in ('data', 'userdata', 'core/userdata'):
        for path in sorted((SOURCE / folder).glob('*.db')):
            copy(path, OUT / folder / path.name)
    for key in ('database', 'localization', 'registry_identity'):
        row = profile['core'][key]
        copy(SOURCE / 'core' / Path(row['path']).name, OUT / 'core' / Path(row['path']).name, row['sha256'])
    for row in (profile['m2_mod_registry']['persisted_input'], profile['m2_mod_registry']['session']):
        copy(SOURCE / 'core' / Path(row['path']).name, OUT / 'core' / Path(row['path']).name, row['sha256'])
    save = 'AutoSave_Post_0128 BC-0800.Civ5Save'
    copy(REPO.parent / 'civ5/host/work/pipeline/CL0/game-session' / save, OUT / 'core' / save,
         '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff')
    copy(OUT / 'core' / save, private / 'imports' / save, '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff')
    corpus = Corpus({'user': MODS.parent})
    settings = MODS.parent / 'UserSettings.ini'
    data = corpus.read(settings)
    target = OUT / 'core/UserSettings.ini'
    if target.exists():
        assert target.read_bytes() == data
    else:
        target.write_bytes(data)
    corpus.check_unchanged()
    records.append(dict(source=identity(settings), copy=identity(target), loader='Corpus'))
    copy(SOURCE / 'm2-source-freeze.json', OUT / 'm2-source-freeze.json')
    profiles = []
    for name in ('c3c-profile.json', 'm2-profile.json'):
        before = identity(SOURCE / name)
        item = relocate(relocate(json.loads((SOURCE / name).read_text()), OLD, OUT), SOURCE, OUT)
        if 'core' in item:
            item['private_saves'] = dict(root=str(private), list_profile='private-dense-v1', interval=2, keep=20)
            augment(item)
            item['core']['abi'] = 'CL10 final 2f251e2abc2d8309; CL9 tutorial configured before load'
            item['core']['bundle_files'] = {n: identity(OUT / 'core' / n) for n in expected}
            item['core']['tutorial_settings'] = identity(target)
        # Native writers reject reparse points; prepare_run relocates this prefix to a physical E: cwd.
        item = relocate(item, OUT.resolve(), OUT)
        write(OUT / name, item)
        profiles.append(dict(source=before, copy=identity(OUT / name)))
        assert identity(SOURCE / name) == before
    item['sv'] = True
    item['sv_assets'] = str(REPO / 'client/spec/sv-assets.json')
    write(OUT / 'sv-profile.json', item)
    previous = json.loads((REPO / 'stand/evidence/c4t-m2.json').read_text())
    camera = previous['strategic_capture']['camera']
    for name in ('sv-camera.json', 'sv-c4f-camera.json'):
        write(OUT / name, camera)
    write(OUT / 'm2-deployment.json', records)
    write(OUT / 'c7d-preparation.json', dict(profiles=profiles, copies=records,
        source='Preserved CL10 runtime. C4t output was deleted. No historical input or pin replaced.',
        bundle=identity(REPO / 'stand/evidence/cl10-pending-reads.json')))
    for options in ([], ['--mongol-tail']):
        subprocess.run([sys.executable, '-B', str(REPO / 'client/tools/c4p_paks.py'), *options], cwd=REPO, check=True)
    print('PASS verified CL10 bundle, same-bundle Lua import, private DATA/save/settings copies and C5f Pak installation order')


if __name__ == '__main__':
    main()
