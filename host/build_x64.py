"""Manual R1 AMD64 build. No game, x86 build, inventory run or engine execution.

Use --vp for the isolated, patched source tree; CIV5_VP_SRC remains read-only.
"""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import urllib.request

import build
import r1_stubs
import memory_gate
from x64_probe import verify_sqlite, SQLITE_DEFINES

LUA_URL = 'https://www.lua.org/ftp/lua-5.1.5.tar.gz'
LUA_SHA256 = '2640fc56a795f29d28ef15e13c34a47e223960b0240e8cb0a82d9b0738695333'


def recipe(tc):
    # Read the existing TU list without importing its executable build script.
    wanted = {'CPP', 'PCH_CPP', 'PCH_H', 'INCLUDE_DIRS', 'SHARED_PREDEFS', 'CL_SUPPRESS', 'DEF_FILE'}
    result = {}
    for node in ast.parse((tc / 'build_vp_clang_local.py').read_text()).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in wanted:
            result[node.targets[0].id] = ast.literal_eval(node.value)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vp', required=True, type=Path)
    parser.add_argument('--jobs', type=int, choices=range(1, 5), default=4)
    parser.add_argument('--link-only', action='store_true')
    parser.add_argument('--reuse-vp', action='store_true', help='development only: reuse already compiled VP objects')
    parser.add_argument('--major-civs', type=int, choices=(22, 43), help='isolated variant; omitted preserves the existing x64 build')
    parser.add_argument('--opt', choices=('O1', 'O2'), default='O1', help='explicit optimization variant; default flags stay O1')
    parser.add_argument('--host-source', type=Path, help='explicit isolated host source for a preserved measurement profile')
    parser.add_argument('--core', action='store_true', help='also build the in-process CL2 library')
    parser.add_argument('--offline', action='store_true', help='require the existing verified Lua source archive')
    args = parser.parse_args(argv)
    vp, reference, tc = args.vp.resolve(), Path(build.VP).resolve(), Path(build.TC).resolve()
    if vp == reference or reference in vp.parents:
        parser.error('--vp must be separate from the read-only reference')
    here = Path(build.HERE)
    host_source = (args.host_source or here/'host.cpp').resolve()
    if not host_source.is_file():
        parser.error('--host-source must be an existing C++ source file')
    out = here / ('out/x64' if args.major_civs is None else 'out/x64-' + str(args.major_civs))
    if args.opt != 'O1':
        out = out.with_name(out.name + '-' + args.opt.lower())
    if args.reuse_vp or args.link_only:
        previous = out / 'build.json'
        prior = json.loads(previous.read_text()) if previous.exists() else {}
        if not prior or not prior.get('completed', True) or prior.get('optimization', 'O1') != args.opt:
            parser.error('reusing objects requires an existing build with the same optimization')
    memory_gate.disk_wait('x64-build', out / 'disk-gates.jsonl')
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / 'host-amd64.manifest'
    manifest.write_text((here / 'host.manifest').read_text().replace('processorArchitecture="x86"', 'processorArchitecture="amd64"'))
    config = recipe(tc)
    env = dict(os.environ, INCLUDE=str(Path(build.SDK) / 'Include') + ';' + str(Path(build.VC) / 'include'))
    commands = []
    sqlite_hashes = {}
    completed = False

    def call(name, command, required=True):
        memory_gate.disk_wait(name, out / 'disk-gates.jsonl')
        command = [str(x) for x in command]
        response_files = {arg[1:]: Path(arg[1:]).read_text() for arg in command if arg.startswith('@')}
        memory_gate.wait(name, out / 'memory-gates.jsonl',
                         8192 if name.startswith('CvGameCore_Expansion2-link') else 6144)
        p = subprocess.run(command, env=env, capture_output=True, text=True)
        log = p.stdout + p.stderr
        (out / (name + '.log')).write_text(log, encoding='utf-8')
        record = dict(name=name, argv=command, exit=p.returncode)
        if response_files:
            record['response_files'] = response_files
        commands.append(record)
        if p.returncode and required:
            raise RuntimeError(name + ' failed: ' + log[-4000:])
        return p.returncode, log

    cl = [tc / 'llvm19/bin/clang-cl.exe', '-m64', '/c', '/MD', '/EHsc', '/' + args.opt, '/Ob2', '/Zi',
          '/Zc:wchar_t', '/Zc:sizedDealloc-', '/Zc:threadSafeInit-', '/fp:precise',
          '/DCIV5_HOST_X64', '/DCIV5_DB_X64', '/DCvGameDatabaseAPI=', '/DCvLocalizationAPI=',
          *([] if args.major_civs == 22 else ['/DMOD_GLOBAL_MAX_MAJOR_CIVS=43']), '/D_SECURE_SCL=0', '/D_HAS_ITERATOR_DEBUGGING=0',
          '/D_CRT_SECURE_NO_WARNINGS', '/DNDEBUG', '/DSTRONG_ASSUMPTIONS', '/DVPRELEASE_ERRORMSG',
          *('/D' + d for d in config['SHARED_PREDEFS']),
          *('/I' + str(vp / d) for d in config['INCLUDE_DIRS']), '/I' + str(here),
          *('-Wno-' + d for d in config['CL_SUPPRESS']), '-Wno-overloaded-virtual']
    pch = out / 'vp.pch'

    def compile_source(source, name, extra=(), pch_mode=None):
        obj = out / (name + '.obj')
        flags = [('/Y' + pch_mode + config['PCH_H']), '/Fp' + str(pch)] if pch_mode else []
        call(name, [*cl, *extra, *flags, source, '/Fo' + str(obj)])
        return obj

    try:
        sqlite = tc / 'sqlite-3071700'
        sqlite_hashes = verify_sqlite(sqlite)
        lua = here / 'work/r1/lua-5.1.5'
        archive = lua.parent / 'lua-5.1.5.tar.gz'
        if not archive.exists():
            if args.offline:
                raise RuntimeError('offline build requires the local Lua source archive: ' + str(archive))
            archive.parent.mkdir(parents=True, exist_ok=True)
            archive.write_bytes(urllib.request.urlopen(LUA_URL, timeout=60).read())
        if hashlib.sha256(archive.read_bytes()).hexdigest() != LUA_SHA256:
            raise RuntimeError('Lua source checksum mismatch')
        if not lua.exists():
            with tarfile.open(archive) as package:
                package.extractall(lua.parent, filter='data')
        vp_sources = [config['PCH_CPP'], *config['CPP']]
        vp_objects = [out / ('vp-' + Path(s.replace('\\', '/')).stem + '.obj') for s in vp_sources]
        if args.reuse_vp and not all(p.is_file() for p in vp_objects):
            raise RuntimeError('--reuse-vp requires every VP object in the selected variant')
        lua_sources = sorted(p for p in (lua / 'src').glob('*.c') if p.name not in ('lua.c', 'luac.c', 'print.c'))
        lua_objects = [out / ('lua-' + p.stem + '.obj') for p in lua_sources]
        host_sources = [host_source, 'fireworks.cpp', 'save.cpp', 'db_read.cpp']
        common_sources = ['db_x64.cpp', 'r1_journal.cpp', 'r1_varargs.cpp']
        # Connections and Lua states cross modules; both libraries need one allocator/global state.
        common_objects = [out / (Path(s).stem + '.obj') for s in common_sources] + [out / 'r1_sqlite.lib', out / 'r1_lua.lib']
        host_objects = [out / (Path(s).stem + '.obj') for s in host_sources]
        if not args.link_only:
            stub_env = dict(env, CIV5_VP_SRC=str(vp))
            subprocess.run([os.sys.executable, str(here / 'gen_stubs.py')], env=stub_env, check=True)
            if not args.reuse_vp:
                compile_source(vp / config['PCH_CPP'], vp_objects[0].stem, pch_mode='c')
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                tasks = list(zip(vp_sources[1:], vp_objects[1:]))
                def job(pair):
                    source, obj = pair
                    return compile_source(vp / source, obj.stem, pch_mode='u')
                for i, _ in enumerate(pool.map(job, [] if args.reuse_vp else tasks), 1):
                    if i % 20 == 0 or i == len(tasks):
                        print(f'AMD64 VP: {i + 1}/{len(vp_sources)} TU compiled', flush=True)
            for source in host_sources + common_sources:
                compile_source(here / source, Path(source).stem, ['/I' + str(sqlite)])
            if args.core:
                compile_source(here / 'core/civ5core64.cpp', 'civ5core64', ['/I' + str(sqlite)])
                compile_source(here / 'core/lua_bridge_native.cpp', 'cl4_native')
            compile_source(here / 'r1_closed_data.cpp', 'r1_closed_data')
            compile_source(sqlite / 'sqlite3.c', 'sqlite3', ['/DSQLITE_API=__declspec(dllexport)', *('/D' + d for d in SQLITE_DEFINES)])
            for source in lua_sources:
                compile_source(source, 'lua-' + source.stem, ['/DLUA_BUILD_AS_DLL'])
        # FireWorks implementations are shared source, but linked separately in each module.
        dll_objects = vp_objects + common_objects + [out / 'fireworks.obj', out / 'r1_closed_data.obj']
        if args.core:
            dll_objects.append(out / 'cl4_native.obj')
        libpaths = ['/LIBPATH:' + str(Path(build.VC) / 'lib/amd64'), '/LIBPATH:' + str(Path(build.SDK) / 'Lib/x64')]
        libs = ['msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', 'user32.lib', 'winmm.lib', 'advapi32.lib',
                'shell32.lib', 'ole32.lib', 'psapi.lib']
        targets = [
            ('r1_sqlite', [out / 'sqlite3.obj'], ['/DLL', '/include:_DllMainCRTStartup']),
            ('r1_lua', lua_objects, ['/DLL', '/include:_DllMainCRTStartup']),
            ('CvGameCore_Expansion2', dll_objects, ['/DLL', '/include:_DllMainCRTStartup', '/DEF:' + str(vp / config['DEF_FILE'])]),
            ('civ5host64', host_objects + common_objects, ['/SUBSYSTEM:CONSOLE', '/EXPORT:r1_record'])]
        if args.core:
            targets.append(('civ5core64', [out / 'civ5core64.obj', out / 'fireworks.obj', out / 'save.obj', out / 'db_read.obj'] + common_objects,
                            ['/DLL', '/include:_DllMainCRTStartup', '/EXPORT:r1_record']))
        for name, objects, flags in targets:
            extension = '.dll' if '/DLL' in flags else '.exe'
            link = [tc / 'llvm19/bin/lld-link.exe', '/MACHINE:x64', '/DEBUG', '/OPT:REF', '/OPT:ICF',
                    '/NODEFAULTLIB:libcmt.lib', '/NODEFAULTLIB:libcpmt.lib',
                    '/MANIFEST:EMBED', '/MANIFESTINPUT:' + str(manifest),
                    '/INCREMENTAL:NO', '/ERRORLIMIT:0', '/demangle:no', '/OUT:' + str(out / (name + extension)),
                    *flags, *libpaths, *libs, *objects]
            rsp = out / (name + '.rsp')
            rsp.write_text(subprocess.list2cmdline([str(x) for x in link[1:]]))
            code, log = call(name + '-link', [link[0], '@' + str(rsp)], required=False)
            if code:
                assembly = out / (name + '-abort.s')
                rows = r1_stubs.generate(r1_stubs.unresolved(log), assembly)
                (out / (name + '-abort.json')).write_text(json.dumps(rows, indent=2) + '\n')
                obj = out / (name + '-abort.obj')
                call(name + '-abort', [tc / 'llvm19/bin/clang.exe', '-target', 'x86_64-pc-windows-msvc', '-c', assembly, '-o', obj])
                call(name + '-link-final', [link[0], '@' + str(rsp), obj])
        print('built AMD64 VP DLL and civ5host64.exe', flush=True)
        completed = True
        return 0
    finally:
        (out / 'build.json').write_text(json.dumps(dict(commands=sorted(commands, key=lambda c: c['name']),
            vp=str(vp), reference=str(reference), jobs=args.jobs, major_civs=args.major_civs or 43,
            optimization=args.opt, compile_flags=[str(x) for x in cl], reuse_vp=args.reuse_vp, link_only=args.link_only,
            host_source=dict(path=str(host_source), sha256=hashlib.sha256(host_source.read_bytes()).hexdigest()),
            completed=completed, version_header_sha256=hashlib.sha256((vp/'commit_id.inc').read_bytes()).hexdigest() if (vp/'commit_id.inc').is_file() else None,
            sqlite=dict(sha256=sqlite_hashes, defines=SQLITE_DEFINES),
            lua=dict(url=LUA_URL, sha256=LUA_SHA256)), indent=2) + '\n')


if __name__ == '__main__':
    raise SystemExit(main())
