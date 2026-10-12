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
from contextlib import closing

from asset_inventory import GAME, MODS
from run_vectors import differences
from sv_storage import copy_file

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'client/out'


def stimulus(document):
    return dict(family=document['family'], vectors=[dict(id=v['id'], input=copy.deepcopy(v['input']))
                for v in document['vectors']])


def prepare(value, out, serial):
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
    if value.get('selected_set') or value.get('profile') or value.get('stage'):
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
    if 'Units' in value:
        with closing(sqlite3.connect(':memory:')) as db:
            columns = ('ID', 'IconAtlas', 'PortraitIndex', 'UnitFlagAtlas', 'UnitFlagIconOffset')
            db.execute('CREATE TABLE Units(ID INTEGER, IconAtlas TEXT, PortraitIndex INTEGER, UnitFlagAtlas TEXT, UnitFlagIconOffset INTEGER)')
            db.executemany('INSERT INTO Units VALUES(?,?,?,?,?)', [tuple(row.get(k) for k in columns) for row in value['Units']])
            target = out / f'fixture-units-{serial}.db'
            target.write_bytes(db.serialize())
        value['prepared_database'] = dict(file=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest())


def outcome(response, expected):
    if 'not_run' in response:
        return 'NOT RUN', [response['not_run']]
    errors = [response['error']] if 'error' in response else differences(response.get('actual'), expected)
    return ('FAIL' if errors else 'PASS'), errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true', help='original 84 C4b vectors only')
    parser.add_argument('--all', action='store_true', help='entire default contract suite, including C2 and C5; 1765 vectors')
    args = parser.parse_args()
    out = OUT / 'c4-vectors'
    out.mkdir(exist_ok=True)
    executable = hashlib.sha256((OUT / 'client.exe').read_bytes()).hexdigest()
    summary = dict(PASS=0, FAIL=0, **{'NOT RUN': 0}, families={}, vectors=[],
                   started=time.time(), executable_sha256=executable, inputs={})
    assert not (args.all and args.baseline), 'all and baseline are mutually exclusive'
    for path in sorted((REPO / 'client/spec/contract-vectors').glob('C[45]-*.json' if args.all else 'C4-*.json')):
        if args.baseline and path.stem not in ('C4-CORE', 'C4-EVENT', 'C4-LOAD', 'C4-MINIMAP', 'C4-PROGRESS', 'C4-STATE', 'C4-TEXTBUTTON'):
            continue
        doc = json.loads(path.read_text(encoding='utf-8'))
        target = out / path.name
        inputs = stimulus(doc)
        for serial, row in enumerate(inputs['vectors']):
            prepare(row['input'], out, path.stem + '-' + str(serial))
        target.write_text(json.dumps(inputs), encoding='utf-8')
        summary['inputs'][path.name] = dict(contract_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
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
            status, errors = outcome(response, vector['expected'])
            counts[status] += 1
            row = dict(id=vector['id'], status=status, errors=errors, response=response)
            rows.append(row)
            summary['vectors'].append(row)
        summary['families'][path.stem] = counts
        for status in counts:
            summary[status] += counts[status]
        (out / (path.stem + '.result.json')).write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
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
            summary['inputs'][path.name] = dict(contract_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                stimulus_sha256=hashlib.sha256((OUT / 'vectors' / path.name).read_bytes()).hexdigest())
    total = sum(len(json.loads((REPO / 'client/spec/contract-vectors' / name).read_text(encoding='utf-8'))['vectors'])
                for name in summary['inputs'])
    assert len(summary['vectors']) == total and sum(summary[s] for s in ('PASS', 'FAIL', 'NOT RUN')) == total
    if args.all:
        assert total == 1765 and len(summary['families']) == 65
    assert hashlib.sha256((OUT / 'client.exe').read_bytes()).hexdigest() == executable
    summary['completed'] = time.time()
    (OUT / 'm2-c4-vectors.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    return int(summary['FAIL'] != 0)


if __name__ == '__main__':
    assert 'expected' not in json.dumps(stimulus(dict(family='probe', vectors=[dict(id='x', input={}, expected=12)])))
    assert outcome({'not_run': 'missing bridge'}, 1)[0] == 'NOT RUN'
    assert outcome({'actual': 2}, 1)[0] == 'FAIL'
    raise SystemExit(main())
