"""Stand-in for a probe's regressions.py (cl8 ledger contract) with no native core: sleeps and writes the result.

Same arguments (--out --workers --deadline-utc --bundle --only) and the same summary.json / <row>-receipt.json /
target layout. Rows: FAKE_ROWS (comma list, queue order), sleep FAKE_SECONDS per row, FAKE_FAIL rows fail."""
import argparse
import json
import os
from pathlib import Path
import time

ROWS = os.environ.get('FAKE_ROWS', 'cl2,row-a,row-b,cl5-canonical,cl5-fresh-reload,row-c').split(',')


def write(path, value):
    path.write_text(json.dumps(value, indent=1)+'\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    for name in ('--out', '--deadline-utc', '--bundle'):
        parser.add_argument(name)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--only', nargs='*')
    args = parser.parse_args()
    out = Path(args.out)
    assert not out.exists()
    out.mkdir(parents=True)
    bundle = Path(args.bundle or os.environ['FAKE_BUNDLE'])
    report = dict(status='RUNNING', workers=1, binaries=[dict(path=str(bundle/'core.dll'),
        sha256=(bundle/'core.dll').read_text())], results=[dict(name=n, status='NOT RUN', reason='Not admitted yet') for n in ROWS])
    write(out/'summary.json', report)
    for row in report['results']:
        name = row['name']
        if name not in args.only:
            row['reason'] = 'Outside this explicitly selected native batch'; continue
        target = out.parent/(out.name+'-'+name)
        target.mkdir()
        began = time.time()
        row.update(status='RUNNING', reason=None, target=str(target))
        write(out/'summary.json', report)
        time.sleep(float(os.environ.get('FAKE_SECONDS', '0.2')))
        with (target/'memory-gates.jsonl').open('w') as stream:
            stream.write(json.dumps(dict(command='cl3-open', time=time.time(), wait_seconds=60))+'\n')
        (target/'core.dmp').write_bytes(b'\0'*4096)  # bulk output the runner prunes
        failed = name in os.environ.get('FAKE_FAIL', '').split(',')
        write(target/'run.json', dict(status='FAIL' if failed else 'PASS'))
        row.update(status='FAIL' if failed else 'PASS', exit=int(failed), seconds=time.time()-began,
                   error='fake failure' if failed else None, reports=[dict(path=str(target/'run.json'))])
        write(out/(name+'-receipt.json'), row)
        write(out/'summary.json', report)
    report['status'] = 'PARTIAL'
    write(out/'summary.json', report)


if __name__ == '__main__':
    main()
