"""Compile/run positive journal rollover controls, comparing legacy and opt-in bytes."""
import argparse
from collections import Counter
import json
import os
import subprocess
import time
from common import ROOT, WORK, BUNDLE, cl3, configure, gate


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True)
    parser.add_argument('--jobs',type=int,choices=[2],required=True)
    args=parser.parse_args(); configure()
    out=WORK/args.name; out.mkdir()
    recipe=cl3.read(BUNDLE/'build.json')
    original=next(r['argv'] for r in recipe['commands'] if r['name']=='r1_journal')
    obj=out/'journal-stream.obj'; exe=out/'journal-stream.exe'
    source=out/'journal-stream.cpp'
    # Clang's exception-cleanup entry on the VC90 CRT; no control deliberately calls it.
    source.write_text('#include <cstdlib>\nextern \"C\" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }\n'+
        (ROOT/'host/cl9_probe/journal_stream.cpp').read_text(encoding='utf-8').replace('#include \"../r1_journal.h\"','#include \"r1_journal.h\"'),encoding='utf-8')
    compile_args=[str(source) if a.endswith('r1_journal.cpp') else
                  '/Fo'+str(obj) if a.startswith('/Fo') else a for a in original]
    tc=ROOT.with_name('civ5')/'toolchain'
    sdk=tc/'sdk7.0/Program Files'
    env=dict(os.environ,INCLUDE=str(sdk/'Microsoft SDKs/Windows/v7.0/Include')+';'+str(sdk/'Microsoft Visual Studio 9.0/Vc7/include'))
    link_args=[str(tc/'llvm19/bin/lld-link.exe'),'/MACHINE:x64','/SUBSYSTEM:CONSOLE',
        '/NODEFAULTLIB:libcmt.lib','/NODEFAULTLIB:libcpmt.lib','/OUT:'+str(exe),
        '/MANIFEST:EMBED','/MANIFESTINPUT:'+str(BUNDLE/'host-amd64.manifest'),
        '/LIBPATH:'+str(sdk/'Microsoft Visual Studio 9.0/Vc7/lib/amd64'),
        '/LIBPATH:'+str(sdk/'Microsoft SDKs/Windows/v7.0/Lib/x64'),
        str(obj),str(BUNDLE/'r1_journal.obj'),'msvcrt.lib','msvcprt.lib','kernel32.lib']
    report=dict(status='RUNNING',jobs=2,simultaneous_compilers=1,build=[],rows=[],
        sources=[cl3.info(ROOT/p) for p in ('host/cl9_probe/journal_stream.cpp','host/r1_journal.cpp','host/r1_journal.h')],
        generated_source=cl3.info(source),harness=cl3.info(__file__),journal_object=cl3.info(BUNDLE/'r1_journal.obj'),
        excluded='Inherited unsupported/multithread/failure controls terminate the process and remain NOT RUN.')
    try:
        for name,command in [('compile',compile_args),('link',link_args)]:
            gate('CL9 journal positive-control '+name)
            start=time.perf_counter(); child=subprocess.run(command,cwd=out,env=env,capture_output=True)
            (out/(name+'.log')).write_bytes(child.stdout+child.stderr)
            report['build'].append(dict(command=command,exit=child.returncode,seconds=time.perf_counter()-start))
            assert child.returncode==0,(child.stdout+child.stderr).decode('utf-8','replace')[-3000:]
        for mode in (0,1,2):
            for persistent in (0,1):
                previous=None
                for fast in (0,1):
                    label=f'mode{mode}-persistent{persistent}-fast{fast}'
                    path=out/(label+'.jsonl'); assert not path.exists()
                    gate('CL9 journal positive-control '+label)
                    child_env=dict(os.environ,CIV5_R1_JOURNAL=str(path),CIV5_R1_JOURNAL_SUMMARY=str(mode),
                        CIV5_R1_JOURNAL_PERSISTENT=str(persistent),CIV5_CL9_FAST_JOURNAL=str(fast),CIV5_R7_PERF='0')
                    start=time.perf_counter(); child=subprocess.run([exe],cwd=out,env=child_env,capture_output=True)
                    elapsed=time.perf_counter()-start; assert child.returncode==0,child.stderr
                    data=path.read_bytes(); records=[json.loads(line) for line in data.splitlines()]
                    actual=Counter()
                    for record in records:
                        if record['event']=='summary':
                            assert sum(record['args']['counts'].values())==record['args']['calls']
                            actual.update(record['args']['counts'])
                        elif record['event']=='call': actual[record['symbol']]+=1
                    assert actual==Counter({'Database::Step':65539,'Database::Reset':1,
                                            'Localization::Lookup':7,'FLua::Get':65537}),actual
                    assert sum(r['event']=='call' and r['args']==[3] for r in records)==1
                    assert records[-1]==dict(event='notice',symbol='fixture.done',args=[])
                    if previous is not None: assert data==previous,'Optimized journal bytes differ: '+label
                    report['rows'].append(dict(name=label,status='PASS',seconds=elapsed,file=cl3.info(path),
                        records=len(records),same_as_legacy=previous is not None))
                    previous=data; cl3.write(out/'run.json',report)
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error)); raise
    finally: cl3.write(out/'run.json',report)


if __name__=='__main__': main()
