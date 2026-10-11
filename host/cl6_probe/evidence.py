"""Assemble bounded CL6 evidence from completed receipts; missing execution is NOT RUN."""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from host import disk_gate
from host.cl3_probe import run as cl3

WORK=ROOT/'host/work/cl6'
DROOT=Path('D:/civ5-cl6-20261011')


def main():
    os.environ['CIV5_CL6_ROOT']=str(DROOT)
    disk=disk_gate.wait('CL6-evidence',WORK/'disk-gates.jsonl')
    regressions=cl3.read(WORK/'final-regressions/summary.json')
    assert regressions['status']!='RUNNING', 'complete the admitted native queue before final evidence'
    assert regressions['workers']==1 and len(regressions['results'])==82
    assert regressions['binaries_after']==regressions['binaries']
    groups={}
    for group in ('CL2','CL3','CL4','R12','CL5'):
        rows=[r for r in regressions['results'] if ('CL2' if r['name']=='cl2' else 'CL3' if r['name'].startswith('cl3-') else
              'CL4' if r['name'].startswith('cl4-') else 'CL5' if r['name'].startswith('cl5-') else 'R12')==group]
        groups[group]=dict(status='PASS' if rows and all(r['status']=='PASS' for r in rows) else 'FAIL',
            cases=len(rows),counts={s:sum(r['status']==s for r in rows) for s in ('PASS','FAIL','NOT RUN')})
    provider_files=['cl6-localization','cl6-pregame','cl6-combat-art','cl6-mod-registry','cl6-selection','cl6-simultaneous-diplomacy']
    providers=[dict(evidence=cl3.info(ROOT/'stand/evidence'/(name+'.json')),
                    status=cl3.read(ROOT/'stand/evidence'/(name+'.json'))['status']) for name in provider_files]
    measurements={}
    for name in ('localization-1','pregame-2','data-1','mods-2','selection-3','diplomacy-2'):
        path=WORK/name/'run.json';r=cl3.read(path)
        measurements[name]=dict(status=r['status'],receipt=cl3.info(path),input_unchanged=r['input_unchanged'],
            load=r.get('load',r['core'].get('load')),turn_wall_seconds=[v.get('seconds') for v in r['core']['commands'] if v['kind']=='end_turn'])
    regression_measurements={}
    for row in regressions['results']:
        if not row.get('report'):continue
        native=cl3.read(Path(row['report']['path']));core=native.get('core',{});load=native.get('load',core.get('load',{}))
        boundary_memory=[t['private_bytes'] for t in core.get('turns',[]) if isinstance(t,dict) and 'private_bytes' in t]
        comparisons=native.get('host',{}).get('comparisons')
        regression_measurements[row['name']]=dict(
            load={k:load.get(k) for k in ('open_seconds','load_seconds','private_loaded_bytes')},
            standalone_seconds=native.get('host',{}).get('seconds'),
            compared_boundaries=len(comparisons) if isinstance(comparisons,list) else None,
            reported_return_boundary_private_bytes_range=[min(boundary_memory),max(boundary_memory)] if boundary_memory else None)
    gates=[]; gate_files=[]
    for p in sorted(DROOT.rglob('*.jsonl')):
        if 'gate' not in p.name and not p.name.endswith('-disk.jsonl'):continue
        rows=[json.loads(line) for line in p.read_text(encoding='utf-8').splitlines() if line.strip()]
        current=[r for r in rows if r.get('time',0)>=datetime(2026,10,11,14,17,53,tzinfo=timezone.utc).timestamp()]
        if current:
            gates.extend(dict(path=str(p),**r) for r in current);gate_files.append(cl3.info(p))
    memories=[r for r in gates if 'free_commit_mb' in r];disks=[r for r in gates if 'free_gb' in r]
    game_links=[r for r in memories if r['command']=='CvGameCore_Expansion2-link-final']
    assert game_links and all(r['minimum_mb']>=8192 for r in game_links)
    assert all(r['minimum_mb']>=6144 for r in memories)
    assert all(r['minimum_gb']>=10 and r.get('d_minimum_gb')==60 for r in disks)
    assert all(r['wait_seconds'] or r['free_commit_mb']>=r['minimum_mb'] for r in memories)
    assert all(r['wait_seconds'] or (r['free_gb']>=10 and r['d_free_gb']>=60 and r['task_used_gb']<60) for r in disks)
    preparation=cl3.read(WORK/'prepare.json')
    reference_bundle=Path(preparation['bundle'][0]['path']).parent
    assert {p.name for p in reference_bundle.iterdir() if p.is_file()} == {Path(r['path']).name for r in preparation['bundle']}
    preservation=[]
    for category in ('bundle','inputs','baseline'):
        for before in preparation[category]:
            after=cl3.info(before['path']);assert after==before
            preservation.append(dict(category=category,source=before,unchanged=True))
    copies=[]
    for path in DROOT.rglob('*.Civ5Save'):
        row=cl3.info(path);expected=next(r for r in preparation['inputs'] if Path(r['path']).name==path.name)
        assert row['sha256']==expected['sha256'];copies.append(row)
    commits=subprocess.check_output(['git','log','--format=%H %s','a3e08e7..HEAD'],cwd=ROOT,text=True).splitlines()
    changed=subprocess.check_output(['git','diff','--name-only','a3e08e7'],cwd=ROOT,text=True).splitlines()
    assert all(p.startswith(('host/','stand/')) or p=='HANDOFF.md' for p in changed)
    binaries=[cl3.info(ROOT/'host/out/cl6'/n) for n in ('civ5host64.exe','civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll')]
    assert all(binaries[i]['sha256']==regressions['binaries'][i]['sha256'] for i in range(4))
    result=dict(task='CL6',status='PARTIAL',track='ENGINE',branch='codex/CL6',base='a3e08e7',
        launch_utc='2026-10-11T14:17:53Z',deadline_utc='2026-10-11T19:17:53Z',assembled_utc=datetime.now(timezone.utc).isoformat(),
        provider_results=providers,measurements=measurements,binaries=binaries,
        abi=['civ5core_lua_install_pregame','civ5core_pregame','civ5core_unit_combat_infos','civ5core_lua_push_unit_combat_infos',
             'civ5core_art_data','civ5core_mod_registry','civ5core_lua_install_hud_ui','civ5core_ui_set_city_screen','civ5core_hud_ui'],
        probe_only_native_abi=dict(export='int Civ5CL6SelectionLab(int blocked)',
            guards=['CIV5_CL6_SELECTION_LAB=1','active human0','T128 or T129','blocked is 0 or 1']),
        regressions=dict(receipt=cl3.info(WORK/'final-regressions/summary.json'),groups=groups,**regressions),
        regression_measurements=regression_measurements,
        pure_tests=cl3.read(WORK/'pure-tests.json'),contract_tests=cl3.read(WORK/'contract-tests.json'),
        registry_parser_tests=cl3.read(WORK/'registry-tests/run.json'),
        abi_exports=cl3.read(WORK/'abi-exports.json'),
        patch_checks={k:cl3.read(WORK/k/'apply-check.json') for k in ('patch-default','patch-r12')},
        gates=dict(memory_count=len(memories),disk_count=len(disks),minimum_free_commit_mb=min(r['free_commit_mb'] for r in memories),
            game_dll_link_admissions=game_links,
            minimum_c_free_gb=min(r['free_gb'] for r in disks),minimum_d_free_gb=min(r['d_free_gb'] for r in disks),
            waits=[r for r in gates if r['wait_seconds']],receipt_files=gate_files),
        d_usage=dict(current_gb=disk['task_used_gb'],peak_measured_gb=max(r['task_used_gb'] for r in disks),limit_gb=60,root=str(DROOT)),
        environment=cl3.ENVIRONMENT,commits=commits,final_documentation_commit='containing this evidence; exact final SHA in pipeline impl-status.md',
        input_and_reference_preservation=preservation,owner_save_copies=copies,
        reference_bundle_file_inventory_unchanged=True,
        remaining_gaps=[
            dict(id='CL6-01',state='en_US date integer number # PASS; 97 grammar forms inventoried against 435 hashed sources',
                 gap='Other number patterns, non-article genders, forms beyond 1 and decimal/int64 transforms remain unsupported; dynamic execution is NOT RUN.'),
            dict(id='CL6-02',state='27 combat infos PASS; ArtInfo nil; ArtDefine counts 274/406/367/178/667 verified against loaded SQL rows',
                 gap='Six native renderer art registries and their index/key order are unavailable. No GameInfo/rowid substitution.'),
            dict(id='CL6-03',state='Three engine save mods with versions/order; nine enabled owner mods, zero activated cache rows; 47 descriptor entry points',
                 gap='All-nine loaded UI activation order and include winners are unavailable; source candidates are not session winners.'),
            dict(id='CL6-04',state='Two distinct DEFAULT_ROOT/INTRO messages, players1/5, native update1, ordered legal answers and standalone parity PASS',
                 gap='Other simultaneous diplomacy state combinations remain unsupported/NOT RUN; queued synchronous-callback mode not separately exercised.'),
            dict(id='CL6-05',state='ICvPreGame2 present; owner multiplayer=false, hotseat=false, timer disabled; all 64 slots and option misses measured',
                 gap='Optional-interface absence and timer-enabled/multiplayer/hotseat behavior NOT RUN; broader menu/session providers are outside the loaded-read slice.')],
        constraints=dict(original_executable='never opened/inspected/launched',engine_architecture='x64 only',vp_changes='none',downloads=False,
            native_slots=1,build_jobs=2,deletions=False,forced_process_termination=False,client_edits=False,push_or_merge=False,
            main_write_exception='host/work/pipeline/CL6/impl-status.md only',
            inherited_destructive_tests='NOT RUN; no cleanup/termination monkeypatch runner executed'))
    result['source_format_only_after_build']='One indentation correction in lua_bridge_pregame.cpp; no compiled tokens changed.'
    if regressions['status']!='PASS':
        result['remaining_gaps'].append(dict(id='CL6-06',state=groups,
            gap='Final regression coverage is incomplete or failed; no missing execution is counted as PASS.',
            cases=[dict(name=r['name'],status=r['status'],reason=r.get('reason',r.get('error')))
                   for r in regressions['results'] if r['status']!='PASS']))
    data=(json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode('utf-8');assert len(data)<=1048576
    (ROOT/'stand/evidence/cl6-hud-providers.json').write_bytes(data)
    print('PARTIAL',groups,'evidence bytes',len(data),'D GiB',disk['task_used_gb'],flush=True)


if __name__=='__main__':main()
