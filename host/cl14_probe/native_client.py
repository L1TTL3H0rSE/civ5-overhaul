"""Isolated unchanged-client M3 measurement; does not waive or relabel the M1 gate."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
from common import ROOT,WORK,cl3,configure,gate,disk_wait
from client import RUNTIME


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    parser.add_argument('--physical',choices=['3834x2120','1914x1051'],default='3834x2120')
    args=parser.parse_args();configure();sys.path.insert(0,str(RUNTIME/'client/tools'))
    from asset_inventory import GAME,MODS
    from sv_storage import prepare_run
    runtime,out,profile=prepare_run(args.name,'m2-profile.json')
    core_out=out/'run';core_out.mkdir()
    before=cl3.info(profile['core']['save']['path'])
    command=[str(RUNTIME/'client/out/client.exe'),'--m2','--profile',str(out/'m2-profile.json'),
        '--install',str(GAME),'--mods',str(MODS),'--physical',args.physical,'--save',before['path'],
        '--core-output',str(core_out),'--m2-resume','--m3']
    gate('CL13 isolated unchanged client M3',4096);began=time.time()
    with (out/'native.log').open('wb') as log:
        child=subprocess.run(command,cwd=runtime,stdout=log,stderr=subprocess.STDOUT)
    assert cl3.info(before['path'])==before
    cl3.write(WORK/(args.name+'-native.json'),dict(exit=child.returncode,seconds=time.time()-began,
        command=command,cwd=str(runtime),out=str(out),input=before,unchanged=True,physical=args.physical,
        scope='M3 measurement only. M1 remains 706 PASS / 1 FAIL: missing installed UI_4K/Fonts/TwCenMT22.dds; no fake M1 checkpoint.'))
    return child.returncode


if __name__=='__main__':raise SystemExit(main())
