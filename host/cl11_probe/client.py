"""Hashed unchanged worktree client, copied/built/run solely in the private E: area."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
from common import ROOT,STORAGE,WORK,cl3,configure,copy,gate

RUNTIME=STORAGE/'client-runtime'


def sources():
    paths=subprocess.check_output(['git','ls-files','client'],cwd=ROOT).decode().splitlines()
    return [cl3.info(ROOT/p) for p in paths if (ROOT/p).is_file()]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['layout','prepare','build','m3'])
    parser.add_argument('--name',required=True);parser.add_argument('--reuse-m1')
    args=parser.parse_args();configure()
    before=sources()
    if args.action=='layout':
        receipts=[]
        for row in before:
            path=Path(row['path']);copy(path,RUNTIME/path.relative_to(ROOT),receipts)
        copy(ROOT/'host/core/civ5core64.h',RUNTIME/'host/core/civ5core64.h',receipts)
        (RUNTIME/'client/out').mkdir()
        cl3.write(WORK/'client-layout.json',dict(status='PASS',copies=receipts,
            scope='Byte-identical worktree client sources on E; no worktree client files or junctions changed'))
        return
    assert all(cl3.info(RUNTIME/Path(r['path']).relative_to(ROOT))['sha256']==r['sha256'] for r in before)
    if args.action=='prepare':
        sys.path.insert(0,str(ROOT/'host/cl10_probe'))
        from prepare_client import main as prepare
        prepare(RUNTIME)
        return
    env=dict(os.environ,CIV5_CLIENT_DISK_POLICY='C4p-E',CIV5_CLIENT_RUNS_ROOT=str(STORAGE/'client-runs'),
        CIV5_CL11_CLIENT_RUN='1',PYTHONPATH=str(ROOT/'host/cl11_probe/admission'),PYTHONIOENCODING='utf-8')
    command=([sys.executable,'-B','client/build.py','--toolchain',str(ROOT.with_name('civ5')/'toolchain'),
        '--lua-include',str(WORK.resolve()/'vp-x64/ThirdPartyLibs/Lua51/include')]
        if args.action=='build' else [sys.executable,'-B','client/tools/c4b_check.py',args.name,'--no-build','--resume','--m3'])
    if args.reuse_m1:
        assert args.action=='m3'
        command+=['--reuse-m1',args.reuse_m1]
    gate('unchanged client '+args.action)
    began=time.perf_counter();log=WORK/(args.name+'-client.log')
    with log.open('wb') as stream:
        child=subprocess.run(command,cwd=RUNTIME,env=env,stdout=stream,stderr=subprocess.STDOUT)
    assert before==sources(),'worktree client sources changed'
    assert all(cl3.info(RUNTIME/Path(r['path']).relative_to(ROOT))['sha256']==r['sha256'] for r in before)
    report=dict(status='PASS' if child.returncode==0 else 'FAIL',exit=child.returncode,command=command,cwd=str(RUNTIME),
        seconds=time.perf_counter()-began,unchanged_client_sources=before,log=cl3.info(log),
        compiler_parallelism=1,requested_job_ceiling=2)
    cl3.write(WORK/(args.name+'-client.json'),report)
    print(report['status'],args.action,child.returncode,flush=True)
    return child.returncode


if __name__=='__main__':raise SystemExit(main())
