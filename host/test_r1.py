"""R1 refusal tooling checks. Native probe is AMD64 only and never loads VP."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from host import r1_stubs


class RefusalTools(unittest.TestCase):
    def test_link_errors_are_not_lost(self):
        self.assertEqual(r1_stubs.unresolved('lld-link: error: <root>: undefined symbol: ?f@@YAXXZ\n'), ['?f@@YAXXZ'])
        with self.assertRaises(ValueError):
            r1_stubs.unresolved('lld-link: error: duplicate symbol: bad\n')

    def test_argument_locations(self):
        self.assertEqual(r1_stubs.argument_kinds('public: __cdecl FAutoArchive::FAutoArchive(void)'), 'p')
        self.assertEqual(r1_stubs.argument_kinds('void __cdecl Database::R1Probe(int,double,void *,bool,int,float)'), 'idpbif')
        self.assertEqual(r1_stubs.argument_kinds('class Localization::String __cdecl Localization::Lookup(char const *)'), 'pp')
        self.assertEqual(r1_stubs.argument_kinds('public: class Localization::String & __cdecl Localization::String::operator=(char const *)'), 'pp')
        with self.assertRaises(ValueError):
            r1_stubs.argument_kinds('public: static class Localization::String Localization::String::Empty')
        with self.assertRaises(ValueError):
            r1_stubs.argument_kinds('void __cdecl FLua::Details::Error(char const *,...)')

    def test_thunk_never_returns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'abort.s'
            rows = r1_stubs.generate(['?R1Probe@Database@@YAXHNPEAX_NHM@Z'], path)
            self.assertEqual(rows[0]['argument_kinds'], 'idpbif')
            self.assertIn('callq r1_abort_abi\nud2', path.read_text())
            self.assertNotIn('ret', path.read_text())

    @unittest.skipUnless(os.environ.get('CIV5_R1_NATIVE') == '1', 'explicit AMD64-only native check')
    def test_native_arguments_and_crc(self):
        root = Path(__file__).resolve().parent.parent
        out = root / 'host/out/x64'
        tc = Path(os.environ['CIV5_TOOLCHAIN'])
        vc = tc / 'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
        sdk = tc / 'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
        env = dict(os.environ, INCLUDE=str(sdk / 'Include') + ';' + str(vc / 'include'))
        with tempfile.TemporaryDirectory(dir=root / 'host/work/r1') as temporary:
            work = Path(temporary)
            source = work / 'probe.cpp'
            source.write_text('''#include "CvGameCoreDLLPCH.h"
#include <FireWorks/FCrc32.h>
#include <FireWorks/FString.h>
#include <FireWorks/FTimer.h>
#include <lua.hpp>
namespace Database { void R1Probe(int,double,void*,bool,int,float); }
namespace FLua { namespace Details { void Error(const char*, ...); } }
int main(int argc, char**) {
    if (argc > 1) FLua::Details::Error("id=%d label=%s", -7, "quoted text");
    if (g_CRC32.Calc("123456789",9) != 0x340bc6d9UL) return 11;
    if (g_CRC32.Calc("56789",5,g_CRC32.Calc("1234",4)) != 0x340bc6d9UL) return 12;
    { FCriticalSection lock; lock.Enter(); if (!lock.Try()) return 13; lock.Leave(); lock.Leave(); }
    if (FStringA_GetStringInitData()->StringData()[0] || FStringW_GetStringInitData()->StringData()[0]) return 14;
    double start = FTimer::Read(); if (FTimer::Read() < start || FTimer::m_fFreq <= 0) return 15;
    lua_State* lua = luaL_newstate(); if (!lua) return 16;
    luaL_openlibs(lua);
    if (luaL_dostring(lua, "local x=0 for i=1,3 do x=x+i end return x") || lua_tointeger(lua,-1) != 6) return 17;
    lua_close(lua);
    Database::R1Probe(-7, 2.5, &g_CRC32, true, -99, 1.25f);
    return 99;
}
''')
            metadata = json.loads((out / 'build.json').read_text())
            compile = next(c['argv'] for c in metadata['commands'] if c['name'] == 'fireworks')
            compile = [str(source) if arg.endswith('host\\fireworks.cpp') else
                       '/Fo' + str(work / 'probe.obj') if arg.startswith('/Fo') else arg for arg in compile]
            subprocess.run(compile, env=env, capture_output=True, check=True)
            assembly = work / 'stub.s'
            r1_stubs.generate(['?R1Probe@Database@@YAXHNPEAX_NHM@Z'], assembly)
            subprocess.run([tc / 'llvm19/bin/clang.exe', '-target', 'x86_64-pc-windows-msvc', '-c', assembly,
                            '-o', work / 'stub.obj'], check=True, capture_output=True)
            exe = work / 'probe.exe'
            subprocess.run([tc / 'llvm19/bin/lld-link.exe', '/MACHINE:x64', '/SUBSYSTEM:CONSOLE', '/OUT:' + str(exe),
                '/NODEFAULTLIB:msvcrt.lib', '/NODEFAULTLIB:msvcprt.lib', '/LIBPATH:' + str(vc / 'lib/amd64'),
                '/LIBPATH:' + str(sdk / 'Lib/x64'), 'libcmt.lib', 'libcpmt.lib', 'kernel32.lib',
                work / 'probe.obj', work / 'stub.obj', out / 'fireworks.obj', out / 'r1_journal.obj', out / 'db_x64.obj',
                out / 'sqlite3.obj', out / 'r1_varargs.obj', *sorted(out.glob('lua-*.obj'))], check=True, capture_output=True)
            journal = work / 'calls.jsonl'
            run = subprocess.run([exe], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 78, run.stderr)
            records = [json.loads(line) for line in journal.read_text().splitlines()]
            self.assertEqual(records[-1]['event'], 'unsupported')
            self.assertEqual(records[-1]['args'], [-7, 'double-bits:4004000000000000', 'non-null pointer', True, -99, 'float-bits:3fa00000'])
            journal = work / 'varargs.jsonl'
            run = subprocess.run([exe, 'varargs'], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 78, run.stderr)
            record = json.loads(journal.read_text().splitlines()[-1])
            self.assertEqual(record['args'], dict(format='id=%d label=%s', formatted_arguments='id=-7 label=quoted text', truncated=False))


if __name__ == '__main__':
    unittest.main()
