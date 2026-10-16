"""Hash-link finalized receipts and CL8's one-slot ledger; absent results stay NOT RUN."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
from common import ROOT, WORK, BUNDLE, cl3
from host.cl8_probe.ledger import combine


def receipt(name):
    path=WORK/name/'run.json'
    if not path.is_file():return dict(status='NOT RUN',reason='No finalized receipt',expected_path=str(path))
    value=cl3.read(path);status=value.get('status')
    if status not in ('PASS','FAIL','PARTIAL','MEASURED','NOT RUN'):
        return dict(status='NOT RUN',reason='No finalized receipt',receipt=cl3.info(path))
    result=dict(status=status,receipt=cl3.info(path),error=value.get('error'),reason=value.get('reason'))
    for key in ('binaries','input','input_after','inputs','inputs_after','marked','seconds'):
        if key in value:result[key]=value[key]
    return result


def gates(start):
    rows=[];paths=[]
    for root in (Path('E:/civ5-cl9-20261016'),Path('E:/civ5-moved/civ5-cl9')):
        for directory,folders,files in os.walk(root):
            folders[:]=[n for n in folders if not (Path(directory)/n).is_junction()]
            for name in files:
                if not name.endswith('.jsonl') or not any(part in name for part in ('gates','-disk','-memory')):continue
                path=Path(directory)/name;found=False
                for line in path.read_text(encoding='utf-8').splitlines():
                    row=json.loads(line)
                    if row.get('time',0)>=start and 'wait_seconds' in row:
                        rows.append(dict(log=str(path),**row));found=True
                if found:paths.append(cl3.info(path))
    waits=[r for r in rows if r['wait_seconds']]
    def minimum(key):
        values=[r[key] for r in rows if key in r]
        return min(values) if values else None
    return dict(samples=len(rows),waits=waits,total_wait_seconds=sum(r['wait_seconds'] for r in waits),
        minimum_free_commit_mb=minimum('free_commit_mb'),minimum_c_free_gib=minimum('free_gb'),
        minimum_e_free_gib=minimum('e_free_gb'),maximum_task_used_gib=max((r.get('task_used_gb',0) for r in rows),default=0),
        logs=paths,policy=dict(memory_mb=6144,native_link_mb=8192,c_free_gib=30,e_free_gib=100,task_limit_gib=80,wait_seconds=60))


def manifest(build_name,output):
    build_path=WORK/(build_name+'.json');build=cl3.read(build_path)
    assert build['status']=='PASS'
    assert build['sources']==[cl3.info(r['path']) for r in build['sources']], 'Sources differ from completed final build'
    assert build['binaries']==[cl3.info(r['path']) for r in build['binaries']], 'Binaries differ from completed final build'
    result=dict(status='PASS',build=cl3.info(build_path),sources=build['sources'],binaries=build['binaries'])
    cl3.write(output,result);return result


def archive_identity(name):
    path=WORK/name/'manifest.json';saved=cl3.read(path)
    assert saved['status']=='PASS'
    for row in saved['binaries']:
        assert row['archive']==cl3.info(row['archive']['path']), 'Retained binary archive changed'
        assert all(row['archive'][key]==row['source'][key] for key in ('bytes','sha256'))
    return dict(status='PASS',manifest=cl3.info(path),binaries=saved['binaries'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',required=True);parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True);parser.add_argument('--batch',type=Path,action='append',default=[])
    args=parser.parse_args();config=cl3.read(args.config)
    source=manifest(args.build,args.manifest)
    choices_path=ROOT/'stand/evidence/cl9-mandatory-choices.json';choices=cl3.read(choices_path)
    audit=cl3.read(WORK/'snapshot-04/audit.json');identity=cl3.read(WORK/'snapshot-04/identity.json')
    for key in ('gameplay','localization','dictionary','audit'):
        current=cl3.info(identity[key]['path'])
        assert all(current[k]==identity[key][k] for k in ('bytes','sha256'));identity[key]=current
    published=BUNDLE/'cl9-snapshot.json';cl3.write(published,identity)
    runs={key:receipt(name) for key,name in config['runs'].items()}
    producer_path=WORK/'r4-final-producers.json'
    producer_rechecks=(dict(receipt=cl3.info(producer_path),**cl3.read(producer_path)) if producer_path.is_file()
                       else dict(status='NOT RUN',reason='No finalized producer repeat batch'))
    if producer_rechecks['status']=='RUNNING':
        producer_rechecks.update(status='PARTIAL',recorded_status='RUNNING')
    for row in producer_rechecks.get('rows',[]):
        if row['status']=='RUNNING':
            row.update(status='NOT RUN',reason='No finalized native producer receipt')
    regression=combine(args.batch,args.manifest) if args.batch else dict(status='NOT RUN',reason='No finalized ledger batch')
    regression['exclusions']={'cl2':'Frozen CL2 caller copies its second-cycle databases before its next disk gate; rebuilding the historical reference is outside scope. No CL2 native run admitted.'}
    admission=cl3.read(WORK/'admission.json')
    began=datetime.fromisoformat(admission['started_utc']).timestamp()
    performance=cl3.read(WORK/config['runs']['performance']/'run.json') if 'performance' in config['runs'] and (WORK/config['runs']['performance']/'run.json').is_file() else {}
    complete_round_wall={}
    if performance.get('status')=='PASS':
        for label in ('before','after'):
            worker_path=WORK/(config['runs']['performance']+'-'+label)/'run.json'
            worker=cl3.read(worker_path);assert worker['status']=='PASS'
            values=[r['wall_seconds'] for r in worker['rounds']];assert len(values)==3
            complete_round_wall[label]=dict(seconds=values,mean_seconds=sum(values)/3,receipt=cl3.info(worker_path))
    save_ok=all(runs.get(k,{}).get('status')=='PASS' for k in ('save_reload','choice_checkpoint','private_refusals','save_trace'))
    commits=subprocess.check_output(['git','log','--format=%h %s','b88bc50683a601226fb407d3012445c2474c7676..HEAD'],cwd=ROOT,text=True).splitlines()
    report=dict(task='CL9 M4 engine',status='PARTIAL',assembled_utc=datetime.now(timezone.utc).isoformat(),
        launch=admission,branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
        boundaries=['Engine-only attached Lua harness; no client UI/rendering acceptance',
            'No original game launch or CivilizationV_DX11.exe access, x86 engine execution, analysis artifacts, downloads, deletions, push or merge',
            'Only local codex/CL9 sources plus the explicitly requested MAIN impl-status.md; installed inputs and frozen bundles read-only'],
        deliverables={
            '1_mod_database':dict(status='PARTIAL',ige_rows=audit['ige_rows'],required_ige_rows=196,
                historical_origin=audit['historical_origin'],historical_execution_trace=audit['historical_execution_trace'],
                audited_mods=len(audit['mods']),other_mods=len(audit['mods'])-1,declared_actions=len(audit['actions']),
                action_statuses=dict(Counter(r['status'] for r in audit['actions'])),applied_actions=len(audit['applied']),
                addins=len(audit['addins']),unavailable_files=audit['unavailable_files'],
                gameplay_tables_equal=len(audit['non_localization_tables']),snapshot=identity,published_identity=cl3.info(published),
                limits=identity['limits'],native=runs.get('mod_text',dict(status='NOT RUN')),
                text_metadata=runs.get('snapshot_metadata',dict(status='NOT RUN'))),
            '2_tutorial':runs.get('tutorial',dict(status='NOT RUN')),
            '3_choices':dict(status='PARTIAL',kind_counts=choices['kind_counts'],variant_counts=choices['variant_counts'],
                kinds=choices['kinds'],evidence=cl3.info(choices_path),scope=choices['scope'],organic=choices['organic'],
                final_producer_rechecks=producer_rechecks),
            '4_save_reload':dict(status='PASS' if save_ok else 'PARTIAL',
                healthy_checkpoint=runs.get('save_reload',dict(status='NOT RUN')),
                mandatory_checkpoint=runs.get('choice_checkpoint',dict(status='NOT RUN')),
                diplomacy_refusals=runs.get('private_refusals',dict(status='NOT RUN')),
                command_trace=runs.get('save_trace',dict(status='NOT RUN'))),
            '5_ai_speed':dict(**runs.get('performance',dict(status='NOT RUN')),
                measured=dict(**{k:performance[k] for k in ('before_seconds','after_seconds','before_mean_seconds','after_mean_seconds','profiles','limits') if k in performance},
                    complete_round_wall=complete_round_wall),
                journal_controls=runs.get('journal_controls',dict(status='NOT RUN')),
                complete_gameplay_journals=runs.get('performance_journal_parity',dict(status='NOT RUN'))),
            '6_regressions':regression},
        other_runs=runs,assembly_config=cl3.info(args.config),harness=cl3.info(__file__),
        source_manifest=cl3.info(args.manifest),binaries=source['binaries'],
        runtime_dependencies=[cl3.info(BUNDLE/name) for name in ('r1_sqlite.dll','zlib1.dll','host-amd64.manifest')],
        legacy_cl4_reference=cl3.info(BUNDLE/'cl4_reference.exe'),
        reconciled_m4=cl3.info(ROOT/'host/cl9_probe/reconciled-m4.md'),gates=gates(began),
        pure_checks=cl3.read(WORK/'r4-pure-final.json'),
        patch_order=cl3.info(WORK/'r4-patch-order-01/apply-check.json'),
        native_patch_provenance=cl3.info(WORK/'r4-native-patch-provenance.json'),
        placement=cl3.info(WORK/'r4-placement.json'),cache_placement=cl3.info(WORK/'r4-cache-placement.json'),
        report_log_placement=cl3.info(WORK/'r4-choice-report-placement.json'),
        retained_binary_archives=[archive_identity(name) for name in ('r4-qualified-d3-binaries','r4-qualified-d4-binaries')],
        new_d_bytes=0,storage={drive:dict(zip(('total_bytes','used_bytes','free_bytes'),shutil.disk_usage(drive+':/')))
                             for drive in ('C','D','E')},implementation_commits=commits,
        remaining=config['remaining'])
    assert report['branch']=='codex/CL9'
    path=ROOT/'stand/evidence/cl9-m4-engine.json'
    data=(json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode()
    assert len(data)<=1024**2, 'Compact evidence exceeds git limit'
    path.write_bytes(data)
    print(report['status'],len(data),'bytes',regression.get('counts'))


if __name__=='__main__':main()
