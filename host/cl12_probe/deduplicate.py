"""Hardlink byte-identical raw outputs of explicitly completed CL12 runs only."""
import argparse
import os
from pathlib import Path
from common import WORK,STORAGE,cl3,configure,disk_wait,usage


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True);parser.add_argument('runs',nargs='+')
    args=parser.parse_args();configure();receipt=WORK/(args.name+'.json');assert not receipt.exists()
    roots=[]
    for name in args.runs:
        root=(WORK/name).resolve()
        assert STORAGE in root.parents and root.parent==WORK.resolve(),root
        report=cl3.read(root/'run.json')
        # Older completed probes predate the finished timestamp; their PASS is
        # assigned only after standalone wait/close and every byte comparison.
        closed=report.get('finished') or (report['status']=='PASS' and report.get('replay',{}).get('status')=='PASS')
        assert closed and report['status'] in ('PASS','FAIL'),root
        roots.append(root)
    disk_wait('CL12 completed raw-output deduplication',WORK/'disk-gates.jsonl')
    before=usage();seen={};rows=[]
    for root in roots:
        for scope in ('core','host'):
            for path in sorted((root/scope).glob('state_*.bin')):
                assert path.resolve().is_relative_to(root) and not path.is_symlink(),path
                prior=cl3.info(path);key=(prior['bytes'],prior['sha256'])
                source=seen.setdefault(key,path)
                if os.path.samefile(source,path):continue
                assert source.read_bytes()==path.read_bytes(),path
                temporary=path.with_name(path.name+'.cl12-hardlink')
                assert not temporary.exists()
                os.link(source,temporary);os.replace(temporary,path)
                assert cl3.info(path)==prior and os.path.samefile(source,path)
                rows.append(dict(retained=cl3.info(source),replaced=prior,bytes_unchanged=True))
    cl3.write(receipt,dict(status='PASS',scope='Only completed private raw outputs; no inputs, active runs or private saves',
        before_bytes=before,after_bytes=usage(),rows=rows,
        accounting='Unique filesystem device/inode pairs; hardlinks counted once, junctions excluded'))
    print('PASS',len(rows),'identical raw outputs hardlinked; bytes',before,'->',usage())


if __name__=='__main__':main()
