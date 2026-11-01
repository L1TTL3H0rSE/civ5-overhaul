"""C1 reproducible, read-only asset census and static UI dependency measurements.

Stdlib only. No game launch, asset export, executable inspection or Lua execution.
Run with --help. Outputs contain measurements and identifiers, never asset payloads.
"""
import argparse
import collections
from contextlib import closing
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import struct
import xml.etree.ElementTree as ET

import asset_formats
import fpk_probe

LIMIT = 1 << 20
GAME = Path(os.environ.get('CIV5_GAME_ROOT', "Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V"))
MODS = Path(os.environ.get('CIV5_MODS_ROOT', "C:/Users/Maks/Documents/My Games/Sid Meier's Civilization 5/MODS"))
TEXT_EXTENSIONS = {'.xml', '.ggxml', '.lua', '.sql', '.modinfo', '.civ5pkg'}
TEXTURE_EXTENSIONS = {'.dds', '.tga', '.png', '.bmp', '.ico', '.psd'}
LUA_TOKEN = re.compile(r'--\[(=*)\[.*?\]\1\]|--[^\r\n]*|\[(=*)\[(.*?)\]\2\]|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', re.S)


def write_json(path, value):
    data = (json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n').encode('utf-8')
    if len(data) > LIMIT:
        raise ValueError(f'output exceeds 1 MiB: {path.name}: {len(data)}')
    path.write_bytes(data)


def write_text(path, value):
    data = value.encode('utf-8')
    if len(data) > LIMIT:
        raise ValueError(f'output exceeds 1 MiB: {path.name}')
    path.write_bytes(data)


class Corpus:
    def __init__(self, roots):
        self.roots = roots
        self.reads = {}
        self.initial = {}

    def key(self, path):
        path = Path(path).absolute()
        for name, root in self.roots.items():
            if path.is_relative_to(root):
                return name + '/' + path.relative_to(root).as_posix()
        raise ValueError(f'input outside declared roots: {path}')

    def record(self, path):
        key = self.key(path)
        if key not in self.reads:
            before = path.stat()
            digest = fpk_probe.sha256(path)
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError(f'input changed while hashing: {key}')
            self.reads[key] = [before.st_size, digest]
            self.initial[key] = (path, before.st_size, before.st_mtime_ns)
        return self.reads[key][1]

    def read(self, path):
        self.record(path)
        return path.read_bytes()

    def check_unchanged(self):
        for key, (path, size, mtime) in self.initial.items():
            now = path.stat()
            if (now.st_size, now.st_mtime_ns) != (size, mtime):
                raise ValueError(f'input changed during measurement: {key}')

    def manifest(self, out):
        # Directory interning retains every full path without exceeding the per-file cap.
        directories = sorted({key.rsplit('/', 1)[0] for key in self.reads})
        directory_ids = {d: i for i, d in enumerate(directories)}
        rows = [[directory_ids[key.rsplit('/', 1)[0]], key.rsplit('/', 1)[1], *value]
                for key, value in sorted(self.reads.items())]
        result = dict(schema='C1-manifest-1', roots={k: str(v) for k, v in self.roots.items()},
                      path_rule='roots[first directory component] / remainder of directories[directory] / name',
                      columns=['directory', 'name', 'size', 'sha256'], directories=directories,
                      file_count=len(rows), bytes_hashed=sum(v[0] for v in self.reads.values()), files=rows,
                      scope='Every corpus file whose content was read, plus declared repository provenance. Census-only stat calls do not read content. Executables/DLLs are census-only.')
        write_json(out / 'asset-manifest.json', result)


def tree_files(root):
    result = []
    for directory, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not (Path(directory) / d).is_symlink())
        for name in sorted(files):
            path = Path(directory) / name
            if path.is_symlink():
                continue
            result.append(path)
    return sorted(result)


def parse_xml(data):
    return ET.fromstring(data)


def open_database(corpus, path):
    corpus.record(path)
    for suffix in ('-wal', '-shm', '-journal'):
        if Path(str(path) + suffix).exists():
            raise ValueError(f'database has sidecar; stable read-only snapshot required: {path.name}{suffix}')
    return sqlite3.connect(path.absolute().as_uri() + '?mode=ro&immutable=1', uri=True)


def active_mods(corpus, files, database):
    with closing(open_database(corpus, database)) as db:
        state = {(str(i).lower(), str(v)): [int(e), int(a)] for i, v, e, a in
                 db.execute('SELECT ModID, Version, Enabled, Activated FROM Mods')}
    records = []
    for path in files:
        if path.suffix.lower() != '.modinfo':
            continue
        root = parse_xml(corpus.read(path))
        key = (root.get('id', '').lower(), root.get('version', ''))
        flags = state.get(key)
        entries = [dict(e.attrib) for e in root.findall('./EntryPoints/EntryPoint')]
        imports = [e.text.replace('\\', '/') for e in root.findall('./Files/File')
                   if e.get('import') == '1' and e.text]
        records.append(dict(path=corpus.key(path), directory=corpus.key(path.parent), id=key[0], version=key[1],
                            cached_enabled=flags[0] if flags else None,
                            cached_activated=flags[1] if flags else None,
                            active=flags == [1, 1], imports=sorted(imports), entry_points=entries))
    return records


