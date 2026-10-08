"""Compile/link-only VP inventory. Never loads the output DLL or starts an engine.

python host/x64_inventory.py --out <new directory>
Uses CIV5_VP_SRC / CIV5_TOOLCHAIN like host/build.py. A failed AMD64 TU is
unmeasured, never an empty dependency list. No source or PCH edits are made.
"""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

try:
    from . import build
except ImportError:
    import build

ROOT = Path(__file__).resolve().parent.parent
GROUPS = ('Database', 'Localization', 'FireWorks', 'lua51', 'CRT', 'other')


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_source_provenance(manifest, repositories):
    recorded = {Path(name).resolve(): digest for name, digest in manifest.items()}
    checks = []
    for root, revision in repositories.items():
        git = ['git', '-C', str(root)]
        committed = subprocess.check_output(git + ['ls-tree', '-r', '--name-only', '-z', revision]).decode().split('\0')
        indexed = subprocess.check_output(git + ['ls-files', '-z']).decode().split('\0')
        counts = dict(blob=0, crlf=0)
        for name in sorted(set(committed + indexed) - {''}):
            path = (Path(root) / name).resolve()
            if path not in recorded:
                continue
            blob = subprocess.check_output(git + ['show', revision + ':' + name])
            expected = hashlib.sha256(blob).hexdigest()
            crlf = hashlib.sha256(blob.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')).hexdigest()
            if recorded[path] == expected:
                counts['blob'] += 1
            elif recorded[path] == crlf:
                counts['crlf'] += 1
            else:
                raise RuntimeError(f'source provenance mismatch: {path}: manifest={recorded[path]}; '
                                   f'commit={revision}; blob={expected}; crlf={crlf}')
        checks.append(dict(repository=str(root), commit=revision, tracked=sum(counts.values()), **counts))
    return checks


def recipe(tc, vp):
    """Read data, never import the build script (importing it runs a build)."""
    tree = ast.parse((tc / 'build_vp_clang_local.py').read_text(encoding='utf-8'))
    names = ('CPP', 'PCH_CPP', 'PCH_H', 'INCLUDE_DIRS', 'SHARED_PREDEFS',
             'CL_SUPPRESS', 'LIBS', 'DEFAULT_LIBS', 'DEF_FILE')
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in names:
                values[name] = ast.literal_eval(node.value)
            elif name == 'RELEASE_PREDEFS':
                assert isinstance(node.value, ast.BinOp) and node.value.left.id == 'SHARED_PREDEFS'
                values[name] = values['SHARED_PREDEFS'] + ast.literal_eval(node.value.right)
    # Keep flags from the actual local release recipe, without executing its I/O.
    func = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'build_cl_config_args')
    values['flags'] = ast.literal_eval(func.body[0].value)
    release = func.body[1]
    values['flags'] += [ast.literal_eval(n.value.args[0]) for n in release.body]
    for key in ('CPP', 'INCLUDE_DIRS', 'LIBS'):
        values[key] = [s.replace('\\', '/') for s in values[key]]
    for key in ('PCH_CPP', 'DEF_FILE'):
        values[key] = values[key].replace('\\', '/')
    project = vp / 'CvGameCoreDLL_Expansion2/VoxPopuli.vcxproj'
    project_tus = sorted('CvGameCoreDLL_Expansion2/' + n.attrib['Include'].replace('\\', '/')
                         for n in ET.parse(project).iter()
                         if n.tag.endswith('}ClCompile') and 'Include' in n.attrib)
    sources = sorted(values['CPP'] + [values['PCH_CPP']])
    if sources != project_tus:
        raise RuntimeError('TU manifest differs from VoxPopuli.vcxproj: ' + str(sorted(set(sources) ^ set(project_tus))))
    if len(set(sources)) != len(sources):
        raise RuntimeError('duplicate TU in recipe')
    values['sources'] = sources
    return values


def diagnostics(log):
    return [dict(file=m[1].replace('\\', '/'), line=int(m[2]), column=int(m[3]),
                 severity=m[4], message=m[5])
            for m in re.finditer(r'^(.+?)\((\d+),(\d+)\): (fatal error|error|warning): (.*)$', log, re.M)]


def link_diagnostics(log):
    blocks, other_errors = [], []
    for line in log.splitlines():
        if 'lld-link: error:' in line:
            match = re.fullmatch(r'lld-link: error: (<root>: )?undefined symbol: (\S.*)', line)
            if match:
                blocks.append(dict(symbol=match[2], root=bool(match[1]), references=[]))
            else:
                other_errors.append(line)
        elif blocks:
            blocks[-1]['references'].append(line)
    return blocks, other_errors


def undefined(log):
    return [b['symbol'] for b in link_diagnostics(log)[0]]


