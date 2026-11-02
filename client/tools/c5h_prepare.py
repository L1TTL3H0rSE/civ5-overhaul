"""Deploy the verified CL12 bundle and private C7d-style inputs into the C5h E: storage.

C7d/C5g run storage was removed after their merges; the surviving CL11 client
runtime is the closest hashed input set. The C7d recipe (private saves, DLC
display metadata, tutorial settings, Pak order, x2 font tier) is reapplied here.
"""
import json
import os
from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import sys

from asset_inventory import Corpus, MODS
from c4b_profile import OUT, REPO, identity
from c7d_packages import augment
from sv_gate import disk_gate
from sv_storage import copy_file, relocate, write

TAG = os.environ.get('CIV5_C5H_BUNDLE', 'cl12')
BUNDLE = Path(os.environ.get('CIV5_C5H_BUNDLE_DIR', str(Path('E:/civ5-bundles') / TAG)))
SOURCE = Path(os.environ.get('CIV5_C5H_SOURCE_RUNTIME', 'E:/civ5-cl11-20261016/client-runtime/client/out'))
# Brief prefixes exist for CL12; CL13 is verified against its own SHA256SUMS only.
PREFIXES = {'civ5core64.dll': 'bec12fd3', 'CvGameCore_Expansion2.dll': 'f57f1ae7'} if TAG == 'cl12' else {}
DEPLOY = ('civ5core64.dll', 'civ5core64.lib', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'r1_lua.lib',
          'r1_sqlite.dll', 'zlib1.dll', 'host-amd64.manifest', 'civ5host64.exe')
PLAY = os.environ.get('CIV5_PLAY_ROOT')
SAVE = 'AutoSave_Post_0128 BC-0800.Civ5Save'
SAVE_SHA = '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'
SOURCE_MODS = Path("C:/Users/Maks/Documents/My Games/Sid Meier's Civilization 5/MODS")


def map_source_bindings(profile):
    existing = profile.get('provider_state', {}).get('map_source_bindings', {})
    assert isinstance(existing, dict), 'malformed map bindings'
    bindings = dict(existing)
    for binding in bindings.values():
        target = binding['path']
        assert target.startswith(('game/', 'mods/', 'user/')) and '..' not in target \
            and '\\' not in target and ':' not in target and all(ord(c) >= 32 for c in target) \
            and all(part and not part.endswith(('.', ' ')) for part in target.split('/')), 'invalid map binding DATA target'
        assert set(binding) == {'path', 'bytes', 'sha256'} and type(binding['bytes']) is int \
            and 0 < binding['bytes'] <= 16 * 1024 * 1024 and len(binding['sha256']) == 64 \
            and all(c in '0123456789abcdef' for c in binding['sha256']), 'malformed map binding'
    saved = profile.get('settings', {}).get('UserSettings', {}).get('LastMapScript')
    if not saved or Path(saved).suffix.lower() != '.civ5map':
        return bindings
    relative = Path(saved).relative_to(SOURCE_MODS)
    target = 'mods/' + relative.as_posix()
    assert '..' not in target and ':' not in target and all(ord(c) >= 32 for c in target) \
        and all(part and not part.endswith(('.', ' ')) for part in target.split('/')), 'invalid map binding DATA target'
    assert profile.get('file_availability', {}).get(saved) is True, 'saved map not qualified as available'
    pin = profile.get('data_reads', {}).get(target)
    assert isinstance(pin, (list, tuple)) and len(pin) == 2, 'saved map lacks qualified DATA pin'
    local = MODS / relative
    assert local.resolve().is_relative_to(MODS.resolve()), 'bound map escapes MODS'
    actual = identity(local)
    assert [actual['bytes'], actual['sha256']] == list(pin), 'bound map differs from qualified DATA pin'
    assert 0 < actual['bytes'] <= 16 * 1024 * 1024, 'unsupported bound map size'
    binding = dict(path=target, bytes=actual['bytes'], sha256=actual['sha256'])
    assert saved not in bindings or bindings[saved] == binding, 'conflicting saved map binding'
    bindings[saved] = binding
    return bindings

def relocate_session_registry(profile):
    if MODS.resolve() == SOURCE_MODS.resolve():
        return None
    original = Path(profile['m2_mod_registry']['session']['path'])
    before = identity(original)
    assert before['sha256'] == profile['m2_mod_registry']['session']['sha256'], 'session registry input changed'
    derived = original.with_name(original.stem + '-relocated.db')
    assert not derived.exists(), 'preserve previous relocated session registry'
    copy_file(original, derived)
    with closing(sqlite3.connect(derived)) as db, db:
        rows = db.execute('SELECT f.rowid,f.EvaluatedPath FROM ModFiles f JOIN Mods m '
                          'ON f.ModID=m.ModID AND f.Version=m.Version WHERE m.Activated=1').fetchall()
        changes = []
        for rowid, old in rows:
            relative = Path(old).relative_to(SOURCE_MODS)
            assert '..' not in relative.parts, 'mod path escapes the qualified root'
            target = MODS / relative
            assert target.resolve().is_relative_to(MODS.resolve()), 'mod path escapes the selected DATA copy'
            changes.append((str(target), rowid, old))
        db.executemany('UPDATE ModFiles SET EvaluatedPath=? WHERE rowid=? AND EvaluatedPath=?', changes)
        assert db.total_changes == len(changes), 'session registry relocation row mismatch'
    assert identity(original) == before, 'original session registry changed'
    after = identity(derived)
    profile['m2_mod_registry']['session'] = after
    profile['provider_state']['mods_database'] = str(derived)
    return dict(source=before, derived=after, old_mods=str(SOURCE_MODS), mods=str(MODS),
                active_rows=len(changes), rowids=[row[1] for row in changes],
                scope='Only active ModFiles.EvaluatedPath; original database and inactive rows retained.')