def purpose(path, xml_root=None):
    ext = path.suffix.lower()
    p = path.as_posix().lower()
    if ext in TEXTURE_EXTENSIONS:
        return 'texture/atlas', 'UI: yes or 3D: later (DERIVED by reference)'
    if ext == '.ggxml':
        return 'font glyph metrics', 'UI: yes'
    if ext in ('.ttf', '.otf', '.fnt'):
        return 'font', 'UI: yes'
    if ext in ('.ani', '.cur'):
        return 'cursor', 'UI: yes'
    if ext in ('.fpk', '.pak', '.7z', '.cab'):
        if ext == '.pak' and '/launchpad/' in p:
            return 'launcher Qt resource package (DERIVED from location)', 'not a game render asset'
        return 'package', 'UI: yes for referenced FPK; other purpose UNKNOWN'
    if ext == '.gr2':
        return 'model/animation', '3D: later'
    if ext in ('.fxsxml', '.ftsxml', '.fsmxml', '.dge', '.fxsb', '.fic', '.gsd', '.psb', '.lean', '.ftbxml', '.ddtxml'):
        return 'material/effect/animation data (DERIVED; internals UNKNOWN)', '3D: later'
    if ext in ('.wav', '.mp3', '.ogg', '.binka', '.wma'):
        return 'audio', 'audio-video: later'
    if ext in ('.wmv', '.bik'):
        return 'video', 'audio-video: later'
    if ext == '.lua':
        return 'UI/gameplay Lua', 'UI: yes when reachable; gameplay scripts use gamecore bindings'
    if ext == '.xml':
        if xml_root in ('Context', 'StyleSheet', 'ColorAtlas', 'FontStyles') or '/ui/' in p or '/ui_' in p:
            return 'UI XML', 'UI: yes'
        return 'SQL/XML gameplay or localization data (DERIVED)', 'gameplay data: already consumed by the gamecore DLL; UI atlas/color/localization tables also required'
    if ext == '.sql':
        return 'SQL gameplay/UI data', 'gameplay data: already consumed by the gamecore DLL; UI atlas tables also required'
    if ext in ('.civ5pkg', '.modinfo'):
        return 'package manifest', 'UI: yes (load paths/order)'
    if ext == '.civ5map':
        return 'map', '3D: later / gameplay data'
    if ext == '.csv' and '/terrain/' in p:
        return 'terrain piece table (DERIVED from location/header samples)', '3D: later'
    if ext == '.ltp' and '/debug/' in p:
        return 'debug XML configuration', 'not a render asset'
    if ext in ('.dat', '.qm', '.bin'):
        return 'locale/launcher auxiliary data (DERIVED from location)', 'UNKNOWN for localization; launcher data not needed'
    if ext in ('.exe', '.dll', '.asi', '.flt'):
        return 'executable/library (not opened)', 'outside C1 data-format analysis'
    if '.bak' in ext or ext in ('.dmp', '.mdmp', '.log', '.py', '.pyw', '.pyc', '.lnk'):
        return 'backup/diagnostic/local tooling', 'not a render asset'
    return 'UNKNOWN auxiliary data/documentation', 'UNKNOWN; not inferred required from extension alone'


def packed_inventory(packages):
    groups = {}
    for key, (_, table) in packages.items():
        for entry in table['entries']:
            name = Path(entry['name'])
            ext = name.suffix.lower()
            row = groups.setdefault(ext, dict(extension=ext, count=0, bytes=0, locations={},
                                               what=purpose(name)[0], need=purpose(name)[1]))
            row['count'] += 1
            row['bytes'] += entry['size']
            location = row['locations'].setdefault(key, [0, 0])
            location[0] += 1
            location[1] += entry['size']
    return [groups[k] for k in sorted(groups)]


def inventory(corpus, files, mod_records, xml_roots):
    active_dirs = {m['directory'] for m in mod_records if m['active']}
    groups = {}
    totals = collections.defaultdict(lambda: [0, 0])
    for path in files:
        key = corpus.key(path)
        scope = key.split('/', 1)[0]
        enabled = any(key.startswith(d + '/') for d in active_dirs)
        size = path.stat().st_size
        totals[scope][0] += 1
        totals[scope][1] += size
        if enabled:
            totals['enabled_mods'][0] += 1
            totals['enabled_mods'][1] += size
        ext = path.suffix.lower() or '(no extension)'
        group = groups.setdefault(ext, dict(extension=ext, count=0, bytes=0, enabled_mod_count=0,
                                            enabled_mod_bytes=0, locations={}, classifications=collections.Counter()))
        group['count'] += 1
        group['bytes'] += size
        group['enabled_mod_count'] += int(enabled)
        group['enabled_mod_bytes'] += size if enabled else 0
        location = key.rsplit('/', 1)[0]
        counts = group['locations'].setdefault(location, [0, 0])
        counts[0] += 1
        counts[1] += size
        group['classifications'][purpose(path, xml_roots.get(key))] += 1
    for group in groups.values():
        group['classifications'] = [dict(what=k[0], need=k[1], count=v) for k, v in sorted(group['classifications'].items())]
    return dict(schema='C1-inventory-1', evidence='MEASURED counts/bytes/locations; purpose labels DERIVED unless schema parsed',
                totals={k: dict(files=v[0], bytes=v[1]) for k, v in sorted(totals.items())},
                scope='Whole install and whole MODS census; enabled_mods is the cached Enabled=Activated=1 subset. Backups and disabled mods remain in census, not closure.',
                mods=[{k: v for k, v in m.items() if k != 'imports'} | {'import_count': len(m['imports'])} for m in mod_records],
                extensions=[groups[k] for k in sorted(groups)])