def reference_key(line, raw):
    match = re.fullmatch(r'(>>> (?:referenced by | +).+?):\((.+)\)', line)
    if not match:
        return line
    caller = undecorate(match[2]) if raw and match[2].startswith('?') else match[2]
    # DbgHelp and lld differ in spacing and the redundant __ptr64 annotation.
    tokens = tuple(t for t in re.findall(r'\w+|[^\w\s]', caller) if t != '__ptr64')
    return match[1], tokens


def undecorate(symbol, name_only=False):
    symbol = symbol.removeprefix('__imp_')
    if symbol.startswith('?'):
        api = ctypes.WinDLL('dbghelp').UnDecorateSymbolName
        api.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint, ctypes.c_uint]
        api.restype = ctypes.c_uint
        buffer = ctypes.create_string_buffer(32768)
        if not api(symbol.encode(), buffer, len(buffer), 0x1000 if name_only else 0):
            raise RuntimeError('cannot demangle ' + symbol)
        return buffer.value.decode()
    return re.sub(r'@\d+$', '', symbol.removeprefix('_')) if symbol.startswith('_') else symbol


def signature_key(demangled):
    # x86/x64 calling convention and pointer annotations are not ownership.
    value = re.sub(r'\b(__cdecl|__thiscall|__stdcall|__fastcall|__ptr64)\b', '', demangled)
    return re.sub(r'\s+', '', value)


def group_for(name, owners, demangled=None):
    if name.startswith('Database::'):
        return 'Database'
    if name.startswith('Localization::'):
        return 'Localization'
    if re.match(r'^lua(?:L|open)?_', name):
        return 'lua51'
    if name.startswith('std::') or name in owners.get('CRT', set()):
        return 'CRT'
    if name in owners.get('FireWorks', set()):
        # A qualified member belongs to its declaring class. Global overloaded
        # operators need their full signature: VP defines its own stream operators.
        if not name.startswith('operator') or signature_key(demangled or name) in owners.get('FireWorks_signatures', set()):
            return 'FireWorks'
    return 'other'


def validate_symbols(rows, owners, path='$.symbols'):
    """Validate names against the raw ABI symbols, not against a saved group label."""
    seen = set()
    for i, row in enumerate(rows):
        raw = row['symbol']
        if raw in seen:
            raise ValueError(f'{path}[{i}].symbol: duplicate {raw}')
        seen.add(raw)
        expected = dict(demangled=undecorate(raw), name=undecorate(raw, True))
        expected['group'] = group_for(expected['name'], owners, expected['demangled'])
        for key, value in expected.items():
            if row.get(key) != value:
                raise ValueError(f'{path}[{i}].{key}: {row.get(key)!r} != {value!r}')


def imported_symbols(log, dll):
    for block in re.findall(r'Import \{(.*?)\n\}', log, re.S):
        if re.search(r'^\s*Name: ' + re.escape(dll) + r'$', block, re.M):
            return sorted(re.findall(r'^\s*Symbol: (\S+) \(\d+\)$', block, re.M))
    raise RuntimeError('missing import descriptor: ' + dll)


def source_frequencies(vp, names):
    """Literal grep by leaf method name, including declarations and overloads."""
    paths = subprocess.check_output(['git', '-C', str(vp), 'ls-files', '-z']).decode().split('\0')
    texts = [(p, (vp / p).read_text(encoding='utf-8', errors='replace')) for p in paths
             if Path(p).suffix.lower() in ('.cpp', '.h', '.hpp', '.inl', '.c')]
    found = {}
    for name in sorted(set(names)):
        leaf = name.rsplit('::', 1)[-1]
        pattern = re.compile(r'(?<![\w~])' + re.escape(leaf) + r'\s*\(')
        sites = []
        for path, text in texts:
            for line, value in enumerate(text.splitlines(), 1):
                count = len(pattern.findall(value))
                if count:
                    sites.append(dict(file=path, line=line, occurrences=count))
        found[name] = dict(token=leaf, count=sum(s['occurrences'] for s in sites), sites=sites)
    return found


class CXString(ctypes.Structure):
    _fields_ = [('data', ctypes.c_void_p), ('flags', ctypes.c_uint)]


class CXCursor(ctypes.Structure):
    _fields_ = [('kind', ctypes.c_uint), ('xdata', ctypes.c_int), ('data', ctypes.c_void_p * 3)]


class CXType(ctypes.Structure):
    _fields_ = [('kind', ctypes.c_uint), ('data', ctypes.c_void_p * 2)]


class CXLocation(ctypes.Structure):
    _fields_ = [('data', ctypes.c_void_p * 2), ('offset', ctypes.c_uint)]


