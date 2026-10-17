"""Deploy recovered CL11 DLLs and verified C7d input profiles into private E:."""
import json
from pathlib import Path
import subprocess

from c4b_profile import OUT, REPO, identity
from sv_gate import disk_gate
from sv_storage import copy_file, relocate, write

BUNDLE = Path('E:/civ5-bundles/cl11')
SOURCE = Path('E:/civ5-c7d-20261016/client-out')
OLD = Path('C:/Dev/_Personal/_Mods/civ5-c7d/client/out')
STORAGE = Path('E:/civ5-c5g-20261017')
EXPECTED = {
    'civ5core64.dll': '3a9e5ccb8f015ae6566b0ff26b51d547dc7a6d75aaaf0c9e680b053c7b451800',
    'CvGameCore_Expansion2.dll': 'f57f1ae7f979ba578083c38d6333c7a45b11f81a4ed9e9235854c35b9fb1e9e3',
    'r1_lua.dll': 'a97cb9f7047db619edc27d63360438b8f4dbd44a9930d7c17b3bf3e158ce288b',
    'r1_sqlite.dll': '8c0e4040704ef0b9d324094d22238c9bb2cf5cc816b0d7cc8d5bb1f695a14d65',
    'zlib1.dll': 'cb7ab3788d10940df874acd97b1821bbb5ee4a91f3eec11982bb5bf7a3c96443',
}


def main():
    assert REPO.name == 'civ5-c5g' and OUT.resolve() == STORAGE / 'out'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C5g'
    disk_gate('C5g immutable CL11 deployment')
    sums = {line.split('*')[1]: line.split()[0] for line in (BUNDLE / 'SHA256SUMS').read_text().splitlines()}
    assert sums == EXPECTED, 'STOP CL11 SHA256SUMS differs from handoff'
    for name, digest in EXPECTED.items():
        assert identity(BUNDLE / name)['sha256'] == digest, 'STOP CL11 mismatch: ' + name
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

    profile = json.loads((SOURCE / 'm2-profile.json').read_text())
    for name, digest in EXPECTED.items():
        copy(BUNDLE / name, OUT / 'core' / name, digest)
    # CL11 preserves the same Lua binary; its matching retained import library is unchanged.
    assert profile['core']['bundle_files']['r1_lua.dll']['sha256'] == EXPECTED['r1_lua.dll']
    copy(SOURCE / 'core/r1_lua.lib', OUT / 'core/r1_lua.lib',
         profile['core']['bundle_files']['r1_lua.lib']['sha256'])
    for folder in ('data', 'userdata', 'core/userdata'):
        for path in sorted((SOURCE / folder).glob('*.db')):
            copy(path, OUT / folder / path.name)
    for row in [profile['core'][k] for k in ('database', 'localization', 'registry_identity', 'tutorial_settings')] + [
            profile['m2_mod_registry'][k] for k in ('persisted_input', 'session')]:
        name = Path(row['path']).name
        copy(SOURCE / 'core' / name, OUT / 'core' / name, row['sha256'])
    save = 'AutoSave_Post_0128 BC-0800.Civ5Save'
    digest = '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'
    copy(REPO.parent / 'civ5/host/work/pipeline/CL0/game-session' / save, OUT / 'core' / save, digest)
    private = STORAGE / 'saves'
    for name in ('manual', 'quick', 'auto', 'imports'):
        (private / name).mkdir(parents=True, exist_ok=True)
    copy(OUT / 'core' / save, private / 'imports' / save, digest)
    for name in ('m2-source-freeze.json', 'sv-camera.json', 'sv-c4f-camera.json'):
        copy(SOURCE / name, OUT / name)
    profiles = []
    for name in ('c3c-profile.json', 'm2-profile.json', 'sv-profile.json'):
        before = identity(SOURCE / name)
        item = relocate(relocate(json.loads((SOURCE / name).read_text()), OLD, OUT), SOURCE, OUT)
        item = relocate(item, Path('E:/civ5-c7d-20261016/saves'), private)
        if 'core' in item:
            item['core']['abi'] = 'CL11 recovered DLL bundle; CL9/CL10 installers before contexts'
            item['core']['bundle_files'] = {n: identity(OUT / 'core' / n) for n in EXPECTED}
            assert Path(item['private_saves']['root']) == private
        if 'sv_assets' in item:
            item['sv_assets'] = str(REPO / 'client/spec/sv-assets.json')
        write(OUT / name, relocate(item, OUT.resolve(), OUT))
        profiles.append(dict(source=before, copy=identity(OUT / name)))
        assert identity(SOURCE / name) == before
    write(OUT / 'm2-deployment.json', records)
    write(OUT / 'c5g-preparation.json', dict(profiles=profiles, copies=records,
        standalone_host='AVAILABLE' if (BUNDLE / 'civ5host64.exe').exists() else 'NOT RUN: CL11 exe absent',
        source='Final C7d profiles retain C5f Pak order and byte-identical x2 font tier; new private save root.',
        sums=identity(BUNDLE / 'SHA256SUMS')))
    print('PASS verified CL11, matching Lua import, copied owner save, C7d profiles/private root')


if __name__ == '__main__':
    main()
