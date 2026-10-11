"""Freeze M2 DATA and deploy the accepted CL2 bundle; never modify owner inputs."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from contextlib import closing

from asset_inventory import Corpus, GAME, MODS, parse_xml, tree_files
from m1_profile import DATA, destination
from sv_gate import disk_gate

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'client/out'


def identity(path):
    return dict(path=str(path.resolve()), bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def write(path, value):
    data = json.dumps(value, indent=2) + '\n'
    if len(data.encode('utf-8')) >= 1 << 20:
        disk_gate('write ' + path.name)
    destination(path).write_text(data, encoding='utf-8')


def deploy():
    evidence = json.loads((REPO / 'stand/evidence/cl2-core-in-process.json').read_text())
    source = REPO.parent / 'civ5-cl2/host/out/x64-43'
    core = OUT / 'core'
    core.mkdir(exist_ok=True)
    records = []
    names = ('civ5core64.dll', 'civ5core64.lib', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'r1_lua.lib',
             'r1_sqlite.dll', 'zlib1.dll', 'host-amd64.manifest')
    inputs = [(source / name, next((r['sha256'] for r in evidence['binaries']
                                   if Path(r['path']).name == name), None)) for name in names]
    inputs.extend((Path(r['path']), r['sha256']) for r in evidence['inputs']
                  if Path(r['path']).name in ('modded.db', 'localization.db', 'probe-mods.json'))
    inputs.append((REPO.parent / 'civ5/host/work/pipeline/CL0/game-session/AutoSave_Post_0128 BC-0800.Civ5Save',
                   '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'))
    for path, expected in inputs:
        before = identity(path)
        if expected and before['sha256'] != expected:
            raise ValueError('CL2 input identity changed: ' + str(path))
        target = core / path.name
        if target.exists():
            if identity(target)['sha256'] != before['sha256']:
                raise ValueError('private input changed; retain and investigate: ' + str(target))
        else:
            shutil.copy2(path, target)
        assert identity(target)['sha256'] == before['sha256']
        assert identity(path) == before
        records.append(dict(source=before, copy=identity(target)))
    write(OUT / 'm2-deployment.json', records)
    return core


def conflicts(imports, hashes):
    groups = {}
    for path in imports:
        groups.setdefault(Path(path).name.lower(), []).append(path)
    return [dict(key=key, candidates=paths, hashes=[hashes[p] for p in paths])
            for key, paths in groups.items() if len({hashes[p] for p in paths}) > 1]


def freeze():
    core = deploy()
    spec = REPO / 'client/spec'
    source = json.loads((spec / 'm2-source-profile.json').read_text())
    contexts = json.loads((spec / 'm2-contexts.json').read_text())
    profile = copy.deepcopy(json.loads((OUT / 'c3c-profile.json').read_text()))
    corpus = Corpus({'game': GAME, 'mods': MODS, 'user': MODS.parent})
    # M1 activates Skin only; C4's declared GameplaySkin roots join the same eligible mount.
    profile['m2_gameplay_skins'] = []
    for skin in source['skins']:
        if skin['group'] != 'GameplaySkin':
            continue
        descriptor = next(row for row in source['descriptors'] if row['path'] == skin['path'])
        data = corpus.read(GAME / skin['path'].removeprefix('game/'))
        assert hashlib.sha256(data).hexdigest() == descriptor['sha256'], skin['path']
        mounts = [m for m in profile['mounts_in_registration_order'] if m['name'] == skin['path']
                  and m.get('skin', {}).get('set') == skin['set']
                  and m['skin'].get('platform') == skin['platform']]
        assert len(mounts) == 1, 'GameplaySkin must extend its declared eligible mount'
        for root in skin['roots']:
            paths = tree_files(GAME / root.removeprefix('game/'))
            mounts[0]['entries'].extend(corpus.key(p) for p in paths if p.suffix.lower() in DATA)
        mounts[0]['entries'] = list(dict.fromkeys(mounts[0]['entries']))
        profile['m2_gameplay_skins'].append(skin)
    imports, hashes, missing = [], {}, []
    mods = []
    for mod in source['mods']:
        path = MODS / mod['path'].removeprefix('mods/')
        data = corpus.read(path)
        assert hashlib.sha256(data).hexdigest() == mod['sha256'], path
        doc = parse_xml(data)
        assert (doc.get('id').lower(), int(doc.get('version'))) == (mod['id'], mod['version'])
        mods.append(dict(id=mod['id'], version=mod['version'], descriptor=mod['path'],
                         session_selected=True, basis='owner brief + historical CL0 profile; not Enabled => Activated'))
        for entry in doc.findall('./Files/File'):
            file = (path.parent / entry.text.replace('\\', '/')).resolve()
            if entry.get('import') != '1' or file.suffix.lower() not in DATA:
                continue
            if not file.is_relative_to(MODS):
                raise ValueError('mod import outside owner DATA root')
            key = corpus.key(file)
            if not file.is_file():
                missing.append(dict(path=key, descriptor=mod['path'], status='MISSING declared import'))
                continue
            hashes[key] = hashlib.sha256(corpus.read(file)).hexdigest()
            imports.append(key)
    # Freeze every declared companion, including ambiguous alternatives and deferred roots.
    for row in contexts['contexts']:
        for key, expected in row['source_hashes'].items():
            root, relative = key.split('/', 1)
            actual = hashlib.sha256(corpus.read(corpus.roots[root] / relative)).hexdigest()
            assert actual == expected, key
            hashes[key] = actual
    profile['schema'] = 'C4b-loaded-profile-1'
    profile['name'] = 'owner-nine-mod-declared-M2-profile'
    profile['m2'] = True
    profile['mods'] = mods
    profile['source_conflicts'] = conflicts(imports, hashes)
    profile['missing_declared_imports'] = missing
    profile['source_order_status'] = 'UNKNOWN native import/include order; different-byte import winners refused'
    profile['mounts_in_registration_order'] = [m for m in profile['mounts_in_registration_order'] if m['name'] != 'Modding']
    profile['mounts_in_registration_order'].append(dict(name='Modding', active=True, override=True, entries=imports))
    profile['context_manifest'] = contexts
    profile['source_hashes'] = hashes
    profile['core'] = dict(bundle=str(core), database=identity(core / 'modded.db'),
                           localization=identity(core / 'localization.db'),
                           save=identity(core / source['inputs'][0]['name']), registry=str(core / 'probe-mods.json'))
    profile['core']['registry_identity'] = identity(core / 'probe-mods.json')
    profile['core']['bundle_files'] = {p.name: identity(p) for p in core.iterdir()
                                      if p.is_file() and p.suffix in ('.dll', '.lib', '.manifest')}
    state = profile['provider_state']
    state['cold_frontend'] = False
    state.pop('scratch_deal', None)
    state['dlc_state_initialized'] = False
    state['active_mods'] = [dict(id=m['id'], version=m['version']) for m in mods]
    # Session selection comes from the owner's nine-mod mandate, never from Enabled.
    source_db = MODS.parent / 'cache/Civ5ModsDatabase.db'
    assert not any(Path(str(source_db) + suffix).exists() for suffix in ('-wal', '-shm', '-journal')), 'Mods DB needs a stable DATA snapshot'
    db_bytes = corpus.read(source_db)
    input_db, session_db = core / 'mods-input.db', core / 'session-mods.db'
    if not input_db.exists():
        input_db.write_bytes(db_bytes)
    assert input_db.read_bytes() == db_bytes, 'persisted Mods DATA drift'
    if not session_db.exists():
        session_db.write_bytes(db_bytes)
        with closing(sqlite3.connect(session_db)) as db, db:
            db.execute('UPDATE Mods SET Activated=0')
            for mod in mods:
                changed = db.execute('UPDATE Mods SET Activated=1 WHERE lower(ModID)=? AND Version=?',
                                     (mod['id'], str(mod['version']))).rowcount
                assert changed == 1, 'declared mod/version absent from private session registry'
    with closing(sqlite3.connect(session_db.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
        activated = {(r[0].lower(), int(r[1])) for r in db.execute('SELECT ModID,Version FROM Mods WHERE Activated=1')}
        assert activated == {(m['id'], m['version']) for m in mods}
    state['mods_database'] = str(session_db)
    profile['m2_mod_registry'] = dict(persisted_input=identity(input_db), session=identity(session_db),
        basis='private session initialized from explicit owner-selected ID/version pairs; Enabled is not consulted')
    userdata = core / 'userdata'
    userdata.mkdir(exist_ok=True)
    profile['m2_userdata_inputs'] = []
    for name in ('civ5_uiscale', 'Enhanced User Interface Options', 'df3333a4-44be-4fc3-9143-21706ff451d5'):
        original = MODS.parent / 'ModUserData' / (name + '-1.db')
        assert not any(Path(str(original) + suffix).exists() for suffix in ('-wal', '-shm', '-journal'))
        data = corpus.read(original)
        target = userdata / original.name
        if not target.exists():
            target.write_bytes(data)
        profile['m2_userdata_inputs'].append(dict(source=corpus.key(original),
            source_sha256=hashlib.sha256(data).hexdigest(), copy=identity(target)))
    state['userdata_root'] = str(userdata)
    # EXE metadata keeps frozen inputs; the core receives fresh writable copies per run.
    for field, name in [('database', 'modded.db'), ('localization', 'localization.db')]:
        info = identity(core / name)
        profile[field] = dict(file=info['path'], sha256=info['sha256'], role='CL2 owner-load DATA copy')
    profile['localization']['language'] = 'en_US'
    profile['m2_input_reads'] = corpus.reads
    profile['provenance']['m2_activation'] = 'nine mods selected by owner brief; persisted Activated remains untouched at zero'
    corpus.check_unchanged()
    write(OUT / 'm2-profile.json', profile)
    write(OUT / 'm2-source-freeze.json', dict(mods=mods, source_hashes=hashes,
          conflicts=profile['source_conflicts'], missing_declared_imports=missing, context_envelope=contexts,
          source_order_status=profile['source_order_status'], reads=corpus.reads))
    print(f'Frozen {len(mods)} mods, {len(hashes)} source identities, {len(profile["source_conflicts"])} unresolved import names, {len(missing)} missing declared imports')


if __name__ == '__main__':
    assert not conflicts(['a/x.lua', 'b/x.lua'], {'a/x.lua': 'a', 'b/x.lua': 'a'})
    assert len(conflicts(['a/X.lua', 'b/x.lua'], {'a/X.lua': 'a', 'b/x.lua': 'b'})) == 1
    freeze()
