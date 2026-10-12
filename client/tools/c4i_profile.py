"""Apply the published C4j DATA reconstruction to a private C4i M2 profile."""
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zlib

from asset_inventory import Corpus, GAME, MODS, tree_files
from c4b_profile import OUT, identity, write
from m1_profile import DATA
from sv_gate import disk_gate

REVISION = '8584c01'


def bucket(path):
    key = path.replace('\\', '/').rsplit('/', 1)[-1].lower().encode('ascii')
    return (((zlib.crc32(key) ^ 0xffffffff) * 127) & 0xffffffff) % 16383


def main():
    disk_gate('C4i C4j DATA profile')
    raw = subprocess.check_output(['git', 'show', REVISION + ':client/spec/vfs-winners.json'])
    contract = json.loads(raw)
    original = OUT / 'm2-profile-c4h.json'
    if not original.exists():
        original.write_bytes((OUT / 'm2-profile.json').read_bytes())
    profile = json.loads(original.read_text())
    assert identity(Path(profile['m2_mod_registry']['persisted_input']['path']))['sha256'] == contract['inputs']['mods_database_sha256']
    assert {(m['id'], m['version']) for m in profile['mods']} == {(m['id'], m['version']) for m in contract['mods']}
    corpus = Corpus(dict(game=GAME, mods=MODS))

    def physical(key):
        root, relative = key.split('/', 1)
        assert root in corpus.roots and '..' not in Path(relative).parts
        return corpus.roots[root] / relative

    def verify(row):
        path = row['path']
        # Import declarations can name a DLL; only DATA is opened by this loader.
        assert Path(path).suffix.lower() in DATA | {'.civ5pkg', '.modinfo'}
        digest = hashlib.sha256(corpus.read(physical(path))).hexdigest()
        assert digest == row['sha256'], path
        profile['source_hashes'][path] = digest

    for mod in contract['mods']:
        verify(mod)
    imports = []
    for row in contract['import_rows']:
        if Path(row['path']).suffix.lower() not in DATA:
            continue
        assert physical(row['path']).is_file() == row['exists'], row['path']
        if row['exists']:
            verify(row)
        imports.append(dict(evaluated_path=row['path'], exists=row['exists'], query_index=row['query_index']))
    winners = {}
    for row in imports:
        if row['exists']:
            winners[Path(row['evaluated_path']).name.lower()] = row['evaluated_path']
    lua_mounts, roots, indexed = [], [], []
    additional = []
    for mount in contract['mount_inputs']:
        if mount['name'] == 'Modding':
            continue
        source = mount['source']
        if isinstance(source, dict) and 'sha256' in source:
            verify(source)
        entries = []
        for root in mount['roots']:
            indexed.append(root)
            for path in tree_files(physical(root)):
                key = corpus.key(path)
                if any(key == x or key.startswith(x + '/') for x in mount['excludes']):
                    continue
                if any(part.lower() in {'speech', 'scenarios'} for part in path.relative_to(physical(root)).parts):
                    continue
                if path.suffix.lower() in DATA:
                    entries.append(key)
        entries = list(dict.fromkeys(entries))
        lua = [p for p in entries if p.lower().endswith('.lua')]
        for path in lua:
            profile['source_hashes'][path] = hashlib.sha256(corpus.read(physical(path))).hexdigest()
        item = dict(name=mount['name'], entries=lua, qualified_include_order=sorted(lua, key=bucket))
        if isinstance(source, dict) and 'priority' in source:
            item.update(ui_priority=source['priority'], submount=int(source['group'] == 'GameplaySkin'))
        if mount['name'] == 'Assets':
            roots = sorted(lua, key=bucket)
        else:
            lua_mounts.append(item)
            if mount['name'].endswith((':Common', ':Gameplay')):
                additional.append(dict(name=mount['name'], active=True, override=True, entries=entries))
    imported_lua = [p for p in winners.values() if p.lower().endswith('.lua')]
    modding = dict(name='Modding', active=True, override=True, entries=list(winners.values()),
                   qualified_import_rows=imports, qualified_include_order=sorted(imported_lua, key=bucket))
    lua_mounts.append(copy.deepcopy(modding))
    # C2-LOAD insertion preserves unranked package registrations and later equal ranks.
    ordered = []
    for mount in lua_mounts:
        at = len(ordered)
        if 'ui_priority' in mount:
            mount['rank'] = 2 * mount['ui_priority'] + mount['submount']
            at = next((i for i, m in enumerate(ordered) if m.get('rank', -1) > mount['rank']), at)
        ordered.insert(at, mount)
    include_list = [p for m in reversed(ordered) for p in m['qualified_include_order']] + roots
    # Check the reconstructed ordinary enumeration against the analyst's independent rows.
    checked = []
    for request in contract['include_requests']:
        pattern = request['runtime_pattern']
        if request['status'] == 'UNKNOWN':
            continue
        regex = pattern.replace('%w', '[A-Za-z0-9_]')
        regex = regex.replace('\\', '\\\\')
        matches = [p for p in include_list if re.search(regex, p.replace('/', '\\')) or re.search(regex, p)]
        if request['all']:
            expected = [r['path'] for r in request['matched_candidates']]
            assert matches == expected, (pattern, matches, expected)
        else:
            assert matches and matches[0] == request['winner']['path'], (pattern, matches[:1], request['winner'])
        checked.append(pattern)
    for row in contract['shared_sources']:
        verify(row)
    # Existing packed-art mounts stay in the profile; C4j qualifies loose Lua enumeration separately.
    profile['mounts_in_registration_order'] = additional + [m for m in profile['mounts_in_registration_order'] if m['name'] != 'Modding'] + [modding]
    profile['root_entries'] = [p for p in profile['root_entries'] if not p.lower().endswith('.lua')] + roots
    profile['source_conflicts'] = []
    profile['c4j_vfs'] = dict(revision=REVISION, sha256=hashlib.sha256(raw).hexdigest(),
        qualification=contract['qualification'], lua_mounts=lua_mounts, root_lua=roots,
        indexed_roots=list(dict.fromkeys(indexed)), additional_include_index='UNKNOWN MEASURE-C4J-INCLUDE-SECOND-PASS',
        action_order=contract['action_order'], limits=contract['limits'])
    profile['source_order_status'] = 'C4j qualified owner-nine-active DATA reconstruction; native activation chronology and extra include index UNKNOWN'
    corpus.check_unchanged()
    write(OUT / 'm2-profile.json', profile)
    write(OUT / 'c4i-vfs-profile.json', dict(contract_revision=REVISION, contract_sha256=hashlib.sha256(raw).hexdigest(),
        profile=identity(OUT / 'm2-profile.json'), original=identity(original), reads=corpus.reads,
        checked_patterns=checked, ordinary_include_count=len(include_list), imported_lua=len(imported_lua),
        limits=contract['limits']))
    print('PASS C4j profile identities and', len(checked), 'ordinary include resolutions;', len(imported_lua), 'imported Lua files')


if __name__ == '__main__':
    assert bucket('X/Bombardment.lua') == 1521
    main()
