"""Measure the native String overload without loading the large gamecore DLL."""
import argparse
import subprocess
from common import ROOT,WORK,cl3,configure,gate


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--build',required=True)
    args=parser.parse_args();configure();out=WORK/args.build
    assert cl3.read(out/'build.json')['status']=='PASS'
    db=WORK/'inputs/localization.db';before=cl3.info(db)
    vectors=ROOT/'stand/evidence/cl12-localization-vectors.json'
    report=dict(status='RUNNING',vectors=cl3.info(vectors),database=before,rows=[],
        scope='Library-only exact r1_closed_data object; no CvGameCore DLL loaded; integrated Locale/client checks remain separate')
    try:
        for vector in cl3.read(vectors)['vectors']:
            gate('CL12 formatter vector '+vector['id'])
            command=[str((out/'formatter.exe').resolve()),str(db.resolve()),vector['input']['key'],vector['input']['argument']]
            child=subprocess.run(command,cwd=out,capture_output=True)
            result=child.stdout.decode('utf-8')
            report['rows'].append(dict(id=vector['id'],exit=child.returncode,result=result,stderr=child.stderr.decode(errors='replace')))
            assert child.returncode==0 and result==vector['expected']['result'],report['rows'][-1]
        report['status']='PASS'
    finally:
        assert cl3.info(db)==before;cl3.write(out/'vectors.json',report)


if __name__=='__main__':main()
