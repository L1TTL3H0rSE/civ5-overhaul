"""Build and run the unchanged C5d client with CL10 admission and provenance."""
import argparse
import os
import subprocess
import time
from common import ROOT,STORAGE,WORK,cl3,configure,gate


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['build','m3']);parser.add_argument('--name',required=True)
    parser.add_argument('--reuse-m1');args=parser.parse_args();configure()
    env=dict(os.environ,CIV5_CLIENT_DISK_POLICY='C4p-E',CIV5_CLIENT_RUNS_ROOT=str(STORAGE/'client-runs'),
        CIV5_CL10_CLIENT_RUN='1',PYTHONPATH=str(ROOT/'host/cl10_probe/admission'),PYTHONIOENCODING='utf-8')
    paths=subprocess.check_output(['git','ls-files','client'],cwd=ROOT).decode().splitlines()
    sources=[cl3.info(ROOT/p) for p in paths if (ROOT/p).is_file()]
    command=['python','client/build.py'] if args.action=='build' else ['python','client/tools/c4b_check.py',args.name,'--no-build','--resume','--m3']
    if args.reuse_m1:
        assert args.action=='m3';command+=['--reuse-m1',args.reuse_m1]
    gate('unchanged client '+args.action)
    began=time.perf_counter();log=WORK/(args.name+'-client.log')
    with log.open('wb') as stream:child=subprocess.run(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
    assert sources==[cl3.info(ROOT/p) for p in paths if (ROOT/p).is_file()],'tracked client changed'
    report=dict(status='PASS' if child.returncode==0 else 'FAIL',exit=child.returncode,command=command,
        seconds=time.perf_counter()-began,unchanged_client_sources=sources,log=cl3.info(log),
        compiler_parallelism=1,requested_job_ceiling=2)
    cl3.write(WORK/(args.name+'-client.json'),report)
    print(report['status'],args.action,child.returncode,flush=True)
    return child.returncode


if __name__=='__main__':raise SystemExit(main())
