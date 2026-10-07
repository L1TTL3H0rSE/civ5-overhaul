"""Toolchain for building the Vox Populi DLL inside this folder, without installing anything on the machine.

What Vox Populi's own build server does (vp-src/.github/workflows/build_vp.yml) is: install the Windows SDK 7.0
and 7.1 packages (the SDK 7.0 one includes the Visual C++ 2008 headers and libraries the game's DLL must be built
against), then run vp-src/build_vp_clang_sdk.py with clang-cl and lld-link from LLVM. Here the same MSI packages
are only unpacked ("administrative install" into a folder), LLVM is unpacked next to them, and a copy of the build
script is pointed at these folders.

    python setup.py unpack        unpack the downloaded images (dl/*.iso) and LLVM archive into sdk7.0, sdk7.1, llvm
    python setup.py build [--config release|debug] [--civs 43] [--llvm llvm19]   build the DLL (default: debug)
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VP = os.path.join(os.path.dirname(HERE), 'vp-src')
SEVENZIP = r'C:\Program Files\7-Zip\7z.exe'
ISOS = {'sdk70.iso': 'sdk7.0', 'sdk71.iso': 'sdk7.1'}
MSIS = ('WinSDK/WinSDK_x86.msi', 'WinSDKBuild/WinSDKBuild_x86.msi', 'WinSDKInterop/WinSDKInterop_x86.msi',
        'WinSDKTools/WinSDKTools_x86.msi', 'WinSDKWin32Tools/WinSDKWin32Tools_x86.msi', 'vc_stdx86/vc_stdx86.msi')


def unpack():
    for iso, target in ISOS.items():
        src = os.path.join(HERE, 'dl', iso)
        if not os.path.exists(src):
            print('missing', src)
            continue
        files = os.path.join(HERE, 'dl', target)
        if not os.path.isdir(files):
            subprocess.run([SEVENZIP, 'x', '-y', f'-o{files}', src], check=True, stdout=subprocess.DEVNULL)
        out = os.path.join(HERE, target)
        for msi in MSIS:
            path = os.path.join(files, 'Setup', *msi.split('/'))
            if os.path.exists(path):        # administrative install = unpack into a folder, no admin rights needed
                print('unpacking', msi, flush=True)
                subprocess.run(['msiexec', '/a', path, '/qn', f'TARGETDIR={out}'], check=True, timeout=1800)
        print(target, 'done:', [d for d in os.listdir(out)] if os.path.isdir(out) else 'nothing')


NOINLINE = {                            # variadic functions LLVM 23 inlines and then loses the arguments of (seen in DllMain)
    r'CvGameCoreDLLUtil\include\CvString.h': ('static bool format(std::string & out, const char * fmt, ...);',
                                               'static CvString format(const char * fmt, ...);',
                                               'void Format( const char* lpszFormat, ... );'),
    r'CvGameCoreDLL_Expansion2\CustomMods.h': ('int eventHook(const char* szName, const char* p, ...);',
                                                'int eventTestAll(const char* szName, const char* p, ...);',
                                                'int eventTestAny(const char* szName, const char* p, ...);',
                                                'int eventAccumulator(int& iValue, const char* szName, const char* p, ...);'),
}


def patch_sources(on):
    """mark (or unmark) the variadic wrappers noinline: the only change made to the VP sources, idempotent"""
    for rel, decls in NOINLINE.items():
        path = os.path.join(VP, rel)
        text = open(path, encoding='latin-1', newline='').read()
        for decl in decls:
            assert text.count(decl) == 1, (rel, decl)
            text = text.replace('__declspec(noinline) ' + decl, decl)
            if on:
                text = text.replace(decl, '__declspec(noinline) ' + decl)
        open(path, 'w', encoding='latin-1', newline='').write(text)


def build(args):
    """the VP clang build script with its machine paths replaced by this folder's.
    --civs 43 builds the "43 Civs" variant; --llvm <dir> picks the LLVM to use (default llvm, 23.1.3).
    LLVM 23 is newer than the clang of VP's build server and needs workarounds: it calls runtime functions Visual C++
    2008 does not have (sized deallocation, thread-safe statics, __std_terminate), and it rewrites variadic wrappers
    (CvString::format) so that their arguments are lost - with LTO even when they are noinline. So with LLVM 23 the
    wrappers are marked noinline and LTO is off."""
    opt = lambda name: args.pop(args.index(name) + 1) if name in args else None
    civs, llvm = opt('--civs'), opt('--llvm') or 'llvm'
    args = [a for a in args if a not in ('--civs', '--llvm')]
    bindir = os.path.join(HERE, llvm, 'bin')
    version = subprocess.run([os.path.join(bindir, 'clang-cl.exe'), '--version'], capture_output=True, text=True).stdout
    major = int(re.search(r'clang version (\d+)', version).group(1))
    patch_sources(False)                # undoes the noinline experiment if a previous run left it
    sdk = os.path.join(HERE, 'sdk7.0', 'Program Files', 'Microsoft SDKs', 'Windows', 'v7.0')
    vc = os.path.join(HERE, 'sdk7.0', 'Program Files', 'Microsoft Visual Studio 9.0', 'Vc7')   # "VC" once installed
    assert os.path.isdir(os.path.join(sdk, 'Include')) and os.path.isdir(os.path.join(vc, 'include')), 'run unpack first'
    script = open(os.path.join(VP, 'build_vp_clang_sdk.py'), encoding='utf-8').read()
    edits = [(r'C:\Program Files (x86)\Microsoft SDKs\Windows', os.path.dirname(sdk)),
             (r'C:\Program Files (x86)\Microsoft Visual Studio 9.0\VC', vc),
             ("subprocess.run('update_commit_id.bat'", "subprocess.run(['cmd', '/c', str(PROJECT_DIR / 'update_commit_id.bat')]"),  # a .bat needs cmd
             ("src = PROJECT_DIR.joinpath('clang.cpp')", f"src = Path(r'{os.path.join(HERE, 'clang.cpp')}')"),
             ("'/Zi', '/FS']", "'/Zi', '/FS', '/Zc:sizedDealloc-', '/Zc:threadSafeInit-'" + (f", '/DMOD_GLOBAL_MAX_MAJOR_CIVS={civs}'" if civs else '') + "]")]
    # The real bug of the VP script: the SDK headers are passed with -external:I, which puts Visual C++ 2008's vadefs.h
    # in front of clang's own, and its va_start (pointer arithmetic on the last named parameter) gives garbage varargs
    # once clang optimises. INCLUDE (set by the script too) keeps clang's builtin va_start first.
    edits.append(('''    for include_path in INCLUDE_PATHS:\n        args.append(f'-external:I"{include_path}"')\n''', ''))
    if major < 23:                      # an error since clang 18 that VP's own suppress list only has as a TODO
        edits.append(("    # 'enum-constexpr-conversion', # TODO: #9786", "    'enum-constexpr-conversion',"))
    for old, new in edits:
        assert script.count(old) in (1, 2, 3), f'the VP build script changed: {old!r}'
        script = script.replace(old, new)
    local = os.path.join(HERE, 'build_vp_clang_local.py')
    open(local, 'w', encoding='utf-8').write(script)
    print('LLVM', major, 'from', bindir, '| civs', civs or 22)
    env = dict(os.environ, PATH=bindir + os.pathsep + os.environ['PATH'])
    return subprocess.run([sys.executable, local] + args, cwd=VP, env=env).returncode


if __name__ == '__main__':
    if sys.argv[1] == 'unpack':
        unpack()
    elif sys.argv[1] == 'build':
        sys.exit(build(sys.argv[2:]))
