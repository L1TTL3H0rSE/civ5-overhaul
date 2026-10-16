"""Assemble bounded CL11 evidence and the explicitly authorized main-checkout status."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import time
from common import ROOT,WORK,STORAGE,BUNDLE,BASE,STATUS,cl3,configure,disk_wait

BASE_COMMIT='c3f97be1bbdb733fb1b5b7672b46293105994714'
DESTINATION=ROOT/'stand/evidence/cl11-case-opinion.json'
START=1792161405


def commits():
    return subprocess.check_output(['git','log','--reverse','--format=%H %s',BASE_COMMIT+'..HEAD'],cwd=ROOT,text=True).splitlines()


def gates():
    memory=[];disk=[];files=[]
    for directory,folders,names in os.walk(STORAGE):
        folders[:]=[n for n in folders if not (Path(directory)/n).is_junction() and not (Path(directory)/n).is_symlink()]
        for name in names:
            if not name.endswith('.jsonl') or 'gate' not in name:continue
            path=Path(directory)/name;rows=[]
            for line in path.read_text(encoding='utf-8-sig').splitlines():
                row=json.loads(line)
                if row.get('time',START)<START:continue
                row['log']=str(path)
                if 'free_commit_mb' in row:memory.append(row);rows.append(row)
                elif any(k in row for k in ('c_free_gb','free_c_gb','free_gb')):disk.append(row);rows.append(row)
            if rows:files.append(cl3.info(path))
    def cfree(row):return row.get('c_free_gb',row.get('free_c_gb',row.get('free_gb')))
    def efree(row):return row.get('e_free_gb',row.get('free_e_gb'))
    assert memory and disk
    assert all(r.get('wait_seconds',0) or r['free_commit_mb']>=r.get('minimum_mb',6144) for r in memory)
    assert all(r.get('wait_seconds',0) or cfree(r)>=30 and efree(r)>=100 for r in disk)
    links=[r for r in memory if r.get('command')=='CvGameCore_Expansion2-link-final' and not r.get('wait_seconds',0)]
    assert links and all(r['free_commit_mb']>=8192 for r in links)
    waits=[r for r in memory+disk if r.get('wait_seconds',0)]
    groups={}
    for row in waits:
        key=(row['log'],row.get('command',''))
        group=groups.setdefault(key,dict(log=key[0],command=key[1],samples=0,recorded_wait_seconds=0))
        group['samples']+=1;group['recorded_wait_seconds']+=row['wait_seconds']
        if 'free_commit_mb' in row:
            group['minimum_free_commit_mb']=min(group.get('minimum_free_commit_mb',float('inf')),row['free_commit_mb'])
    return dict(memory_samples=len(memory),disk_samples=len(disk),minimum_free_commit_mb=min(r['free_commit_mb'] for r in memory),
        minimum_admitted_free_commit_mb=min(r['free_commit_mb'] for r in memory if not r.get('wait_seconds',0)),
        minimum_43_civ_link_free_commit_mb=min(r['free_commit_mb'] for r in links),
        minimum_c_free_gib=min(cfree(r) for r in disk),minimum_e_free_gib=min(efree(r) for r in disk),
        waits=waits,wait_groups=list(groups.values()),wait_count=len(waits),recorded_wait_seconds=sum(r['wait_seconds'] for r in waits),receipts=files)


def assemble():
    configure();current_disk=disk_wait('CL11 final evidence',WORK/'disk-gates.jsonl')
    final=cl3.read(WORK/'final-native-processes-v2.json');assert final['status']=='PASS'
    case=cl3.read(WORK/'cases-final-v2/run.json');mods=cl3.read(WORK/'mods-final-v2/run.json')
    assert case['status']==mods['status']=='PASS'
    assert len(case['vectors'])==33 and all(r['status']=='PASS' for r in case['vectors'])
    assert len(case['additional'])==29 and all(r['status']=='PASS' for r in case['additional'])
    assert len(case['lua'])==37 and len(case['refusals'])==35
    opinion=[]
    for name in ('opinion-final-default','opinion-final-optional'):
        value=cl3.read(WORK/name/'run.json');assert value['status']=='PASS'
        opinion.append(dict(name=name,optional=value['optional_marked_database'],seconds=value['seconds'],load=value['load'],
            input=value['input'],receipt=cl3.info(WORK/name/'run.json'),source=value['source'],
            decisions=[dict(speaker=d['speaker'],readings=d['readings'],argument_refusals=d['argument_refusals'],
                unlisted_refusals=d['unlisted_refusals']['count']) for d in value['decisions']],
            hook_refusals=len(value['hook_refusals']),abi_refusals=value['abi_refusals'],
            progress_refusals=value['progress_refusals'],transport_errors=value['transport_errors'],final_turn=value['final']['turn']))
    assert all(a['changed_bytes']==0 for p in opinion for d in p['decisions'] for a in d['readings'])
    client=cl3.read(WORK/'cl11m3-02-proof.json')
    client_build=cl3.read(WORK/'client-build-01-client.json')
    assert client_build['status']=='PASS' and client_build['exit']==0
    client['build']=dict(status='PASS',seconds=client_build['seconds'],command=client_build['command'],
        receipt=cl3.info(WORK/'client-build-01-client.json'),log=client_build['log'])
    ledger=cl3.read(WORK/'final-ledger-v2.json');assert len(ledger['results'])==160
    prepare=cl3.read(WORK/'prepare.json')
    for row in prepare['copies']:
        assert row['source_before']==row['source_after']==cl3.info(row['source_before']['path'])
    pure=cl3.read(WORK/'pure-final-v2.json');assert pure['status']=='PASS'
    binaries=cl3.read(WORK/'abi-exports-v2.json')['final_binaries']
    assert all(cl3.info(r['path'])==r for r in binaries)
    changed=subprocess.check_output(['git','diff','--name-only',BASE_COMMIT],cwd=ROOT,text=True).splitlines()
    assert all(p.startswith(('host/','stand/')) or p=='HANDOFF.md' for p in changed)
    assert not (ROOT/'client/out').exists()
    rows=[]
    for row in ledger['results']:
        rows.append({k:v for k,v in row.items() if k!='attempts'}|dict(attempts=[
            {k:v for k,v in a.items() if k in ('status','reason','seconds','exit','receipt')} for a in row.get('attempts',[])]))
    return dict(task='CL11',status='PARTIAL',generated_utc=datetime.now(timezone.utc).isoformat(),
        scope='Completed bounded engine changes; unchanged-client M3 remains blocked and named regressions may remain NOT RUN',
        branch='codex/CL11',base_commit=BASE_COMMIT,elapsed_seconds=time.time()-START,
        commits_before_documentation=commits(),documentation_commit='Recorded in the final pipeline status; no self-referential commit hash',
        case=dict(status=case['status'],unicode_version='5.1.0',vectors=case['vectors'],
            selection=cl3.read(STORAGE/'ucd/candidates.json'),downloads=cl3.read(ROOT/'host/cl11_probe/ucd-manifest.json'),
            additional_explicit_cases=21,complete_table_corpora=8,table_codepoints=case['table_corpus_codepoints'],
            lua_checks=len(case['lua']),refusals=case['refusals'],disabled_labs_refuse=True,seconds=case['seconds'],load=case['load'],
            receipt=cl3.info(WORK/'cases-final-v2/run.json'),generator=cl3.info(ROOT/'host/cl11_probe/generate_case.py'),
            table=cl3.info(ROOT/'host/cl11_case_data.h')),
        opinion=dict(status='ADMITTED',bytes_changed=0,source_audit=cl3.read(WORK/'opinion-source-inventory.json'),runs=opinion),
        installer=dict(status=mods['status'],seconds=mods['seconds'],schemas=mods['schemas'],faults=mods['faults'],
            registration_refusal=mods['registration_refusal'],schema_after_install=mods['schema_after_install_refusal'],
            receipt=cl3.info(WORK/'mods-final-v2/run.json')),
        client=client,native_processes=final,binaries=binaries,abi=cl3.read(WORK/'abi-exports-v2.json'),
        regressions=dict(total=160,counts=ledger['counts'],rows=rows,receipt=cl3.info(WORK/'final-ledger-v2.json'),
            preparation=cl3.info(WORK/'regression-preparation.json'),prior_not_run_first=87,
            prior_not_run=ledger['prior_not_run'],
            pure=dict(status=pure['status'],tests=pure['tests'],receipt=cl3.info(WORK/'pure-final-v2.json')),
            unsafe_not_run=pure['excluded']),
        patch_application=dict(receipt=cl3.info(WORK/'patch-check/apply-check.json'),x86_source_only='PASS',x64_source_only='PASS',new_vp_patches=0),
        preservation=dict(initial_copy_receipt=cl3.info(WORK/'prepare.json'),source_identities_rechecked=len(prepare['copies']),
            unchanged_client_layout=cl3.info(WORK/'client-layout.json'),worktree_client_output_created=False),
        gates=gates(),disk=current_disk,
        limits=['Unicode 5.1 is earliest tested fit, not unique embedded-version proof; non-en_US uses a scoped lab, not a new production locale-switch service.',
            'Opinion source audit is broader than runtime branch coverage; zero raw bytes does not prove every nonserialized cache or arbitrary caller Lua effect unchanged.',
            'Optional fixture uses literal Description; arbitrary new parameterized metadata still encounters the inherited missing-argument refusal at initial load.',
            'Unchanged client has not configured tutorial settings; XML upper still takes its existing client formatter path. M3/M4 acceptance is not established.',
            'No original game, Firaxis binary, analyst artifact, x86 engine, installed-data mutation, VP source edit, fixture/pin change, push or merge.',
            'Self-review was performed; it is not independent review. Initial attempts and the pre-self-review bundle receipts remain on E and are not counted as final passes.'])


def status_text(e):
    c=e['regressions']['counts'];not_run=[r for r in e['regressions']['rows'] if r['status']=='NOT RUN']
    lines=['STATUS: PARTIAL',f"case mapping PASS (Unicode version 5.1.0, c7c case vectors 33/33); GetOpinionTable ADMITTED (bytes changed 0); installer fix PASS; client M3 path reached TutorialEngine.lua:543 Game.GetTutorialLevel after T128 load; regressions PASS {c['PASS']} / FAIL {c['FAIL']} / NOT RUN {c['NOT RUN']} of 160",'',
        '# CL11 engine handoff','',f"Final evidence: `{DESTINATION}`. Bundle: `{BUNDLE.resolve()}`.",
        f"Generated {e['generated_utc']}; elapsed {e['elapsed_seconds']:.1f} seconds from 2026-10-16 14:36:45 UTC.",'',
        '## Deliverables','',
        '1. Case mapping PASS: 33/33 C7c vectors; 21 extra cases, eight complete generated-table corpora, 37 Lua checks and 35 refusals. Unicode 5.1.0 is earliest tested fit (5.1 through 7.0 fit), not a unique-version proof. Generator and table committed; no normalization. Malformed UTF-8/NUL refuse.',
        '2. GetOpinionTable ADMITTED for the current pending leader/recipient only. Twenty final raw snapshot pairs: 0 bytes changed. Three scenario accumulators, optional matching/skipped registry callbacks, callback errors, recursive/mutation/UI/embedding refusals and original OnClose/OnBack through T129 qualified. See host/cl11_probe/opinion.md.',
        '3. Installer PASS: malformed ModProperties refused; real prepare, both bind parameters, and step/lock errors raise errors; no-match false, registration retry and recovery checked.',
        '4. Unchanged client built from 876 tracked source copies on E. M1 707/707, 45/45 contexts, self-test and three exact P2 frames PASS. Final M3 native exit 78 / Python driver exit 1 at TutorialEngine.lua:543; 0/2 answers, 0/5 actions; M4 NOT RUN. No client integration edits.',
        f"5. Regressions: {c}. All 87 prior NOT RUN rows ordered first: {e['regressions']['prior_not_run']['counts']}. One native slot; declared inputs checked before launch, missing inputs refused. Safe pure tests 40 PASS; 237 tests in modules containing cleanup/termination lifecycles are NOT RUN by name in evidence.",'',
        '## ABI and allow-lists','',
        'Existing exports preserved: core 72 -> 73; own gamecore 25 -> 26; r1_lua 123 unchanged. New opt-in lab exports: civ5core_cl11_probe_mod_sql_fault, Civ5CL11CaseProbe. No production locale-switch API. callback_reads adds exactly Player.GetOpinionTable; no progress/hook/mandatory permission. Historical tests require explicit --cl11 --cl10 for this delta.',
        '', '## Binary identities','']
    lines += [f"- {Path(b['path']).name}: SHA-256 `{b['sha256']}`, {b['bytes']} bytes." for b in e['binaries']+[e['client']['client']]]
    lines += ['', '## Timings, memory and disk','',
        f"Case {e['case']['seconds']:.2f}s; installer {e['installer']['seconds']:.2f}s; opinion runs "+', '.join(f"{r['name']} {r['seconds']:.2f}s" for r in e['opinion']['runs'])+'.',
        f"Unchanged client build {e['client']['build']['seconds']:.2f}s; final M3 native attempt {e['client']['native_seconds']:.2f}s. Finalized regression attempts total "+f"{sum(a.get('seconds',0) for r in e['regressions']['rows'] for a in r.get('attempts',[])):.2f}s.",
        f"Case probe loaded private memory {e['case']['load']['private_loaded_bytes']} bytes; complete per-load memory measurements remain in the indexed native receipts.",
        f"Gates: {e['gates']['memory_samples']} memory samples, {e['gates']['disk_samples']} disk samples; minimum observed free commit {e['gates']['minimum_free_commit_mb']:.2f} MiB including waits, minimum admitted free commit {e['gates']['minimum_admitted_free_commit_mb']:.2f} MiB; waits {e['gates']['wait_count']} ({e['gates']['recorded_wait_seconds']} seconds). All sample receipts are indexed in evidence.",
        f"Final own E usage {e['disk']['task_used_gb']:.3f} GiB / 80; C free {e['disk']['c_free_gb']:.2f} GiB; E free {e['disk']['e_free_gb']:.2f} GiB. Compiler/load >=6144 MiB, 43-civ link >=8192 MiB, C >=30/E >=100 GiB, 60-second waits. jobs ceiling 2; sequential native workers.",
        '', '## Gate waits','']
    lines += [f"- {r['command']}: {r['samples']} waits, {r['recorded_wait_seconds']} seconds; minimum observed free commit {r.get('minimum_free_commit_mb','n/a')} MiB; `{r['log']}`." for r in e['gates']['wait_groups']]
    if not e['gates']['wait_groups']:lines.append('None.')
    lines += ['', '## Named native FAIL rows','']
    failed=[r for r in e['regressions']['rows'] if r['status']=='FAIL']
    for row in failed:
        lines.append(f"- {row['name']}: {row.get('reason') or 'See verified row receipt'}.")
        for d in row.get('deadline_records',[]):
            lines.append(f"  Deadline at T{d['turn']}: {d['elapsed_ms']} ms / {d['limit_ms']} ms; free commit {d['free_commit_mb']} MiB; CPU busy {d['cpu_busy_percent']}% over {d['cpu_interval_ms']} ms. Cause is unqualified; the existing limit is unchanged.")
    if not failed:lines.append('None.')
    lines += ['', '## Named native NOT RUN rows','']
    lines += [f"- {r['name']}: {r.get('reason') or 'See verified row receipt'}." for r in not_run]
    if not not_run:lines.append('None.')
    lines += ['', '## Inherited tests NOT RUN: excluded modules','', 'Conservative module-level exclusion: the inherited module contains a cleanup/termination lifecycle. No execution or repair. This does not claim every individual method would perform cleanup.','']
    lines += ['- '+r['name'] for r in e['regressions']['unsafe_not_run']]
    lines += ['', '## Limits','']+[f'- {v}' for v in e['limits']]
    lines += ['', '## Local commits (no push/merge)','']+['- '+v for v in commits()]
    lines += ['', '## Official downloads: URLs and SHA-256 recorded before parsing','']
    lines += [f"- {r['url']} SHA-256 `{r['sha256']}`; {r['bytes']} bytes; `{r['path']}`." for r in e['case']['downloads']]
    return '\n'.join(lines)+'\n'


def write_docs(e):
    counts=e['regressions']['counts'];g=e['gates'];d=e['disk']
    summary=f"{counts['PASS']} PASS / {counts['FAIL']} FAIL / {counts['NOT RUN']} NOT RUN of 160"
    failure_lines=[]
    for row in e['regressions']['rows']:
        if row['status']!='FAIL':continue
        reason='native turn deadline exceeded' if row.get('deadline_records') else row.get('reason') or 'See row receipt'
        failure_lines.append(f"- **Regression failure `{row['name']}`:** {reason}.")
        for record in row.get('deadline_records',[]):
            failure_lines.append(f"  T{record['turn']}: {record['elapsed_ms']} ms against {record['limit_ms']} ms; free commit {record['free_commit_mb']} MiB, CPU busy {record['cpu_busy_percent']}%. The existing limit is unchanged; the cause of the overrun is unqualified.")
    failures='\n'.join(failure_lines)
    text=f'''# CL11

**PARTIAL — bounded ENGINE delivery on codex/CL11.** Case mapping and installer
fix PASS; pending `Player.GetOpinionTable` ADMITTED with **0 changed raw bytes**.
The unchanged client still stops during T128 initialization; M3/M4 acceptance
is not claimed. Final regressions: **{summary}**.

- **Case mapping:** official Unicode 5.1.0, 33/33 C7c vectors, 21 additional
  explicit cases, eight complete table corpora, 37 Lua checks and 35 refusals.
  Ten candidate versions were checked; 5.1 through 7.0 fit. 5.1 is the earliest
  tested fit, not a uniquely identified embedded version. UTF-8/UTF-16 full
  casing resolves text keys first, does not normalize, and retains strict
  malformed UTF-8/NUL refusal. Generator, compact table and download hashes
  are committed. Production active dictionary remains en_US; other locale
  rules are qualified through the scoped formatter lab.
- **Opinion composition:** 183 direct diplomacy methods / 388-name source
  closure plus review of calls into other game objects; three scenario accumulators and the
  optional civilization-filtered registry callback. Both real T128 leader
  windows pass with owner and marked optional DB copies, original close/back
  handlers through T129, and twenty complete zero-byte snapshot pairs. Each
  final run checks 3340 native/UI callback refusals, 54 embedding refusals and
  44 progress callbacks. Self-review added explicit dispatcher/response
  reentry guards; the final rebuilt bundle was requalified. A literal optional
  Description is qualified; arbitrary new parameterized metadata retains the
  inherited initial-load formatter refusal.
- **ModProperties:** malformed table/schema/view refusal, registration retry,
  real prepare/both-bind/step errors, lock recovery and post-install schema
  change checks PASS. No-match is false; SQL failures are errors.
- **Unchanged client:** 876 source files copied to E and hash-checked around
  build/run; no worktree client edits/junctions. Build PASS, M1 707/707,
  45/45 contexts, self-test and three exact P2 frames PASS. Final M3 loads and
  attaches T128, then stops at `TutorialEngine.lua:543 -> Game.GetTutorialLevel`
  (native exit 78, driver exit 1), with **0/2 answers and 0/5 actions** completed.
  C5f owns the missing tutorial/provider integration and XML formatter routing.
- **Regressions:** all 87 CL10 NOT RUN rows lead the single-worker matrix;
  their final counts are {e['regressions']['prior_not_run']['counts']}.
  Every declared input is checked before admission. {summary}. Safe historical
  tests: 40 PASS; 237 tests in modules containing cleanup/termination lifecycles
  are named NOT RUN. This is a conservative module-level exclusion. Parent/child
  receipts, final hashes and historical validators are checked by the ledger.
{failures}

All existing exports remain: core 72 -> 73, own gamecore 25 -> 26, Lua 123
unchanged. The two additions are opt-in laboratory entries; the production
permission delta is the separately published `callback_reads` entry. No VP
patch is added; ordered source patch checks PASS (x86 source only, x64 source).
No original-game/Firaxis/analyst binary was read or executed, no x86 engine
was run, and frozen CL10, owner inputs, fixtures, pins and other worktrees
were not modified. Local commits only; no push/merge. Self-review is not an
independent review.

Admission: minimum admitted free commit **{g['minimum_admitted_free_commit_mb']:.2f} MiB**;
minimum observed including waits **{g['minimum_free_commit_mb']:.2f} MiB**.
**{g['wait_count']} waits / {g['recorded_wait_seconds']} seconds**. Final private E
usage **{d['task_used_gb']:.3f} GiB**; C free **{d['c_free_gb']:.2f} GiB**, E free
**{d['e_free_gb']:.2f} GiB**. One native slot, jobs ceiling 2, required 6144/8192
MiB memory and C 30/E 100 GiB disk thresholds, 60-second waits retained.

[Contract](CONTRACT.md), [core integration](core/README.md#cl11),
[case audit](cl11_probe/case.md), [opinion audit](cl11_probe/opinion.md),
[installer audit](cl11_probe/mods.md), [client trace](cl11_probe/client.md),
[complete evidence and named NOT RUN rows](../stand/evidence/cl11-case-opinion.json).

<!-- /CL11 -->

'''
    path=ROOT/'host/REPORT.md';old=path.read_text(encoding='utf-8')
    if old.startswith('# CL11\n'):old=old.split('<!-- /CL11 -->\n\n',1)[1]
    path.write_text(text+old,encoding='utf-8')
    path=ROOT/'HANDOFF.md';old=path.read_text(encoding='utf-8');title,rest=old.split('\n',1)
    assert title.startswith('# ')
    if '<!-- CL11 -->' in rest:
        start=rest.index('<!-- CL11 -->');end=rest.index('<!-- /CL11 -->',start)+len('<!-- /CL11 -->')
        rest=rest[:start]+rest[end:]
    paragraph=f'''\n<!-- CL11 -->
**CL11 (ENGINE, codex/CL11): PARTIAL.** Unicode 5.1 full case mapping **33/33 C7c**
(earliest fitting tested version, not unique binary proof); pending
`Player.GetOpinionTable` **ADMITTED**, including three accumulators and optional
callback, **0 changed raw bytes**; ModProperties SQL/schema fix **PASS**.
Final bundle `E:/civ5-cl11-20261016/host-out/cl11`; regressions **{summary}**,
former 87 NOT RUN first, one native slot. Unchanged client: M1 **707/707**, exact
P2 retained; M3 reaches T128 `TutorialEngine.lua:543 -> Game.GetTutorialLevel`
then native exit 78, **0/2 answers, 0/5 actions**, M4 NOT RUN. Client integration
remains C5f's work; its frozen CL10 bundle was untouched. [Evidence](stand/evidence/cl11-case-opinion.json),
[contract](host/core/README.md#cl11), [client boundary](host/cl11_probe/client.md).
<!-- /CL11 -->
'''
    path.write_text(title+'\n'+paragraph+'\n'+rest.lstrip('\n'),encoding='utf-8')
    assert path.read_text(encoding='utf-8').splitlines()[0]==title


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--status-only',action='store_true');args=parser.parse_args()
    evidence=cl3.read(DESTINATION) if args.status_only else assemble()
    if not args.status_only:
        text=json.dumps(evidence,indent=2,ensure_ascii=False)+'\n';assert len(text.encode())<=1048576
        DESTINATION.write_text(text,encoding='utf-8')
        write_docs(evidence)
    STATUS.write_text(status_text(evidence),encoding='utf-8')
    print(evidence['status'],evidence['regressions']['counts'],DESTINATION)


if __name__=='__main__':main()