def inventory_markdown(result):
    lines = ['# C1 asset census', '', result['scope'], '',
             'All content reads are SHA256-covered in asset-manifest.json. Census-only files are counted by stat; executables are not analyzed.', '',
             '| Scope | Files | Bytes |', '|---|---:|---:|']
    for key, total in result['totals'].items():
        lines.append(f"| {key} | {total['files']} | {total['bytes']} |")
    lines += ['', 'Cached activation is last-session metadata, not a live game observation. EUI and UI_4K are installed as DLC skins.', '',
              '| Extension | Count | Bytes | Enabled mod files | Classification / need |', '|---|---:|---:|---:|---|']
    for row in result['extensions']:
        categories = '; '.join(f"{v['what']}: {v['need']} ({v['count']})" for v in row['classifications'])
        lines.append(f"| {row['extension']} | {row['count']} | {row['bytes']} | {row['enabled_mod_count']} | {categories} |")
    lines += ['', 'Every containing directory with its counts/bytes is in the JSON locations maps. These totals count on-disk files; FPK entry totals are separate in fpk-test-vectors.json.', '',
              'No TTF/OTF was found if those extensions are absent above. An extension does not prove rendering use; reachability is measured separately.', '']
    if 'packed_extensions' in result:
        lines += ['| FPK entry extension | Entries | Payload bytes | Classification / need |', '|---|---:|---:|---|']
        for row in result['packed_extensions']:
            lines.append(f"| {row['extension']} | {row['count']} | {row['bytes']} | {row['what']}; {row['need']} |")
        lines += ['', 'Packed bytes exclude container tables/alignment; do not add them to installation totals.', '']
    return '\n'.join(lines)


def skin_records(corpus, documents):
    records = []
    for key, root in documents.items():
        if not key.lower().endswith('.civ5pkg'):
            continue
        for skin in root.findall('UISkin'):
            if skin.get('platform') != 'Common' or skin.get('set') != 'Expansion2':
                continue
            parent = key.rsplit('/', 1)[0]
            for group in skin:
                record = dict(manifest=key, priority=int(root.findtext('Priority') or 0),
                              group=group.tag, directories=[], files=[], styles=[], colors=[], packages=[])
                for e in group:
                    value = (e.text or '').strip().replace('\\', '/')
                    if e.tag in ('Directory', 'File', 'Style', 'Color') and value:
                        field = {'Directory': 'directories', 'File': 'files', 'Style': 'styles', 'Color': 'colors'}[e.tag]
                        record[field].append(parent + '/' + value)
                    elif e.tag == 'Paks':
                        record['packages'] += [(p.text or '').strip() for p in e.iter('File')]
                records.append(record)
    return sorted(records, key=lambda r: (r['priority'], r['manifest'], r['group']))


def make_assets(corpus, files, packages, mods, skins):
    assets = {}
    active = [m for m in mods if m['active']]
    for path in files:
        key = corpus.key(path)
        low = key.lower()
        ext = path.suffix.lower()
        if ext not in TEXT_EXTENSIONS | TEXTURE_EXTENSIONS | {'.ani', '.cur'}:
            continue
        rank = None
        if low.startswith('game/assets/ui/'):
            rank = 0
        elif low.startswith('game/assets/dlc/shared/'):
            rank = 10
        elif low.startswith('game/assets/gameplay/'):
            rank = 0
        elif '/scenarios/' not in low and '/ui_tablet/' not in low:
            if low.startswith('game/assets/dlc/expansion/'):
                rank = 100
            elif low.startswith('game/assets/dlc/expansion2/'):
                rank = 200
            elif low.startswith('game/assets/dlc/dlc_'):
                rank = 20
        for skin in skins:
            if any(low.startswith(d.lower() + '/') for d in skin['directories']) or any(fnmatch.fnmatch(low, f.lower()) for f in skin['files'] + skin['styles'] + skin['colors']):
                rank = max(rank or 0, skin['priority'])
        for mod in active:
            if key.startswith(mod['directory'] + '/'):
                relative = key[len(mod['directory']) + 1:]
                if relative in mod['imports']:
                    rank = 300
                else:
                    # Context-relative addin dependencies are indexed, but never global overrides.
                    rank = -1
        if rank is not None:
            assets[key] = dict(path=path, size=path.stat().st_size, name=path.name, rank=rank, kind=ext[1:], package=None)
    for key, (path, table) in packages.items():
        if '/DX9/' not in key and '/Common/' not in key:
            continue
        rank = 200 if 'Expansion2' in path.name else 100 if 'Expansion1' in path.name else 0
        for entry in table['entries']:
            ext = Path(entry['name']).suffix.lower()
            if ext in TEXTURE_EXTENSIONS | {'.ggxml', '.ani', '.cur'}:
                assets[key + '::' + entry['name']] = dict(path=path, size=entry['size'], name=entry['name'], rank=rank,
                                                         kind=ext[1:], package=entry)
    return assets


def resolve(assets, by_name, reference, source='', allow_local=True):
    ref = reference.replace('\\', '/').strip()
    name = ref.rsplit('/', 1)[-1].lower()
    candidates = list(by_name.get(name, []))
    if allow_local and source and '::' not in source:
        local = source.rsplit('/', 1)[0] + '/' + ref
        exact = [k for k in candidates if k.lower() == local.lower()]
        if exact and all(assets[k]['rank'] == -1 for k in exact):
            return exact
    candidates = [k for k in candidates if assets[k]['rank'] >= 0]
    if not candidates:
        return []
    rank = max(assets[k]['rank'] for k in candidates)
    return sorted(k for k in candidates if assets[k]['rank'] == rank)


def lua_strings(data):
    # A bounded lexical scan preserves quoted strings and discards comments, including long comments.
    text = data.decode('utf-8-sig', errors='replace')
    return [(m.group(3) if m.group(2) is not None else m.group()[1:-1], text.count('\n', 0, m.start()) + 1)
            for m in LUA_TOKEN.finditer(text) if not m.group().startswith('--')]