class InterfaceIndex:
    """Use the installed LLVM C index API to resolve overloads and virtual owners.

    This only parses x86 sources. A method name grep cannot distinguish e.g.
    ICvEngineUtility::reset from unrelated reset methods or the Push overloads.
    """
    CLASSES = {'ICvEngineUtility1', 'ICvEngineUtility2', 'ICvEngineUtility3', 'ICvEngineUtility4',
               'ICvUserInterface1', 'ICvUserInterface2', 'ICvEngineScriptSystem1', 'ICvEngineScriptSystemArgs1'}

    def __init__(self, inventory):
        self.inv = inventory
        self.dll = ctypes.CDLL(str(inventory.bin / 'libclang.dll'))
        p, u, c = ctypes.c_void_p, ctypes.c_uint, ctypes.c_char_p
        self.callback_type = ctypes.CFUNCTYPE(u, CXCursor, CXCursor, p)
        self.inclusion_callback_type = ctypes.CFUNCTYPE(None, p, ctypes.POINTER(CXLocation), u, p)
        def bind(name, result, args):
            f = getattr(self.dll, 'clang_' + name)
            f.restype, f.argtypes = result, args
            setattr(self, name, f)
        for name in ('getCursorSpelling', 'getCursorUSR'):
            bind(name, CXString, [CXCursor])
        for name in ('getCursorSemanticParent', 'getCursorReferenced'):
            bind(name, CXCursor, [CXCursor])
        bind('getCString', c, [CXString])
        bind('disposeString', None, [CXString])
        bind('createIndex', p, [ctypes.c_int, ctypes.c_int])
        bind('disposeIndex', None, [p])
        bind('parseTranslationUnit2', ctypes.c_int, [p, c, ctypes.POINTER(c), ctypes.c_int, p, u, u, ctypes.POINTER(p)])
        bind('disposeTranslationUnit', None, [p])
        bind('getTranslationUnitCursor', CXCursor, [p])
        bind('visitChildren', u, [CXCursor, self.callback_type, p])
        bind('getCursorType', CXType, [CXCursor])
        bind('CXXMethod_isVirtual', u, [CXCursor])
        bind('getTypeSpelling', CXString, [CXType])
        bind('getCursorLocation', CXLocation, [CXCursor])
        bind('getExpansionLocation', None, [CXLocation, ctypes.POINTER(p), ctypes.POINTER(u), ctypes.POINTER(u), ctypes.POINTER(u)])
        bind('getFileName', CXString, [p])
        bind('getInclusions', None, [p, self.inclusion_callback_type, p])
        bind('getOverriddenCursors', None, [CXCursor, ctypes.POINTER(ctypes.POINTER(CXCursor)), ctypes.POINTER(u)])
        bind('disposeOverriddenCursors', None, [ctypes.POINTER(CXCursor)])
        bind('getNumDiagnostics', u, [p])
        bind('getDiagnostic', p, [p, u])
        bind('getDiagnosticSeverity', u, [p])
        bind('formatDiagnostic', CXString, [p, u])
        bind('disposeDiagnostic', None, [p])
        self.methods, self.implemented, self.calls = {}, set(), {}

    def string(self, value):
        raw = self.getCString(value)
        text = raw.decode('utf-8', errors='replace') if raw else ''
        self.disposeString(value)
        return text

    def location(self, cursor):
        file = ctypes.c_void_p()
        line, column, offset = ctypes.c_uint(), ctypes.c_uint(), ctypes.c_uint()
        self.getExpansionLocation(self.getCursorLocation(cursor), ctypes.byref(file), ctypes.byref(line),
                                  ctypes.byref(column), ctypes.byref(offset))
        name = self.string(self.getFileName(file)) if file else ''
        if name:
            name = os.path.relpath(name, self.inv.vp).replace('\\', '/')
        return name, line.value, column.value

    def method(self, cursor):
        if cursor.kind != 21 or not self.CXXMethod_isVirtual(cursor):
            return None
        owner = self.string(self.getCursorSpelling(self.getCursorSemanticParent(cursor)))
        if owner not in self.CLASSES:
            return None
        usr = self.string(self.getCursorUSR(cursor))
        self.methods[usr] = dict(usr=usr, interface=owner, name=self.string(self.getCursorSpelling(cursor)),
                                 signature=self.string(self.getTypeSpelling(self.getCursorType(cursor))),
                                 declaration=self.location(cursor))
        return usr

    def overrides(self, cursor):
        ancestors, count = ctypes.POINTER(CXCursor)(), ctypes.c_uint()
        self.getOverriddenCursors(cursor, ctypes.byref(ancestors), ctypes.byref(count))
        try:
            for i in range(count.value):
                usr = self.method(ancestors[i])
                if usr:
                    self.implemented.add(usr)
                else:
                    self.overrides(ancestors[i])
        finally:
            self.disposeOverriddenCursors(ancestors)

    def parse(self, source, command, host=False):
        # libclang invokes the same clang-cl driver and consumes the ordinary PCH.
        args = ['--driver-mode=cl'] + [a for a in command[1:] if a not in (str(source), '/showIncludes') and not a.startswith('/Fo')]
        encoded = [a.encode() for a in args]
        argv = (ctypes.c_char_p * len(encoded))(*encoded)
        index, tu = self.createIndex(1, 0), ctypes.c_void_p()
        callback_errors = []
        includes = {source.resolve()}
        @self.inclusion_callback_type
        def include(file, stack, depth, data):
            try:
                path = Path(self.string(self.getFileName(file)))
                includes.add((path if path.is_absolute() else self.inv.vp / path).resolve())
            except Exception as error:
                callback_errors.append(str(error))
        @self.callback_type
        def visit(cursor, parent, data):
            try:
                if cursor.kind == 21:  # CXCursor_CXXMethod
                    self.method(cursor)
                    if host and self.location(cursor)[0] == os.path.relpath(ROOT / 'host/host.cpp', self.inv.vp).replace('\\', '/'):
                        self.overrides(cursor)
                elif not host and cursor.kind == 103:  # CXCursor_CallExpr
                    usr = self.method(self.getCursorReferenced(cursor))
                    if usr:
                        self.calls.setdefault(usr, set()).add(self.location(cursor))
                return 2  # CXChildVisit_Recurse
            except Exception as error:
                callback_errors.append(str(error))
                return 0
        try:
            code = self.parseTranslationUnit2(index, str(source).encode(), argv, len(argv), None, 0, 0, ctypes.byref(tu))
            if code or not tu:
                raise RuntimeError(f'libclang parse failed ({code}): {source}')
            self.getInclusions(tu, include, None)
            self.inv.dependencies['interfaces/' + str(source)] = sorted(map(str, includes))
            errors = []
            for i in range(self.getNumDiagnostics(tu)):
                diagnostic = self.getDiagnostic(tu, i)
                if self.getDiagnosticSeverity(diagnostic) >= 3:
                    errors.append(self.string(self.formatDiagnostic(diagnostic, 0)))
                self.disposeDiagnostic(diagnostic)
            if errors:
                raise RuntimeError(f'interface parse errors: {source}: {errors}')
            self.visitChildren(self.getTranslationUnitCursor(tu), visit, None)
            if callback_errors:
                raise RuntimeError('interface cursor traversal: ' + str(callback_errors))
        finally:
            if tu:
                self.disposeTranslationUnit(tu)
            self.disposeIndex(index)

    def run(self, records):
        previous_include = os.environ.get('INCLUDE')
        os.environ['INCLUDE'] = self.inv.env['INCLUDE']
        try:
            commands = []
            for record in records:
                if record['source'] == 'toolchain/clang.cpp':
                    continue
                command_path = self.inv.out / record['log'].replace('.log', '.command.json')
                command = json.loads(command_path.read_text(encoding='utf-8'))['argv']
                # Parse the PCH TU normally once to include inline-header calls.
                if record['source'] == self.inv.config['PCH_CPP']:
                    command = [a for a in command if not a.startswith(('/Yc', '/Fp'))]
                commands.append((self.inv.vp / record['source'], command))
            for i, (source, command) in enumerate(commands, 1):
                self.parse(source, command)
                if i % 30 == 0:
                    print(f'ICv semantic index: {i}/{len(commands)} TU', flush=True)
            source, command = commands[0]
            host_source = ROOT / 'host/host.cpp'
            command = [str(host_source) if a == str(source) else a for a in command]
            self.parse(host_source, command, host=True)
        finally:
            if previous_include is None:
                os.environ.pop('INCLUDE', None)
            else:
                os.environ['INCLUDE'] = previous_include
        noops = set(re.findall(r'^noop\s+(\S+)', (ROOT / 'host/engine_policy.txt').read_text(), re.M))
        rows = []
        for usr, method in sorted(self.methods.items()):
            family = ('engine' if method['interface'].startswith('ICvEngineUtility') else
                      'ui' if method['interface'].startswith('ICvUserInterface') else 'script')
            rows.append(dict(method, implemented=usr in self.implemented,
                             policy_noop=family + '.' + method['name'] in noops,
                             vp_call_sites=sorted(self.calls.get(usr, set()))))
        counts = dict(declared_methods=len(rows), implemented=sum(r['implemented'] for r in rows),
                      vp_called=sum(bool(r['vp_call_sites']) for r in rows),
                      vp_called_not_implemented=sum(bool(r['vp_call_sites']) and not r['implemented'] for r in rows),
                      vp_called_policy_noop=sum(bool(r['vp_call_sites']) and not r['implemented'] and r['policy_noop'] for r in rows),
                      vp_called_unsupported=sum(bool(r['vp_call_sites']) and not r['implemented'] and not r['policy_noop'] for r in rows))
        return dict(counts=counts, methods=rows, interface_classes=sorted(self.CLASSES),
                    scope='x86 compile-time calls, overload-aware USRs; shared ICvUnknown and DLL-owned interfaces excluded; static calls are not proof of runtime reachability')


