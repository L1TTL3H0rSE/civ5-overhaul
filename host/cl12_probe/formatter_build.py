"""Build a small library-only formatter probe under the ordinary 6144 MB link gate."""
import argparse
import os
import subprocess
from common import ROOT,WORK,BUNDLE,cl3,configure,gate,copy


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();out=(WORK/args.name).resolve();out.mkdir()
    recipe=cl3.read(BUNDLE/'build.json');row=next(r for r in recipe['commands'] if r['name']=='r1_closed_data')
    command=[str(ROOT/'host/cl12_probe/formatter_main.cpp') if a.endswith('host\\r1_closed_data.cpp') else
        '/Fo'+str(out/'main.obj') if a.startswith('/Fo') else a for a in row['argv']]
    tc=ROOT.with_name('civ5')/'toolchain'
    env=dict(os.environ,INCLUDE=str(tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0/Include')+';'+
        str(tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7/include'),CIV5_VP_SRC=recipe['vp'])
    report=dict(status='RUNNING',commands=[],objects=[cl3.info(BUNDLE/n) for n in
        ('r1_closed_data.obj','db_x64.obj','r1_journal.obj','r1_varargs.obj','CvGameCore_Expansion2-abort.obj')],
        aborts='Retained fail-closed CL11-line unresolved entries, not success stubs; reaching one fails the native process')
    try:
        gate('CL12 library-only formatter compile',6144)
        child=subprocess.run(command,env=env,capture_output=True);(out/'compile.log').write_bytes(child.stdout+child.stderr)
        report['commands'].append(dict(argv=command,exit=child.returncode));assert child.returncode==0,(child.stdout+child.stderr).decode(errors='replace')
        link=[str(tc/'llvm19/bin/lld-link.exe'),'/MACHINE:x64','/DEBUG','/OPT:REF','/OPT:ICF',
            '/NODEFAULTLIB:libcmt.lib','/NODEFAULTLIB:libcpmt.lib','/MANIFEST:EMBED',
            '/MANIFESTINPUT:'+str(BUNDLE.resolve()/'host-amd64.manifest'),'/INCREMENTAL:NO','/SUBSYSTEM:CONSOLE',
            '/OUT:'+str(out/'formatter.exe'),'/LIBPATH:'+str(tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7/lib/amd64'),
            '/LIBPATH:'+str(tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0/Lib/x64'),
            'msvcrt.lib','msvcprt.lib','kernel32.lib','user32.lib','winmm.lib','advapi32.lib','shell32.lib','ole32.lib','psapi.lib',
            str(out/'main.obj'),*[r['path'] for r in report['objects']],str(BUNDLE.resolve()/'r1_sqlite.lib'),str(BUNDLE.resolve()/'r1_lua.lib')]
        gate('CL12 library-only formatter link',6144)
        child=subprocess.run(link,env=env,capture_output=True);(out/'link.log').write_bytes(child.stdout+child.stderr)
        report['commands'].append(dict(argv=link,exit=child.returncode));assert child.returncode==0,(child.stdout+child.stderr).decode(errors='replace')
        copies=[]
        for name in ('r1_sqlite.dll','r1_lua.dll'):copy(BUNDLE/name,out/name,copies)
        report.update(status='PASS',copies=copies,executable=cl3.info(out/'formatter.exe'))
    finally:cl3.write(out/'build.json',report)


if __name__=='__main__':main()
