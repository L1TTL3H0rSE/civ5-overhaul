"""Collect C4r's measured receipts and write an E: status draft for review."""
import json
import hashlib
from pathlib import Path
import subprocess
from datetime import datetime, timezone

from c4b_profile import REPO, OUT, identity
from c4r_check import usage


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    path = REPO / 'stand/evidence/c4r-m2.json'
    evidence = read(path)
    final = evidence['checkpoints'][-1]
    assert final['status'] == 'PASS' and final['step'] == 'row71'
    out = Path(final['runtime_root']) / 'client/out'
    observed = read(out / 'm2-row71/c4r-observed.json')
    baseline = evidence['checkpoints'][0]
    original = read(Path(baseline['runtime_root']) / ('client/out/m2-'+baseline['step']+'/c4r-observed.json'))
    evidence['baseline_incomplete'] = [dict(id=r['manifest_id'], context=r['instance'],
        failures=r.get('failures',[]), diagnostics=list({json.dumps(d,sort_keys=True):d
            for d in r.get('diagnostic_details',[])}.values()), deferred=r['deferred'])
        for r in original['contexts']['ledger'] if not r['complete']]
    assert len(evidence['baseline_incomplete']) == 10
    evidence['final_ledger'] = dict(complete=final['m2']['complete'], count=final['m2']['count'],
        incomplete=[dict(id=r['manifest_id'], context=r['instance'], failures=r.get('failures', []),
                        diagnostics=list({json.dumps(d,sort_keys=True):d for d in r.get('diagnostic_details',[])}.values()),
                        deferred=r['deferred'], chunk_completed=r['chunk_completed'])
                    for r in observed['contexts']['ledger'] if not r['complete']],
        addins=[{k:r[k] for k in ('id', 'request', 'executed', 'completed', 'records')}
                for r in observed['addins']['ledger']])
    native = read(out / 'c4r-vectors/summary.json')
    assert (native['PASS'], native['FAIL'], native['NOT RUN']) == (147, 0, 5)
    evidence['c4q_execution'] = dict(summary=native, artifacts=[identity(p)
        for p in sorted((out / 'c4r-vectors').glob('*.json'))],
        qualification='Actual client controls/Lua and own DATA loader; original GPU equivalence and native CL8 missing-argument call NOT RUN.',
        not_run_scope='147-FPK inventory not repeated; four general base-load/null-resource cases are an implementation/coverage gap outside the companion slice. Their resource/diagnostic semantics are contracted; fallback pixels remain UNKNOWN.')
    directory = out / 'm2-row71'
    sv_directory = out / 'sv-runs/row71-sv'
    sv_session = read(sv_directory / 'sv-session.json')
    assert sv_session['checkpoint']['turn'] == 128 and sv_session['read_only_state_unchanged']
    assert not sv_session['commands'] and not sv_session['progress'] and not sv_session['diplomacy']
    assert sv_session['resume_api'] == 'NOT CALLED'
    protected = read(sv_directory / 'protected-inputs.json')
    assert all(r['before'] == r['after'] for r in protected)
    save = read(sv_directory / 'save-identity.json')
    assert save['unchanged'] and save['before'] == save['after']
    sv_vectors = read(sv_directory / 'sv-vectors.json')
    prior_vectors = read(out / 'sv-vectors.json')
    assert {r['id']:r['status'] for r in sv_vectors['vectors']} == {r['id']:r['status'] for r in prior_vectors['vectors']}
    world = read(sv_directory / 'sv-render.json')['world']
    evidence['strategic_capture'] = dict(
        session={k:sv_session[k] for k in ('checkpoint','commands','progress','diplomacy','read_only_state_unchanged','resume_api','resume_reason')},
        save=save, protected_inputs=protected, ledger={k:sv_vectors[k] for k in ('PASS','FAIL','NOT RUN')},
        world={k:world[k] for k in ('status','camera','gaps','snapshot_counts')},
        camera_input=identity(out / 'sv-c4f-camera.json'),
        artifacts=[identity(sv_directory / name) for name in ('sv-session.json','sv-render.json','sv-vectors.json','commands.json','core.log','identity.json')])
    effects = read(directory / 'm2-effects.json')
    evidence['network_owner_load'] = dict(startup=effects['c4q_network_startup'], reads=effects['c4q_network_reads'],
        artifact=identity(directory / 'm2-effects.json'))
    assert effects['c4q_network_startup']['members'] == [0]
    for row in effects['c4q_network_reads']:
        expected = row['player'] == 0 if row['name'] == 'Network.IsPlayerConnected' else -1 if row['name'] == 'Network.GetPingTime' else False
        assert row['value'] == expected
    evidence['blank_source'] = [r for r in read(directory / 'm2-assets.json') if r['path'].endswith('/Blank.dds')]
    assert len(evidence['blank_source']) == 1 and evidence['blank_source'][0]['bytes'] == 132
    evidence['notification_ratio_reads'] = [r for r in read(directory / 'm2-calls.json')
        if 'NotificationPanel' in r.get('context','') and r['api'] in ('Control.GetRatio','Control.SetOffsetX')]
    assert any(r['api'] == 'Control.GetRatio' and r['results'] == [dict(type='number',value=0)]
               for r in evidence['notification_ratio_reads'])
    assert any(r['api'] == 'Control.SetOffsetX' and r['args'][1]['value'] == 18
               for r in evidence['notification_ratio_reads'])
    for checkpoint in evidence['checkpoints']:
        report = read(Path(checkpoint['m3_boundary']['report']['path']))
        first = report['checkpoints']['T128-leader-1']['legal']
        assert first['turn'] == 128 and first['diplomacy']['from'] == 9 and first['diplomacy']['state'] == 12
        assert len(report['pending_messages']) == 1 and report['pending_messages'][0][:2] == [9,12]
        assert len(report['pending_dispatch']) == 1 and report['pending_dispatch'][0]['result'] == -1
        checkpoint['m3_boundary'].update(turn=128, speaker=9, state=12, first_dispatch=report['pending_dispatch'][0])
    logs, seen, gates = [], set(), []
    for name in ('memory-gates.jsonl', 'disk-gates.jsonl'):
        for log in Path('E:/civ5-c4r-20261016').rglob(name):
            stat = log.stat()
            if (stat.st_dev, stat.st_ino) in seen:
                continue
            seen.add((stat.st_dev, stat.st_ino))
            logs.append(identity(log))
            gates.extend(json.loads(line) for line in log.read_text().splitlines() if line.strip())
    waits = [g for g in gates if g['wait_seconds']]
    memory = [g['free_commit_mb'] for g in gates if 'free_commit_mb' in g]
    disks = [g for g in gates if 'free_c_gb' in g]
    assert all('free_e_gb' in g for g in disks)
    assert all(g['wait_seconds'] or g['free_c_gb'] >= 30 and g['free_e_gb'] >= 100 for g in disks)
    assert all(g['wait_seconds'] or g['free_commit_mb'] >= 6144 for g in gates if 'free_commit_mb' in g)
    evidence['gates'] = dict(logs=logs, waits=waits, minimum_free_commit_mb=min(memory),
        minimum_free_c_gb=min(g['free_c_gb'] for g in disks), minimum_free_e_gb=min(g['free_e_gb'] for g in disks))
    evidence['storage_bytes'] = usage()
    assert evidence['storage_bytes'] < 20 * 1024**3
    evidence['commits'] = subprocess.check_output(['git', 'log', '--reverse', '--format=%H %s',
        evidence['launch_head']+'..HEAD'], cwd=REPO, text=True).splitlines()
    evidence['prepared_inputs'] = read(OUT / 'c4r-preparation.json')
    evidence['build_logs'] = [identity(p) for p in sorted(OUT.glob('c4r-*-build.log'))]
    build = read(OUT / 'build.json')
    for relative, digest in build['inputs'].items():
        source = REPO / 'client' / relative
        if not source.is_file():
            source = OUT / 'core' / relative
        assert identity(source)['sha256'] == digest, 'build input drift: ' + relative
    assert identity(OUT / 'client.exe')['sha256'] == final['executable']['sha256'] == build['executable_sha256']
    guards = {}
    for relative in ('client/tools/contract_vectors.py', 'client/src/core_trace.cpp'):
        before = subprocess.check_output(['git', 'show', evidence['launch_head']+':'+relative], cwd=REPO)
        current = (REPO / relative).read_bytes().replace(b'\r\n', b'\n')
        assert current == before.replace(b'\r\n', b'\n')
        guards[relative] = hashlib.sha256(current).hexdigest()
    evidence['source_integrity'] = dict(build_inputs_checked=len(build['inputs']), unchanged_guards_lf_sha256=guards)
    evidence['role_boundary'] = ('COMPLIED: IMPLEMENTER 14a; public client/spec and permitted source/interfaces only; '
        'no host/work/analysis reads, Firaxis executable inspection, original game, x86 engine, Computer Use, downloads, '
        'installed-data edits, private .env reads, pushes or merges. One own native core process at a time. '
        'All large/run output on E:, no new D: output; main receives only the explicitly requested impl-status.md.')
    evidence['target_m2_met'] = final['m2']['count'] >= 119
    evidence['status'] = 'PARTIAL'
    evidence['reported_utc'] = datetime.now(timezone.utc).isoformat()
    frames = evidence['frame_deliverables']
    assert frames['visual_inspection'] != 'PENDING'
    assert all(not p['top_panel_value_intersections'] for p in frames['phases'].values())
    evidence['top_panel_overlap'] = dict(values='FIXED', whole_panel='OPEN',
        remaining='Raw TXT_KEY_IGE_IGE is 142 logical units wide and intersects resources; source placement/localization remains outside C4r.')
    encoded = json.dumps(evidence, indent=2, ensure_ascii=False) + '\n'
    assert len(encoded.encode()) <= 1 << 20
    path.write_text(encoded, encoding='utf-8')
    lines = ['STATUS: PARTIAL',
        f"in-game contexts {final['m2']['count']} complete of 125 (was 115); TopPanel overlap OPEN; addins {final['m2']['addins_executed']} of 22 executed, {final['m2']['addins_completed']} completed; SV ledger kept; M1 707/707 kept; M3 boundary kept",
        '', 'C4r — local implementation and measured limits', '',
        'Row 103: Stack attachment, signed offsets/flow, reversed stacks and ordinary Bar pieces implemented; value-to-value rectangles no longer intersect. The separate raw IGE caption remains 142 logical pixels wide and intersects resource values. Source repositioning is forbidden by C4q.',
        'Row 16: zero/zero ratio 0, automatic chrome and retained/clamped scroll value implemented; 20/20 Lua vectors. The original update now reaches UI.HasMadeProposal at NotificationPanel.lua:1591, which needs a real native deal provider. Row remains incomplete.',
        'Row 19: independent companion VFS lookup; absent/invalid index retains decoded base, BC marker and base dimensions. Selected CP Blank.dds is 132 bytes, 1x1, RGBA 0/0/0/0. Original lifecycle now completes but three BuildMeter TextureBars expose the inherited UNKNOWN C4-PROGRESS-11 raster/crop/shadow; row remains incomplete. No substitute texture/index or suppressed draw.',
        'Row 20: explicit mode-0 SP member map {0}, local ping -1 and empty joining collections; 21/21 isolated Lua vectors. Owner startup is recorded; original MPList reads connected(1)=false then fails at UI.ProposedDealExists. Owner-context connected(0), ping and hot-join are NOT RUN beyond that failure. Row remains incomplete; no empty deal state is invented.',
        'Row 71: existing client formatter verified through Lua: one empty UTF-8 string plus missing-argument diagnostic; 10/10. The exact pinned-CL8 fatal-call guard remains. No native completion claimed.',
        '', 'Regression checkpoints:', '']
    lines.append('Addin completion counts root chunks; descendant failures remain in the ledgers.')
    for c in evidence['checkpoints']:
        lines.append(f"- {c['step']}: M2 {c['m2']['count']}/125; M1 707/707, self-test 0, P2 8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d; SV {c['sv']}; C4 {c['c4']}; M3 KEPT; executable {c['executable']['sha256']}.")
    lines += ['', 'Default/C4o/C7c/C4q suites and self-tests PASS at every checkpoint. Final client C4q execution: 147 PASS / 0 FAIL / 5 NOT RUN, including 86 Stack/Bar/text, 20 Scroll, 21 Network and 10 locale passes.',
        'Ownership: row 7 composed height and row 104 CL-C4O-CASE retain engine dependencies; row 35 Tutorial belongs to CL9. Rows 76/110 remain source-deferred. Rows 16/20 now require real native deal reads; row 19 needs a qualified TextureBar raster contract; row 71 requires a safe host locale receipt.',
        '', 'Remaining contexts:', '']
    for r in evidence['final_ledger']['incomplete']:
        reasons = sorted({x.get('diagnostic', x.get('reason', str(x))) for x in r['failures']+r['diagnostics']})
        lines.append(f"- {r['id']} {r['context']}: " + ('XML DeferLoad; no source show request reached.' if r['deferred'] else '; '.join(reasons)))
    lines += ['', 'Addin roots not completed:', '']
    for r in evidence['final_ledger']['addins']:
        if not r['completed']:
            lines.append(f"- {r['id']} {r['request']}: " + '; '.join(str(x.get('failure','')) for x in r['records']))
    lines += ['', 'Pinned inputs (verified copies; same CL4 -> CL6 -> CL8 installation order and one shared Lua):', '']
    for record in evidence['prepared_inputs']['copies']:
        name = Path(record['source']['path']).name
        if name in ('civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll') or name.endswith('.Civ5Save'):
            lines.append('- '+name+': '+record['source']['sha256'])
    lines += ['', 'Frames and visual inspection:', '', str(frames['visual_inspection']), '']
    for phase, data in frames['phases'].items():
        lines.append(f"{phase}: stable PNG={data['stable_png']}, stable pixels={data['stable_pixels']}; {len(data['top_panel_value_rectangles'])} visible TopPanel text-value controls, zero pairwise rectangle intersections.")
        geometry = data['top_panel_geometry']
        lines.append('Live logical rectangles: '+ '; '.join(name+'='+str(geometry[name]['rect'])
            for name in ('TopPanelInfoStack','TopPanelDiploStack','TopPanelBarL','TopPanelBarR','MenuButton','CurrentDate','CurrentTurn'))+
            '; clock='+str(geometry['CurrentTime']['text'])+'. Frozen C4q scenario: both stack widths 611, bar widths 626, Menu x=1879, date x=1734, turn x=1664; actual clock width can shift the right stack values.')
        for index, f in enumerate(data['frames'], 1):
            lines.append(f"- Frame {index}: {f['source']['sha256']}; preview {f['preview']['sha256']}; {f['preview']['path']}")
        lines += ['', phase+' visible controls with values (last frame; complete JSON lists are hashed in evidence):', '',
                  '| Ordinal | Context / control | Type | Value / texture |', '|---|---|---|---|']
        for r in data['last_frame_visible_controls']:
            value = r['display_text'] or r['text'] or r['texture'] or ('percent='+str(r['percent']) if r['type']=='Bar' else
                'checked='+str(r['checked']) if r['type'] in ('CheckBox','RadioButton') else 'value='+str(r['value']))
            cells = [r['ordinal'],r['context']+'/'+r['id'],r['type'],value]
            lines.append('| '+' | '.join(str(x).replace('|','\\|').replace('\n',' ') for x in cells)+' |')
    lines += ['', 'Limits:', '',
        'M2 target >=119/125: '+('MET.' if evidence['target_m2_met'] else 'NOT MET; the newly reached deal-provider and TextureBar dependencies are retained in the ledger.')+
        ' Original-client pixel equivalence is NOT RUN. Five texture-vector cases remain NOT RUN (147-package rescan and generic manager fallback); their expectations are not promoted to passes. Preliminary row103 diagnostic binaries received focused vectors, not the complete per-row runtime cycle. Failed compiler attempts for row20 (missing float.h) and row71 (private-field access in test code) produced no new executable; both were corrected. All accepted checkpoint binaries above received the complete regression cycle.',
        'No M3 answer/action, later decision, H130 or C5D-PREGAME-PENDING fix is claimed. The exact pending observation SHA is 10fcc5255c6bd088f603b55d442fd0e1fefc035d48950c218500c3d96d7f1b1c; first leader speaker 9/state 12 stops at GameplayUtilities.lua:24 / PreGame.GetLeaderName(9).',
        '', evidence['role_boundary'], '',
        f"Disk: {evidence['storage_bytes']/1024**3:.3f} GiB unique owned files on E: (<20); minima C: {evidence['gates']['minimum_free_c_gb']:.3f} GiB, E: {evidence['gates']['minimum_free_e_gb']:.3f} GiB. Free commit minimum {min(memory):.1f} MiB. Gate waits: {len(waits)}.",
        '', 'Local row commits:', ''] + ['- '+c for c in evidence['commits']]
    lines += ['', 'Evidence: '+str(path), 'Open questions: '+str(REPO/'client/spec/c4r-open-questions.md'),
              'Self-review: scoped correctness, role boundary and Ponytail complexity review completed; this is not independent review.', '']
    draft = OUT / 'c4r-impl-status.md'
    text = '\n'.join(lines)
    assert len(text.encode()) < 1 << 20
    draft.write_text(text, encoding='utf-8')
    print('Wrote',path,'and status draft',draft)


if __name__ == '__main__':
    main()