def lua_without_comments(data):
    text = data.decode('utf-8-sig', errors='replace')
    return LUA_TOKEN.sub(lambda m: re.sub(r'[^\r\n]', ' ', m.group()) if m.group().startswith('--') else m.group(), text)


def lua_asset_calls(data):
    text = lua_without_comments(data)
    text = LUA_TOKEN.sub(lambda m: re.sub(r'[^\r\n]', ' ', m.group()), text)
    calls = []
    for match in re.finditer(r'\b(SetTexture\w*|SetFont\w*|IconLookup|IconHookup|CivIconHookup|LoadNewContext)\s*\(', text):
        prefix = text[text.rfind('\n', 0, match.start()) + 1:match.start()]
        if not re.search(r'\bfunction\b', prefix):
            calls.append([text.count('\n', 0, match.start()) + 1, match.group(1)])
    return calls


def scan_references(data, kind):
    refs, hidden = set(), set()
    if kind in ('xml', 'ggxml'):
        root = parse_xml(data)
        for element in root.iter():
            for field, value in element.attrib.items():
                low = field.lower()
                if low in ('texture', 'masktexture', 'mask') and value:
                    refs.add(('texture', value))
                elif low == 'font' and value:
                    refs.add(('font', value + ('' if value.lower().endswith('.ggxml') else '.ggxml')))
                elif element.tag.lower() == 'texture' and low == 'src':
                    refs.add(('texture', value))
                elif element.tag in ('LuaContext', 'Context') and low == 'filename':
                    ref = value + ('' if value.lower().endswith(('.xml', '.lua')) else '.xml')
                    (hidden if element.get('Hidden', '').lower() in ('1', 'true') else refs).add(('context', ref))
                elif element.tag.lower() == 'import' and low in ('file', 'src', 'name'):
                    refs.add(('font', value + ('' if value.lower().endswith('.ggxml') else '.ggxml')))
    elif kind == 'lua':
        text = data.decode('utf-8-sig', errors='replace')
        literals = lua_strings(data)
        for value, line in literals:
            if value.lower().endswith(('.dds', '.tga', '.ggxml', '.ani')) and '%' not in value and not value.startswith('.'):
                refs.add(('literal', value))
        # Includes and LoadNewContext are static only when their first argument is a literal.
        clean = lua_without_comments(data)
        for match in re.finditer(r'\b(include|LoadNewContext)\s*\(?\s*["\']([^"\']+)["\']', clean):
            call, name = match.groups()
            suffix = '.lua' if call == 'include' else '.xml'
            refs.add(('include' if call == 'include' else 'dynamic_context_literal', name if name.endswith(suffix) else name + suffix))
    return refs, hidden


def asset_data(corpus, asset):
    if asset['package']:
        corpus.record(asset['path'])
        return fpk_probe.payload(asset['path'], asset['package'])
    return corpus.read(asset['path'])


def texture_index_reference(corpus, asset):
    if asset['kind'] != 'dds' or asset['name'].lower().endswith('-index.dds'):
        return None
    corpus.record(asset['path'])
    if asset['package']:
        header = fpk_probe.payload(asset['path'], asset['package'], 128)
    else:
        with asset['path'].open('rb') as stream:
            header = stream.read(128)
    return asset['name'][:-4] + '-index.dds' if header[116:118] == b'BC' else None


