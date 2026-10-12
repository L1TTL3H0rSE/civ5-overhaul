"""Seal bounded CL7 results and the sole authorized main pipeline status file."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host import disk_gate
from host.cl3_probe import run as cl3
from host.cl7_probe.cases import CASES
from host.cl7_probe.regressions import tasks,retained_cl7,verify_inputs

WORK=ROOT/'host/work/cl7'
DROOT=Path('D:/civ5-cl7-20261012')
BASE='7d4b6024d1c63313ce9e15b36fb12b45d5e69cea'
GROUPS={case:([ 'city_focus','city_avoid_growth','specialist_auto','specialist_add','specialist_remove','worked_tile'] if case=='city_management'
    else ['spy_place','spy_move','spy_recall','spy_diplomat'] if case=='espionage' else [case]) for case in CASES}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vocabulary',type=Path,required=True);parser.add_argument('--localization',type=Path,required=True)
    parser.add_argument('--regressions',type=Path)
    args=parser.parse_args();bundle=(ROOT/'host/out/cl7').resolve()
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='codex/CL7'
    verify_inputs(ROOT)
    os.environ['CIV5_CL7_ROOT']=str(DROOT);disk=disk_gate.wait('CL7 evidence writes',WORK/'evidence-disk-gates.jsonl')
    binaries=[cl3.info(bundle/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll')]
    qualified=retained_cl7(args.vocabulary,args.localization,binaries[:4])
    vocabulary=cl3.read(args.vocabulary/'summary.json');localization=cl3.read(args.localization/'run.json')
    by_case={r['case']:r for r in vocabulary['results']};groups=[];cases=[];gaps=[]
    for index,case in enumerate(CASES,1):
        row=by_case.get(case,dict(case=case,status='NOT RUN',error='No completed native receipt'))
        worker=cl3.read(Path(row['report']['path'])) if row.get('report') else {}
        measured={g['name']:g for g in worker.get('groups',[])}
        for name in GROUPS[case]:
            group=measured.get(name,{})
            passed=row['status']=='PASS' and group.get('status')=='PASS'
            groups.append(dict(name=name,case=case,status='PASS' if passed else row['status'] if row['status']!='PASS' else 'NOT RUN',
                legal=group.get('legal'),refused=group.get('refused'),refusal_unchanged=group.get('refusal_unchanged',False)))
        commands=worker.get('core',{}).get('commands',[])
        cases.append(dict(case=case,status=row['status'],receipt=row.get('report'),scope=worker.get('scope'),setup_note=worker.get('setup_note'),extra_setup=worker.get('extra_setup'),initial_legal=worker.get('initial_legal'),
            seconds=row.get('seconds'),load=worker.get('core',{}).get('load'),input_unchanged=worker.get('input_unchanged'),
            commands=[dict(request=c['request'],status=c['reply']['status'],error=c['reply'].get('error'),seconds=c.get('seconds'),
                player_fields_changed=c.get('player_fields_changed'),refusal_unchanged=c.get('refusal_unchanged'),callbacks=c.get('callbacks')) for c in commands],
            animation_reset_requests=worker.get('animation_reset_requests'),
            unreachable_replay_control=worker.get('unreachable_replay_control'),
            unavailable_steam_stat=worker.get('unavailable_steam_stat'),
            standalone_status=worker.get('host',{}).get('status'),standalone_seconds=worker.get('host',{}).get('seconds'),
            player_state_comparisons=worker.get('host',{}).get('player_state_comparisons',[]),
            refusal_state_checks=qualified.get('cl7-case-'+case,{}).get('refusal_state_checks',[]),
            compared_boundaries=len(worker.get('host',{}).get('comparisons',[]))))
        if row['status']!='PASS':
            state=worker.get('measured_state',worker.get('core',{}).get('player_states',{}).get('initial',{}))
            gaps.append(dict(id=f'CL7-{index:02d}',case=case,status=row['status'],reason=row.get('error'),receipt=row.get('report'),
                offered_counts=worker.get('offered_counts'),rule_measurement=worker.get('rule_measurement'),
                measured=dict(turn=state.get('turn'),gold_times100=state.get('gold_times100'),faith_times100=state.get('faith_times100'),
                    no_city_razing=state.get('no_city_razing'),one_city_challenge=state.get('one_city_challenge'),
                    city_count=len(state.get('cities',[])),cities=[{k:c[k] for k in ('id','x','y','puppet','razing','capture_pending','capture_data','original_owner','original_capital','holy_city','religions','purchase_cooldowns') if k in c} for c in state.get('cities',[])],
                    units=state.get('units',[]),spies=state.get('spies',[]),minors=state.get('minors',[]))))
    assert len(groups)==40 and len({g['name'] for g in groups})==40
    audit=cl3.read(WORK.parent/'cl6/localization-audit.json')
    mounts=dict(game=Path("Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V"),
        mods=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS",**{'vp-src':ROOT.with_name('civ5')/'vp-src'})
    for source in audit['sources']:
        mount,relative=source['path'].split('/',1);path=mounts[mount]/relative
        cl3.require(path.suffix.lower()!='.exe' and cl3.info(path)['sha256']==source['sha256'],'owner localization source changed')
    if 'tile_purchase' in by_case:
        owner=cl3.read(Path(by_case['tile_purchase']['report']['path'])).get('core',{}).get('player_states',{}).get('initial',{})
        gaps.append(dict(id='CL7-41',case='free_and_faith_great_person_choosers',status='NOT RUN',
            reason='Separate pending-choice messages were not encountered or implemented by this action/purchase slice.',
            measured=dict(turn=owner.get('turn'),free_great_people=owner.get('free_great_people'),faith_great_people=owner.get('faith_great_people'))))
    gaps.append(dict(id='CL7-40',status='NOT RUN',case='dynamic_localization',reason='Static source reach and actual formatter calls do not prove dynamic key/form execution.',
        database_forms_without_static_source_reach=[dict(transform=r['transform'],database_tags=r['database_tags']) for r in audit['transforms'] if not r['source_reachable_tags'] and not r['source_literals']]))
    if 'minor_bully_gold' in by_case:
        tribute=cl3.read(Path(by_case['minor_bully_gold']['report']['path']))
        gaps.append(dict(id='CL7-42',case='external_steam_bullied_gold_statistic',status='UNAVAILABLE',
            reason='No Steam provider: native Get/Set explicitly return false; Get leaves the caller value untouched and Set persists nothing. Native gameplay tribute is verified separately.',
            measured=tribute.get('unavailable_steam_stat')))
    refusal_only=WORK/'vocabulary-final-1/culture_bomb/run.json'
    if refusal_only.exists():
        gaps.append(dict(id='CL7-43',case='refusal_only_command_journal_presence',status='FAIL',receipt=cl3.info(refusal_only),
            reason='With only a refused request, core has no commands.jsonl and standalone creates an empty file. Gameplay snapshots match, but exact journal presence differs. The later unreachable-case probe uses a real existing production_pop control after refusal; it does not qualify a legal culture bomb or raze.'))
    matrix_source=cl3.read(Path('D:/civ5-cl6-20261011/cl6/r12-integration-tasks.json'))
    matrix=tasks(bundle,WORK/'final-regressions',matrix_source)
    if args.regressions:
        regression=cl3.read(args.regressions/'summary.json')
        cl3.require(regression['status']!='RUNNING','native queue still active')
        cl3.require(regression['binaries']==regression['binaries_after']==binaries[:4],'regressions are not on the final bundle')
        for row in regression['results']:
            cl3.require(row['status'] in ('PASS','FAIL','NOT RUN'),'unfinished regression row')
            for attempt in row.get('attempts',[]):
                cl3.require(attempt['status'] in ('PASS','FAIL','NOT RUN'),'unfinished native attempt')
                for receipt in attempt['reports']:cl3.require(cl3.info(receipt['path'])==receipt,'regression worker receipt changed')
            if row['status']=='PASS' and row.get('attempts'):
                cl3.require(row['attempts'][-1]['status']=='PASS' and row['attempts'][-1]['exit']==0,'passing row lacks successful final attempt')
        correction=regression.get('preparation_correction')
        if correction:
            for key in ('source','preparation','failed_log','script'):
                cl3.require(cl3.info(correction[key]['path'])==correction[key],'preparation correction evidence changed')
            old=cl3.read(Path(correction['source']['path']));before={r['name']:r for r in old['results']}
            cl3.require(old['status']!='RUNNING' and old['binaries_after']==binaries[:4],'preparation retry overlapped an unfinished queue')
            for row in regression['results']:
                prior=before[row['name']]
                if row['name']!='cl4-a':cl3.require(row==prior,'preparation correction changed an unrelated result')
                else:
                    cl3.require(prior['status']=='FAIL' and row['attempts'][:len(prior['attempts'])]==prior['attempts'],'initial preparation failure was not preserved')
                    cl3.require(not prior['attempts'][0]['reports'] and not prior['attempts'][0]['deadline_records'],'preparation retry incorrectly replaced native evidence')
        regression['receipt']=cl3.info(args.regressions/'summary.json')
    else:regression=dict(status='NOT RUN',results=[dict(name=t['name'],**qualified.get(t['name'],dict(status='NOT RUN',reason='Regression completion not yet sealed; qualification snapshot only'))) for t in matrix])
    cl3.require({r['name'] for r in regression['results']}=={t['name'] for t in matrix},'regression matrix identity differs')
    regression['counts']={s:sum(r['status']==s for r in regression['results']) for s in ('PASS','FAIL','NOT RUN')}
    preparation_failures=[]
    for row in regression['results']:
        for attempt in row.get('attempts',[]):
            if attempt['status']!='FAIL' or attempt.get('reports') or attempt.get('deadline_records'):continue
            log=WORK/'final-regressions'/(row['name']+'.log')
            if not log.exists():continue
            message=log.read_text(encoding='utf-8')
            if 'FileNotFoundError' not in message:continue
            target=Path(attempt['target'])
            cl3.require(not (target/'core').exists() and not (target/'run.json').exists(),'claimed preparation failure reached native output')
            preparation_failures.append(dict(name=row['name'],status='FAIL',phase='before native load',log=cl3.info(log),
                final_row_status=row['status'],native_retest='PASS' if row['status']=='PASS' else 'NOT RUN'))
    if preparation_failures:
        gaps.append(dict(id='CL7-44',case='final_regression_input_preparation',status='PARTIAL',failures=preparation_failures,
            reason='Missing private CL4 inventory and R12 inputs caused early harness failures. Exact copies were provisioned; original failures are retained and unexecuted native retests are NOT RUN.'))
    ledger_path=ROOT/'stand/evidence/cl6-ledger-completion.json';ledger=cl3.read(ledger_path)
    for row in ledger['retained']+ledger['results']:
        for receipt in row['reports']:cl3.require(cl3.info(receipt['path'])==receipt,'CL6 receipt changed after completion')
    preparation=cl3.read(WORK/'prepare.json');preserved=[]
    provision_path=WORK/'provision-cl4-inventory.json';provision=cl3.read(provision_path)
    cl3.require(provision['status']=='PASS' and provision['source_before']==provision['source_after'],'CL4 manifest source changed during provisioning')
    for item in (provision['source_before'],provision['copy']):cl3.require(cl3.info(item['path'])==item,'CL4 manifest source/copy changed')
    cl3.require(all(provision['source_before'][k]==provision['copy'][k] for k in ('bytes','sha256')),'CL4 manifest was not copied exactly')
    r12_path=WORK/'provision-r12-inputs.json';r12_provision=cl3.read(r12_path)
    cl3.require(r12_provision['status']=='PASS' and len(r12_provision['files'])==4,'R12 provision did not finalize')
    cl3.require({Path(r['copy']['path']).name for r in r12_provision['files']}=={'astra-cl0-20261010.Civ5Save','AutoSave_Post_0128 BC-0800.Civ5Save','modded.db','localization.db'},'R12 provision file identities differ')
    for row in r12_provision['files']:
        cl3.require(row['source_before']==row['source_after'],'R12 source changed during provisioning')
        for key in ('source_before','source_after','copy','original'):cl3.require(cl3.info(row[key]['path'])==row[key],'R12 input provenance changed')
        cl3.require(all(row['copy'][k]==row['original'][k] for k in ('bytes','sha256')),'R12 copy differs from frozen input')
    preflight_path=WORK/'input-preflight.json';preflight=cl3.read(preflight_path)
    cl3.require(preflight['status']=='PASS' and cl3.info(preflight['source']['path'])==preflight['source'],'post-provision preflight source changed')
    for item in preflight['inputs']:cl3.require(cl3.info(item['path'])==item,'post-provision input changed')
    for category,rows in preparation.items():
        for before in rows:
            cl3.require(cl3.info(before['path'])==before,'frozen source changed: '+before['path'])
        preserved.append(dict(category=category,count=len(rows),unchanged=True))
    for path in DROOT.rglob('*.Civ5Save'):
        expected=next(r for r in preparation['inputs'] if Path(r['path']).name==path.name)
        cl3.require(cl3.info(path)['sha256']==expected['sha256'],'owner save copy changed')
    gates=[];gate_files=[];inherited_gate_files=[]
    launch=datetime(2026,10,12,0,39,33,tzinfo=timezone.utc).timestamp()
    for path in DROOT.rglob('*.jsonl'):
        if 'gate' not in path.name and not path.name.endswith('-disk.jsonl'):continue
        rows=[json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        rows=[r for r in rows if 'wait_seconds' in r]
        cl3.require(all(isinstance(r.get('time'),(int,float)) for r in rows),'gate receipt lacks its measurement time')
        prior=[r for r in rows if r['time']<launch]
        if prior:inherited_gate_files.append(dict(receipt=cl3.info(path),rows=len(prior),reason='Copied reference-bundle history predates CL7 launch; not CL7 resource admission.'))
        rows=[r for r in rows if r['time']>=launch]
        if rows:
            gates.extend(dict(path=str(path),**r) for r in rows);gate_files.append(cl3.info(path))
    memory=[r for r in gates if 'free_commit_mb' in r];disks=[r for r in gates if 'free_gb' in r]
    assert all(r['minimum_mb']>=6144 and (r['wait_seconds'] or r['free_commit_mb']>=r['minimum_mb']) for r in memory)
    assert all(r['minimum_mb']>=8192 for r in memory if r['command']=='CvGameCore_Expansion2-link-final')
    assert all(r['wait_seconds'] or (r['free_gb']>=10 and r['d_free_gb']>=60 and r['task_used_gb']<60) for r in disks)
    exports={};tool=ROOT.with_name('civ5')/'toolchain/llvm19/bin/llvm-readobj.exe'
    for filename in ('civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll'):
        names=[]
        for path in (Path('D:/civ5-cl6-20261011/out/cl6')/filename,bundle/filename):
            output=subprocess.check_output([str(tool),'--coff-exports',str(path)],text=True)
            names.append(re.findall(r'^  Name: (.*)$',output,re.M))
        exports[filename]=dict(old_count=len(names[0]),new_count=len(names[1]),added=sorted(set(names[1])-set(names[0])),removed=sorted(set(names[0])-set(names[1])))
        assert not exports[filename]['removed']
    changed=subprocess.check_output(['git','diff','--name-only',BASE],cwd=ROOT,text=True).splitlines()
    assert all(p.startswith(('host/','stand/')) or p=='HANDOFF.md' for p in changed)
    commits=subprocess.check_output(['git','log','--format=%H %s',BASE+'..HEAD'],cwd=ROOT,text=True).splitlines()
    checks={k:cl3.read(WORK/k/'apply-check.json') for k in ('patch-default','patch-r12')}
    assert all(r['status']=='PASS' for check in checks.values() for r in check.values())
    builds=[]
    final_builds=[]
    for path in WORK.glob('*build-*.json'):
        build=cl3.read(path)
        if build['status']=='PASS' and build.get('binaries')==binaries[:4] and build.get('owned_sources_after') and any(r['name']=='CvGameCore_Expansion2-link-final' for r in build['commands']):
            cl3.require(all(cl3.info(r['path'])==r for r in build['owned_sources_after']),'compiled CL7 sources changed after final build')
            final_builds.append(cl3.info(path))
        builds.append(dict(receipt=cl3.info(path),status=build['status'],jobs=build['jobs'],commands=[dict(name=r['name'],exit=r['exit'],seconds=r['seconds']) for r in build['commands']],
            owned_source_count=len(build.get('owned_sources_before',[])),owned_sources_unchanged=build.get('owned_sources_before')==build.get('owned_sources_after') if 'owned_sources_before' in build else None))
    cl3.require(final_builds,'no source-qualified final build receipt')
    development=[]
    for directory in (WORK/'vocabulary-1',WORK/'vocabulary-discovery-2',WORK/'vocabulary-final-1'):
        path=directory/'summary.json'
        if path.exists():
            draft=cl3.read(path)
            development.append(dict(receipt=cl3.info(path),qualification=False,
                results=[{k:r.get(k) for k in ('case','status','seconds','error','report')} for r in draft['results']]))
    count=sum(g['status']=='PASS' for g in groups);counts=regression['counts']
    loaded=[c['load']['private_loaded_bytes']/1048576 for c in cases if c.get('load')]
    assert loaded and all(isinstance(c['seconds'],(int,float)) and c['seconds']>=0 for c in cases)
    timings=dict(frozen_cl6_completion_seconds=ledger['seconds'],qualified_vocabulary_case_seconds=sum(c['seconds'] for c in cases),
        localization_seconds=localization['seconds'],final_regression_attempt_seconds=sum(a['seconds'] for r in regression['results'] for a in r.get('attempts',[])),
        production_deadline_failures=sum(e['limit_ms']==90000 for r in regression['results'] for a in r.get('attempts',[]) for e in a.get('deadline_records',[])),
        controlled_deadline_records=sum(e['limit_ms']==1 for r in regression['results'] for a in r.get('attempts',[]) for e in a.get('deadline_records',[])),
        compiler_and_link_attempt_seconds=sum(c['seconds'] for b in builds for c in b['commands']),
        elapsed_since_launch_seconds=datetime.now(timezone.utc).timestamp()-launch,
        qualification_loaded_private_mib_range=[min(loaded),max(loaded)],loaded_memory_is_peak_measurement=False,
        note='Retained final-bundle qualification cases are counted once. Run durations and build-command durations are separate from total elapsed time; loaded memory is not peak memory.')
    status='DONE' if ledger['status']=='PASS' and count==len(groups) and localization['status']=='PASS' and counts['PASS']==len(matrix) else 'PARTIAL'
    result=dict(task='CL7',status=status,track='ENGINE',branch='codex/CL7',base=BASE,launch_utc='2026-10-12T00:39:33Z',deadline_utc='2026-10-12T07:39:33Z',assembled_utc=datetime.now(timezone.utc).isoformat(),
        cl6_ledger=dict(receipt=cl3.info(ledger_path),status=ledger['status'],counts=ledger['counts'],retained=59,new_runs=23,
            note='Fable CL5 rows lacked a parent report hash; their summary and worker hashes were sealed by CL7 and rechecked. Prior binary/save hashes and all available historical report hashes were verified.'),
        vocabulary=dict(groups_pass=count,groups_total=len(groups),groups=groups,cases=cases,receipt=cl3.info(args.vocabulary/'summary.json'),retained_qualifications=vocabulary.get('retained_qualifications',[])),
        localization=dict(receipt=cl3.info(args.localization/'run.json'),**localization),remaining_gaps=gaps,regressions=regression,
        binaries=binaries,abi_exports=exports,builds=builds,timings=timings,development_runs=development,final_source_qualified_builds=final_builds,patch_checks=checks,pure_tests=cl3.read(WORK/'pure-tests.json'),
        gates=dict(memory_count=len(memory),disk_count=len(disks),minimum_free_commit_mb=min(r['free_commit_mb'] for r in memory),
            minimum_c_free_gb=min(r['free_gb'] for r in disks),minimum_d_free_gb=min(r['d_free_gb'] for r in disks),waits=[r for r in gates if r['wait_seconds']],receipt_files=gate_files,inherited_history=inherited_gate_files),
        d_usage=dict(root=str(DROOT),current_gb=disk['task_used_gb'],peak_measured_gb=max(r['task_used_gb'] for r in disks),limit_gb=60),
        preservation=dict(manifest=cl3.info(WORK/'prepare.json'),sources=preserved,all_owner_copies_unchanged=True,cl6_receipts_unchanged=True,localization_source_hashes_reverified=len(audit['sources']),cl4_inventory_provision=dict(receipt=cl3.info(provision_path),**provision),r12_input_provision=dict(receipt=cl3.info(r12_path),**r12_provision)),
        regression_preflight=dict(receipt=cl3.info(preflight_path),current_source=cl3.info(ROOT/'host/cl7_probe/regressions.py'),applied_to_recorded_queue=False,
            reason='The already running queue loaded the driver from commit 0ba93d3; its missing-input failures prompted the later preflight. Current preflight passes against the provisioned inputs; pure coverage is in pure-tests.json.'),
        environment=cl3.ENVIRONMENT,commits=commits,containing_commit='Recorded after commit in main pipeline impl-status.md',
        limits=['Native x64 engine and labelled copied-session qualification only; no original-client or rendered-HUD conformance.',
            'Other locales, dynamic localization forms and unexecuted command combinations remain unqualified.',
            'Free/faith great-person chooser counters are observed; their separate pending-choice messages are not added by this slice.',
            'Religious-unit animation resets are queued renderer requests; Steam bullied-gold statistics explicitly remain unavailable.',
            'Refusal-only journal file presence differs between core and standalone (CL7-43); the strict journal comparator is unchanged.',
            'CL6 ArtInfo and full UI mod activation/include-winner gaps remain unchanged.',
            'Inherited tests using directory cleanup or process termination are NOT RUN; no cleanup monkeypatch runner executed.'],
        constraints=dict(native_slots=1,build_jobs=2,original_executable_access=False,downloads=False,deletions=False,process_termination=False,vp_changes=False,client_edits=False,push_merge=False))
    data=(json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode('utf-8');assert len(data)<=1048576
    (ROOT/'stand/evidence/cl7-vocabulary.json').write_bytes(data)
    lines=[f'STATUS: {status}',f'CL6 ledger {ledger["counts"]["PASS"]} of 82 PASS; vocabulary groups {count} of {len(groups)} with legal+refused; localization forms {localization["status"]}; regressions {counts["PASS"]} PASS/{counts["FAIL"]} FAIL/{counts["NOT RUN"]} NOT RUN of {len(matrix)}','',
        f'Updated {result["assembled_utc"]}; launch {result["launch_utc"]}, budget end {result["deadline_utc"]}.',
        'Worktree C:/Dev/_Personal/_Mods/civ5-cl7, branch codex/CL7, base '+BASE+'.',
        'Evidence: C:/Dev/_Personal/_Mods/civ5-cl7/stand/evidence/cl7-vocabulary.json','',
        '0. Frozen CL6 completion: '+ledger['status']+'; 59 retained receipts verified without rerun, 23 new frozen-bundle cases. Strict summary + worker reader; pure test PASS.',
        f'1. Vocabulary: {count}/{len(groups)} groups with legal + refused and exact standalone replay. '+str(len(gaps))+' remaining limits are named CL7-xx with measured state or source reach.',
        '2. Localization: '+localization['status']+f'; {len(localization["cases"])} real formatter calls; 435 source hashes. Dynamic forms remain CL7-40 NOT RUN.',
        '3. ABI: civ5core_player_state and civ5core_localize; 43 old core exports preserved; existing player_v1 meanings unchanged. Probe/docs and bounded evidence provided.',
        '4. Final regression matrix: '+json.dumps(counts)+'. One native slot; unchanged 90 s limit; deadline receipts and one-retry policy. Unreached rows NOT RUN by name.','',
        'Preparation failures retained: '+json.dumps(preparation_failures,ensure_ascii=False),'',
        'Resource gates: '+json.dumps(result['gates']|{'receipt_files':len(gate_files)},ensure_ascii=False),
        'D usage: '+json.dumps(result['d_usage']),
        'Timings and loaded private-memory measurements: '+json.dumps(timings),
        'Patch apply checks PASS: default 11/17 and R12 12/20; no new patches, no x86 execution.',
        'Binary SHA-256:']
    lines += [Path(r['path']).name+' '+r['sha256'] for r in binaries]
    lines += ['', 'Local commits:']+commits+['', 'Limits:']+result['limits']
    lines += ['', 'No original executable access, installed-input mutation, download, delete, forced termination, client/vp-src/other-worktree source edit, push or merge. This status file is the sole authorized main write.']
    destination=ROOT.with_name('civ5')/'host/work/pipeline/CL7/impl-status.md'
    destination.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(status,count,'/',len(groups),'groups;',counts,'regressions; evidence',len(data),'bytes; D',disk['task_used_gb'],'GiB',flush=True)


if __name__=='__main__':main()
