"""Builds the headless host: python build.py [--llvm llvm19] [--run <args for host.exe>]

Same compiler, headers and libraries as the Vox Populi DLL build (toolchain/setup.py), so that the classes shared
with the DLL (std::string, CvString, FireWorks containers) have the same layout. Output: host/out/civ5host.exe.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# vp-src and toolchain are not in git; a worktree points at the main checkout's copies (read-only) through the env
VP = os.environ.get('CIV5_VP_SRC') or os.path.join(ROOT, 'vp-src')
TC = os.environ.get('CIV5_TOOLCHAIN') or os.path.join(ROOT, 'toolchain')
SDK = os.path.join(TC, 'sdk7.0', 'Program Files', 'Microsoft SDKs', 'Windows', 'v7.0')
VC = os.path.join(TC, 'sdk7.0', 'Program Files', 'Microsoft Visual Studio 9.0', 'Vc7')
OUT = os.path.join(HERE, 'out')
INCLUDE_DIRS = ['CvGameCoreDLL_Expansion2', 'CvWorldBuilderMap/include', 'CvGameCoreDLLUtil/include', 'CvLocalization/include',
                'CvGameDatabase/include', 'FirePlace/include', 'FirePlace/include/FireWorks', 'ThirdPartyLibs/Lua51/include']
DEFINES = ['FXS_IS_DLL', 'WIN32', '_WINDOWS', 'EXTERNAL_PAUSING', 'FINAL_RELEASE', '_CRT_SECURE_NO_WARNINGS', 'STRONG_ASSUMPTIONS',
           'NDEBUG', 'VPRELEASE_ERRORMSG', 'MOD_GLOBAL_MAX_MAJOR_CIVS=43']
LIBS = ['CvGameCoreDLLUtil/lib/CvGameCoreDLLUtilWin32.lib', 'CvLocalization/lib/CvLocalizationWin32.lib',
        'CvGameDatabase/lib/CvGameDatabaseWin32.lib', 'FirePlace/lib/FireWorksWin32.obj', 'FirePlace/lib/FLuaWin32.lib',
        'ThirdPartyLibs/Lua51/lib/lua51_Win32.lib', 'winmm.lib', 'kernel32.lib', 'user32.lib', 'advapi32.lib', 'shell32.lib',
        'ole32.lib', 'msvcrt.lib', 'msvcprt.lib', 'delayimp.lib']
# the game's own DLLs are found through SetDllDirectory at run time, so they must not be bound at load time
DELAYLOAD = ['CvGameDatabaseWin32Final Release.dll', 'CvLocalizationWin32Final Release.dll', 'lua51_Win32.dll']
SOURCES = ['host.cpp', 'fireworks.cpp', 'save.cpp', 'db_read.cpp', os.path.join(TC, 'clang.cpp')]   # the same clang runtime shims the DLL build needs


def build(llvm='llvm19'):
    bindir = os.path.join(TC, llvm, 'bin')
    env = dict(os.environ, PATH=bindir + os.pathsep + os.environ['PATH'],
               INCLUDE=f'{SDK}\\Include;{VC}\\include', LIB=f'{SDK}\\Lib;{VC}\\lib')
    os.makedirs(OUT, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'gen_stubs.py')], check=True)
    cl = [os.path.join(bindir, 'clang-cl.exe'), '-m32', '-msse3', '/c', '/MD', '/EHsc', '/fp:precise', '/Zc:wchar_t', '/Zi', '/Od', '/Oy-',
          '/Zc:sizedDealloc-', '/Zc:threadSafeInit-', '-Wno-invalid-offsetof', '-Wno-tautological-constant-out-of-range-compare',
          '-Wno-comment', '-Wno-enum-constexpr-conversion', '-Wno-c++11-narrowing', '-Wno-overloaded-virtual']
    cl += [f'/D{d}' for d in DEFINES] + [f'/I{os.path.join(VP, d)}' for d in INCLUDE_DIRS]
    objs = []
    for src in SOURCES:
        obj = os.path.join(OUT, os.path.basename(src).replace('.cpp', '.obj'))
        subprocess.run(cl + [os.path.join(HERE, src), f'/Fo{obj}', f'/Fd{OUT}\\host.pdb'], check=True, env=env, cwd=HERE)
        objs.append(obj)
    link = [os.path.join(bindir, 'lld-link.exe'), '/MACHINE:x86', '/DEBUG', '/SUBSYSTEM:CONSOLE', '/MANIFEST:EMBED', f'/MANIFESTINPUT:{HERE}\\host.manifest', f'/DEF:{HERE}\\host.def', '/FORCE:MULTIPLE',
            f'/OUT:{OUT}\\civ5host.exe', f'/PDB:{OUT}\\civ5host.pdb'] + [f'/DELAYLOAD:{d}' for d in DELAYLOAD]
    link += objs + [os.path.join(VP, l) if '/' in l else l for l in LIBS]
    subprocess.run(link, check=True, env=env, cwd=HERE)
    print('built', os.path.join(OUT, 'civ5host.exe'))


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:2] == ['--target', 'AMD64']:
        import build_x64
        sys.exit(build_x64.main(args[2:]))
    llvm = args.pop(args.index('--llvm') + 1) if '--llvm' in args else 'llvm19'
    args = [a for a in args if a != '--llvm']
    build(llvm)
    if args[:1] == ['--run']:
        sys.exit(subprocess.run([os.path.join(OUT, 'civ5host.exe')] + args[1:]).returncode)
