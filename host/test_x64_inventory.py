"""Regression checks for the compile-only P3.4 measurement and its rejection paths."""
import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from host import x64_inventory as inventory


class InventoryTests(unittest.TestCase):
    SYMBOL = '__imp_?Execute@Connection@Database@@QEBA_NAEAVResults@2@PEBDH@Z'

    def row(self):
        return dict(symbol=self.SYMBOL, demangled=inventory.undecorate(self.SYMBOL),
                    name='Database::Connection::Execute', group='Database')

    def test_demangled_name_tamper_rejected_even_with_same_namespace(self):
        row = self.row()
        inventory.validate_symbols([row], {})
        row['demangled'] = row['demangled'].replace('Execute', 'Bind')
        with self.assertRaisesRegex(ValueError, r'^\$\.symbols\[0\]\.demangled:'):
            inventory.validate_symbols([row], {})

    def test_group_tamper_has_exact_path(self):
        row = self.row()
        row['group'] = 'Localization'
        with self.assertRaisesRegex(ValueError, r'^\$\.symbols\[0\]\.group:'):
            inventory.validate_symbols([row], {})

    def test_duplicate_symbols_not_double_counted_as_valid(self):
        row = self.row()
        with self.assertRaisesRegex(ValueError, r'^\$\.symbols\[1\]\.symbol: duplicate'):
            inventory.validate_symbols([row, copy.deepcopy(row)], {})

    def test_exact_abi_keeps_overloads_distinct(self):
        symbols = ['?Bind@Results@Database@@QEAA_NHPEBD_N@Z',
                   '?Bind@Results@Database@@QEAA_NHPEBDH_N@Z']
        self.assertEqual(inventory.undecorate(symbols[0], True), inventory.undecorate(symbols[1], True))
        self.assertNotEqual(inventory.undecorate(symbols[0]), inventory.undecorate(symbols[1]))

    def test_fireworks_ownership_is_measured_not_first_letter(self):
        owners = {'FireWorks': {'FDataStream::Read'}, 'CRT': {'malloc'}}
        self.assertEqual('FireWorks', inventory.group_for('FDataStream::Read', owners))
        self.assertEqual('other', inventory.group_for('FantasyNewClass::Read', owners))
        self.assertEqual('CRT', inventory.group_for('malloc', owners))
        self.assertEqual('lua51', inventory.group_for('luaL_loadbuffer', owners))

    def test_global_stream_operator_does_not_steal_missing_vp_definition(self):
        library = 'FDataStream & __cdecl operator<<(FDataStream &, int)'
        owners = {'FireWorks': {'operator<<'}, 'FireWorks_signatures': {inventory.signature_key(library)}}
        self.assertEqual('FireWorks', inventory.group_for('operator<<', owners, library))
        self.assertEqual('other', inventory.group_for('operator<<', owners,
                         'FDataStream & __cdecl operator<<(FDataStream &, CvCityEspionage const &)'))

    def test_lld_list_beyond_default_twenty_errors(self):
        names = [f'?symbol{i}' for i in range(57)]
        log = '\n'.join(f'lld-link: error: undefined symbol: {s}\n>>> referenced by file.obj' for s in names)
        self.assertEqual(names, inventory.undefined(log))

    def test_imports_select_exact_dll_not_adjacent_descriptor(self):
        log = ('Import {\n Name: other.dll\n Symbol: wrong (0)\n}\n'
               'Import {\n Name: CvGameDatabaseWin32Final Release.dll\n Symbol: ?two (2)\n Symbol: ?one (1)\n}\n')
        self.assertEqual(['?one', '?two'], inventory.imported_symbols(log, 'CvGameDatabaseWin32Final Release.dll'))
        with self.assertRaisesRegex(RuntimeError, 'missing import descriptor'):
            inventory.imported_symbols(log, 'missing.dll')

    def test_diagnostics_preserve_pointer_warning_and_error_locations(self):
        log = ('C:\\VP Folder\\a.cpp(42,7): error: no matching function for call to \'min\'\n'
               'C:\\VP Folder\\b.h(9,2): warning: cast to smaller integer type\n'
               'C:\\VP Folder\\b.h(1,1): note: candidate template ignored\n')
        rows = inventory.diagnostics(log)
        self.assertEqual(2, len(rows))
        self.assertEqual(('C:/VP Folder/a.cpp', 42, 7, 'error'),
                         tuple(rows[0][k] for k in ('file', 'line', 'column', 'severity')))
        self.assertEqual('warning', rows[1]['severity'])

    def test_method_grep_has_identifier_boundaries_and_explicit_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.cpp').write_text('GetInt(0); OtherGetInt(0);\n// GetInt(name)\nGetInt64(0);\n')
            (root / 'a.h').write_text('int GetInt(int); int GetInt(const char*);\n')
            with patch.object(inventory.subprocess, 'check_output', return_value=b'a.cpp\0a.h\0'):
                rows = inventory.source_frequencies(root, ['Database::Results::GetInt'])
            self.assertEqual(4, rows['Database::Results::GetInt']['count'])
            self.assertEqual(3, len(rows['Database::Results::GetInt']['sites']))

    def test_manifest_omission_rejected_against_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'CvGameCoreDLL_Expansion2').mkdir()
            (root / 'CvGameCoreDLL_Expansion2/VoxPopuli.vcxproj').write_text(
                '<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003">'
                '<ClCompile Include="one.cpp"/><ClCompile Include="forgotten.cpp"/></Project>')
            (root / 'build_vp_clang_local.py').write_text(
                "CPP=['CvGameCoreDLL_Expansion2/one.cpp']\nPCH_CPP='pch.cpp'\nPCH_H='pch.h'\n"
                "INCLUDE_DIRS=[]\nSHARED_PREDEFS=[]\nRELEASE_PREDEFS=SHARED_PREDEFS+[]\n"
                "CL_SUPPRESS=[]\nLIBS=[]\nDEFAULT_LIBS=[]\nDEF_FILE='export.def'\n"
                "def build_cl_config_args(config):\n args=['-m32']\n if config:\n  args.append('/Ox')\n")
            with self.assertRaisesRegex(RuntimeError, 'forgotten.cpp'):
                inventory.recipe(root, root)

    def test_existing_output_refused_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = Path(tmp) / 'result.json'
            result.write_text('original evidence')
            process = subprocess.run([sys.executable, str(Path(inventory.__file__)), '--out', tmp],
                                     capture_output=True, text=True)
            self.assertEqual(1, process.returncode)
            self.assertIn('already exists', process.stdout)
            self.assertEqual('original evidence', result.read_text())

    def test_source_provenance_accepts_only_committed_blob_or_crlf(self):
        with tempfile.TemporaryDirectory(prefix='inventory provenance ') as tmp:
            repositories, manifest, sources = {}, {}, []
            for name in ('host', 'vp'):
                root = Path(tmp) / name
                subprocess.run(['git', 'init', '-q', str(root)], check=True)
                source = root / 'source with spaces.py'
                source.write_bytes(b'first\nsecond\n')
                subprocess.run(['git', '-C', str(root), '-c', 'core.autocrlf=false', 'add', '.'], check=True)
                subprocess.run(['git', '-C', str(root), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                                'commit', '-qm', 'fixture'], check=True)
                repositories[root] = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
                sources.append(source)
                manifest[str(source)] = inventory.sha256(source)
            sources[1].write_bytes(b'first\r\nsecond\r\n')
            manifest[str(sources[1])] = inventory.sha256(sources[1])
            checks = inventory.check_source_provenance(manifest, repositories)
            self.assertEqual([(1, 1, 0), (1, 0, 1)], [(c['tracked'], c['blob'], c['crlf']) for c in checks])
            for source in sources:
                for content in (b'first\r\nsecond\n', b'changed\nsecond\n'):
                    with self.subTest(source=source, content=content):
                        changed = dict(manifest)
                        source.write_bytes(content)
                        changed[str(source)] = inventory.sha256(source)
                        with self.assertRaisesRegex(RuntimeError, 'source provenance mismatch:') as error:
                            inventory.check_source_provenance(changed, repositories)
                        self.assertIn(str(source), str(error.exception))
            sources[0].write_bytes(b'first\nsecond\n')
            forged = dict(manifest, **{str(sources[0]): '0' * 64})
            with self.assertRaisesRegex(RuntimeError, 'source provenance mismatch:'):
                inventory.check_source_provenance(forged, repositories)
            new = sources[0].parent / 'new.py'
            new.write_bytes(b'not committed\n')
            subprocess.run(['git', '-C', str(new.parent), 'add', 'new.py'], check=True)
            with self.assertRaises(subprocess.CalledProcessError):
                inventory.check_source_provenance({str(new): inventory.sha256(new)}, repositories)

    def test_consumed_generated_and_host_headers_are_hashed_and_mutations_rejected(self):
        with tempfile.TemporaryDirectory(prefix='inventory inputs ') as tmp:
            root = Path(tmp)
            vp, host = root / 'vp', root / 'host'
            (vp / 'include').mkdir(parents=True)
            host.mkdir()
            source = vp / 'probe.cpp'
            source.write_text('#include "commit_id.inc"\n#include "../host/actions.h"\n'
                              '#include "include/extensionless"\n'
                              'namespace Database { int INC(); int HOST(); }\n'
                              'extern "C" __declspec(dllexport) int probe() { return Database::INC()+Database::HOST(); }\n')
            inc, action = vp / 'commit_id.inc', host / 'actions.h'
            inc.write_text('#define INC Before\n')
            action.write_text('#define HOST HostBefore\n')
            (vp / 'include/extensionless').write_text('#include "nested.payload"\n')
            (vp / 'include/nested.payload').write_text('// generated transitive dependency\n')
            for name in ('x64_inventory.py', 'build.py', 'host.cpp', 'stubs.h', 'engine_policy.txt', 'db_x64.cpp',
                         'diagnostics.h', 'observation.h', 'session.h'):
                (host / name).write_text('// fixture\n')
            subprocess.run(['git', 'init', '-q', str(vp)], check=True)
            subprocess.run(['git', '-C', str(vp), 'add', 'probe.cpp'], check=True)
            inv = inventory.Inventory.__new__(inventory.Inventory)
            inv.vp, inv.out = vp, root
            inv.tc = Path(inventory.build.TC).resolve()
            inv.bin = inv.tc / 'llvm19/bin'
            inv.vc, inv.sdk = Path(inventory.build.VC), Path(inventory.build.SDK)
            inv.config = dict(LIBS=[], INCLUDE_DIRS=['include'])
            inv.env, inv.dependencies = dict(os.environ), {}
            with patch.object(inventory, 'ROOT', root):
                inputs = inv.input_files()
            required = [inc, *(host / name for name in ('actions.h', 'diagnostics.h', 'observation.h', 'session.h')),
                        vp / 'include/extensionless', vp / 'include/nested.payload']
            self.assertTrue(set(required) <= set(inputs))
            before = {str(p): inventory.sha256(p) for p in inputs}
            original = {p: p.read_bytes() for p in (inc, action)}
            for arch, flag in (('x86', '-m32'), ('x64', '-m64')):
                for p, content in original.items():
                    p.write_bytes(content)
                baseline = None
                for variant, changed, content in (('before', None, None), ('inc', inc, '#define INC After\n'),
                                                   ('host', action, '#define HOST HostAfter\n')):
                    with self.subTest(arch=arch, variant=variant):
                        for p, value in original.items():
                            p.write_bytes(value)
                        if changed:
                            changed.write_text(content)
                        obj = root / f'{arch}-{variant}.obj'
                        code, log = inv.call(root, obj.stem, [inv.bin / 'clang-cl.exe', flag, '/c', '/Zl', '/GS-',
                                                            '/showIncludes', source, '/Fo' + str(obj)])
                        self.assertEqual(0, code, log)
                        inv.record_includes(obj.stem, source, log)
                        self.assertTrue({str(inc), str(action), str(vp / 'include/nested.payload')} <=
                                        set(inv.dependencies[obj.stem]))
                        code, log = inv.call(root, obj.stem + '-link', [inv.bin / 'lld-link.exe', '/MACHINE:' + arch,
                            '/DLL', '/NOENTRY', '/NODEFAULTLIB', '/ERRORLIMIT:0', '/demangle:no', obj,
                            '/OUT:' + str(obj.with_suffix('.dll'))])
                        self.assertEqual(1, code, log)
                        symbols = inventory.undefined(log)
                        self.assertEqual(2, len(symbols), log)
                        if changed:
                            self.assertNotEqual(baseline, symbols)
                            with self.assertRaises(RuntimeError) as error:
                                inv.check_inputs(before)
                            self.assertEqual('inputs changed during inventory: ' + str(changed), str(error.exception))
                        else:
                            inv.check_inputs(before)
                        baseline = symbols
            for p, content in original.items():
                p.write_bytes(content)
            inv.check_inputs(before)
            for p in (inc, action, vp / 'include/nested.payload'):
                with self.subTest(omitted=p):
                    omitted = dict(before)
                    del omitted[str(p)]
                    with self.assertRaisesRegex(RuntimeError, 'consumed inputs absent from initial manifest:'):
                        inv.check_inputs(omitted)
            action.unlink()
            with self.assertRaises(FileNotFoundError):
                inv.check_inputs(before)

    def test_semantic_index_distinguishes_overloads_static_and_unrelated_methods(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vp, host = root / 'vp-src', root / 'host'
            vp.mkdir()
            host.mkdir()
            header = ('struct ICvEngineUtility1 { virtual int Foo(int)=0; virtual int Foo(float)=0; '
                      'static int GetInterfaceId(); };\nstruct Other { int Foo(int); };\n')
            source = vp / 'probe.cpp'
            source.write_text(header + 'int use(ICvEngineUtility1* e, Other* x) { return e->Foo(1)+x->Foo(1); }\n')
            implementation = host / 'host.cpp'
            included = host / 'implementation.h'
            included.write_text(header)
            implementation.write_text('#include "implementation.h"\nstruct Engine : ICvEngineUtility1 { int Foo(int) override { return 1; } };\n')
            inv = SimpleNamespace(vp=vp, bin=Path(inventory.build.TC) / 'llvm19/bin', dependencies={})
            index = inventory.InterfaceIndex(inv)
            with patch.object(inventory, 'ROOT', root):
                for path, is_host in ((source, False), (implementation, True)):
                    index.parse(path, [str(inv.bin / 'clang-cl.exe'), '-m32', '/c', str(path)], host=is_host)
            self.assertIn(str(included), inv.dependencies['interfaces/' + str(implementation)])
            self.assertEqual(2, len(index.methods))
            self.assertEqual(1, len(index.calls))
            self.assertEqual(set(index.calls), index.implemented)
            called = index.methods[next(iter(index.calls))]
            self.assertEqual('int (int) __attribute__((thiscall))', called['signature'])


if __name__ == '__main__':
    unittest.main()
