"""V3: reuse V2's exact matrix/probes and compare bounded x86 name Lookup counts."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import time

from host import check_v2_state as v2
from host import vp_state_regression
from stand import pipeline

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/'host/work/v3'
OUT = ROOT/'host/out/v3'


def names(dll, baseline):
    with sqlite3.connect((v2.MAIN/'host/work/modded.db').as_uri()+'?mode=ro', uri=True) as db:
        valid_names = {r[0] for r in db.execute("SELECT UniqueName FROM Unit_UniqueNames WHERE UnitType='UNIT_VENETIAN_MERCHANT'")}
    assert len(valid_names) == 12
    report = dict(status='RUNNING', runs=[])
    destination = WORK/'named-units.json'
    for label, candidate in [('V2', baseline), ('V3', dll)]:
        exp = v2.run.read_experiment(ROOT/'stand/scenarios/tiny_map_city_five_turns.json')
        fixture = ROOT/'host/fixtures/v3_named_units.lua'
        exp['name'] = 'v3_named_units_'+label.lower()
        exp['fixture'].update(path=str(fixture), sha256=v2.run.sha256(fixture))
        exp['environment']['dll_sha256'] = v2.run.sha256(candidate)
        exp['actions'] = exp['actions'][:9]
        exp['conformance']['required'] = False
        exp['conformance']['checkpoints'] = ['turn_1']
        path = WORK/(exp['name']+'.json')
        v2.write(path, exp)
        command = v2.arguments(path, candidate, ROOT/'host/out/v3-name-probe/civ5host.exe')
        code, records = v2.run.main(command)
        for record in records:
            directory = Path(record['run_dir'])
            keys = [json.loads(line) for line in (directory/'v3-lookups.jsonl').read_text(errors='surrogateescape').splitlines()]
            created = [line for line in (directory/'host.log').read_text(errors='replace').splitlines()
                       if 'V3_NAMED_UNIT ' in line]
            unit_names = [line.split(' key=', 1)[1] for line in created]
            row = dict(profile=label, command=command, pid=record['pid'], run_dir=str(directory),
                exit_code=record['exit_code'], execution=record['execution'],
                truncated=sum(k.startswith('XT_KEY_') for k in keys), lookups=len(keys),
                merchant_lookups=sum(k.startswith(('TXT_KEY_MERCHANT_OF_VENICE_', 'XT_KEY_MERCHANT_OF_VENICE_')) for k in keys),
                created=created, empty_names=unit_names.count(''), invalid_names=[n for n in unit_names if n not in valid_names],
                repeatability=record['repeatability']['status'],
                dll=v2.run.file_info(candidate), trace=v2.run.file_info(directory/'v3-lookups.jsonl'))
            report['runs'].append(row)
            v2.write(destination, report)
            assert record['execution']['status'] == 'PASS' and len(created) == 3, row
            assert row['lookups'] > 0, row
            if label == 'V3':
                assert row['truncated'] == 0 and not row['invalid_names'] and row['merchant_lookups'] >= 9, row
        # No pin exists for this new fixture; raw whole-state equality is not a name-test condition.
        assert len(records) == 3 and len({r['pid'] for r in records}) == 3
        report[label] = dict(truncated=sum(r['truncated'] for r in report['runs'] if r['profile']==label),
                            processes=len(records), runner_exit=code)
    report['status'] = 'PASS'
    v2.write(destination, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('suite', 'probe', 'names'))
    parser.add_argument('--dll', type=Path, default=OUT/'CvGameCore_Expansion2.dll')
    parser.add_argument('--baseline', type=Path, default=ROOT.with_name('civ5-v2')/'host/out/v2/CvGameCore_Expansion2.dll')
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    v2.WORK, v2.OUT, v2.SAVE = WORK, OUT, WORK/'austria.Civ5Save'
    retained = json.loads((ROOT/'stand/evidence/v2-state-fixes.json').read_text())
    scenario_names = sorted({s['scenario'] for s in retained['scenarios']})
    assert len(scenario_names) == 8
    original_experiments = v2.experiments
    def experiments(dll):
        return original_experiments(dll, [ROOT/'stand/scenarios'/(name+'.json') for name in scenario_names])
    v2.experiments = experiments
    original_arguments = v2.arguments
    def arguments(*a, **kw):
        return [str(ROOT/'stand/runs/v3') if x == str(ROOT/'stand/runs/v2') else x
                for x in original_arguments(*a, **kw)]
    v2.arguments = arguments
    vp_state_regression.WORK = WORK
    vp_state_regression.install_guard()
    guarded = subprocess.Popen.__init__
    def gate(process, command, *a, **kw):
        if isinstance(command, (tuple, list)) and Path(command[0]).name.lower() in ('civ5host.exe','civ5-runtime.exe'):
            while True:
                blockers = pipeline.engines_running()
                with (WORK/'pipeline-gate.jsonl').open('a') as log:
                    log.write(json.dumps(dict(utc=time.time(), command=command, blockers=blockers))+'\n')
                if not blockers:
                    break
                print('V3 waiting for engines:', blockers, flush=True)
                time.sleep(5)
        return guarded(process, command, *a, **kw)
    subprocess.Popen.__init__ = gate
    if args.phase == 'names':
        names(args.dll.resolve(), args.baseline.resolve())
    else:
        getattr(v2, args.phase)(args.dll.resolve())


if __name__ == '__main__':
    main()