def closure(corpus, assets, documents, mods, skins, atlas_rows, font_rows, cursor_rows=(), milestones_to_scan=('M1', 'M2')):
    by_name = collections.defaultdict(list)
    for key, asset in assets.items():
        by_name[asset['name'].lower()].append(key)
    milestones = {}
    all_used = set()
    for milestone, context in (('M1', 'FrontEnd.xml'), ('M2', 'InGame.xml')):
        if milestone not in milestones_to_scan:
            continue
        roots = resolve(assets, by_name, context)
        if milestone == 'M1':
            roots += resolve(assets, by_name, 'MainMenu.xml')
        roots += [k for k in ('game/Assets/UI/Styles.xml', 'game/Assets/UI/ColorAtlas.xml') if k in assets]
        # Cursor choice is dynamic; these are the cached game's declared cursor candidates.
        cursor_roots = sorted({k for row in cursor_rows for k in resolve(assets, by_name, row['CursorPath']) if row['CursorPath']})
        roots += cursor_roots
        for skin in skins:
            if skin['group'] == 'Skin' or milestone == 'M2':
                roots += [k for k in skin['styles'] + skin['colors'] if k in assets]
        conditional_roots = []
        if milestone == 'M2':
            for mod in mods:
                if mod['active']:
                    for entry in mod['entry_points']:
                        if entry.get('type') == 'InGameUIAddin':
                            key = mod['directory'] + '/' + entry['file'].replace('\\', '/')
                            conditional_roots.append(key)
                            if key in assets:
                                roots.append(key)
        edges, unresolved, ambiguities, omitted, failures = set(), set(), {}, set(), []
        asset_calls = []
        queue, used = list(sorted(set(roots))), set()
        while queue:
            key = queue.pop()
            if key in used:
                continue
            asset = assets[key]
            used.add(key)
            references = set()
            if asset['kind'] in ('xml', 'ggxml', 'lua'):
                try:
                    data = asset_data(corpus, asset)
                    references, hidden = scan_references(data, asset['kind'])
                    if asset['kind'] == 'lua':
                        asset_calls += [[key, *call] for call in lua_asset_calls(data)]
                    omitted.update((key, kind, ref) for kind, ref in hidden)
                except (ET.ParseError, ValueError) as error:
                    failures.append([key, str(error)])
                if asset['kind'] in ('xml', 'lua'):
                    suffix = '.lua' if asset['kind'] == 'xml' else '.xml'
                    companion = asset['name'].rsplit('.', 1)[0] + suffix
                    if by_name.get(companion.lower()):
                        references.add(('companion', companion))
            index = texture_index_reference(corpus, asset)
            if index:
                references.add(('tile_index', index))
            for kind, reference in sorted(references):
                targets = resolve(assets, by_name, reference, key)
                if not targets and kind == 'dynamic_context_literal' and reference.lower().endswith('.xml'):
                    targets = resolve(assets, by_name, reference[:-4] + '.lua', key)
                    if targets:
                        kind = 'dynamic_context_literal_lua_fallback_DERIVED'
                if not targets:
                    unresolved.add((key, kind, reference))
                if len(targets) > 1:
                    ambiguities[reference] = targets
                for target in targets:
                    edges.add((key, kind, reference, target))
                    if target not in used:
                        queue.append(target)
        static_used = set(used)
        # shortcut: dynamic icon indices are not statically evaluable; report a separate all-atlas candidate set until C2/runtime traces select rows.
        atlas_candidates = set()
        if milestone == 'M2':
            for row in atlas_rows:
                targets = resolve(assets, by_name, row['Filename'])
                atlas_candidates.update(targets)
                if not targets:
                    unresolved.add(('cache/IconTextureAtlases', 'dynamic_atlas', row['Filename']))
            for row in font_rows:
                font_name = row['IconFontTextureFile']
                targets = resolve(assets, by_name, font_name + '.ggxml')
                for key in targets:
                    atlas_candidates.add(key)
                    try:
                        references, _ = scan_references(asset_data(corpus, assets[key]), 'ggxml')
                        for _, name in references:
                            for target in resolve(assets, by_name, name, key):
                                atlas_candidates.add(target)
                                index = texture_index_reference(corpus, assets[target])
                                if index:
                                    atlas_candidates.update(resolve(assets, by_name, index, key))
                    except (ValueError, ET.ParseError) as error:
                        failures.append([key, str(error)])
            for key in sorted(atlas_candidates):
                index = texture_index_reference(corpus, assets[key])
                if index:
                    targets = resolve(assets, by_name, index, key)
                    atlas_candidates.update(targets)
                    if not targets:
                        unresolved.add((key, 'tile_index', index))
        used |= atlas_candidates
        all_used |= used
        milestones[milestone] = dict(status='PARTIAL_STATIC_CLOSURE', roots=sorted(set(roots)),
            conditional_addin_roots=sorted(conditional_roots), static_assets=sorted(static_used),
            conditional_cursor_roots=cursor_roots,
            dynamic_atlas_candidates=sorted(atlas_candidates - static_used), assets=sorted(used),
            static_bytes=sum(assets[k]['size'] for k in static_used),
            candidate_bytes=sum(assets[k]['size'] for k in used),
            edges=[list(e) for e in sorted(edges)], unresolved=[list(e) for e in sorted(unresolved)],
            equal_priority_candidates=ambiguities, hidden_contexts_not_traversed=[list(e) for e in sorted(omitted)],
            parse_failures=failures,
            lua_asset_call_sites=sorted(asset_calls),
            shaders=dict(status='UNKNOWN_C2', source='DXBC in original client per launcher source; no executable read'),
            minimum_complete_render_bytes=None)
    records = {}
    for key in sorted(all_used):
        asset = assets[key]
        record = dict(bytes=asset['size'], kind=asset['kind'], priority_derived=asset['rank'])
        if asset['package']:
            record.update(package=corpus.key(asset['path']), offset=asset['package']['offset'],
                          sha256=hashlib.sha256(asset_data(corpus, asset)).hexdigest())
        else:
            record['sha256'] = corpus.record(asset['path'])
        records[key] = record
    return dict(schema='C1-closure-1', status='PARTIAL', profile='Expansion2 Common + installed EUI/UI_4K + cached active mods for M2',
                evidence='DERIVED static graph, measured file sizes/hashes; priority interpretation is not a measured engine lookup contract',
                c0='No C0 files read; independently derived from installed context paths. C0 worktree untouched.',
                edge_columns=['source', 'kind', 'reference', 'target'], unresolved_columns=['source', 'kind', 'reference'],
                milestones=milestones, files=records, skins=skins,
                unknowns=['C2: virtual filesystem lookup/order and equal-priority ties, loose versus packed collisions',
                          'C2: UI shader identity/bytecode/input/sampler/blending contracts; no exe analyzed',
                          'Runtime-selected Lua textures, atlas indices, conditionally visible contexts and mod loading order; lua_asset_call_sites inventories calls, not evaluated arguments',
                          'Exact minimum for a rendered frame, GPU/decompressed/resident bytes, font fallback/localization',
                          'Visual 1:1 acceptance NOT RUN; no renderer or engine execution'])


def compact_closure(result):
    """Only repeated path references are interned; no information or hashes removed."""
    result = dict(result)
    keys = sorted(result['files'])
    indices = {key: index for index, key in enumerate(keys)}
    result['files'] = [dict(path=key, **result['files'][key]) for key in keys]
    result['file_reference_rule'] = 'Integer references index files[]. Paths remain literal in unresolved/hidden edges.'
    milestones = {}
    for name, original in result['milestones'].items():
        m = dict(original)
        for field in ('roots', 'static_assets', 'dynamic_atlas_candidates', 'assets', 'conditional_cursor_roots'):
            m[field] = [indices[key] for key in m[field]]
        m['edges'] = [[indices[source], kind, ref, indices[target]] for source, kind, ref, target in m['edges']]
        m['equal_priority_candidates'] = {ref: [indices[k] for k in candidates] for ref, candidates in m['equal_priority_candidates'].items()}
        milestones[name] = m
    result['milestones'] = milestones
    return result


