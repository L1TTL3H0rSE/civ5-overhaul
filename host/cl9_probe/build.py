"""Serial incremental compile/link using the copied CL8 recipe (jobs budget 2)."""
import argparse
import os
import subprocess
import sys
import time
from common import ROOT, WORK, BUNDLE, cl3, configure, gate
from host.cl5_probe.build import validate_output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    parser.add_argument('--jobs', type=int, choices=[2], required=True)
    parser.add_argument('commands', nargs='+', choices=['host','civ5core64','cl4_native','cl9_city','r1_closed_data','save','r1_journal',
        'civ5host64-link-final','civ5core64-link-final','CvGameCore_Expansion2-link-final'])
    args=parser.parse_args(); configure()
    recipe=cl3.read(BUNDLE/'build.json')
    assert recipe['completed'] and recipe['jobs']==2 and recipe['major_civs']==43
    report=dict(status='RUNNING', jobs=2, simultaneous_compilers=1, commands=[], recipe=cl3.info(BUNDLE/'build.json'))
    path=WORK/(args.name+'.json'); assert not path.exists()
    tc=ROOT.with_name('civ5')/'toolchain'
    env=dict(os.environ, INCLUDE=str(tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0/Include')+';'+str(tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7/include'), CIV5_VP_SRC=recipe['vp'])
    try:
        if any(n in args.commands for n in ('host','civ5core64')):
            subprocess.run([sys.executable,ROOT/'host/gen_stubs.py'],env=env,check=True)
        sources = {p for directory in (ROOT/'host', ROOT/'host/core', ROOT/'host/cl9_probe')
                   for pattern in ('*.cpp','*.h','*.patch') for p in directory.glob(pattern)}
        if recipe.get('cl9_native_patch'):
            from pathlib import Path
            sources.add(Path(recipe['cl9_native_patch']['patched_source']['path']))
        sources=sorted(sources)
        report['sources'] = [cl3.info(p) for p in sources]
        for name in args.commands:
            row=next(r for r in recipe['commands'] if r['name']==name)
            validate_output(row,BUNDLE)
            gate(name,8192 if name=='CvGameCore_Expansion2-link-final' else 6144)
            start=time.perf_counter()
            child=subprocess.run(row['argv'],cwd=WORK,env=env,capture_output=True)
            log=WORK/(args.name+'-'+name+'.log'); log.write_bytes(child.stdout+child.stderr)
            report['commands'].append(dict(name=name,argv=row['argv'],exit=child.returncode,
                seconds=time.perf_counter()-start,log=cl3.info(log)))
            if child.returncode: raise RuntimeError((child.stdout+child.stderr).decode('utf-8','replace')[-6000:])
        report['binaries']=[cl3.info(BUNDLE/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll')]
        assert report['sources'] == [cl3.info(p) for p in sources], 'Sources changed during the serial build'
        report['status']='PASS'
    finally:
        if report['status']=='RUNNING': report['status']='FAIL'
        cl3.write(path,report)
    print('PASS',args.name)


if __name__=='__main__': main()
