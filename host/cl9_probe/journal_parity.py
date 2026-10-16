"""Compare complete finalized performance gameplay journals, including commands.jsonl."""
import argparse
from common import WORK,cl3,configure


def equal(left,right):
    with left.open('rb') as a,right.open('rb') as b:
        while True:
            x=a.read(512*1024);y=b.read(512*1024)
            if x!=y:return False
            if not x:return True


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('--source',required=True)
    args=parser.parse_args();configure();out=WORK/args.name;out.mkdir()
    source=WORK/args.source/'run.json';identity=cl3.info(source);measured=cl3.read(source)
    assert measured['status']=='PASS'
    before=WORK/(args.source+'-before');baseline=cl3.read(before/'run.json')
    excluded={'calls.jsonl','core_requests.jsonl','perf.jsonl'}
    files=lambda directory:{p.name:p for p in directory.glob('*.jsonl') if p.name not in excluded}
    expected=files(before/'core');assert 'commands.jsonl' in expected
    report=dict(status='RUNNING',native_execution=False,source=identity,harness=cl3.info(__file__),
        binaries=baseline['binaries'],excluded=sorted(excluded),comparisons=[])
    try:
        for label in ('after','profile-before','profile-after'):
            directory=WORK/(args.source+'-'+label);run=cl3.read(directory/'run.json')
            assert run['status']=='PASS' and run['binaries']==baseline['binaries']
            actual=files(directory/'core');assert set(actual)==set(expected),'Complete gameplay journal presence differs'
            journals=[]
            for name in sorted(expected):
                assert equal(expected[name],actual[name]),'Complete gameplay journal bytes differ: '+label+'/'+name
                journals.append(dict(name=name,bytes_equal=True,left=cl3.info(expected[name]),right=cl3.info(actual[name])))
            report['comparisons'].append(dict(run=label,status='PASS',journals=journals))
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error));raise
    finally:
        assert identity==cl3.info(source);cl3.write(out/'run.json',report)


if __name__=='__main__':main()
