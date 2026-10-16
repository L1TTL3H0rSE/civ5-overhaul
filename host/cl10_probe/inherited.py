"""Run an unchanged CL9 body with explicit CL10 paths and admission."""
import argparse
import os
import runpy
import sys
import types
from common import ROOT, WORK, BUNDLE, STORAGE, cl3, configure, gate, memory_gate


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--script',choices=['choices','readbacks','pure','private_refusals','choice_checkpoint','tutorial','reward_refusals'],required=True)
    parser.add_argument('--bundle');parser.add_argument('--out',required=True)
    args,extra=parser.parse_known_args();configure()
    if args.script=='pure':
        # Historical gate unit tests supply mocked, generation-specific policies.
        # This whitelist starts no engine/compiler; do not shadow their policy.
        for key in ('CIV5_CL11_ROOT','CIV5_CL10_ROOT','CIV5_CL9_ROOT','CIV5_CL8_ROOT','CIV5_CL7_ROOT','CIV5_CL6_ROOT'):
            os.environ.pop(key,None)
    from pathlib import Path
    target=Path(args.out).resolve()
    assert STORAGE in target.parents and not target.exists()
    assert '--name' not in extra
    if args.bundle:assert Path(args.bundle).resolve()==BUNDLE.resolve()
    context=types.ModuleType('common')
    for key,value in dict(ROOT=ROOT,WORK=target.parent,BUNDLE=BUNDLE.resolve(),cl3=cl3,
        configure=configure,gate=gate,memory_gate=memory_gate).items():setattr(context,key,value)
    sys.modules['common']=context
    sys.path.insert(0,str(ROOT/'host/cl9_probe'))
    path=ROOT/'host/cl9_probe'/(args.script+'.py')
    sys.argv=[str(path),'--name',target.name,*extra]
    runpy.run_path(str(path),run_name='__main__')


if __name__=='__main__':main()