def main():
    if PLAY:  # C5y play.py: any checkout, data root and private-save root given by the launcher
        assert OUT.resolve() == Path(PLAY).resolve() / 'out'
    else:
        from c5g_check import BRANCH, STORAGE
        assert REPO.name in ('civ5-c5h', 'civ5-c5i', 'civ5-c5j', 'civ5-c5k', 'civ5-c5l', 'civ5-c5m', 'civ5-c5n', 'civ5-c5o', 'civ5-c5q', 'civ5-c5r', 'civ5-c5s', 'civ5-c5t', 'civ5-c5u', 'civ5-c5v', 'civ5-c5w', 'civ5-c5x') and OUT.resolve() == STORAGE / 'out'
        assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == BRANCH
    disk_gate('C5h immutable ' + TAG + ' deployment')
    sums = {line.split()[1].lstrip('*'): line.split()[0] for line in (BUNDLE / 'SHA256SUMS').read_text().splitlines() if line.strip()}
    for name, prefix in PREFIXES.items():
        assert sums[name].startswith(prefix), 'STOP CL12 SHA256SUMS differs from brief: ' + name
    for name in DEPLOY:
        assert identity(BUNDLE / name)['sha256'] == sums[name], 'STOP bundle mismatch: ' + name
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
    # Transferred inputs retain their recorded paths and hashes; relocate that original root, not their new storage path.
    source_root = Path(profile['core']['bundle']).parent
    for name in DEPLOY:
        copy(BUNDLE / name, OUT / 'core' / name, sums[name])
    for folder in ('data', 'userdata', 'core/userdata'):
        for path in sorted((SOURCE / folder).glob('*.db')):
            copy(path, OUT / folder / path.name)
    for row in [profile['core'][k] for k in ('database', 'localization', 'registry_identity')] + [
            profile['m2_mod_registry'][k] for k in ('persisted_input', 'session')]:
        copy(SOURCE / 'core' / Path(row['path']).name, OUT / 'core' / Path(row['path']).name, row['sha256'])
    owner_save = Path(os.environ.get('CIV5_C5H_OWNER_SAVE', str(REPO.parent / 'civ5/host/work/pipeline/CL0/game-session' / SAVE)))
    copy(owner_save, OUT / 'core' / SAVE, SAVE_SHA)
    private = Path(os.environ['CIV5_PRIVATE_SAVES']) if PLAY else STORAGE / 'saves'
    for name in ('manual', 'quick', 'auto', 'imports'):
        (private / name).mkdir(parents=True, exist_ok=True)
    copy(OUT / 'core' / SAVE, private / 'imports' / SAVE, SAVE_SHA)
    settings = Path(os.environ.get('CIV5_C5H_USER_SETTINGS', str(MODS.parent / 'UserSettings.ini')))
    corpus = Corpus({'user': settings.parent})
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
    mod_paths = None
    for name in ('c3c-profile.json', 'm2-profile.json'):
        before = identity(SOURCE / name)
        original = json.loads((SOURCE / name).read_text())
        bindings = map_source_bindings(original)
        # Saved identifiers are opaque keys, not filesystem paths to relocate.
        original.get('provider_state', {}).pop('map_source_bindings', None)
        item = relocate(original, source_root, OUT)
        item = relocate(item, SOURCE_MODS, MODS)
        if 'core' in item:
            item['private_saves'] = dict(root=str(private), list_profile='private-dense-v1', interval=2, keep=20)
            augment(item)
            item['core']['abi'] = TAG.upper() + ' bundle; CL9 tutorial configured before load'
            item['core']['bundle'] = str(OUT / 'core')
            item['core']['bundle_files'] = {n: identity(OUT / 'core' / n) for n in DEPLOY}
            item['core']['tutorial_settings'] = identity(target)
            mod_paths = relocate_session_registry(item)
        item = relocate(item, OUT.resolve(), OUT)
        text = json.dumps(item)
        assert json.dumps(str(source_root))[1:-1] not in text, 'unrelocated source runtime path'
        if bindings:
            item.setdefault('provider_state', {})['map_source_bindings'] = bindings
        write(OUT / name, item)
        profiles.append(dict(source=before, copy=identity(OUT / name)))
        assert identity(SOURCE / name) == before
    item['sv'] = True
    item['sv_assets'] = str(REPO / 'client/spec/sv-assets.json')
    write(OUT / 'sv-profile.json', item)
    camera = json.loads((REPO / 'stand/evidence/c4t-m2.json').read_text())['strategic_capture']['camera']
    for name in ('sv-camera.json', 'sv-c4f-camera.json'):
        write(OUT / name, camera)
    write(OUT / 'm2-deployment.json', records)
    for options in ([], ['--mongol-tail']):
        subprocess.run([sys.executable, '-B', str(REPO / 'client/tools/c4p_paks.py'), *options], cwd=REPO, check=True)
    subprocess.run([sys.executable, '-B', str(REPO / 'client/tools/c7d_fonts.py')], cwd=REPO, check=True)
    write(OUT / ('c5h-preparation.json' if TAG == 'cl12' else 'c5h-preparation-' + TAG + '.json'), dict(profiles=profiles, copies=records, sums=identity(BUNDLE / 'SHA256SUMS'),
        standalone_host=identity(OUT / 'core/civ5host64.exe'),
        source_runtime=str(SOURCE.resolve()), source_profile_root=str(source_root),
        mod_path_relocation=mod_paths,
        source='Qualified source runtime + C7d private-save/Pak/font recipe.'))
    print('PASS verified ' + TAG + ' bundle, private DATA/save/settings, Pak order and x2 font tier')


if __name__ == '__main__':
    main()
