"""Verify retained CL6 receipts and execute only its 23 unfinished CL5 cases."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host import memory_gate
from host.cl3_probe import run as cl3
from host.cl5_probe.cases import CASES
from host.cl6_probe.regressions import read_result

FROZEN = Path('D:/civ5-cl6-20261011')
WORK = ROOT/'host/work/cl7/cl6-completion-2'


def verify(row):
    """Recorded hashes are checked, never replaced by current-file hashes."""
    if row.get('report'):
        cl3.require(cl3.info(row['report']['path']) == row['report'], 'retained report hash differs: '+row['name'])
    argv = row['argv']
    target = Path(argv[argv.index('--out')+1])
    result = read_result(row['name'], target, row['exit'])
    cl3.require(result['status'] == 'PASS', 'retained case failed: '+row['name']+' '+str(result['error']))
    native = cl3.read(Path(result['reports'][-1]['path']))
    if 'input_unchanged' in native:
        cl3.require(native['input_unchanged'], 'retained input changed')
    if 'input' in native:
        cl3.require(cl3.info(native['input']['path']) == native['input'], 'retained input hash differs')
    return dict(row, **result, execution='retained receipt verified; not rerun')


def main():
    assert not WORK.exists()
    WORK.mkdir()
    os.environ.update(cl3.ENVIRONMENT, CIV5_CL7_ROOT='D:/civ5-cl7-20261012',
                      CIV5_CL4_DISK_GATE_LOG=str(WORK/'disk-gates.jsonl'), PYTHONIOENCODING='utf-8')
    for key in ('CIV5_CL5_LAB_CASE', 'CIV5_R12_LAB_SCRIPT', 'CIV5_R12_LAB_CASE', 'CIV5_CL6_SELECTION_LAB'):
        os.environ.pop(key, None)
    original_path = ROOT/'stand/evidence/cl6-hud-providers.json'
    original = cl3.read(original_path)['regressions']
    fable_path = FROZEN/'cl6/fable-notrun/summary.json'
    fable = cl3.read(fable_path)
    binaries = [cl3.info(FROZEN/'out/cl6'/Path(row['path']).name) for row in original['binaries']]
    cl3.require([r['sha256'] for r in binaries] == [r['sha256'] for r in original['binaries']] ==
                [r['sha256'] for r in fable['binaries']], 'frozen CL6 binary hashes differ')
    report = dict(task='CL6 ledger completion by CL7', status='RUNNING', workers=1,
                  original=cl3.info(original_path), fable=cl3.info(fable_path), binaries=binaries,
                  retained=[], results=[], started=time.time())
    for row in original['results']:
        if row['status'] == 'PASS':
            report['retained'].append(verify(row))
    for row in fable['results']:
        if row['name'] == 'cl5-case-research_steal':
            continue  # Owner stopped this attempt; its incomplete output is preserved.
        report['retained'].append(verify(row))
    cl3.require(len(report['retained']) == 59, 'expected exactly 59 verified retained cases')
    cl3.write(WORK/'summary.json', report)
    for case in CASES[3:]:
        name = 'cl5-case-'+case
        target = ROOT/'host/work/cl5'/('cl7-cl6-'+case)
        argv = [sys.executable, 'host/cl5_probe/cases.py', '--bundle', str(FROZEN/'out/cl6'),
                '--out', str(target), '--case', case]
        memory_gate.disk_wait(name+' writes', WORK/'disk-gates.jsonl')
        start = time.time()
        row = dict(name=name, argv=argv, status='RUNNING', started=start)
        report['results'].append(row)
        cl3.write(WORK/'summary.json', report)
        with (WORK/(name+'.log')).open('wb') as log:
            child = subprocess.Popen(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            code = child.wait()
        row.update(exit=code, pid=child.pid, seconds=time.time()-start, **read_result(name, target, code))
        cl3.write(WORK/(name+'-receipt.json'), row)
        cl3.write(WORK/'summary.json', report)
        print(name, row['status'], round(row['seconds'], 2), row['error'], flush=True)
    report['binaries_after'] = [cl3.info(row['path']) for row in binaries]
    rows = report['retained']+report['results']
    cl3.require(len(rows) == len({row['name'] for row in rows}) == 82, 'ledger identity/count differs')
    report['counts'] = {status: sum(row['status'] == status for row in rows) for status in ('PASS', 'FAIL', 'NOT RUN')}
    report['seconds'] = time.time()-report['started']
    report['status'] = 'PASS' if report['counts']['PASS'] == 82 and report['binaries_after'] == binaries else 'FAIL'
    cl3.write(WORK/'summary.json', report)
    data = json.dumps(report, indent=2, ensure_ascii=False).encode('utf-8')
    cl3.require(len(data) < 1024*1024, 'bounded evidence exceeds 1 MiB')
    (ROOT/'stand/evidence/cl6-ledger-completion.json').write_bytes(data+b'\n')
    return int(report['status'] != 'PASS')


if __name__ == '__main__':
    raise SystemExit(main())
