"""Assemble C4h's fixed-envelope evidence and status from actual retained runs."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess

from PIL import Image
from c4b_profile import OUT, REPO, identity
from c4b_report import read
from c4f_report import pixels, session
from c4h_observe import summarize
from sv_gate import disk_gate

BASE = '189daa20bbb824b91a8b4d68e116943c16d829d0'
START = '2026-10-11T14:16:41+00:00'
STORAGE = Path('D:/civ5-c4h-20261011')
ROLE = ('14a COMPLIED: no host/work/analysis in any worktree; no Firaxis DLL/EXE inspection or original game launch; '
        'no x86 engine, Computer Use, .env reads, downloads, installed game/mod/save changes, fixture/pin/reference changes, '
        'host implementation/client-bevy/vp-src edits, push or merge. Game DATA used through own loaders. '
        'One exact CL5 r1_lua.dll per process. Work and local commits only in civ5-c4h on codex/C4h; '
        'the main-worktree impl-status.md is the sole explicitly requested external write.')
AREAS = [
    ('Registration/runtime/framework', 'C4-SURFACE; C2-ENV; C4-RENDERAPI-13..16; C4-PROFILE-04..07', '6fa79f5', 'Complete hashed surface registration, concrete receiver exposure, runtime helpers and actual CL4 context-framework listener completion.'),
    ('Events and addin lifecycle', 'C4-SIGNALS; C4-LOAD; C4-PROFILE; C4-SOURCES', '0b204f5', 'Fixed Events operation sets and producer conversions, context-owned subscriptions, exact declared addin roots and separate source/init/callback/update/shutdown journals; missing GameEvents hooks refuse.'),
    ('Control identity/lookup/ownership', 'C4-HANDLES; C4-NATIVEUI-01..03; C4-CONTROL; C2-INSTANCE', 'a793671', 'Stable live/dead control identity, typed inheritance, context and child lookup, owner-aware release/reparent and zero-based named-context traversal.'),
    ('Size/text/replay/motion', 'C4-HANDLES; C4-MOTION; C4-ANIMATION; C2-LAYOUT/TEXT', 'a158428', 'Qualified text/layout sizing, concrete grid/bar getters, replay collections and slide/alpha/scroll/flip state; unresolved renderer branches remain errors.'),
    ('UI state/selection/portraits', 'C4-NATIVEUI; C4-STATE; CL4; CL5 exact shared commands', '1ea0b43', 'Shared CL5 selection/UI/timer readback, real Unit/City/scratch checks, exact research/production/policy/notification/cycle adapters and guarded T129 continuation; portrait overrides stay named gaps.'),
    ('Locale/database values', 'C4-UNICODE; C2-LOCALE; C4-DATA; retained query boundary', '9bf5bbf', 'UTF-8 character counts, Locale and retained database values; fatal real CL5 turn-date transform isolated and replaced only by an explicit error boundary for captures.'),
    ('Options/PreGame/session', 'C4-SETTINGS; C4-PROTOCOLS; C4-SESSION; C4-OPTIONS', 'f154285', 'Options cache/current access and bounded apply vectors, complete PreGame registration and session namespace shapes; absent loaded core interfaces never fall back to cold-menu values.'),
    ('World/overlays/minimap/C6', 'C4-RENDERAPI; C4-CALLBACKS; C4-NATIVEUI-16/19; C6', '64d8837', 'Existing C6 integration, shared ArtInfo identity, overlay mode/legend contracts and explicit unwired world/minimap/resource boundaries.'),
    ('Yield/pointer/plot help', 'C4-SIGNALS; C4-NATIVEUI-14; C4-CALLBACKS; C6 input', '960cf05', 'Yield producer tuples and retained consumer requests, pointer/modifier/focus state and source-owned help lifecycle; missing native picking/projection stays unsupported.'),
    ('Application/files/audio/diagnostics', 'C4-PROTOCOLS; C4-NATIVEUI-25..27; retained UserData/HTTP objects', '758ca24', 'Retained UserData/query/HTTP objects, ordered file/category plans, profiler/application and audio contracts; absent persistence/platform/output providers report named failures.'),
]


def counts(doc):
    return {k: doc[k] for k in ('PASS', 'FAIL', 'NOT RUN') if k in doc}


def phase_counts(phases):
    return {k: dict(executed=len(v), completed=sum(r.get('completed', False) for r in v)
                   if any('completed' in r for r in v) else None) for k, v in phases.items()}


def ui_state(ui):
    result = {k: ui.get(k) for k in ('selection', 'diplomacy')}
    native = ui.get('native', {})
    result['native'] = {k: native.get(k) for k in ('turn', 'player', 'research_queue', 'free_techs',
        'blocking_notification', 'blocking_type', 'unit_cycle', 'cities', 'policies', 'branches')}
    result['undismissed_notifications'] = [r for r in native.get('notifications', []) if not r['dismissed']]
    return result


def command_report(directory):
    path = directory / 'm2-cl5-command-check.json'
    result = read(path, {})
    for row in result.get('attempts', []):
        for key in ('before_ui', 'after_ui'):
            if key in row:
                row[key] = ui_state(row[key])
        command = row.get('command', {})
        legal = command.get('after_legal', {})
        if legal:
            command['after_legal'] = {k: legal.get(k) for k in ('phase', 'turn', 'player', 'next_sequence')}
            command['after_legal']['command_count'] = len(legal.get('commands', []))
    if path.exists():
        result['full_artifact'] = identity(path)
    return result


def session_details(directory):
    result = session(directory)
    raw = read(directory / 'sv-session.json', {})
    result.update({k: raw[k] for k in ('resume_api', 'mandatory_resume_command') if k in raw})
    reply = result.get('resume_reply', {})
    if reply:
        result['resume_reply'] = {k: reply[k] for k in ('status', 'turn', 'active_player', 'blocking_type', 'decision_kind', 'error', 'snapshot') if k in reply}
    return result


def compact(run):
    result = {k: run[k] for k in ('directory', 'core', 'frames', 'frame_stability', 'frame_intervals',
        'legacy_c4f_counts', 'visible_hud_controls', 'draw_statuses', 'callback_counts', 'native_callback_names', 'artifacts')}
    result['contexts'] = {k: v for k, v in run['contexts'].items() if k != 'ledger'}
    keys = ('manifest_id', 'manifest_route', 'instance', 'source_status', 'xml', 'lua', 'xml_sha256', 'lua_sha256',
            'complete', 'capture_complete', 'chunk_completed', 'include_failures', 'callback_failures', 'source_error')
    result['contexts']['ledger'] = [dict({k: r[k] for k in keys if k in r}, phases=phase_counts(r['phases']))
                                  for r in run['contexts']['ledger']]
    result['addins'] = {k: v for k, v in run['addins'].items() if k != 'ledger'}
    result['addins']['ledger'] = [dict({k: v for k, v in r.items() if k != 'lifecycles'},
        lifecycles=[dict(context=x['context'], phases=phase_counts(x['phases'])) for x in r['lifecycles']])
        for r in run['addins']['ledger']]
    unique = {}
    for r in run['failures']:
        key = (r.get('api'), r.get('source'), r.get('line'), r.get('diagnostic'))
        if key not in unique:
            unique[key] = dict(r, occurrences=0)
        unique[key]['occurrences'] += 1
    result['failures'] = list(unique.values())
    result['phase_meaning'] = run['phases_meaning']
    sources = {}
    for row in run['source_execution']:
        source = row.get('source', '')
        value = sources.setdefault(source, dict(source=source, executed=0, completed=0))
        value['executed'] += 1; value['completed'] += bool(row.get('completed'))
    result['source_execution'] = list(sources.values())
    result['per_source_phase_records'] = 'Full context/source records retained in the hashed m2-execution.jsonl; compact counts do not replace that journal.'
    result['cl5_timer'] = run['cl5_timer']
    result['cl5_ui'] = ui_state(run.get('cl5_ui') or {})
    directory = Path(run['directory'])
    effects = read(directory / 'm2-effects.json', {})
    result['native_notification_cache'] = effects.get('cl4_notifications')
    result['selected_object_checks'] = effects.get('cl4_bridge_check')
    result['framework'] = dict(registrations=len(effects.get('framework_registrations', [])),
        completed=sum(r['completed'] for r in effects.get('framework_registrations', [])))
    result['required_hud'] = {}
    for name in ('TopPanel', 'NotificationPanel', 'UnitPanel', 'MiniMapPanel'):
        contexts = [r for r in result['contexts']['ledger'] if r['instance'].endswith('/' + name)]
        visible = [r for r in run['visible_hud_controls'] if r['context'].endswith('/' + name)]
        result['required_hud'][name] = dict(contexts=[dict(instance=r['instance'], complete=r['complete'],
            chunk_completed=r.get('chunk_completed')) for r in contexts], visible_controls=len(visible),
            labels=[dict(id=r['id'], value=r['text'], draw_status=r['draw_status']) for r in visible if r.get('text') is not None],
            content='NOT VERIFIED; independent core readback does not validate displayed labels' if visible else
                    'NOT RUN: no visible panel content in the draw ownership list')
    result['required_hud']['date'] = run['core'].get('hud_date_status')
    result['required_hud']['minimap_texture_and_legend'] = 'NOT RUN: native minimap callback has no texture handle; drawing the XML MiniMapImage is not a completed broadcast or legend'
    result['visible_control_list_basis'] = 'Visible node plus draw ownership inclusion; FAILED draws and clipping remain explicit. DRAWN is not a claim of readable text.'
    return result


def manifest_diagnosis(runs):
    manifest = read(REPO / 'client/spec/m2-ui-surface.json', {})
    entries = {}
    for part in manifest['parts']['native_entries']:
        path = REPO / 'client/spec' / part['path']
        assert identity(path)['sha256'] == part['sha256']
        entries.update({row['id']: row for row in read(path, {})['rows']})
    assert len(entries) == manifest['counts']['logical_entries'] == 1458
    rows = []
    for api in sorted({f['api'] for run in runs for f in run['failures']}):
        names = [name for name in (api, 'Globals.' + api) if name in entries]
        if api.startswith('Events.') and api.rsplit('.', 1)[0] in entries:
            names = [api.rsplit('.', 1)[0]]
        if api.startswith('GameEvents.'):
            names = ['GameEvents.*']
        candidates = [name for name in entries if api.startswith('Control.') and name.endswith('.' + api.split('.', 1)[1])]
        rows.append(dict(api=api, exact_entries=[dict(id=name,
            rule=entries[name].get('rule_id'), dependency=entries[name].get('provider_dependency')) for name in names],
            receiver_candidates=candidates,
            classification='registered native entry; invocation/provider failed' if names else
            'concrete receiver required; candidate names alone do not qualify a receiver' if candidates else
            'framework/source diagnostic or injected namespace; not a newly invented native frontier',
            observed=sum(f['occurrences'] for run in runs for f in run['failures'] if f['api'] == api)))
    return dict(manifest=identity(REPO / 'client/spec/m2-ui-surface.json'), entries_checked=len(entries), rows=rows)


def gates(directories):
    rows, logs = [], []
    since = datetime.fromisoformat(START).timestamp()
    seen = set()
    for directory in [OUT, *directories]:
        for name in ('memory-gates.jsonl', 'disk-gates.jsonl', 'c4h-disk-gates.jsonl'):
            path = (directory / name).resolve()
            if not path.exists() or path in seen:
                continue
            seen.add(path); logs.append(identity(path))
            for line in path.read_text().splitlines():
                row = json.loads(line)
                if row['time'] >= since:
                    rows.append(dict(row, log=str(path)))
    admitted = [r for r in rows if not r['wait_seconds']]
    assert all(r.get('free_commit_mb', 6144) >= 6144 and r.get('free_c_gb', 10) >= 10 and r.get('free_d_gb', 60) >= 60 for r in admitted)
    return dict(records=len(rows), waits=[r for r in rows if r['wait_seconds']],
        nominal_wait_seconds=sum(r['wait_seconds'] for r in rows), logs=logs,
        minima={key: min(r[key] for r in rows if key in r) for key in ('free_commit_mb', 'free_c_gb', 'free_d_gb')},
        admitted_minima={key: min(r[key] for r in admitted if key in r) for key in ('free_commit_mb', 'free_c_gb', 'free_d_gb')})


def previews(runs):
    target = STORAGE / 'previews'
    link = REPO / 'host/work/astra/20261011-c4h'
    if not link.exists():
        disk_gate('C4h preview junction')
        target.mkdir(parents=True, exist_ok=True); link.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['powershell', '-NoProfile', '-Command',
            "New-Item -ItemType Junction -Path '" + str(link) + "' -Target '" + str(target) + "' | Out-Null"], check=True)
    assert link.resolve() == target.resolve()
    records = []
    for label, run in runs.items():
        disk_gate('C4h preview ' + label)
        source = Path(run['directory']) / Path(run['frames'][0]['path']).name
        path = link / (label + '-1917x1060.png')
        with Image.open(source) as frame:
            assert frame.size == (3834, 2120)
            frame.resize((1917, 1060), Image.Resampling.LANCZOS).save(path)
        records.append(dict(identity(path), source=identity(source), size=[1917, 1060]))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('final', 'repeat', 't129', 'sv', 'commands'):
        parser.add_argument(name)
    args = parser.parse_args()
    assert all(x.replace('-', '').isalnum() for x in vars(args).values())
    dirs = [OUT / ('m2-' + x) for x in (args.final, args.repeat, args.t129)]
    full = [summarize(d) for d in dirs]
    runs = [compact(r) for r in full]
    baseline_dir = OUT / 'm2-c4h-baseline4'
    baseline = compact(summarize(baseline_dir))
    diagnosis = manifest_diagnosis([baseline, runs[0], runs[2]])
    baseline['failures_by_api'] = {api: sum(r['occurrences'] for r in baseline['failures'] if r['api'] == api)
                                   for api in {r['api'] for r in baseline['failures']}}
    for key in ('failures', 'source_execution', 'visible_hud_controls'):
        baseline.pop(key)
    exe = identity(OUT / 'client.exe'); c4 = read(OUT / 'm2-c4-vectors.json', {})
    sv_dir = OUT / 'sv-runs' / args.sv; c6 = read(sv_dir / 'sv-vectors.json', {})
    sv_renderer = read(sv_dir / 'sv-render.json', {})
    sv_renderer['world']['draw_count'] = len(sv_renderer['world'].pop('draws'))
    sv_renderer['full_artifact'] = identity(sv_dir / 'sv-render.json')
    assert sum(counts(c4).values()) == 1765 and len(c4['families']) == 65 and c4['executable_sha256'] == exe['sha256']
    assert sum(counts(c6).values()) == 1068
    for d, run in zip(dirs, runs):
        m1 = read(d / 'm1.json', {})
        assert m1['executable']['sha256'] == exe['sha256'] and m1['vectors']['PASS'] == 707 and m1['self_test_exit'] == 0
        assert all(f['sha256'] == '8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d' for f in m1['frames'])
        assert run['core']['load_success'] and run['core']['attached'] and run['core']['close_success']
        assert len(run['contexts']['ledger']) == 125 and len(run['addins']['ledger']) == 22 and len(run['frames']) == 3
    repeat = dict(contexts_equal=runs[0]['contexts'] == runs[1]['contexts'],
        addin_execution_equal=[(r['id'], r['executed'], r['completed']) for r in runs[0]['addins']['ledger']] ==
                             [(r['id'], r['executed'], r['completed']) for r in runs[1]['addins']['ledger']],
        core_values_equal=runs[0]['core']['state'] == runs[1]['core']['state'],
        rgba=[pixels(dirs[0] / Path(a['path']).name, dirs[1] / Path(b['path']).name)
              for a, b in zip(runs[0]['frames'], runs[1]['frames'])])
    previews_out = previews(dict(t128=runs[0], t129=runs[2]))
    total = 0
    for base, folders, files in os.walk(STORAGE, followlinks=False):
        folders[:] = [x for x in folders if not Path(base, x).is_junction()]
        total += sum(Path(base, x).stat().st_size for x in files)
    assert total < 40 * (1 << 30)
    changes = subprocess.check_output(['git', 'diff', '--name-only', BASE], cwd=REPO, text=True).splitlines()
    assert all(p.startswith('client/') or p in ('HANDOFF.md', 'host/REPORT.md', 'stand/evidence/c4h-m2.json') for p in changes)
    assert all(not p.startswith('client/spec/') or p == 'client/spec/c4h-open-questions.md' for p in changes)
    commits = subprocess.check_output(['git', 'log', '--reverse', '--format=%H %s', BASE + '..HEAD'], cwd=REPO, text=True).splitlines()
    profile = read(OUT / 'm2-profile.json', {})
    baseline_c4 = read(OUT / 'baseline-c4-vectors.json', {})
    baseline_c5 = read(OUT / 'baseline-c5-vectors.json', {})
    baseline_counts = {s: baseline_c4[s] + baseline_c5[s] + (707 if s == 'PASS' else 0) for s in ('PASS', 'FAIL', 'NOT RUN')}
    gate_dirs = list(OUT.glob('m2-c4h-*')) + list((OUT / 'sv-runs').glob('c4h-*'))
    command_dir = OUT / ('m2-' + args.commands)
    paused_path = OUT / 'm2-c4h-command-probe/sv-session.json'
    paused = read(paused_path, {})['resume_reply']
    continuation_comparison = dict(
        observation_equal=paused['observation'] == read(dirs[2] / 'sv-observation.json', {}),
        legal_equal=paused['legal'] == read(dirs[2] / 'sv-legal.json', {}),
        scope='Exact public observation and legal-envelope comparison only; no assertion of caller-Lua availability at the interactive pause or native pixels',
        paused=identity(paused_path), synchronous=[identity(dirs[2] / name) for name in ('sv-observation.json', 'sv-legal.json')])
    histories = []
    for name in ('c4h-baseline4', 'c4h-generation1', 'c4h-generation2'):
        d = OUT / ('m2-' + name); observed = read(d / 'c4h-observed.json', {})
        histories.append(dict(name=name, commands=read(d / 'commands.json', []),
            contexts={k:v for k,v in observed.get('contexts', {}).items() if k != 'ledger'},
            addins={k:v for k,v in observed.get('addins', {}).items() if k != 'ledger'}))
    checkpoints = [read(p, {}) for p in sorted((OUT / 'c3g').glob('c4b-c4h-*/checkpoint.json'))]
    lua_lib = identity(OUT / 'core/r1_lua.lib')
    bundle_lua_lib = identity(Path('D:/civ5-cl5-20261011/out/cl5-guarded/r1_lua.lib'))
    assert lua_lib['sha256'] == bundle_lua_lib['sha256']
    evidence = dict(schema='C4h-M2-one-pass', status='PARTIAL', branch='codex/C4h', launch_head=BASE,
        started_utc=START, recorded_utc=datetime.now(timezone.utc).isoformat(), time_budget_hours=6,
        deadline_utc='2026-10-11T20:16:41+00:00', role_boundary=ROLE,
        areas=[dict(area=a, rules=r, first_commit=c, implemented=d) for a, r, c, d in AREAS],
        generation_history=histories,
        whole_manifest_diagnosis=diagnosis,
        baseline=baseline, final=runs[0], repeated={k:runs[1][k] for k in ('directory', 'core', 'frames', 'frame_stability', 'artifacts')}, t129=runs[2],
        results=dict(execution='PARTIAL: fixed context target not reached', repeatability=repeat,
            bounded_conformance='Runtime vectors only; owner M2 pixels NOT VERIFIED until Astra reference',
            own_preview_review='Inspected the actual 1917x1060 PNG: TopPanel labels overlap/clip at the top corners, unit/notification content is absent and the minimap is empty. Stable output is visibly incomplete.',
            coverage=dict(surface=read(REPO / 'client/spec/m2-ui-surface.json', {})['counts'],
                source_collisions=len(profile['source_conflicts']), missing_imports=len(profile['missing_declared_imports']))),
        c4=dict(counts(c4), families=c4['families'], baseline=baseline_counts, inputs=c4['inputs'],
            baseline_method='Unedited launch executable: C2 707, C4 902 and C5 156 executed separately and combined; final --all runs the complete 1765/65 suite. Expected values stay in Python.',
            outcomes=[{k: r[k] for k in ('id', 'status', 'errors')} for r in c4['vectors']]),
        sv=dict(counts(c6), baseline=counts(read(OUT / 'baseline-sv-vectors.json', {})),
            session=session_details(sv_dir), renderer=sv_renderer, artifacts=[identity(p) for p in sv_dir.iterdir() if p.is_file()]),
        t129_session=session_details(dirs[2]), cl5_commands=command_report(command_dir), command_session=session_details(command_dir),
        interactive_capture_comparison=continuation_comparison,
        interrupted_interactive_probe=dict(directory='client/out/m2-c4h-command-probe',
            result='T129 mandatory production pause reached; caller Lua refused engine reentry; no command adapter was exercised',
            commands=read(OUT / 'm2-c4h-command-probe/commands.json', []),
            session=session_details(OUT / 'm2-c4h-command-probe')),
        failed_command_journal_probe=dict(directory='client/out/m2-c4h-command-probe2',
            result='Commands reached native submit before client recording failed with not JSON array; these attempts are FAILED, not successful adapter checks. Fixed null-versus-array initialization and reran on a fresh copy.',
            artifact=identity(OUT / 'm2-c4h-command-probe2/m2-cl5-command-check.json')),
        date_probe=dict(commands=read(OUT / 'm2-c4h-date-probe/commands.json', []),
            report=read(OUT / 'm2-c4h-date-probe/m2-core.json', {}), diagnosis='exit 78; actual number # transform; not a completed core lifecycle'),
        executable=exe, build=identity(OUT / 'build.json'), bundle=profile['core']['bundle_files'],
        lua_import_library=dict(linked=lua_lib, same_bundle=bundle_lua_lib),
        build_history=[dict(identity(p), executable_sha256=read(p, {}).get('executable_sha256')) for p in sorted(OUT.glob('build-pass*.json'))],
        build_attempt_logs=[identity(p) for p in sorted(OUT.glob('build-c4h-*.log'))],
        m1=read(dirs[0] / 'm1.json', {}), m1_checkpoints=checkpoints, gates=gates(gate_dirs), previews=previews_out,
        disk_usage=dict(root=str(STORAGE), bytes=total, gib=round(total/(1 << 30), 3), cap_gib=40),
        commits=commits, limits_file='client/spec/c4h-open-questions.md',
        artifacts=[identity(p) for d in [*dirs, command_dir] for p in d.iterdir() if p.is_file()])
    payload = json.dumps(evidence, ensure_ascii=False, separators=(',', ':')) + '\n'
    assert len(payload.encode()) <= 1 << 20, 'C4h evidence exceeds 1 MiB'
    (REPO / 'stand/evidence/c4h-m2.json').write_text(payload, encoding='utf-8')
    line = (f"in-game contexts {runs[0]['contexts']['complete']} complete of 125; addins {runs[0]['addins']['executed']} of 22 executed; "
            f"C4 vectors {c4['PASS']}/{c4['FAIL']}/{c4['NOT RUN']} of 1765; SV 1068 kept; M1 707/707 kept")
    text = ['STATUS: PARTIAL', line, '', 'Counts are PASS/FAIL/NOT RUN. SV kept means identical baseline outcomes, not all PASS.', '', ROLE,
        '', 'Time budget: 6 hours; start ' + START + '; deadline ' + evidence['deadline_utc'] + '; recorded ' + evidence['recorded_utc'] + '.',
        '', 'Execution / repeatability / bounded conformance / coverage:', json.dumps(evidence['results'], ensure_ascii=False),
        '', 'All ten areas were implemented together before the first fresh M2 generation (c4h-generation1).',
        *[f'{a}: {d} Rules: {r}; first commit {c}' for a, r, c, d in AREAS],
        '', 'Baseline CL4 historical C4f: 77/125 full; 0/22 addins. CL5 remeasurement:', json.dumps(baseline['legacy_c4f_counts']),
        'Fixed IDs 0-124 baseline:', json.dumps({k:v for k,v in baseline['contexts'].items() if k != 'ledger'}),
        'The legacy counter included conditional VPUI_common instead of the unattempted fixed EmptyPopup target.',
        '', 'Baseline C4:', json.dumps(baseline_counts), 'Final C4:', json.dumps(counts(c4)),
        'SV baseline/final:', json.dumps(evidence['sv']['baseline']), json.dumps(counts(c6)),
        'SV scene read-only check / frame hashes / layers:', json.dumps(dict(
            read_only_state_unchanged=evidence['sv']['session'].get('read_only_state_unchanged'),
            frames=sv_renderer['frames'], layers=sv_renderer['world']['layers'])),
        'Generations:', json.dumps(histories), 'Every completed M1 build checkpoint:', json.dumps(checkpoints),
        '', '22 addins (executed / top-level completed):',
        *[f"{r['id']} | {r['request']} | {r['executed']} | {r['completed']} | {json.dumps(r['records'],ensure_ascii=False)}" for r in runs[0]['addins']['ledger']],
        '', 'Baseline fixed ledger:', *[json.dumps(r, ensure_ascii=False) for r in baseline['contexts']['ledger']]]
    for label, run in zip(('T128 final', 'T128 repeat', 'T129 resume'), runs):
        text += ['', label + ' fixed ledger:', *[json.dumps(r, ensure_ascii=False) for r in run['contexts']['ledger']],
            label + ' visible HUD controls WITH VALUES:', *[json.dumps(r, ensure_ascii=False) for r in run['visible_hud_controls']],
            label + ' required panels / missing visible content:', json.dumps(run['required_hud'], ensure_ascii=False),
            label + ' independent core values (not replacement HUD labels):', json.dumps(run['core']['state']),
            label + ' frames/stability:', json.dumps(run['frames']), json.dumps(run['frame_stability']),
            label + ' native notification cache:', json.dumps(run['native_notification_cache'], ensure_ascii=False),
            label + ' remaining measured source/provider failures:', *[json.dumps(r, ensure_ascii=False) for r in run['failures']]]
    text += ['', 'Named CL-C4G gaps:', (REPO / 'client/spec/c4h-open-questions.md').read_text(encoding='utf-8'),
        '', 'T129 session:', json.dumps(evidence['t129_session'], ensure_ascii=False), 'CL5 exact command attempts:',
        json.dumps(evidence['cl5_commands'], ensure_ascii=False), 'Command experiment continuation:', json.dumps(evidence['command_session']),
        'Interactive mandatory / synchronous capture comparison:', json.dumps(continuation_comparison),
        'Interrupted interactive experiment:', json.dumps(evidence['interrupted_interactive_probe']), 'Build:', json.dumps(exe),
        'CL5 bundle:', json.dumps(evidence['bundle']), 'Previews:', json.dumps(previews_out),
        'D usage:', json.dumps(evidence['disk_usage']), 'Gate waits/minima:', json.dumps(evidence['gates']),
        '', 'Commits (report commit necessarily follows evidence generation):', *commits,
        '', 'Evidence: stand/evidence/c4h-m2.json; previews: own host/work/astra/20261011-c4h/.',
        'Self-review only. Original-game/Astra M2 pixels NOT VERIFIED. No success claim for missing phases or providers.']
    status = '\n'.join(text) + '\n'
    if len(status.encode()) >= 1 << 20:
        disk_gate('C4h requested external status')
    path = Path('C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/C4h/impl-status.md')
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(status, encoding='utf-8')
    print(line); print('Evidence bytes:', len(payload.encode())); print(json.dumps(repeat))


if __name__ == '__main__':
    main()
