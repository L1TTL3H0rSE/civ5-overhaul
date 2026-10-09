"""Compile and run the registry checks without loading a game engine."""
import os
from pathlib import Path
import subprocess

import build


def main():
    root = Path(__file__).resolve().parent
    out = root/'work/r4/registry-test'
    out.mkdir(parents=True, exist_ok=True)
    tc, vc, sdk = Path(build.TC), Path(build.VC), Path(build.SDK)
    env = dict(os.environ, INCLUDE=str(sdk/'Include')+';'+str(vc/'include'))
    manifest = out/'test.manifest'
    manifest.write_text((root/'host.manifest').read_text().replace('processorArchitecture="x86"', 'processorArchitecture="amd64"'))
    commands = [
        [tc/'llvm19/bin/clang-cl.exe', '-m64', '/c', '/MD', '/EHsc', '/O1', '/Zc:sizedDealloc-',
         '/D_SECURE_SCL=0', '/D_HAS_ITERATOR_DEBUGGING=0', root/'test_mod_registry.cpp', '/Fo'+str(out/'test.obj')],
        [tc/'llvm19/bin/lld-link.exe', '/MACHINE:x64', '/SUBSYSTEM:CONSOLE', '/OUT:'+str(out/'test.exe'),
         '/MANIFEST:EMBED', '/MANIFESTINPUT:'+str(manifest), '/LIBPATH:'+str(vc/'lib/amd64'),
         '/LIBPATH:'+str(sdk/'Lib/x64'), 'msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', out/'test.obj'],
        [out/'test.exe', root/'fixtures/r4_mods.json'],
    ]
    for command in commands:
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        print(result.stdout.strip())


if __name__ == '__main__':
    main()
