"""Offline AMD64 client build. Never builds or runs gamecore or accesses game binaries."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--toolchain', type=Path, default=here.parents[1] / 'civ5/toolchain')
    parser.add_argument('--lua-dir', type=Path, default=here / 'out/core')
    parser.add_argument('--lua-include', type=Path, default=here.parents[1] / 'civ5/vp-src/ThirdPartyLibs/Lua51/include')
    parser.add_argument('--incremental', action='store_true', help='reuse only identity-checked objects from the preceding build')
    parser.add_argument('--target', choices=('client', 'preview'), default='client')
    args = parser.parse_args()
    tc = args.toolchain.resolve()
    sdk = tc / 'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
    vc = tc / 'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
    out = here / 'out'
    out.mkdir(exist_ok=True)
    from tools.sv_gate import commit_gate, disk_gate
    if args.target == 'preview':
        out = out / 'preview'
        out.mkdir(exist_ok=True)
    executable = out / ('civ5-preview.exe' if args.target == 'preview' else 'client.exe')
    sources = ([here / 'preview/main.cpp'] + [here / 'src' / (name + '.cpp') for name in
               ('common', 'render', 'play3d', 'c6_world', 'sv_gate', 'c5w_memory')]
               if args.target == 'preview' else sorted((here / 'src').glob('*.cpp')))
    disk_gate('client build')
    env = dict(os.environ, INCLUDE=f'{sdk / "Include"};{vc / "include"};{args.lua_include}')
    # C5w: SegmentHeap — the process and MSVCR90 heaps return freed memory (the NT/LFH heap kept 1.2-2.9 GB committed free)
    manifest = out / 'client.manifest'
    manifest.write_text('''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<dependency><dependentAssembly><assemblyIdentity type="win32" name="Microsoft.VC90.CRT" version="9.0.30729.9635" processorArchitecture="amd64" publicKeyToken="1fc8b3b9a1e18e3b"/></dependentAssembly></dependency>
<application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings><dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true</dpiAware><heapType xmlns="http://schemas.microsoft.com/SMI/2020/WindowsSettings">SegmentHeap</heapType></windowsSettings></application>
</assembly>''', encoding='utf-8')
    previous = json.loads((out / 'build.json').read_text()) if args.incremental and (out / 'build.json').exists() else {}
    report = dict(started=time.time(), completed=False, commands=[], inputs={}, memory_gates=[], objects={})
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    headers = {str(p.relative_to(here)): sha(p) for p in (here / 'src').glob('*.h')}
    same_headers = all(previous.get('inputs', {}).get(k) == v for k, v in headers.items())
    def call(name, argv):
        argv = list(map(str, argv))
        disk_gate(name)
        while True:
            gate = dict(command=name, time=time.time(), **commit_gate(6144))
            report['memory_gates'].append(gate)
            with (out / 'memory-gates.jsonl').open('a', encoding='utf-8') as log:
                log.write(json.dumps(gate) + '\n')
            print(f"MEMORY {name}: {gate['free_commit_mb']:.0f} MB free commit, {gate['expandable_commit_mb']:.0f} with Z: expansion, "
                  f"{gate['available_physical_mb']:.0f} MB physical; " + ('WAIT 60 s' if gate['wait_seconds'] else 'PASS'), flush=True)
            if not gate['wait_seconds']:
                break
            time.sleep(60)
        result = subprocess.run(argv, env=env, capture_output=True, text=True)
        (out / f'{name}.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        report['commands'].append(dict(name=name, argv=argv, exit=result.returncode))
        if result.returncode:
            raise RuntimeError((result.stdout + result.stderr)[-8000:])
    try:
        objects = []
        for source in sources:
            obj = out / (source.stem + '.obj')
            report['inputs'][str(source.relative_to(here))] = sha(source)
            command = [tc / 'llvm19/bin/clang-cl.exe', '-m64', '/c', '/MD', '/EHsc', '/O2',
                '/Zc:wchar_t', '/Zc:sizedDealloc-', '/Zc:threadSafeInit-', '/D_SECURE_SCL=0',
                '/D_HAS_ITERATOR_DEBUGGING=0', '/D_CRT_SECURE_NO_WARNINGS', '/DNOMINMAX',
                '/DWINVER=0x0601', '/D_WIN32_WINNT=0x0601', '-Wno-deprecated-declarations',
                source, '/Fo' + str(obj)]
            if args.target == 'preview':
                command += ['/Gy', '/DCIV5_TERRAIN_PREVIEW']
            old = previous.get('objects', {}).get(source.stem, {})
            reusable = (same_headers and old.get('argv') == list(map(str, command)) and obj.exists() and
                old.get('sha256') == sha(obj) and old.get('source_sha256') == report['inputs'][str(source.relative_to(here))] and
                old.get('include') == env['INCLUDE'])
            if reusable:
                report['commands'].append(dict(name=source.stem, argv=list(map(str, command)), exit=0, reused_object_sha256=old['sha256']))
            else:
                call(source.stem, command)
            report['objects'][source.stem] = dict(sha256=sha(obj), source_sha256=sha(source), argv=list(map(str, command)), include=env['INCLUDE'])
            objects.append(obj)
        libs = ['msvcrt', 'msvcprt', 'kernel32', 'user32', 'gdi32', 'advapi32', 'ole32', 'd3d11', 'dxgi']
        lua_sources = args.target != 'preview' and any('lua.h' in p.read_text(encoding='utf-8') for p in (here / 'src').glob('*'))
        if lua_sources:
            objects.append(args.lua_dir / 'r1_lua.lib')
            report['inputs']['r1_lua.lib'] = sha(args.lua_dir / 'r1_lua.lib')
            shutil.copy2(args.lua_dir / 'r1_lua.dll', out / 'r1_lua.dll')
            report['inputs']['r1_lua.dll'] = sha(out / 'r1_lua.dll')
        call('link', [tc / 'llvm19/bin/lld-link.exe', '/MACHINE:x64', '/SUBSYSTEM:CONSOLE',
            '/OPT:REF', '/OPT:ICF', '/INCREMENTAL:NO', '/NODEFAULTLIB:libcmt.lib', '/NODEFAULTLIB:libcpmt.lib',
            '/MANIFEST:EMBED', '/MANIFESTINPUT:' + str(manifest), '/OUT:' + str(executable),
            '/LIBPATH:' + str(vc / 'lib/amd64'), '/LIBPATH:' + str(sdk / 'Lib/x64'),
            *[x + '.lib' for x in libs], *objects])
        report.update(completed=True, executable_sha256=sha(executable))
        if args.target == 'preview':
            report['target'] = args.target
            for name in ('terrain', 'settlements'):
                scenario = here / 'preview' / 'scenarios' / (name + '.json')
                shutil.copy2(scenario, out / scenario.name)
                report['inputs'][scenario.relative_to(here).as_posix()] = sha(scenario)
        print('PASS AMD64', executable.name, report['executable_sha256'])
    finally:
        for source in (here / 'src').glob('*.h'):
            report['inputs'][str(source.relative_to(here))] = sha(source)
        report['elapsed_seconds'] = time.time() - report['started']
        (out / 'build.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
