"""Summarize completed native runs; missing or failed runs cannot become PASS."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host import disk_gate
from host.cl4_probe.run import info, read, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    args = parser.parse_args()
    directory = args.directory.resolve()
    admission = ROOT/'host/work/cl4/resume'
    disk_gate.wait('write-final-evidence',admission/'disk-gates.jsonl')
    names = ('probe-a/run.json','probe-b/run.json','cl2/regression.json',
             'cl3-baseline/run.json','cl3-current/run.json','comparison.json',
             'full-baseline/run.json','full-current/run.json','comparison-full.json')
    runs = {name: read(directory/name) for name in names}
    require(all(row['status']=='PASS' for row in runs.values()), 'all qualification runs must PASS')
    for name in ('probe-a','probe-b'):
        completion = read(directory/name/'completion.json')
        require(completion['exit']==0 and completion['inputs_unchanged'], 'CL4 worker/input failure')
    for name in ('cl2','cl3-baseline','cl3-current','full-baseline','full-current'):
        require(read(directory/name/'cl4-completion.json')['exit']==0, 'regression process failed')
    require(all(runs[name+'/run.json']['core']['commands'][-1]['reply']['turn']==130
                for name in ('full-baseline','full-current')), 'both full rounds must return at T130')
    patch = read(admission/'patch-check/apply-check.json')
    require(all(row['status']=='PASS' for row in patch.values()), 'patch-order check failed')
    integrity = read(directory/'artifact-integrity.json')
    require(integrity['status']=='PASS' and not integrity['errors'], 'final artifact parse audit failed')
    build = read(ROOT/'host/out/x64-43/build.json')
    require(build['completed'] and build['jobs']==2 and not build['reuse_vp'], 'full two-job build required')
    first, second, regression, comparison = [runs[name] for name in (names[0],names[1],names[2],names[5])]
    core = first['core']
    require(all(info(row['path'])==row for row in first['binaries']), 'tested binaries changed')
    bundle = Path(next(row['path'] for row in first['binaries'] if Path(row['path']).name=='civ5core64.dll')).parent
    final_build = read(bundle/'build.json')
    require(final_build['status']=='PASS', 'final core rebuild failed')
    require(all(info(row['path'])==row for row in final_build['sources'] if Path(row['path']).suffix in ('.cpp','.h')), 'compiled core sources changed')
    started = datetime(2026,10,11,1,50,38,tzinfo=timezone.utc).timestamp()
    memory_files = {p.resolve() for p in [ROOT/'host/out/x64-43/memory-gates.jsonl',
        *(ROOT/'host/work/cl4').glob('*/memory-gates.jsonl'), *admission.rglob('memory-gates.jsonl')]}
    memory = [json.loads(line) for path in memory_files for line in path.read_text().splitlines()]
    memory = [row for row in memory if row['time']>=started]
    disks = [json.loads(line) for path in admission.rglob('disk-gates.jsonl') for line in path.read_text().splitlines()]
    waits = lambda rows: [row for row in rows if row['wait_seconds']]
    report = dict(schema='CL4-core-bridges-1', status='DONE', generated_utc=datetime.now(timezone.utc).isoformat(),
        branch='codex/CL4', resumed_head='5303506', resumed_utc='2026-10-11T01:50:38Z',
        launch_head='3a458cb1b87d6702f0371c048ef868283adf56a0', tolerance=0,
        results=dict(execution='PASS: bounded engine bridges',repeatability='PASS: two fresh processes',
                     conformance='NOT VERIFIED: original client was neither run nor inspected',
                     coverage='T128/T129 native bridge slice; complete M2/M3 client acceptance NOT RUN'),
        binaries=first['binaries'], environment=first['environment'],
        inputs=read(ROOT/'host/work/cl4/probe-inputs.json'),
        loaded_state=core['loaded_state'], scratch=core['scratch'], selection=core['selection'],
        framework=core['framework'], notifications_t128=core['notifications_t128'],
        notifications_t129=core['notifications_t129'], minimap=core['minimap'],
        refusals=core['refusals'], streams=core['streams'],
        native_reference=first['reference'],
        host_replay=dict(status=first['host_replay']['status'],comparisons=len(first['host_replay']['comparisons'])),
        cl2=dict(status=regression['status'],hud_compared=regression['hud_vs_cl2']['compared'],
                 snapshots_byte_equal=sum(len(row['files']) for row in regression['comparisons'].values()),
                 caller=regression['probe']['measurement']),
        cl3=dict(status='PASS',snapshots_byte_equal=len(comparison['cl3_byte_comparisons']),
                 full_round_snapshots_byte_equal=len(runs['comparison-full.json']['cl3_byte_comparisons']),
                 final_turn=130, deadline_controls='NOT RUN again by CL4; CL3 native controls remain recorded in its evidence'),
        repeatability=dict(status='PASS', snapshots_byte_equal=len(comparison['cl4_byte_comparisons']),
                           callback_files_byte_equal=len(comparison['cl4_callback_comparisons']),
                           bridge_fields_equal=comparison['bridge_fields_equal']),
        gates=dict(memory=dict(samples=len(memory),minimum_free_mb=min(row['free_commit_mb'] for row in memory),waits=waits(memory)),
                   disk=dict(samples=len(disks),minimum_free_gb=min(row['free_gb'] for row in disks),waits=waits(disks))),
        patch_order={arch:dict(status=row['status'],patches=[dict(name=x['patch'],sha256=x['sha256']) for x in row['checks']]) for arch,row in patch.items()},
        interrupted_artifacts=read(admission/'previous-artifact-audit.json'),
        final_artifact_integrity=dict(status=integrity['status'],files=integrity['files'],
            jsonl_records=integrity['jsonl_records'],artifact=info(directory/'artifact-integrity.json')),
        retained_regression_failure=dict(artifact=info(admission/'cl2/regression.json'),
            error=read(admission/'cl2/regression.json')['error'],
            correction='Allocate the independent callback queue only when CL4 is enabled; retain the original CL2 bound.'),
        final_core_build=dict(artifact=info(bundle/'build.json'),status=final_build['status'],commands=final_build['commands']),
        artifacts=[info(directory/name) for name in names]+[info(ROOT/'host/out/x64-43/build.json'),
            info(ROOT/'host/out/x64-43/cl4-reference-build.json'),info(directory/'pure-tests.log')],
        commits=subprocess.check_output(['git','log','--format=%h %s','3a458cb..HEAD'],cwd=ROOT,text=True).splitlines(),
        limits=[
            'DLL-owned Lua Deal is the native table/lightuserdata representation, not a client replacement.',
            'Unit/city/plot borrow native storage; reacquire after mutation. Deletion/capture and delayed-death cases beyond missing IDs are NOT RUN.',
            'R12 must qualify grouping/cycling, SelectUnit with omitted/false clear, command-implied UI inputs, notification activate/dismiss.',
            'Minimap texture, pixel dimensions, padding and broadcast scheduling belong to the client renderer.',
            'VPUI_loader is absent in the nine-mod inventory; full unchanged VPUI/HUD acceptance is NOT RUN.',
            'Synchronous gameplay listener ownership, original callback ordering/coalescing and popup/animation lifecycle remain open.',
            'Notification permission and getters are checked; user activation/dismissal deliberately refuse without player_v1.',
            'Pre-relaunch download attempt failed DNS and downloaded zero bytes; resumed build is strictly offline.',
        ],
        constraints=dict(original_game_run=False,original_executable_inspected=False,x86_engine_run=False,
                         vp_changes=False,new_patches=False,client_edits=False,downloads_completed=False,
                         processes_killed=False,push_or_merge=False))
    payload = json.dumps(report,indent=2,ensure_ascii=False)+'\n'
    require(len(payload.encode('utf-8'))<=1024*1024, 'evidence exceeds 1 MiB')
    destination = ROOT/'stand/evidence/cl4-core-bridges.json'
    destination.write_text(payload,encoding='utf-8')
    print('PASS',len(payload.encode('utf-8')),'bytes',destination)


if __name__ == '__main__':
    main()
