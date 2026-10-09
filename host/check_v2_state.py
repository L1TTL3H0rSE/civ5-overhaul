"""V2 real x86 checks; original fixtures and semantic pin values stay read-only.

python -m host.check_v2_state suite|probe --dll host/out/v2/CvGameCore_Expansion2.dll
Uses the V1 machine-wide process gate. Requires the owner's local reference inputs.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import subprocess
import unittest
from unittest import mock

from host import vp_state_regression
from stand.test_stand import pins, run, snapdiff

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT.with_name('civ5')
WORK = ROOT / 'host/work/v2'
OUT = ROOT / 'host/out/v2'
SAVE = ROOT / 'stand/runs/20261007-162151-load-1/AutoSave_Initial_0000 BC-4000.Civ5Save'
REFERENCE = MAIN / 'stand/runs/p15-reference-bundle'


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def projection(path):
    data = snapdiff.load(path)
    value = {p: snapdiff.get_path(data, p) for p in pins.PATHS}
    assert all(v is not snapdiff.MISSING and v is not None for v in value.values())
    return value


def experiments(dll, sources=None):
    directory = WORK / 'scenarios'
    directory.mkdir(exist_ok=True)
    paths = []
    for source in sources if sources is not None else sorted((ROOT / 'stand/scenarios').glob('*.json')):
        if source.name.endswith('.pins.json'):
            continue
        exp = run.read_experiment(source)
        original = pins.read(source)
        assert original is not None
        fixture = SAVE if exp['mode'] == 'load' else (source.parent / exp['fixture']['path']).resolve()
        assert run.sha256(fixture) == exp['fixture']['sha256']
        exp['fixture']['path'] = str(fixture)
        exp['environment']['dll_sha256'] = run.sha256(dll)
        candidate = copy.deepcopy(original)
        candidate['provenance']['dll_sha256'] = exp['environment']['dll_sha256']
        assert candidate['checkpoints'] == original['checkpoints'] and candidate['journals'] == original['journals']
        path = directory / source.name
        write(path, exp)
        write(Path(pins.path_for(path)), candidate)
        paths.append(path)
    return paths


def arguments(path, dll, host=None):
    args = ['--experiment', str(path), '--dll', str(dll), '--host', str(host or OUT / 'civ5host.exe'),
            '--db-source', str(MAIN / 'host/work/modded.db'),
            '--text-source', str(MAIN / 'host/work/localization.db'),
            '--runs-dir', str(ROOT / 'stand/runs/v2'), '--timeout', '300']
    exp = run.read_experiment(path)
    if exp['mode'] == 'load':
        args += ['--reference-dir', str(REFERENCE)]
    else:
        args += ['--observe-players', '0,1']
    return args


def suite(dll):
    paths = experiments(dll)
    report = dict(status='RUNNING', dll=run.file_info(dll), scenarios=[],
                  trace='NOT RUN: candidate has no P15 instrumentation; unchanged historical suite checks trace separately')
    destination = WORK / 'candidate-suite.json'
    write(destination, report)
    for path in paths:
        row = dict(scenario=path.stem, transports=[])
        report['scenarios'].append(row)
        for transport in ('batch', 'Rust'):
            command = arguments(path, dll)
            if transport == 'Rust':
                command += ['--session-client', str(OUT / 'civ5-runtime.exe')]
            code, records = run.main(command)
            result = dict(transport=transport, command=command, exit_code=code, records=records)
            row['transports'].append(result)
            write(destination, report)
            assert code == 0 and len(records) == 3, result
            assert len({r['pid'] for r in records}) == 3
            for r in records:
                assert all(r[k]['status'] == 'PASS' for k in ('execution', 'pins', 'repeatability'))
                if path.stem == 'austria_skip_turn':
                    assert r['conformance']['status'] == 'PASS'
            snapshots = [sorted(Path(r['run_dir']).glob('snap_*.json')) for r in records]
            players = [{p.name: snapdiff.load(p)['volatile']['state_hash_players'] for p in group} for group in snapshots]
            result['raw_players_repeatability'] = 'PASS' if all(p == players[0] for p in players[1:]) else 'FAIL'
            assert result['raw_players_repeatability'] == 'PASS'
            write(destination, report)
        batch, sessions = [x['records'] for x in row['transports']]
        names = run.snapshot_names(run.read_experiment(path)['actions'])
        row['batch_session_differences'] = run.compare_snapshots([batch[0]['run_dir'], sessions[0]['run_dir']], names, expected_only=True)[1]
        assert not row['batch_session_differences']
        assert Path(batch[0]['run_dir'], 'commands.jsonl').read_bytes() == Path(sessions[0]['run_dir'], 'commands.jsonl').read_bytes()
        assert len({r['pid'] for r in batch + sessions}) == 6
        write(destination, report)
    # Reuse the complete existing full/final method with candidate metadata and no stock-map exception.
    os.environ.update(CIV5_REAL='1', CIV5_SESSION_REAL='1', CIV5_SESSION_HOST=str(OUT/'civ5host.exe'),
        CIV5_SESSION_DLL=str(dll), CIV5_SESSION_CLIENT=str(OUT/'civ5-runtime.exe'), CIV5_DLLS=str(dll),
        CIV5_SESSION_DB_SOURCE=str(MAIN/'host/work/modded.db'), CIV5_SESSION_TEXT_SOURCE=str(MAIN/'host/work/localization.db'))
    from stand import test_real
    with mock.patch.object(test_real, 'SCENARIOS', paths), mock.patch.object(test_real, 'STOCK_MAP_DEFECT', set()):
        result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([
            test_real.RealScenarios('test_final_only_diagnostics_match_full')]))
    report['full_final'] = dict(tests=result.testsRun, failures=[str(x) for x in result.failures],
                               errors=[str(x) for x in result.errors], skipped=result.skipped,
                               status='PASS' if result.wasSuccessful() and not result.skipped else 'FAIL')
    report['status'] = report['full_final']['status']
    write(destination, report)
    assert report['status'] == 'PASS'


def probe(dll):
    probe_host = ROOT / 'host/out/v2-probe/civ5host.exe'
    report = dict(status='RUNNING', dll=run.file_info(dll), host=run.file_info(probe_host), traits=[], austria=[])
    destination = WORK/'probe.json'
    database = MAIN/'host/work/modded.db'
    with sqlite3.connect(database.resolve().as_uri()+'?mode=ro', uri=True) as db:
        query = "SELECT cl.CivilizationType, cl.LeaderheadType, lt.TraitType FROM Civilization_Leaders cl JOIN Leader_Traits lt ON lt.LeaderType=cl.LeaderheadType WHERE cl.CivilizationType='CIVILIZATION_SPAIN'"
        report['selection'] = dict(query=query, rows=db.execute(query).fetchall(), db=run.file_info(database), yields={})
        for table in ('Trait_YieldFromTileCultureBomb', 'Trait_YieldFromTileEarn', 'Trait_YieldFromTilePurchase'):
            report['selection']['yields'][table] = db.execute('SELECT * FROM '+table+" WHERE TraitType='TRAIT_SEVEN_CITIES'").fetchall()
        assert all(report['selection']['yields'].values())
    write(destination, report)

    def execute(name, mode, spain, saved=None):
        directory = WORK / name
        directory.mkdir(exist_ok=False)
        for source, target in ((database, 'gameplay.db'), (MAIN/'host/work/localization.db', 'localization.db')):
            run.sqlite_copy(str(source), str(directory/target))
        shutil.copy2(ROOT/'host/fixtures/tiny_map.lua', directory/'map.lua')
        command = [str(probe_host), '--mode', 'new', '--out', str(directory), '--dll', str(dll),
            '--db', str(directory/'gameplay.db'), '--text', str(directory/'localization.db'),
            '--map', str(directory/'map.lua'), '--command', 'none', '--turns', '0']
        env = dict(os.environ, CIV5_V2_PROBE=mode)
        env.pop('CIV5_V2_SPAIN', None)
        if spain:
            env['CIV5_V2_SPAIN'] = '1'
        if saved:
            env['CIV5_V2_PLAYER_SAVE'] = str(saved)
        with (directory/'host.log').open('wb') as log:
            process = subprocess.Popen(command, stdout=log, stderr=log, cwd=directory, env=env)
            code = process.wait(timeout=180)
        result = json.loads((directory/'result.json').read_text())
        row = dict(name=name, pid=process.pid, command=command, exit_code=code, result=result, run_dir=str(directory))
        report['traits'].append(row)
        write(destination, report)
        assert code == 0 and result['status'] == 'pass' and result['stages']['teardown'] == 'pass', row
        row['probe'] = json.loads((directory/'v2-probe.json').read_text())
        assert row['probe']['status'] == 'PASS'
        return directory, row

    for spain in (True, False):
        expected = [int(spain)] * 3
        for n in range(1, 4):
            prefix = ('spain' if spain else 'rome') + '-' + str(n)
            producer, before = execute(prefix+'-save', 'save', spain)
            assert before['probe']['flags'] == expected
            offsets = before['probe']['flag_offsets']
            assert offsets == list(range(offsets[0], offsets[0]+3))
            saved = producer/'v2-poisoned.bin'
            if not spain:
                data = bytearray(saved.read_bytes())
                for offset, value in zip(offsets, (116, 255, 2)):
                    data[offset] = value
                saved = producer/'v2-noncanonical.bin'
                saved.write_bytes(data)
            before['poisoned_save'] = run.file_info(saved)
            before['poisoned_flags'] = list(saved.read_bytes()[offsets[0]:offsets[0]+3])
            consumer, after = execute(prefix+'-load', 'load', spain, saved)
            assert after['probe']['flags'] == expected
            assert (consumer/'v2-arrays.bin').read_bytes() == (producer/'v2-arrays.bin').read_bytes()
            assert list((consumer/'v2-player.bin').read_bytes()[offsets[0]:offsets[0]+3]) == expected
            after['array_sha256'] = run.sha256(consumer/'v2-arrays.bin')
            after['saved_arrays_unchanged'] = 'PASS'
            after['rebuilt_flags'] = 'PASS'
            write(destination, report)
    path = next(p for p in experiments(dll) if p.stem == 'austria_skip_turn')
    with mock.patch.dict(os.environ, CIV5_V2_PROBE='teams'):
        code, records = run.main(arguments(path, dll, probe_host))
    report['austria'] = records
    write(destination, report)
    assert code == 0 and len(records) == 3
    for record in records:
        directory = Path(record['run_dir'])
        result = json.loads((directory/'v2-probe.json').read_text())
        assert result['status'] == 'PASS' and len(result['teams']) == 64
        team = (directory/'v2-team0.bin').read_bytes()
        offset = result['teams'][0]['has_met_offset']
        assert team[offset+64:offset+80] == bytes(16)
        record['team_tail'] = dict(status='PASS', **run.file_info(directory/'v2-team0.bin'), offset=offset,
                                   active=list(team[offset:offset+64]), tail=list(team[offset+64:offset+80]), teams=result['teams'])
    assert len({r['pid'] for r in records}) == 3
    report['status'] = 'PASS'
    write(destination, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('suite', 'probe'))
    parser.add_argument('--dll', type=Path, required=True)
    args = parser.parse_args()
    dll = args.dll.resolve()
    data = dll.read_bytes()
    pe, = struct.unpack_from('<I', data, 0x3c)
    assert data[pe:pe+4] == b'PE\0\0' and struct.unpack_from('<H', data, pe+4)[0] == 0x14c
    WORK.mkdir(exist_ok=True)
    vp_state_regression.WORK = WORK
    vp_state_regression.install_guard()
    try:
        (suite if args.phase == 'suite' else probe)(dll)
    except Exception as error:
        destination = WORK / ('candidate-suite.json' if args.phase == 'suite' else 'probe.json')
        if destination.exists():
            report = json.loads(destination.read_text())
            report.update(status='FAIL', error=str(error))
            write(destination, report)
        raise


if __name__ == '__main__':
    main()
