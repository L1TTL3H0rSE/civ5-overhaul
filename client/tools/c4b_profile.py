"""Freeze M2 DATA and deploy the accepted CL2 bundle; never modify owner inputs."""
import copy
import hashlib
import json
from pathlib import Path
import shutil

from asset_inventory import Corpus, GAME, MODS, parse_xml
from m1_profile import DATA, destination

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'client/out'


def identity(path):
    return dict(path=str(path.resolve()), bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def write(path, value):
    destination(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def deploy():
    evidence = json.loads((REPO / 'stand/evidence/cl2-core-in-process.json').read_text())
    source = REPO.parent / 'civ5-cl2/host/out/x64-43'
    core = OUT / 'core'
    core.mkdir(exist_ok=True)
    records = []
    names = ('civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'r1_lua.lib',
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
    state = profile['provider_state']
    state['cold_frontend'] = False
    state['active_mods'] = [dict(id=m['id'], version=m['version']) for m in mods]
    # EXE metadata uses the same gameplay/text input copies as the core.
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
