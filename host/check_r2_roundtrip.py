"""Three-process save/load/control regression on the real AMD64 engine; never launches x86 or the game."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time

import check_r2_cli
from check_r2_save import inspect_save, sha

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'stand'))
import pins
import run
import snapdiff


def projection(directory, checkpoint):
    data = snapdiff.load(str(directory / f'snap_{checkpoint}.json'))
    value = {path: snapdiff.get_path(data, path) for path in pins.PATHS}
    assert all(v is not snapdiff.MISSING and v is not None for v in value.values())
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--repeat', type=int, choices=(1, 3), default=3)
    args = parser.parse_args()
    binary, out = args.build_dir.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    host, dll = binary / 'civ5host64.exe', binary / 'CvGameCore_Expansion2.dll'
    for path in (host, dll):
        data = path.read_bytes(); offset, = struct.unpack_from('<I', data, 0x3c)
        assert data[offset:offset + 4] == b'PE\0\0' and struct.unpack_from('<H', data, offset + 4)[0] == 0x8664
    fixture = ROOT / 'host/fixtures/tiny_map.lua'
    source_db, source_text = ROOT / 'host/work/modded.db', ROOT / 'host/work/localization.db'
    pin_path = ROOT / 'stand/scenarios/tiny_map_move_turn.json'
    protected = {str(p): sha(p.read_bytes()) for p in [fixture, source_db, source_text, pin_path, Path(pins.path_for(str(pin_path))), host, dll]}
    report = dict(status='RUNNING', started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  host=run.file_info(host), dll=run.file_info(dll), protected_inputs=protected, semantic_paths=list(pins.PATHS),
                  checkpoint_turn=1, continuation_turn=2, repetitions=[], runs=[])

    def persist():
        (out / 'roundtrip.json').write_text(json.dumps(report, indent=2) + '\n')

    def execute(name, mode, turns, save=None, save_out=False):
        directory = out / name; directory.mkdir()
        run.sqlite_copy(str(source_db), str(directory / 'modded.db'))
        run.sqlite_copy(str(source_text), str(directory / 'localization.db'))
        command = [str(host), '--dll', str(dll), '--mode', mode, '--out', str(directory),
                   '--db', str(directory / 'modded.db'), '--text', str(directory / 'localization.db'),
                   '--command', 'move' if mode == 'new' else 'none', '--turns', str(turns)]
        if mode == 'new':
            shutil.copyfile(fixture, directory / 'map.lua')
            command += ['--map', str(directory / 'map.lua')]
        else:
            command += ['--save', str(save)]
        if save_out:
            command += ['--save-out', str(directory / 'checkpoint.c5rt')]
        start = time.monotonic()
        env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='1')
        with (directory / 'host.log').open('wb') as log:
            process = subprocess.Popen(command, stdout=log, stderr=log, env=env)
            record = dict(name=name, command=command, pid=process.pid, run_dir=str(directory))
            report['runs'].append(record); persist()
            try:
                code = process.wait(timeout=180)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait(); record['timed_out'] = True; persist(); raise
        result = snapdiff.load(str(directory / 'result.json'))
        record.update(exit_code=code, wall_s=round(time.monotonic() - start, 2), result=result)
        persist()
        assert code == 0 and result['status'] == 'pass' and result['stages']['teardown'] == 'pass', record
        assert not result['unsupported_calls'] and not result['asserts'], record
        print(name, 'PASS', record['wall_s'], 's', flush=True)
        return directory

    try:
        for repetition in range(1, args.repeat + 1):
            row = dict(repetition=repetition, status='RUNNING'); report['repetitions'].append(row); persist()
            producer = execute(f'{repetition}-save', 'new', 1, save_out=True)
            problems, _ = check_r2_cli.check(producer, pins.read(str(pin_path)))
            row['producer_pin_problems'] = problems; assert not problems, problems
            checkpoint = producer / 'checkpoint.c5rt'
            saved = inspect_save(checkpoint.read_bytes())
            assert saved['numbers'][:2] == [1, 0]
            assert saved['fields']['fixture_sha256'] == protected[str(fixture)]
            assert saved['fields']['commands_sha256'] == sha((producer / 'commands.jsonl').read_bytes())
            resumed = execute(f'{repetition}-load', 'load', 1, checkpoint, save_out=True)
            control = execute(f'{repetition}-control', 'new', 2)
            initial_diff = snapdiff.first_diff(projection(resumed, 'initial'), projection(producer, 'final'))
            final_diff = snapdiff.first_diff(projection(resumed, 'final'), projection(control, 'final'))
            row.update(initial_difference=initial_diff, final_difference=final_diff, save=run.file_info(checkpoint))
            restored = inspect_save((resumed / 'checkpoint.c5rt').read_bytes())
            assert restored['numbers'][:2] == [2, 0]
            assert restored['fields']['parent_save_sha256'] == sha(checkpoint.read_bytes())
            assert restored['fields']['fixture_sha256'] == saved['fields']['fixture_sha256']
            row['continued_save'] = run.file_info(resumed / 'checkpoint.c5rt')
            persist()
            assert not initial_diff and not final_diff, row
            row['status'] = 'PASS'; persist()
        pids = [r['pid'] for r in report['runs']]
        assert len(set(pids)) == 3 * args.repeat
        for suffix, checkpoint in [('save', 'final'), ('load', 'initial'), ('load', 'final'), ('control', 'final')]:
            values = [projection(out / f'{i}-{suffix}', checkpoint) for i in range(1, args.repeat + 1)]
            assert all(v == values[0] for v in values[1:]), (suffix, checkpoint)
        report['semantic_repeatability'] = 'PASS' if args.repeat == 3 else 'NOT_ESTABLISHED'
        report['status'] = 'PASS'
    except Exception as error:
        report['status'] = 'FAIL'; report['error'] = str(error); raise
    finally:
        report['protected_changed'] = [p for p, expected in protected.items() if sha(Path(p).read_bytes()) != expected]
        if report['protected_changed']:
            report['status'] = 'FAIL'
        report['finished_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        persist()
    assert not report['protected_changed']
    print(f'PASS: {args.repeat} save/load/control triplets; {out / "roundtrip.json"}')


if __name__ == '__main__':
    main()
