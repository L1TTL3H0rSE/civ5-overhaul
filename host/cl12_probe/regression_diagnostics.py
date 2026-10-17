"""Inspect failed artifacts without rerunning, rewriting or promoting their receipts."""
from pathlib import Path
from common import ROOT, WORK, cl3, configure


def main():
    configure();batch=ROOT/'host/work/cl8/cl12-final-01/summary.json';rows=[]
    for row in cl3.read(batch)['results']:
        if row['name'] not in ('cl5-case-build_append','cl5-case-group_move_to'):continue
        assert row['status']=='FAIL'
        root=Path(row['target'])/row['name'].removeprefix('cl5-case-')
        report=cl3.read(root/'run.json');replay=cl3.read(root/'host-replay.json')
        assert report['error']=='native gameplay journal differs: running-memory-gates.jsonl'
        assert replay['exit']==0
        names={p.name for side in ('core','host') for p in (root/side).glob('*.jsonl')}
        pairs=[]
        for name in sorted(names):
            paths=[root/side/name for side in ('core','host')]
            diagnostic=name in ('calls.jsonl','core_requests.jsonl','running-memory-gates.jsonl')
            equal=all(p.exists() for p in paths) and paths[0].read_bytes()==paths[1].read_bytes()
            assert diagnostic or equal,name
            pairs.append(dict(name=name,diagnostic=diagnostic,bytes_equal=equal,
                files=[cl3.info(p) if p.exists() else None for p in paths]))
        boundaries=[cl3.compare_boundaries(root/'core',root/'host',suffix)
            for suffix in ('initial','step_1','step_2')]
        assert not cl3.stand.check_observation_run(root/'host',[0])
        rows.append(dict(name=row['name'],original_receipt=cl3.info(root/'run.json'),
            host_replay=cl3.info(root/'host-replay.json'),journals=pairs,boundaries=boundaries,
            observation_audit='PASS',ledger_status_unchanged='FAIL'))
    assert len(rows)==2
    target=WORK/'regression-diagnostics.json';assert not target.exists()
    cl3.write(target,dict(scope='Offline artifact inspection only; no fresh native execution or ledger promotion',
        rows=rows,native_rerun='NOT RUN'))
    print('Compared two failed attempts; all gameplay journals and three boundaries match; ledger remains FAIL')


if __name__=='__main__':main()
