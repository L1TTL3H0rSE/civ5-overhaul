"""P3.0 import boundary; optional native read-only database comparison with pinned SQLite 3.7.17.

Default mode only links tiny DLLs. --read-db opens private copies in x86/x64, without starting VP or Civ V.
Uses the existing host toolchain and CIV5_VP_SRC / CIV5_TOOLCHAIN overrides.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import build

SOURCE = '''#include "CvGameDatabase.h"
extern "C" __declspec(dllexport)
bool probe_db_execute(const Database::Connection* connection,
                      Database::Results* results, const char* sql) {
    return connection->Execute(*results, sql, -1);
}
'''
X86_SYMBOL = '?Execute@Connection@Database@@QBE_NAAVResults@2@PBDH@Z'
X64_SYMBOL = '__imp_?Execute@Connection@Database@@QEBA_NAEAVResults@2@PEBDH@Z'
DLL = 'CvGameDatabaseWin32Final Release.dll'
SQLITE_URL = 'https://www.sqlite.org/2013/sqlite-amalgamation-3071700.zip'
SQLITE_SHA256 = {
    'sqlite-amalgamation-3071700.zip': '022ef41bd83a1333faf40dc8f1f8469205f4a18c30dc5e137889ba7ea924ef30',
    'sqlite3.c': '38286d912279110582e1eb2dcc3758e8eec504c613dee1c739d77bd3b84c110b',
    'sqlite3.h': 'd00d21c50f6a13582182106be5cc35f563b6ed392c9da7b567e3f5fdeda07ee6',
}
SQLITE_DEFINES = ['SQLITE_OMIT_AUTHORIZATION', 'SQLITE_OMIT_AUTOINIT', 'SQLITE_OMIT_DEPRECATED',
                  'SQLITE_OMIT_PROGRESS_CALLBACK', 'SQLITE_OMIT_TCL_VARIABLE', 'SQLITE_TEMP_STORE=2', 'SQLITE_THREADSAFE=1']

def verify_sqlite(directory):
    hashes = {}
    for name, expected in SQLITE_SHA256.items():
        path = Path(directory)/name
        if not path.is_file():
            raise RuntimeError(f'missing pinned SQLite input {path}; fetch {SQLITE_URL} and extract sqlite3.c/sqlite3.h here')
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        if hashes[name] != expected:
            raise RuntimeError(f'SQLite SHA256 mismatch: {path}: {hashes[name]} != {expected}')
    return hashes

def build_reader(out):
    """Native AMD64 consumer + selected Database implementation; no Firaxis libraries linked."""
    out = Path(out)
    tc, vp = Path(build.TC), Path(build.VP)
    sqlite = tc/'sqlite-3071700'
    sqlite_hashes = verify_sqlite(sqlite)
    env = dict(os.environ, INCLUDE=str(Path(build.SDK)/'Include')+';'+str(Path(build.VC)/'include'))
    objects=[]
    commands=[]
    for name in ('sqlite3', 'db_read', 'db_x64'):
        obj=out/(name+'.obj')
        source = sqlite/'sqlite3.c' if name=='sqlite3' else Path(__file__).parent/(name+'.cpp')
        command=[str(tc/'llvm19/bin/clang-cl.exe'), '-m64', '/c', '/MT', '/Od', '/fp:precise', '/EHsc', '/GS-', '/GR-', '/Zl',
                 '/Zc:wchar_t', '/Zc:sizedDealloc-', '/Zc:threadSafeInit-', '/D_CRT_SECURE_NO_WARNINGS', '/DCIV5_DB_X64', '/DCvGameDatabaseAPI=',
                 *('/D'+value for value in SQLITE_DEFINES), '/I'+str(sqlite),
                 '/I'+str(vp/'CvGameDatabase/include'), str(source), '/Fo'+str(obj)]
        result=subprocess.run(command,env=env,capture_output=True,text=True)
        (out/(name+'-build.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
        commands.append(dict(argv=command,exit=result.returncode))
        if result.returncode: raise RuntimeError('x64 '+name+' compile failed; see build log')
        objects.append(str(obj))
    exe=out/'db-read-x64.exe'
    command=[str(tc/'llvm19/bin/lld-link.exe'), '/MACHINE:x64', '/SUBSYSTEM:CONSOLE', '/OUT:'+str(exe),
             *objects, '/LIBPATH:'+str(Path(build.VC)/'lib/amd64'), '/LIBPATH:'+str(Path(build.SDK)/'Lib/x64'),
             'libcmt.lib', 'libcpmt.lib', 'kernel32.lib']
    result=subprocess.run(command,env=env,capture_output=True,text=True)
    (out/'db-link.log').write_text(result.stdout+result.stderr,encoding='utf-8')
    commands.append(dict(argv=command,exit=result.returncode))
    inputs = [tc/'llvm19/bin/clang-cl.exe', tc/'llvm19/bin/lld-link.exe',
              *(Path(__file__).parent/name for name in ('db_read.cpp','db_x64.cpp','build.py','x64_probe.py')),
              *sorted((vp/'CvGameDatabase/include').glob('*.h')),
              vp/'CvGameDatabase/lib/CvGameDatabaseWin32.lib',
              *(Path(build.VC)/'lib/amd64'/name for name in ('libcmt.lib','libcpmt.lib')),
              Path(build.SDK)/'Lib/x64/kernel32.lib', *(sqlite/name for name in SQLITE_SHA256)]
    metadata = dict(commands=commands, files={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
                    sqlite=dict(url=SQLITE_URL, sha256=sqlite_hashes, defines=SQLITE_DEFINES, linkage='static'),
                    compiler=subprocess.check_output([str(tc/'llvm19/bin/clang-cl.exe'),'--version'],text=True).strip())
    (out/'db-build.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
    if result.returncode: raise RuntimeError('x64 database link failed; see db-link.log')
    return exe

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='new output directory; existing results are never overwritten')
    parser.add_argument('--read-db', type=Path, help='P3.1: compare real x86 database reads with the native x64 slice')
    parser.add_argument('--game', default="Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    if args.read_db:
        try:
            import db_probe
            build.build()
            candidate=build_reader(out)
            result=db_probe.run(out,args.read_db.resolve(),Path(args.game),Path(build.OUT)/'civ5host.exe',candidate)
            (out/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
            print(result.get('status','FAIL'),out/'result.json')
            return 0 if result.get('status')=='PASS' else 1
        except (OSError,RuntimeError,subprocess.SubprocessError) as error:
            (out/'result.json').write_text(json.dumps(dict(execution='FAIL',error=str(error)),indent=2)+'\n',encoding='utf-8')
            print('FAIL',error)
            return 1
    vp, tc = Path(build.VP), Path(build.TC)
    compiler, linker, inspector, symbols = (tc/'llvm19/bin'/name for name in ('clang-cl.exe','lld-link.exe','llvm-readobj.exe','llvm-nm.exe'))
    library = vp/'CvGameDatabase/lib/CvGameDatabaseWin32.lib'
    source = out/'probe.cpp'
    source.write_text(SOURCE, encoding='ascii')
    env = dict(os.environ, INCLUDE=str(Path(build.SDK)/'Include')+';'+str(Path(build.VC)/'include'))
    result = dict(version=1, execution='RUNNING', boundary='Database::Connection::Execute(Results&,const char*,int) const',
                  compiled_only=True, commands=[], files={}, architectures={})

    def call(name, command):
        command = [str(arg) for arg in command]
        completed = subprocess.run(command, env=env, capture_output=True, text=True)
        text = completed.stdout + completed.stderr
        (out/(name+'.log')).write_text(text, encoding='utf-8')
        result['commands'].append(dict(name=name,argv=command,exit=completed.returncode))
        return completed.returncode, text

    def require(condition, message):
        if not condition:
            raise RuntimeError(message)

    try:
        for path in (compiler, linker, inspector, symbols, library, source,
                     *sorted((vp/'CvGameDatabase/include').glob('*.h'))):
            result['files'][str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        code, version = call('compiler-version', [compiler, '--version'])
        require(code == 0, 'compiler version unavailable')
        result['compiler'] = version.splitlines()[0]
        for arch, width, machine in [('x86',32,'I386'),('x64',64,'AMD64')]:
            obj, dll = out/(arch+'.obj'), out/(arch+'.dll')
            code, _ = call(arch+'-compile', [compiler,f'-m{width}','/c','/MD','/EHsc','/GS-','/GR-','/Zl','/Zc:wchar_t',
                '/I'+str(vp/'CvGameDatabase/include'),source,'/Fo'+str(obj)])
            require(code == 0, arch+' compile failed; no link conclusion')
            code, headers = call(arch+'-object', [inspector,'--file-headers',obj])
            require(code == 0 and 'IMAGE_FILE_MACHINE_'+machine in headers, arch+' object machine mismatch')
            code, undefined = call(arch+'-undefined', [symbols,'--undefined-only',obj])
            expected = '__imp_'+X86_SYMBOL if arch=='x86' else X64_SYMBOL
            require(code == 0 and expected in undefined, arch+' did not request the actual imported method')
            code, errors = call(arch+'-link', [linker,'/DLL','/NOENTRY','/NODEFAULTLIB','/MACHINE:'+arch,
                '/OUT:'+str(dll),obj,library])
            result['architectures'][arch] = dict(object_machine=machine, required_symbol=expected, link_exit=code)
            if arch=='x86':
                require(code == 0, 'x86 positive control failed')
                code, imports = call('x86-imports', [inspector,'--file-headers','--coff-imports',dll])
                require(code == 0 and 'IMAGE_FILE_MACHINE_I386' in imports and DLL in imports and X86_SYMBOL in imports,
                        'x86 did not link the supplied database import')
                result['architectures'][arch]['import_dll'] = DLL
            else:
                require(code != 0 and 'undefined symbol:' in errors and 'Database::Connection::Execute' in errors,
                        'expected x64 import boundary was not reproduced')
                require(not dll.exists(), 'unexpected x64 DLL after failed link')
                result['architectures'][arch]['error'] = errors.strip()
        result.update(execution='PASS', x86_link='PASS', x64_link='BLOCKED',
                      conclusion='Supplied x86 import library cannot satisfy the real x64 database ABI. No engine or SQL execution tested.')
    except (OSError, RuntimeError) as error:
        result.update(execution='FAIL', error=str(error))
    finally:
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result['execution'], out/'result.json')
    return 0 if result['execution']=='PASS' else 1

if __name__=='__main__':
    sys.exit(main())
