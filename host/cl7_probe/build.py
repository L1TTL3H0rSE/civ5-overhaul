"""Build selected CL7 objects in its copied bundle, with unchanged two-job admission."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host import memory_gate
from host.cl5_probe.build import validate_output
from host.cl2_probe.run_host import info
from host import r1_stubs


def relocate(value, bundle):
    old=ROOT.with_name('civ5-cl6')
    return value.replace(str(old/'host/out/cl6'),str(bundle)).replace('D:\\civ5-cl6-20261011\\out\\cl6',str(bundle)).replace(str(old/'host'),str(ROOT/'host'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True)
    parser.add_argument('--jobs',type=int,choices=[2],required=True)
    parser.add_argument('commands',nargs='+',choices=['host','civ5core64','cl4_native','r1_closed_data',
        'civ5host64-link-final','civ5core64-link-final','CvGameCore_Expansion2-link-final','localization-abort'])
    args=parser.parse_args();work=ROOT/'host/work/cl7';bundle=(ROOT/'host/out/cl7').resolve()
    os.environ.update(CIV5_CL7_ROOT='D:/civ5-cl7-20261012',CIV5_CL4_DISK_GATE_LOG=str(work/'disk-gates.jsonl'))
    memory_gate.disk_wait('CL7 build recipe writes',work/'disk-gates.jsonl')
    recipe=json.loads((bundle/'build.json').read_text())
    assert recipe['completed'] and recipe['major_civs']==43 and recipe['jobs']==2
    for row in recipe['commands']: row['argv']=[relocate(arg,bundle) for arg in row['argv']]
    for path in bundle.glob('*.rsp'): path.write_text(relocate(path.read_text(),bundle))
    (bundle/'build.json').write_text(json.dumps(recipe,indent=2)+'\n')
    tc=ROOT.with_name('civ5')/'toolchain'
    env=dict(os.environ,INCLUDE=str(tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0/Include')+';'+str(tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7/include'),CIV5_VP_SRC=recipe['vp'])
    receipt=work/(args.name+'.json');assert not receipt.exists()
    report=dict(status='RUNNING',jobs=2,recipe=info(bundle/'build.json'),commands=[])
    try:
        if any(name in args.commands for name in ('host','civ5core64')):
            subprocess.run([sys.executable,ROOT/'host/gen_stubs.py'],env=env,check=True)
        files=set(subprocess.check_output(['git','ls-files','--','host'],cwd=ROOT,text=True).splitlines())
        files.update(subprocess.check_output(['git','ls-files','--others','--exclude-standard','--','host'],cwd=ROOT,text=True).splitlines())
        sources=[ROOT/name for name in sorted(files) if Path(name).suffix in ('.cpp','.h')]
        report['owned_sources_before']=[info(path) for path in sources]
        for name in args.commands:
            if name=='localization-abort':
                original=json.loads((bundle/'CvGameCore_Expansion2-abort.json').read_text())
                implemented='?PushArgument@String@Localization@@QEAA_NM@Z'
                assert sum(r['symbol']==implemented for r in original)==1
                remaining=[r['symbol'] for r in original if r['symbol']!=implemented]
                assembly=bundle/'CvGameCore_Expansion2-cl7-abort.s';obj=assembly.with_suffix('.obj')
                rows=r1_stubs.generate(remaining,assembly)
                assert [r['symbol'] for r in rows]==remaining
                assembly.with_suffix('.json').write_text(json.dumps(rows,indent=2)+'\n')
                row=dict(name=name,argv=[str(tc/'llvm19/bin/clang.exe'),'-target','x86_64-pc-windows-msvc','-c',str(assembly),'-o',str(obj)])
                link=next(r for r in recipe['commands'] if r['name']=='CvGameCore_Expansion2-link-final')
                link['argv'][-1]=str(obj)
                (bundle/'build.json').write_text(json.dumps(recipe,indent=2)+'\n')
                report['implemented_abort_replacement']=implemented
            else:
                row=next(row for row in recipe['commands'] if row['name']==name)
                validate_output(row,bundle)
            assert not any('civ5-cl6' in arg for arg in row['argv'])
            memory_gate.wait(name,work/'memory-gates.jsonl',8192 if name.startswith('CvGameCore') else 6144)
            start=time.perf_counter();child=subprocess.run(row['argv'],cwd=work,env=env,capture_output=True)
            (work/(args.name+'-'+name+'.log')).write_bytes(child.stdout+child.stderr)
            report['commands'].append(dict(name=name,argv=row['argv'],exit=child.returncode,seconds=time.perf_counter()-start))
            if child.returncode: raise RuntimeError((child.stdout+child.stderr).decode('utf-8','replace')[-8000:])
        report['binaries']=[info(bundle/name) for name in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        report['owned_sources_after']=[info(path) for path in sources]
        assert report['owned_sources_before']==report['owned_sources_after'],'owned sources changed during build'
        report['status']='PASS'
    finally:
        if report['status']=='RUNNING': report['status']='FAIL'
        receipt.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__': main()