class Inventory:
    def __init__(self, out):
        self.out = out
        self.vp, self.tc = Path(build.VP).resolve(), Path(build.TC).resolve()
        self.vc, self.sdk = Path(build.VC), Path(build.SDK)
        self.bin = self.tc / 'llvm19/bin'
        self.config = recipe(self.tc, self.vp)
        self.env = dict(os.environ, INCLUDE=f'{self.sdk}/Include;{self.vc}/include')
        # Never inherit a developer shell's architecture-dependent library search path.
        self.env.pop('LIB', None)
        self.dependencies = {}

    def call(self, directory, name, argv):
        argv = [str(a) for a in argv]
        completed = subprocess.run(argv, cwd=self.vp, env=self.env, capture_output=True,
                                   text=True, encoding='utf-8', errors='replace')
        log = completed.stdout + completed.stderr
        (directory / (name + '.log')).write_text(log, encoding='utf-8')
        write_json(directory / (name + '.command.json'), dict(argv=argv, exit=completed.returncode))
        return completed.returncode, log

    def record_includes(self, consumer, source, log):
        paths = {source.resolve()}
        for name in re.findall(r'^Note: including file:\s*(.+?)\s*$', log, re.M):
            path = Path(name)
            paths.add((path if path.is_absolute() else self.vp / path).resolve())
        self.dependencies[consumer] = sorted(map(str, paths))

    def check_inputs(self, before):
        write_json(self.out / 'dependencies.json', dict(sorted(self.dependencies.items())))
        consumed = {Path(p) for paths in self.dependencies.values() for p in paths}
        missing = consumed - {Path(p) for p in before}
        if missing:
            raise RuntimeError('consumed inputs absent from initial manifest: ' + ', '.join(map(str, sorted(missing))))
        for name, digest in before.items():
            if sha256(Path(name)) != digest:
                raise RuntimeError('inputs changed during inventory: ' + name)
        return dict(recorded=len(before), consumed=len(consumed), consumers=len(self.dependencies),
                    dependencies='dependencies.json', dependencies_sha256=sha256(self.out / 'dependencies.json'))

    def compile(self, arch, directory_name=None):
        directory_name = directory_name or arch
        directory = self.out / directory_name
        directory.mkdir()
        c = self.config
        flags = [('-m64' if arch == 'x64' else '-m32') if f == '-m32' else f for f in c['flags']]
        command = [self.bin / 'clang-cl.exe', *flags, '-ferror-limit=0', '/showIncludes',
                   *('/D' + d for d in c['RELEASE_PREDEFS']),
                   *('/I' + str(self.vp / d) for d in c['INCLUDE_DIRS']),
                   *('-Wno-' + d for d in c['CL_SUPPRESS'])]
        # Normal PCH only, no forced includes/defines or replacement headers. On a
        # failed PCH every TU is still attempted independently with ordinary includes.
        pch = directory / 'vp.pch'
        def compile_one(source, use_pch=False, create_pch=False):
            name = source.replace('/', '__').replace('.cpp', '')
            obj = directory / (name + '.obj')
            extra = []
            if create_pch or use_pch:
                extra = [('/Yc' if create_pch else '/Yu') + c['PCH_H'], '/Fp' + str(pch)]
            path = self.tc / 'clang.cpp' if source == 'toolchain/clang.cpp' else self.vp / source
            code, log = self.call(directory, name, [*command, path, '/Fo' + str(obj), *extra])
            self.record_includes(f'{directory_name}/{name}.log', path, log)
            return dict(source=source, exit=code, object=obj.name if code == 0 else None,
                        symbol_status='measured' if code == 0 else 'not_measured',
                        diagnostics=diagnostics(log), log=f'{directory_name}/{name}.log')
        first = compile_one(c['PCH_CPP'], create_pch=True)
        records = [first]
        inputs = c['CPP'] + ['toolchain/clang.cpp']
        def job(source):
            return compile_one(source, use_pch=first['exit'] == 0 and source != 'toolchain/clang.cpp')
        with ThreadPoolExecutor(max_workers=4) as pool:
            for index, record in enumerate(pool.map(job, inputs), 1):
                records.append(record)
                if index % 20 == 0 or index == len(inputs):
                    print(f'{arch}: {index}/{len(inputs)} TU attempts; {sum(r["exit"] != 0 for r in records)} failed', flush=True)
        records.sort(key=lambda r: r['source'])
        write_json(directory / 'compile.json', records)
        return records

    def link(self, arch, records, name, omit=(), demangle=True, directory_name=None):
        c = self.config
        directory_name = directory_name or arch
        directory = self.out / directory_name
        paths = [self.vc / 'lib', self.sdk / 'Lib'] if arch == 'x86' else [self.vc / 'lib/amd64', self.sdk / 'Lib/x64']
        args = [f'/MACHINE:{arch}', '/DLL', '/DEBUG', '/LTCG', '/DYNAMICBASE', '/NXCOMPAT',
                '/SUBSYSTEM:WINDOWS', '/MANIFEST:EMBED', '/OPT:REF', '/OPT:ICF', '/ERRORLIMIT:0',
                '/DEF:' + str(self.vp / c['DEF_FILE']), '/OUT:' + str(directory / (name + '.dll')),
                *('/LIBPATH:' + str(p) for p in paths)]
        if not demangle:
            args.append('/demangle:no')
        args += [str(directory / r['object']) for r in records if r['exit'] == 0]
        if arch == 'x86':
            args += [str(self.vp / p) for p in c['LIBS'] if p not in omit]
        args += c['DEFAULT_LIBS']
        rsp = directory / (name + '.rsp')
        rsp.write_text(subprocess.list2cmdline(args), encoding='utf-8')
        code, log = self.call(directory, name, [self.bin / 'lld-link.exe', '@' + str(rsp)])
        blocks, other_errors = link_diagnostics(log)
        return dict(exit=code, unresolved=[b['symbol'] for b in blocks], log=f'{directory_name}/{name}.log',
                    other_errors=other_errors)

    def defined(self, path, name):
        code, log = self.call(self.out, name, [self.bin / 'llvm-nm.exe', '--defined-only',
                                             '--extern-only', '--format=posix', path])
        if code:
            raise RuntimeError('llvm-nm failed: ' + str(path))
        return sorted(set(re.findall(r'^(\S+) [A-Za-z?] (?:[0-9a-fA-F-]+)(?: .*)?$', log, re.M)))

    def owners(self):
        owners = dict(FireWorks=set(), FireWorks_signatures=set(), CRT=set())
        for path in self.config['LIBS']:
            if path.startswith('FirePlace/'):
                symbols = self.defined(self.vp / path, Path(path).stem + '-symbols')
                owners['FireWorks'].update(undecorate(s, True) for s in symbols)
                owners['FireWorks_signatures'].update(signature_key(undecorate(s)) for s in symbols)
        for name in ('msvcrt', 'msvcprt'):
            owners['CRT'].update(undecorate(s, True) for s in self.defined(self.vc / 'lib/amd64' / (name + '.lib'), name + '-symbols'))
        write_json(self.out / 'owners.json', {g: sorted(v) for g, v in owners.items()})
        return owners

    def symbols(self, arch, records, human, owners, directory_name=None, name='link-raw', omit=()):
        raw = self.link(arch, records, name, omit=omit, demangle=False, directory_name=directory_name)
        if human['other_errors'] or raw['other_errors'] or raw['exit'] != human['exit'] or len(raw['unresolved']) != len(human['unresolved']):
            raise RuntimeError('raw/demangled linker diagnostics differ: ' + raw['log'])
        # Same lld, same input order. Verify every reference block before pairing names.
        def references(path, raw):
            log = (self.out / path).read_text(encoding='utf-8')
            blocks, errors = link_diagnostics(log)
            if errors:
                raise RuntimeError('unaccounted linker errors: ' + path)
            return [(b['root'], [reference_key(line, raw) for line in b['references']]) for b in blocks]
        if references(raw['log'], True) != references(human['log'], False):
            raise RuntimeError('raw/demangled reference blocks differ')
        rows = []
        for symbol, display in zip(raw['unresolved'], human['unresolved']):
            full_name = undecorate(symbol, True)
            rows.append(dict(symbol=symbol, demangled=undecorate(symbol), name=full_name,
                             lld_demangled=display, group=group_for(full_name, owners, undecorate(symbol))))
        rows.sort(key=lambda row: row['symbol'])
        validate_symbols(rows, owners)
        return rows

    def database_coverage(self):
        obj = self.out / 'db_x64.obj'
        command = [self.bin / 'clang-cl.exe', '-m64', '/c', '/MT', '/Od', '/fp:precise', '/EHsc', '/showIncludes',
                   '/GS-', '/GR-', '/Zl', '/Zc:wchar_t', '/Zc:sizedDealloc-', '/Zc:threadSafeInit-',
                   '/D_CRT_SECURE_NO_WARNINGS', '/DCIV5_DB_X64', '/DCvGameDatabaseAPI=',
                   '/I' + str(self.tc / 'sqlite-3071700'), '/I' + str(self.vp / 'CvGameDatabase/include'),
                   ROOT / 'host/db_x64.cpp', '/Fo' + str(obj)]
        code, log = self.call(self.out, 'db_x64-build', command)
        self.record_includes('db_x64-build.log', ROOT / 'host/db_x64.cpp', log)
        if code:
            raise RuntimeError('existing db_x64.cpp does not compile; see db_x64-build.log')
        return [dict(symbol=s, demangled=undecorate(s), name=undecorate(s, True))
                for s in self.defined(obj, 'db_x64-symbols') if '@Database@@' in s]

    def run(self):
        result = dict(schema=1, status='RUNNING', compiled_only=True, recipe=self.config,
                      gates={}, groups={g: 0 for g in GROUPS}, total=0)
        write_json(self.out / 'result.json', result)
        try:
            inputs = self.input_files()
            before = {str(p): sha256(p) for p in inputs}
            write_json(self.out / 'inputs.json', before)
            result['provenance'] = dict(
                repository_head=subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
                vp_head=subprocess.check_output(['git', '-C', str(self.vp), 'rev-parse', 'HEAD'], text=True).strip(),
                compiler=subprocess.check_output([str(self.bin / 'clang-cl.exe'), '--version'], text=True).strip(),
                inputs_sha256=sha256(self.out / 'inputs.json'))
            result['source_provenance'] = check_source_provenance(before, {
                ROOT: result['provenance']['repository_head'], self.vp: result['provenance']['vp_head']})
            result['gates']['source_provenance'] = 'PASS'
            x86 = self.compile('x86')
            result['x86_compile'] = x86
            result['x86_link'] = self.link('x86', x86, 'link')
            if (any(r['exit'] for r in x86) or result['x86_link']['exit'] or result['x86_link']['unresolved']
                    or result['x86_link']['other_errors']):
                raise RuntimeError('x86 positive control failed; see x86/compile.json and x86/link.log')
            result['gates']['x86_control'] = 'PASS'
            print('x86 control PASS: full DLL, zero unresolved symbols', flush=True)
            code, imports = self.call(self.out, 'x86-imports', [self.bin / 'llvm-readobj.exe',
                                                             '--file-headers', '--coff-imports', self.out / 'x86/link.dll'])
            if code or 'IMAGE_FILE_MACHINE_I386' not in imports:
                raise RuntimeError('x86 PE machine/import inspection failed')
            owners = self.owners()
            omitted = ['CvGameDatabase/lib/CvGameDatabaseWin32.lib']
            negative = self.link('x86', x86, 'without-database', omit=omitted)
            negative_rows = self.symbols('x86', x86, negative, owners, name='without-database-raw', omit=omitted)
            pe_imports = imported_symbols(imports, 'CvGameDatabaseWin32Final Release.dll')
            library_definitions = set(self.defined(self.vp / omitted[0], 'database-library-symbols'))
            rsp = self.out / 'x86-objects.rsp'
            rsp.write_text(subprocess.list2cmdline([str(self.out / 'x86' / r['object']) for r in x86]), encoding='utf-8')
            code, requests = self.call(self.out, 'x86-object-requests', [self.bin / 'llvm-nm.exe',
                '--undefined-only', '--extern-only', '--format=posix', '@' + str(rsp)])
            if code:
                raise RuntimeError('cannot inspect x86 object requests')
            expected = sorted(set(re.findall(r'^(\S+) U(?:\s|$)', requests, re.M)) & library_definitions)
            actual = sorted(s['symbol'] for s in negative_rows)
            if not expected or negative['exit'] == 0 or actual != expected or any(s['group'] != 'Database' for s in negative_rows):
                raise RuntimeError('negative_controls.remove_database.symbols: missing=' + str(sorted(set(expected) - set(actual))) +
                                   '; extra=' + str(sorted(set(actual) - set(expected))))
            result['negative_controls'] = dict(remove_database=dict(status='PASS', removed=omitted,
                expected_from_object_requests_and_library_definitions=expected, actual=actual, log=negative['log'],
                positive_pe_imports=pe_imports,
                requested_but_optimized_out=sorted({s.removeprefix('__imp_') for s in expected} - set(pe_imports))))
            result['gates']['remove_database'] = 'PASS'
            x64 = self.compile('x64')
            result['x64_compile'] = x64
            result['x64_link'] = self.link('x64', x64, 'link')
            rows = self.symbols('x64', x64, result['x64_link'], owners)
            if result['x64_link']['other_errors'] or not rows:
                raise RuntimeError('x64 link did not produce a complete unresolved diagnostic list')
            result['symbols'] = rows
            result['total'] = len(rows)
            result['groups'] = {g: sum(s['group'] == g for s in rows) for g in GROUPS}
            result['not_measured_tus'] = [r['source'] for r in x64 if r['exit']]
            result['gates']['link_inventory'] = 'PASS'
            changed = [dict(r) for r in rows]
            changed[0]['demangled'] = 'Localization::tampered'
            try:
                validate_symbols(changed, owners)
            except ValueError as error:
                mutation_path = str(error)
                if not mutation_path.startswith('$.symbols[0].demangled:'):
                    raise
            else:
                raise RuntimeError('negative_controls.demangled_mutation: false PASS')
            result['negative_controls']['demangled_mutation'] = dict(status='PASS', first_diff=mutation_path)
            result['gates']['demangled_mutation'] = 'PASS'
            covered = self.database_coverage()
            definitions = {r['symbol'] for r in covered}
            for row in rows:
                row['covered_by_db_x64'] = row['symbol'].removeprefix('__imp_') in definitions
            result['db_x64'] = dict(definitions=covered, required_covered=sum(r['covered_by_db_x64'] for r in rows),
                                    match='exact decorated AMD64 symbol, ignoring only __imp_; compiled alone, never linked into VP')
            frequencies = source_frequencies(self.vp, [r['name'] for r in rows])
            write_json(self.out / 'frequencies.json', frequencies)
            for row in rows:
                row['source_occurrences'] = frequencies[row['name']]['count']
            write_json(self.out / 'result.json', result)
            interfaces = InterfaceIndex(self).run(x86)
            write_json(self.out / 'interfaces.json', interfaces)
            result['interfaces'] = dict(counts=interfaces['counts'], detail='interfaces.json', scope=interfaces['scope'])
            result['gates']['interfaces'] = 'PASS'
            repeat = self.compile('x64', 'x64-repeat')
            repeat_link = self.link('x64', repeat, 'link', directory_name='x64-repeat')
            repeated_rows = self.symbols('x64', repeat, repeat_link, owners, directory_name='x64-repeat')
            fields = ('symbol', 'demangled', 'name', 'lld_demangled', 'group')
            first = [{k: r[k] for k in fields} for r in rows]
            if first != repeated_rows:
                raise RuntimeError('repeatability.symbols: inventories differ')
            def compile_projection(records):
                return [dict(source=r['source'], exit=r['exit'], diagnostics=r['diagnostics']) for r in records]
            if compile_projection(x64) != compile_projection(repeat):
                raise RuntimeError('repeatability.compile: outcomes/diagnostics differ')
            result['repeatability'] = dict(status='PASS', fresh_compilations=2, stable_order=True,
                                            symbols_sha256=hashlib.sha256(json.dumps(first, sort_keys=True).encode()).hexdigest())
            result['gates']['repeatability'] = 'PASS'
            result['input_integrity'] = self.check_inputs(before)
            result['gates']['input_integrity'] = 'PASS'
            result['status'] = 'PARTIAL' if result['not_measured_tus'] else 'PASS'
            result['acceptance'] = 'PASS'
            result['limits'] = [
                'Not a port or x64 simulation; outputs are never loaded.',
                'Missing TU dependencies are not measured. Other also contains definitions from those absent TUs.',
                'Source frequencies are literal name-token grep counts in tracked VP C/C++ sources and headers; declarations, comments and overloads share counts.',
                'No static sizeof/serialization safety proof; compiler errors and warnings are retained, not repaired.',
                'FireWorks includes FLua archive support; WorldBuilderMap and CvGameCoreDLLUtil belong to other.',
                'ICv counts are compiler-resolved x86 static calls; policy noops are not implementations; shared ICvUnknown has no unique exe direction.',
            ]
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            result.update(status='BLOCKED', acceptance='BLOCKED', error=str(error))
        finally:
            write_json(self.out / 'result.json', result)
        return result

    def input_files(self):
        tracked = subprocess.check_output(['git', '-C', str(self.vp), 'ls-files', '-z']).decode().split('\0')
        paths = {self.vp / p for p in tracked if Path(p).suffix.lower() in
                 ('.cpp', '.h', '.hpp', '.inl', '.c', '.lib', '.obj', '.def', '.vcxproj')}
        paths.update(self.vp / p for p in self.config['LIBS'])
        paths.update(self.tc / p for p in ('clang.cpp', 'build_vp_clang_local.py', 'sqlite-3071700/sqlite3.h'))
        paths.update(self.bin / p for p in ('clang-cl.exe', 'lld-link.exe', 'llvm-nm.exe', 'llvm-readobj.exe', 'libclang.dll'))
        paths.update(ROOT / 'host' / p for p in ('x64_inventory.py', 'build.py', 'host.cpp', 'stubs.h', 'engine_policy.txt', 'db_x64.cpp'))
        paths.update(self.vp.glob('*.inc'))
        paths.update((ROOT / 'host').glob('*.h'))
        # Generated/untracked headers and arbitrary include suffixes are compiler inputs too.
        for base in (*(self.vp / p for p in self.config['INCLUDE_DIRS']), self.vc / 'include',
                     self.sdk / 'Include', self.tc / 'llvm19/lib/clang/19/include'):
            paths.update(p for p in base.rglob('*') if p.is_file())
        # Both architecture CRTs and SDK import libraries are input, never output.
        for base in (self.vc / 'lib', self.sdk / 'Lib'):
            paths.update(p for p in base.rglob('*.lib') if p.is_file())
        return sorted({p.resolve() for p in paths})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        print('BLOCKED: output directory already exists:', out)
        return 1
    try:
        result = Inventory(out).run()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        result = dict(status='BLOCKED', error=str(error))
        write_json(out / 'result.json', result)
    print(result['status'], out / 'result.json')
    return 0 if result['status'] in ('PASS', 'PARTIAL') else 1


if __name__ == '__main__':
    sys.exit(main())
