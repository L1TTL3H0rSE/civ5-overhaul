"""R1 refusal tooling checks. Native probe is AMD64 only and never loads VP."""
import json
from collections import Counter
from contextlib import closing
import os
import shutil
import sqlite3
from pathlib import Path
import subprocess
import tempfile
import unittest

from host import r1_stubs


class RefusalTools(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('CIV5_R1_NATIVE') == '1', 'explicit AMD64-only native check')
    def test_native_module_boundaries(self):
        root = Path(__file__).resolve().parent.parent
        out = Path(os.environ.get('CIV5_R1_NATIVE_OUT', root / 'host/out/x64'))
        tc = Path(os.environ['CIV5_TOOLCHAIN'])
        vc = tc / 'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
        sdk = tc / 'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
        env = dict(os.environ, INCLUDE=str(sdk / 'Include') + ';' + str(vc / 'include'),
                   PATH=str(out) + os.pathsep + os.environ['PATH'])
        metadata = json.loads((out / 'build.json').read_text())
        recipe = next(c['argv'] for c in metadata['commands'] if c['name'] == 'db_read')
        for source in ['lua_boundary_probe.cpp', 'allocator_boundary_probe.cpp']:
            with self.subTest(source=source), tempfile.TemporaryDirectory(dir=root / 'host/work/r1') as temporary:
                work = Path(temporary)
                for mode in ['dll', 'exe']:
                    obj = work / (mode + '.obj')
                    compile = [str(root / 'host' / source) if a.endswith('host\\db_read.cpp') else
                               '/Fo' + str(obj) if a.startswith('/Fo') else a for a in recipe]
                    if mode == 'dll': compile.append('/DR1_PROBE_DLL')
                    subprocess.run(compile, env=env, capture_output=True, check=True)
                    link = [tc / 'llvm19/bin/lld-link.exe', '/MACHINE:x64', '/OUT:' + str(work / ('boundary.' + mode)),
                            '/NODEFAULTLIB:libcmt.lib', '/NODEFAULTLIB:libcpmt.lib', '/LIBPATH:' + str(vc / 'lib/amd64'),
                            '/MANIFEST:EMBED', '/MANIFESTINPUT:' + str(out / 'host-amd64.manifest'),
                            '/LIBPATH:' + str(sdk / 'Lib/x64'), 'msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', obj, out / 'r1_lua.lib']
                    if mode == 'dll': link += ['/DLL', '/include:_DllMainCRTStartup']
                    subprocess.run(link, env=env, capture_output=True, check=True)
                run = subprocess.run([work / 'boundary.exe', work / 'boundary.dll'], env=env, capture_output=True, timeout=20)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    @unittest.skipUnless(os.environ.get('CIV5_R1_NATIVE') == '1', 'explicit AMD64-only native check')
    def test_native_database_sequences(self):
        root = Path(__file__).resolve().parent.parent
        for case, evidence in [('named_columns', 'r1-db-named-columns.json'), ('count_rows', 'r1-db-count.json'),
                               ('select_int', 'r1-db-select-int.json')]:
            reference = json.loads((root / 'stand/evidence' / evidence).read_text())['reference_trace']
            with self.subTest(case=case), tempfile.TemporaryDirectory(dir=root / 'host/work/r1') as temporary:
                work = Path(temporary)
                shutil.copyfile(root / 'host/work/modded.db', work / 'modded.db')
                run = subprocess.run([root / 'host/out/x64/civ5host64.exe', '--db-bind', case,
                    '--db', work / 'modded.db', '--out', work / 'trace.json', '--game', '.'],
                    capture_output=True, timeout=30, env=dict(os.environ, CIV5_R1_JOURNAL=str(work / 'calls.jsonl'), CIV5_R1_JOURNAL_SUMMARY='1'))
                self.assertEqual(run.returncode, 0, run.stderr)
                actual = json.loads((work / 'trace.json').read_text())
                for data in [reference, actual]:
                    for key in ['pointer_bits', 'module']:
                        data.pop(key)
                self.assertEqual(actual, reference)
                if case == 'named_columns':
                    missing = [r for r in actual['steps'] if r['op'] == 'GetInt.name' and r['args'] == ['RouteBuilderCostMod']]
                    self.assertEqual([(r['returned'], r['error_code']) for r in missing], [(0, 25), (0, 25)])
                    calls = [json.loads(s) for s in (work / 'calls.jsonl').read_text().splitlines()]
                    names = [r['args'][0] for r in calls if r['symbol'] == 'Database::Results::ColumnPosition.missing']
                    self.assertIn('RouteBuilderCostMod', names)
                    self.assertIn('id', names)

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
        out = Path(os.environ.get('CIV5_R1_NATIVE_OUT', root / 'host/out/x64'))
        tc = Path(os.environ['CIV5_TOOLCHAIN'])
        vc = tc / 'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
        sdk = tc / 'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
        env = dict(os.environ, INCLUDE=str(sdk / 'Include') + ';' + str(vc / 'include'),
                   PATH=str(out) + os.pathsep + os.environ['PATH'])
        with tempfile.TemporaryDirectory(dir=root / 'host/work/r1') as temporary:
            work = Path(temporary)
            source = work / 'probe.cpp'
            source.write_text('''#include "CvGameCoreDLLPCH.h"
#include "r1_journal.h"
#include <FireWorks/FCrc32.h>
#include <FireWorks/FString.h>
#include <FireWorks/FTimer.h>
#include <lua.hpp>
#include "CvWorldBuilderMapLoader.h"
#include "CvStringUtils.h"
#include <FireWorks/FAutoArchiveClassContainer.h>
struct NativeArchiveOwner {
    std::string debugDump(const FAutoVariableBase&) const { return "test"; }
    std::string stackTraceRemark(const FAutoVariableBase&) const { return "test"; }
};
namespace Database { void R1Probe(int,double,void*,bool,int,float); }
namespace FLua { namespace Details { void Error(const char*, ...); bool CCallWithErrorHandling(lua_State*, lua_CFunction, void*); } }
static int protectedSuccess(lua_State* L) { ++*(int*)lua_touserdata(L, 1); lua_pushinteger(L, 41); lua_setglobal(L, "registered"); return 0; }
static int protectedError(lua_State* L) { return luaL_error(L, "controlled protected error"); }
struct CaptureStream : FDataStream {
    std::vector<unsigned char> bytes; bool shortWrite;
    CaptureStream() : shortWrite(false) {}
    unsigned WriteIt(unsigned n, const void* p) override {
        if (shortWrite) return 0;
        const unsigned char* first = (const unsigned char*)p;
        bytes.insert(bytes.end(), first, first + n); return n;
    }
    unsigned ReadIt(unsigned, void*) override { return 0; }
    void Skip(unsigned) override {} void Rewind() override {}
    bool AtEnd() const override { return true; } void FastFwd() override {}
};
int main(int argc, char** argv) {
    if (argc > 1 && !strncmp(argv[1], "journal_", 8)) {
        r1_call("probe.last_record", "[42]");
        if (!strcmp(argv[1], "journal_kill")) {
            DWORD written; WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), "ready", 5, &written, NULL); Sleep(INFINITE);
        }
        return 0;
    }
    if (argc > 1 && !strncmp(argv[1], "stream", 6)) {
        if (FSerialization::toString(INT_MIN) != "-2147483648" || FSerialization::toString(INT_MAX) != "2147483647") return 73;
        CaptureStream s;
        if (!strcmp(argv[1], "stream_short")) s.shortWrite = true;
        if (!strcmp(argv[1], "stream_endian")) s.SetDesiredEndianNess(FEndian::ENDIAN_BIG);
        s << 0x12345678 << true << (UnitTypes)3 << std::string("a\\0b", 3);
        const unsigned char expected[] = {0x78,0x56,0x34,0x12,1,3,0,0,0,3,0,0,0,97,0,98};
        if (s.bytes.size() != sizeof expected || memcmp(&s.bytes[0], expected, sizeof expected)) return 67;
        unsigned __int64 seed = 0x0102030405060708ULL;
        s.bytes.clear(); s << seed << (unsigned)9 << (unsigned)10;
        const unsigned char random[] = {8,7,6,5,4,3,2,1,9,0,0,0,10,0,0,0};
        return s.bytes.size() != sizeof random || memcmp(&s.bytes[0], random, sizeof random) ? 68 : 0;
    }
    GUID redirected;
    if (!redirectImport(GetModuleHandle(NULL), "ole32.dll", "CoCreateGuid", (void*)probeGuid)) return 63;
    if (CoCreateGuid(&redirected) != S_OK || redirected.Data1 != 42) return 64;
    unsigned char* aligned = (unsigned char*)FireMallocAlignedNoTracking(128, 64, __FILE__, 190);
    if ((ULONG_PTR)aligned % 64) return 65;
    memset(aligned, 0xa5, 128);
    if (aligned[0] != 0xa5 || aligned[127] != 0xa5) return 66;
    FireFreeAlignedNoTracking(aligned); FireFreeAlignedNoTracking(NULL);
    if (argc > 1 && !strcmp(argv[1], "protected_error")) {
        lua_State* L = luaL_newstate(); FLua::Details::CCallWithErrorHandling(L, protectedError, NULL); return 53;
    }
    if (argc > 2 && !strcmp(argv[1], "localization")) {
        Database::Connection db;
        if (!db.Open(argv[2], Database::OPEN_READONLY) || !Localization::Initialize(NULL, db, "Languages", "en_US", false)) return 40;
        if (argc > 3 && !strcmp(argv[3], "shutdown")) {
            if (!Localization::Shutdown() || Localization::Shutdown()) return 74;
            Localization::Lookup("TXT_KEY_PROBE"); return 75;
        }
        if (argc > 3) { return strcmp(Localization::Lookup(argv[3]).toUTF8(), argv[3]) ? 41 : 0; }
        Localization::String value = Localization::Lookup("TXT_KEY_PROBE");
        size_t bytes = 0;
        if (strcmp(value.toUTF8(bytes), "Actual text") || bytes != 11 || value.IsEmpty()) return 42;
        Localization::String copy(value), assigned;
        assigned = value;
        value = "Changed";
        if (strcmp(copy.toUTF8(), "Actual text") || strcmp(assigned.toUTF8(), "Actual text")) return 43;
        if (!Localization::Lookup("TXT_KEY_EMPTY").IsEmpty()) return 44;
        if (strcmp(Localization::Lookup("TXT_KEY_UNICODE").toUTF8(), "A\\xD0\\x96\\xF0\\x9F\\x98\\x80")) return 45;
        Localization::String reference = Localization::Lookup("TXT_KEY_REFERENCE");
        if (strcmp(reference.toUTF8(bytes), "Nested Actual text") || bytes != 18 || strcmp(reference.toUTF8(), "Nested Actual text")) return 50;
        Localization::String formatted("{1_Name} {1_Name: plural 1?is; other?are;}: {2_Num:number}");
        formatted.PushArgument("TXT_KEY_PLURAL"); formatted.PushArgument(-1000);
        if (strcmp(formatted.toUTF8(), "Many are: -1,000")) return 69;
        Localization::String copied(formatted);
        formatted = "changed";
        if (strcmp(copied.toUTF8(), "Many are: -1,000")) return 70;
        Localization::String forms = Localization::Lookup("TXT_KEY_FORMS");
        if (strcmp(forms.toUTF8(), "Laborer") || forms.GetPlurality() != 1) return 71;
        Localization::String namedForm("{TXT_KEY_FORMS} {@1_Name}"); namedForm.PushArgument("rome");
        if (strcmp(namedForm.toUTF8(), "Laborer rome")) return 72;
        Localization::String growth("{1_Name:textkey} has Grown!"); growth.PushArgument("TXT_KEY_FORMS");
        if (strcmp(growth.toUTF8(), "Laborer has Grown!")) return 75;
        const char* keys[] = {"TXT_KEY_PROBE", "TXT_KEY_AN", "TXT_KEY_THE", "TXT_KEY_NO_ARTICLE"};
        const char* expected[] = {"a Actual text", "an Austrian", "the Alhambra", "Broadway"};
        for (int i=0; i<4; ++i) {
            Localization::String article("{TXT_KEY_ARTICLE << {@1_Name}}"); article.PushArgument(keys[i]);
            Localization::String copiedArticle(article), assignedArticle; assignedArticle = article;
            article = "changed";
            if (strcmp(copiedArticle.toUTF8(), expected[i]) || strcmp(assignedArticle.toUTF8(), expected[i])) return 76;
        }
        return 0;
    }
    if (argc > 2 && !strcmp(argv[1], "database")) {
        Database::Connection db;
        if (!db.Open(argv[2], Database::OPEN_READWRITE)) return 20;
        if (Localization::Initialize(NULL, db, "Languages", "en_US", false)) return 21;
        db.BeginTransaction();
        Database::Results update;
        if (!db.Execute(update, "UPDATE Languages SET TableName='Language_en_US'")) return 22;
        if (!update.Execute()) return 23;
        update.Release();
        db.EndTransaction();
        if (!Localization::Initialize(NULL, db, "Languages", "en_US", false)) return 24;
        Database::Results selected("TableName");
        if (!db.SelectAt(selected, "Languages", "Type", "en_US") || !selected.Step() || strcmp(selected.GetText("TableName"), "Language_en_US")) return 28;
        if (!db.Execute(selected, "SELECT 'other' AS Other, 7 AS TableName") || !selected.Step() || selected.GetInt("TableName") != 7) return 29;
        if (!selected.HasColumn("Other") || selected.HasColumn("Missing")) return 31;
        if (selected.GetText("Missing") != NULL) return 34;
        if (!db.Execute(selected, "SELECT 3.5 AS Value") || !selected.Step() || selected.GetFloat(0) != 3.5f || selected.GetFloat("Value") != 3.5f) return 32;
        if (!db.Execute(selected, "SELECT ? AS Value") || !selected.Bind(1, -7) || !selected.Step() || selected.GetInt("Value") != -7) return 35;
        if (!selected.GetBool("Value")) return 36;
        if (!db.Execute(selected, "SELECT 0 AS Disabled, 'true' AS Enabled") || !selected.Step() || selected.GetBool("Disabled") || !selected.GetBool("Enabled")) return 37;
        if (!db.Execute(selected, "SELECT 9 AS Subtype") || !selected.Step() || selected.GetInt("Subtype") != 9 || selected.HasColumn("SUBTYPE") || selected.GetInt("SubType") != 0 || db.ErrorCode() != 25) return 38;
        if (!db.SelectAt(selected, "Languages", "Type", "en_US' OR 1=1 --") || selected.Step()) return 30;
        if (!db.SelectWhere(selected, "Languages", "Type='en_US'") || !selected.Step() || strcmp(selected.GetText(0), "Language_en_US")) return 33;
        Database::SingleResult count("count(*)");
        if (!db.SelectAt(count, "Languages", "Type", "en_US") || count.GetInt(0) != 1) return 46;
        if (!db.SelectAt(count, "Languages", "Type", "absent") || count.GetInt(0) != 0) return 47;
        Database::SingleResult single("TableName");
        if (!db.SelectAt(single, "Languages", "Type", "en_US") || strcmp(single.GetText(0), "Language_en_US")) return 48;
        if (db.SelectAt(single, "Languages", "Type", "absent")) return 49;
        Database::Connection cache;
        if (!cache.Open((std::string(argv[2]) + ".cache").c_str(), Database::OPEN_READWRITE | Database::OPEN_CREATE | Database::OPEN_FULLMUTEX)) return 25;
        Database::Results create;
        if (!cache.Execute("CREATE TABLE Probe(Value INTEGER)")) return 26;
        if (!cache.Execute("INSERT INTO Probe VALUES(42)") || !cache.SelectAll(create, "Probe") || !create.Step() || create.GetInt(0) != 42 || create.Step()) return 27;
        cache.Analyze();
        if (!cache.Execute(create, "SELECT stat FROM sqlite_stat1 WHERE tbl='Probe'") || !create.Step() || strcmp(create.GetText(0), "1")) return 51;
        __int64 total = 0; int cacheBytes = 0, statementBytes = 0;
        if (sscanf(cache.CalculateMemoryStats(), "SQLite memory bytes: total=%I64d cache=%d statements=%d", &total, &cacheBytes, &statementBytes) != 3 || total <= 0 || cacheBytes <= 0 || statementBytes <= 0) return 52;
        return 0;
    }
    if (argc > 2) CvWorldBuilderMapLoader::Preload(L"unsupported.civ5map", false);
    if (argc > 1) FLua::Details::Error("id=%d label=%s", -7, "quoted text");
    { Localization::String empty; }
    { NativeArchiveOwner owner; FAutoArchiveClassContainer<NativeArchiveOwner> archive(owner); archive.reset(); archive.clearDelta(); }
    if (CvStringUtils::FromUTF8ToUTF16("A\\xD0\\x96\\xF0\\x9F\\x98\\x80") != L"A\\x0416\\xD83D\\xDE00") return 18;
    if (CvStringUtils::FromUTF8ToUTF16(std::string("A\\0B", 3)) != std::wstring(L"A\\0B", 3)) return 19;
    FILogFile* log = FILogFileMgr::GetInstance().GetLog("native.log", FILogFile::kDontTimeStamp);
    log->Msg("value=%d text=%s", 7, "written");
    log->Close();
    if (g_CRC32.Calc("123456789",9) != 0x340bc6d9UL) return 11;
    if (g_CRC32.Calc("56789",5,g_CRC32.Calc("1234",4)) != 0x340bc6d9UL) return 12;
    { FCriticalSection lock; lock.Enter(); if (!lock.Try()) return 13; lock.Leave(); lock.Leave(); }
    if (FStringA_GetStringInitData()->StringData()[0] || FStringW_GetStringInitData()->StringData()[0]) return 14;
    double start = FTimer::Read(); if (FTimer::Read() < start || FTimer::m_fFreq <= 0) return 15;
    lua_State* lua = luaL_newstate(); if (!lua) return 16;
    luaL_openlibs(lua);
    if (luaL_dostring(lua, "local x=0 for i=1,3 do x=x+i end return x") || lua_tointeger(lua,-1) != 6) return 17;
    int called = 0;
    if (!FLua::Details::CCallWithErrorHandling(lua, protectedSuccess, &called) || called != 1 || lua_gettop(lua) != 1 || lua_tointeger(lua, -1) != 6) return 54;
    lua_getglobal(lua, "registered"); if (lua_tointeger(lua, -1) != 41) return 55;
    {
        FLua::Value value(lua, -1), copy(value), empty;
        if (!value.Valid() || !copy.Valid() || empty.Valid() || empty.Push()) return 56;
        lua_pop(lua, 1); value.Clear();
        if (!copy.Push() || lua_tointeger(lua, -1) != 41) return 57;
        value.Set(lua, -1); value.Set(lua, -1);
        if (lua_gettop(lua) != 2 || !value.Push() || lua_tointeger(lua, -1) != 41) return 59;
        lua_pop(lua, 1);
        lua_pushinteger(lua, 99); value.Set(lua, -1); lua_pop(lua, 1);
        if (!value.Push() || lua_tointeger(lua, -1) != 99) return 60;
        lua_pop(lua, 1);
        lua_pop(lua, 1);
        lua_pushnil(lua); FLua::Value nil(lua, -1); lua_pop(lua, 1);
        if (!nil.Valid() || !nil.Push() || !lua_isnil(lua, -1)) return 58;
        lua_pop(lua, 1);
        lua_newtable(lua); FLua::Table table(lua, -1), emptyTable; lua_pop(lua, 1);
        table["answer"] = 42;
        if (emptyTable.Push() || !table.Push()) return 61;
        lua_getfield(lua, -1, "answer");
        if (lua_tointeger(lua, -1) != 42) return 62;
        lua_pop(lua, 2);
    }
    lua_close(lua);
    Database::R1Probe(-7, 2.5, &g_CRC32, true, -99, 1.25f);
    return 99;
}
''')
            host_source = (root / 'host/host.cpp').read_text()
            redirect = host_source[host_source.index('static int redirectImport('):host_source.index('// The game id (')]
            source.write_text(source.read_text().replace('struct NativeArchiveOwner {', redirect + '''
extern "C" __declspec(dllimport) long __stdcall CoCreateGuid(GUID*);
static HRESULT WINAPI probeGuid(GUID* g) { memset(g, 0, sizeof *g); g->Data1 = 42; return S_OK; }
struct NativeArchiveOwner {'''))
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
                '/NODEFAULTLIB:libcmt.lib', '/NODEFAULTLIB:libcpmt.lib', '/LIBPATH:' + str(vc / 'lib/amd64'),
                '/MANIFEST:EMBED', '/MANIFESTINPUT:' + str(out / 'host-amd64.manifest'),
                '/LIBPATH:' + str(sdk / 'Lib/x64'), 'msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', 'ole32.lib',
                work / 'probe.obj', work / 'stub.obj', out / 'fireworks.obj', out / 'r1_journal.obj', out / 'db_x64.obj',
                out / 'r1_sqlite.lib', out / 'r1_varargs.obj', out / 'r1_closed_data.obj', out / 'CvGameCore_Expansion2-abort.obj',
                out / 'r1_lua.lib'], check=True, capture_output=True)
            normal = work / 'normal_exit.jsonl'; killed = work / 'killed.jsonl'
            subprocess.run([exe, 'journal_normal'], env=dict(env, CIV5_R1_JOURNAL=str(normal)), check=True, timeout=20)
            child = subprocess.Popen([exe, 'journal_kill'], env=dict(env, CIV5_R1_JOURNAL=str(killed)), stdout=subprocess.PIPE)
            try:
                self.assertEqual(child.stdout.read(5), b'ready')
            finally:
                child.kill(); child.wait(timeout=20); child.stdout.close()
            killed_bytes = killed.read_bytes()
            self.assertTrue(normal.read_bytes().startswith(killed_bytes))
            self.assertEqual(json.loads(killed_bytes.splitlines()[-1])['symbol'], 'probe.last_record')
            failed = subprocess.run([exe, 'journal_normal'], env=dict(env, CIV5_R1_JOURNAL=str(work/'absent/log')), timeout=20)
            self.assertEqual(failed.returncode, 74)
            journal = work / 'calls.jsonl'
            for mode, expected in [('stream', 0), ('stream_short', 78), ('stream_endian', 78)]:
                check = subprocess.run([exe, mode], env=dict(env, CIV5_R1_JOURNAL=str(work / (mode + '.jsonl'))), capture_output=True, timeout=20)
                self.assertEqual(check.returncode, expected, check.stderr)
            run = subprocess.run([exe], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 78, run.stderr)
            self.assertEqual((work / 'native.log').read_bytes(), b'value=7 text=written\n')
            records = [json.loads(line) for line in journal.read_text().splitlines()]
            self.assertEqual(records[-1]['event'], 'unsupported')
            self.assertEqual(records[-1]['args'], [-7, 'double-bits:4004000000000000', 'non-null pointer', True, -99, 'float-bits:3fa00000'])
            compact_journal = work / 'summary.jsonl'
            run = subprocess.run([exe], env=dict(env, CIV5_R1_JOURNAL=str(compact_journal), CIV5_R1_JOURNAL_SUMMARY='1'), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 78, run.stderr)
            offset, groups = 0, 0
            for row in map(json.loads, compact_journal.read_text().splitlines()):
                if row['event'] != 'summary':
                    self.assertEqual(row, records[offset])
                    offset += 1
                    continue
                groups += 1
                batch = records[offset:offset + row['args']['calls']]
                self.assertTrue(all(r['event'] == 'call' and r['args'] == [] for r in batch))
                self.assertEqual(Counter(r['symbol'] for r in batch), row['args']['counts'])
                order_hash = 14695981039346656037
                for r in batch:
                    for byte in r['symbol'].encode() + b'\0':
                        order_hash = ((order_hash ^ byte) * 1099511628211) & ((1 << 64) - 1)
                self.assertEqual(f'{order_hash:016x}', row['args']['ordered_fnv1a64'])
                offset += len(batch)
            self.assertGreater(groups, 0)
            self.assertEqual(offset, len(records))
            journal = work / 'varargs.jsonl'
            run = subprocess.run([exe, 'varargs'], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 78, run.stderr)
            record = json.loads(journal.read_text().splitlines()[-1])
            self.assertEqual(record['args'], dict(format='id=%d label=%s', formatted_arguments='id=-7 label=quoted text', truncated=False))
            journal = work / 'protected-error.jsonl'
            run = subprocess.run([exe, 'protected_error'], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 78, run.stderr)
            record = json.loads(journal.read_text().splitlines()[-1])
            self.assertEqual(record['symbol'], 'FLua::Details::CCallWithErrorHandling.error')
            self.assertEqual(record['args'], ['controlled protected error'])
            journal = work / 'worldbuilder.jsonl'
            run = subprocess.run([exe, 'worldbuilder', 'preload'], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 78, run.stderr)
            record = json.loads(journal.read_text().splitlines()[-1])
            self.assertEqual(record['event'], 'unsupported')
            self.assertEqual(record['symbol'], '?Preload@CvWorldBuilderMapLoader@@SA_NPEB_W_N@Z')
            self.assertEqual(record['args'], ['non-null pointer', False])
            database = work / 'text.db'
            with closing(sqlite3.connect(database)) as connection:
                connection.executescript("CREATE TABLE Languages(Type TEXT, TableName TEXT);"
                    "INSERT INTO Languages VALUES('en_US','wrong_table');"
                    "CREATE TABLE Language_en_US(Tag TEXT, Text TEXT, Plurality TEXT);"
                    "INSERT INTO Language_en_US(Tag,Text) VALUES('TXT_KEY_PROBE','Actual text');"
                    "INSERT INTO Language_en_US(Tag,Text) VALUES('TXT_KEY_EMPTY',''),('TXT_KEY_NULL',NULL),('TXT_KEY_UNICODE','AЖ😀');"
                    "INSERT INTO Language_en_US(Tag,Text) VALUES('TXT_KEY_REFERENCE','Nested {TXT_KEY_PROBE}'),"
                    "('TXT_KEY_UNSUPPORTED','{1_Num:number}'),('TXT_KEY_CYCLE','{TXT_KEY_CYCLE}');"
                    "INSERT INTO Language_en_US VALUES('TXT_KEY_PLURAL','Many','2'),('TXT_KEY_FORMS','Laborer|Laborers','1|2');")
                connection.executescript("ALTER TABLE Language_en_US ADD COLUMN Gender TEXT;"
                    "INSERT INTO Language_en_US(Tag,Text,Gender) VALUES('TXT_KEY_AN','Austrian','neuter:an'),"
                    "('TXT_KEY_THE','Alhambra','neuter:the'),('TXT_KEY_NO_ARTICLE','Broadway','neuter:no_article');"
                    "INSERT INTO Language_en_US(Tag,Text) VALUES('TXT_KEY_ARTICLE','{1: gender *:an?an {1}; *:the?the {1}; *:no_article?{1}; other?a {1};}'),"
                    "('TXT_KEY_UNCLOSED','{TXT_KEY_ARTICLE << {1}'),('TXT_KEY_BAD_INVOCATION','{TXT_KEY_ARTICLE << {0}}');")
            journal = work / 'database.jsonl'
            run = subprocess.run([exe, 'database', database], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 0, run.stderr)
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute('SELECT TableName FROM Languages').fetchone(), ('Language_en_US',))
            with closing(sqlite3.connect(str(database) + '.cache')) as connection:
                self.assertEqual(connection.execute("SELECT name FROM sqlite_master WHERE name='Probe'").fetchone(), ('Probe',))
            journal = work / 'localization.jsonl'
            run = subprocess.run([exe, 'localization', database], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 0, run.stderr)
            records = [json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines()]
            self.assertIn(['TXT_KEY_EMPTY', ''], [r['args'] for r in records if r['symbol'] == 'Localization::Lookup.resolved'])
            stopped = subprocess.run([exe, 'localization', database, 'shutdown'], env=dict(env, CIV5_R1_JOURNAL=str(work / 'shutdown.jsonl')), capture_output=True, timeout=20)
            self.assertEqual(stopped.returncode, 78, stopped.stderr)
            self.assertEqual(json.loads((work / 'shutdown.jsonl').read_text().splitlines()[-1])['symbol'], 'Localization::Lookup.arguments')
            for key in ['txt_key_probe', "' OR 1=1 --", 'TXT_KEY_NULL']:
                run = subprocess.run([exe, 'localization', database, key], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
                self.assertEqual(run.returncode, 78 if key == 'TXT_KEY_NULL' else 0, run.stderr)
                records = [json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines()]
                reason = 'null_text' if key == 'TXT_KEY_NULL' else 'missing_key_fallback'
                self.assertIn([key], [r['args'] for r in records if r['symbol'] == 'Localization::Lookup.' + reason])
            for key, reason in [('TXT_KEY_UNSUPPORTED', 'argument'), ('TXT_KEY_CYCLE', 'reference_depth'), ('TXT_KEY_UNCLOSED', 'composition'), ('TXT_KEY_BAD_INVOCATION', 'invocation_argument')]:
                run = subprocess.run([exe, 'localization', database, key], env=dict(env, CIV5_R1_JOURNAL=str(journal)), capture_output=True, timeout=20)
                self.assertEqual(run.returncode, 78, run.stderr)
                records = [json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines()]
                self.assertEqual(records[-1]['symbol'], 'Localization::String::toUTF8.' + reason)


if __name__ == '__main__':
    unittest.main()
