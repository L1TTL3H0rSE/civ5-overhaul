"""Build and run byte-identical worktree client sources in the CL13 E area."""
import argparse
import os
from pathlib import Path
import subprocess
import time
from common import ROOT, STORAGE, WORK, cl3, configure, copy, gate

RUNTIME = STORAGE/'client-runtime'


def sources():
    paths = subprocess.check_output(['git','ls-files','client'],cwd=ROOT).decode().splitlines()
    return [cl3.info(ROOT/p) for p in paths if (ROOT/p).is_file()]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['layout','build','m3','m3-direct'])
    parser.add_argument('--name',required=True);parser.add_argument('--reuse-m1')
    parser.add_argument('--physical',choices=['3834x2120','1914x1051'],default='3834x2120')
    args=parser.parse_args();configure();before=sources()
    if args.action=='layout':
        receipts=[]
        for row in before:
            path=Path(row['path']);copy(path,RUNTIME/path.relative_to(ROOT),receipts)
        copy(ROOT/'host/core/civ5core64.h',RUNTIME/'host/core/civ5core64.h',receipts)
        (RUNTIME/'client/out').mkdir()
        cl3.write(WORK/'client-layout.json',dict(status='PASS',copies=receipts))
        return
    assert all(cl3.info(RUNTIME/Path(r['path']).relative_to(ROOT))['sha256']==r['sha256'] for r in before)
    env=dict(os.environ,CIV5_CLIENT_DISK_POLICY='C4p-E',CIV5_CLIENT_RUNS_ROOT=str(STORAGE/'client-runs'),
        CIV5_C4T_SINGLE_CORE='1',CIV5_CL15_CLIENT_RUN='1',CIV5_C7D='1',
        PYTHONPATH=str(ROOT/'host/cl25_probe/admission'),PYTHONIOENCODING='utf-8',
        GIT_DIR=subprocess.check_output(['git','rev-parse','--absolute-git-dir'],cwd=ROOT,text=True).strip())
    env.pop('CIV5_C5G',None)  # Its historical gate overrides C7d's decision-113 phases.
    env.pop('CIV5_C5F',None)
    command=([os.sys.executable,'-B','client/build.py','--toolchain',str(ROOT.with_name('civ5')/'toolchain'),
        '--lua-include',str(WORK.resolve()/'vp-x64/ThirdPartyLibs/Lua51/include')]
        if args.action=='build' else [os.sys.executable,'-B',str(ROOT/'host/cl25_probe/native_client.py'),'--name',args.name]
        if args.action=='m3-direct' else [os.sys.executable,'-B','client/tools/c4b_check.py',args.name,'--no-build','--resume','--m3'])
    if args.reuse_m1: command+=['--reuse-m1',args.reuse_m1]
    if args.action=='m3-direct':command+=['--physical',args.physical]
    gate('unchanged client '+args.action,6144 if args.action=='build' else 4096)
    began=time.perf_counter();log=WORK/(args.name+'-client.log');assert not log.exists()
    with log.open('wb') as stream:
        child=subprocess.run(command,cwd=RUNTIME,env=env,stdout=stream,stderr=subprocess.STDOUT)
    assert before==sources()
    assert all(cl3.info(RUNTIME/Path(r['path']).relative_to(ROOT))['sha256']==r['sha256'] for r in before)
    cl3.write(WORK/(args.name+'-client.json'),dict(status='PASS' if child.returncode==0 else 'FAIL',
        exit=child.returncode,command=command,cwd=str(RUNTIME),seconds=time.perf_counter()-began,
        unchanged_client_sources=before,log=cl3.info(log)))
    return child.returncode


if __name__=='__main__':raise SystemExit(main())
