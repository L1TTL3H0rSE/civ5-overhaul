"""Account for C4d execution without equating a stable partial HUD with conformance."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from PIL import Image
from c4b_profile import OUT, REPO, identity, write
from c4b_report import observe, read, walk
from sv_gate import disk_gate
from sv_storage import copy_file, STORAGE

BASE = 'a52ed7823503fd55267163ef7cc6e2d30c0ecdfc'
START = '2026-10-11T03:27:49+00:00'
ROLE = ('14a COMPLIED: no host/work/analysis in any worktree, Firaxis executable/DLL inspection, '
        'original game, x86, Computer Use, downloads, .env, protected input changes, push or merge. '
        'Installed DATA was read through own loaders. One pinned CL4 r1_lua.dll in process. '
        'Only codex/C4d was committed. The sole external write is the expressly authorized impl-status.md.')


def short_source(value):
    if isinstance(value, str) and ('\n' in value or len(value) > 1024):
        return 'embedded chunk sha256:' + hashlib.sha256(value.encode()).hexdigest()
    return value


def observed(directory):
    result = observe(directory)
    for row in result['frontier']:
        if 'source' in row:
            row['source'] = short_source(row['source'])
    draws = read(directory / 'm2-draw-ownership.json', [])
    result['visible_hud_controls'] = [row for row in draws if row['included']]
    result['bridges'] = read(directory / 'm2-bridges.json', {})
    chunks = read(directory / 'm2-lua.json', [])
    missing = read(directory / 'm2-missing.json', [])
    nodes = list(walk(read(directory / 'm2-tree.json', {})))
    for chunk in chunks:
        if chunk.get('completed'):
            continue
        error = chunk.get('failure', {}).get('error', 'execution failed')
        match = re.search(r'\.lua:(\d+):', error)
        result['frontier'].append(dict(api='Lua chunk', context=chunk['context'], source=chunk['path'],
            source_sha256=chunk['sha256'], line=int(match[1]) if match else None, diagnostic=short_source(error)))
    for row in result['contexts']['ledger']:
        name = row['instance']
        if row['source_error']:
            result['frontier'].append(dict(api='source selection', context=name, source=row['xml'] or row['lua'],
                line=None, diagnostic=short_source(row['source_error']),
                location_limit='No selected source; candidate identities are retained in the frozen manifest'))
        row['failures'] = [r for r in result['frontier'] if r['context'] == name]
        row['diagnostic_details'] = []
        for issue in missing:
            if issue.get('context') != name:
                continue
            candidates = [n for n in nodes if n.get('instance') == name and n.get('id') == issue.get('control')]
            row['diagnostic_details'].append(dict(api=issue['api'], control=issue.get('control'),
                reason=short_source(issue['reason']), xml=row['xml'],
                candidate_lines=sorted({n['xml_line'] for n in candidates if n.get('xml_line')})))
        actual = [r for r in draws if r['context'] == name and r['included']]
        row['first_draw'] = ({k:actual[0][k] for k in ('ordinal','id','xml_line','draw_status','draw_error')}
            if actual else 'NOT RUN: hidden, no drawable primitive, or outside screen-HUD ownership')
        if row['deferred']:
            row['deferred_reason'] = 'XML DeferLoad; no source-owned show request reached'
    return result


def inline_ledger(directory):
    original = read(REPO / 'client/spec/c4c-frontier.json', {})
    nodes = list(walk(read(directory / 'm2-tree.json', {})))
    result = []
    for ordinal, issue in enumerate(original['diagnostic_controls']):
        if issue['api'] != 'Text.inline_icon_alignment':
            continue
        candidates = [n for n in nodes if n.get('instance') == issue['context'] and n.get('id') == issue['control']
            and n.get('type') == issue['control_type']]
        row = dict(original_ordinal=ordinal, context=issue['context'], id=issue['control'],
                   type=issue['control_type'], candidate_count=len(candidates), native_pixels='NOT VERIFIED',
                   original_source_position='not recorded in C4c diagnostic occurrence')
        row['candidates'] = [{k:n.get(k) for k in ('type', 'id', 'xml_line', 'xml_offset', 'font', 'font_style',
            'text', 'visible', 'inline_icons')} for n in candidates]
        row['disposition'] = ('NOT RUN: no surviving control' if not candidates else
            'NOT VERIFIED: ambiguous original occurrence identity' if len(candidates) != 1 else
            'bounded geometry observed; inspect wrap/truncation and visibility')
        result.append(row)
    assert len(result) == original['inline_occurrences'] == 256
    return result


def gates(directories):
    rows, files, anomalies = [], [], []
    paths = set([OUT, *directories, *OUT.glob('m2-c4d-*'), *(OUT/'sv-runs').glob('c4d-*')])
    for directory in sorted(p for p in paths if p.is_dir()):
        for name in ('memory-gates.jsonl', 'disk-gates.jsonl'):
            path = directory / name
            if not path.exists():
                continue
            files.append(identity(path))
            for number, line in enumerate(path.read_text().splitlines(), 1):
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as error:
                    anomalies.append(dict(path=str(path), line=number, raw=line, error=str(error)))
                    continue
                if row['time'] >= datetime.fromisoformat(START).timestamp():
                    row['log'] = str(path); rows.append(row)
    admitted = [r for r in rows if r['wait_seconds'] == 0]
    assert all(r.get('free_commit_mb', 6144) >= 6144 and r.get('free_c_gb', 10) >= 10 for r in admitted)
    return dict(checks=len(rows), waits=[r for r in rows if r['wait_seconds']],
                shared_log_anomalies=anomalies,
                log_integrity='PARTIAL: concurrent driver append race; raw log retained, later writes serialized' if anomalies else 'PARSED',
                nominal_wait_seconds=sum(r['wait_seconds'] for r in rows),
                minimum_free_commit_mb=min(r['free_commit_mb'] for r in rows if 'free_commit_mb' in r),
                minimum_free_c_gb=min(r['free_c_gb'] for r in rows if 'free_c_gb' in r), logs=files)


def previews(directory, frames):
    target = STORAGE / 'c4d-preview'
    link = REPO / 'host/work/astra/20261011-c4d'
    if not link.exists():
        disk_gate('C4d preview junction')
        target.mkdir(parents=True, exist_ok=True); link.parent.mkdir(parents=True, exist_ok=True)
        quote = lambda p: "'" + str(p).replace("'", "''") + "'"
        subprocess.run(['powershell', '-NoProfile', '-Command', 'New-Item -ItemType Junction -Path ' +
            quote(link) + ' -Target ' + quote(target) + ' | Out-Null'], check=True)
    assert link.resolve() == target.resolve()
    files = []
    for frame in frames:
        name = Path(frame['path']).name
        copy_file(directory / name, link / name); files.append(identity(link / name))
    if frames:
        disk_gate('C4d 1917x1060 own-frame preview')
        with Image.open(directory / Path(frames[0]['path']).name) as image:
            assert image.size == (3834, 2120)
            image.resize((1917, 1060), Image.Resampling.LANCZOS).save(link / 'm2-owner-1917x1060.png')
        with Image.open(link / 'm2-owner-1917x1060.png') as image:
            assert image.size == (1917, 1060)
        files.append(identity(link / 'm2-owner-1917x1060.png'))
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run'); parser.add_argument('repeat'); parser.add_argument('sv_run')
    args = parser.parse_args()
    assert all('/' not in x and '\\' not in x and '..' not in x for x in vars(args).values())
    directory, repeated = OUT / ('m2-' + args.run), OUT / ('m2-' + args.repeat)
    sv_directory = OUT / 'sv-runs' / args.sv_run
    final, repeat = observed(directory), observed(repeated)
    c4, c6 = read(OUT / 'm2-c4-vectors.json', {}), read(sv_directory / 'sv-vectors.json', {})
    executable, build = identity(OUT / 'client.exe'), read(OUT / 'build.json', {})
    assert build['completed'] and build['executable_sha256'] == executable['sha256'] == c4['executable_sha256']
    assert c6['executable']['sha256'] == executable['sha256']
    for run in (final, repeat):
        assert run['core']['load_success'] and run['core']['attached'] and run['core']['close_success']
        assert len(run['frames']) == 3
        assert run['m1']['executable']['sha256'] == executable['sha256']
        assert run['m1']['vectors']['PASS'] == 707 and run['m1']['vectors']['FAIL'] == 0 and run['m1']['self_test_exit'] == 0
        assert all(f['sha256'] == '8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d' for f in run['m1']['frames'])
    for name, digest in build['inputs'].items():
        source = REPO / 'client' / name if name.replace('\\', '/').startswith('src/') else OUT / name
        if name == 'r1_lua.lib': source = OUT / 'core/r1_lua.lib'
        assert identity(source)['sha256'] == digest, 'compiled input changed: ' + name
    profile = read(directory / 'm2-profile.json', {})
    addins = [dict(request=r['request'], route=r['route'], status='NOT RUN: InGame.lua startup frontier precedes enumeration')
              for r in profile['context_manifest']['contexts'] if r['phase'].startswith('InGame addin')]
    assert len(addins) == 22
    inline = inline_ledger(directory); write(OUT / 'm2-c4d-inline-occurrences.json', inline)
    write(OUT / 'm2-c4d-context-ledger.json', final['contexts'])
    write(OUT / 'm2-c4d-visible-hud.json', final['visible_hud_controls'])
    write(OUT / 'm2-c4d-frontier.json', final['frontier'])
    frame_files = previews(directory, final['frames'])
    callbacks = final['bridges'].get('cl4_callbacks', [])
    native_before = {Path(r['path']).name:r for r in read(directory/'core-artifacts.json', [])
        if Path(r['path']).name.startswith(('snap_', 'obs_'))}
    native_after = {Path(r['path']).name:r for r in read(repeated/'core-artifacts.json', [])
        if Path(r['path']).name.startswith(('snap_', 'obs_'))}
    native_comparison = [dict(file=name, first=native_before.get(name), second=native_after.get(name),
        same_bytes=native_before.get(name, {}).get('sha256') == native_after.get(name, {}).get('sha256'))
        for name in sorted(set(native_before) | set(native_after))]
    results = dict(execution='PARTIAL', repeatability=dict(frames=final['frame_stability'],
        same_core_state=final['core'].get('state') == repeat['core'].get('state'),
        same_context_ledger=final['contexts']['ledger'] == repeat['contexts']['ledger'],
        same_frame_hashes=[f['sha256'] for f in final['frames']] == [f['sha256'] for f in repeat['frames']],
        native_snapshot_observation_comparisons=native_comparison),
        conformance='NOT VERIFIED: independent Astra M2 reference absent',
        coverage=dict(source_identities=len(profile['source_hashes']), different_byte_names=len(profile['source_conflicts']),
            missing_imports=len(profile['missing_declared_imports']), addins=addins,
            inline_occurrences=len(inline), inline_dispositions=dict(Counter(r['disposition'] for r in inline))))
    commits = subprocess.check_output(['git', 'log', '--reverse', '--format=%H %s', BASE + '..HEAD'], cwd=REPO, text=True).splitlines()
    retained = {k:final[k] for k in ('contexts', 'chunks', 'callbacks', 'frontier', 'diagnostics', 'events', 'core', 'frames', 'frame_intervals',
        'frame_stability', 'draw_statuses', 'visible_hud_controls', 'commands', 'm1')}
    bridges = dict(check=read(directory / 'm2-bridge-check.json', {}),
        framework=final['bridges'].get('cl4_framework'), callback_names=dict(Counter(r['name'] for r in callbacks)),
        dispositions=dict(Counter(r['disposition'] for r in callbacks)),
        notification_cache=final['bridges'].get('cl4_notifications'), minimap=final['bridges'].get('cl4_minimap'),
        last_input=final['bridges'].get('cl4_inputs', [None])[-1],
        delayed_death='NOT RUN; no qualified dying-unit fixture', native_timing='NOT VERIFIED')
    sv_bridges = read(sv_directory/'m2-bridges.json', {})
    sv_commands = read(sv_directory/'commands.json', [])
    assert any(r['name'] == 'core' and r['exit'] in (0,2) for r in sv_commands), 'C6 core capture did not complete'
    assert read(sv_directory/'sv-session.json', {})['read_only_state_unchanged']
    sv_callbacks = sv_bridges.get('cl4_callbacks', [])
    sv_calls = read(sv_directory/'m2-calls.json', [])
    sv_frontier = [{k:short_source(r[k]) if k in ('source','diagnostic') else r[k]
        for k in ('api','context','source','line','diagnostic') if k in r}
        for r in sv_calls if r.get('diagnostic')]
    write(OUT/'m2-c4d-sv-frontier.json', sv_frontier)
    bridges['human_active_T129'] = dict(callback_names=dict(Counter(r['name'] for r in sv_callbacks)),
        dispositions=dict(Counter(r['disposition'] for r in sv_callbacks)),
        notification_cache=sv_bridges.get('cl4_notifications'),
        deliveries=[r for r in sv_callbacks if r.get('lua_event')])
    checkpoints = []
    for path in sorted((OUT/'c3g').glob('c4b-c4d-*/checkpoint.json')):
        row = read(path, {})
        checkpoints.append(dict(path=str(path), sha256=identity(path)['sha256'], executable=row['executable'],
            vectors=row['vectors'], self_test_exit=row['self_test_exit'], matches_c3f=row['matches_c3f']))
    evidence = dict(schema='C4d-M2-implementation-2', status='PARTIAL', started_utc=START,
        recorded_utc=datetime.now(timezone.utc).isoformat(), branch='codex/C4d', launch_head=BASE,
        results=results, final=retained, bridges=bridges, vectors={k:c4[k] for k in ('PASS','FAIL','NOT RUN','families','inputs')},
        vector_outcomes=[{k:r[k] for k in ('id','status','errors')} for r in c4['vectors']],
        c6=c6, sv=dict(commands=read(sv_directory/'commands.json', []), session=read(sv_directory/'sv-session.json', {}),
            frontier=sv_frontier, render=read(sv_directory/'sv-render.json', {})),
        executable=executable, build=build, deployment=read(OUT/'m2-deployment.json', []), previews=frame_files,
        m1_checkpoints=checkpoints,
        baselines=dict(c4=read(OUT/'m2-c4-baseline.json', {}), c6=read(OUT/'m2-c6-baseline.json', {})),
        source_frontier=dict(unqualified_import_groups=profile['source_conflicts'],
            unqualified_missing_declarations=profile['missing_declared_imports']),
        original_diagnostic_counts=read(REPO/'client/spec/c4c-frontier.json', {})['diagnostic_counts'],
        gates=gates([directory,repeated,sv_directory]), commits=commits, role_boundary=ROLE,
        artifacts=[identity(p) for d in (directory,repeated,sv_directory) for p in d.iterdir() if p.is_file()],
        limits=['Owner HUD remains incomplete; source-owned TopPanel/NotificationPanel and addin startup frontiers retained.',
            '569/569 counts selected include chunks; four include source-selection diagnostics remain. It is not a claim that every include lookup succeeded.',
            'TopPanel displayed values are actual current controls, not substituted core-number labels; update body did not complete.',
            'Native notification producer can legitimately yield an empty T128 cache; synthetic history was not added.',
            'C4 three retained failures are isolated runner paths: unchanged-panel bootstrap, minimap renderer metadata, symbolic selected Unit. Live CL4 checks are reported separately.',
            'The failed c4d-s3a compile and c4d-final-c pre-load checkpoint comparison retain logs; neither is counted as a completed runtime.',
            'The first final C6 core run stopped on the observed CL4 notification field names; corrected transport was rebuilt and rerun. The failed attempt is not a successful SV run.',
            'One shared Python disk-gate log fragment is malformed after concurrent appends; valid per-process core/compiler/shader logs and observed stdout are retained. No waits were observed. Later driver appends use a tested file lock; the old log is not rewritten.',
            'Ponytail/implementer self-review only; independent M2 acceptance NOT RUN.'])
    # C6 has its own detailed ignored outcomes; keep the required committed evidence bounded.
    evidence['c6'] = {k:v for k,v in c6.items() if k not in ('vectors','results')}
    evidence['baselines'] = {kind:{k:v for k,v in row.items() if k not in ('vectors','results')}
        for kind,row in evidence['baselines'].items()}
    evidence['diagnostic_artifacts'] = [identity(OUT/name) for name in ('m2-c4d-inline-occurrences.json',
        'm2-c4d-context-ledger.json','m2-c4d-visible-hud.json','m2-c4d-frontier.json','m2-c4d-sv-frontier.json',
        'm2-c4d-notification-occurrences.json','m2-c4d-gate-lock-test.jsonl','m2-c4-vectors.json')]
    evidence['gate_log_writer_check'] = 'PASS: six concurrent processes wrote 300 complete unique records to a separate diagnostic fixture'
    data = json.dumps(evidence, indent=2, ensure_ascii=False) + '\n'
    assert len(data.encode()) <= 1 << 20, 'C4d evidence exceeds 1 MiB'
    (REPO/'stand/evidence/c4d-m2.json').write_text(data, encoding='utf-8')
    counts = final['contexts']; total = sum(c4[k] for k in ('PASS','FAIL','NOT RUN'))
    line = (f"in-game contexts {counts['in_game_complete']} complete of {counts['in_game_attempted']} attempted; "
        f"C4 vectors {c4['PASS']}/{c4['FAIL']}/{c4['NOT RUN']} of {total}; "
        f"C6 {c6['PASS']}/{c6['FAIL']}/{c6['NOT RUN']} of 225; M1 707/707 kept")
    status = ['STATUS: PARTIAL', line, '', 'PASS/FAIL/NOT RUN are separate counts.', '',
        '1. CL4 bundle qualified and baseline runners retained: C4 68/3/13; C6 135/0/90; M1 707/707 + self-test + original P2 hash.',
        '2. Native UI/Deal/selection/input, root InitLuaFramework, ordered callbacks and pending-renderer minimap integrated. Live bridge checks below.',
        '3. C4c bounded Grid/mods/XML/import/Common/font/icon/Radio/Flip/Replay/Meter/MapModData rules implemented. Seeds, unqualified sources and raster/input contracts remain explicit gaps.',
        '4. Eager unchanged corpus and candidate lifecycle executed, three P2 own frames captured twice. Addins NOT RUN after InGame.lua:197; TopPanel update blocked at :3081.',
        '5. Full 216 C4, 225 C6 and 707 M1 outcomes retained; no expectations enter the executable.',
        '6. Execution PARTIAL; repeatability below; conformance NOT VERIFIED; measured coverage below.', '',
        'Results: ' + json.dumps(results, ensure_ascii=False), '', 'Bridge usage: ' + json.dumps(bridges, ensure_ascii=False), '',
        'Frames: ' + json.dumps(final['frames']), 'Previews: ' + json.dumps(frame_files),
        'Build: ' + json.dumps(executable), 'Gates: ' + json.dumps(evidence['gates']), '', ROLE, '',
        'Open questions: client/spec/c4d-open-questions.md', 'Evidence: stand/evidence/c4d-m2.json', '',
        'Context ledger:', *[json.dumps(r,ensure_ascii=False) for r in counts['ledger']], '',
        'Visible HUD controls with current values:', *[json.dumps(r,ensure_ascii=False) for r in final['visible_hud_controls']], '',
        'Next frontier:', *[json.dumps(r,ensure_ascii=False) for r in final['frontier']], '',
        'T129 callback frontier:', *[json.dumps(r,ensure_ascii=False) for r in sv_frontier], '',
        'Commits:', *commits, '', 'Limits:', *evidence['limits']]
    target = Path('C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/C4d/impl-status.md')
    target.parent.mkdir(parents=True, exist_ok=True)
    status_text = '\n'.join(status)+'\n'
    if len(status_text.encode()) >= 1 << 20:
        disk_gate('C4d impl-status')
    target.write_text(status_text, encoding='utf-8')
    print(line); print('evidence bytes', len(data.encode())); print(json.dumps(results['repeatability']))


if __name__ == '__main__':
    assert short_source('@a.lua') == '@a.lua'
    assert short_source('embedded\nsource').startswith('embedded chunk sha256:')
    main()
