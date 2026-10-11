"""Recompile selected host-owned sources using the completed x64 build recipe."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host import memory_gate
from host.cl2_probe.run_host import info


def validate_output(row,out):
    for arg in row['argv']:
        if arg.startswith('/Fo'):
            assert Path(arg[3:]).resolve().parent==out,'compiler output leaves selected bundle'
        elif arg.startswith('@'):
            response=Path(arg[1:]).resolve()
            assert response.parent==out,'link response leaves selected bundle'
            match=re.search(r'(?i)/OUT:("[^"]+"|\S+)',response.read_text())
            assert match and Path(match[1].strip('"')).resolve().parent==out,'link output leaves selected bundle'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',action='store_true')
    parser.add_argument('--core-only',action='store_true')
    parser.add_argument('--name',required=True)
    parser.add_argument('--bundle',type=Path,default=ROOT/'host/out/x64-43')
    args=parser.parse_args()
    out=args.bundle.resolve(); work=ROOT/'host/work/cl5'
    assert (ROOT/'host/out').resolve() in out.parents
    build=json.loads((out/'build.json').read_text())
    assert build['completed'] and build['major_civs']==43 and build['jobs']==2
    tc=ROOT.with_name('civ5')/'toolchain'
    env=dict(os.environ,INCLUDE=str(tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0/Include')+';'+str(tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7/include'),
             CIV5_CL4_DISK_GATE_LOG=str(work/'disk-gates.jsonl'),CIV5_VP_SRC=build['vp'])
    os.environ['CIV5_CL4_DISK_GATE_LOG']=env['CIV5_CL4_DISK_GATE_LOG']
    assert not (args.native and args.core_only)
    if not args.core_only: subprocess.run([sys.executable,ROOT/'host/gen_stubs.py'],env=env,check=True)
    names=['civ5core64','civ5core64-link-final'] if args.core_only else ['host','civ5core64']+(['cl4_native','r1_closed_data'] if args.native else [])+['civ5host64-link-final','civ5core64-link-final']+(['CvGameCore_Expansion2-link-final'] if args.native else [])
    for name in names: validate_output(next(x for x in build['commands'] if x['name']==name),out)
    receipt=dict(status='RUNNING',jobs=1,recipe=info(out/'build.json'),commands=[])
    try:
        for name in names:
            row=next(x for x in build['commands'] if x['name']==name)
            memory_gate.wait(name,work/'memory-gates.jsonl',8192 if name.startswith('CvGameCore') else 6144)
            start=time.perf_counter()
            child=subprocess.run(row['argv'],env=env,capture_output=True)
            (work/f'{args.name}-{name}.log').write_bytes(child.stdout+child.stderr)
            receipt['commands'].append(dict(name=name,argv=row['argv'],exit=child.returncode,seconds=time.perf_counter()-start))
            if child.returncode:
                raise RuntimeError((child.stdout+child.stderr).decode('utf-8','replace')[-5000:])
        receipt['binaries']=[info(out/name) for name in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        receipt['status']='PASS'
    finally:
        if receipt['status']=='RUNNING': receipt['status']='FAIL'
        (work/f'{args.name}.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__=='__main__': main()
