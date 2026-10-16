"""Audit every owner mod action, then repair wholly absent localization actions.

Never replay an already populated gameplay action onto a completed snapshot.
The old cache has no per-mod execution journal: declaration coverage and observed
row presence are reported separately from historical execution provenance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import xml.etree.ElementTree as ET
from common import ROOT, WORK, cl3, configure, memory_gate

MODS = Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS"


def xml(path):
    # CP has an XML comment containing '--'; remove comments, never change data.
    return ET.fromstring(re.sub(br'<!--.*?-->', b'', path.read_bytes(), flags=re.S))


def row_values(row):
    values = dict(row.attrib)
    values.update({child.tag: ''.join(child.itertext()) for child in row})
    for key in list(values):
        canonical = next((k for k in ('Tag', 'Text', 'Gender', 'Plurality') if k.lower() == key.lower()), key)
        if canonical != key:
            values[canonical] = values.pop(key)
    return values


def table_digest(db, table):
    rows = db.execute('SELECT * FROM "'+table.replace('"', '""')+'"').fetchall()
    encoded = sorted(json.dumps(r, ensure_ascii=False, separators=(',', ':'), default=lambda b: b.hex()) for r in rows)
    return dict(rows=len(rows), sha256=hashlib.sha256('\n'.join(encoded).encode()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    args = parser.parse_args()
    assert re.fullmatch(r'[a-z0-9-]+', args.name)
    configure()
    memory_gate.disk_wait('CL9 mod snapshot', WORK/'disk-gates.jsonl')
    out = WORK/args.name
    out.mkdir()
    profile = cl3.read(ROOT/'client/spec/vfs-winners.json')
    before = [cl3.info(WORK/'inputs'/n) for n in ('modded.db', 'localization.db')]
    for n in ('modded.db', 'localization.db'):
        shutil.copy2(WORK/'inputs'/n, out/n)
    db = sqlite3.connect(out/'modded.db')
    text = sqlite3.connect(out/'localization.db')
    report = dict(status='RUNNING', sqlite_version=sqlite3.sqlite_version,
        historical_origin='host/REPORT.md Inputs: copied Civ5DebugDatabase.db and Localization-Merged.db, 2026-10-07; not a repository action replay',
        order='C4j owner dependency/action order, descriptor UpdateDatabase order within each mod',
        historical_execution_trace='unavailable; ScannedFiles contains base/package records, not per-mod actions',
        mods=[], actions=[], addins=[], applied=[], unavailable_files=[], created_language_tables=[], inputs=before)
    inputs = []
    for mod in sorted(profile['mods'], key=lambda r: r['action_index']):
        descriptor = MODS/mod['path'].split('/', 1)[1]
        seal = cl3.info(descriptor)
        assert seal['sha256'] == mod['sha256']
        inputs.append(seal)
        doc = xml(descriptor)
        summary = dict(name=descriptor.parent.name, id=mod['id'], action_index=mod['action_index'],
            descriptor=seal, declared_actions=0, text_rows=0, text_rows_present=0, missing_text_rows=0)
        report['mods'].append(summary)
        for index, action in enumerate(doc.findall('./Actions/OnModActivated/*')):
            path = descriptor.parent/action.text
            row = dict(mod=mod['id'], mod_index=mod['action_index'], index=index, kind=action.tag, path=str(path))
            report['actions'].append(row)
            summary['declared_actions'] += 1
            if not path.is_file():
                row['status'] = 'UNAVAILABLE_DECLARED_FILE'
                report['unavailable_files'].append(str(path))
                continue
            seal = cl3.info(path); inputs.append(seal); row['input'] = seal
            assert action.tag == 'UpdateDatabase', 'Unimplemented database action '+action.tag
            if path.suffix.lower() == '.sql':
                source = path.read_text(encoding='utf-8-sig')
                row.update(status='AUDITED_SQL_NOT_REPLAYED',
                    localization_mentions=sorted(set(re.findall(r'\bLanguage_[A-Za-z_]+\b|\bLocalizedText\b', source))),
                    reason='Already composed cache; SQL is not assumed idempotent, historical execution is not inferred')
                continue
            tables = list(xml(path))
            row['tables'] = []
            missing = []
            for table in tables:
                local = table.tag.lower().startswith('language_')
                connection = text if local else db
                exists = bool(connection.execute('SELECT 1 FROM sqlite_master WHERE lower(name)=lower(?)', (table.tag,)).fetchone())
                detail = dict(name=table.tag, exists=exists, operations={kind: sum(r.tag == kind for r in table) for kind in sorted({r.tag for r in table})})
                row['tables'].append(detail)
                if not local:
                    continue
                rows = [row_values(r) for r in table if r.tag == 'Row']
                present = sum(bool(connection.execute('SELECT 1 FROM "'+table.tag+'" WHERE Tag=?', (r['Tag'],)).fetchone()) for r in rows) if exists else 0
                detail.update(declared_rows=len(rows), present=present, missing=len(rows)-present)
                summary['text_rows'] += len(rows); summary['text_rows_present'] += present
                summary['missing_text_rows'] += len(rows)-present
                if rows and present == 0:
                    missing.append((table, rows, exists))
                elif present != len(rows):
                    raise ValueError('Partially populated action needs explicit collision review: '+str(path))
            if missing:
                assert len(missing) == len(tables) and all(r.tag == 'Row' for t in tables for r in t), 'Mixed missing action needs manual review'
                for table, rows, exists in missing:
                    if not exists:
                        # Preserve declared non-active language data; do not register a new runtime locale.
                        text.execute('CREATE TABLE "'+table.tag+'"(Tag TEXT PRIMARY KEY, Text TEXT, Gender TEXT, Plurality TEXT)')
                        report['created_language_tables'].append(table.tag)
                    for values in rows:
                        assert set(values) <= {'Tag', 'Text', 'Gender', 'Plurality'}
                        text.execute('INSERT INTO "'+table.tag+'"(Tag,Text,Gender,Plurality) VALUES(?,?,?,?)',
                            tuple(values.get(k) for k in ('Tag', 'Text', 'Gender', 'Plurality')))
                row['status'] = 'APPLIED_MISSING_LOCALIZATION_ACTION'
                report['applied'].append(dict(mod=mod['id'], index=index, path=str(path), rows=sum(len(rs) for _,rs,_ in missing)))
            else:
                row['status'] = 'AUDITED_XML_NO_MISSING_LOCALIZATION_ROWS'
        for entry in doc.findall('./EntryPoints/EntryPoint'):
            if entry.get('type') != 'InGameUIAddin':
                continue
            path = descriptor.parent/entry.attrib['file']
            seal = cl3.info(path); inputs.append(seal)
            source = path.read_text(encoding='utf-8-sig')
            report['addins'].append(dict(mod=mod['id'], input=seal,
                database_calls=[dict(line=i, text=line.strip()) for i,line in enumerate(source.splitlines(),1)
                    if re.search(r'\bDB\.(Execute|Query)|\bLanguage_|\bLocalizedText',line)],
                classification='Lua entrypoint, not an additional declared UpdateDatabase action; dynamic include/runtime effects unexecuted'))
    text.commit()
    old = sqlite3.connect((WORK/'inputs/modded.db').as_uri()+'?mode=ro', uri=True)
    tables = [r[0] for r in old.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    diffs = []
    for table in tables:
        a, b = table_digest(old,table), table_digest(db,table)
        assert a == b, 'Gameplay table changed: '+table
        diffs.append(dict(table=table, before=a, after=b, equal=True))
    report['non_localization_tables'] = diffs
    assert old.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall() == db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall()
    old.close(); db.close()
    dictionary = dict(text.execute('SELECT Tag,Text FROM Language_en_US ORDER BY Tag'))
    cl3.write(out/'dictionary-en_US.json', dictionary)
    report['ige_rows'] = text.execute("SELECT count(*) FROM Language_en_US WHERE Tag LIKE 'TXT_KEY_IGE_%'").fetchone()[0]
    assert report['ige_rows'] == 196
    report['caption'] = dictionary['TXT_KEY_IGE_IGE']
    assert text.execute('PRAGMA integrity_check').fetchone() == ('ok',)
    text.close()
    report['input_after'] = [cl3.info(p['path']) for p in before]
    assert before == report['input_after']
    assert inputs == [cl3.info(p['path']) for p in inputs]
    report.update(status='PASS', inputs_preserved=True, applied_actions=len(report['applied']))
    cl3.write(out/'audit.json', report)
    identity = dict(schema='cl9-snapshot-1', language='en_US', consumers=['core', 'client'],
        gameplay=cl3.info(out/'modded.db'), localization=cl3.info(out/'localization.db'),
        dictionary=cl3.info(out/'dictionary-en_US.json'), audit=cl3.info(out/'audit.json'),
        caption=report['caption'], gameplay_tables_equal=len(tables),
        limits=['No historical per-action execution log', 'Dynamic addin DB calls not executed',
                'Language_zh_CN data retained without registering a loaded locale'])
    cl3.write(out/'identity.json', identity)
    print(json.dumps(dict(status='PASS', mods=len(report['mods']), actions=len(report['actions']),
        addins=len(report['addins']), applied=len(report['applied']), ige=report['ige_rows'],
        non_localization_tables_equal=len(tables), unavailable=report['unavailable_files'])))


if __name__ == '__main__':
    main()