def closure_markdown(result):
    lines = ['# C1 M1/M2 asset closure', '', '**PARTIAL: static dependency candidates, not proof of a complete minimum or pixel identity.**', '',
             result['evidence'], '',
             'M1 starts at FrontEnd and MainMenu. M2 starts at InGame plus enabled InGameUIAddin entry points. Shared styles/colors and cached cursor candidates are included. XML contexts marked Hidden are listed but not traversed; Lua literal loads are conservative candidates. Textures, companion XML/Lua, includes, font metrics/layers and tile-index pairs are followed.', '',
             'M2 has a separate candidate extension containing all cached IconTextureAtlases rows and icon fonts. Those bytes are not a required-at-once minimum. Main-menu base/DLC context candidates are scanned with mods excluded by the M1 asset view.', '',
             '| Milestone | Static files | Static bytes | With dynamic atlas candidates | Candidate bytes | Complete minimum |',
             '|---|---:|---:|---:|---:|---|']
    for name, m in result['milestones'].items():
        lines.append(f"| {name} | {len(m['static_assets'])} | {m['static_bytes']} | {len(m['assets'])} | {m['candidate_bytes']} | UNKNOWN |")
    lines += ['', 'Bytes are unique source payload bytes, including each unresolved equal-priority candidate; packed entries use entry sizes, not whole FPK sizes. They exclude texture expansion on GPU and unknown shaders. Files and per-edge provenance are in the JSON.', '',
              'Load priority is DERIVED from Civ5Pkg numbers: base 0, expansions 100/200, EUI/VPUI 250 and UI_4K 251; imported mod candidates use analysis-only 300. This is not an executable-derived VFS implementation. Equal-rank candidates are retained, never silently chosen.', '']
    for name, m in result['milestones'].items():
        lines += [f"{name}: {len(m['edges'])} resolved edges; {len(m['unresolved'])} unresolved references; {len(m['equal_priority_candidates'])} equal-priority names; {len(m['hidden_contexts_not_traversed'])} hidden context edges; {len(m['parse_failures'])} parse failures.", '']
    lines += ['UNKNOWN / follow-up:', ''] + ['- ' + u for u in result['unknowns']]
    return '\n'.join(lines) + '\n'


