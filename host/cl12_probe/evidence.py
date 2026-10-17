"""Assemble bounded evidence from completed receipts; never convert an unrun case to PASS."""
import argparse
from datetime import datetime, timezone
import json
import hashlib
import os
from pathlib import Path
import subprocess
from common import ROOT, WORK, STORAGE, DEADLINE, cl3, configure, usage


def artifact(path):
    return cl3.info(path)


def input_evidence():
    main=ROOT.with_name('civ5')
    trace=Path('E:/civ5-moved/c5g/c5g-integration-05-dispatch.json')
    original=cl3.read(trace)
    assert len(original['callbacks'])==5 and len(original['native_calls'])==26
    paths=[ROOT/'civ5-plan.md',ROOT/'client/spec/c5e-contract.md',
        ROOT/'client/spec/c5e-diplo.json',ROOT/'client/spec/c5g-open-questions.md',
        ROOT/'stand/evidence/a5-m2-reference.json',
        main/'host/work/pipeline/C5g/impl-status.md',
        main/'host/work/pipeline/CL11/impl-status.md']
    return dict(c5g_trace=dict(file=artifact(trace),callbacks=5,native_trace_records=26),
        references=[artifact(path) for path in paths])


def client_checkpoints():
    runtime=STORAGE/'client-runtime/client/out'
    rows=[]
    for directory in sorted((runtime/'c3g').glob('c4b-cl12-integration-*')):
        accounting=directory/'vector-accounting.json';commands=directory/'commands.json'
        if not accounting.is_file() or not commands.is_file():continue
        counts=cl3.read(accounting);completed=cl3.read(commands)
        rows.append(dict(name=directory.name,vector_counts={k:counts[k] for k in ('PASS','FAIL')},
            vectors=artifact(accounting),completed_commands=completed,commands=artifact(commands),
            capture_status='NOT RUN' if not any(r['name']=='capture' for r in completed)
                else 'See completed commands and checkpoint receipt',
            note='Completed vectors/self-test alone do not establish the three-frame M1 checkpoint'))
    return rows


def qualified_run(name):
    path=WORK/name/'run.json';run=cl3.read(path)
    result={k:run[k] for k in ('status','input','started','finished','binaries','spy_fixture',
        'scratch_fixture','frames_only','idle_spies','operations','original_sources','replay')}
    result['receipt']=artifact(path)
    result['final']={k:run['final'].get(k) for k in
        ('status','turn','active_player','phase','decision_kind','blocking_type','native_result')}
    result['decisions']=[]
    for row in run['decisions']:
        picked={k:row[k] for k in ('speaker','state','reads','answer_request','spies',
            'unlisted_refusals','argument_refusals','atomic_ui_refusals','turn_callbacks') if k in row}
        refused=row['unlisted_refusals']
        picked['unlisted_refusals']=dict(status=refused['status'],count=refused['count'],
            complete_names_in=artifact(path))
        for read in picked['reads']:
            read['standalone']={side:artifact(WORK/name/'host'/Path(read[side]['path']).name)
                for side in ('before','after')}
            for side in ('before','after'):
                assert artifact(read[side]['path'])==read[side]
                assert read['standalone'][side]['sha256']==read[side]['sha256']
            value=read['value'].encode('utf-8')
            if len(value)>4096:
                del read['value']
                read['value_identity']=dict(bytes=len(value),sha256=hashlib.sha256(value).hexdigest(),
                    full_value_in=artifact(path))
        result['decisions'].append(picked)
    assert run['status']=='PASS' and run['replay']['status']=='PASS'
    return result


