"""Prepare declared M1 mounts and read-only DATA inputs; never open game binaries.

The profile is an implementation input, not a capture of native activation.
All generated data and copies stay beneath client/out.
"""
import argparse
import fnmatch
import json
import hashlib
from pathlib import Path

from asset_inventory import Corpus, GAME, MODS, parse_xml, tree_files
import fpk_probe

DATA = {'.xml', '.lua', '.ggxml', '.dds', '.fic'}


def destination(path):
    path = path.resolve()
    root = Path(__file__).resolve().parents[1] / 'out'
    if not path.is_relative_to(root.resolve()):
        raise ValueError('generated profile/copies must stay under client/out')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def eligible_skin(attributes, selected_set, platform, criteria=None):
    # C2-LOAD-25: a selected UI set is not a union of installed expansions.
    return (attributes.get('set') in {'BaseGame', selected_set} and
            'set' in attributes and attributes.get('platform') in {'Common', platform} and
            'platform' in attributes and
            all(attributes.get(k) == v for k, v in (criteria or {}).items()))


def prepare(game, mods, inputs):
    corpus = Corpus({'game': game, 'mods': mods, 'user': mods.parent})
    files = tree_files(game / 'Assets')
    descriptors = {p.relative_to(game / 'Assets/DLC').as_posix(): p for p in files
                   if p.suffix.lower() == '.civ5pkg'}
    manifest = json.loads((Path(__file__).resolve().parents[1] / 'spec/m1-main-menu-assets.json').read_text())
    packed_paths = list(dict.fromkeys(r['path'].split('::')[0] for r in manifest['files'] if '::' in r['path']))
    if not set(inputs['root_paks']).issubset(packed_paths):
        raise ValueError('declared base FPK missing from the measured DATA inventory')
    packed = {}
    for key in packed_paths:
        path = game / key.removeprefix('game/')
        corpus.record(path)
        packed[key] = [key + '::' + e['name'] for e in fpk_probe.inspect(path)['entries']
                       if Path(e['name']).suffix.lower() in DATA]
    root = [corpus.key(p) for p in files if p.is_relative_to(game / 'Assets/UI') and p.suffix.lower() in DATA]
    for key, entries in packed.items():
        if key in inputs['root_paks']:
            root.extend(entries)
    profile = dict(inputs, root_entries=root, mounts_in_registration_order=[], packages=[],
                   styles=['game/Assets/UI/Styles.xml'], colors=['game/Assets/UI/ColorAtlas.xml'])
    chosen = {}
    for name in inputs['eligible_descriptors_in_order']:
        path = descriptors[name]
        doc = parse_xml(corpus.read(path))
        guid = (doc.findtext('GUID') or '').strip('{}').upper()
        priority = int(doc.findtext('Priority') or 0)
        package = dict(id=guid, descriptor=corpus.key(path), priority=priority, available=True, owned=True,
                       upgrade=doc.findtext('Upgrade') == '1', active=inputs['package_active_types'],
                       gameplay_present=doc.find('Gameplay') is not None)
        profile['packages'].append(package)
        # C2-LOAD-25/27: Common package art remains distinct from excluded UI roots.
        if 'selected_ui_set' in inputs and package['active']['0']:
            common_names = {(entry.text or '').strip().lower() for entry in doc.findall('./Common/Paks/File')}
            entries = [entry for key, values in packed.items() if Path(key).name.lower() in common_names for entry in values]
            if entries:
                profile['mounts_in_registration_order'].append(dict(name=corpus.key(path) + ':Common',
                    active=True, override=inputs['loose_and_packed_override'], ui_priority=priority, submount=0,
                    entries=entries, qualification='declared Common-art mount rank; owner registration UNKNOWN'))
        for skin in doc.findall('UISkin'):
            if 'selected_ui_set' in inputs:
                if not eligible_skin(skin.attrib, inputs['selected_ui_set'], inputs['current_platform'], inputs.get('skin_criteria')):
                    continue
            elif skin.get('name') not in inputs['skin_names'] or skin.get('platform') not in inputs['platforms']:
                continue
            if package['gameplay_present'] and not package['active']['1']:
                continue
            key = (guid, skin.get('set') if 'selected_ui_set' in inputs else None, skin.get('platform'))
            if key not in chosen or priority > chosen[key][0]:
                chosen[key] = (priority, path, skin)
    # Preserve descriptor registration order; priority insertion is performed by the client.
    if 'selected_ui_set' in inputs:
        profile['skin_names'] = list(dict.fromkeys(skin.get('name') for _, _, skin in chosen.values()))
        profile['platforms'] = list(dict.fromkeys(['Common', inputs['current_platform']]))
    ordered = {name: i for i, name in enumerate(inputs['eligible_descriptors_in_order'])}
    for priority, path, skin in sorted(chosen.values(), key=lambda s: ordered[s[1].relative_to(game / 'Assets/DLC').as_posix()]):
        group = skin.find('Skin')
        if group is None:
            continue
        entries = []
        for child in group:
            value = (child.text or '').strip().replace('\\', '/')
            if child.tag == 'Directory':
                base = path.parent / value
                entries.extend(corpus.key(p) for p in files if p.is_relative_to(base) and p.suffix.lower() in DATA)
            elif child.tag in {'File', 'Style', 'Color'} and value:
                pattern = (path.parent / value).as_posix().lower()
                matches = [corpus.key(p) for p in files if p.suffix.lower() in DATA and fnmatch.fnmatch(p.as_posix().lower(), pattern)]
                entries.extend(matches)
                if child.tag in {'Style', 'Color'}:
                    profile['styles' if child.tag == 'Style' else 'colors'].extend(matches)
            elif child.tag == 'Paks':
                names = {(p.text or '').strip().lower() for p in child.findall('File')}
                for key, packed_entries in packed.items():
                    if Path(key).name.lower() in names:
                        entries.extend(packed_entries)
        profile['mounts_in_registration_order'].append(dict(name=corpus.key(path), active=True,
            override=inputs['loose_and_packed_override'], ui_priority=priority,
            submount=0 if skin.get('platform') == 'Common' else 1, skin=dict(skin.attrib),
            entries=list(dict.fromkeys(entries))))
    imports = []
    for record in inputs['mods']:
        docpath = mods / record['descriptor']
        doc = parse_xml(corpus.read(docpath))
        if (doc.get('id', '').lower(), doc.get('version')) != (record['id'].lower(), str(record['version'])):
            raise ValueError('activation record does not match descriptor mod/version')
        if record['activated']:
            for entry in doc.findall('./Files/File'):
                if entry.get('import') == '1':
                    path = (docpath.parent / entry.text.replace('\\', '/')).resolve()
                    if not path.is_relative_to(mods) or path.suffix.lower() not in DATA:
                        raise ValueError('invalid imported DATA path')
                    imports.append(corpus.key(path))
    profile['mounts_in_registration_order'].append(dict(name='Modding', active=True, override=True, entries=imports))
    profile['excluded_descriptors'] = [name for name in descriptors if name not in inputs['eligible_descriptors_in_order']]
    state = profile.setdefault('provider_state', {})
    state['packages'] = profile['packages']
    state['dlc_target_packages'] = profile['packages']
    state['active_mods'] = [dict(id=m['id'], version=m['version']) for m in inputs['mods'] if m['activated']]
    state['dlc_state_initialized'] = not state['active_mods']
    copies = []
    sources = [(mods.parent / 'cache/Civ5ModsDatabase.db', Path('client/out/data/Civ5ModsDatabase.db'))]
    sources.extend((mods.parent / 'ModUserData' / (name + '-1.db'), Path('client/out/userdata') / (name + '-1.db'))
                   for name in ['civ5_uiscale', 'Enhanced User Interface Options', 'df3333a4-44be-4fc3-9143-21706ff451d5'])
    for source, target in sources:
        for suffix in ['-wal', '-shm', '-journal']:
            if Path(str(source) + suffix).exists():
                raise ValueError('SQLite sidecar: require a stable read-only DATA snapshot')
        data = corpus.read(source)
        target = destination(target)
        if not target.exists():
            target.write_bytes(data)
        copies.append(dict(source=corpus.key(source), source_sha256=hashlib.sha256(data).hexdigest(),
                           copy=str(target), copy_sha256=fpk_probe.sha256(target)))
    state['mods_database'] = str(destination(Path('client/out/data/Civ5ModsDatabase.db')))
    state['userdata_root'] = str(destination(Path('client/out/userdata/.path-check')).parent)
    state['map_files'] = []
    for root in inputs['map_roots']:
        maproot = corpus.roots[root.split('/', 1)[0]] / root.split('/', 1)[1]
        for path in tree_files(maproot):
            if path.suffix.lower() in {'.lua', '.civ5map'}:
                state['map_files'].append(dict(File=corpus.key(path)))
    for record in inputs['mods']:
        if record['activated']:
            docpath = mods / record['descriptor']
            doc = parse_xml(corpus.read(docpath))
            for entry in doc.findall('./EntryPoints/EntryPoint'):
                if entry.get('type') == 'Map':
                    state['map_files'].append(dict(Name=entry.findtext('Name') or '', Description=entry.findtext('Description') or '',
                        File=corpus.key((docpath.parent / entry.get('file', '').replace('\\', '/')).resolve())))
    profile['copy_inputs'] = copies
    profile['data_reads'] = corpus.reads
    corpus.check_unchanged()
    return profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', type=Path, default=GAME)
    parser.add_argument('--mods', type=Path, default=MODS)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=Path('client/out/c3b-profile.json'))
    args = parser.parse_args()
    profile = prepare(args.install.resolve(), args.mods.resolve(), json.loads(args.inputs.read_text(encoding='utf-8')))
    destination(args.out).write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')
    print(f"Prepared {len(profile['mounts_in_registration_order'])} mounts, {len(profile['root_entries'])} root entries; owner activation NOT VERIFIED")


if __name__ == '__main__':
    main()
