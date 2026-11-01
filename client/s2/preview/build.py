"""Build the isolated preview sequentially; no scene is run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--toolchain', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.drive.lower() != 'd:' or out.exists():
        raise ValueError('output must be a new directory on D:')
    out.mkdir(parents=True)
    tc = args.toolchain.resolve()
    sdk = tc / 'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
    vc = tc / 'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
    clang, linker = tc / 'llvm19/bin/clang-cl.exe', tc / 'llvm19/bin/lld-link.exe'
    version = subprocess.check_output([str(clang), '--version'], text=True)
    if 'clang version 19.1.7' not in version:
        raise ValueError('clang version must be 19.1.7')
    env = dict(os.environ, INCLUDE=f'{sdk / "Include"};{vc / "include"};{ROOT / "client/src"}')
    manifest = out / 'preview.manifest'
    manifest.write_text('''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0"><dependency><dependentAssembly><assemblyIdentity type="win32" name="Microsoft.VC90.CRT" version="9.0.30729.9635" processorArchitecture="amd64" publicKeyToken="1fc8b3b9a1e18e3b"/></dependentAssembly></dependency></assembly>''', encoding='utf8')
    report = {'commands': [], 'gates': [], 'completed': False, 'compiler': version}

    def call(name, argv):
        while True:
            ps = '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit-$_.CommittedBytes)/1MB })'
            free = float(subprocess.check_output(['powershell', '-NoProfile', '-Command', ps], text=True).strip().replace(',', '.'))
            c = shutil.disk_usage('C:/').free / 2**30
            d = shutil.disk_usage('D:/').free / 2**30
            ok = free >= 6144 and c >= 30 and d >= 100
            report['gates'].append(dict(command=name, free_commit_mib=free, c_free_gib=c, d_free_gib=d, admitted=ok))
            (out / 'gates.json').write_text(json.dumps(report['gates'], indent=2), encoding='utf8')
            if ok:
                break
            print(f'{name}: waiting for resources', flush=True)
            time.sleep(60)
        argv = list(map(str, argv))
        result = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True)
        (out / f'{name}.log').write_text(result.stdout + result.stderr, encoding='utf8')
        report['commands'].append({'name': name, 'argv': argv, 'exit': result.returncode})
        if result.returncode:
            raise RuntimeError(f'{name} failed; see {out / (name + ".log")}')

    flags = ['-m64', '/c', '/MD', '/EHsc', '/O2', '/Gy', '/fp:strict', '/Zc:wchar_t',
             '/Zc:sizedDealloc-', '/Zc:threadSafeInit-', '/D_SECURE_SCL=0',
             '/D_HAS_ITERATOR_DEBUGGING=0', '/D_CRT_SECURE_NO_WARNINGS', '/DNOMINMAX',
             '/DWINVER=0x0601', '/D_WIN32_WINNT=0x0601', '-Wno-deprecated-declarations']
    sources = [HERE / 'preview.cpp', ROOT / 'client/src/common.cpp', ROOT / 'client/src/sv_gate.cpp']
    try:
        objects = []
        for source in sources:
            obj = out / (source.stem + '.obj')
            call(source.stem, [clang, *flags, source, '/Fo' + str(obj)])
            objects.append(obj)
        exe = out / 'preview.exe'
        call('link', [linker, '/MACHINE:x64', '/SUBSYSTEM:CONSOLE', '/OPT:REF', '/OPT:ICF',
                      '/INCREMENTAL:NO', '/NODEFAULTLIB:libcmt.lib', '/NODEFAULTLIB:libcpmt.lib',
                      '/MANIFEST:EMBED', '/MANIFESTINPUT:' + str(manifest), '/OUT:' + str(exe),
                      '/LIBPATH:' + str(vc / 'lib/amd64'), '/LIBPATH:' + str(sdk / 'Lib/x64'),
                      'msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', 'user32.lib', 'gdi32.lib',
                      'advapi32.lib', 'ole32.lib', 'd3d11.lib', 'dxgi.lib', *objects])
        report.update(completed=True, executable_sha256=sha(exe), sources={str(p.relative_to(ROOT)): sha(p) for p in sources})
    finally:
        (out / 'build.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print('PASS build', report['executable_sha256'])


if __name__ == '__main__':
    main()