def gates(snapshot):
    snapshot=snapshot.resolve();assert snapshot.parent==WORK.resolve()
    snapshot.mkdir();memory=[];disk=[];files=[];seen=set()
    for directory,folders,names in os.walk(STORAGE):
        folders[:]=[n for n in folders if not (Path(directory)/n).is_junction()
            and not (Path(directory)==WORK.resolve() and n.startswith('gate-snapshot-'))]
        for name in names:
            if not name.endswith('.jsonl') or not ('gate' in name or name.endswith('-disk.jsonl')):continue
            path=Path(directory)/name
            if snapshot in path.parents:continue
            stat=path.stat();identity=(stat.st_dev,stat.st_ino)
            if identity in seen:continue
            seen.add(identity)
            raw=path.read_bytes();end=raw.rfind(b'\n')+1
            complete=raw[:end];all_rows=[json.loads(line) for line in complete.splitlines()]
            rows=[r for r in all_rows if isinstance(r.get('time'),(int,float)) and r['time']>=DEADLINE-5*3600]
            relevant=False
            for row in rows:
                if 'free_commit_mb' in row:memory.append(row);relevant=True
                if 'task_used_gb' in row or ('free_c_gb' in row and 'free_e_gb' in row):disk.append(row);relevant=True
            if relevant:
                target=snapshot/(str(len(files)).zfill(4)+'-'+name);target.write_bytes(complete)
                files.append(dict(source=str(path),observed_bytes=len(raw),complete_prefix_bytes=end,
                    excluded_prelaunch_or_undated_rows=len(all_rows)-len(rows),snapshot=artifact(target)))
    levels=sorted({r['minimum_mb'] for r in memory if 'minimum_mb' in r})
    return dict(files=files,memory=[dict(minimum_mb=level,samples=len(rows),
        minimum_free_mb=min(r['free_commit_mb'] for r in rows),
        maximum_free_mb=max(r['free_commit_mb'] for r in rows),
        wait_intervals=sum(bool(r['wait_seconds']) for r in rows),
        logged_wait_seconds=sum(r['wait_seconds'] for r in rows))
        for level in levels for rows in [[r for r in memory if r.get('minimum_mb')==level]]],
        memory_by_command=[dict(command=command,minimum_mb=level,samples=len(rows),
            minimum_free_mb=min(r['free_commit_mb'] for r in rows),
            maximum_free_mb=max(r['free_commit_mb'] for r in rows),
            wait_intervals=sum(bool(r['wait_seconds']) for r in rows),
            logged_wait_seconds=sum(r['wait_seconds'] for r in rows))
            for command,level in sorted({(r['command'],r['minimum_mb']) for r in memory if 'minimum_mb' in r})
            for rows in [[r for r in memory if r.get('minimum_mb')==level and r['command']==command]]],
        unlabelled_memory_samples=[r for r in memory if 'minimum_mb' not in r],
        disk=dict(samples=len(disk),wait_intervals=sum(bool(r['wait_seconds']) for r in disk),
            minimum_c_free_gb=min(r.get('c_free_gb',r.get('free_c_gb',r.get('free_gb',999))) for r in disk),
            minimum_e_free_gb=min(r.get('e_free_gb',r.get('free_e_gb',999)) for r in disk),
            maximum_task_gb=max(r.get('task_used_gb',0) for r in disk)),
        note='Only samples timestamped since CL12 launch enter aggregates; retained CL10 logs are excluded. Complete raw-line prefixes are frozen once per filesystem file identity. Wait intervals are summed across processes, not elapsed wall time. No process was killed.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ledger',default='final-ledger.json')
    parser.add_argument('--out',type=Path,default=ROOT/'stand/evidence/cl12-state12.json')
    parser.add_argument('--gate-snapshot',default='gate-snapshot-final')
    args=parser.parse_args();configure()
    ledger_path=WORK/args.ledger;ledger=cl3.read(ledger_path)
    package=cl3.read(ROOT/'host/out/cl12/build.json')
    report=dict(task='CL12',status='PARTIAL',generated_utc=datetime.now(timezone.utc).isoformat(),
        launch_head='20f6b22cf86bce75f91d94e5676d8a5dfcdc8b42',branch='codex/CL12',
        native_slots=1,native_slot_scope='One loaded GameCore engine at a time. A verified non-engine M1 may wait while its Python parent is held before M3; this is not a claim of one OS process.',
        source_audit=artifact(WORK/'source-audit.json'),inputs=input_evidence(),
        qualification=qualified_run('state12-04'),
        qualification_driver_exit=dict(exit=0,evidence='exec session 29226 completed with exit 0; run.json is the finalized receipt'),
        nonempty_spy=dict(status='NOT RUN',reason='Empty owner table is measured; populated composition has source qualification only'),
        localization=dict(status='PARTIAL',vectors=cl3.read(WORK/'formatter-library-03/vectors.json'),
            build=artifact(WORK/'formatter-library-03/build.json'),integrated_status='NOT RUN',
            reason='Updated formatter object was not linked into the frozen CL11 gamecore; native client text still has the raw Netherlands key'),
        resume=cl3.read(WORK/'resume-comparison-final.json'),
        bundle=dict(status=package['status'],limits=package['limits'],files=package['files'],
            build=artifact(ROOT/'host/out/cl12/build.json'),hashes=artifact(ROOT/'host/out/cl12/SHA256SUMS'),
            identities=cl3.read(WORK/'final-identities.json'),baseline_rebuild=cl3.read(WORK/'baseline-identities.json')),
        regressions=dict(status=ledger['status'],counts=ledger['counts'],prior_cl11_pass=ledger['cl11_prior_pass'],
            open_admission_refusals=ledger.get('open_admission_refusals',0),
            admission_classification=ledger.get('admission_classification'),
            admission_refusal_attempts=[dict(name=row['name'],**{k:a[k] for k in
                ('status','reason','historical_validator_status','receipt','admission_refusal')})
                for row in ledger['results'] for a in row.get('attempts',[]) if a.get('admission_refusal')],
            ledger=artifact(ledger_path),batches=ledger['batches'],rows=[{k:r[k] for k in
                ('name','status','reason','seconds','exit','receipt','missing_inputs') if k in r} for r in ledger['results']]),
        patch_check=cl3.read(WORK/'patch-check-01/apply-check.json'),
        gates=gates(WORK/args.gate_snapshot),disk_usage=dict(task_bytes=usage(),limit_bytes=40*1024**3),
        client=dict(source_build=artifact(WORK/'client-build-01-client.json'),
            preparation=artifact(WORK/'client-preparation.json'),initial_m1=dict(PASS=706,FAIL=1,
                failure='C2-SCALE.font-tier: installed UI_4K/Fonts/TwCenMT22.dds missing'),
            provisional_p2=cl3.read(WORK/'cl12-native-05-bounded.json'),
            final_fhd=cl3.read(WORK/'cl12-native-06-fhd-bounded.json'),
            caveat='FHD physical option does not change the unchanged client hardcoded scale 2; it is not A5 scale-1 parity',
            real_m1_checkpoints=client_checkpoints(),R129='NOT RUN',H130='NOT RUN'),
        limits=['Full GameCore rebuild, matching PDB and integrated nested-text delivery are incomplete',
            'Standalone original handlers reach T129 mandatory choice; this is not unchanged-client R129/H130 acceptance',
            'Post-load equivalence is bounded to owner Post-turn T128, not an arbitrary mid-turn save',
            'No original executable/Firaxis DLL was opened, inspected, patched or launched; no downloads or owner-file edits',
            'All client sources and vp-src remain unchanged; no VP patch added; local commits only'],
        implementation_commits=[row for row in subprocess.check_output(
            ['git','log','--format=%H %s','20f6b22..HEAD'],cwd=ROOT,text=True).splitlines()
            if ' CL12 document measured boundaries' not in row],
        documentation_commit='The containing Git commit; its final ID is listed in pipeline/CL12/impl-status.md')
    spy=WORK/'state12-spy-01/run.json'
    if spy.is_file() and cl3.read(spy)['status']=='PASS':report['nonempty_spy']=qualified_run('state12-spy-01')
    client=WORK/'cl12-native-07-final-bounded.json'
    if client.is_file():report['client']['final_p2']=cl3.read(client)
    report['client']['final_drivers']=[cl3.read(p) for p in sorted(WORK.glob('cl12-integration-*-final-bounded.json'))]
    disposition=WORK/'client-disposition.json'
    if disposition.is_file():report['client']['process_disposition']=cl3.read(disposition)
    held=WORK/'client-driver-hold.json'
    if held.is_file():report['client']['driver_hold']=cl3.read(held)
    held=WORK/'retry-worker-hold.json'
    if held.is_file():report['regressions']['prior_unloaded_worker_hold']=cl3.read(held)
    analysis=WORK/'client-response-analysis.json'
    if analysis.is_file():report['client']['response_analysis']=cl3.read(analysis)
    diagnostics=WORK/'regression-diagnostics.json'
    if diagnostics.is_file():report['regressions']['offline_failed_attempt_diagnosis']=cl3.read(diagnostics)
    pdbs=WORK/'final-pdb-identities.json'
    if pdbs.is_file():report['bundle']['pdb_identities']=cl3.read(pdbs)
    fonts=WORK/'font-tier.json'
    if fonts.is_file():report['client']['qualified_font_inputs']=cl3.read(fonts)
    report['storage_deduplication']=[cl3.read(p) for p in sorted(WORK.glob('raw-dedup-*.json'))]
    report['static_checks']=[artifact(p) for p in sorted(WORK.glob('verification-*.json'))]
    report['native_slot_inventories']=[cl3.read(p) for p in sorted(WORK.glob('native-slot-inventory-*.json'))]
    pauses=WORK/'native-slot-pauses.jsonl'
    if pauses.is_file():report['native_slot_pauses']=dict(file=artifact(pauses),
        rows=[json.loads(line) for line in pauses.read_text().splitlines()])
    report['regressions']['missing_inputs']=[r for r in cl3.read(WORK/'regression-preflight.json') if r['missing']]
    data=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    assert len(data.encode())<=1024*1024
    args.out.write_text(data,encoding='utf-8')
    print(report['status'],report['regressions']['counts'],'bytes',len(data.encode()))


if __name__=='__main__':main()
