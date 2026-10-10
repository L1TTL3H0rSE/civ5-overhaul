"""Build only the CL2 probe against the already built private x64 bundle."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HOST = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOST))
import memory_gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=HOST/'out/x64-43')
    parser.add_argument('--toolchain', type=Path, default=HOST.parents[1]/'civ5/toolchain')
    args = parser.parse_args()
    out, tc = args.bundle.resolve(), args.toolchain.resolve()
    sdk = tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
    vc = tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
    env = dict(os.environ, INCLUDE=f'{sdk/"Include"};{vc/"include"};{HOST/"work/r1/lua-5.1.5/src"}')
    report = dict(commands=[], completed=False)
    def call(name, command):
        memory_gate.wait(name, out/'memory-gates.jsonl')
        command = list(map(str, command))
        child = subprocess.run(command, env=env, capture_output=True, text=True)
        (out/(name+'.log')).write_text(child.stdout+child.stderr, encoding='utf-8')
        report['commands'].append(dict(name=name, argv=command, exit=child.returncode))
        if child.returncode:
            raise RuntimeError(child.stdout+child.stderr)
    try:
        obj = out/'cl2_probe.obj'
        call('cl2-probe-compile', [tc/'llvm19/bin/clang-cl.exe', '-m64', '/c', '/MD', '/EHsc', '/O1',
            '/Zc:wchar_t', '/Zc:sizedDealloc-', '/Zc:threadSafeInit-', '/D_SECURE_SCL=0',
            '/D_HAS_ITERATOR_DEBUGGING=0', '/D_CRT_SECURE_NO_WARNINGS',
            HOST/'cl2_probe/main.cpp', '/Fo'+str(obj)])
        call('cl2-probe-link', [tc/'llvm19/bin/lld-link.exe', '/MACHINE:x64', '/SUBSYSTEM:CONSOLE',
            '/OPT:REF', '/OPT:ICF', '/INCREMENTAL:NO', '/NODEFAULTLIB:libcmt.lib', '/NODEFAULTLIB:libcpmt.lib',
            '/MANIFEST:EMBED', '/MANIFESTINPUT:'+str(out/'host-amd64.manifest'), '/OUT:'+str(out/'cl2_probe.exe'),
            '/LIBPATH:'+str(vc/'lib/amd64'), '/LIBPATH:'+str(sdk/'Lib/x64'),
            'msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', 'psapi.lib', obj, out/'r1_lua.lib', out/'civ5core64.lib'])
        report['sha256'] = hashlib.sha256((out/'cl2_probe.exe').read_bytes()).hexdigest()
        build = json.loads((out/'build.json').read_text())
        command = [*build['compile_flags'], '/I'+str(tc/'sqlite-3071700'),
                   str(HOST/'cl2_probe/reference.cpp'), '/Fo'+str(out/'cl2_reference.obj')]
        call('cl2-reference-compile', command)
        response = (out/'civ5host64.rsp').read_text().replace(str(out/'host.obj'), str(out/'cl2_reference.obj'))
        response = response.replace(str(out/'civ5host64.exe'), str(out/'cl2_reference.exe'))
        (out/'cl2_reference.rsp').write_text(response)
        call('cl2-reference-link', [tc/'llvm19/bin/lld-link.exe', '@'+str(out/'cl2_reference.rsp'), out/'civ5host64-abort.obj'])
        report['reference_sha256'] = hashlib.sha256((out/'cl2_reference.exe').read_bytes()).hexdigest()
        report['completed'] = True
    finally:
        (out/'cl2-probe-build.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
