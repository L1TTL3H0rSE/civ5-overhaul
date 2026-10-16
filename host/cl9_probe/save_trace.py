"""Verify save continuation command traces with the contracted fresh generation sequences."""
import argparse
import hashlib
import json
from common import ROOT,WORK,cl3,configure


def requests(core,turn,pending=False):
    rows=core['pending_dialogs'] if pending else core['commands']
    result=[]
    for row in rows:
        fields=row['request'].split()
        if int(fields[2])>=turn:
            result.append(fields[:1]+fields[2:])  # Only the generation-local request ID resets.
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('--source',required=True)
    args=parser.parse_args();configure();source=WORK/args.source
    source_path=source/'run.json';original=cl3.info(source_path);saved=cl3.read(source_path)
    assert saved['status']=='PASS'
    out=WORK/args.name;out.mkdir()
    report=dict(status='RUNNING',native_execution=False,source=original,harness=cl3.info(__file__),
        contract=cl3.info(ROOT/'client/spec/c7b-handoff.md'),binaries=saved['binaries'],branches=[],
        rule='C7b addendum requires fresh sequences. Only command seq/request ID reset; every other command field and request token is exact. Raw command ledger bytes are not claimed equal.')
    try:
        path=source/'core/commands.jsonl';data=path.read_bytes();digest=hashlib.sha256();offset=0;matches=[]
        expected=saved['save']['identity']['commands_sha256']
        for line in data.splitlines(keepends=True):
            digest.update(line);offset+=len(line)
            if digest.hexdigest()==expected:matches.append(offset)
        assert len(matches)==1,'Checkpoint command-journal prefix is not uniquely hash-anchored'
        offset=matches[0];before=[json.loads(line) for line in data[:offset].splitlines()]
        baseline=[json.loads(line) for line in data[offset:].splitlines()]
        assert before and baseline
        assert [r['seq'] for r in baseline]==list(range(before[-1]['seq']+1,before[-1]['seq']+1+len(baseline)))
        semantic=lambda rows:[{k:v for k,v in row.items() if k!='seq'} for row in rows]
        report['checkpoint_prefix']=dict(bytes=offset,sha256=expected,records=len(before))
        report['uninterrupted']=dict(journal=cl3.info(path),continuation_records=len(baseline),sequences=[r['seq'] for r in baseline])
        turn=saved['save']['turn']
        for label,directory,branch in (
            ('same_process',source/'same-process',saved['same_process']),
            ('fresh_process',WORK/(args.source+'-fresh'),saved['fresh_process'])):
            assert branch['status']=='PASS'
            journal=directory/'core/commands.jsonl';rows=[json.loads(line) for line in journal.read_bytes().splitlines()]
            assert [r['seq'] for r in rows]==list(range(1,len(rows)+1)),'Reload command sequence is not fresh/contiguous'
            assert semantic(rows)==semantic(baseline),'Native command fields differ beyond their fresh sequence'
            for pending in (False,True):
                assert requests(saved['core'],turn,pending)==requests(branch['core'],turn,pending),'Client-role semantic requests differ'
            report['branches'].append(dict(name=label,status='PASS',journal=cl3.info(journal),
                records=len(rows),sequences=[r['seq'] for r in rows],native_fields_equal=True,client_requests_equal=True))
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        assert original==cl3.info(source_path);cl3.write(out/'run.json',report)


if __name__=='__main__':main()
