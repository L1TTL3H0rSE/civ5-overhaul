"""Independent P3.2 negative controls: python -m unittest host.test_db_probe -v."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from host import db_probe as probe


def case(name):
    return next(item for item in probe.CASES if item[0] == name)


def output(name='typed'):
    current = case(name)
    code, stage = current[4], current[3][0]
    cell = {'type': 1, 'type_name': 'integer', 'int32': -1, 'int64': 9223372036854775807,
            'float64_bits': '43e0000000000000', 'bool': True, 'text': '9223372036854775807'}
    count = current[5] if type(current[5]) is int else 5 if name == 'typed' else 8 if current[5] == 'rows' else 0
    result = {'columns': [{'name': 'number'}], 'rows': [[copy.deepcopy(cell)] for _ in range(count)],
              'terminal_code': code, 'statements_before_release': 1, 'statements_after_release': 0}
    if name in probe.IDENTITY_CASES:
        columns = ['sqlite_version()', 'sqlite_source_id()'] if name == 'backend_identity' else ['compile_option']
        values = [[probe.SQLITE_VERSION, probe.SQLITE_SOURCE_ID]] if name == 'backend_identity' else [[item] for item in probe.SQLITE_OPTIONS]
        result['columns'] = [{'name': column} for column in columns]
        result['rows'] = [[dict(cell, type=3, type_name='text', text=value) for value in row] for row in values]
    if name == 'typed':
        result['columns'] = [{'name': column} for column in ['id', 'i32', 'i64', 'number', 'text', 'lower_flag', 'upper_flag', 'nil']]
        result['rows'] = [[copy.deepcopy(cell) for _ in range(8)] for _ in range(5)]
        rows = result['rows']
        for index, expected in enumerate([9223372036854775807, -9223372036854775808, 0, 9007199254740993, -9007199254740993]):
            rows[index][2]['int64'] = expected
            for col, kind in [(3, 2), (4, 3), (5, 5 if index == 3 else 6), (6, 5 if index == 3 else 1), (7, 5)]:
                rows[index][col].update(type=kind, type_name=probe.TYPE_NAMES[kind])
        rows[0][1]['int32'], rows[1][1]['int32'] = 2147483647, -2147483648
        rows[0][3]['float64_bits'], rows[1][3]['float64_bits'] = '3ff8000000000000', 'c004000000000000'
        rows[0][4]['text'], rows[1][4]['text'] = '\u041f\u0440\u0438\u0432\u0435\u0442, \u4e16\u754c \U0001f642', ''
        rows[0][7]['text'], rows[1][7]['text'] = None, ''
    return {'version': 1, 'pointer_bits': 32, 'module': 'CvGameDatabaseWin32Final Release.dll',
            'sqlite_version': '3.7.17', 'status': 'pass' if code == 101 else 'error', 'stage': stage,
            'error_code': code, 'error_message': 'unknown error', 'closed': True,
            'file_reopened_exclusively': None if name == 'missing_db' else True,
            'passes': [copy.deepcopy(result) for _ in range(2 if code == 101 else 1 if stage == 'step' else 0)]}


class DatabaseProbe(unittest.TestCase):
    def test_read_cli_returns_success_only_for_explicit_overall_pass(self):
        from host import build
        with patch.dict(sys.modules, {'build': build, 'db_probe': probe}):
            from host import x64_probe
            for payload, expected in [({'status': 'PASS'}, 0), ({'status': 'FAIL'}, 1), ({}, 1)]:
                with self.subTest(result=payload), tempfile.TemporaryDirectory() as directory:
                    folder = Path(directory)
                    out, source, game, candidate = (folder / name for name in ('out', 'source.db', 'game', 'candidate.exe'))
                    argv = ['x64_probe.py', '--read-db', str(source), '--out', str(out), '--game', str(game)]
                    with patch.object(sys, 'argv', argv), patch.object(x64_probe.build, 'build') as build_host, \
                         patch.object(x64_probe, 'build_reader', return_value=candidate) as build_reader, \
                         patch.object(probe, 'run', return_value=payload) as run, patch('builtins.print'):
                        self.assertEqual(x64_probe.main(), expected)
                    build_host.assert_called_once_with()
                    build_reader.assert_called_once_with(out.resolve())
                    run.assert_called_once_with(out.resolve(), source.resolve(), game, Path(x64_probe.build.OUT) / 'civ5host.exe', candidate)
                    self.assertEqual(json.loads((out / 'result.json').read_text(encoding='utf-8')), payload)

    def test_observed_success_and_each_expected_error_shape(self):
        for current in probe.CASES:
            with self.subTest(case=current[0]):
                probe.validate(output(current[0]), current, 32)

    def test_cell_value_type_and_missing_row_report_exact_first_path(self):
        for field, value in [('int64', 9223372036854775806), ('type', 6), ('int64', '9223372036854775807'),
                             ('int32', -1.0), ('bool', 1), ('text', None)]:
            before, after = output(), output()
            after['passes'][0]['rows'][0][0][field] = value
            diff = probe.compare(before, after)
            self.assertEqual(diff[0], f'$.passes[0].rows[0][0].{field}')
            self.assertEqual(diff[1], before['passes'][0]['rows'][0][0][field])
            self.assertEqual(diff[2], value)
        after = output()
        after['passes'][0]['rows'].pop()
        self.assertEqual(probe.compare(output(), after)[0], '$.passes[0].rows[4]')

    def test_null_empty_zero_and_false_remain_distinct(self):
        for a, b in [(None, ''), ('', '0'), (0, False), (1, 1.0), (9007199254740993, 9007199254740992)]:
            self.assertIsNotNone(probe.compare({'cell': a}, {'cell': b}))

    def test_column_name_order_and_metadata_are_compared(self):
        changed = output()
        changed['passes'][0]['columns'][0]['name'] = 'renamed'
        self.assertEqual(probe.compare(output(), changed)[0], '$.passes[0].columns[0].name')
        changed = output()
        changed['passes'][0]['rows'][0][0]['type_name'] = 'boolean'
        self.assertEqual(probe.compare(output(), changed)[0], '$.passes[0].rows[0][0].type_name')
        self.assertIsNotNone(probe.compare({'rows': [[1], [2]]}, {'rows': [[2], [1]]}))

    def test_only_two_diagnostics_are_excluded(self):
        changed = output()
        changed.update(pointer_bits=64, module='db-read-x64.exe')
        self.assertEqual(probe.DIAGNOSTICS, {'pointer_bits', 'module'})
        self.assertIsNone(probe.compare(output(), changed))
        for key in ('status', 'stage', 'closed', 'error_code', 'version', 'sqlite_version', 'error_message'):
            changed = output()
            changed[key] = 'changed'
            self.assertEqual(probe.compare(output(), changed)[0], '$.' + key)
        self.assertIsNotNone(probe.compare({'volatile': {'state_hash_game': 'a'}}, {'volatile': {'state_hash_game': 'b'}}))

    def test_error_cannot_be_replaced_by_successful_empty_result(self):
        empty = output('empty')
        for name in (item[0] for item in probe.CASES if item[4] != 101):
            with self.subTest(case=name):
                with self.assertRaises(ValueError):
                    probe.validate(empty, case(name), 32)
                self.assertIsNotNone(probe.compare(output(name), empty))

    def test_strict_schema_eof_resources_and_reuse(self):
        mutations = [
            lambda r: r.update(extra=True), lambda r: r.pop('closed'), lambda r: r.update(version=True),
            lambda r: r.pop('sqlite_version'), lambda r: r.update(sqlite_version=None),
            lambda r: r.pop('error_message'), lambda r: r.update(error_message=None),
            lambda r: r.update(pointer_bits=64), lambda r: r.update(error_code=0), lambda r: r.update(closed=False),
            lambda r: r.update(file_reopened_exclusively=False),
            lambda r: r['passes'].pop(), lambda r: r['passes'][0].update(terminal_code=0),
            lambda r: r['passes'][0].update(statements_after_release=1),
            lambda r: r['passes'][0]['rows'][0].append({}),
            lambda r: r['passes'][0]['rows'][0][0].update(int64=9223372036854775808),
            lambda r: r['passes'][0]['rows'][0][0].update(int32=False),
            lambda r: r['passes'][0]['rows'][0][0].update(float64_bits='nan'),
            lambda r: r['passes'][0]['rows'][0][0].update(type_name='BOOLEAN'),
            lambda r: r['passes'][0]['rows'][0][0].update(bool=1),
            lambda r: r['passes'][0]['rows'][0][0].pop('text'),
            lambda r: r['passes'][0]['rows'][0][0].update(text='changed in first pass'),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(mutation=index):
                value = output()
                mutate(value)
                with self.assertRaises(ValueError):
                    probe.validate(value, case('typed'), 32)

    def test_decoder_rejects_duplicate_keys_and_non_json_numbers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'output.json'
            for text in ['{"version":1,"version":1}', '{"value":NaN}', '{"value":Infinity}', '{']:
                path.write_text(text, encoding='utf-8')
                with self.assertRaises(ValueError):
                    probe.load_output(path)
            path.write_text(json.dumps(output()), encoding='utf-8')
            self.assertEqual(probe.load_output(path)['passes'][0]['rows'][0][0]['int64'], 9223372036854775807)

    def test_shared_consumer_mistakes_fail_fixed_input_sentinels(self):
        value = output()
        probe.typed_sentinels(value)
        for row, col, field, wrong in [(0, 2, 'int64', 9223372036854775806), (3, 2, 'int64', 9007199254740992),
                                      (0, 4, 'text', '????'), (0, 7, 'text', ''), (1, 4, 'text', None),
                                      (0, 5, 'type', 1), (0, 6, 'type', 6), (3, 5, 'type', 6),
                                      (0, 3, 'float64_bits', '0000000000000000')]:
            changed = copy.deepcopy(value)
            changed['passes'][0]['rows'][row][col][field] = wrong
            self.assertIsNone(probe.compare(changed, changed))
            with self.assertRaises(ValueError):
                probe.typed_sentinels(changed)

    def test_timeout_kills_and_reaps_only_its_own_process(self):
        process = Mock(pid=456, returncode=-1)
        process.wait.side_effect = [subprocess.TimeoutExpired('probe', 0.01), -1]
        process.poll.return_value = -1
        with tempfile.TemporaryDirectory() as directory, patch.object(probe.subprocess, 'Popen', return_value=process):
            result = probe.execute(['probe'], Path(directory) / 'process.log', timeout=0.01)
        process.kill.assert_called_once_with()
        self.assertEqual(process.wait.call_count, 2)
        self.assertTrue(result['timed_out'])
        self.assertTrue(result['process_reaped'])
        self.assertEqual(result['pid'], 456)

    def test_fixed_corpus_and_fixture_cover_required_edges(self):
        self.assertEqual(len(probe.CASES), 26)
        self.assertEqual(len({item[0] for item in probe.CASES}), 26)
        self.assertEqual([item[0] for item in probe.CASES[:13]], ['units', 'buildings', 'technologies',
            'tech_prerequisites', 'typed', 'empty', 'missing_db', 'corrupt_db', 'invalid_sql', 'missing_table',
            'missing_column', 'readonly_write', 'step_error'])
        self.assertTrue(all('ORDER BY' in item[2] for item in probe.CASES[:13] if item[4] == 101))
        for kind in ('real', 'add', 'sum', 'text'):
            for direction in ('up', 'down'):
                self.assertEqual(case(f'{kind}_overflow_{direction}')[4:], (101, 1))
        self.assertEqual(case('printf')[3:5], (('execute',), 1))
        for name in ('empty_sql', 'comment_sql'):
            self.assertEqual(case(name)[3:5], (('execute',), 0))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.db'
            probe.fixture(path)
            self.assertTrue(path.read_bytes().startswith(b'SQLite format 3\0'))
            before = probe.sha256(path)
            with path.open('ab') as stream:
                stream.write(b'changed')
            self.assertNotEqual(before, probe.sha256(path))
            missing = Path(directory) / 'missing.db'
            self.assertIsNone(probe.sha256(missing))
            self.assertFalse(missing.exists())

    def test_run_rejects_mutations_with_exact_diff_and_unchanged_source(self):
        for mutation, expected_path in [('cell', '$.passes[0].rows[0][0].int64'),
                                        ('type', '$.passes[0].rows[0][0].type'),
                                        ('row', '$.passes[0].rows[7]'), ('write', None)]:
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                folder = Path(directory)
                source = folder / 'source.db'
                probe.fixture(source)
                before = probe.sha256(source)

                def fake_pe(path):
                    return {'path': str(path), 'sha256': 'test-only',
                            'machine': 'AMD64' if path.name == 'x64.exe' else 'I386'}

                def fake_execute(command, log):
                    native = Path(command[0]).name == 'x64.exe'
                    value = output('units')
                    value.update(pointer_bits=64 if native else 32,
                                 module=str(folder / ('x64.exe' if native else 'CvGameDatabaseWin32Final Release.dll')))
                    if native:
                        if mutation == 'cell':
                            value['passes'][0]['rows'][0][0]['int64'] -= 1
                        elif mutation == 'type':
                            value['passes'][0]['rows'][0][0]['type'] = 6
                        elif mutation == 'row':
                            value['passes'][0]['rows'].pop()
                        else:
                            Path(command[command.index('--db') + 1]).write_bytes(b'mutated private database')
                    probe.write_json(Path(command[command.index('--out') + 1]), value)
                    log.write_text('fake native process; test only', encoding='utf-8')
                    return {'argv': command, 'pid': 1, 'exit': 0, 'timed_out': False, 'process_reaped': True}

                with patch.object(probe, 'CASES', [case('units')]), patch.object(probe, 'pe_file', side_effect=fake_pe), \
                     patch.object(probe, 'execute', side_effect=fake_execute):
                    result = probe.run(folder, source, folder, folder / 'x86.exe', folder / 'x64.exe')
                self.assertEqual(result['status'], 'FAIL')
                self.assertEqual(probe.sha256(source), before)
                if expected_path:
                    self.assertEqual(result['first_diff']['path'], expected_path)
                    self.assertEqual(json.loads(Path(result['files']['first_diff']).read_text(encoding='utf-8')),
                                     result['first_diff'])
                else:
                    self.assertTrue(any('database changed' in item for item in result['problems']))

    def test_backend_identity_requires_measured_source_and_ordered_options(self):
        mutations = [
            ('backend_identity', lambda r: r.update(sqlite_version='')),
            ('backend_identity', lambda r: r['passes'].clear()),
            ('backend_identity', lambda r: r['passes'][0]['rows'][0].pop()),
            ('backend_identity', lambda r: r['passes'][0]['rows'][0][1].update(text='unknown')),
            ('backend_options', lambda r: r['passes'][0]['rows'][0][0].update(text='')),
            ('backend_options', lambda r: r['passes'][0]['rows'].reverse()),
            ('backend_options', lambda r: r['passes'][0]['rows'].pop()),
        ]
        for name, mutate in mutations:
            with self.subTest(case=name):
                value = output(name)
                mutate(value)
                if value['passes']:
                    value['passes'][1] = copy.deepcopy(value['passes'][0])
                self.assertIsNone(probe.compare(value, value))
                with self.assertRaises(ValueError):
                    probe.validate(value, case(name), 32)

    def test_run_gates_backend_identity_and_preserves_error_wording(self):
        # Synthetic processes test orchestration only; native Firaxis output remains the oracle.
        mutations = [
            ('none', 'PASS', None),
            ('option', 'FAIL', '$.passes[0].rows[0][0].text'),
            ('source', 'FAIL', '$.passes[0].rows[0][1].text'),
            ('shared_unknown_source', 'FAIL', None),
            ('missing_identity', 'FAIL', '$.passes[0]'),
            ('system_module', 'FAIL', None),
            ('other_executable', 'FAIL', None),
            ('version', 'FAIL', '$.sqlite_version'),
            ('wording', 'PASS', '$.error_message'),
            ('accepted_printf', 'PASS', '$.error_code'),
        ]
        for mutation, identity, expected_path in mutations:
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                folder = Path(directory)
                source = folder / 'source.db'
                probe.fixture(source)
                before = probe.sha256(source)

                def fake_pe(path):
                    return {'path': str(path), 'sha256': 'test-only',
                            'machine': 'I386' if path.name in ('x86.exe', 'CvGameDatabaseWin32Final Release.dll') else 'AMD64'}

                def fake_execute(command, log):
                    native = Path(command[0]).name == 'x64.exe'
                    name = Path(command[command.index('--db-read') + 1]).stem
                    value = output('empty' if native and mutation == 'accepted_printf' and name == 'printf' else name)
                    value.update(pointer_bits=64 if native else 32,
                                 module=str(folder / ('x64.exe' if native else 'CvGameDatabaseWin32Final Release.dll')))
                    if native or mutation == 'shared_unknown_source':
                        for result in value['passes']:
                            if mutation == 'option' and name == 'backend_options':
                                result['rows'][0][0]['text'] = 'OMIT_AUTHORIZATION_CHANGED'
                            if mutation in ('source', 'shared_unknown_source') and name == 'backend_identity':
                                result['rows'][0][1]['text'] = 'unknown SQLite source'
                        if mutation == 'missing_identity' and name == 'backend_identity':
                            value['passes'] = []
                        if mutation in ('system_module', 'other_executable'):
                            value['module'] = str(folder / ('winsqlite3.dll' if mutation == 'system_module' else 'other.exe'))
                        if mutation == 'version':
                            value['sqlite_version'] = '3.51.1'
                        if mutation == 'wording' and name == 'invalid_sql':
                            value['error_message'] = 'different error wording'
                    probe.write_json(Path(command[command.index('--out') + 1]), value)
                    log.write_text('synthetic process; test only', encoding='utf-8')
                    return {'argv': command, 'pid': 1, 'exit': 0 if value['error_code'] == 101 else 2,
                            'timed_out': False, 'process_reaped': True}

                with patch.object(probe, 'pe_file', side_effect=fake_pe), patch.object(probe, 'execute', side_effect=fake_execute):
                    result = probe.run(folder, source, folder, folder / 'x86.exe', folder / 'x64.exe')
                self.assertEqual(result['backend_identity'], identity)
                self.assertEqual(result['status'], 'PASS' if mutation == 'none' else 'FAIL')
                self.assertEqual(probe.sha256(source), before)
                self.assertEqual(result['runs'], 156)
                if expected_path:
                    self.assertEqual(result['first_diff']['path'], expected_path)
                else:
                    self.assertIsNone(result['first_diff'])
                if mutation in ('option', 'source', 'missing_identity'):
                    self.assertEqual(result['first_diff']['kind'], 'backend_identity')
                if mutation == 'none':
                    manifest = probe.load_output(Path(result['files']['manifest']))
                    self.assertEqual(manifest['excluded_diagnostics'], ['module', 'pointer_bits'])
                    self.assertEqual(Path(manifest['queries']['empty_sql']['path']).read_bytes(), b'')
                    self.assertEqual(Path(manifest['queries']['comment_sql']['path']).read_text(), case('comment_sql')[2])

    def test_changed_or_missing_amalgamation_refuses_build_before_compiler(self):
        from host import build
        with patch.dict(sys.modules, {'build': build}):
            from host import x64_probe
        names = ('sqlite-amalgamation-3071700.zip', 'sqlite3.c', 'sqlite3.h')
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            sqlite = folder / 'sqlite-3071700'
            sqlite.mkdir()
            for name in names:
                (sqlite / name).write_bytes(name.encode('ascii'))
            hashes = {name: probe.sha256(sqlite / name) for name in names}
            with patch.object(x64_probe, 'SQLITE_SHA256', hashes), patch.object(x64_probe.build, 'TC', folder), \
                 patch.object(x64_probe.subprocess, 'run') as compiler:
                self.assertEqual(x64_probe.verify_sqlite(sqlite), hashes)
                for name in names:
                    path = sqlite / name
                    for data in (b'changed', None):
                        with self.subTest(file=name, missing=data is None):
                            if data is None:
                                path.unlink()
                            else:
                                path.write_bytes(data)
                            with self.assertRaisesRegex(RuntimeError, 'SQLite (SHA256 mismatch|input)|missing pinned SQLite'):
                                x64_probe.build_reader(folder)
                            compiler.assert_not_called()
                            path.write_bytes(name.encode('ascii'))


if __name__ == '__main__':
    unittest.main()
