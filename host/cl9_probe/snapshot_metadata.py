"""Read-only comparison of the text snapshot's non-localization metadata."""
import argparse
import sqlite3
from common import WORK,cl3,configure
from mod_database import table_digest


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();out=WORK/args.name;out.mkdir()
    paths=[WORK/'inputs/localization.db',WORK/'snapshot-04/localization.db']
    audit_path=WORK/'snapshot-04/audit.json';audit=cl3.read(audit_path)
    inputs=[cl3.info(p) for p in paths]+[cl3.info(audit_path)]
    report=dict(status='RUNNING',native_execution=False,inputs=inputs,harness=cl3.info(__file__),tables=[])
    dbs=[sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) for p in paths]
    try:
        schema=[db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall() for db in dbs]
        added=[r for r in schema[1] if r not in schema[0]]
        removed=[r for r in schema[0] if r not in schema[1]]
        assert not removed and added
        assert all(r[0] in ('table','index') and r[2] in audit['created_language_tables'] for r in added)
        report['schema']=dict(removed=removed,added=added,reason='Only the audited missing language table and its index are added.')
        names=[r[0] for r in dbs[0].execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        metadata=[n for n in names if not n.lower().startswith('language_') and n!='LocalizedText']
        increments={t['name'].lower():t['declared_rows'] for action in audit['actions']
                    if action['status']=='APPLIED_MISSING_LOCALIZATION_ACTION' for t in action['tables']}
        for name in metadata:
            before,after=[table_digest(db,name) for db in dbs]
            row=dict(name=name,before=before,after=after,equal=before==after)
            if before!=after:
                assert name=='sqlite_sequence','Unexpected non-localization metadata difference: '+name
                values=[dict(db.execute('SELECT name,seq FROM sqlite_sequence')) for db in dbs]
                assert set(values[0])<=set(values[1])
                row['changes']=[]
                for table in sorted(values[1]):
                    old=values[0].get(table,0);new=values[1][table]
                    if new==old:continue
                    assert new-old==increments[table.lower()],(table,old,new)
                    row['changes'].append(dict(table=table,before=old,after=new,inserted_rows=new-old))
                assert row['changes']
                row['reason']='SQLite AUTOINCREMENT counters advance by exactly the inserted language-row counts; no gameplay data changes.'
            report['tables'].append(row)
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        for db in dbs:db.close()
        report['inputs_after']=[cl3.info(p) for p in paths]+[cl3.info(audit_path)]
        assert report['inputs']==report['inputs_after'];cl3.write(out/'run.json',report)
    print('PASS',len(report['tables']),'metadata tables;',sum(not r['equal'] for r in report['tables']),'explained difference')


if __name__=='__main__':main()