def measure_formats(corpus, files, packages, documents, atlas_database):
    groups = {}
    vectors, metrics, cursors, errors = [], [], [], []
    texture_assets = {}
    for path in files:
        key = corpus.key(path)
        if path.suffix.lower() == '.dds':
            texture_assets[key] = dict(path=path, package=None)
    for key, (path, table) in packages.items():
        for entry in table['entries']:
            if entry['name'].lower().endswith('.dds'):
                texture_assets[key + '::' + entry['name']] = dict(path=path, package=entry)
    for key, asset in sorted(texture_assets.items()):
        corpus.record(asset['path'])
        if asset['package']:
            header = fpk_probe.payload(asset['path'], asset['package'], 148)
        else:
            with asset['path'].open('rb') as stream:
                header = stream.read(148)
        try:
            fields = asset_formats.dds_header(header)
        except ValueError as error:
            errors.append([key, str(error)])
            continue
        signature = json.dumps([fields['format'], fields['pixel_flags'], fields['rgb_bit_count'], fields['masks'], fields.get('tile_size'), fields.get('dx10'), fields['header_size']], separators=(',', ':'))
        group = groups.setdefault(signature, dict(format=fields['format'], pixel_flags=fields['pixel_flags'],
                                                  rgb_bit_count=fields['rgb_bit_count'], masks=fields['masks'],
                                                  tile_size=fields.get('tile_size'), count=0, mip_counts=collections.Counter(),
                                                  header_size=fields['header_size'], dimensions=collections.Counter(), examples=[],
                                                  scopes=collections.Counter(), ui_dimensions=collections.Counter(), ui_mip_counts=collections.Counter()))
        group['count'] += 1
        group['mip_counts'][str(fields['mip_count'])] += 1
        group['dimensions'][f"{fields['width']}x{fields['height']}"] += 1
        scope = ('packed_ui' if asset['package'] and asset['path'].name in ('UITextures.fpk', 'Expansion1UITextures.fpk', 'Expansion2UITextures.fpk')
                 else 'loose_ui' if any(v in key.lower() for v in ('/ui/', '/ui_4k/', '/ui_bc1/', '/vpui/'))
                 else 'mods' if key.startswith('mods/') else 'other_or_3d')
        group['scopes'][scope] += 1
        if scope in ('packed_ui', 'loose_ui'):
            group['ui_dimensions'][f"{fields['width']}x{fields['height']}"] += 1
            group['ui_mip_counts'][str(fields['mip_count'])] += 1
        first_ui = scope in ('packed_ui', 'loose_ui') and 'ui_example' not in group
        if first_ui:
            group['ui_example'] = key
        if len(group['examples']) < 3 or first_ui:
            data = asset_data(corpus, asset)
            group['examples'].append(key)
            vectors.append(dict(path=key, size=len(data), sha256=hashlib.sha256(data).hexdigest(), header=fields))
    for key, root in sorted(documents.items()):
        if key.lower().endswith('.ggxml'):
            tag, relative = key.split('/', 1)
            path = corpus.roots[tag] / relative
            try:
                metrics.append(dict(path=key, sha256=corpus.record(path), **asset_formats.glyph_metrics(corpus.read(path))))
            except ValueError as error:
                errors.append([key, str(error)])
    for path in files:
        if path.suffix.lower() == '.ani':
            data = corpus.read(path)
            try:
                cursors.append(dict(path=corpus.key(path), sha256=hashlib.sha256(data).hexdigest(), size=len(data), **asset_formats.ani_header(data)))
            except ValueError as error:
                errors.append([corpus.key(path), str(error)])
    with closing(open_database(corpus, atlas_database)) as db:
        db.row_factory = sqlite3.Row
        tables = {}
        for table in ('IconTextureAtlases', 'IconFontTextures', 'IconFontMapping', 'Colors', 'PlayerColors', 'Cursors'):
            schema = [list(r) for r in db.execute(f'PRAGMA table_info("{table}")')]
            rows = [dict(row) for row in db.execute(f'SELECT * FROM "{table}"')]
            rows.sort(key=lambda r: json.dumps(r, sort_keys=True))
            tables[table] = dict(schema=schema, count=len(rows), rows=rows if table in ('IconTextureAtlases', 'IconFontTextures', 'Cursors') else rows[:3])
        consumers = {}
        for table in ('Buildings', 'Civilizations', 'Technologies', 'Units'):
            consumers[table] = [list(r) for r in db.execute(f'PRAGMA table_info("{table}")')
                                if 'Atlas' in r[1] or 'Portrait' in r[1]]
    pairs = []
    selected = [k for k in texture_assets if any(k.lower().endswith(n) for n in
                ('::twcenmt14.dds', '/twcenmt14.dds', '::fonticons.dds', '::buttonsides.dds', '::techpanelshine.dds'))]
    for key in sorted(selected):
        index_key = key[:-4] + '-index.dds'
        if index_key not in texture_assets:
            continue
        atlas = asset_data(corpus, texture_assets[key])
        index = asset_data(corpus, texture_assets[index_key])
        try:
            pairs.append(dict(atlas=key, index=index_key, atlas_sha256=hashlib.sha256(atlas).hexdigest(),
                              index_sha256=hashlib.sha256(index).hexdigest(), atlas_header=asset_formats.dds_header(atlas),
                              index_header=asset_formats.dds_header(index), **asset_formats.tile_measurement(atlas, index)))
        except ValueError as error:
            errors.append([key, str(error)])
    schemas = []
    for key, root in sorted(documents.items()):
        if root.tag in ('ColorAtlas', 'StyleSheet'):
            schemas.append(dict(path=key, root=root.tag,
                                elements=[dict(tag=tag, attributes=list(attrs), count=count)
                                          for (tag, attrs), count in sorted(collections.Counter(
                                              (e.tag, tuple(sorted(e.attrib))) for e in root.iter()).items())]))
        elif root.find('IconTextureAtlases') is not None or root.find('IconFontTextures') is not None or root.find('IconFontMapping') is not None:
            schemas.append(dict(path=key, root=root.tag, tables=[dict(name=e.tag, rows=len(e),
                                  row_fields=sorted({c.tag for row in e for c in row}))
                                for e in root if e.tag in ('IconTextureAtlases', 'IconFontTextures', 'IconFontMapping')]))
    return dict(schema='C1-format-vectors-1', dds_count=len(texture_assets), dds_groups=[groups[k] for k in sorted(groups)],
                dds_vectors=vectors, glyph_metrics=metrics, cursor_vectors=cursors, tile_pairs=pairs,
                xml_schemas=schemas,
                cached_database=dict(path=corpus.key(atlas_database), sha256=corpus.record(atlas_database), tables=tables,
                                     icon_consumer_columns=consumers), errors=errors)


def launcher_fonts(corpus, game):
    package = game / 'Assets/DLC/UI_4K'
    result = dict(launcher_executed=False, matches={})
    config = corpus.read(game / 'civ5_uiscale.ini').decode('utf-8-sig')
    result['settings'] = {k: float(v) for k, v in re.findall(r'^\s*(scale|smooth)\s*=\s*(\d+(?:\.\d+)?)', config, re.M)}
    active = sorted((package / 'Fonts').glob('*.dds'))
    result['active_dds_count'] = len(active)
    for scale in ('x2', 'x3'):
        target = {p.name.casefold(): p for p in (package / scale).glob('*.dds')}
        equal = sum(p.name.casefold() in target and corpus.record(p) == corpus.record(target[p.name.casefold()]) for p in active)
        result['matches'][scale] = dict(target_count=len(target), active_equal_sha256=equal)
    return result


