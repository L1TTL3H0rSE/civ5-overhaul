"""Execute every C4 family; expectations never enter client input."""
import json
from pathlib import Path
import subprocess
import copy
import hashlib
import sqlite3
import time
import argparse
import sys
import struct
import math
from contextlib import closing

from asset_inventory import GAME, MODS
from run_vectors import differences
from sv_storage import copy_file
from c4b_profile import write as write_json

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'client/out'


def stimulus(document):
    return dict(family=document['family'], vectors=[dict(id=v['id'], input=copy.deepcopy(v['input']))
                for v in document['vectors']])


def prepare(value, out, serial):
    if value.get('source') == 'installed EuroGiant':
        basis = json.loads((REPO / 'client/spec/c6h-world-basis.json').read_text(encoding='utf-8'))
        value['map_source'] = next(row for row in basis['files'] if row['path'] == "mods/Gedemon's YnAEMP v25/EuroGiant.Civ5Map")
    if 'available_art' in value:
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE ArtDefine_UnitInfos(Type TEXT, PortraitIndex INTEGER, IconAtlas TEXT, UnitFlagIconOffset INTEGER, UnitFlagAtlas TEXT)')
            db.executemany('INSERT INTO ArtDefine_UnitInfos VALUES(?,NULL,\'\',NULL,\'\')', [(name,) for name in value['available_art']])
            data = db.serialize()
        target = out / (serial + '-unit-art.db'); target.write_bytes(data)
        profile = json.loads((OUT / 'm2-profile.json').read_text(encoding='utf-8'))
        value['prepared_unit_art'] = dict(path=str(target), sha256=hashlib.sha256(data).hexdigest(),
            sqlite=profile['core']['bundle_files']['r1_sqlite.dll'])
    if 'mod_query_rows' in value or 'native_join_rows' in value:
        with closing(sqlite3.connect(':memory:')) as db:
            db.executescript('CREATE TABLE Mods(ModID TEXT, Version INTEGER, Enabled INTEGER, Activated INTEGER);'
                'CREATE TABLE ModFiles(ModID TEXT, Version INTEGER, Import INTEGER, EvaluatedPath TEXT);')
            for i, row in enumerate(value.get('mod_query_rows', value.get('native_join_rows', []))):
                mod_id = row.get('id', 'fixture-' + str(i))
                db.execute('INSERT INTO Mods VALUES(?,?,?,?)', (mod_id, 1, row.get('Enabled', 0), row['Activated']))
                if 'path' in row:
                    db.execute('INSERT INTO ModFiles VALUES(?,?,?,?)', (mod_id, 1, row['Import'], row['path']))
            data = db.serialize()
        target = out / (serial + '-query.db')
        target.write_bytes(data)
        profile = json.loads((OUT / 'm2-profile.json').read_text(encoding='utf-8'))
        value['prepared_vfs_query'] = dict(path=str(target), sha256=hashlib.sha256(data).hexdigest(),
            sqlite=profile['core']['bundle_files']['r1_sqlite.dll'])
    if value.get('profile') == 'owner-art-profile-1':
        from c4i_art import prepare_art
        value['prepared_art'] = copy.deepcopy(prepare_art())
    if value.get('base_artifact') == 'art-registries.json':
        from c4i_art import prepare_art
        value['prepared_art'] = copy.deepcopy(prepare_art())
        base = json.loads((REPO / 'client/spec/art-registries.json').read_text(encoding='utf-8'))
        value['database_sha256'] = base['database']['sha256']
        value['parameters'] = base['parameters']
        value['registries'] = list(base['registries'])

    if 'landmark_type_pairs' in value:
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE ArtDefine_Landmarks(ImprovementType TEXT, ResourceType TEXT)')
            db.executemany('INSERT INTO ArtDefine_Landmarks VALUES(?,?)', value['landmark_type_pairs'])
            data = db.serialize()
        target = out / (serial + '-landmarks.db')
        target.write_bytes(data)
        profile = json.loads((OUT / 'm2-profile.json').read_text(encoding='utf-8'))
        value['prepared_art'] = dict(database=dict(path=str(target), sha256=hashlib.sha256(data).hexdigest()),
            sqlite=profile['core']['bundle_files']['r1_sqlite.dll'])
    if 'localization' in value and 'supplied_result' in value['localization']:
        supplied = value['localization']
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE Language_en_US(Tag TEXT, Text TEXT)')
            db.execute('INSERT INTO Language_en_US VALUES(?,?)', (supplied['key'], supplied['supplied_result']))
            data = db.serialize()
        target = out / (serial + '-localization.db')
        target.write_bytes(data)
        value['prepared_localization'] = dict(file=str(target), sha256=hashlib.sha256(data).hexdigest(), language='en_US')
    if 'unit_type' in value and 'database' in value:
        pair = value['database']
        value['Units'] = [] if pair is None else [dict(ID=value['unit_type'], IconAtlas=pair[1], PortraitIndex=pair[0], UnitFlagAtlas=pair[1], UnitFlagIconOffset=pair[0])]
    size = value.get('texture_logical_size') or value.get('resource_logical_size') or value.get('texture_size')
    if value.get('lookup_succeeded') and 'mask' in value:
        size = [4, 4]
    if size:
        width, height = size
        payload = bytes(((width + 3)//4) * ((height + 3)//4) * 8)
        header = [124, 0x81007, height, width, len(payload), 0, 0] + [0]*11
        header += [32, 4, 0x31545844, 0, 0, 0, 0, 0, 0x1000, 0, 0, 0, 0]
        assert len(header) == 31
        target = out / (serial + '.dds')
        if 'mask' in value:
            target = out / (serial + '.texture') / value['mask']
            target.parent.mkdir(exist_ok=True)
        target.write_bytes(b'DDS ' + struct.pack('<31I', *header) + payload)
        value['texture_name'] = target.name
        value['prepared_texture'] = dict(root=str(target.parent), path='user/' + target.name,
                                         sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    if 'filter' in value and 'columns' in value:
        with closing(sqlite3.connect(':memory:')) as db:
            assert value['table'] in ('Units', 'Buildings')
            assert value['columns'] == ['ID', 'Type', 'PrereqTech']
            db.execute(f'CREATE TABLE {value["table"]}(ID INTEGER, Type TEXT, PrereqTech TEXT)')
            db.executemany(f'INSERT INTO {value["table"]} VALUES(?,?,?)',
                           [tuple(row[k] for k in value['columns']) for row in value['rows']])
            data = db.serialize()
        target = out / (serial + '.db'); target.write_bytes(data)
        value['prepared_database'] = dict(file=str(target), sha256=hashlib.sha256(data).hexdigest())
    if 'registry_rows' in value:
        target = out / f'fixture-mods-{serial}.db'
        with closing(sqlite3.connect(':memory:')) as db:
            if value['query_prepared']:
                db.execute('CREATE TABLE ModProperties(ModID TEXT, Version INTEGER, Name TEXT, Value TEXT)')
                db.executemany('INSERT INTO ModProperties VALUES(?,?,?,?)',
                               [tuple(row[k] for k in ('ModID', 'Version', 'Name', 'Value')) for row in value['registry_rows']])
            else:
                db.execute('CREATE TABLE Unrelated(ID INTEGER)')
            target.write_bytes(db.serialize())
        value['prepared_mods'] = str(target)
    if 'paired_lua' in value or 'independently_selected_lua' in value:
        directory = out / ('source-fixture-' + serial)
        stem = value.get('context_stem', 'CompanionProbe')
        selected = value.get('paired_lua', value.get('independently_selected_lua'))
        xml = value.get('xml', value.get('selected_xml_definition'))
        if xml == 'selected.xml':
            xml = '<Context/>'
        files = {'xml/' + stem + '.xml': xml,
                 'lower/' + stem + '.xml': '<Context><UnqualifiedFallback/></Context>',
                 selected + '/' + stem + '.lua': '__paired_executions=(__paired_executions or 0)+1'}
        for relative, contents in files.items():
            path = directory / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(contents, encoding='utf-8')
        value['prepared_sources'] = dict(root=str(directory), stem=stem, companion=selected,
            identities={p: hashlib.sha256(text.encode()).hexdigest() for p,text in files.items()})
    if 'query_prepared' in value and 'registry_rows' not in value:
        target = out / f'fixture-mods-{serial}.db'
        with closing(sqlite3.connect(':memory:')) as db:
            if value['query_prepared']:
                db.execute('CREATE TABLE Mods(ModID TEXT, Version INTEGER, Activated INTEGER)')
                db.executemany('INSERT INTO Mods VALUES(?,?,1)', value['query_rows'])
            else:
                db.execute('CREATE TABLE Unrelated(ID INTEGER)')
            target.write_bytes(db.serialize())
        value['prepared_mods'] = str(target)
    if value.get('selected_set') or value.get('profile') or value.get('stage') or value.get('returned_rows'):
        value['runtime_profile_file'] = str(OUT / 'm2-profile.json')
    if value.get('profile'):
        profile = json.loads((OUT / 'm2-profile.json').read_text(encoding='utf-8'))
        target = out / f'fixture-owner-mods-{serial}.db'
        copy_file(profile['provider_state']['mods_database'], target)
        value['prepared_mods'] = str(target)
    elif any(key in value for key in ('mods', 'modfiles', 'enabled_rows')):
        with closing(sqlite3.connect(':memory:')) as db:
            db.executescript('CREATE TABLE Mods(ModID TEXT, Version INTEGER, Enabled INTEGER, Activated INTEGER);'
                'CREATE TABLE ModEntryPoints(ModID TEXT, Version INTEGER, Type TEXT, Name TEXT, Description TEXT, File TEXT);'
                'CREATE TABLE ModFiles(ModID TEXT, Version INTEGER, Path TEXT, md5 TEXT, EvaluatedPath TEXT);')
            db.executemany('INSERT INTO Mods VALUES(?,?,?,?)', [(m['id'], m['version'], m.get('Enabled', 0), m.get('Activated', 0))
                for m in value.get('mods', [])])
            db.executemany('INSERT INTO ModEntryPoints VALUES(?,?,?,?,?,?)', [(m['id'], m['version'], m['type'], '', '', '')
                for m in value.get('entrypoints', [])])
            db.executemany('INSERT INTO ModFiles VALUES(?,?,?,?,?)', [tuple(m[k] for k in ('ModID','Version','Path','md5','EvaluatedPath'))
                for m in value.get('modfiles', [])])
            target = out / f'fixture-mods-{serial}.db'
            target.write_bytes(db.serialize())
        value['prepared_mods'] = str(target)
    if isinstance(value.get('Units'), list):
        with closing(sqlite3.connect(':memory:')) as db:
            columns = ('ID', 'IconAtlas', 'PortraitIndex', 'UnitFlagAtlas', 'UnitFlagIconOffset')
            db.execute('CREATE TABLE Units(ID INTEGER, IconAtlas TEXT, PortraitIndex INTEGER, UnitFlagAtlas TEXT, UnitFlagIconOffset INTEGER)')
            db.executemany('INSERT INTO Units VALUES(?,?,?,?,?)', [tuple(row.get(k) for k in columns) for row in value['Units']])
            target = out / f'fixture-units-{serial}.db'
            target.write_bytes(db.serialize())
        value['prepared_database'] = dict(file=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest())


def bounded_differences(actual, expected, family, path='actual'):
    if isinstance(expected, dict) and isinstance(actual, dict):
        return [error for key, value in expected.items() for error in
                ([f'{path}.{key}: absent'] if key not in actual else
                 bounded_differences(actual[key], value, family, f'{path}.{key}'))]
    if isinstance(expected, list) and isinstance(actual, list) and len(actual) == len(expected):
        return [error for i, value in enumerate(expected) for error in
                bounded_differences(actual[i], value, family, f'{path}[{i}]')]
    if family.startswith('C6-') and type(expected) is float and type(actual) in (int, float):
        field = path.split('.')[1].split('[')[0]
        tolerance = .003 if field in ('world_xy', 'hit', 'target_z') else .00001
        if math.isclose(actual, expected, rel_tol=0, abs_tol=tolerance):
            return []
    return differences(actual, expected, path)


def outcome(response, expected, family=''):
    if 'not_run' in response:
        return 'NOT RUN', [response['not_run']]
    errors = [response['error']] if 'error' in response else bounded_differences(response.get('actual'), expected, family)
    return ('FAIL' if errors else 'PASS'), errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true', help='original 84 C4b vectors only')
    parser.add_argument('--all', action='store_true', help='entire default contract suite, including C2 and C5; 1765 vectors')
    parser.add_argument('--loaded-checkpoint', help='evaluate the init-boundary observation from this exact-build M2 checkpoint')
    parser.add_argument('--c4j', action='store_true', help='also execute the two published C4j families without changing client/spec')
    parser.add_argument('--suite', choices=('default', 'c4l', 'c6h'), default='default')
    args = parser.parse_args()
    out = OUT / ('c4-vectors' if args.suite == 'default' else args.suite + '-vectors')
    out.mkdir(exist_ok=True)
    executable = hashlib.sha256((OUT / 'client.exe').read_bytes()).hexdigest()
    summary = dict(PASS=0, FAIL=0, **{'NOT RUN': 0}, families={}, vectors=[],
                   started=time.time(), executable_sha256=executable, inputs={})
    observation = None
    if args.loaded_checkpoint:
        assert args.loaded_checkpoint.replace('-', '').isalnum(), 'simple checkpoint name required'
        directory = OUT / ('m2-' + args.loaded_checkpoint)
        m1 = json.loads((directory / 'm1.json').read_text(encoding='utf-8'))
        core = json.loads((directory / 'm2-core.json').read_text(encoding='utf-8'))
        commands = json.loads((directory / 'commands.json').read_text(encoding='utf-8'))
        assert m1['executable']['sha256'] == executable and core['close_success']
        assert any(row['name'] == 'core' and row['exit'] in (0, 2) for row in commands)
        path = directory / 'm2-init-boundary.json'
        staged = out / ('loaded-init-boundary-' + args.loaded_checkpoint + '.json')
        copy_file(path, staged)
        observation = dict(path=str(staged), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        summary['loaded_observation'] = dict(checkpoint=args.loaded_checkpoint, **observation,
            source_path=str(path.resolve()),
            basis='actual same-build M2 execution; C4 runner evaluates the retained pre-init observation')
    assert not (args.all and args.baseline), 'all and baseline are mutually exclusive'
    assert args.suite == 'default' or not (args.all or args.baseline or args.c4j)
    pattern = ('C[45]-*.json' if args.all else 'C4-*.json') if args.suite == 'default' else args.suite + '-*.json'
    documents = {path.name: path.read_bytes() for path in sorted((REPO / 'client/spec/contract-vectors').glob(pattern))}
    supersessions = json.loads((REPO / 'client/spec/c4l-supersessions.json').read_text())['vectors']
    superseded = {r['old_id']: r for r in supersessions}
    summary['superseded'] = []
    if args.c4j:
        for family in ('C4-ARTREG', 'C4-VFS'):
            documents[family + '.json'] = subprocess.check_output(['git', 'show', '9effd50:client/spec/contract-vectors/' + family + '.json'], cwd=REPO)
        summary['c4j_contract_revision'] = '9effd50'
    for name, content in documents.items():
        path = Path(name)
        if args.baseline and path.stem not in ('C4-CORE', 'C4-EVENT', 'C4-LOAD', 'C4-MINIMAP', 'C4-PROGRESS', 'C4-STATE', 'C4-TEXTBUTTON'):
            continue
        doc = json.loads(content)
        target = out / path.name
        inputs = stimulus(doc)
        for serial, row in enumerate(inputs['vectors']):
            prepare(row['input'], out, path.stem + '-' + str(serial))
            if args.suite in ('c4l', 'c6h'):
                row['input']['runtime_profile_file'] = str(OUT / 'm2-profile.json')
            if observation and path.stem == 'C4-EVENT' and 'stage' in row['input']:
                row['input']['loaded_observation'] = observation
        write_json(target, inputs)
        summary['inputs'][path.name] = dict(contract_sha256=hashlib.sha256(content).hexdigest(),
            stimulus_sha256=hashlib.sha256(target.read_bytes()).hexdigest())
        command = [str(OUT / 'client.exe'), '--c4-vectors', str(target), '--install', str(GAME),
                   '--mods', str(MODS), '--profile', str(OUT / 'c3c-profile.json')]
        result = subprocess.run(command, cwd=REPO, capture_output=True, text=True, encoding='utf-8', errors='replace')
        (out / (path.stem + '.stdout.log')).write_text(result.stdout, encoding='utf-8')
        (out / (path.stem + '.stderr.log')).write_text(result.stderr, encoding='utf-8')
        try:
            received = json.loads(result.stdout)['results'] if result.returncode == 0 else []
            actual = {r['id']: r for r in received}
            assert len(received) == len(actual) and set(actual) == {v['id'] for v in doc['vectors']}
        except (ValueError, KeyError, TypeError, AssertionError):
            actual = {}
        counts = dict(PASS=0, FAIL=0, **{'NOT RUN': 0})
        rows = []
        for vector in doc['vectors']:
            response = actual.get(vector['id'], dict(error=f'no valid runtime response; exit={result.returncode}'))
            if args.suite == 'c6h':
                from c4m_c6data import observe
                data_observation = observe(vector['input'])
                if data_observation is not None:
                    response = data_observation
                    summary['data_adapter'] = dict(path='client/tools/c4m_c6data.py',
                        sha256=hashlib.sha256((REPO / 'client/tools/c4m_c6data.py').read_bytes()).hexdigest())
            if doc['family'] == 'C4-LIFECYCLE' and 'secondary_rows' in response.get('actual', {}):
                secondary_rows = response['actual']['secondary_rows']
                canonical = json.dumps(secondary_rows, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
                response['actual']['secondary_lua_sha256_canonical'] = hashlib.sha256(canonical).hexdigest()
            if doc['family'] in ('C4-ARTREG', 'C4-ARTLABELS') and 'constructed_registries' in response.get('actual', {}):
                built = response['actual']['constructed_registries']
                metadata = {}
                for name, registry in built.items():
                    if name == 'UnitMembers':
                        for member in registry.values():
                            member['Scale'] = float(member['Scale'])
                    canonical = json.dumps(registry, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
                    area = 'UNITS' if name in ('Units', 'UniqueUnits', 'UnitMembers') else 'WONDERS' if name == 'Wonders' else 'LANDMARKS'
                    indices = None if name == 'UnitMembers' else sorted(int(key) for key in registry)
                    provenance = 'BINARY UI-C4L-ART-LABEL' if doc['family'] == 'C4-ARTLABELS' and name == 'Improvements' else 'BINARY UI-C4J-ART-' + area
                    metadata[name] = dict(count=len(registry), key_type='string' if name == 'UnitMembers' else 'integer',
                        dense_zero_based=indices == list(range(len(registry))), sha256_canonical_rows=hashlib.sha256(canonical).hexdigest(),
                        provenance=[provenance, 'DATA owner-art-profile-1'])
                response['actual']['registries'] = metadata
                if 'base_artifact' in vector['input']:
                    base = json.loads((REPO / 'client/spec/art-registries.json').read_text(encoding='utf-8'))
                    changes = []
                    def changed(before, after, path=()):
                        if isinstance(before, dict) and isinstance(after, dict):
                            for key in sorted(before.keys() | after.keys()):
                                changed(before.get(key), after.get(key), path + (key,))
                        elif before != after:
                            changes.append(path)
                    changed(base['registries'], built)
                    fields = {path[-1] for path in changes}
                    registries = {path[0] for path in changes}
                    observed = response['actual']
                    observed['changed_values'] = len(changes)
                    observed['changed_field'] = next(iter(fields)) if len(fields) == 1 else sorted(fields)
                    observed['changed_registry'] = next(iter(registries)) if len(registries) == 1 else sorted(registries)
                    observed['registry_count'] = len(built['Improvements'])
                    prepared = inputs['vectors'][next(i for i, v in enumerate(doc['vectors']) if v['id'] == vector['id'])]['input']['prepared_art']
                    observed['input_data_changed'] = hashlib.sha256(Path(prepared['database']['path']).read_bytes()).hexdigest() != prepared['database']['sha256']
                    observed['unchanged_registry_hashes'] = {name: metadata[name]['sha256_canonical_rows']
                        for name in built if base['registries'][name] == built[name]}

            status, errors = outcome(response, vector['expected'], doc['family'] if args.suite == 'c6h' else '')
            if vector['id'] in superseded:
                replacement = superseded[vector['id']]
                canonical = json.dumps(vector, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
                assert hashlib.sha256(canonical).hexdigest() == replacement['old_vector_sha256_canonical']
                summary['superseded'].append(dict(**replacement, historical_expectation_outcome=status))
                status, errors = 'NOT RUN', ['SUPERSEDED by ' + replacement['replacement_id'] + '; historical response retained']
            counts[status] += 1
            row = dict(id=vector['id'], status=status, errors=errors, response=response)
            rows.append(row)
            summary['vectors'].append(row)
        summary['families'][path.stem] = counts
        for status in counts:
            summary[status] += counts[status]
        write_json(out / (path.stem + '.result.json'), rows)
        print(path.stem, counts, flush=True)
    if args.all:
        with (out / 'C2-runtime.log').open('w', encoding='utf-8') as log:
            result = subprocess.run([sys.executable, str(REPO / 'client/tools/run_vectors.py')], cwd=REPO, stdout=log, stderr=subprocess.STDOUT)
        c2 = json.loads((OUT / 'vectors/summary.json').read_text(encoding='utf-8'))
        assert result.returncode in (0, 1) and len(c2['vectors']) == 707
        summary['vectors'].extend(c2['vectors'])
        summary['families'].update(c2['families'])
        for status in ('PASS', 'FAIL'):
            summary[status] += c2[status]
        for path in sorted((REPO / 'client/spec/contract-vectors').glob('C2-*.json')):
            documents[path.name] = path.read_bytes()
            summary['inputs'][path.name] = dict(contract_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                stimulus_sha256=hashlib.sha256((OUT / 'vectors' / path.name).read_bytes()).hexdigest())
    total = sum(len(json.loads(documents[name])['vectors'])
                for name in summary['inputs'])
    assert len(summary['vectors']) == total and sum(summary[s] for s in ('PASS', 'FAIL', 'NOT RUN')) == total
    if args.all:
        assert total == 1840 and len(summary['families']) == 67
    assert hashlib.sha256((OUT / 'client.exe').read_bytes()).hexdigest() == executable
    summary['completed'] = time.time()
    write_json(OUT / ('m2-c4-vectors.json' if args.suite == 'default' else args.suite + '-vectors.json'), summary)
    return int(summary['FAIL'] != 0)


if __name__ == '__main__':
    assert 'expected' not in json.dumps(stimulus(dict(family='probe', vectors=[dict(id='x', input={}, expected=12)])))
    assert outcome({'not_run': 'missing bridge'}, 1)[0] == 'NOT RUN'
    assert outcome({'actual': 2}, 1)[0] == 'FAIL'
    raise SystemExit(main())
