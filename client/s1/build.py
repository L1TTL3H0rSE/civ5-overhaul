"""Isolated Release AMD64/VC9 target. Sequential compile/link, gated individually."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
from support import HERE, ROOT, OUT, gate, owned, sha, write, check_profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT / 'build')
    parser.add_argument('--toolchain', type=Path, default=ROOT.parent / 'civ5/toolchain')
    args = parser.parse_args()
    check_profile()
    out = owned(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tc = args.toolchain.resolve()
    sdk = tc / 'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
    vc = tc / 'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
    env = dict(os.environ, INCLUDE=f'{sdk / "Include"};{vc / "include"};{HERE.parent / "src"}')
    manifest = out / 's1.manifest'
    if not manifest.exists():
        manifest.write_text('''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<dependency><dependentAssembly><assemblyIdentity type="win32" name="Microsoft.VC90.CRT" version="9.0.30729.9635" processorArchitecture="amd64" publicKeyToken="1fc8b3b9a1e18e3b"/></dependentAssembly></dependency>
<application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings><dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true</dpiAware></windowsSettings></application>
</assembly>''', encoding='utf-8')
    start = time.perf_counter()
    previous = json.loads((out / 'build.json').read_text()) if (out / 'build.json').exists() else {}
    report = dict(started=time.time(), completed=False, jobs=1, commands=[], inputs={}, memory_gates=[])
    if previous.get('configuration', {}).get('toolchain') == str(tc):
        report['compiler'] = previous['compiler']
    else:
        report['memory_gates'].append(gate('compiler version metadata'))
        report['compiler'] = subprocess.check_output([tc / 'llvm19/bin/clang-cl.exe', '--version'], text=True)
    if '19.1.7' not in report['compiler']:
        raise ValueError('S1b requires pinned clang-cl 19.1.7')
    sources = sorted(HERE.glob('*.cpp')) + [HERE.parent / 'src/common.cpp', HERE.parent / 'src/assets.cpp']
    headers = list(HERE.glob('*.h')) + [HERE.parent / 'src/common.h', HERE.parent / 'src/assets.h']
    flags = ['-m64', '/c', '/MD', '/EHsc', '/O2', '/Gy', '/Zc:wchar_t', '/Zc:sizedDealloc-',
             '/Zc:threadSafeInit-', '/D_SECURE_SCL=0', '/D_HAS_ITERATOR_DEBUGGING=0', '/D_CRT_SECURE_NO_WARNINGS',
             '/DNOMINMAX', '/DWINVER=0x0601', '/D_WIN32_WINNT=0x0601', '-Wno-deprecated-declarations']
    libs = ['msvcrt', 'msvcprt', 'kernel32', 'user32', 'gdi32', 'advapi32', 'ole32', 'd3d11', 'dxgi']
    config = dict(flags=flags, libs=libs, toolchain=str(tc), build_script=sha(__file__))

    def call(name, argv):
        report['memory_gates'].append(gate(name))
        begun = time.perf_counter()
        result = subprocess.run(list(map(str, argv)), env=env, capture_output=True, text=True)
        (out / (name + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
        report['commands'].append(dict(name=name, argv=list(map(str, argv)), exit=result.returncode,
                                       seconds=time.perf_counter()-begun))
        if result.returncode:
            raise RuntimeError((result.stdout + result.stderr)[-9000:])

    try:
        objects = []
        for source in sources:
            obj = out / (('reuse-' if source.parent != HERE else '') + source.stem + '.obj')
            dependencies = [source, *headers]
            changed = any(p.stat().st_mtime_ns > obj.stat().st_mtime_ns for p in dependencies) if obj.exists() else True
            if changed or config != previous.get('configuration') or not previous.get('completed'):
                call(obj.stem, [tc / 'llvm19/bin/clang-cl.exe', *flags, source, '/Fo' + str(obj)])
            objects.append(obj)
        exe = out / 's1.exe'
        if report['commands'] or not exe.exists():
            call('link', [tc / 'llvm19/bin/lld-link.exe', '/MACHINE:x64', '/SUBSYSTEM:CONSOLE', '/OPT:REF',
                '/OPT:ICF', '/INCREMENTAL:NO', '/NODEFAULTLIB:libcmt.lib', '/NODEFAULTLIB:libcpmt.lib',
                '/MANIFEST:EMBED', '/MANIFESTINPUT:' + str(manifest), '/OUT:' + str(exe),
                '/LIBPATH:' + str(vc / 'lib/amd64'), '/LIBPATH:' + str(sdk / 'Lib/x64'),
                *[lib + '.lib' for lib in libs], *objects])
        report.update(completed=True, executable_sha256=sha(exe), executable_bytes=exe.stat().st_size)
    finally:
        report.update(configuration=config, elapsed_seconds=time.perf_counter()-start)
        report['inputs'] = {str(p.relative_to(ROOT)): sha(p) for p in [*sources, *headers]}
        write(out / 'build.json', report)
    print(json.dumps({k:report[k] for k in ('completed', 'elapsed_seconds', 'executable_bytes', 'executable_sha256')}))


if __name__ == '__main__':
    main()