def auxiliary_headers(corpus, game):
    relative_paths = ('LaunchPad/resources/qtwebengine_devtools_resources.pak', 'LaunchPad/resources/qtwebengine_resources.pak',
                      'Debug/Active Player.ltp', 'Debug/Audio Logging.ltp', 'LaunchPad/Config/config.bin',
                      'LaunchPad/Config/dnacontext.bin', 'Locale/icudt44l.dat', 'LaunchPad/resources/icudtl.dat',
                      'Assets/terrain/pieces/missing_hex.csv', 'Assets/terrain/pieces/Wonder_Uluru/Africa/Afri_Uluru.csv',
                      'Assets/colorkeys/Buildings_Africa_ColorKey.tga', 'Assets/colorkeys/Buildings_America_ColorKey.tga')
    rows = []
    for relative in relative_paths:
        path = game / relative
        if path.exists():
            digest = corpus.record(path)
            with path.open('rb') as stream:
                header = stream.read(24)
            record = dict(path=corpus.key(path), size=path.stat().st_size, sha256=digest)
            if path.suffix.lower() == '.pak':
                record['first_u32_le'] = struct.unpack_from('<I', header)[0]
            elif path.suffix.lower() == '.tga':
                record['tga_header'] = dict(zip(('id_length', 'color_map_type', 'image_type', 'color_map_start',
                                                'color_map_length', 'color_map_bits', 'x_origin', 'y_origin',
                                                'width', 'height', 'pixel_bits', 'descriptor'),
                                               struct.unpack_from('<3B2HB4H2B', header)))
            elif path.suffix.lower() == '.ltp':
                record['xml_declaration_present'] = header.startswith(b'<?xml')
            rows.append(record)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path, default=GAME)
    parser.add_argument('--mods', type=Path, default=MODS)
    parser.add_argument('--cache', type=Path, default=MODS.parent / 'cache')
    parser.add_argument('--out', type=Path, default=Path('client/spec'))
    parser.add_argument('--launcher', type=Path, default=Path('C:/Dev/_Personal/_Mods/civ5/uiscale/civ5_uiscale.pyw'))
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    if not any(args.out.absolute().is_relative_to(repo / 'client' / directory) for directory in ('spec', 'tools')):
        parser.error('--out must stay under this worktree client/spec or client/tools')
    corpus = Corpus(dict(game=args.game.absolute(), mods=args.mods.absolute(), cache=args.cache.absolute(),
                         repo=repo, launcher_source=args.launcher.absolute().parent))
    args.out.mkdir(parents=True, exist_ok=True)
    for relative in ('civ5-plan.md', 'HANDOFF.md', 'mods/README.md', 'mods/ui-inventory.md', 'host/REPORT.md',
                     'tools/re/fpk.py', 'fonts/fontpages.py', 'fonts/build_fonts.py', '.gitignore',
                     'client/tools/asset_inventory.py', 'client/tools/fpk_probe.py', 'client/tools/asset_formats.py',
                     'client/tools/test_asset_inventory.py', 'client/tools/test_fpk_probe.py', 'client/tools/test_asset_formats.py'):
        corpus.record(repo / relative)
    corpus.record(args.launcher)
    game_files, mod_files = tree_files(args.game), tree_files(args.mods)
    files = game_files + mod_files
    mods = active_mods(corpus, mod_files, args.cache / 'Civ5ModsDatabase.db')
    documents, xml_errors = {}, []
    print(f'Census: game={len(game_files)}, mods={len(mod_files)}, active mods={sum(m["active"] for m in mods)}', flush=True)
    for path in files:
        if path.suffix.lower() in ('.lua', '.sql'):
            corpus.record(path)
        if path.suffix.lower() in {'.xml', '.ggxml', '.modinfo', '.civ5pkg'}:
            try:
                documents[corpus.key(path)] = parse_xml(corpus.read(path))
            except (ET.ParseError, ValueError) as error:
                xml_errors.append([corpus.key(path), str(error)])
    inv = inventory(corpus, files, mods, {k: r.tag for k, r in documents.items()})
    inv['xml_parse_failures'] = xml_errors
    inv['auxiliary_header_examples'] = auxiliary_headers(corpus, args.game)
    packages, package_vectors = {}, []
    for path in files:
        if path.suffix.lower() == '.fpk':
            corpus.record(path)
            table = fpk_probe.inspect(path)
            packages[corpus.key(path)] = (path, table)
            package_vectors.append(dict(path=corpus.key(path), **fpk_probe.measure(path, table)))
    write_json(args.out / 'fpk-test-vectors.json', dict(schema='C1-fpk-vectors-1', packages=package_vectors,
               package_count=len(packages), entry_count=sum(t['entry_count'] for _, t in packages.values())))
    inv['packed_extensions'] = packed_inventory(packages)
    write_json(args.out / 'asset-inventory.json', inv)
    write_text(args.out / 'asset-inventory.md', inventory_markdown(inv))
    print(f'FPK: {len(packages)} validated packages', flush=True)
    formats = measure_formats(corpus, files, packages, documents, args.cache / 'Civ5DebugDatabase.db')
    formats['launcher_font_snapshot'] = launcher_fonts(corpus, args.game)
    write_json(args.out / 'texture-font-test-vectors.json', formats)
    print(f'DDS: {formats["dds_count"]}, format groups={len(formats["dds_groups"])}, errors={len(formats["errors"])}', flush=True)
    skins = skin_records(corpus, documents)
    assets = make_assets(corpus, files, packages, mods, skins)
    tables = formats['cached_database']['tables']
    # Main menu does not activate MODS; compute its graph through a separate view.
    result = closure(corpus, assets, documents, mods, skins, tables['IconTextureAtlases']['rows'], tables['IconFontTextures']['rows'], tables['Cursors']['rows'], ('M2',))
    menu_result = closure(corpus, {k: a for k, a in assets.items() if not k.startswith('mods/')}, documents, [], skins, [], [], tables['Cursors']['rows'], ('M1',))
    result['milestones']['M1'] = menu_result['milestones']['M1']
    result['files'].update(menu_result['files'])
    required = set(result['milestones']['M1']['assets']) | set(result['milestones']['M2']['assets'])
    result['files'] = {k: v for k, v in result['files'].items() if k in required}
    write_json(args.out / 'ui-asset-closure.json', compact_closure(result))
    write_text(args.out / 'ui-asset-closure.md', closure_markdown(result))
    # File headers opened during the initial investigation; no executable content read.
    for relative in ('civ5_uiscale.ini', 'Resource/TerrainPiecesLibrary.fxsb'):
        path = args.game / relative
        if path.exists():
            corpus.record(path)
    corpus.check_unchanged()
    corpus.manifest(args.out)
    print(json.dumps({name: {k: m[k] for k in ('static_bytes', 'candidate_bytes')} for name, m in result['milestones'].items()}), flush=True)
    print(f'Manifest: {len(corpus.reads)} files; outputs in {args.out}', flush=True)


if __name__ == '__main__':
    main()
