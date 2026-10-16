"""Compile selected host-owned objects with the private copied recipe; jobs 2."""
import argparse
import os
import subprocess
import time
from common import ROOT, WORK, BUNDLE, cl3, configure, gate
from host.cl5_probe.build import validate_output


def main(additional_commands=(),source_probe='cl10_probe'):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True)
    parser.add_argument('--jobs',type=int,choices=[2],required=True)
    parser.add_argument('commands',nargs='+',choices=['host','civ5core64','cl4_native','r1_closed_data',
        'civ5host64-link-final','civ5core64-link-final','CvGameCore_Expansion2-link-final']+list(additional_commands))
    args=parser.parse_args();configure()
    bundle=BUNDLE.resolve();recipe=cl3.read(bundle/'build.json')
    assert recipe['completed'] and recipe['jobs']==2 and recipe['major_civs']==43
    path=WORK/(args.name+'.json');assert not path.exists()
    tc=ROOT.with_name('civ5')/'toolchain'
    env=dict(os.environ,INCLUDE=str(tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0/Include')+';'+str(tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7/include'),CIV5_VP_SRC=recipe['vp'])
    report=dict(status='RUNNING',jobs=2,native_slots=1,commands=[],recipe=cl3.info(bundle/'build.json'))
    sources=sorted(p for folder in (ROOT/'host',ROOT/'host/core',ROOT/'host'/source_probe) for pattern in ('*.cpp','*.h','*.patch') for p in folder.glob(pattern))
    report['sources']=[cl3.info(p) for p in sources]
    try:
        if any(n in args.commands for n in ('host','civ5core64')):
            subprocess.run(['python',ROOT/'host/gen_stubs.py'],env=env,check=True)
        for name in args.commands:
            row=next(r for r in recipe['commands'] if r['name']==name);validate_output(row,bundle)
            gate(name,8192 if name=='CvGameCore_Expansion2-link-final' else 6144)
            start=time.perf_counter();child=subprocess.run(row['argv'],cwd=WORK,env=env,capture_output=True)
            log=WORK/(args.name+'-'+name+'.log');log.write_bytes(child.stdout+child.stderr)
            report['commands'].append(dict(name=name,argv=row['argv'],exit=child.returncode,seconds=time.perf_counter()-start,log=cl3.info(log)))
            if child.returncode:raise RuntimeError((child.stdout+child.stderr).decode('utf-8','replace')[-7000:])
        report['binaries']=[cl3.info(bundle/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        assert report['sources']==[cl3.info(p) for p in sources]
        report['status']='PASS'
    finally:
        if report['status']=='RUNNING':report['status']='FAIL'
        cl3.write(path,report)
    print('PASS',args.name)


if __name__=='__main__':main()
