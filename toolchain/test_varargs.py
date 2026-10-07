"""Check for the bug that made every clang build of the VP DLL crash at startup: with the SDK headers given as
-external:I (as VP's own build script does), Visual C++ 2008's vadefs.h shadows clang's and va_start becomes pointer
arithmetic on the last named parameter, so optimised variadic wrappers (CvString::format, the sprintf_s template)
get garbage arguments. With the headers through INCLUDE, as setup.py does it, every line below must print the
expected text and exit 0; the -external:I variants show the garbage.

    python test_varargs.py [llvm19] [llvm]
"""
import os
import subprocess
import sys

T = os.path.dirname(os.path.abspath(__file__))
SDK = os.path.join(T, 'sdk7.0', 'Program Files', 'Microsoft SDKs', 'Windows', 'v7.0')
VC = os.path.join(T, 'sdk7.0', 'Program Files', 'Microsoft Visual Studio 9.0', 'Vc7')
BASE = ['-m32', '-msse3', '/c', '/MD', '/GS', '/EHsc', '/fp:precise', '/Zc:wchar_t', '/Zi', '/FS', '/Ox', '/Ob2', '/Zo',
        '/Zc:sizedDealloc-', '/Zc:threadSafeInit-', '/D_CRT_SECURE_NO_WARNINGS',
        '/I' + os.path.join(T, '..', 'vp-src', 'CvGameCoreDLLUtil', 'include'),
        '/I' + os.path.join(T, '..', 'vp-src', 'FirePlace', 'include'),
        '-external:I' + os.path.join(SDK, 'Include'), '-external:I' + os.path.join(VC, 'include')]


def trial(llvm, src, lto):
    env = dict(os.environ, LIB=os.path.join(VC, 'lib') + ';' + os.path.join(SDK, 'Lib'))
    env['INCLUDE'] = os.path.join(SDK, 'Include') + ';' + os.path.join(VC, 'include')
    if '-external' in ' '.join(BASE):
        env.pop('INCLUDE', None)
    obj, exe = os.path.join(T, 'work_t.obj'), os.path.join(T, 'work_t.exe')
    for f in (obj, exe):
        if os.path.exists(f):
            os.remove(f)
    cl = subprocess.run([os.path.join(T, llvm, 'bin', 'clang-cl.exe')] + BASE + (['-flto'] if lto else []) + [src, '/Fo' + obj],
                        env=env, capture_output=True, text=True)
    errors = [l for l in cl.stderr.splitlines() if 'error' in l][:2]
    if errors:
        return errors
    ln = subprocess.run([os.path.join(T, llvm, 'bin', 'lld-link.exe'), '/MACHINE:x86', '/SUBSYSTEM:CONSOLE', '/OUT:' + exe, obj,
                         'msvcrt.lib', 'msvcprt.lib'] + (['/LTCG'] if lto else []), env=env, capture_output=True, text=True)
    if not os.path.exists(exe):
        return ln.stderr.strip()[:200]
    run = subprocess.run([exe], capture_output=True, text=True)
    return run.stdout.strip(), run.returncode


if __name__ == '__main__':
    full = list(BASE)
    for llvm in sys.argv[1:] or ('llvm', 'llvm19'):
        for external in (True, False):
            BASE[:] = full if external else [f for f in full if not f.startswith('-external:I')]
            for src in ('test_varargs_format.cpp', 'test_varargs_sprintf.cpp'):
                for lto in (False, True):
                    print(llvm, '-external:I' if external else 'INCLUDE    ', 'LTO' if lto else '   ', src, trial(llvm, os.path.join(T, src), lto))
