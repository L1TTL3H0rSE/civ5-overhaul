"""Strict final-bundle CL3 compatibility and two-process CL4 repeatability checks."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl4_probe.run import WORK, info, read, require, write


def identical(left, right):
    require(left.is_file() and right.is_file(), 'missing comparison artifact')
    result = dict(left=info(left), right=info(right), bytes_equal=left.read_bytes()==right.read_bytes())
    require(result['bytes_equal'], 'byte mismatch: '+str(left)+' / '+str(right))
    return result


def snapshots(left, right):
    def names(directory):
        return {path.relative_to(directory) for pattern in ('snap_*.json', 'obs_*.json') for path in directory.rglob(pattern)}
    paths = names(left)
    require(paths and paths==names(right), 'snapshot/observation artifact coverage differs')
    return [identical(left/path, right/path) for path in sorted(paths)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline', 'current', 'first', 'second', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    require(WORK in Path(os.path.abspath(args.out)).parents and not args.out.exists(), 'output must be fresh in CL4 work')
    result = dict(status='RUNNING', tolerance=0)
    try:
        runs = [read(path/'run.json') for path in (args.baseline,args.current,args.first,args.second)]
        require(all(row['status']=='PASS' for row in runs), 'all native processes must PASS first')
        expected = {Path(row['path']).name: row['sha256'] for row in read(ROOT/'stand/evidence/cl3-turn-in-process.json')['binaries']}
        require(all(expected[Path(row['path']).name]==row['sha256'] for row in runs[0]['binaries']), 'baseline is not the recorded CL3 bundle')
        for directory, run in zip((args.baseline,args.current,args.first,args.second),runs):
            require(all(info(row['path'])==row for row in run['binaries']), 'tested bundle changed after execution')
        command = lambda run: [(row['kind'],row['request']) for row in run['core']['commands']]
        require(command(runs[0])==command(runs[1]), 'CL3 callers took different commands')
        require(command(runs[2])==command(runs[3]), 'CL4 repeats took different commands')
        result['cl3_byte_comparisons'] = snapshots(args.baseline, args.current)
        result['cl4_byte_comparisons'] = snapshots(args.first, args.second)
        result['cl4_callback_comparisons'] = [identical(args.first/name,args.second/name) for name in
            ('drain_events.jsonl','ui_drain_callbacks.jsonl','selection-drain_events.jsonl','selection-ui_drain_callbacks.jsonl')]
        fields = ('loaded_state','scratch','selection','framework','notifications_t128','notifications_t129','minimap')
        require(all(runs[2]['core'][key]==runs[3]['core'][key] for key in fields), 'CL4 copied bridge values differ')
        result.update(status='PASS', bridge_fields_equal=list(fields), reports=[info(path/'run.json') for path in (args.baseline,args.current,args.first,args.second)])
    except Exception as error:
        result.update(status='FAIL', error=str(error))
    write(args.out, result)
    print(result['status'], result.get('error',''))
    return int(result['status']!='PASS')


if __name__ == '__main__':
    raise SystemExit(main())
