"""Fixed P3.2 database corpus. Only native Firaxis x86 output is the reference."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from stand.snapdiff import first_diff

DIAGNOSTICS = {'pointer_bits', 'module'}
TOP_KEYS = DIAGNOSTICS | {'version', 'sqlite_version', 'status', 'stage', 'error_code', 'error_message',
                          'closed', 'file_reopened_exclusively', 'passes'}
PASS_KEYS = {'columns', 'rows', 'terminal_code', 'statements_before_release', 'statements_after_release'}
CELL_KEYS = {'type', 'type_name', 'int32', 'int64', 'float64_bits', 'bool', 'text'}
TYPE_NAMES = {1: 'integer', 2: 'float', 3: 'text', 5: 'null', 6: 'boolean'}
# Measured in the real Firaxis DLL; agreement on an unknown backend is insufficient.
SQLITE_VERSION = '3.7.17'
SQLITE_SOURCE_ID = '2013-05-20 00:56:22 118a3b35693b134d56ebd780123b7fd6f1497668'
SQLITE_OPTIONS = ['OMIT_AUTHORIZATION', 'OMIT_AUTOINIT', 'OMIT_DEPRECATED', 'OMIT_PROGRESS_CALLBACK',
                  'OMIT_TCL_VARIABLE', 'TEMP_STORE=2', 'THREADSAFE=1']
IDENTITY_CASES = ('backend_identity', 'backend_options')
# name, database, SQL, expected stage(s), error code, row expectation
CASES = [
    ('units', 'modded', 'SELECT ID, Type, Cost FROM Units ORDER BY ID LIMIT 8', ('complete',), 101, 'rows'),
    ('buildings', 'modded', 'SELECT ID, Type, Cost FROM Buildings ORDER BY ID LIMIT 8', ('complete',), 101, 'rows'),
    ('technologies', 'modded', 'SELECT ID, Type, Cost FROM Technologies ORDER BY ID LIMIT 8', ('complete',), 101, 'rows'),
    # CvTechClasses.cpp uses this actual VP relationship to resolve prerequisite IDs.
    ('tech_prerequisites', 'modded', 'SELECT p.TechType, p.PrereqTech, t.ID FROM Technology_PrereqTechs p '
     'INNER JOIN Technologies t ON t.Type = p.PrereqTech ORDER BY p.TechType, p.PrereqTech, t.ID LIMIT 8',
     ('complete',), 101, 'rows'),
    ('typed', 'fixture', 'SELECT * FROM Probe ORDER BY id', ('complete',), 101, 'rows'),
    ('empty', 'fixture', 'SELECT * FROM Probe WHERE id < 0 ORDER BY id', ('complete',), 101, 'empty'),
    ('missing_db', 'missing', 'SELECT * FROM Probe', ('open',), 14, 'empty'),
    ('corrupt_db', 'corrupt', 'SELECT * FROM Probe', ('open', 'execute'), 26, 'empty'),
    ('invalid_sql', 'fixture', 'SELEC id FROM Probe', ('execute',), 1, 'empty'),
    ('missing_table', 'fixture', 'SELECT * FROM MissingTable', ('execute',), 1, 'empty'),
    ('missing_column', 'fixture', 'SELECT missing_column FROM Probe', ('execute',), 1, 'empty'),
    ('readonly_write', 'fixture', 'UPDATE Probe SET i32 = 123 WHERE id = 0', ('step',), 8, 'empty'),
    ('step_error', 'fixture', 'SELECT abs(-9223372036854775808)', ('step',), 1, 'empty'),
    ('backend_identity', 'fixture', 'SELECT sqlite_version(), sqlite_source_id()', ('complete',), 101, 1),
    ('backend_options', 'fixture', 'PRAGMA compile_options', ('complete',), 101, 7),
    ('real_overflow_up', 'fixture', 'SELECT 1e21 AS value', ('complete',), 101, 1),
    ('real_overflow_down', 'fixture', 'SELECT -1e21 AS value', ('complete',), 101, 1),
    ('add_overflow_up', 'fixture', 'SELECT 9223372036854775807 + 1 AS value', ('complete',), 101, 1),
    ('add_overflow_down', 'fixture', 'SELECT -9223372036854775808 - 1 AS value', ('complete',), 101, 1),
    ('sum_overflow_up', 'fixture', 'SELECT sum(value) FROM (SELECT 1e21 AS value UNION ALL SELECT 1e21)',
     ('complete',), 101, 1),
    ('sum_overflow_down', 'fixture', 'SELECT sum(value) FROM (SELECT -1e21 AS value UNION ALL SELECT -1e21)',
     ('complete',), 101, 1),
    ('text_overflow_up', 'fixture', "SELECT '9223372036854775808' AS value", ('complete',), 101, 1),
    ('text_overflow_down', 'fixture', "SELECT '-9223372036854775809' AS value", ('complete',), 101, 1),
    ('printf', 'fixture', "SELECT printf('%d', 1)", ('execute',), 1, 'empty'),
    ('empty_sql', 'fixture', '', ('execute',), 0, 'empty'),
    ('comment_sql', 'fixture', '-- No SQL statement\n/* Still no statement */', ('execute',), 0, 'empty'),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def pe_file(path):
    data = path.read_bytes()
    require(len(data) >= 64 and data[:2] == b'MZ', f'not a PE binary: {path}')
    offset = struct.unpack_from('<I', data, 60)[0]
    require(offset + 6 <= len(data) and data[offset:offset + 4] == b'PE\0\0', f'invalid PE header: {path}')
    machine = struct.unpack_from('<H', data, offset + 4)[0]
    require(machine in (0x14c, 0x8664), f'unsupported PE machine: {machine}')
    return {'path': str(path), 'sha256': sha256(path), 'machine': 'I386' if machine == 0x14c else 'AMD64'}


def load_output(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, f'duplicate JSON key: {key}')
            result[key] = value
        return result

    def constant(value):
        raise ValueError(f'non-JSON number: {value}')
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs, parse_constant=constant)


def semantic(record):
    """Only the two architecture-specific diagnostics are excluded."""
    return {key: value for key, value in record.items() if key not in DIAGNOSTICS}


def compare(a, b):
    # Prefix prevents the reused gameplay comparator's three noise paths from matching.
    return first_diff(semantic(a), semantic(b), '$')


def validate(record, case, bits):
    name, _, _, stages, code, rows = case
    require(type(record) is dict and set(record) == TOP_KEYS, f'{name}: invalid top-level schema')
    require(type(record['version']) is int and record['version'] == 1, f'{name}: unsupported version')
    require(type(record['pointer_bits']) is int and record['pointer_bits'] == bits, f'{name}: pointer width')
    for key in ('module', 'sqlite_version', 'error_message'):
        require(type(record[key]) is str, f'{name}: invalid {key}')
    require(bool(record['module']), f'{name}: backend module missing')
    require(record['closed'] is True, f'{name}: connection was not closed')
    require(record['file_reopened_exclusively'] is (None if name == 'missing_db' else True),
            f'{name}: database file still held after Close')
    require(record['stage'] in stages, f'{name}: unexpected stage {record["stage"]}')
    require(type(record['error_code']) is int and record['error_code'] == code, f'{name}: unexpected error code')
    success = code == 101
    require(record['status'] == ('pass' if success else 'error'), f'{name}: success/error mismatch')
    if success:
        require(bool(record['sqlite_version']), f'{name}: backend version missing')
    passes = record['passes']
    count = 2 if success else 1 if record['stage'] == 'step' else 0
    require(type(passes) is list and len(passes) == count, f'{name}: expected {count} result passes')
    for result in passes:
        require(type(result) is dict and set(result) == PASS_KEYS, f'{name}: invalid pass schema')
        for key, expected in [('terminal_code', code), ('statements_before_release', 1), ('statements_after_release', 0)]:
            require(type(result[key]) is int and result[key] == expected, f'{name}: invalid {key}')
        require(type(result['columns']) is list and type(result['rows']) is list, f'{name}: invalid columns/rows')
        for col in result['columns']:
            require(type(col) is dict and set(col) == {'name'} and type(col['name']) is str, f'{name}: invalid column')
        expected_rows = rows if type(rows) is int else 5 if name == 'typed' else 8 if rows == 'rows' else 0
        require(len(result['rows']) == expected_rows, f'{name}: expected {expected_rows} rows')
        for row in result['rows']:
            require(type(row) is list and len(row) == len(result['columns']), f'{name}: row width mismatch')
            for cell in row:
                require(type(cell) is dict and set(cell) == CELL_KEYS, f'{name}: invalid cell schema')
                require(type(cell['type']) is int and cell['type'] in TYPE_NAMES, f'{name}: invalid cell type')
                require(cell['type_name'] == TYPE_NAMES[cell['type']], f'{name}: invalid runtime type name')
                for field, width in [('int32', 32), ('int64', 64)]:
                    require(type(cell[field]) is int and -(1 << (width-1)) <= cell[field] < (1 << (width-1)),
                            f'{name}: invalid {field}')
                require(type(cell['float64_bits']) is str and re.fullmatch('[0-9a-f]{16}', cell['float64_bits']),
                        f'{name}: invalid float64 bits')
                require(type(cell['bool']) is bool, f'{name}: invalid bool conversion')
                require(cell['text'] is None or type(cell['text']) is str, f'{name}: invalid text conversion')
    if success:
        require(first_diff(passes[0], passes[1], '$.passes') is None, f'{name}: Release/reuse changed the result')
    if name in IDENTITY_CASES:
        columns = ['sqlite_version()', 'sqlite_source_id()'] if name == 'backend_identity' else ['compile_option']
        require([col['name'] for col in passes[0]['columns']] == columns, f'{name}: unexpected identity columns')
        expected = [[SQLITE_VERSION, SQLITE_SOURCE_ID]] if name == 'backend_identity' else [[item] for item in SQLITE_OPTIONS]
        for row, cells in enumerate(expected):
            for col, value in enumerate(cells):
                require(passes[0]['rows'][row][col]['text'] == value,
                        f'{name}: unknown backend at $.passes[0].rows[{row}][{col}].text')
        require(record['sqlite_version'] == SQLITE_VERSION, f'{name}: unknown backend at $.sqlite_version')


def fixture(path):
    # Python SQLite only constructs this input. All observed values come from native processes.
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE Probe(id INTEGER PRIMARY KEY, i32 INTEGER, i64 INTEGER, number REAL, '
                   'text TEXT, lower_flag boolean, upper_flag BOOLEAN, nil TEXT)')
        db.executemany('INSERT INTO Probe VALUES(?,?,?,?,?,?,?,?)', [
            (0, 2147483647, 9223372036854775807, 1.5, '\u041f\u0440\u0438\u0432\u0435\u0442, \u4e16\u754c \U0001f642', 1, 1, None),
            (1, -2147483648, -9223372036854775808, -2.5, '', 0, 0, ''),
            (2, 0, 0, 0.0, 'True', 2, 2, None),
            (3, 1, 9007199254740993, 1.0 / 3, 'false', None, None, None),
            (4, -1, -9007199254740993, 1.25e-12, '123', -1, -1, None),
        ])


def typed_sentinels(record):
    """Fixed input sentinels, independent of agreement between the two consumers."""
    first = record['passes'][0]
    require([col['name'] for col in first['columns']] ==
            ['id', 'i32', 'i64', 'number', 'text', 'lower_flag', 'upper_flag', 'nil'], 'typed: wrong column names/order')
    rows = first['rows']
    for index, expected in enumerate([9223372036854775807, -9223372036854775808, 0, 9007199254740993, -9007199254740993]):
        require(rows[index][2]['int64'] == expected, f'typed: int64 sentinel row {index}')
    require(rows[0][1]['int32'] == 2147483647 and rows[1][1]['int32'] == -2147483648, 'typed: int32 boundary lost')
    require(rows[0][3]['float64_bits'] == '3ff8000000000000' and rows[1][3]['float64_bits'] == 'c004000000000000',
            'typed: floating-point sentinel')
    require(rows[0][4]['text'] == '\u041f\u0440\u0438\u0432\u0435\u0442, \u4e16\u754c \U0001f642', 'typed: UTF-8 sentinel')
    require(rows[1][4]['text'] == '' and rows[0][7]['text'] is None and rows[1][7]['text'] == '', 'typed: NULL/empty sentinel')
    for index in (0, 1, 2, 4):
        require(rows[index][5]['type'] == 6 and rows[index][6]['type'] == 1, 'typed: boolean declaration case sentinel')
    require(rows[3][5]['type'] == 5 and rows[3][6]['type'] == 5, 'typed: boolean NULL sentinel')


def execute(command, log, timeout=30):
    with log.open('wb') as stream:
        process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            process.wait()
    return {'argv': command, 'pid': process.pid, 'exit': process.returncode,
            'timed_out': timed_out, 'process_reaped': process.poll() is not None}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def run(out, db, game, host, candidate):
    """Run under a caller-owned fresh output directory; never build or initialize VP."""
    out, db, game, host, candidate = (Path(p).resolve() for p in (out, db, game, host, candidate))
    out = out / 'db-read'
    out.mkdir(exist_ok=False)
    result = {'version': 1, 'execution': 'RUNNING', 'repeatability': 'NOT_CHECKED',
              'database_conformance': 'NOT_CHECKED', 'backend_identity': 'NOT_CHECKED', 'negative_controls': 'NOT_CHECKED',
              'coverage': 'NOT_CHECKED', 'problems': [], 'runs': 0, 'first_diff': None}
    manifest = {'version': 1, 'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                'sources': {}, 'binaries': {}, 'backends': {}, 'databases': {}, 'queries': {}, 'runs': [],
                'excluded_diagnostics': sorted(DIAGNOSTICS), 'repetitions': 3}
    observations, decoded = {}, {}

    def difference(kind, name, expected, actual, left, right):
        diff = compare(expected, actual)
        if diff:
            result['problems'].append(f'{kind} {name}: {diff[0]}')
            if result['first_diff'] is None:
                result['first_diff'] = {'kind': kind, 'case': name, 'reference_run': left, 'actual_run': right,
                                        'path': diff[0], 'reference': diff[1], 'actual': diff[2]}
        return diff is not None

    try:
        require(db.is_file(), f'source database missing: {db}')
        # A byte copy is meaningful only without outstanding SQLite sidecar state.
        require(not any(Path(str(db) + suffix).exists() for suffix in ('-wal', '-journal')), 'source has SQLite sidecar state')
        for name, binary, machine in [('x86', host, 'I386'), ('x64', candidate, 'AMD64')]:
            manifest['binaries'][name] = pe_file(binary)
            require(manifest['binaries'][name]['machine'] == machine, f'{name}: binary machine mismatch')
        for path in (ROOT / 'host' / name for name in
                     ('db_probe.py', 'test_db_probe.py', 'db_read.cpp', 'db_x64.cpp', 'x64_probe.py', 'build.py')):
            if path.is_file():
                manifest['sources'][str(path)] = sha256(path)
        small = out / 'fixture.db'
        fixture(small)
        corrupt = out / 'corrupt.db'
        corrupt.write_bytes(b'not a SQLite database\n' * 32)
        sources = {'modded': db, 'fixture': small, 'corrupt': corrupt, 'missing': out / 'missing.db'}
        manifest['fixture_constructor_sqlite_version'] = sqlite3.sqlite_version
        manifest['databases'] = {name: {'path': str(path), 'sha256_before': sha256(path)} for name, path in sources.items()}
        for case in CASES:
            name, source, sql, _, code, _ = case
            sql_path = out / (name + '.sql')
            sql_path.write_text(sql if name in ('empty_sql', 'comment_sql') else sql + ';\n', encoding='utf-8')
            manifest['queries'][name] = {'path': str(sql_path), 'sha256': sha256(sql_path), 'sql': sql}
            for backend, binary, bits in [('x86', host, 32), ('x64', candidate, 64)]:
                for repeat in range(3):
                    key = f'{name}-{backend}-{repeat + 1}'
                    folder = out / key
                    folder.mkdir()
                    private = folder / 'input.db'
                    if source != 'missing':
                        shutil.copyfile(sources[source], private)
                    before = sha256(private)
                    output, log = folder / 'output.json', folder / 'process.log'
                    command = [str(binary), '--db-read', str(sql_path), '--db', str(private), '--out', str(output), '--game', str(game)]
                    run_info = {'name': key, 'database': str(private), 'sha256_before': before}
                    manifest['runs'].append(run_info)
                    try:
                        run_info.update(execute(command, log))
                        require(not run_info['timed_out'] and run_info['process_reaped'], f'{key}: process did not finish')
                        record = load_output(output)
                        if type(record) is dict:
                            decoded[key] = record
                        require(run_info['exit'] == (0 if code == 101 else 2), f'{key}: unexpected process exit {run_info["exit"]}')
                        validate(record, case, bits)
                        if name == 'typed':
                            typed_sentinels(record)
                        module = pe_file(Path(record['module']))
                        require(module['machine'] == ('I386' if bits == 32 else 'AMD64'), f'{key}: backend machine mismatch')
                        expected_module = game / 'CvGameDatabaseWin32Final Release.dll' if bits == 32 else candidate
                        require(Path(record['module']).resolve() == expected_module,
                                f'{key}: unexpected backend module')
                        previous = manifest['backends'].get(backend)
                        require(previous is None or all(previous[field] == module[field] for field in module),
                                f'{key}: backend module changed')
                        version = record['sqlite_version'] or (previous or {}).get('sqlite_version', '')
                        require(previous is None or not previous['sqlite_version'] or previous['sqlite_version'] == version,
                                f'{key}: backend version changed')
                        manifest['backends'][backend] = dict(module, sqlite_version=version)
                        observations[key] = record
                    except (OSError, ValueError, subprocess.SubprocessError) as error:
                        result['problems'].append(f'{key}: {error}')
                    finally:
                        run_info.update(sha256_after=sha256(private), output_sha256=sha256(output), log_sha256=sha256(log))
                        if run_info['sha256_after'] != before:
                            result['problems'].append(f'{key}: database changed')
                            observations.pop(key, None)
                        if any(Path(str(private) + suffix).exists() for suffix in ('-wal', '-journal', '-shm')):
                            result['problems'].append(f'{key}: SQLite sidecar left behind')
                            observations.pop(key, None)
                    result['runs'] += 1
        result['execution'] = 'FAIL' if result['problems'] else 'PASS'
        repeat_diffs = conformance_diffs = identity_diffs = False
        complete = len(observations) == len(CASES) * 6
        for name, *_ in CASES:
            for backend in ('x86', 'x64'):
                left = f'{name}-{backend}-1'
                for repeat in (2, 3):
                    right = f'{name}-{backend}-{repeat}'
                    if left in decoded and right in decoded:
                        changed = difference('repeatability', name, decoded[left], decoded[right], left, right)
                        repeat_diffs |= changed
                        identity_diffs |= changed and name in IDENTITY_CASES
            left, right = f'{name}-x86-1', f'{name}-x64-1'
            if left in decoded and right in decoded:
                changed = difference('backend_identity' if name in IDENTITY_CASES else 'conformance',
                                     name, decoded[left], decoded[right], left, right)
                conformance_diffs |= changed
                identity_diffs |= changed and name in IDENTITY_CASES
        result['repeatability'] = 'PASS' if complete and not repeat_diffs else 'FAIL'
        result['database_conformance'] = 'PASS' if complete and not conformance_diffs else 'FAIL'
        result['backend_identity'] = 'PASS' if not identity_diffs and all(f'{name}-{backend}-{repeat}' in observations
            for name in IDENTITY_CASES for backend in ('x86', 'x64') for repeat in (1, 2, 3)) else 'FAIL'
        result['negative_controls'] = 'PASS' if all(f'{case[0]}-{backend}-{repeat}' in observations
            for case in CASES if case[4] != 101 for backend in ('x86', 'x64') for repeat in (1, 2, 3)) else 'FAIL'
        typed = observations.get('typed-x86-1', {}).get('passes', [])
        cells = [cell for row in typed[0]['rows'] for cell in row] if typed else []
        coverage = {'runtime_types': sorted({cell['type'] for cell in cells}),
                    'int64_min': any(cell['int64'] == -(1 << 63) for cell in cells),
                    'int64_max': any(cell['int64'] == (1 << 63)-1 for cell in cells),
                    'beyond_json_double': any(cell['int64'] == 9007199254740993 for cell in cells),
                    'null': any(cell['text'] is None for cell in cells), 'empty_text': any(cell['text'] == '' for cell in cells),
                    'utf8': any(cell['text'] and '\U0001f642' in cell['text'] for cell in cells),
                    'not_covered': ['BLOB', 'binding', 'write APIs', 'full ABI/layout compatibility', 'engine initialization']}
        result['coverage_details'] = coverage
        result['coverage'] = 'PASS' if coverage['runtime_types'] == [1, 2, 3, 5, 6] and all(
            value for key, value in coverage.items() if key not in ('runtime_types', 'not_covered')) else 'FAIL'
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        result['problems'].append(str(error))
        result['execution'] = 'FAIL'
    finally:
        for item in manifest['databases'].values():
            item['sha256_after'] = sha256(Path(item['path']))
            if item['sha256_after'] != item['sha256_before']:
                result['problems'].append(f'source database changed: {item["path"]}')
                result['execution'] = 'FAIL'
        result['status'] = 'PASS' if not result['problems'] and all(result[key] == 'PASS' for key in
            ('execution', 'repeatability', 'database_conformance', 'backend_identity', 'negative_controls', 'coverage')) else 'FAIL'
        result['files'] = {name: str(out / filename) for name, filename in
                           [('manifest', 'manifest.json'), ('result', 'result.json'), ('first_diff', 'first-diff.json')]}
        write_json(out / 'manifest.json', manifest)
        write_json(out / 'first-diff.json', result['first_diff'])
        write_json(out / 'result.json', result)
    return result
