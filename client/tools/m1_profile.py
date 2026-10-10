"""Prepare declared M1 mounts and read-only DATA inputs; never open game binaries.

The profile is an implementation input, not a capture of native activation.
All generated data and copies stay beneath client/out.
"""
import argparse
import fnmatch
import json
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


def prepare(game, mods, inputs):
    corpus = Corpus({'game': game, 'mods': mods, 'user': mods.parent})
    files = tree_files(game / 'Assets')
    descriptors = {p.relative_to(game / 'Assets/DLC').as_posix(): p for p in files
                   if p.suffix.lower() == '.civ5pkg'}
    manifest = json.loads((Path(__file__).resolve().parents[1] / 'spec/m1-main-menu-assets.json').read_text())
    packed_paths = list(dict.fromkeys(r['path'].split('::')[0] for r in manifest['files'] if '::' in r['path']))
    packed = {}
    for key in packed_paths:
        path = game / key.removeprefix('game/')
        corpus.record(path)
        packed[key] = [key + '::' + e['name'] for e in fpk_probe.inspect(path)['entries']
                       if Path(e['name']).suffix.lower() in DATA]
    root = [corpus.key(p) for p in files if p.is_relative_to(game / 'Assets/UI') and p.suffix.lower() in DATA]
    for key, entries in packed.items():
        if '/DLC/' not in key:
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
        for skin in doc.findall('UISkin'):
            if skin.get('name') not in inputs['skin_names'] or skin.get('platform') not in inputs['platforms']:
                continue
            if package['gameplay_present'] and not package['active']['1']:
                continue
            key = (guid, skin.get('platform'))
            if key not in chosen or priority > chosen[key][0]:
                chosen[key] = (priority, path, skin)
    # Preserve descriptor registration order; priority insertion is performed by the client.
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
        if record['activated']:
            for entry in doc.findall('./Files/File'):
                if entry.get('import') == '1':
                    path = (docpath.parent / entry.text.replace('\\', '/')).resolve()
                    if not path.is_relative_to(mods) or path.suffix.lower() not in DATA:
                        raise ValueError('invalid imported DATA path')
                    imports.append(corpus.key(path))
    profile['mounts_in_registration_order'].append(dict(name='Modding', active=True, override=True, entries=imports))
    profile['excluded_descriptors'] = [name for name in descriptors if name not in inputs['eligible_descriptors_in_order']]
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
