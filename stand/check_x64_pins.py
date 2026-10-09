"""Six historical fixture pins on an explicit AMD64 build, three fresh processes each.

Original experiments/pins stay read-only. Actual x64 identities are recorded separately from
their historical x86 DLL identity, following the R2 qualification profile. Never kills a host.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess

import run
import pins
import snapdiff
from bench.run_episode import is_x64

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ('tiny_map_move_turn', 'tiny_map_city_five_turns', 'tiny_map_worker_farm',
             'tiny_map_combat_promotion', 'tiny_map_policy_completion', 'tiny_map_policy_completion_plot_init')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build-dir', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    binary = a.build_dir.resolve()
    host, dll = binary/'civ5host64.exe', binary/'CvGameCore_Expansion2.dll'
    if not is_x64(host) or not is_x64(dll):
        p.error('only AMD64 host and DLL are permitted')
    if (ROOT/'stand/runs').resolve().drive.upper() != 'D:' or a.output.exists():
        p.error('requires the D: runs junction and a new output file')
    result = dict(status='RUNNING', profile='historical-pins-on-explicit-x64',
                  host=run.file_info(host), dll=run.file_info(dll), scenarios=[], protected={})
    def persist():
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    for name in SCENARIOS:
        path = ROOT/'stand/scenarios'/(name+'.json')
        exp, reference = run.read_experiment(str(path)), pins.read(str(path))
        assert exp['mode'] == 'new' and reference is not None
        args = run.parse(['--scenario', 'new', '--host', str(host), '--dll', str(dll),
                          '--db-source', str(ROOT/'host/work/modded.db'),
                          '--text-source', str(ROOT/'host/work/localization.db')])
        args.experiment, args.experiment_data = str(path), exp
        args.repeat, args.seed = 3, exp['seed']
        args.map = str((path.parent/exp['fixture']['path']).resolve())
        for source, expected in [(args.map, exp['fixture']['sha256']),
                                  (args.db_source, exp['environment']['db_sha256'])] + (
                                  [(args.text_source, exp['environment']['text_sha256'])] if 'text_sha256' in exp['environment'] else []):
            assert run.sha256(source) == expected, source
        for source in (path, Path(pins.path_for(str(path))), Path(args.map), Path(args.db_source), Path(args.text_source)):
            result['protected'].setdefault(str(source), run.sha256(source))
        row = dict(name=name, historical_dll=exp['environment']['dll_sha256'], runs=[])
        result['scenarios'].append(row); persist()
        projections = []
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')+'-r7-pins'
        for n in range(1, 4):
            directory, command = run.prepare_run(args, n, stamp, run.git_state(), None)
            with Path(directory, 'host.log').open('wb') as log:
                child = subprocess.run(command, cwd=directory, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                    env=dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0'))
            native = snapdiff.load(Path(directory, 'result.json')) if Path(directory, 'result.json').exists() else None
            verdict, reasons = run.judge(native, child.returncode, False, 'new', run_dir=directory, actions=exp['actions'])
            problems = pins.check(directory, exp, reference)
            if verdict == 'PASS':
                problems += run.check_experiment_run(directory, exp)
            row['runs'].append(dict(run_dir=directory, exit_code=child.returncode, execution=verdict,
                                    reasons=reasons, pin_problems=problems))
            if verdict == 'PASS' and not problems:
                values = {}
                for checkpoint in pins.checkpoints_of(exp):
                    snapshot = snapdiff.load(Path(directory, 'snap_'+checkpoint+'.json'))
                    values[checkpoint] = {key: snapdiff.get_path(snapshot, key) for key in pins.PATHS}
                projections.append(values)
            persist()
            print(name, n, verdict, problems[:2], flush=True)
        row['repeatability'] = 'PASS' if len(projections) == 3 and all(v == projections[0] for v in projections[1:]) else 'FAIL'
        row['journal_problems'] = run.compare_combat_journals([v['run_dir'] for v in row['runs']])
        row['status'] = 'PASS' if row['repeatability'] == 'PASS' and not row['journal_problems'] else 'FAIL'
        persist()
    assert all(run.sha256(path) == digest for path, digest in result['protected'].items())
    result['status'] = 'PASS' if all(row['status'] == 'PASS' for row in result['scenarios']) else 'FAIL'
    persist()
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
